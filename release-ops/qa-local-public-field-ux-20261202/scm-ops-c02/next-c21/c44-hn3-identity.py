"""Necessary metadata-only HN3 correction, authorized only by actual C44 defect proof.
Reuse existing packer; preserve old exact HN3 and all quarantine/security/lineage.
"""
import pathlib,os,sys,json
P=pathlib.Path;r=P(os.environ['RUNNER_TEMP']);here=P(__file__).parent
assert os.environ['GITHUB_ACTIONS']=='true' and os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
sys.path.insert(0,str(here.parent.parent/'public-35jv-private-pair'))
import build_public_qa_pair as b
H,J,T=b.H,b.J,b.TREE
proofraw=(r/'c44-pair-receipts/c44-pair-receipt.json').read_bytes();proof=json.loads(proofraw)
assert proof['status']=='CONFIRMED_EXACT_HN3_HEARTBEAT_VERSION_COLUMN_OVERFLOW' and all(proof['checks'].values())
assert proof['original_hn3_sha256']=='db9f436772b1832683f1014e0963a1bf5286a8bca2ddcde1083e6196ead21782' and proof['kc_clean_sha256']=='beb2a0de7377060d142b13e34836dbcb10e614f7e45a48ebf34426f0dc34941d'
assert proof['version_contract']['sqlstate']=='22001' and proof['version_contract']['driver_code']==1406 and proof['version_contract']['short_version_roundtrip'] and proof['version_contract']['diagnostic_rollback']
raw=(r/'hn3/LOCAL-231HN3-CUMULATIVE-HL-QA-NOT-INSTALL.zip').read_bytes();assert H(raw)==proof['original_hn3_sha256']
outer=b.readzip(raw);m=json.loads(outer['release-set.json']);web=outer['artifacts/local/web.zip'];old=b.readzip(web);d=dict(old)
assert H(web)=='4b1594e58a632e144271fd6ad26484f5df0cd96c8b528756392833429b74fa3e' and T(old)==m['targets']['local']['managed_tree_sha256']=='7b6aa84972a287432f1c1d3c5eca6a80fce2afd17e7ad9641170127b20aee47e'
assert m['status']=='QA_ONLY_NOT_INSTALL' and not m['for_install'] and not m['production_pass'] and m['signature'] is None
assert len(old)==637 and len([n for n in old if n.startswith('database/migrations/') and n.endswith('.sql')])==97
v='3.0.0-g6.2-workspace.231hn3-scm-ops-c44-pdo-qa-20261215';rid='sokna-local-231hn3-scm-ops-c44-pdo-qa-20261215'
assert 1<=len(v)<=proof['version_contract']['column_length'] and len(v)==proof['version_contract']['short_version_length']
d['VERSION.txt']=(v+'\n').encode();s=json.loads(d['resources/SHARED_STAFF_UI_MANIFEST.json']);s['local_version']=v;d['resources/SHARED_STAFF_UI_MANIFEST.json']=J(s)
assert {n for n in d if d[n]!=old[n]}=={'VERSION.txt','resources/SHARED_STAFF_UI_MANIFEST.json'}
# All previous origins, migrations, guard policies, qualification and security flags remain exact.
m['release_set_id']=rid;m['sequence']+=1;m['targets']['local'].update(release_id=rid,version=v,managed_tree_sha256=T(d));m['qa_notes']['scope']='C44 metadata-only HN3 heartbeat version-length correction; all native acceptance pending'
newweb=b.pack(d,(2026,12,15,0,0,0));m['artifacts']['local-web'].update(sha256=H(newweb),size_bytes=len(newweb))
z=b.pack({'release-set.json':J(m),'artifacts/local/web.zip':newweb},(2026,12,15,0,0,0));assert b.readzip(z)['artifacts/local/web.zip']==newweb and b.readzip(newweb)==d
out=r/'hn3-short';out.mkdir();name='LOCAL-231HN3-C44-SHORT-IDENTITY-QA-NOT-INSTALL.zip';(out/name).write_bytes(z)
rec=dict(status='EXACT_HN3_METADATA_ONLY_HEARTBEAT_CORRECTION_QA',source_commit=os.environ['GITHUB_SHA'],original_sha256=H(raw),sha256=H(z),web_sha256=H(newweb),target=m['targets']['local'],origin=m['supported_baselines'][0]['local'],package=name,changed_web_paths=['VERSION.txt','resources/SHARED_STAFF_UI_MANIFEST.json'],all_635_other_files_unchanged=True,all_97_migrations_unchanged=True,defect_proof_sha256=H(proofraw),production_authorized=False,delivery_authorized=False,native_panel='NOT_RUN')
(out/'source-receipt.json').write_bytes(J(rec));(out/'version-defect-proof.json').write_bytes(proofraw)
contract={'schema':'sokna-candidate-contract-v1','producer':{'run_id':'same_run','artifact':'SCM-OPS-C44-HN3-SHORT-IDENTITY-EXACT-CANDIDATE'},'component':'local','source_authority':{'approved_checkpoint':'C39 HN3 exact cumulative source + C44 confirmed heartbeat length metadata-only correction; native pending','source_sha256':T(d)},'packages':[{'file':name,'sha256':H(z),'kind':'local-update','component':'local','version':v}],'supporting_files':[{'file':'source-receipt.json','sha256':H((out/'source-receipt.json').read_bytes())},{'file':'version-defect-proof.json','sha256':H(proofraw)}],'production_authorized':False}
(out/'candidate-contract.json').write_bytes(J(contract));print('PASS HN3 metadata-only candidate',H(z),H(newweb),T(d))
