import os,json,pathlib,zipfile,hashlib,subprocess,tempfile,copy,sys
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
r=P(os.environ['RUNNER_TEMP']).resolve()
here=P(__file__).resolve().parent
sys.path.insert(0,str(here.parent.parent/'public-35jv-private-pair'))
sys.path.insert(0,str(here.parent.parent.parent))
import build_public_qa_pair as b
from audit import audit
from source_gate import inspect
base_candidates=list((r/'exact-232a').rglob('candidate-contract.json'))
base_receipts=list((r/'exact-232a').rglob('source-receipt.json'))
base_clean=list((r/'exact-232a').rglob('LOCAL-232A-CLEAN-WEB-QA-NOT-INSTALL.zip'))
base_updates=list((r/'exact-232a').rglob('LOCAL-232A-CUMULATIVE-QA-NOT-INSTALL.zip'))
assert len(base_candidates)==len(base_receipts)==len(base_clean)==len(base_updates)==1
base_contract=json.loads(base_candidates[0].read_text())
base_receipt=json.loads(base_receipts[0].read_text())
clean_raw=base_clean[0].read_bytes()
update_raw=base_updates[0].read_bytes()
assert H(clean_raw)=='7e4e71e9a76c5253b91d06c9ed4ad0e5581cf1e5b33f5f09233ada2b528178fe'
assert H(update_raw)=='dafc7425b3f4d8652876591b72793d83c69829cd86d8ed75108c7c83587ad6bd'
assert base_contract['source_authority']['approved_checkpoint']=='232a-c72-cumulative-source-20261218'
assert base_receipt['source_sha256']=='84358f1c1741c666e1f38d8caaa76968f1691df659a46e3fb8ada83d8e0496ab'
base_update=b.readzip(update_raw)
assert set(base_update)=={'release-set.json','artifacts/local/web.zip'}
assert base_update['artifacts/local/web.zip']==clean_raw
m=json.loads(base_update['release-set.json'])
origin=copy.deepcopy(m['targets']['local'])
assert origin['version']=='3.0.0-g6.2-workspace.232a' and origin['migration_head']=='0099_staff_daily_benefit_rules'
source_base=b.readzip(clean_raw)
delta=json.loads((here/'local-c74-consumed-correction-delta.json').read_text())
assert delta['base_sha256']==H(clean_raw) and len(delta['files'])==13
for n,h in delta['files'].items():
    assert (H(source_base[n]) if n in source_base else None)==h['before'],n
with tempfile.TemporaryDirectory(dir=r) as td:
    work=P(td)
    for n,v in source_base.items():
        f=work/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(v)
    patch=r/'c75-c74-correction.patch'
    patch.write_text(delta['patch'],encoding='utf-8')
    subprocess.run(['git','apply','--check',str(patch)],cwd=work,check=True)
    subprocess.run(['git','apply',str(patch)],cwd=work,check=True)
    for n,h in delta['files'].items():
        raw=(work/n).read_bytes()
        assert H(raw)==h['after'],n
        if n.endswith('.php'):subprocess.run(['php','-l',str(work/n)],check=True)
        if n.endswith('.js'):subprocess.run(['node','--check',str(work/n)],check=True)
    source_files={f.relative_to(work).as_posix():f.read_bytes() for f in work.rglob('*') if f.is_file()}
patch.unlink()
inv=json.loads(source_files['resources/local-managed-files-v1.json'])
inv['files']=sorted(source_files)
source_files['resources/local-managed-files-v1.json']=b.J(inv)
before_sql={n:v for n,v in source_base.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
after_sql={n:v for n,v in source_files.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
assert len(before_sql)==99 and len(after_sql)==100
assert all(H(after_sql[n])==H(v) for n,v in before_sql.items())
migration='0100_staff_consumption_corrections'
assert set(after_sql)-set(before_sql)=={'database/migrations/'+migration+'.sql'}
assert H(after_sql['database/migrations/'+migration+'.sql'])=='949991138f1d43209bd4e6b3e609e040b2639731ff26005d45040c07b58a8317'
stamp=(2026,12,18,0,0,0)
source_raw=b.pack(source_files,stamp)
source_sha=H(source_raw)
source_tree=H(''.join(n+':'+H(v)+'\n' for n,v in sorted(source_files.items())).encode())
assert source_sha=='0d34e8994f43c1de5ffccadffc1c618223af2269516917a0fa7f33e2eac0cf28'
assert source_tree=='0e411016c109b119114adde2fd2e0d9a3656435681280eeb33518c34a2beda1b'
checkpoint='232b-c75-consumed-correction-source-20261218'
source_dir=r/'c75-source';source_dir.mkdir(exist_ok=True)
source_name='LOCAL-C75-CUMULATIVE-SOURCE-QA-NOT-INSTALL.zip'
source_path=source_dir/source_name;source_path.write_bytes(source_raw)
sourceproof=inspect(source_path,checkpoint,'local',P('release-ops/source-register.json'))
assert sourceproof['source_integrity']=='PASS' and not sourceproof.get('errors',[]) and not sourceproof.get('inventory_missing',[]) and not sourceproof.get('inventory_extras',[]),sourceproof
d=source_files.copy()
version='3.0.0-g6.2-workspace.232b'
rid='sokna-local-232b-c75-consumed-correction-20261218'
shared=json.loads(d['resources/SHARED_STAFF_UI_MANIFEST.json'])
shared['local_version']=version
d['VERSION.txt']=(version+'\n').encode()
d['resources/SHARED_STAFF_UI_MANIFEST.json']=b.J(shared)
baselines=copy.deepcopy(m['supported_baselines'])
baselines.append({'local':origin})
i=json.loads(d['resources/release-identity-v1.json'])
v=json.loads(d['resources/build-provenance.json'])
ex=set(i['source']['digest_excludes'])
assert ex=={'resources/release-identity-v1.json','resources/build-provenance.json'}
i.update(version=version,release_set_id=rid)
i['baseline']['source_versions']=[x['local']['version'] for x in baselines]
i['source'].update(canonical_tree_sha256=b.CANON(d,ex),canonical_file_count=len(d)-len(ex),managed_file_count=len(d),source_ref='Exact cumulative QA source SHA256:'+source_sha)
d['resources/release-identity-v1.json']=b.J(i)
v.update(version=version,release_set_id=rid,consolidated_source_sha256=source_sha,identity_contract_sha256=H(d['resources/release-identity-v1.json']),classification='QUARANTINED_EXACT_CANDIDATE',scope='C75 cumulative Local source extends exact 232A with reviewed C74 consumed correction and migration 0100; Native and operational acceptance pending',operator_warning='NOT INSTALL; no field authorization',production_authorized=False,production_host_install_verified=False,target_host_install_verified=False,installed_host_accepted=False,full_business_acceptance=False)
d['resources/build-provenance.json']=b.J(v)
meta={'VERSION.txt','resources/SHARED_STAFF_UI_MANIFEST.json','resources/release-identity-v1.json','resources/build-provenance.json'}
assert {n for n in d if d[n]!=source_files[n]}==meta
migration_hashes={P(n).stem:H(raw) for n,raw in after_sql.items()}
schema='migration-ledger-sha256-v1:'+H(''.join(n+'\0'+h+'\n' for n,h in sorted(migration_hashes.items())).encode())
target=copy.deepcopy(origin)
target.update(release_id=rid,version=version,managed_tree_sha256=b.TREE(d),managed_files=len(d),schema_fingerprint=schema,migration_head=migration)
m=copy.deepcopy(m)
m.update(release_set_id=rid,sequence=m['sequence']+1,status='QA_ONLY_NOT_INSTALL',for_install=False,production_pass=False,signature=None,created_at='2026-12-18T00:00:00Z')
m['targets']['local']=target
m['supported_baselines']=baselines
m['database']['local']['migration_dag'].append(dict(id=migration,depends_on=[origin['migration_head']],sha256=migration_hashes[migration]))
m['qualification']={k:(False if isinstance(val,bool) else 0 if isinstance(val,int) else 'C75_NATIVE_NOT_RUN') for k,val in m['qualification'].items()}
m['qa_notes']={'scope':'C75 exact 232B cumulative candidate; native qualification and owner delivery remain pending','operator_install_allowed':False,'distribution_authorized':False,'production_deployment_authorized':False,'field_install_verified':False}
web=b.pack(d,stamp)
assert H(web)=='817a5e065663c5b3ea514d1bc4629efebdc6dcbcc67f388597b9c1523034b24b'
m['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web))
release=b.pack({'release-set.json':b.J(m),'artifacts/local/web.zip':web},stamp)
assert H(release)=='73cf2f8189662b243d3ca33457e28e67c8368d62cd5dbc82306c8a177670c20b'
assert b.readzip(release)['artifacts/local/web.zip']==web
out=r/'c75-candidate';out.mkdir(exist_ok=True)
clean_name='LOCAL-232B-CLEAN-WEB-QA-NOT-INSTALL.zip'
update_name='LOCAL-232B-CUMULATIVE-QA-NOT-INSTALL.zip'
(out/clean_name).write_bytes(web)
(out/update_name).write_bytes(release)
for name,kind,raw in [(update_name,'local-update',release),(clean_name,'local-clean',web)]:
    result=audit(out/name,expected_kind=kind,expected_sha=H(raw))
    assert result['static']=='PASS' and result['release_authorized'] is False,result
rec=dict(status='C75_EXACT_232B_SOURCE_PACKAGES_PENDING_NATIVE',source_commit=os.environ['GITHUB_SHA'],checkpoint=checkpoint,source_sha256=source_sha,source_archive_file=source_name,source_tree_sha256=source_tree,source_gate=sourceproof,base_232a_run=50328927014,base_232a_artifact='SCM-OPS-C72-232A-EXACT-CANDIDATE',base_232a_clean_sha256=H(clean_raw),base_232a_update_sha256=H(update_raw),origins=[x['local'] for x in baselines],target=target,all_99_historical_migrations_unchanged=True,new_migration=migration,new_migration_sha256=migration_hashes[migration],source_product_changes={n:{'before':v['before'],'after':v['after']} for n,v in delta['files'].items()},metadata_changes=sorted(meta|{'resources/local-managed-files-v1.json'}),update_sha256=H(release),clean_web_sha256=H(web),native_acceptance='NOT_RUN',production_authorized=False,delivery_authorized=False)
(out/'source-receipt.json').write_bytes(b.J(rec))
contract=dict(schema='sokna-candidate-contract-v1',producer=dict(run_id='same_run',artifact='SCM-OPS-C75-LOCAL-232B-EXACT-CANDIDATE'),component='local',source_authority=dict(approved_checkpoint=checkpoint,source_sha256=source_sha),packages=[dict(file=update_name,sha256=H(release),kind='local-update',component='local',version=version),dict(file=clean_name,sha256=H(web),kind='local-clean',component='local',version=version)],supporting_files=[dict(file='source-receipt.json',sha256=H((out/'source-receipt.json').read_bytes()))],production_authorized=False)
(out/'candidate-contract.json').write_bytes(b.J(contract))
print('PASS_C75_232B_SOURCE_AND_EXACT_PACKAGES_STATIC',H(release),H(web),source_sha)
