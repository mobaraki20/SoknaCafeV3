import hashlib,io,json,pathlib,subprocess,sys,zipfile
P=pathlib.Path
r=P(sys.argv[1])
root=P(__file__).parent
manifest=json.loads((root/'source-manifest.json').read_text())
H=lambda b:hashlib.sha256(b).hexdigest()
out=r/'ops'
out.mkdir()
proof=r/'proof'
proof.mkdir()
for name,filename in [('hh','LOCAL-231HH-N08-CONTROLLED-UNIVERSAL-INSTALLABLE.zip'),('jx','PUBLIC-35JX-UPDATE-QA-NOT-INSTALL.zip')]:
    raw=(r/name/filename).read_bytes()
    assert H(raw)==manifest['baselines'][name],name+' wrong original archive'
    z=zipfile.ZipFile(io.BytesIO(raw))
    assert z.testzip() is None
    if name=='hh':
        z=zipfile.ZipFile(io.BytesIO(z.read('artifacts/local/web.zip')))
        rows={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
    else:
        rows={n[8:]:z.read(n) for n in z.namelist() if n.startswith('payload/') and not n.endswith('/')}
    d=out/name
    d.mkdir()
    for n,b in rows.items():
        path=(d/n).resolve()
        assert path.is_relative_to(d.resolve())
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    expected={f['path']:f for f in manifest['files'] if f['group']==name}
    for n,f in expected.items():
        assert (H(rows[n]) if n in rows else None)==f['baseline_sha256'],n
    subprocess.run(['patch','--batch','--forward','--fuzz=0','-p1','-i',str(root.resolve()/(name+'-source.patch'))],cwd=d,check=True)
    target={p.relative_to(d).as_posix():p.read_bytes() for p in d.rglob('*') if p.is_file()}
    assert {n for n in target.keys()|rows.keys() if target.get(n)!=rows.get(n)}==set(expected)
    assert all(H(target[n])==f['target_sha256'] for n,f in expected.items())
    print('PASS exact source replay',name,len(expected))
(proof/'source.json').write_text(json.dumps({'status':'PASS_EXACT_SOURCE_REPLAY','baseline':manifest['baselines'],'scope':'source only, not install'}))
