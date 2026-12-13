"""Lossy modes: jpegli encodes bare pixels, and the photo's metadata is written back."""
from contextlib import contextmanager
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import math
import os
import shutil
import sys
import tempfile
import threading
import time

from PIL import Image, ImageCms, ImageOps

# Pillow refuses above twice this. Its default would reject panoramas and pixel-shift
# photos (240 MP); this still stops absurd files.
Image.MAX_IMAGE_PIXELS = 500_000_000
# Leftovers of an interrupted run carry this prefix. Never import engine from here.
TEMP_PREFIX = '.fxjpeg-'
_PHOTOSHOP = b'Photoshop 3.0\0'
_XMP = b'http://ns.adobe.com/xap/1.0/\0'
_JFIF = b'JFIF\0\x01\x01\0\0\x01\0\x01\0\0'
_EXTENDED_XMP = b'http://ns.adobe.com/xmp/extension/\0'
# jpegli distance: lower keeps more detail.
DISTANCES = {'visual': 1.5, 'compact': 2.5}
# Imperceptible mode: SSIMULACRA2 85 means indistinguishable when flipping at 100%.
TARGET_SCORE = 85.0
# Peak memory of one measurement (135-156 bytes per pixel measured).
BYTES_PER_PIXEL = 160
# Used when a photo is too large to measure; scored above 85 on every test photo.
FALLBACK_DISTANCE = 0.45


@dataclass(frozen=True)
class Metadata:
    exif: bytes = b''           # starts with Exif\0\0
    xmp: bytes = b''            # the main packet, without its namespace header
    extended_xmp: tuple = ()    # whole segment bodies, copied as they are
    icc: tuple = ()             # whole segment bodies, in order
    iptc: bytes = b''           # the data of Photoshop resource 0x0404


def read_segments(data):
    """(marker, body) of every segment before the first scan."""
    segments, position = [], 2
    while position + 4 <= len(data) and data[position] == 0xFF and data[position + 1] != 0xDA:
        length = int.from_bytes(data[position + 2:position + 4], 'big')
        if length < 2:
            break
        segments.append((data[position + 1], data[position + 4:position + 2 + length]))
        position += 2 + length
    return segments


def read_iptc(segments):
    """The IPTC block (credits, captions) of the Photoshop segments, or b''."""
    blob = b''.join(body[len(_PHOTOSHOP):] for marker, body in segments
                    if marker == 0xED and body.startswith(_PHOTOSHOP))
    position = 0
    while blob[position:position + 4] == b'8BIM' and position + 7 <= len(blob):
        number = int.from_bytes(blob[position + 4:position + 6], 'big')
        # The resource name is a Pascal string padded to an even length.
        position += 6 + ((blob[position + 6] + 2) & ~1)
        if position + 4 > len(blob):
            break
        size = int.from_bytes(blob[position:position + 4], 'big')
        value = blob[position + 4:position + 4 + size]
        if len(value) < size:
            break
        if number == 0x0404:
            return value
        position += 4 + size + (size & 1)
    return b''


def _segment(marker, body):
    if len(body) > 65533:
        raise ValueError('Metadatele fotografiei nu încap într-un segment JPEG.')
    return bytes((0xFF, marker)) + (len(body) + 2).to_bytes(2, 'big') + body


def attach_metadata(jpeg, meta):
    """Insert the metadata right after SOI; jpegli writes none of its own."""
    parts = [_segment(0xE1, meta.exif) if meta.exif else _segment(0xE0, _JFIF)]
    if meta.xmp:
        parts.append(_segment(0xE1, _XMP + meta.xmp))
    parts += [_segment(0xE1, body) for body in meta.extended_xmp]
    parts += [_segment(0xE2, body) for body in meta.icc]
    if meta.iptc:
        resource = (b'8BIM\x04\x04\0\0' + len(meta.iptc).to_bytes(4, 'big') + meta.iptc
                    + b'\0' * (len(meta.iptc) % 2))
        parts.append(_segment(0xED, _PHOTOSHOP + resource))
    return jpeg[:2] + b''.join(parts) + jpeg[2:]


@dataclass
class Prepared:
    image: Image.Image          # upright, resized, RGB or L
    meta: Metadata
    resized: bool


def prepare(source, max_edge):
    """The pixels to encode and the metadata that goes back with them."""
    segments = read_segments(source.read_bytes())
    with Image.open(source) as opened:
        profile = opened.info.get('icc_profile')
        image = ImageOps.exif_transpose(opened)
    full_size = image.size
    if max_edge:
        image.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
    resized = image.size != full_size
    # Read before any colour conversion: it returns a new image without metadata.
    xmp = image.info.get('xmp', b'')
    exif = image.getexif()
    # Remove stale embedded thumbnails and dimension fields after resizing.
    if resized:
        for tag in (256, 257, 40962, 40963):
            if tag in exif:
                del exif[tag]
        if 34665 in exif:
            nested = exif.get_ifd(34665)
            nested[40962], nested[40963] = image.size
    icc = tuple(body for marker, body in segments if marker == 0xE2 and body.startswith(b'ICC_PROFILE\0'))
    if image.mode == 'CMYK':
        # Many viewers, TVs among them, cannot show CMYK.
        srgb = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB'))
        if profile:
            image = ImageCms.profileToProfile(image, ImageCms.ImageCmsProfile(BytesIO(profile)), srgb,
                                              outputMode='RGB')
        else:
            image = image.convert('RGB')
        icc = (b'ICC_PROFILE\0\x01\x01' + srgb.tobytes(),)
    elif image.mode not in ('RGB', 'L'):
        image = image.convert('RGB')
    meta = Metadata(exif=exif.tobytes() if len(exif) else b'', xmp=xmp,
                    extended_xmp=tuple(body for marker, body in segments
                                       if marker == 0xE1 and body.startswith(_EXTENDED_XMP)),
                    icc=icc, iptc=read_iptc(segments))
    return Prepared(image, meta, resized)


def physical_memory():
    """Installed RAM in bytes."""
    if sys.platform == 'win32':
        import ctypes

        class Status(ctypes.Structure):
            _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [
                (name, ctypes.c_ulonglong) for name in
                ('total', 'free', 'page', 'free_page', 'virtual', 'free_virtual', 'free_extended')]

        status = Status()
        status.length = ctypes.sizeof(status)
        ok = ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        return status.total if ok else 4 << 30
    return os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES')


class MemoryGate:
    """Lets measurements run together only while they fit in the budget."""

    def __init__(self, budget):
        self.budget, self.used = budget, 0
        self.changed = threading.Condition()

    @contextmanager
    def hold(self, cost):
        with self.changed:
            # One measurement larger than the whole budget still runs, alone.
            self.changed.wait_for(lambda: not self.used or self.used + cost <= self.budget)
            self.used += cost
        try:
            yield
        finally:
            with self.changed:
                self.used -= cost
                self.changed.notify_all()


metric_gate = MemoryGate(physical_memory() // 2)
# Peak memory of one photo in a batch, app and engine together (10-22 bytes per pixel measured).
PHOTO_BYTES_PER_PIXEL = 20
photo_gate = MemoryGate(physical_memory() // 2)


def photo_cost(path):
    try:
        with Image.open(path) as image:  # reads the header only
            return image.width * image.height * PHOTO_BYTES_PER_PIXEL
    except Exception:  # an unreadable file fails later, with its own message
        return 0


def guided_search(measure):
    """Distance of the smallest output scoring at least TARGET_SCORE, or None.

    measure(distance) -> (size, score). Each next distance is predicted from the
    score, which drops roughly linearly with the logarithm of the distance.
    """
    distance, previous, best = 0.7, None, None
    for attempt in range(5):
        size, score = measure(distance)
        if score >= TARGET_SCORE and (best is None or size < best[0]):
            best = (size, distance)
        if TARGET_SCORE <= score <= TARGET_SCORE + 1 or (attempt >= 2 and best):
            break
        slope = 6.0
        if previous and abs(math.log(distance) - math.log(previous[0])) > 0.05:
            slope = min(12.0, max(3.0, (previous[1] - score) / (math.log(distance) - math.log(previous[0]))))
        previous = (distance, score)
        following = min(2.5, max(0.15, math.exp(math.log(distance) + (score - TARGET_SCORE - 0.4) / slope)))
        if abs(following - distance) < 0.005:
            break
        distance = following
    return best[1] if best else None


def encode_lossy(source, target, mode, max_edge, report, cancelled, run, cjpegli, ssimulacra2=None):
    """Write the lossy result to target; returns (resized, reencoded, size).

    run(command, stdin_file, stdout_file, cancelled, cwd) is the engine's process runner.
    reencoded is False when imperceptible mode kept the original bytes.
    """
    report(0.2, 'Redimensionez și recodez')
    prepared = prepare(source, max_edge)
    # An uncompressed copy of the photo: system temp, removed on every way out.
    folder = Path(tempfile.mkdtemp(prefix=TEMP_PREFIX))
    try:
        pixels = folder / ('pixels.pgm' if prepared.image.mode == 'L' else 'pixels.ppm')
        prepared.image.save(pixels)
        candidate = folder / 'out.jpg'

        def encode(distance):
            run([cjpegli, '-', '-', '-d', str(round(distance, 3)), '-p', '0', '--chroma_subsampling=420',
                 '--quiet'], pixels, candidate, cancelled)
            return attach_metadata(candidate.read_bytes(), prepared.meta)

        if mode != 'imperceptible':
            data = encode(DISTANCES[mode])
        else:
            cost = prepared.image.width * prepared.image.height * BYTES_PER_PIXEL
            # A resize was asked for, so its result is published whatever its size.
            limit = None if prepared.resized else source.stat().st_size
            if cost > physical_memory() * 0.6:
                data = encode(FALLBACK_DISTANCE)
            else:
                report(0.3, 'Caut calitatea')
                made = {}
                decoded = folder / ('decoded' + pixels.suffix)
                answer = folder / 'score.txt'

                def measure(distance):
                    result = encode(distance)
                    with Image.open(candidate) as image:
                        image.save(decoded)
                    # Relative names: a folder with diacritics cannot break the tool.
                    with metric_gate.hold(cost):
                        run([ssimulacra2, pixels.name, decoded.name], pixels, answer, cancelled, folder)
                    made[distance] = (result, float(answer.read_text().split()[-1]))
                    return len(result), made[distance][1]

                chosen = guided_search(measure)
                if chosen is not None:
                    data = made[chosen][0]
                else:
                    data = None if limit is not None else max(made.values(), key=lambda item: item[1])[0]
            if limit is not None and (data is None or len(data) >= limit):
                shutil.copyfile(source, target)
                return False, False, prepared.image.size
        target.write_bytes(data)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    return prepared.resized, True, prepared.image.size


def clean_stale_workdirs(max_age):
    """Remove pixel folders a killed run left behind; a live run may still own a recent one."""
    for folder in Path(tempfile.gettempdir()).glob(TEMP_PREFIX + '*'):
        try:
            if folder.is_dir() and not folder.is_symlink() and time.time() - folder.stat().st_mtime >= max_age:
                shutil.rmtree(folder, ignore_errors=True)
        except OSError:
            pass
