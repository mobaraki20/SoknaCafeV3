"""C58: compose exact C57 accepted Web via the existing Local release-set contract.
No new product behavior or gate waiver. Native package acceptance remains required."""
import os,pathlib,sys,json,zipfile,copy
P=pathlib.Path;here=P(__file__).resolve().parent;r=P(os.environ['RUNNER_TEMP'])
assert os.environ['GITHUB_ACTIONS']=='true' and os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
sys.path.insert(0,str(here.parent.parent/'public-35jv-private-pair'))
sys.path.insert(0,str(P('release-ops').resolve()))
import build_public_qa_pair as b
from audit import audit
from source_gate import inspect
H,J,T=b.H,b.J,b.TREE

event=json.loads(P(os.environ['GITHUB_EVENT_PATH']).read_text())
if '[c72-local-232a-candidate]' in (event.get('head_commit') or {}).get('message',''):
    source=r/'c72-source/LOCAL-C72-CUMULATIVE-SOURCE-QA-NOT-INSTALL.zip'
    checkpoint='232a-c72-cumulative-source-20261218'
    raw=source.read_bytes()
    assert H(raw)=='84358f1c1741c666e1f38d8caaa76968f1691df659a46e3fb8ada83d8e0496ab'
    p=inspect(source,checkpoint,'local',P('release-ops/source-register.json'))
    assert p['source_integrity']=='PASS' and not p['errors'] and not p['inventory_missing'] and not p['inventory_extras'],p
    sr=json.loads((r/'c72-source/source-receipt.json').read_text())
    assert sr['status']=='PASS_EXACT_C72_CUMULATIVE_SOURCE_COMPOSITION' and sr['source_zip_sha256']==H(raw)
    oldraw=(r/'hn5/LOCAL-231HN5-CUMULATIVE-QA-NOT-INSTALL.zip').read_bytes()
    assert H(oldraw)=='d5a940641f9ecd1b665fea6c7f67142ababc02da0629591e6154666c0b0a6631'
    outer=b.readzip(oldraw);m=json.loads(outer['release-set.json']);oldweb=outer['artifacts/local/web.zip']
    assert H(oldweb)=='612c8de0a9f928b1e759019035090773bf33fa21c6c1668086889e32db644475'
    old=b.readzip(oldweb);d=b.readzip(raw);assert len(old)==638 and len(d)==639 and set(old)<=set(d)
    changes=sr['source_product_changes']
    assert len(changes)==19 and (set(d)-set(old))|{n for n in old if d[n]!=old[n]}==set(changes)
    assert all(H(d[n])==v['after'] and (H(old[n]) if n in old else None)==v['before'] for n,v in changes.items())
    sql=lambda d:{P(n).stem:H(v) for n,v in d.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
    before,after=sql(old),sql(d);migration='0099_staff_daily_benefit_rules'
    assert len(before)==98 and len(after)==99 and all(after[n]==v for n,v in before.items()) and set(after)-set(before)=={migration}
    assert after[migration]=='078f1342c037070e5fb373b14fb59dbf3730bcb125ea463bdc03309fc7ccd936'
    origin=copy.deepcopy(m['targets']['local']);assert origin['managed_tree_sha256']==T(old)
    version='3.0.0-g6.2-workspace.232a';rid='sokna-local-232a-c72'
    registry=json.loads(P('release-ops/version-registry.json').read_text())
    assert not any(x.get('component')=='local' and x.get('short_code','').lower()=='232a' for k in ('observed','released','rejected') for x in registry.get(k,[]))
    source_files=d.copy();d['VERSION.txt']=(version+'\n').encode()
    shared=json.loads(d['resources/SHARED_STAFF_UI_MANIFEST.json']);shared['local_version']=version;d['resources/SHARED_STAFF_UI_MANIFEST.json']=J(shared)
    inv=json.loads(d['resources/local-managed-files-v1.json']);assert inv['files']==sorted(d)
    i=json.loads(d['resources/release-identity-v1.json']);v=json.loads(d['resources/build-provenance.json']);ex=set(i['source']['digest_excludes'])
    assert ex=={'resources/release-identity-v1.json','resources/build-provenance.json'}
    m['supported_baselines'].append({'local':origin})
    i.update(version=version,release_set_id=rid)
    i['baseline']['source_versions']=[x['local']['version'] for x in m['supported_baselines']]
    i['source'].update(canonical_tree_sha256=b.CANON(d,ex),canonical_file_count=len(d)-len(ex),managed_file_count=len(d),source_ref='Exact cumulative QA source SHA256:'+H(raw))
    d['resources/release-identity-v1.json']=J(i)
    v.update(version=version,release_set_id=rid,consolidated_source_sha256=H(raw),identity_contract_sha256=H(d['resources/release-identity-v1.json']),classification='QUARANTINED_EXACT_CANDIDATE',scope='C72 cumulative exact QA source; native and field qualification pending',operator_warning='NOT INSTALL; no field authorization',production_authorized=False,production_host_install_verified=False,target_host_install_verified=False,installed_host_accepted=False,full_business_acceptance=False)
    d['resources/build-provenance.json']=J(v)
    meta={'VERSION.txt','resources/SHARED_STAFF_UI_MANIFEST.json','resources/release-identity-v1.json','resources/build-provenance.json'}
    assert {n for n in d if d[n]!=source_files[n]}==meta and sql(d)==after
    fp='migration-ledger-sha256-v1:'+H(''.join(n+'\0'+v+'\n' for n,v in sorted(after.items())).encode())
    target=origin.copy();target.update(release_id=rid,version=version,managed_tree_sha256=T(d),managed_files=len(d),schema_fingerprint=fp,migration_head=migration)
    m.update(release_set_id=rid,sequence=m['sequence']+1,status='QA_ONLY_NOT_INSTALL',for_install=False,production_pass=False,signature=None,created_at='2026-12-18T00:00:00Z')
    m['targets']['local']=target
    m['database']['local']['migration_dag'].append(dict(id=migration,depends_on=[origin['migration_head']],sha256=after[migration]))
    m['qualification']={k:(False if isinstance(v,bool) else 0 if isinstance(v,int) else 'C72_NATIVE_NOT_RUN') for k,v in m['qualification'].items()}
    m['qa_notes']={'scope':'C72 exact cumulative candidate; native qualification pending','operator_install_allowed':False,'distribution_authorized':False,'production_deployment_authorized':False,'field_install_verified':False}
    stamp=(2026,12,18,0,0,0);web=b.pack(d,stamp);m['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web))
    release=b.pack({'release-set.json':J(m),'artifacts/local/web.zip':web},stamp)
    out=r/'232a-candidate';out.mkdir()
    un='LOCAL-232A-CUMULATIVE-QA-NOT-INSTALL.zip';cn='LOCAL-232A-CLEAN-WEB-QA-NOT-INSTALL.zip'
    (out/un).write_bytes(release);(out/cn).write_bytes(web)
    for name,kind,rr in [(un,'local-update',release),(cn,'local-clean',web)]:
        q=audit(out/name,expected_kind=kind,expected_sha=H(rr));assert q['static']=='PASS' and q['release_authorized'] is False,q
    assert b.readzip(release)['artifacts/local/web.zip']==web
    rec=dict(status='C72_EXACT_232A_PACKAGES_PENDING_NATIVE',source_commit=os.environ['GITHUB_SHA'],checkpoint=checkpoint,source_sha256=H(raw),source_gate=p,source_run=50327936776,source_artifact=17240951406,origins=m['supported_baselines'],target=target,all_98_historical_migrations_unchanged=True,source_product_changes=changes,update_sha256=H(release),clean_web_sha256=H(web),native_acceptance='NOT_RUN',production_authorized=False,delivery_authorized=False)
    (out/'source-receipt.json').write_bytes(J(rec))
    contract=dict(schema='sokna-candidate-contract-v1',producer=dict(run_id='same_run',artifact='SCM-OPS-C72-232A-EXACT-CANDIDATE'),component='local',source_authority=dict(approved_checkpoint=checkpoint,source_sha256=H(raw)),packages=[dict(file=un,sha256=H(release),kind='local-update',component='local',version=version),dict(file=cn,sha256=H(web),kind='local-clean',component='local',version=version)],supporting_files=[dict(file='source-receipt.json',sha256=H((out/'source-receipt.json').read_bytes()))],production_authorized=False)
    (out/'candidate-contract.json').write_bytes(J(contract))
    print('PASS_C72_EXACT_232A_CLEAN_UPDATE_STATIC',H(release),H(web))
    sys.exit(0)
source=r/'c57-source/c57-disaster-web.zip';raw=source.read_bytes()
assert H(raw)=='8a0d673a233090ff5d900f7820683d1430a9d941447e0467c533aef4350a0da5'
checkpoint='231hn4-c57-disaster-source-20261217'
p=inspect(source,checkpoint,'local',P('release-ops/source-register.json'))
assert p['source_integrity']=='PASS',p
assert p['inventory_missing']==['database/migrations/0098_disaster_print_archive.sql'] and p['inventory_extras']==[]
oldraw=(r/'hn3/LOCAL-231HN3-DIRECT-HH-N08-QA-NOT-INSTALL.zip').read_bytes()
assert H(oldraw)=='a5dfd76a0f6e48a6caa5e04e4201b13cb8b26b8e182d7a539e29b578ea8fcaca'
oldouter=b.readzip(oldraw);m=json.loads(oldouter['release-set.json']);oldweb=oldouter['artifacts/local/web.zip']
assert H(oldweb)=='b81af521fb8010fce3f3ff4c34a6946c375f02c9c5c401250bb15b4928827bfd'
old=b.readzip(oldweb);d=b.readzip(raw);assert len(old)==637 and len(d)==638 and set(old)<=set(d)
changes={'public/assets/system-diagnostics.js','public/system/api.php','public/system/index.php','src/Domain/Orders/OrderStaffActionService.php','src/Domain/Printing/PrintManagementService.php','src/Domain/Printing/PrintService.php','src/Domain/Recovery/BusinessBackupService.php','src/Domain/Recovery/RecoveryWorkspaceService.php','tools/business-backup.php','tools/restore-business-backup.php'}
migration='0098_disaster_print_archive'
assert set(d)-set(old)=={'database/migrations/'+migration+'.sql'} and {n for n in old if d[n]!=old[n]}==changes
sql=lambda d:{P(n).stem:H(v) for n,v in d.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
before,after=sql(old),sql(d);assert len(before)==97 and len(after)==98 and all(after[n]==v for n,v in before.items())
assert after[migration]=='ae772ee8e47dc4681374ed12dad6da408d68074a7b067692226add757d58ba40'
origin=copy.deepcopy(m['targets']['local']);hh=copy.deepcopy(m['supported_baselines'][0]['local'])
assert origin['managed_tree_sha256']==T(old)=='c1c84398f29469f84f45f0a81f74965b687ae1953b4067b79da854b56728f00e'
version='3.0.0-g6.2-workspace.231hn4-disaster-recovery-20261217';rid='sokna-local-231hn4-disaster-recovery-20261217'
assert len(version)<=64
source_files=d.copy();d['VERSION.txt']=(version+'\n').encode()
shared=json.loads(d['resources/SHARED_STAFF_UI_MANIFEST.json']);shared['local_version']=version;d['resources/SHARED_STAFF_UI_MANIFEST.json']=J(shared)
inv=json.loads(d['resources/local-managed-files-v1.json']);inv['files']=sorted(d);d['resources/local-managed-files-v1.json']=J(inv)
i=json.loads(d['resources/release-identity-v1.json']);v=json.loads(d['resources/build-provenance.json']);ex=set(i['source']['digest_excludes'])
assert ex=={'resources/release-identity-v1.json','resources/build-provenance.json'}
i.update(version=version,release_set_id=rid)
i['baseline']['source_versions']=[hh['version'],origin['version']]
i['source'].update(canonical_tree_sha256=b.CANON(d,ex),canonical_file_count=len(d)-len(ex),managed_file_count=len(d),source_ref='Exact cumulative QA source SHA256:'+H(raw))
d['resources/release-identity-v1.json']=J(i)
v.update(version=version,release_set_id=rid,consolidated_source_sha256=H(raw),identity_contract_sha256=H(d['resources/release-identity-v1.json']),classification='QUARANTINED_EXACT_CANDIDATE',scope='C58 exact C57 accepted schema3 source; candidate packaging only; native qualification pending',operator_warning='NOT INSTALL; native and field acceptance pending',production_authorized=False,production_host_install_verified=False,target_host_install_verified=False,installed_host_accepted=False,full_business_acceptance=False)
d['resources/build-provenance.json']=J(v)
meta={'VERSION.txt','resources/SHARED_STAFF_UI_MANIFEST.json','resources/local-managed-files-v1.json','resources/release-identity-v1.json','resources/build-provenance.json'}
assert {n for n in d if d[n]!=source_files[n]}==meta and sql(d)==after
fp='migration-ledger-sha256-v1:'+H(''.join(n+'\0'+v+'\n' for n,v in sorted(after.items())).encode())
target=origin.copy();target.update(release_id=rid,version=version,managed_tree_sha256=T(d),managed_files=len(d),schema_fingerprint=fp,migration_head=migration)
m.update(release_set_id=rid,sequence=m['sequence']+1,status='QA_ONLY_NOT_INSTALL',for_install=False,production_pass=False,signature=None,created_at='2026-12-17T00:00:00Z')
m['targets']['local']=target;m['supported_baselines']=[{'local':hh},{'local':origin}]
m['database']['local']['migration_dag'].append(dict(id=migration,depends_on=[origin['migration_head']],sha256=after[migration]))
m['qualification']={k:(False if isinstance(v,bool) else 0 if isinstance(v,int) else 'C58_NATIVE_NOT_RUN') for k,v in m['qualification'].items()}
m['qa_notes']={'scope':'C58 exact C57 accepted disaster source; direct HH/HN3 candidate with native package acceptance pending','operator_install_allowed':False,'distribution_authorized':False,'production_deployment_authorized':False,'field_install_verified':False}
# C65 uses the same composer and registered-candidate factory. HN4 is
# reconstructed only as the immutable parent input; its ZIP is not reissued.
event=json.loads(P(os.environ['GITHUB_EVENT_PATH']).read_text())
if '[c65-hn5-package]' in (event.get('head_commit') or {}).get('message',''):
    import tempfile,subprocess
    assert H(b.pack(d,(2026,12,17,0,0,0)))=='acba62b4b326fb59e95a03df87ea442efd0e154072a857d8489241897b0a0d74'
    assert T(d)=='f1ae4ad75b52ed7e82bc8e82d1f0b90a0f8dab5cce83ae0b01267f5a2bd21bfa'
    hn4=copy.deepcopy(target);before_hn4=d.copy()
    patch=here/'local-c64-bound-commit.patch'
    assert H(patch.read_bytes())=='3e50c7cfa7b306b1397467a95df1c61f9dce0c1a0e77a843d223710c79cb8113'
    with tempfile.TemporaryDirectory(dir=r) as tmp:
        tmp=P(tmp)
        for n,vv in d.items():
            f=tmp/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(vv)
        subprocess.run(['git','apply','--check',str(patch.resolve())],cwd=tmp,check=True)
        subprocess.run(['git','apply',str(patch.resolve())],cwd=tmp,check=True)
        d={f.relative_to(tmp).as_posix():f.read_bytes() for f in tmp.rglob('*') if f.is_file()}
    behavior={'src/Domain/Recovery/BusinessBackupService.php':'0a51d7a8ce32330761117f1fce629291d9a148cd5f010eacd932cd733d27eb8b','tools/restore-business-backup.php':'4b8fed2d7be4b60288ba97f47daa683970a09cfa218e7854a87af9a55a376383'}
    assert set(d)==set(before_hn4) and {n for n in d if d[n]!=before_hn4[n]}==set(behavior)
    assert all(H(d[n])==v for n,v in behavior.items()) and sql(d)==after
    source_digest=T(d);assert source_digest=='8eee99826283ff8775134bb312f653e0536b72fc2f5933da0dc099034ee64052'
    version='3.0.0-g6.2-workspace.231hn5-bound-recovery-20261218';rid='sokna-local-231hn5-bound-recovery-20261218'
    d['VERSION.txt']=(version+'\n').encode()
    shared=json.loads(d['resources/SHARED_STAFF_UI_MANIFEST.json']);shared['local_version']=version;d['resources/SHARED_STAFF_UI_MANIFEST.json']=J(shared)
    i=json.loads(d['resources/release-identity-v1.json']);v=json.loads(d['resources/build-provenance.json']);ex=set(i['source']['digest_excludes'])
    i.update(version=version,release_set_id=rid);i['baseline']['source_versions'].append(hn4['version'])
    i['source'].update(canonical_tree_sha256=b.CANON(d,ex),canonical_file_count=len(d)-len(ex),managed_file_count=len(d),source_ref='C64 bound-recovery QA tree SHA256:'+source_digest)
    d['resources/release-identity-v1.json']=J(i)
    v.update(version=version,release_set_id=rid,consolidated_source_sha256=source_digest,identity_contract_sha256=H(d['resources/release-identity-v1.json']),classification='QUARANTINED_EXACT_CANDIDATE',scope='C64 exact HN4 plus two-file bound commit source; QA source only; Native and factory qualification pending',operator_warning='NOT INSTALL; no field authorization',production_authorized=False,production_host_install_verified=False,target_host_install_verified=False,installed_host_accepted=False,full_business_acceptance=False)
    d['resources/build-provenance.json']=J(v)
    # First prove the exact reviewed C64 source. The factory then requires a
    # canonical provenance reference to the actual accepted C64 source ZIP.
    # This is metadata-only repair; no gate or source behavior is altered.
    assert T(d)=='a7be200e1d4c31ab683294b45a1540c8995b3c20ffe84dadf2e02c1ceac9635c' and H(b.pack(d,(2026,12,18,0,0,0)))=='037319e96d435d1d6f4e7fd041bd8f0a8ca9f715d8faeed29b219b652d180ef7'
    reviewed=d.copy();c64_archive_pin='20f3bcf02cd6bf25455b92b564d1a489a5bb6f407d3dd2e8fd0b6fbee0ff7d4f'
    i['source']['source_ref']='Exact cumulative QA source SHA256:'+c64_archive_pin
    d['resources/release-identity-v1.json']=J(i)
    v['consolidated_source_sha256']=c64_archive_pin
    v['identity_contract_sha256']=H(d['resources/release-identity-v1.json'])
    d['resources/build-provenance.json']=J(v)
    assert {n for n in d if d[n]!=reviewed[n]}=={'resources/release-identity-v1.json','resources/build-provenance.json'}
    print('PASS_C65_REVIEWED_HN5_BEHAVIOR_PRESERVED_PROVENANCE_REPAIRED')
    assert T(d)=='c7fcbac5fe0172330ae1025328d99336e65b155014c302f9a550727f01165638' and sql(d)==after
    stamp=(2026,12,18,0,0,0);web=b.pack(d,stamp);assert H(web)=='612c8de0a9f928b1e759019035090773bf33fa21c6c1668086889e32db644475'
    checkpoint='231hn5-c64-bound-recovery-source-20261218-factory-provenance'
    out=r/'hn4-candidate';out.mkdir()
    cn='LOCAL-231HN5-CLEAN-WEB-QA-NOT-INSTALL.zip';un='LOCAL-231HN5-CUMULATIVE-QA-NOT-INSTALL.zip'
    (out/cn).write_bytes(web)
    sourceproof=inspect(out/cn,checkpoint,'local',P('release-ops/source-register.json'))
    assert sourceproof['source_integrity']=='PASS' and not sourceproof['errors'] and not sourceproof['inventory_missing'] and not sourceproof['inventory_extras'],sourceproof
    target=copy.deepcopy(hn4);target.update(version=version,release_id=rid,managed_tree_sha256=T(d))
    m.update(release_set_id=rid,sequence=m['sequence']+1,status='QA_ONLY_NOT_INSTALL',for_install=False,production_pass=False,signature=None,created_at='2026-12-18T00:00:00Z')
    m['targets']['local']=target;m['supported_baselines'].append({'local':hn4})
    m['qualification']={k:(False if isinstance(v,bool) else 0 if isinstance(v,int) else 'C65_NATIVE_NOT_RUN') for k,v in m['qualification'].items()}
    m['qa_notes']={'scope':'C65 exact C64 HN5; normal native package acceptance pending for exact HH N08, HN3, HN4 origins','operator_install_allowed':False,'distribution_authorized':False,'production_deployment_authorized':False,'field_install_verified':False}
    m['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web))
    release=b.pack({'release-set.json':J(m),'artifacts/local/web.zip':web},stamp);(out/un).write_bytes(release)
    for name,kind,rr in [(un,'local-update',release),(cn,'local-clean',web)]:
        a=audit(out/name,expected_kind=kind,expected_sha=H(rr));assert a['static']=='PASS' and a['release_authorized'] is False,a
    assert b.readzip(release)['artifacts/local/web.zip']==web
    rec=dict(status='C65_EXACT_HN5_PACKAGES_PENDING_NATIVE',source_commit=os.environ['GITHUB_SHA'],checkpoint=checkpoint,source_sha256=H(web),source_gate=sourceproof,accepted_c64_run=50177575035,accepted_c64_artifact=17173036595,reviewed_c64_web_sha256='037319e96d435d1d6f4e7fd041bd8f0a8ca9f715d8faeed29b219b652d180ef7',provenance_repair_only=['resources/release-identity-v1.json','resources/build-provenance.json'],origins=[hh,origin,hn4],target=target,all_98_historical_migrations_unchanged=True,source_product_changes=behavior,update_sha256=H(release),clean_web_sha256=H(web),native_acceptance='NOT_RUN',production_authorized=False,delivery_authorized=False)
    (out/'source-receipt.json').write_bytes(J(rec))
    contract=dict(schema='sokna-candidate-contract-v1',producer=dict(run_id='same_run',artifact='SCM-OPS-C58-HN4-EXACT-CANDIDATE'),component='local',source_authority=dict(approved_checkpoint=checkpoint,source_sha256=H(web)),packages=[dict(file=un,sha256=H(release),kind='local-update',component='local',version=version),dict(file=cn,sha256=H(web),kind='local-clean',component='local',version=version)],supporting_files=[dict(file='source-receipt.json',sha256=H((out/'source-receipt.json').read_bytes()))],production_authorized=False)
    (out/'candidate-contract.json').write_bytes(J(contract))
    print('PASS_C65_EXACT_HN5_CLEAN_UPDATE_STATIC_THREE_ORIGINS',H(release),H(web))
    sys.exit(0)
stamp=(2026,12,17,0,0,0);web=b.pack(d,stamp);m['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web))
release=b.pack({'release-set.json':J(m),'artifacts/local/web.zip':web},stamp)
out=r/'hn4-candidate';out.mkdir()
un='LOCAL-231HN4-CUMULATIVE-QA-NOT-INSTALL.zip';cn='LOCAL-231HN4-CLEAN-WEB-QA-NOT-INSTALL.zip'
(out/un).write_bytes(release);(out/cn).write_bytes(web)
for name,kind,raw in [(un,'local-update',release),(cn,'local-clean',web)]:
 a=audit(out/name,expected_kind=kind,expected_sha=H(raw));assert a['static']=='PASS' and a['release_authorized'] is False,a
assert b.readzip(release)['artifacts/local/web.zip']==web
rec=dict(status='EXACT_C58_HN4_CANDIDATE_PENDING_NATIVE',source_commit=os.environ['GITHUB_SHA'],checkpoint=checkpoint,source_sha256=H(source.read_bytes()),source_gate=p,accepted_c57_run=50024371731,source_artifact=17102680287,origins=[hh,origin],target=target,all_97_historical_migrations_unchanged=True,source_product_changes=sorted(changes),added_migration=migration,metadata_changes=sorted(meta),update_sha256=H(release),clean_web_sha256=H(web),native_acceptance='NOT_RUN',production_authorized=False,delivery_authorized=False)
(out/'source-receipt.json').write_bytes(J(rec))
contract=dict(schema='sokna-candidate-contract-v1',producer=dict(run_id='same_run',artifact='SCM-OPS-C58-HN4-EXACT-CANDIDATE'),component='local',source_authority=dict(approved_checkpoint=checkpoint,source_sha256=H(source.read_bytes())),packages=[dict(file=un,sha256=H(release),kind='local-update',component='local',version=version),dict(file=cn,sha256=H(web),kind='local-clean',component='local',version=version)],supporting_files=[dict(file='source-receipt.json',sha256=H((out/'source-receipt.json').read_bytes()))],production_authorized=False)
(out/'candidate-contract.json').write_bytes(J(contract))
print('PASS exact source, metadata, 98 migrations, update and clean static checks',H(release),H(web))
