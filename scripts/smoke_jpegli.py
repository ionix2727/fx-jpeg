"""Prove the built jpegli tools work on this OS: python scripts/smoke_jpegli.py CJPEGLI SSIMULACRA2.

Exit code 0 from the encoder is not enough: on Windows a stream left in text mode
writes a corrupted JPEG without failing, and a non-ASCII folder can break paths.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

cjpegli, ssimulacra2 = (str(Path(p).resolve()) for p in sys.argv[1:3])
options = ['-d', '1.5', '-p', '0', '--chroma_subsampling=420', '--quiet']
with tempfile.TemporaryDirectory(prefix='Ionuț Ștefan ') as folder:
    work = Path(folder)
    Image.effect_noise((321, 203), 60).convert('RGB').save(work / 'ref.ppm')
    with (work / 'ref.ppm').open('rb') as source, (work / 'stream.jpg').open('wb') as target:
        subprocess.run([cjpegli, '-', '-', *options], stdin=source, stdout=target, check=True)
    subprocess.run([cjpegli, 'ref.ppm', 'named.jpg', *options], cwd=work, check=True)
    if (work / 'stream.jpg').read_bytes() != (work / 'named.jpg').read_bytes():
        sys.exit('cjpegli writes different bytes through streams')
    with Image.open(work / 'stream.jpg') as image:
        image.load()
        if image.size != (321, 203) or image.info.get('progressive'):
            sys.exit('cjpegli output is not the expected baseline JPEG')
        image.save(work / 'dec.ppm')
    score = subprocess.run([ssimulacra2, 'ref.ppm', 'dec.ppm'], cwd=work, capture_output=True,
                           text=True, check=True).stdout.split()
    if not 0 < float(score[-1]) <= 100:
        sys.exit(f'ssimulacra2 gave an impossible score: {score}')
print('jpegli tools OK')
