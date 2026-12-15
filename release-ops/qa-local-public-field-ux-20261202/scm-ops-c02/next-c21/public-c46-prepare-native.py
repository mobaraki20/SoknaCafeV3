"""Pin exact C46 artifact and original JX clean fixture to same-run factory decision."""
import pathlib,json,hashlib,os,sys,shutil,zipfile
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest();r=P(os.environ['RUNNER_TEMP'])
assert os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
sys.path.insert(0,str(P('release-ops/qa-local-public-field-ux-20261202/public-exact-ci').resolve()))
sys.path.insert(0,str(P('release-ops').resolve()))
from prepare_transition_origin import preservation_contract,b
t=r/'exact-public';g=r/'gate';rec=json.loads((t/'source-receipt.json').read_bytes());gate_raw=(g/'release-decision.json').read_bytes();gate=json.loads(gate_raw)
assert rec['source_commit']==os.environ['GITHUB_SHA'] and rec['status']=='EXACT_C43_KC_PAYLOAD_DIRECT_JX_ENVELOPE_QA_ONLY' and rec['all_264_payload_files_unchanged'] and not rec['production_authorized']
run=os.environ['GITHUB_RUN_ID'];assert gate['factory_validated_same_zip'] and not gate['production_authorized'] and str(gate['factory_gate_run_id'])==str(gate['producer_run_id'])==run
o=r/'jx/PUBLIC-35JX-CLEAN-QA-NOT-INSTALL.zip';u=t/rec['target_file'];oh='080d62d0288afa345754bd891a0f356b437bf8839bd1c1949a2b7cebc5756cae';uh=rec['target_sha256']
assert rec['origin_zip_sha256']==oh and gate['candidate_zip_sha256']==[uh]
for p,h in [(u,uh),(o,oh)]:assert H(p.read_bytes())==h and zipfile.ZipFile(p).testzip() is None
old=b.readzip(o.read_bytes());uu=b.readzip(u.read_bytes());m=json.loads(uu['manifest.json']);d={n[8:]:v for n,v in uu.items() if n.startswith('payload/')};origin={'version':old['VERSION.txt'].decode().strip(),'managed_tree_sha256':b.TREE(b.managed(old))}
assert m['compatibility']['supported_baselines']==[origin] and origin==rec['origin'] and b.TREE(d)==m['target_managed_tree_sha256']==rec['target_tree_sha256']=='a9baf698c90f71f5db5cf9dce28f823d0914b53fc3e70798b9f0e26ed83a6291'
op,tp=preservation_contract(old,d);assert op==tp==rec['origin_profile']==rec['target_profile'] and len(op['migrations'])==13
scope=r/'origin-fixture';scope.mkdir();shutil.copyfile(o,scope/'origin-clean-fixture.zip')
proof=dict(scope='C07_CONTROLLED_EXACT_GUARDED_ORIGIN_FIXTURE_ONLY',scope_extension='C46 exact JX to exact KC product payload',production_authorized=False,synthetic_only=False,origin=origin,origin_zip_sha256=oh,target_file=u.name,target_sha256=uh,target_version=m['version'],target_tree_sha256=rec['target_tree_sha256'],migrations=13,origin_profile=op,target_profile=tp,original_factory_run=int(run),original_producer_run=int(run),gate_receipt_sha256=H(gate_raw))
(scope/'origin-receipt.json').write_text(json.dumps(proof))
with open(os.environ['GITHUB_ENV'],'a') as f:f.write('UPDATE_SHA='+uh+'\n')
print('PASS exact JX and C46 same-run factory decision')
