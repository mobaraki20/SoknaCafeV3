# Reuse historical native harness with a new exact input adapter. No package writes.
import hashlib,json,os,pathlib,shutil,sys,zipfile
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
r=P(os.environ['RUNNER_TEMP']);base=P('release-ops/qa-local-public-field-ux-20261202/public-exact-ci')
sys.path.insert(0,str(base.resolve()))
sys.path.insert(0,str(P('release-ops').resolve()))
from prepare_transition_origin import preservation_contract,b
t=r/'exact-public';q=r/'origin-original';g=r/'gate'
c=t/'PUBLIC-35JY-SCM-OPS-C03-CLEAN-QA-NOT-INSTALL.zip'
u=t/'PUBLIC-35JY-SCM-OPS-C03-UPDATE-QA-NOT-INSTALL.zip'
o=q/'PUBLIC-35JX-CLEAN-QA-NOT-INSTALL.zip'
pins={c:'d642343d499305c01dc1a09eb34f4592575a43f73c239f89400964a649c20456',u:'ae88fb5a074638482b52160b4b941c360453ccecf773f65c7bab5322c3370c1a',o:'080d62d0288afa345754bd891a0f356b437bf8839bd1c1949a2b7cebc5756cae'}
for p,h in pins.items():assert H(p.read_bytes())==h and zipfile.ZipFile(p).testzip() is None
gate=json.loads((g/'release-decision.json').read_bytes());assert gate['factory_validated_same_zip'] and not gate['production_authorized'] and not gate['operator_package_created']
assert str(gate['producer_run_id'])=='48897190045' and str(gate['factory_gate_run_id'])=='48897360216' and set(gate['candidate_zip_sha256'])=={pins[c],pins[u]}
rec=json.loads((t/'source-receipt.json').read_bytes());assert rec['status']=='QA_ONLY_NOT_INSTALL' and rec['production_authorized'] is False
assert {x['sha256'] for x in rec['packages']}=={pins[c],pins[u]}
def files(p):
 with zipfile.ZipFile(p) as z:return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}
old=files(o);cl=files(c);uu=files(u);m=json.loads(uu['manifest.json']);d={n[8:]:v for n,v in uu.items() if n.startswith('payload/')}
assert m['qualification']=='QA_ONLY_NOT_INSTALL' and b.managed(cl)==d
origin={'version':old['VERSION.txt'].decode().strip(),'managed_tree_sha256':b.TREE(b.managed(old))}
assert m['compatibility']['supported_baselines']==[origin] and origin==rec['origin']
assert b.TREE(d)==m['target_managed_tree_sha256']
assert {n:v for n,v in old.items() if b.stable(n)}=={n:v for n,v in cl.items() if b.stable(n)}
assert {n:v for n,v in old.items() if b.recovery(n)}=={n:v for n,v in d.items() if b.recovery(n)}
op,tp=preservation_contract(old,d);assert op==tp and len(op['migrations'])==13
if os.environ['QA_ROUTE']=='clean':
 (r/'clean-input.json').write_text(json.dumps({'file':c.name,'sha256':pins[c],'version':m['version'],'migrations':13}))
else:
 scope=r/'origin-fixture';scope.mkdir();shutil.copyfile(o,scope/'origin-clean-fixture.zip')
 proof=dict(scope='C04_EXACT_GUARDED_ORIGIN_FIXTURE_ONLY',production_authorized=False,synthetic_only=False,origin=origin,origin_zip_sha256=pins[o],target_file=u.name,target_sha256=pins[u],target_version=m['version'],target_tree_sha256=m['target_managed_tree_sha256'],migrations=13,origin_profile=op,target_profile=tp,original_factory_run=48897360216,original_producer_run=48897190045,gate_receipt_sha256=H((g/'release-decision.json').read_bytes()))
 (scope/'origin-receipt.json').write_text(json.dumps(proof))
print('PASS exact original C03 input pins, factory decision, full origin/target preservation contract',flush=True)
