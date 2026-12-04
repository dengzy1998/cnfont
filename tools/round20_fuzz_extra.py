"""Fresh-seed round-20 resume corpus; run with PYTHONPATH=src."""
import random, json, hashlib
from pathlib import Path
r=random.Random(3582002)
import tempfile, struct
from cnfont.subsetter import load_font
from cnfont.errors import CnfontError
rejected=0
with tempfile.TemporaryDirectory(prefix='round20-extra-') as folder:
    path=Path(folder)/'random.font'
    for i in range(4096):
        magic=r.choice((b'\x00\x01\x00\x00',b'OTTO',b'ttcf',b'wOFF',b'wOF2'))
        # Mutated font container headers and directories; small bounded buffers.
        data=magic+r.randbytes(i%256)
        path.write_bytes(data)
        try:
            font=load_font(path)
        except CnfontError:
            rejected+=1
        else:
            font.close()
assert rejected==4096, rejected
print(json.dumps({'seed':3582002,'inputs':4096,'unexpected_exceptions':0,'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},indent=2))
