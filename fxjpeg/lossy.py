"""Lossy modes: jpegli encodes bare pixels, and the photo's metadata is written back."""
from dataclasses import dataclass

# Leftovers of an interrupted run carry this prefix. Never import engine from here.
TEMP_PREFIX = '.fxjpeg-'
_PHOTOSHOP = b'Photoshop 3.0\0'
_XMP = b'http://ns.adobe.com/xap/1.0/\0'
_JFIF = b'JFIF\0\x01\x01\0\0\x01\0\x01\0\0'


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
