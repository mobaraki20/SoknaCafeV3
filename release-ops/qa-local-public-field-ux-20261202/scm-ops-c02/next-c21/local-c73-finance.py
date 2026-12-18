"""C73 exact frozen Local Web; only new cancellation and financial rollback cases."""
import os,pathlib,zipfile,hashlib,subprocess,json
P=pathlib.Path
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
r=P(os.environ['RUNNER_TEMP']);here=P(__file__).parent
files=list((r/'exact-232a').rglob('LOCAL-232A-CLEAN-WEB-QA-NOT-INSTALL.zip'));assert len(files)==1
raw=files[0].read_bytes();sha=hashlib.sha256(raw).hexdigest();assert sha=='7e4e71e9a76c5253b91d06c9ed4ad0e5581cf1e5b33f5f09233ada2b528178fe'
root=r/'c73-finance-root';web=root/'Web';web.mkdir(parents=True)
with zipfile.ZipFile(files[0]) as z:
 assert z.testzip() is None and all('..' not in P(n).parts and not P(n).is_absolute() for n in z.namelist())
 z.extractall(web)
out=r/'c73-finance-receipts';out.mkdir()
try:
 result=subprocess.run(['php',str(here/'local-c73-finance-fixture.php'),str(root)],capture_output=True,timeout=240)
 if result.returncode:
  print(result.stderr.decode(errors='replace')[-2500:]);raise RuntimeError('FIXTURE_FAILED')
finally:
 src=root/'c73-financial-regression.json'
 if src.is_file():
  receipt=json.loads(src.read_text());receipt.update(local_clean_sha256=sha,source_commit=os.environ['GITHUB_SHA'])
  (out/'receipt.json').write_text(json.dumps(receipt,indent=2))
assert receipt['status']=='PASS_C73_EXACT_232A_FINANCIAL_ROLLBACK_AND_NORMAL_CANCELLATION'
print(receipt['status'],len(receipt['checks']))
