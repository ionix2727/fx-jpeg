import hashlib
import os
import time
import pytest
from PIL import Image, ImageCms
from fxjpeg.engine import Options, process, discover, OUTPUT_FOLDER, jpegtran_path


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
    assert jpegtran_path(), 'jpegtran is required for integration tests'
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
    assert len(variants) == 3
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
    command = [jpegtran_path(), '-copy', 'none', '-optimize']
    monkeypatch.setattr(engine, 'lossless_variants', lambda: [('stripped', command)])
    result = process(photo, Options(replace=True))
    assert result.error
    assert digest(photo) == original


def test_one_failed_engine_does_not_discard_valid_candidate(photo, monkeypatch):
    import fxjpeg.engine as engine
    command = [jpegtran_path(), '-copy', 'all', '-optimize']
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
    def blocked(command, source, target, cancelled=None):
        entered.append(command)
        while not cancelled():
            time.sleep(.01)
        raise engine.Cancelled('oprit')
    monkeypatch.setattr(engine, '_run_variant', blocked)
    stopped = threading.Event()
    threading.Timer(0.2, stopped.set).start()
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


def test_visual_mode_shrinks_within_a_measured_fidelity_floor(tmp_path):
    import fxjpeg.engine as engine
    from PIL import ImageDraw
    source = tmp_path / 'mare.jpg'
    image = Image.new('RGB', (1600, 1100))
    draw = ImageDraw.Draw(image)
    for y in range(0, 1100, 6):
        draw.line([(0, y), (1600, y)], fill=(60 + y % 160, 90 + y % 120, 140))
    for i in range(40):
        x, y = 40 + i * 37, 30 + i * 23
        draw.ellipse([x, y, x + 260, y + 200], fill=(200 - i * 4, 120 + i, 90))
    image.save(source, 'JPEG', quality=95, subsampling=0, progressive=True)
    result = process(source, Options(mode='visual'))
    assert not result.error, result.error
    assert result.after < result.before * 0.75, (result.before, result.after)
    with Image.open(source) as before, Image.open(result.output) as after:
        before.load()
        after.load()
        assert engine._psnr(before, after) >= engine.VISUAL_PSNR_FLOOR


def test_compact_mode_shrinks_further_than_visual(tmp_path):
    import shutil
    import fxjpeg.engine as engine
    from PIL import ImageDraw
    source = tmp_path / 'textura.jpg'
    image = Image.new('RGB', (1600, 1100))
    draw = ImageDraw.Draw(image)
    for y in range(0, 1100, 5):
        draw.line([(0, y), (1600, y)], fill=(70 + y % 140, 100 + y % 100, 130))
    for i in range(60):
        draw.line([(i * 26, 0), (1600 - i * 20, 1100)], fill=(i * 4, 200 - i * 2, 80))
    image.save(source, 'JPEG', quality=92, subsampling=2, progressive=True)
    twin = tmp_path / 'textura-copie.jpg'
    shutil.copyfile(source, twin)
    visual = process(source, Options(mode='visual'))
    compact = process(twin, Options(mode='compact'))
    assert not visual.error, visual.error
    assert not compact.error, compact.error
    assert compact.after < visual.after, (visual.after, compact.after)
    with Image.open(twin) as before, Image.open(compact.output) as after:
        before.load()
        after.load()
        assert engine._psnr(before, after) >= engine.COMPACT_PSNR_FLOOR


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
