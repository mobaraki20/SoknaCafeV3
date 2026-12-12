# Source integration QA only: never falsify clean identity, bypass setup
# verification or claim that this is a native update/package acceptance.
import pathlib,os,sys,json,hashlib,shutil
r=pathlib.Path(os.environ['RUNNER_TEMP'])/'next-c21'
assert os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and (r/'.disposable-gate').is_file()
manifest=pathlib.Path(__file__).with_name('next-source-manifest.json')
rows=[x for x in json.loads(manifest.read_text()) if x['component']=='KA']
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
identity=r/'KA/tools/clean-install-identity-v1.json'
assert H(identity)==H(r/'base/KA/tools/clean-install-identity-v1.json')
if sys.argv[1]=='baseline':
 assert not (r/'KA/config.php').exists()
 for x in rows:
  p=r/'KA'/x['path'];base=r/'base/KA'/x['path'];held=r/'candidate-ka'/x['path']
  assert H(p)==x['after_sha256'] and H(base)==x['before_sha256']
  held.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,held);shutil.copy2(base,p)
 print('PASS exact original clean source retained for native setup')
elif sys.argv[1]=='candidate':
 assert (r/'KA/config.php').is_file() and (r/'KA/install.lock').is_file()
 for x in rows:
  p=r/'KA'/x['path'];held=r/'candidate-ka'/x['path']
  assert H(p)==x['before_sha256'] and H(held)==x['after_sha256']
  shutil.copy2(held,p);assert H(p)==x['after_sha256']
 print('PASS exact C21 next source overlay on disposable paired installation; NOT UPDATE ACCEPTANCE')
else:raise AssertionError('unsupported mode')
