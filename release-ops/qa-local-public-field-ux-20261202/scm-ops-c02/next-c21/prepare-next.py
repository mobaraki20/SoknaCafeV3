import pathlib,zipfile,io,hashlib,subprocess,json,os,shutil
r=pathlib.Path(os.environ['RUNNER_TEMP']);work=r/'next-c21';work.mkdir()
h=lambda b:hashlib.sha256(b).hexdigest()
here=pathlib.Path('release-ops/qa-local-public-field-ux-20261202/scm-ops-c02/next-c21')
for host,src,sha in [('HK',r/'hk/LOCAL-231HK-C07-UPDATE-QA-NOT-INSTALL.zip','62dcfce9f79080acfb9fafe4906c211e42fbd38c1f86f477cacf3d89eb699c3b'),('KA',r/'ka/PUBLIC-35KA-C07-CONTROLLED-CLEAN-PENDING-RECEIPT.zip','b5cd81529f59b4ef2e86408dadbc601a6c2b62f7ed739e82cc7912d3ded84d5a')]:
 raw=src.read_bytes();assert h(raw)==sha;z=zipfile.ZipFile(io.BytesIO(raw))
 if host=='HK':z=zipfile.ZipFile(io.BytesIO(z.read('artifacts/local/web.zip')));assert h(z.fp.getvalue())=='5947b363f1973c51cfe81c8624ed71e5d2d356ceb9c52f7c341c0808eb3d3c55'
 assert z.testzip() is None
 z.extractall(work/'base'/host);shutil.copytree(work/'base'/host,work/host)
 rows=[x for x in json.loads((here/'next-source-manifest.json').read_text()) if x['component']==host]
 for x in rows:
  p=work/host/x['path'];assert (h(p.read_bytes()) if p.is_file() else None)==x['before_sha256']
 subprocess.run(['patch','--batch','--fuzz=0','-p1','-d',str(work/host)],input=(here/f'next-{host}.patch').read_bytes(),check=True)
 for x in rows:
  p=work/host/x['path'];assert h(p.read_bytes())==x['after_sha256']
  if p.suffix=='.php':subprocess.run(['php','-l',str(p)],check=True)
  if p.suffix=='.js':subprocess.run(['node','--check',str(p)],check=True)
 assert h(src.read_bytes())==sha
proof=r/'next-proof';proof.mkdir();(proof/'source-receipt.json').write_text(json.dumps({'status':'PASS_EXACT_PATCH_APPLICATION','source_commit':os.environ['GITHUB_SHA'],'rows':json.loads((here/'next-source-manifest.json').read_text()),'financial_baseline_zips_unchanged':True,'installable_package':False},indent=2))
