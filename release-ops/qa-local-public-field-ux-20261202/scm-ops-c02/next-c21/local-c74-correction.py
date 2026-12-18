"""New source functionality only. No package authorization or change to frozen 232A."""
import os,pathlib,zipfile,hashlib,subprocess,json
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
r=P(os.environ['RUNNER_TEMP']);here=P(__file__).parent
files=list((r/'exact-232a').rglob('LOCAL-232A-CLEAN-WEB-QA-NOT-INSTALL.zip'));assert len(files)==1
raw=files[0].read_bytes();sha=H(raw);assert sha=='7e4e71e9a76c5253b91d06c9ed4ad0e5581cf1e5b33f5f09233ada2b528178fe'
root=r/'c74-correction-root';web=root/'Web';web.mkdir(parents=True)
with zipfile.ZipFile(files[0]) as z:
 assert z.testzip() is None and all('..' not in P(n).parts and not P(n).is_absolute() for n in z.namelist());z.extractall(web)
d=json.loads((here/'local-c74-consumed-correction-delta.json').read_text())
assert d['base_sha256']==sha
for n,h in d['files'].items():assert (H((web/n).read_bytes()) if (web/n).is_file() else None)==h['before'],n
patch=r/'c74.patch';patch.write_text(d['patch'])
subprocess.run(['git','apply','--check',str(patch)],cwd=web,check=True)
subprocess.run(['git','apply',str(patch)],cwd=web,check=True)
for n,h in d['files'].items():
 assert H((web/n).read_bytes())==h['after'],n
 if n.endswith('.php'):subprocess.run(['php','-l',str(web/n)],check=True)
 if n.endswith('.js'):subprocess.run(['node','--check',str(web/n)],check=True)
out=r/'c74-correction-receipts';out.mkdir()
try:
 result=subprocess.run(['php',str(here/'local-c74-correction-fixture.php'),str(root)],capture_output=True,timeout=240)
 if result.returncode:
  print(result.stderr.decode(errors='replace')[-2500:]);raise RuntimeError('FIXTURE_FAILED')
finally:
 src=root/'c74-correction.json'
 if src.is_file():
  receipt=json.loads(src.read_text());receipt.update(local_clean_sha256=sha,source_commit=os.environ['GITHUB_SHA'],product_files=d['files'],browser_acceptance='NOT_RUN',package_acceptance='NOT_RUN')
  (out/'receipt.json').write_text(json.dumps(receipt,indent=2))
assert receipt['status']=='PASS_C74_SOURCE_CONSUMED_CORRECTION_DB'
print(receipt['status'],len(receipt['checks']))
