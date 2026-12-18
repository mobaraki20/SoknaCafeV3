import os,json,pathlib,zipfile,hashlib,subprocess
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
r=P(os.environ['RUNNER_TEMP']);here=P(__file__).resolve().parent
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
z=list((r/'exact-hn5').rglob('LOCAL-231HN5-CLEAN-WEB-QA-NOT-INSTALL.zip'));assert len(z)==1
raw=z[0].read_bytes();assert H(raw)=='612c8de0a9f928b1e759019035090773bf33fa21c6c1668086889e32db644475'
root=r/'c70-f06-root';web=root/'Web';web.mkdir(parents=True)
with zipfile.ZipFile(z[0]) as q:
 assert q.testzip() is None and all('..' not in P(n).parts and not P(n).is_absolute() for n in q.namelist());q.extractall(web)
f06=json.loads((here/'local-c70-f06-delta.json').read_text());f07=json.loads((here/'local-field-account-delta.json').read_text())
for delta in (f06,f07):
 assert delta['base_sha256']==H(raw)
 for n,h in delta['files'].items():assert (H((web/n).read_bytes()) if (web/n).is_file() else None)==h['before'],n
for name,delta in [('f06',f06),('f07',f07)]:
 patch=r/(name+'.patch');patch.write_text(delta['patch'])
 subprocess.run(['git','apply','--check',str(patch)],cwd=web,check=True)
 subprocess.run(['git','apply',str(patch)],cwd=web,check=True)
 if name=='f06':
  for n,h in delta['files'].items():assert H((web/n).read_bytes())==h['after'],n
assert b'data-account-consumption-rows' in (web/'public/staff-consumption/index.php').read_bytes()
assert b'daily_quantity_limit' in (web/'public/staff-consumption/index.php').read_bytes()
for n in set(f06['files'])|set(f07['files']):
 if n.endswith('.php'):subprocess.run(['php','-l',str(web/n)],check=True)
 if n.endswith('.js'):subprocess.run(['node','--check',str(web/n)],check=True)
out=r/'c70-f06-receipt';out.mkdir()
(out/'combined-source-pins.json').write_text(json.dumps({n:H((web/n).read_bytes()) for n in set(f06['files'])|set(f07['files'])},sort_keys=True,indent=2))
q=subprocess.run(['php',str(here/'local-c70-f06-fixture.php'),str(root)],capture_output=True,timeout=240)
if q.returncode:print(q.stderr.decode(errors='replace')[-3000:]);raise RuntimeError('F06_FIXTURE_FAILED')
d=json.loads(q.stdout);assert d['status']=='PASS_F06_DAILY_RULES_DB_SOURCE_ONLY' and all(d['checks'].values());(out/'receipt.json').write_text(json.dumps(d,indent=2));print(d['status'])
