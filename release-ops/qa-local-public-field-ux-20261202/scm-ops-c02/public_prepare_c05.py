import hashlib,json,os,pathlib,shutil,sys,zipfile
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
r=P(os.environ['RUNNER_TEMP']);base=P('release-ops/qa-local-public-field-ux-20261202/public-exact-ci')
sys.path.insert(0,str(base.resolve()));sys.path.insert(0,str(P('release-ops').resolve()))
from prepare_transition_origin import preservation_contract,b
t=r/'exact-public';q=r/'origin-original';g=r/'gate'
rec=json.loads((t/'source-receipt.json').read_bytes());gate=json.loads((g/'release-decision.json').read_bytes())
assert rec['canonical_unchanged'] and rec['product_bytes_unchanged'] and not rec['delivery_authorized']
assert gate['factory_validated_same_zip'] and not gate['production_authorized'] and set(gate['candidate_zip_sha256'])=={rec['clean_sha256'],rec['update_sha256']}
assert str(gate['factory_gate_run_id'])==os.environ['GITHUB_RUN_ID']==str(gate['producer_run_id'])
c=t/'PUBLIC-35JY-CONTROLLED-CLEAN.zip';u=t/'PUBLIC-35JY-CONTROLLED-UPDATE.zip';o=q/'PUBLIC-35JX-CLEAN-QA-NOT-INSTALL.zip'
for p,h in [(c,rec['clean_sha256']),(u,rec['update_sha256']),(o,rec['origin_zip_sha256'])]:assert H(p.read_bytes())==h and zipfile.ZipFile(p).testzip() is None
old=b.readzip(o.read_bytes());cl=b.readzip(c.read_bytes());uu=b.readzip(u.read_bytes());m=json.loads(uu['manifest.json']);d={n[8:]:v for n,v in uu.items() if n.startswith('payload/')}
assert m['qualification']=='CONTROLLED_OPERATOR_FIELD_ACCEPTANCE_PENDING' and b.managed(cl)==d
origin={'version':old['VERSION.txt'].decode().strip(),'managed_tree_sha256':b.TREE(b.managed(old))}
assert m['compatibility']['supported_baselines']==[origin] and origin==rec['origin']
assert b.TREE(d)==m['target_managed_tree_sha256']==rec['target_tree']
assert {n:v for n,v in old.items() if b.stable(n)}=={n:v for n,v in cl.items() if b.stable(n)}
assert {n:v for n,v in old.items() if b.recovery(n)}=={n:v for n,v in d.items() if b.recovery(n)}
op,tp=preservation_contract(old,d);assert op==tp and len(op['migrations'])==13
if os.environ['QA_ROUTE']=='clean':
 (r/'clean-input.json').write_text(json.dumps({'file':c.name,'sha256':rec['clean_sha256'],'version':m['version'],'migrations':13}))
else:
 scope=r/'origin-fixture';scope.mkdir();shutil.copyfile(o,scope/'origin-clean-fixture.zip')
 proof=dict(scope='C05_CONTROLLED_EXACT_GUARDED_ORIGIN_FIXTURE_ONLY',production_authorized=False,synthetic_only=False,origin=origin,origin_zip_sha256=rec['origin_zip_sha256'],target_file=u.name,target_sha256=rec['update_sha256'],target_version=m['version'],target_tree_sha256=rec['target_tree'],migrations=13,origin_profile=op,target_profile=tp,original_factory_run=int(os.environ['GITHUB_RUN_ID']),original_producer_run=int(os.environ['GITHUB_RUN_ID']),gate_receipt_sha256=H((g/'release-decision.json').read_bytes()))
 (scope/'origin-receipt.json').write_text(json.dumps(proof))
 with open(os.environ['GITHUB_ENV'],'a') as f:f.write('UPDATE_SHA='+rec['update_sha256']+'\n')
print('PASS new exact controlled metadata identity and unchanged preservation contract',flush=True)
