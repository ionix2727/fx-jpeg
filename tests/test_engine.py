import hashlib
import os
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import pytest
from PIL import Image, ImageCms, JpegImagePlugin
from fxjpeg.engine import Options, process, discover, OUTPUT_FOLDER, mozjpeg_path


@pytest.fixture
def photo(tmp_path):
    path = tmp_path / 'Amintiri șî 01.JPG'
    image = Image.effect_noise((720, 480), 45).convert('RGB')
    exif = Image.Exif()
    exif[271] = 'FX Camera'
    exif[274] = 6
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    image.save(path, quality=98, exif=exif, icc_profile=profile)
    return path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_lossless_pixels_and_metadata(photo):
    assert mozjpeg_path(), 'mozjpegtran is required for integration tests'
    original = digest(photo)
    result = process(photo, Options())
    assert not result.error
    assert result.after <= result.before
    assert digest(photo) == original
    with Image.open(photo) as a, Image.open(result.output) as b:
        assert a.tobytes() == b.tobytes()
        assert a.info['exif'] == b.info['exif']
        assert a.info['icc_profile'] == b.info['icc_profile']


def test_resize_orientation_metadata_and_no_upscale(photo):
    result = process(photo, Options(mode='visual', max_edge=360))
    assert not result.error
    with Image.open(result.output) as image:
        assert image.size == (240, 360)
        assert image.getexif().get(274, 1) == 1
        assert image.getexif()[271] == 'FX Camera'
        assert image.info['icc_profile']
    result2 = process(result.output, Options(mode='visual', max_edge=1000))
    assert not result2.error
    with Image.open(result2.output) as image:
        assert image.size == (240, 360)


def test_collision_never_overwrites(photo):
    first = process(photo, Options())
    content = first.output.read_bytes()
    second = process(photo, Options())
    assert not second.error
    assert second.output != first.output
    assert first.output.read_bytes() == content


def test_replace_and_no_growth(photo):
    result = process(photo, Options(replace=True))
    assert result.output == photo and not result.error
    assert photo.stat().st_size <= result.before
    again = process(photo, Options(replace=True))
    assert not again.error and again.after <= again.before
    assert not list(photo.parent.glob('.fxjpeg-*'))


def test_corrupt_is_untouched(tmp_path):
    path = tmp_path / 'corrupt.jpg'
    path.write_bytes(b'not a jpeg')
    original = digest(path)
    result = process(path, Options(replace=True))
    assert result.error
    assert digest(path) == original
    assert not list(tmp_path.glob('.fxjpeg-*'))


def test_scan_dedup_recursive_and_excluded_outputs(photo):
    sub = photo.parent / 'sub'
    sub.mkdir()
    nested = sub / 'nested.jpeg'
    nested.write_bytes(photo.read_bytes())
    output = photo.parent / OUTPUT_FOLDER
    output.mkdir()
    (output / 'skip.jpg').write_bytes(photo.read_bytes())
    assert discover([photo.parent, photo]) == sorted([photo, nested], key=lambda p: str(p).casefold())
    assert discover([photo.parent], recursive=False) == [photo]


def test_leftover_temps_are_ignored_and_stale_ones_cleaned(photo):
    fresh = photo.parent / '.fxjpeg-running.jpg'
    fresh.write_bytes(photo.read_bytes())
    stale = photo.parent / '.fxjpeg-abandoned.jpg'
    stale.write_bytes(photo.read_bytes())
    old = time.time() - 7200
    os.utime(stale, (old, old))
    assert discover([photo.parent]) == [photo]
    assert fresh.is_file(), 'a recent temp may belong to a live run'
    assert not stale.exists(), 'an abandoned temp is removed'


def test_failure_keeps_original_and_cleans_temp(photo, monkeypatch):
    import fxjpeg.engine as engine
    original = digest(photo)
    def fail(*args, **kwargs):
        raise OSError('simulated disk failure')
    monkeypatch.setattr(engine.os, 'replace', fail)
    result = process(photo, Options(replace=True))
    assert result.error
    assert digest(photo) == original
    assert not list(photo.parent.glob('.fxjpeg-*'))


def test_invalid_options(photo):
    assert process(photo, Options(max_edge=200)).error
    assert process(photo, Options(mode='unknown')).error
    assert process(photo, Options(mode='visual', max_edge=0)).error


def test_failed_publish_leaves_no_partial_output(photo, monkeypatch):
    import fxjpeg.engine as engine
    original = digest(photo)
    def fail(source, target):
        raise OSError('disk full')
    monkeypatch.setattr(engine.os, 'replace', fail)
    result = process(photo, Options())
    assert result.error
    assert digest(photo) == original
    assert not list((photo.parent / OUTPUT_FOLDER).iterdir())
    assert not list(photo.parent.glob('.fxjpeg-*'))


@pytest.mark.parametrize('mode', ['L', 'CMYK'])
def test_lossless_grayscale_and_cmyk(tmp_path, mode):
    path = tmp_path / f'{mode}.jpg'
    Image.new(mode, (141, 93)).save(path, quality=98)
    result = process(path, Options())
    assert not result.error
    with Image.open(path) as original, Image.open(result.output) as output:
        assert original.mode == output.mode
        assert original.tobytes() == output.tobytes()


def test_smallest_of_all_engines_and_original(photo, tmp_path):
    import fxjpeg.engine as engine
    assert engine.mozjpeg_path(), 'MozJPEG is required for this integration test'
    variants = engine.lossless_variants()
    assert len(variants) == 1
    sizes = [photo.stat().st_size]
    for label, command in variants:
        candidate = tmp_path / f'{label}.jpg'
        engine._run_variant(command, photo, candidate)
        sizes.append(candidate.stat().st_size)
    updates = []
    result = process(photo, Options(), progress=lambda fraction, label: updates.append((fraction, label)))
    assert not result.error
    assert result.after == min(sizes)
    assert [fraction for fraction, _ in updates] == sorted(fraction for fraction, _ in updates)
    assert any('MozJPEG' in label for _, label in updates)


def test_changed_pixels_are_refused_before_replacement(photo, monkeypatch):
    import fxjpeg.engine as engine
    original = digest(photo)
    monkeypatch.setattr(engine, 'lossless_variants', lambda: [('invalid', ['fake'])])
    def wrong_image(command, source, target, cancelled=None):
        with Image.open(source) as original:
            Image.new('RGB', original.size, 'red').save(
                target, exif=original.info.get('exif', b''),
                icc_profile=original.info.get('icc_profile'))
    monkeypatch.setattr(engine, '_run_variant', wrong_image)
    result = process(photo, Options(replace=True))
    assert result.error and 'Nicio variantă' in result.error
    assert digest(photo) == original
    assert not list(photo.parent.glob('.fxjpeg-*'))


def test_identical_pixels_with_missing_metadata_are_refused(photo, monkeypatch):
    import fxjpeg.engine as engine
    original = digest(photo)
    command = [mozjpeg_path(), '-copy', 'none', '-optimize']
    monkeypatch.setattr(engine, 'lossless_variants', lambda: [('stripped', command)])
    result = process(photo, Options(replace=True))
    assert result.error
    assert digest(photo) == original


def test_one_failed_engine_does_not_discard_valid_candidate(photo, monkeypatch):
    import fxjpeg.engine as engine
    command = [mozjpeg_path(), '-copy', 'all', '-optimize']
    monkeypatch.setattr(engine, 'lossless_variants', lambda: [('unavailable', ['/no/such/engine']), ('valid', command)])
    result = process(photo, Options())
    assert not result.error
    with Image.open(photo) as original, Image.open(result.output) as output:
        assert original.tobytes() == output.tobytes()


def test_cancel_aborts_in_flight_photo(photo, monkeypatch):
    import threading
    import fxjpeg.engine as engine
    original = digest(photo)
    entered = []
    stopped = threading.Event()

    def blocked(command, source, target, cancelled=None):
        entered.append(command)
        # The stop arrives only once the encoder runs: a slow machine cannot beat it.
        threading.Timer(0.2, stopped.set).start()
        while not cancelled():
            time.sleep(.01)
        raise engine.Cancelled('oprit')
    monkeypatch.setattr(engine, '_run_variant', blocked)
    with pytest.raises(engine.Cancelled):
        process(photo, Options(), cancelled=stopped.is_set)
    assert entered, 'the encoder was running when the stop arrived'
    assert digest(photo) == original
    assert not list(photo.parent.glob('.fxjpeg-*'))


def test_bundled_jpegli_tools_are_found():
    from fxjpeg import engine
    assert engine.cjpegli_path() and engine.ssimulacra2_path()


def test_appledouble_files_are_not_photos(photo):
    twin = photo.parent / f'._{photo.name}'
    twin.write_bytes(b'\x00\x05\x16\x07' + b'\0' * 64)
    assert discover([photo.parent]) == [photo]


@pytest.mark.parametrize('mode', ['visual', 'compact'])
def test_lossy_output_is_baseline_420_with_metadata(photo, mode):
    result = process(photo, Options(mode=mode))
    assert not result.error, result.error
    assert result.after < result.before
    with Image.open(result.output) as image:
        assert not image.info.get('progressive')
        assert JpegImagePlugin.get_sampling(image) == 2
        assert image.size == (480, 720) and image.getexif().get(274, 1) == 1
        assert image.getexif()[271] == 'FX Camera' and image.info['icc_profile']


def test_lossy_keeps_camera_and_gps_blocks(tmp_path):
    path = tmp_path / 'gps.jpg'
    exif = Image.Exif()
    exif[274] = 6
    exif[34665] = {33434: 0.5}
    exif[34853] = {1: 'N'}
    Image.effect_noise((600, 400), 40).convert('RGB').save(path, quality=98, exif=exif)
    result = process(path, Options(mode='visual'))
    assert not result.error, result.error
    with Image.open(result.output) as image:
        assert image.getexif().get_ifd(34665)[33434] == 0.5
        assert image.getexif().get_ifd(34853)[1] == 'N'


def test_compact_is_smaller_than_visual(photo):
    assert process(photo, Options(mode='compact')).after < process(photo, Options(mode='visual')).after


def test_orientation_in_xmp_is_not_applied_twice(tmp_path):
    path = tmp_path / 'telefon.jpg'
    exif = Image.Exif()
    exif[274] = 6
    Image.effect_noise((600, 400), 40).convert('RGB').save(
        path, quality=98, exif=exif, xmp=b'<x:xmpmeta tiff:Orientation="6"></x:xmpmeta>')
    result = process(path, Options(mode='visual'))
    assert not result.error, result.error
    with Image.open(result.output) as image:
        assert image.size == (400, 600)
        assert b'Orientation="6"' not in image.info.get('xmp', b'')


@pytest.mark.parametrize('source_mode,expected', [('CMYK', 'RGB'), ('L', 'L')])
def test_lossy_cmyk_and_grayscale(tmp_path, source_mode, expected):
    path = tmp_path / 'a.jpg'
    Image.effect_noise((320, 240), 40).convert(source_mode).save(path, quality=100)
    result = process(path, Options(mode='visual'))
    assert not result.error, result.error
    with Image.open(result.output) as image:
        assert image.mode == expected


def test_no_pixel_copy_survives_a_failed_encode(photo, monkeypatch, tmp_path):
    import fxjpeg.engine as engine
    work = tmp_path / 'tmp'
    work.mkdir()
    monkeypatch.setattr(tempfile, 'tempdir', str(work))
    used = []

    def fail(command, source, *args, **kwargs):
        used.append(source)
        raise OSError('encoder crashed')

    monkeypatch.setattr(engine, '_run_variant', fail)
    assert process(photo, Options(mode='visual')).error
    assert used and used[0].parent.parent == work
    assert not list(work.iterdir())


@pytest.mark.parametrize('mode', ['visual', 'compact'])
def test_lossy_with_diacritics_in_temp_folder(photo, monkeypatch, tmp_path, mode):
    work = tmp_path / 'Ionuț Ștefan'
    work.mkdir()
    monkeypatch.setattr(tempfile, 'tempdir', str(work))
    result = process(photo, Options(mode=mode))
    assert not result.error, result.error


def test_abandoned_pixel_folders_are_removed(photo, monkeypatch, tmp_path):
    work = tmp_path / 'tmp'
    work.mkdir()
    monkeypatch.setattr(tempfile, 'tempdir', str(work))
    stale, fresh, other = work / '.fxjpeg-old', work / '.fxjpeg-new', work / 'altceva'
    for folder in (stale, fresh, other):
        folder.mkdir()
        (folder / 'pixels.ppm').write_bytes(b'x')
    old = time.time() - 7200
    for folder in (stale, other):
        os.utime(folder, (old, old))
    discover([photo.parent / 'nothing-here'])
    assert not stale.exists() and fresh.is_dir() and other.is_dir()


def shrinking_photo(tmp_path):
    """An unoptimized, smooth JPEG: lossless mode shrinks it deterministically."""
    from PIL import ImageDraw
    path = tmp_path / 'peisaj.jpg'
    image = Image.new('RGB', (900, 600))
    draw = ImageDraw.Draw(image)
    for y in range(600):
        draw.line([(0, y), (900, y)], fill=(40 + y % 180, 90 + y % 60, 160 - y % 110))
    image.save(path, quality=97)
    return path


def test_imperceptible_reaches_the_score(tmp_path):
    from fxjpeg import engine
    path = shrinking_photo(tmp_path)
    result = process(path, Options(mode='imperceptible'))
    assert not result.error, result.error
    assert result.after < result.before
    with Image.open(path) as a, Image.open(result.output) as b:
        assert not b.info.get('progressive') and JpegImagePlugin.get_sampling(b) == 2
        a.convert('RGB').save(tmp_path / 'a.ppm')
        b.convert('RGB').save(tmp_path / 'b.ppm')
    out = subprocess.run([engine.ssimulacra2_path(), str(tmp_path / 'a.ppm'), str(tmp_path / 'b.ppm')],
                         capture_output=True, text=True, check=True)
    assert float(out.stdout.split()[-1]) >= 85.0


def test_imperceptible_resizes(tmp_path):
    result = process(shrinking_photo(tmp_path), Options(mode='imperceptible', max_edge=300))
    assert not result.error, result.error
    assert result.status == 'Redimensionat'
    with Image.open(result.output) as image:
        assert image.size == (300, 200) and not image.info.get('progressive')


def test_imperceptible_with_diacritics_in_temp_folder(tmp_path, monkeypatch):
    work = tmp_path / 'Ionuț Ștefan'
    work.mkdir()
    monkeypatch.setattr(tempfile, 'tempdir', str(work))
    result = process(shrinking_photo(tmp_path), Options(mode='imperceptible'))
    assert not result.error, result.error


def test_photo_too_large_for_the_metric_uses_a_fixed_distance(tmp_path, monkeypatch):
    from fxjpeg import engine, lossy
    monkeypatch.setattr(lossy, 'physical_memory', lambda: 1)
    commands, real = [], engine._run_variant

    def spy(command, source, target, cancelled=None, cwd=None):
        commands.append(command)
        real(command, source, target, cancelled, cwd)

    monkeypatch.setattr(engine, '_run_variant', spy)
    result = process(shrinking_photo(tmp_path), Options(mode='imperceptible'))
    assert not result.error, result.error
    assert len(commands) == 1 and commands[0][commands[0].index('-d') + 1] == '0.45'


def test_imperceptible_keeps_the_original_it_cannot_shrink(tmp_path):
    path = tmp_path / 'mic.jpg'
    Image.effect_noise((200, 150), 60).convert('RGB').save(path, quality=30, subsampling=2)
    original = digest(path)
    result = process(path, Options(mode='imperceptible'))
    assert not result.error, result.error
    assert result.status == 'Copie identică' and digest(result.output) == original


def test_cancel_during_search_leaves_nothing(photo, monkeypatch, tmp_path):
    from fxjpeg import engine
    work = tmp_path / 'tmp'
    work.mkdir()
    monkeypatch.setattr(tempfile, 'tempdir', str(work))
    stopped, ran = threading.Event(), []

    def run(command, source, target, cancelled=None, cwd=None):
        ran.append(command)
        stopped.set()
        raise engine.Cancelled('oprit')

    monkeypatch.setattr(engine, '_run_variant', run)
    with pytest.raises(engine.Cancelled):
        process(photo, Options(mode='imperceptible'), cancelled=stopped.is_set)
    assert ran and not list(work.iterdir()) and not list(photo.parent.glob('.fxjpeg-*'))


def test_replace_keeps_a_verified_backup_and_undo_restores_it(tmp_path):
    import fxjpeg.engine as engine
    path = shrinking_photo(tmp_path)
    original = digest(path)
    result = process(path, Options(replace=True))
    assert not result.error, result.error
    assert result.after < result.before
    assert result.backup and result.backup.is_file()
    assert result.backup.parent.name == engine.BACKUP_FOLDER
    assert digest(result.backup) == original
    assert digest(path) != original
    assert discover([tmp_path]) == [path], 'backups are not queued as photos'
    restored, problems = engine.undo_batch([result])
    assert (restored, problems) == (1, [])
    assert digest(path) == original
    assert not result.backup.exists()
    assert not (tmp_path / engine.BACKUP_FOLDER).exists()


def test_undo_refuses_a_photo_changed_after_the_batch(tmp_path):
    import fxjpeg.engine as engine
    path = shrinking_photo(tmp_path)
    original = digest(path)
    result = process(path, Options(replace=True))
    assert result.backup
    path.write_bytes(path.read_bytes() + b' ')
    restored, problems = engine.undo_batch([result])
    assert restored == 0 and problems
    assert result.backup.is_file()
    assert digest(result.backup) == original


def test_replace_is_cancelled_when_the_backup_cannot_be_written(tmp_path):
    import fxjpeg.engine as engine
    path = shrinking_photo(tmp_path)
    original = digest(path)
    (tmp_path / engine.BACKUP_FOLDER).write_text('occupied')
    result = process(path, Options(replace=True))
    assert result.error
    assert digest(path) == original
    assert result.backup is None


def test_copy_mode_writes_no_backup(tmp_path):
    import fxjpeg.engine as engine
    path = shrinking_photo(tmp_path)
    result = process(path, Options())
    assert not result.error, result.error
    assert result.backup is None
    assert not (tmp_path / engine.BACKUP_FOLDER).exists()


def test_parallel_backups_never_share_a_name(tmp_path):
    from fxjpeg import engine
    folder = tmp_path / 'b'
    folder.mkdir()
    (folder / 'a.jpg').write_bytes(b'old')
    with ThreadPoolExecutor(8) as pool:
        names = list(pool.map(lambda i: engine._claim_name(folder, 'a.jpg' if i % 2 else 'a (2).jpg'), range(40)))
    assert len(set(names)) == 40 and (folder / 'a.jpg').read_bytes() == b'old'


def test_backup_uses_a_claimed_name(tmp_path, monkeypatch):
    from fxjpeg import engine
    path = shrinking_photo(tmp_path)
    claimed = []
    real = engine._claim_name
    monkeypatch.setattr(engine, '_claim_name', lambda folder, name: claimed.append(name) or real(folder, name))
    result = process(path, Options(replace=True))
    assert result.backup and claimed == ['peisaj.jpg']


def test_same_names_into_one_folder_are_both_kept(tmp_path):
    target = tmp_path / 'livrare'
    target.mkdir()
    outputs = []
    for sub in ('x', 'y'):
        (tmp_path / sub).mkdir()
        path = shrinking_photo(tmp_path / sub)
        result = process(path, Options(copy_folder=str(target)))
        assert not result.error, result.error
        outputs.append(result.output.name)
    assert outputs == ['peisaj.jpg', 'peisaj (2).jpg']


def test_lossless_without_gain_says_try_visual(photo):
    first = process(photo, Options())
    again = process(first.output, Options())
    assert not again.error and again.after == again.before
    assert again.status == 'Deja optimizat — încearcă Vizual'
    assert again.output.read_bytes() == first.output.read_bytes()
    replaced = process(first.output, Options(replace=True))
    assert replaced.status == 'Deja optimizat — încearcă Vizual' and not replaced.backup


def test_a_candidate_that_cannot_win_is_not_decoded(photo, monkeypatch):
    from fxjpeg import engine
    monkeypatch.setattr(engine, 'lossless_variants', lambda: [('bigger', ['fake'])])
    monkeypatch.setattr(engine, '_run_variant',
                        lambda command, source, target, cancelled=None: target.write_bytes(b'x' * 10_000_000))
    result = process(photo, Options())
    assert not result.error, result.error
    assert result.output.read_bytes() == photo.read_bytes()


CMYK_PROFILE = '/System/Library/ColorSync/Profiles/Generic CMYK Profile.icc'


@pytest.mark.skipif(not os.path.exists(CMYK_PROFILE), reason='no CMYK profile on this system')
@pytest.mark.parametrize('mode', ['imperceptible', 'visual', 'compact'])
def test_cmyk_with_a_profile_keeps_exif_and_xmp(tmp_path, mode):
    path = tmp_path / 'tipar.jpg'
    exif = Image.Exif()
    exif[274] = 6
    exif[315] = 'Autor'
    exif[33432] = '(c) Studio'
    with open(CMYK_PROFILE, 'rb') as handle:
        profile = handle.read()
    Image.effect_noise((600, 400), 40).convert('CMYK').save(
        path, quality=100, exif=exif, icc_profile=profile, xmp=b'<x:xmpmeta><dc:rights>Studio</dc:rights></x:xmpmeta>')
    result = process(path, Options(mode=mode, max_edge=300))
    assert not result.error, result.error
    with Image.open(result.output) as image:
        assert image.mode == 'RGB' and image.size == (200, 300)
        assert image.getexif()[315] == 'Autor' and image.getexif()[33432] == '(c) Studio'
        assert image.getexif().get(274, 1) == 1
        assert b'<dc:rights>Studio</dc:rights>' in image.info['xmp']


def _noise(path, size=(320, 240), mode='RGB'):
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.effect_noise(size, 30).convert(mode).save(path, quality=98)
    return path


def _leftovers(folder):
    return [item.name for item in folder.rglob('.fxjpeg-*')]


def test_read_only_original_is_processed(tmp_path):
    import os
    from fxjpeg.engine import Options, process
    source = _noise(tmp_path / 'a.jpg')
    original = source.read_bytes()
    source.chmod(0o444)
    result = process(source, Options(mode='visual'))
    assert not result.error
    assert os.access(result.output, os.W_OK) and result.after < result.before
    assert source.read_bytes() == original and not _leftovers(tmp_path)


def test_replacing_a_read_only_original_never_raises_or_leaves_files(tmp_path):
    from fxjpeg.engine import BACKUP_FOLDER, Options, process
    source = _noise(tmp_path / 'a.jpg')
    original = source.read_bytes()
    source.chmod(0o444)
    result = process(source, Options(replace=True, mode='visual'))
    assert not _leftovers(tmp_path)
    if result.error:  # Windows refuses to rename over a read-only file
        assert source.read_bytes() == original
        assert not list((tmp_path / BACKUP_FOLDER).glob('*'))
    else:
        assert result.backup.read_bytes() == original


@pytest.mark.skipif(not hasattr(__import__('os'), 'chflags'), reason='locked files are a macOS/BSD feature')
@pytest.mark.parametrize('replace', [False, True])
def test_locked_original_gives_a_result_not_a_crash(tmp_path, replace):
    import os
    import stat
    from fxjpeg.engine import BACKUP_FOLDER, Options, process
    source = _noise(tmp_path / 'a.jpg')
    original = source.read_bytes()
    os.chflags(source, stat.UF_IMMUTABLE)
    try:
        result = process(source, Options(replace=replace, mode='visual'))
        assert source.read_bytes() == original and not _leftovers(tmp_path)
        if replace:  # a locked photo must not be replaced
            assert result.error and not list((tmp_path / BACKUP_FOLDER).glob('*'))
        else:
            assert not result.error and result.output.stat().st_flags & stat.UF_IMMUTABLE == 0
    finally:
        os.chflags(source, 0)


def test_photos_above_pillows_default_limit_are_processed(tmp_path):
    from PIL import Image
    from fxjpeg.engine import Options, process
    source = tmp_path / 'pano.jpg'
    Image.new('L', (15000, 12000), 128).save(source, quality=98)  # 180 MP
    result = process(source, Options(mode='visual'))
    assert not result.error


def test_engine_failure_keeps_the_reason(tmp_path, monkeypatch):
    import subprocess
    from fxjpeg import engine

    def fail(command, *args, **kwargs):
        raise subprocess.CalledProcessError(1, command, stderr='Failed to decode input image')

    monkeypatch.setattr(engine, '_run_variant', fail)
    result = engine.process(_noise(tmp_path / 'a.jpg'), engine.Options(mode='visual'))
    assert 'Failed to decode input image' in result.error


def test_truncated_photo_fails_in_a_lossy_mode_too(tmp_path):
    from fxjpeg.engine import Options, process
    source = _noise(tmp_path / 'a.jpg')
    source.write_bytes(source.read_bytes()[:2000])
    result = process(source, Options(mode='visual'))
    assert result.error and result.output is None and not _leftovers(tmp_path)
