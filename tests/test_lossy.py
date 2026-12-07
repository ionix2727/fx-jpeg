from io import BytesIO
import math
import threading
import time

import pytest
from PIL import Image

from fxjpeg.lossy import (MemoryGate, Metadata, attach_metadata, guided_search, physical_memory,
                          read_iptc, read_segments)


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


def curve(offset, slope=6):
    calls = []

    def measure(distance):
        calls.append(distance)
        return int(100000 / distance), offset - slope * math.log(distance)

    return measure, calls


def test_search_lands_just_above_the_target():
    measure, calls = curve(83.0, slope=10)
    chosen = guided_search(measure)
    assert 85.0 <= 83.0 - 10 * math.log(chosen) <= 86.0
    assert calls[0] == 0.7 and len(calls) == 3


def test_search_gives_up_when_the_target_is_unreachable():
    measure, calls = curve(60.0)
    assert guided_search(measure) is None
    assert len(calls) == len(set(calls)) <= 3 and min(calls) >= 0.15


def test_gate_serialises_oversized_work():
    gate = MemoryGate(100)
    running, peak = [], []

    def work():
        with gate.hold(500):
            running.append(1)
            peak.append(len(running))
            time.sleep(.02)
            running.pop()

    threads = [threading.Thread(target=work) for _ in range(3)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(5)
    assert peak == [1, 1, 1]


def test_gate_lets_small_work_run_together():
    gate = MemoryGate(100)
    both = threading.Barrier(2, timeout=5)
    done = []

    def work():
        with gate.hold(40):
            both.wait()
            done.append(1)

    threads = [threading.Thread(target=work) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(5)
    assert done == [1, 1]


def test_physical_memory_is_read_from_the_system():
    assert 1 << 30 < physical_memory() < 1 << 50
