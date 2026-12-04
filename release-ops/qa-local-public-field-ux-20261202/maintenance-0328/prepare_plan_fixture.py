#!/usr/bin/env python3
import pathlib,zipfile,io,hashlib,sys,shutil
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
root=P(sys.argv[1]);root.mkdir()
for name,archive,sha in [('HB',sys.argv[2],'25bfd1ba2bb00bdbf0ebbdb3f6c9690ef8d2e368c1f778be779bb5f7c6a854cf'),('GF',sys.argv[3],'5cbff0e01129ae2c3bc2d4c3b5d55e5a42157f036923c95bbdeafbcf4424ecda'),('HG',sys.argv[4],'246ee20bc2e6e9ef9263056b10c87a89be70a34005432736323e9a37d7588b59')]:
    raw=P(archive).read_bytes();assert H(raw)==sha
    if name!='HG':
        with zipfile.ZipFile(io.BytesIO(raw)) as z:raw=z.read('artifacts/local/web.zip')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        d=root/name/'database/migrations';d.mkdir(parents=True)
        for n in z.namelist():
            if n.startswith('database/migrations/') and n.endswith('.sql'):
                assert len(P(n).parts)==3;(d/P(n).name).write_bytes(z.read(n))
for n in ('partial','wrong-noop','other-change','removed','earlier-add'):shutil.copytree(root/'HG',root/n)
def d(n):return root/n/'database/migrations'
s='0079_cafe_staff_initial_accounts.sql'
(d('partial')/s).write_bytes((d('HB')/s).read_bytes())
(d('wrong-noop')/s).write_bytes(b'SELECT 2;\n')
other=sorted(d('other-change').glob('*.sql'))[0]
other.write_bytes(other.read_bytes()+b'\n')
(d('removed')/s).unlink()
(d('earlier-add')/'0000_not_allowed.sql').write_bytes(b'SELECT 1;\n')
print('Exact catalog fixtures prepared; no SQL values exported')
