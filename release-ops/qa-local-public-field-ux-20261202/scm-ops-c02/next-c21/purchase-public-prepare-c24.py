"""Pin exact existing factory decision and reuse native guarded Public harness."""
import pathlib,json,hashlib,os,sys,shutil,zipfile
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
r=P(os.environ['RUNNER_TEMP']);assert os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
sys.path.insert(0,str(P('release-ops/qa-local-public-field-ux-20261202/public-exact-ci').resolve()))
sys.path.insert(0,str(P('release-ops').resolve()))
from prepare_transition_origin import preservation_contract,b
t=r/'exact-public';q=r/'origin-original';g=r/'gate'
rec=json.loads((t/'source-receipt.json').read_bytes());gate=json.loads((g/'release-decision.json').read_bytes())
assert rec['source_commit']=='a569437a2bd6e6d5696891320dc02b697f77c1c8' and rec['status']=='EXACT_PURCHASE_CANDIDATE_PENDING_NATIVE' and rec['notification_changes'] is False
assert gate['factory_validated_same_zip'] and not gate['production_authorized'] and str(gate['factory_gate_run_id'])==str(gate['producer_run_id'])=='49089998303'
c=t/'PUBLIC-35KB-PURCHASE-CLEAN-QA-NOT-INSTALL.zip';u=t/'PUBLIC-35KB-PURCHASE-UPDATE-QA-NOT-INSTALL.zip';o=q/'PUBLIC-35KA-C07-CONTROLLED-CLEAN-PENDING-RECEIPT.zip'
ch='1dff5bd7d58e07000c17cfc323f936d2da8d692aeed6744337ddde4254d9ab24';uh='18ceb63cc30853ac0f725634c2c437b19b9bb615682cbf5c220d62fecd8d010c';oh='b5cd81529f59b4ef2e86408dadbc601a6c2b62f7ed739e82cc7912d3ded84d5a'
assert set(gate['candidate_zip_sha256'])=={ch,uh}
for p,h in [(c,ch),(u,uh),(o,oh)]:assert H(p.read_bytes())==h and zipfile.ZipFile(p).testzip() is None
old=b.readzip(o.read_bytes());cl=b.readzip(c.read_bytes());uu=b.readzip(u.read_bytes());m=json.loads(uu['manifest.json']);d={n[8:]:v for n,v in uu.items() if n.startswith('payload/')}
origin={'version':old['VERSION.txt'].decode().strip(),'managed_tree_sha256':b.TREE(b.managed(old))}
assert m['qualification']=='CONTROLLED_OPERATOR_FIELD_ACCEPTANCE_PENDING' and b.managed(cl)==d
assert m['compatibility']['supported_baselines']==[origin] and origin==rec['origin']
assert b.TREE(d)==m['target_managed_tree_sha256']==rec['target_tree']
assert sorted(n for n in set(cl)|set(old) if cl.get(n)!=old.get(n))==rec['changed_paths']
assert {n:v for n,v in old.items() if b.stable(n)}=={n:v for n,v in cl.items() if b.stable(n)}
assert {n:v for n,v in old.items() if b.recovery(n)}=={n:v for n,v in d.items() if b.recovery(n)}
op,tp=preservation_contract(old,d);assert op==tp and len(op['migrations'])==13
if os.environ['QA_ROUTE']=='clean':
 (r/'clean-input.json').write_text(json.dumps({'file':c.name,'sha256':ch,'version':m['version'],'migrations':13}))
else:
 scope=r/'origin-fixture';scope.mkdir();shutil.copyfile(o,scope/'origin-clean-fixture.zip')
 proof=dict(scope='C07_CONTROLLED_EXACT_GUARDED_ORIGIN_FIXTURE_ONLY',scope_extension='C24 exact KB purchase from KA',production_authorized=False,synthetic_only=False,origin=origin,origin_zip_sha256=oh,target_file=u.name,target_sha256=uh,target_version=m['version'],target_tree_sha256=rec['target_tree'],migrations=13,origin_profile=op,target_profile=tp,original_factory_run=49089998303,original_producer_run=49089998303,gate_receipt_sha256=H((g/'release-decision.json').read_bytes()))
 (scope/'origin-receipt.json').write_text(json.dumps(proof))
 with open(os.environ['GITHUB_ENV'],'a') as f:f.write('UPDATE_SHA='+uh+'\n')
print('PASS exact KB source, same-ZIP gate, KA origin and unchanged preservation contract',flush=True)
