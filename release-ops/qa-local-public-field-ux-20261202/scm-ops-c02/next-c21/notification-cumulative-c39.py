"""C39 PDO-qualified successor: exact HN2 cumulative input, accepted C38 patch,
existing release-set composer. Never an installable or field-authorized output."""
import pathlib,os,sys,json,subprocess
P=pathlib.Path;r=P(os.environ['RUNNER_TEMP']);here=P(__file__).parent
assert os.environ['GITHUB_ACTIONS']=='true' and os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
sys.path.insert(0,str(here.parent.parent/'public-35jv-private-pair'))
import build_public_qa_pair as b
H,J,T=b.H,b.J,b.TREE
proofs={}
for series,digest in [('8.3','51b4574191f2eb93afdbda8edd91575579e3bc33ba9f79f7e54bf61777d37d82'),('8.5','fc1fc5fc064fd8beb1d94827fe9288c6819e25da15a30ca1f7a626ddeb94db41')]:
    raw=(r/('c39-proof-'+series)/'pdo-contract-receipt.json').read_bytes()
    assert H(raw)==digest
    x=json.loads(raw)
    assert x['status']=='PASS_REAL_PDO_AND_EXACT_R1_PHP_HELPER_READONLY_FORWARD_SCOPE'
    assert x['source_commit']=='36b3e65dc401dec720ab5c2c974c32d18f8f84cd' and x['php_version'].startswith(series+'.') and all(x['checks'].values())
    assert x['checks']['actual_R1_helper_forward_migration'] and x['checks']['actual_R1_helper_forward_idempotent'] and x['checks']['all_web_config_binding_bytes_unchanged_after_forward']
    assert not x['distribution_authorized'] and x['native_panel']=='NOT_RUN'
    proofs[series]={'receipt_sha256':digest,'php_version':x['php_version']}
raw=(r/'hn2/LOCAL-231HN2-CUMULATIVE-HL-QA-NOT-INSTALL.zip').read_bytes()
assert H(raw)=='617b4637bfa6b0fe47afd5737b79e35fcbdd910763899be4480e819bf04f2536'
outer=b.readzip(raw);m=json.loads(outer['release-set.json']);web=outer['artifacts/local/web.zip']
assert H(web)=='cc475f52e495dbe5275b7015f6c8d45139c939ddfad24e0bf0bdc69538496dfb'
old=b.readzip(web);d=dict(old);target=m['targets']['local'].copy();origin=m['supported_baselines'][0]['local']
assert T(old)==target['managed_tree_sha256']=='7ac94fe1b7320bdb56c6b08cf3e6329575f6f80118274c3c1276aa48a4526a53'
assert origin['managed_tree_sha256']=='0d212fb73e28c40cb1279fc72443a0b84da504bb9f473c72ed1c6523f9056640'
assert len(old)==637 and set(old)==set(json.loads(old['resources/local-managed-files-v1.json'])['files'])
assert m['status']=='QA_ONLY_NOT_INSTALL' and not m['for_install'] and not m['production_pass'] and m['signature'] is None
expected={'src/Core/Database.php':('ebffc3d17f94e0793bcacedead33ea520199c730298b12ff32b4ab23cbef6265','1fd882feaa4c2c97c31cff2219aa12b3553bddc10a20eb3974bd39b77306f643'),'src/Setup/BrowserSetupService.php':('762becd3775f94ff42f76e8498f1a085b7900fbc32a8dabd342c3722b819c70f','f20d2fc86caf22cda3dde4be9732eb00e142e6501b7e2614b76927a1648acd2f')}
patch=here/'C38-PDO-COMPATIBILITY-SOURCE-ONLY.patch'
assert H(patch.read_bytes())=='e2fc2a5de347707b1bcb133eb5d4e462308f3c657523ec8cb4d99eab2192419b'
work=r/'hn3-source'
for n,(before,after) in expected.items():
    assert H(old[n])==before
    p=work/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(old[n])
subprocess.run(['git','apply','--check',str(patch)],cwd=work,check=True)
subprocess.run(['git','apply',str(patch)],cwd=work,check=True)
for n,(before,after) in expected.items():
    d[n]=(work/n).read_bytes();assert H(d[n])==after
version='3.0.0-g6.2-workspace.231hn3-scm-ops-c39-pdo-compatibility-qa-20261214'
rid='sokna-local-231hn3-scm-ops-c39-pdo-compatibility-qa-20261214'
d['VERSION.txt']=(version+'\n').encode()
shared=json.loads(d['resources/SHARED_STAFF_UI_MANIFEST.json']);shared['local_version']=version
d['resources/SHARED_STAFF_UI_MANIFEST.json']=J(shared)
delta=sorted(n for n in d if d[n]!=old[n])
assert set(delta)==set(expected)|{'VERSION.txt','resources/SHARED_STAFF_UI_MANIFEST.json'}
sql=lambda x:{P(n).stem:H(v) for n,v in x.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
assert sql(d)==sql(old) and len(sql(d))==97
assert m['database']['local']['migration_dag']==[{'id':'0096_notification_endpoint_generation','depends_on':['0095_accommodation_itemized_transfers'],'sha256':'c099779d222f50f9a6f729302d8265a88da490e130116523875f13cb6c87bd4f'},{'id':'0097_notification_legacy_registration_generation','depends_on':['0096_notification_endpoint_generation'],'sha256':'a4f1881913173aefe72cdee2d18cb8515c89b6351016440555d6d32be71a973a'}]
m.update(release_set_id=rid,sequence=m['sequence']+1,status='QA_ONLY_NOT_INSTALL',for_install=False,production_pass=False,signature=None)
m['targets']['local'].update(release_id=rid,version=version,managed_tree_sha256=T(d),managed_files=len(d))
m['qualification']={k:(False if isinstance(v,bool) else 0 if isinstance(v,int) else 'C39_NATIVE_NOT_RUN') for k,v in m['qualification'].items()}
m['qa_notes']={'scope':'C39 exact cumulative HL successor with accepted C38 PDO patch and actual PHP helper tests; native pending','operator_install_allowed':False,'distribution_authorized':False,'production_deployment_authorized':False,'field_install_verified':False}
stamp=(2026,12,14,0,0,0);newweb=b.pack(d,stamp)
m['artifacts']['local-web'].update(sha256=H(newweb),size_bytes=len(newweb))
z=b.pack({'release-set.json':J(m),'artifacts/local/web.zip':newweb},stamp)
assert b.readzip(z)['artifacts/local/web.zip']==newweb and b.readzip(newweb)==d
out=r/'hn3-candidate';out.mkdir()
name='LOCAL-231HN3-CUMULATIVE-HL-QA-NOT-INSTALL.zip';(out/name).write_bytes(z)
receipt=dict(status='EXACT_PDO_QUALIFIED_HN3_CUMULATIVE_PENDING_NATIVE',source_commit=os.environ['GITHUB_SHA'],origin=origin,target=m['targets']['local'],changed_paths=delta,product_changes=[{'path':n,'before_sha256':before,'after_sha256':after} for n,(before,after) in expected.items()],source_archive_sha256=H(raw),patch_sha256=H(patch.read_bytes()),package=name,sha256=H(z),web_sha256=H(newweb),historical_migrations_unchanged=True,php_helper_proofs=proofs,php_helper_run=49383688123,production_authorized=False,delivery_authorized=False,native_panel='NOT_RUN',old_sender_quiescence='NOT_RUN',real_web_push='NOT_RUN')
(out/'source-receipt.json').write_bytes(J(receipt))
contract={'schema':'sokna-candidate-contract-v1','producer':{'run_id':'same_run','artifact':'SCM-OPS-C39-HN3-CUMULATIVE-EXACT-CANDIDATE'},'component':'local','source_authority':{'approved_checkpoint':'C38 accepted exact PDO source patch on C33 HN2; C39 actual PHP helper receipts; native acceptance pending','source_sha256':T(d)},'packages':[{'file':name,'sha256':H(z),'kind':'local-update','component':'local','version':version}],'supporting_files':[{'file':'source-receipt.json','sha256':H((out/'source-receipt.json').read_bytes())}],'production_authorized':False}
(out/'candidate-contract.json').write_bytes(J(contract))
print('PASS exact HN3 cumulative QA candidate',H(z),H(newweb),T(d))
