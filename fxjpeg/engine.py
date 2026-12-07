from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import os
import hashlib
import shutil
import subprocess
import sys
import tempfile
import time
from io import BytesIO
import math
from PIL import Image, ImageOps, ImageChops, ImageStat, JpegImagePlugin

OUTPUT_FOLDER = 'FX JPEG — Optimizate'
# Replace mode keeps the original here until the batch is undone or deleted.
BACKUP_FOLDER = 'FX JPEG — Originale'
EXTENSIONS = {'.jpg', '.jpeg'}
# Leftovers of an interrupted run live next to the photo with this prefix.
TEMP_PREFIX = '.fxjpeg-'
# Old enough that a temp still owned by a live run is never removed.
TEMP_MAX_AGE = 3600
# Visual mode shrinks as far as it can while keeping this fidelity, measured as
# PSNR against the decoded source so chroma layout and detail stay faithful.
VISUAL_PSNR_FLOOR = 40.0
COMPACT_PSNR_FLOOR = 33.0
VISUAL_QUALITIES = (70, 74, 78, 82, 86, 90, 95)
COMPACT_QUALITIES = (52, 58, 65, 72, 80, 88, 95)
VISUAL_PRESETS = {'visual': (VISUAL_PSNR_FLOOR, VISUAL_QUALITIES),
                  'compact': (COMPACT_PSNR_FLOOR, COMPACT_QUALITIES)}


@dataclass(frozen=True)
class Options:
    replace: bool = False
    mode: str = 'lossless'
    max_edge: Optional[int] = None
    copy_folder: Optional[str] = None

    def validate(self):
        if self.mode not in {'lossless', 'visual', 'compact'}:
            raise ValueError('Mod de compresie necunoscut.')
        if self.max_edge is not None and not 64 <= self.max_edge <= 30000:
            raise ValueError('Latura maximă trebuie să fie între 64 și 30.000 px.')
        if self.mode == 'lossless' and self.max_edge:
            raise ValueError('Redimensionarea necesită modul Calitate vizuală.')


@dataclass
class Result:
    source: Path
    output: Optional[Path]
    before: int
    after: int
    status: str
    error: str = ''
    # Replace mode: the saved original, the published file's identity and the
    # digest of the original, so undo_batch can prove it puts back the right bytes.
    backup: Optional[Path] = None
    stamp: Optional[tuple] = None
    original_hash: str = ''


class Cancelled(Exception):
    '''The caller asked an in-flight optimization to stop.'''


def jpegtran_path():
    name = 'jpegtran.exe' if sys.platform == 'win32' else 'jpegtran'
    bundled = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent.parent)) / 'bin' / name
    if bundled.is_file():
        return str(bundled)
    found = shutil.which(name)
    if not found and sys.platform == 'darwin':
        for candidate in ('/opt/homebrew/bin/jpegtran', '/usr/local/bin/jpegtran'):
            if Path(candidate).is_file():
                return candidate
    return found


def _tool(name):
    """An engine shipped in bin/ (inside the package or the repo), else one on PATH."""
    if sys.platform == 'win32':
        name += '.exe'
    bundled = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent.parent)) / 'bin' / name
    return str(bundled) if bundled.is_file() else shutil.which(name)


def mozjpeg_path():
    return _tool('mozjpegtran')


def cjpegli_path():
    return _tool('cjpegli')


def ssimulacra2_path():
    return _tool('ssimulacra2')


def lossless_variants():
    variants = []
    turbo, moz = jpegtran_path(), mozjpeg_path()
    if turbo:
        variants.extend([
            ('JPEG standard', [turbo, '-copy', 'all', '-optimize']),
            ('JPEG progresiv', [turbo, '-copy', 'all', '-optimize', '-progressive']),
        ])
    if moz:
        variants.append(('MozJPEG', [moz, '-copy', 'all', '-optimize', '-progressive']))
    return variants


def _image_signature(image):
    """Compare decoded pixels in bounded strips, plus embedded application markers."""
    digest = hashlib.sha256()
    for top in range(0, image.height, 64):
        with image.crop((0, top, image.width, min(top + 64, image.height))) as strip:
            digest.update(strip.tobytes())
    # jpegtran may regenerate the JFIF transport header; retain all other markers.
    markers = sorted((kind, data) for kind, data in image.applist
                     if not (kind == 'APP0' and data.startswith(b'JFIF\0')))
    jfif = (image.info.get('jfif_unit'), image.info.get('jfif_density'))
    return image.mode, image.size, digest.digest(), markers, jfif


def _psnr(reference, candidate):
    '''Peak signal-to-noise ratio of a re-encode against the decoded source.'''
    reference, candidate = reference.convert('RGB'), candidate.convert('RGB')
    if reference.size != candidate.size:
        return 0.0
    stats = ImageStat.Stat(ImageChops.difference(reference, candidate))
    mse = sum(value * value for value in stats.rms) / len(stats.rms)
    return 10 * math.log10(255 ** 2 / mse) if mse > 0 else 99.0


def _encode_visual(image, info, exif, subsampling, qualities=VISUAL_QUALITIES, floor=VISUAL_PSNR_FLOOR):
    '''Smallest re-encode that stays at or above the fidelity floor, else the best one.'''
    best = None
    for quality in qualities:
        buffer = BytesIO()
        image.save(buffer, 'JPEG', quality=quality, subsampling=subsampling, optimize=True,
                   progressive=True, exif=exif.tobytes(),
                   icc_profile=info.get('icc_profile'), xmp=info.get('xmp', b''))
        data = buffer.getvalue()
        with Image.open(BytesIO(data)) as check:
            score = _psnr(image, check)
        best = data
        if score >= floor:
            return data
    return best


def _check(cancelled):
    if cancelled is not None and cancelled():
        raise Cancelled('Operațiunea a fost oprită.')


def _run_variant(command, source, target, cancelled=None):
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
    # Streams also support Unicode paths with Windows jpegtran builds; stderr goes
    # to an unnamed file so a polling parent can never deadlock on a full pipe.
    with source.open('rb') as input_file, target.open('wb') as output_file, tempfile.TemporaryFile() as errors:
        child = subprocess.Popen(command, stdin=input_file, stdout=output_file,
                                 stderr=errors, creationflags=flags)
        deadline = time.monotonic() + 300
        try:
            while child.poll() is None:
                _check(cancelled)
                if time.monotonic() > deadline:
                    raise subprocess.TimeoutExpired(command, 300)
                time.sleep(0.05)
        finally:
            # A stop must end the encoder itself, not wait for it to finish.
            if child.poll() is None:
                child.kill()
                child.wait()
        if child.returncode:
            errors.seek(0)
            detail = errors.read().decode('utf-8', 'replace').strip()
            raise subprocess.CalledProcessError(child.returncode, command, stderr=detail or None)


def _optimize_lossless(source, target, signature, report, cancelled=None):
    variants = lossless_variants()
    if not variants:
        raise RuntimeError('Lipsește motorul de optimizare. Reinstalează aplicația.')
    shutil.copyfile(source, target)
    best_size = target.stat().st_size
    valid = 0
    failures = []
    fd, name = tempfile.mkstemp(prefix=f'{TEMP_PREFIX}candidate-', suffix='.jpg', dir=source.parent)
    os.close(fd)
    candidate = Path(name)
    try:
        for index, (label, command) in enumerate(variants):
            _check(cancelled)
            report(0.1 + 0.8 * index / len(variants), f'Compar {label} · {index + 1}/{len(variants)}')
            try:
                _run_variant(command, source, candidate, cancelled)
                report(0.1 + 0.8 * (index + 0.6) / len(variants), f'Verific pixelii · {label}')
                with Image.open(candidate) as check:
                    if check.format != 'JPEG' or _image_signature(check) != signature:
                        raise ValueError('Pixelii sau metadatele diferă de original.')
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                failures.append(f'{label}: {error}')
                continue
            length = candidate.stat().st_size
            if length < best_size:
                shutil.copyfile(candidate, target)
                best_size = length
            valid += 1
        if not valid:
            raise RuntimeError('Nicio variantă nu a trecut verificarea. ' + '; '.join(failures))
    finally:
        candidate.unlink(missing_ok=True)


def _remove_stale_temp(path):
    """Remove an abandoned temp; a live run may still own a recent one."""
    try:
        if time.time() - path.stat().st_mtime >= TEMP_MAX_AGE:
            path.unlink(missing_ok=True)
    except OSError:
        pass


def discover(paths, recursive=True):
    files, seen = [], set()
    for raw in paths:
        path = Path(raw)
        if path.is_symlink():
            continue
        candidates = path.rglob('*') if path.is_dir() and recursive else path.glob('*') if path.is_dir() else [path]
        for item in candidates:
            if item.is_symlink() or not item.is_file():
                continue
            # macOS AppleDouble metadata files (._photo.jpeg) are not images;
            # they appear next to real files on exFAT and network shares.
            if item.name.startswith('._'):
                continue
            if item.name.startswith(TEMP_PREFIX):
                _remove_stale_temp(item)
                continue
            if item.suffix.lower() not in EXTENSIONS:
                continue
            if any(p.name in (OUTPUT_FOLDER, BACKUP_FOLDER) for p in item.parents):
                continue
            resolved = item.resolve()
            if resolved not in seen:
                seen.add(resolved)
                files.append(resolved)
    return sorted(files, key=lambda p: str(p).casefold())


def _unique_name(folder, name):
    """A free name in folder; an existing file is never reused."""
    target = folder / name
    stem, suffix = Path(name).stem, Path(name).suffix
    number = 2
    while target.exists():
        target = folder / f'{stem} ({number}){suffix}'
        number += 1
    return target


def _unique_output(source):
    folder = source.parent / OUTPUT_FOLDER
    folder.mkdir(exist_ok=True)
    return _unique_name(folder, source.name)


def _claim_output(source):
    """Reserve a free result name atomically; an existing result is never reused."""
    for _ in range(1000):
        target = _unique_output(source)
        try:
            with target.open('xb'):
                pass
        except FileExistsError:
            continue
        return target
    raise RuntimeError('Nu am putut rezerva un nume pentru rezultat.')


def _file_hash(path):
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def _backup_original(source):
    """Copy the original aside before it is replaced, so the batch can be undone."""
    folder = source.parent / BACKUP_FOLDER
    folder.mkdir(exist_ok=True)
    target = _unique_name(folder, source.name)
    digest = _file_hash(source)
    shutil.copy2(source, target)
    try:
        if _file_hash(target) != digest:
            raise RuntimeError('Copia de siguranță nu este identică cu originalul.')
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    return target, digest


def undo_batch(results):
    """Put a finished replace batch's originals back; returns (restored, problems)."""
    restored, problems = 0, []
    for result in results:
        if not result.backup:
            continue
        try:
            if not result.backup.is_file():
                raise RuntimeError('copia de siguranță lipsește')
            if result.original_hash and _file_hash(result.backup) != result.original_hash:
                raise RuntimeError('copia de siguranță este deteriorată')
            current = result.source.stat()
            if result.stamp and (current.st_size, current.st_mtime_ns, current.st_ino) != result.stamp:
                raise RuntimeError('fotografia a fost modificată după procesare')
            os.replace(result.backup, result.source)
            restored += 1
            try:
                result.backup.parent.rmdir()
            except OSError:
                pass
        except (OSError, RuntimeError) as error:
            problems.append(f'{result.source.name}: {error}')
    return restored, problems


def process(source, options, progress=None, cancelled=None):
    source = Path(source)
    temp = None
    before = 0
    report = progress or (lambda fraction, label: None)
    try:
        _check(cancelled)
        options.validate()
        if source.is_symlink():
            raise ValueError('Legăturile simbolice nu sunt procesate.')
        report(0.0, 'Citesc fotografia')
        initial = source.stat()
        before = initial.st_size
        with Image.open(source) as original:
            if original.format != 'JPEG':
                raise ValueError('Fișierul nu este un JPEG valid.')
            original.load()
            original_size = original.size
            signature = _image_signature(original) if options.mode == 'lossless' else None
        fd, name = tempfile.mkstemp(prefix=TEMP_PREFIX, suffix='.jpg', dir=source.parent)
        os.close(fd)
        temp = Path(name)
        resized = False
        _check(cancelled)
        if options.mode == 'lossless':
            _optimize_lossless(source, temp, signature, report, cancelled)
        else:
            report(0.2, 'Redimensionez și recodez')
            with Image.open(source) as image:
                info = image.info.copy()
                sampling = JpegImagePlugin.get_sampling(image)
                image = ImageOps.exif_transpose(image)
                old_size = image.size
                if options.max_edge:
                    image.thumbnail((options.max_edge, options.max_edge), Image.Resampling.LANCZOS)
                resized = image.size != old_size
                if image.mode not in ('RGB', 'L', 'CMYK'):
                    image = image.convert('RGB')
                exif = image.getexif()
                # Remove stale embedded thumbnails and dimension fields after resizing.
                if resized:
                    for tag in (256, 257, 40962, 40963):
                        if tag in exif:
                            del exif[tag]
                    if 34665 in exif:
                        nested = exif.get_ifd(34665)
                        nested[40962], nested[40963] = image.size
                subsampling = sampling if image.mode == 'RGB' and sampling in (0, 1, 2) else 0
                floor, qualities = VISUAL_PRESETS[options.mode]
                temp.write_bytes(_encode_visual(image, info, exif, subsampling, qualities, floor))
        report(0.92, 'Verific rezultatul final')
        with Image.open(temp) as check:
            check.load()
            if check.format != 'JPEG' or (options.mode == 'lossless' and check.size != original_size):
                raise RuntimeError('Verificarea rezultatului a eșuat.')
            if options.mode == 'lossless' and _image_signature(check) != signature:
                raise RuntimeError('Rezultatul final nu este identic cu originalul.')
        _check(cancelled)
        after = temp.stat().st_size
        current = source.stat()
        if (current.st_size, current.st_mtime_ns, current.st_ino) != (initial.st_size, initial.st_mtime_ns, initial.st_ino):
            raise RuntimeError('Originalul a fost modificat în timpul procesării. Nu a fost înlocuit.')
        improved = after < before or resized
        if not improved and options.replace:
            return Result(source, source, before, before, 'Deja optimizat')
        if not improved:
            shutil.copyfile(source, temp)
            after = before
        shutil.copystat(source, temp)
        # Flush before publishing. Windows rejects fsync on a read-only handle,
        # so the file has to be opened for writing here.
        with temp.open('r+b') as durable:
            os.fsync(durable.fileno())
        report(0.97, 'Salvez rezultatul verificat')
        backup, digest = None, ''
        if options.replace:
            # The original is copied aside and verified first: a failed backup
            # aborts the swap, so the only copy is never lost.
            backup, digest = _backup_original(source)
            try:
                os.replace(temp, source)
            except Exception:
                backup.unlink(missing_ok=True)
                raise
            target = source
        else:
            if options.copy_folder:
                target = _unique_name(Path(options.copy_folder), source.name)
                try:
                    with target.open('xb'):
                        pass
                except FileExistsError:
                    raise RuntimeError('Fișierul există deja în folderul destinație. Alege alt folder.') from None
                try:
                    shutil.copy2(temp, target)
                except Exception:
                    target.unlink(missing_ok=True)
                    raise
            else:
                target = _claim_output(source)
                try:
                    # The verified file is renamed over an empty, atomically claimed
                    # name: a kill cannot leave a truncated JPEG, and an existing
                    # result is still never replaced.
                    os.replace(temp, target)
                except Exception:
                    target.unlink(missing_ok=True)
                    raise
        result = Result(source, target, before, after, 'Redimensionat' if resized else 'Optimizat' if improved else 'Copie identică')
        if backup is not None:
            current = target.stat()
            result.backup = backup
            result.stamp = (current.st_size, current.st_mtime_ns, current.st_ino)
            result.original_hash = digest
        return result
    except Cancelled:
        raise
    except Exception as error:
        return Result(source, None, before, before, 'Eroare', str(error))
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
