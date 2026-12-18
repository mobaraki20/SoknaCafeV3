"""Pin exact C46 artifact and original JX clean fixture to same-run factory decision."""
import pathlib,json,hashlib,os,sys,shutil,zipfile
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest();r=P(os.environ['RUNNER_TEMP'])
assert os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
sys.path.insert(0,str(P('release-ops/qa-local-public-field-ux-20261202/public-exact-ci').resolve()))
sys.path.insert(0,str(P('release-ops').resolve()))
from prepare_transition_origin import preservation_contract,b
t=r/'exact-public';g=r/'gate';rec=json.loads((t/'source-receipt.json').read_bytes());gate_raw=(g/'release-decision.json').read_bytes();gate=json.loads(gate_raw)
next_c=os.getenv('QA_FIELD_SUCCESSOR')=='36C'
next_b=os.getenv('QA_FIELD_SUCCESSOR')=='36B'
successor=os.getenv('QA_FIELD_SUCCESSOR')=='36A'
expected_source='4103282a087afdf0813d253fc5c4f87de3ed3579' if next_c else 'e48b2edb48fb4dadbfd99a9401f735b17e536832' if next_b else 'f5ee97d781051bdd89e9ad7291e1b4ef4e2c4ee0' if successor else '6ff2614189ddfab39dda782004bea0f8cf5b4ca6'
assert rec['source_commit']==expected_source and rec['status']==('EXACT_FIELD_36C_PAYLOAD_DIRECT_JX_ENVELOPE_QA_ONLY' if next_c else 'EXACT_FIELD_36B_PAYLOAD_DIRECT_JX_ENVELOPE_QA_ONLY' if next_b else 'EXACT_FIELD_36A_PAYLOAD_DIRECT_JX_ENVELOPE_QA_ONLY' if successor else 'EXACT_FIELD_KF_PAYLOAD_DIRECT_JX_ENVELOPE_QA_ONLY') and rec['migration_count']==13 and len(rec['product_changes'])==(12 if next_c else 4 if next_b else 3 if successor else 12) and not rec['production_authorized']
if successor:assert rec['display_version']=='36A' and rec['target_version']=='3.0.0-g3.6-workspace.36a' and rec['clean_sha256']=='05f65315f9fbb23ac57930dc6861d7afcb50d9eea7245b65b4999fcb6d11f063' and rec['base_update_sha256']=='7509c2a75a669d8aab59ae718aaf238cb2fe399b7a2531da26e8027e7fed1cc1'
if next_b:assert rec['display_version']=='36B' and rec['target_version']=='3.0.0-g3.6-workspace.36b' and rec['clean_sha256']=='67f3ae388b2a1ce1a950d04b9388af198ce8490869fc70e4394074645a69873c' and rec['base_update_sha256']=='8118b1a0686bc5f83ee332bfecfedd4667a4aac7f96628d4de1d90eee7bd8ec6'
if next_c:assert rec['display_version']=='36C' and rec['target_version']=='3.0.0-g3.6-workspace.36c' and rec['clean_sha256']=='e4bf2734d2f7f6fd4910aae670753e42ce5a749d26fa8d4f8f48f3fa0bf1e2df' and rec['base_update_sha256']=='6fe8d723c1cdc52567b5baa70c306b8bc384ec168f2bd4b0dfa4ea7b3d15f56f'
run='50326333842' if next_c else '50298592703' if next_b else '50290624248' if successor else '50245464837';assert gate['factory_validated_same_zip'] and not gate['production_authorized'] and str(gate['factory_gate_run_id'])==str(gate['producer_run_id'])==run
o=r/'jx/PUBLIC-35JX-CLEAN-QA-NOT-INSTALL.zip';u=t/rec['target_file'];oh='080d62d0288afa345754bd891a0f356b437bf8839bd1c1949a2b7cebc5756cae';uh=rec['target_sha256'];assert uh==('864f77defb6b56210996aa9303fbc1119881a6a7b3db0f88cf46b8d9bb69a821' if next_c else '6fe8d723c1cdc52567b5baa70c306b8bc384ec168f2bd4b0dfa4ea7b3d15f56f' if next_b else '8118b1a0686bc5f83ee332bfecfedd4667a4aac7f96628d4de1d90eee7bd8ec6' if successor else '7509c2a75a669d8aab59ae718aaf238cb2fe399b7a2531da26e8027e7fed1cc1')
assert rec['origin_zip_sha256']==oh and set(gate['candidate_zip_sha256'])=={uh,rec['clean_sha256']}
for p,h in [(u,uh),(o,oh)]:assert H(p.read_bytes())==h and zipfile.ZipFile(p).testzip() is None
old=b.readzip(o.read_bytes());uu=b.readzip(u.read_bytes());m=json.loads(uu['manifest.json']);d={n[8:]:v for n,v in uu.items() if n.startswith('payload/')};origin={'version':old['VERSION.txt'].decode().strip(),'managed_tree_sha256':b.TREE(b.managed(old))}
assert m['compatibility']['supported_baselines']==[origin] and origin==rec['origin'] and b.TREE(d)==m['target_managed_tree_sha256']==rec['target_tree_sha256']
op,tp=preservation_contract(old,d);assert op==tp==rec['origin_profile']==rec['target_profile'] and len(op['migrations'])==13
scope=r/'origin-fixture';scope.mkdir();shutil.copyfile(o,scope/'origin-clean-fixture.zip')
proof=dict(scope='C07_CONTROLLED_EXACT_GUARDED_ORIGIN_FIXTURE_ONLY',scope_extension=('C72 exact JX to cumulative exact 36C product payload' if next_c else 'Field exact JX to exact 36B product payload' if next_b else 'Field exact JX to exact 36A product payload' if successor else 'Field exact JX to exact KF product payload'),production_authorized=False,synthetic_only=False,origin=origin,origin_zip_sha256=oh,target_file=u.name,target_sha256=uh,target_version=m['version'],target_tree_sha256=rec['target_tree_sha256'],migrations=13,origin_profile=op,target_profile=tp,original_factory_run=int(run),original_producer_run=int(run),gate_receipt_sha256=H(gate_raw))
(scope/'origin-receipt.json').write_text(json.dumps(proof))
with open(os.environ['GITHUB_ENV'],'a') as f:f.write('UPDATE_SHA='+uh+'\n')
print('PASS exact JX and C57 prior same-run factory decision')
