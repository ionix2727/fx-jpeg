"""Lossy modes: jpegli encodes bare pixels, and the photo's metadata is written back."""
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import shutil
import tempfile
import time

from PIL import Image, ImageCms, ImageOps

# Leftovers of an interrupted run carry this prefix. Never import engine from here.
TEMP_PREFIX = '.fxjpeg-'
_PHOTOSHOP = b'Photoshop 3.0\0'
_XMP = b'http://ns.adobe.com/xap/1.0/\0'
_JFIF = b'JFIF\0\x01\x01\0\0\x01\0\x01\0\0'
_EXTENDED_XMP = b'http://ns.adobe.com/xmp/extension/\0'
# jpegli distance: lower keeps more detail.
DISTANCES = {'visual': 1.5, 'compact': 2.5}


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
    exif = image.getexif()
    # Remove stale embedded thumbnails and dimension fields after resizing.
    if resized:
        for tag in (256, 257, 40962, 40963):
            if tag in exif:
                del exif[tag]
        if 34665 in exif:
            nested = exif.get_ifd(34665)
            nested[40962], nested[40963] = image.size
    meta = Metadata(exif=exif.tobytes() if len(exif) else b'', xmp=image.info.get('xmp', b''),
                    extended_xmp=tuple(body for marker, body in segments
                                       if marker == 0xE1 and body.startswith(_EXTENDED_XMP)),
                    icc=icc, iptc=read_iptc(segments))
    return Prepared(image, meta, resized)


def encode_lossy(source, target, mode, max_edge, report, cancelled, run, cjpegli, ssimulacra2=None):
    """Write the lossy result to target; returns (resized, reencoded, size).

    run(command, stdin_file, stdout_file, cancelled, cwd) is the engine's process runner.
    """
    report(0.2, 'Redimensionez și recodez')
    prepared = prepare(source, max_edge)
    # An uncompressed copy of the photo: system temp, removed on every way out.
    folder = Path(tempfile.mkdtemp(prefix=TEMP_PREFIX))
    try:
        pixels = folder / ('pixels.pgm' if prepared.image.mode == 'L' else 'pixels.ppm')
        prepared.image.save(pixels)
        candidate = folder / 'out.jpg'
        run([cjpegli, '-', '-', '-d', str(DISTANCES[mode]), '-p', '0', '--chroma_subsampling=420', '--quiet'],
            pixels, candidate, cancelled)
        target.write_bytes(attach_metadata(candidate.read_bytes(), prepared.meta))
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
