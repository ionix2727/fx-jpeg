from io import BytesIO

import pytest
from PIL import Image

from fxjpeg.lossy import Metadata, attach_metadata, read_iptc, read_segments


def blank_jpeg():
    buffer = BytesIO()
    Image.new('RGB', (16, 16)).save(buffer, 'JPEG')
    data = buffer.getvalue()
    app0 = 4 + int.from_bytes(data[4:6], 'big') if data[2:4] == b'\xff\xe0' else 2
    return data[:2] + data[app0:]          # like cjpegli: no APP0


def photoshop(*resources):
    body = b'Photoshop 3.0\0'
    for number, value in resources:
        body += (b'8BIM' + number.to_bytes(2, 'big') + b'\0\0' + len(value).to_bytes(4, 'big')
                 + value + b'\0' * (len(value) % 2))
    return body


def test_only_iptc_is_taken_from_photoshop_block():
    iptc = 'Ștefan ©'.encode()
    assert read_iptc([(0xED, photoshop((0x040C, b'x' * 900), (0x0404, iptc)))]) == iptc
    assert read_iptc([(0xED, photoshop((0x040C, b'x' * 9)))]) == b''
    assert read_iptc([(0xED, b'Photoshop 3.0\x008BIM\x04\x04')]) == b''


def test_metadata_is_written_back_exactly():
    icc = (b'ICC_PROFILE\0\x01\x02' + b'a' * 100, b'ICC_PROFILE\0\x02\x02' + b'b' * 7)
    extended = (b'http://ns.adobe.com/xmp/extension/\0' + b'z' * 40,)
    meta = Metadata(exif=b'Exif\0\0MM\0*\0\0\0\x08\0\0', xmp=b'<x/>', extended_xmp=extended, icc=icc, iptc=b'abc')
    found = read_segments(attach_metadata(blank_jpeg(), meta))
    assert found[0] == (0xE1, meta.exif)
    assert (0xE1, b'http://ns.adobe.com/xap/1.0/\0<x/>') in found and (0xE1, extended[0]) in found
    assert [body for marker, body in found if marker == 0xE2] == list(icc)
    assert read_iptc(found) == b'abc'
    assert not [marker for marker, _ in found if marker in (0xE0, 0xEE)]


def test_without_exif_a_jfif_header_is_written():
    out = attach_metadata(blank_jpeg(), Metadata())
    assert read_segments(out)[0] == (0xE0, b'JFIF\0\x01\x01\0\0\x01\0\x01\0\0')
    with Image.open(BytesIO(out)) as image:
        image.load()


def test_oversized_segment_is_refused():
    with pytest.raises(ValueError):
        attach_metadata(blank_jpeg(), Metadata(exif=b'Exif\0\0' + b'x' * 70000))
