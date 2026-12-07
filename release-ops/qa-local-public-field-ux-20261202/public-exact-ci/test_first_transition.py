#!/usr/bin/env python3
"""Exact historical-origin transition on disposable CI only.
An independent, quiescent fixture DB backup is NOT automatic production backup.
No runtime code, package flags, or permissions are changed to pass admission.
"""
import base64, hashlib, hmac, http.cookiejar, json, os, pathlib, re, secrets, subprocess, time, urllib.error, urllib.parse, urllib.request, zipfile
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_DB_BACKUP_QA')=='YES'
r=P(os.environ['RUNNER_TEMP']).resolve();scope=r/'origin-fixture';target_dir=r/'exact-public'
chain=os.environ.get('QA_PROFILE')=='receiver-continuity'
if chain:
    import sys
    sys.path.insert(0,str(P(__file__).resolve().parents[2]))
    from prepare_transition_origin import profile as backup_profile,b
    proof=json.loads((scope/'origin-receipt.json').read_bytes())
    assert proof['scope']=='EXACT_PUBLIC_RECEIVER_CHAIN_DISPOSABLE_QA_ONLY' and proof['production_authorized'] is False and proof['local_sender_acceptance'] is False
    assert proof['jo_input_recovered_byte_identical'] is True
    archive=scope/'origin-clean-fixture.zip'
    assert H(archive.read_bytes())==proof['origin']['sha256']
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        old_files={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
    assert old_files['VERSION.txt'].decode().strip()==proof['origin']['version']
    assert b.TREE(b.managed(old_files))==proof['origin']['managed_tree_sha256']
    chain_inputs=[];prior={'version':proof['origin']['version'],'managed_tree_sha256':proof['origin']['managed_tree_sha256']}
    for step in proof['steps']:
        package=target_dir/step['file'];raw=package.read_bytes();assert H(raw)==step['sha256']
        with zipfile.ZipFile(package) as z:
            assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
            manifest=json.loads(z.read('manifest.json'));files={n[8:]:z.read(n) for n in z.namelist() if n.startswith('payload/')}
        assert prior in manifest['compatibility']['supported_baselines'] and manifest['version']==step['version']
        assert b.TREE(files)==manifest['target_managed_tree_sha256']==step['tree'] and b.rows(files)==manifest['files']
        assert all(files.get(n)==v for n,v in old_files.items() if b.recovery(n))
        chain_inputs.append((step,package,files));prior={'version':step['version'],'managed_tree_sha256':step['tree']}
    assert len(chain_inputs)==3
    target_profile=backup_profile(chain_inputs[-1][2]);origin_profile=target_profile
    assert len(target_profile['tables'])==proof['expected_tables'] and len(target_profile['migrations'])==proof['migrations']
    for files in [old_files]+[x[2] for x in chain_inputs]:
        assert {P(n).stem:H(v) for n,v in files.items() if n.startswith('database/migrations/') and n.endswith('.sql')}==target_profile['migrations']
else:
    proof=json.loads((scope/'origin-receipt.json').read_bytes())
    assert proof['production_authorized'] is False
    route=os.environ['QA_ROUTE'];assert route in ('routine','emergency')
    profile=os.environ.get('QA_PROFILE','exact-transition');assert profile in ('exact-transition','guarded-current','registered-transition')
    registered=profile=='registered-transition'
    guarded=profile in ('guarded-current','registered-transition')
    assert proof['scope']==('REGISTERED_GUARDED_ORIGIN_FIXTURE_ONLY' if registered else 'GUARDED_CURRENT_OWNER_FIXTURE_ONLY' if guarded else 'EXACT_ORIGIN_FIXTURE_ONLY')
    if registered:assert proof['synthetic_only'] is False
    elif proof.get('explicit_guarded_origin') is True:
        assert guarded
        receipt=json.loads((r/'guarded-factory/release-decision.json').read_bytes());assert receipt['production_authorized'] is False
        assert H((r/'guarded-factory/release-decision.json').read_bytes())==proof['original_factory_decision_sha256']
        assert receipt['factory_validated_same_zip'] is True and receipt['built_inside_factory'] is True
        assert str(receipt['producer_run_id'])==str(receipt['factory_gate_run_id'])==proof['original_producer_run_id']
    else:
        receipt=json.loads((target_dir/'receipt.json').read_bytes());assert receipt['production_authorized'] is False
    archive=scope/'origin-clean-fixture.zip';assert H(archive.read_bytes())==proof['origin_zip_sha256']
    update=target_dir/proof['target_file'] if registered else (scope/proof['target_file']) if guarded else target_dir/os.environ['UPDATE_FILE'];raw=update.read_bytes();assert H(raw)==proof['target_sha256']
    if registered or not guarded:assert H(raw)==os.environ['UPDATE_SHA']
    elif proof.get('explicit_guarded_origin') is True:assert set(receipt['candidate_zip_sha256'])=={proof['origin_zip_sha256'],proof['original_update_sha256']}
    else:assert proof['origin_zip_sha256']==receipt['packages'][next(n for n in receipt['packages'] if '-CLEAN-' in n)]
    with zipfile.ZipFile(update) as z:
        manifest=json.loads(z.read('manifest.json'));payload={n[8:]:H(z.read(n)) for n in z.namelist() if n.startswith('payload/')}
    assert manifest['version']==proof['target_version'] and (proof['origin'] in manifest['compatibility']['supported_baselines'] if registered else manifest['compatibility']['supported_baselines']==[proof['origin']])
    from prepare_transition_origin import preservation_contract
    import sys
    sys.path.insert(0,str(P(__file__).resolve().parents[2]))
    with zipfile.ZipFile(archive) as z:old_files={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
    with zipfile.ZipFile(update) as z:new_files={n[8:]:z.read(n) for n in z.namelist() if n.startswith('payload/')}
    origin_profile,target_profile=preservation_contract(old_files,new_files) if registered else (None,None)
    if not registered:
        # Historical receipts keep their exact prior meaning; old fixture origins may not have a guarded backup profile.
        old_sql={P(n).stem:H(v) for n,v in old_files.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
        target_sql={P(n).stem:H(v) for n,v in new_files.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
        assert old_sql==target_sql and len(old_sql)==proof['migrations']
        p=json.loads(new_files['resources/public-db-backup-profile-v1.json']);assert p['sql_sha256']==target_sql
        origin_profile=target_profile=dict(tables=sorted(p['tables']),migrations=dict(sorted(old_sql.items())))
    else:assert origin_profile==proof['origin_profile'] and target_profile==proof['target_profile']
    assert len(origin_profile['migrations'])==proof['migrations']
root=r/'transition-web';storage=r/'transition-private';root.mkdir();storage.mkdir(mode=0o700)
with zipfile.ZipFile(archive) as z:
    z.extractall(root)
assert not (root/'config.php').exists() and not (root/'install.lock').exists()
log=(r/'transition-private.log').open('w');router=r/'transition-router.php'
router.write_text("<?php\n$p=parse_url($_SERVER['REQUEST_URI'],PHP_URL_PATH);if(in_array($p,['/emergency.php','/recovery.php','/setup/api.php','/setup/index.php'],true))return false;require "+repr(str(root/'index.php'))+";\n")
proc=None
url='http://127.0.0.1:18080'
client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def req(path,body=None,opener=client,headers=None):
    data=None if body is None else (body if isinstance(body,bytes) else json.dumps(body).encode())
    q=urllib.request.Request(url+path,data=data,headers=headers or {'Content-Type':'application/json'})
    try:response=opener.open(q,timeout=90)
    except urllib.error.HTTPError as ex:response=ex
    with response:return response.status,response.read()
def api(action,body=None):
    code,b=req('/setup/api.php?action='+action,body);return code,json.loads(b)
def start():
    global proc
    proc=subprocess.Popen(['php8.3','-d','upload_max_filesize=16M','-d','post_max_size=24M','-S','127.0.0.1:18080','-t',str(root),str(router)],cwd=root,stdout=log,stderr=log)
    for _ in range(60):
        try:
            code,_=req('/__sokna_route_probe__')
            if code==204:return
            if code==503 and (storage/'routine-update-v2/activation.lock').is_file():
                hc,hr=req('/health'); health=json.loads(hr)
                if hc==200 and health.get('ok') is True:return
        except OSError:pass
        if proc.poll() is not None:break
        time.sleep(.25)
    raise RuntimeError('FIXTURE_HTTP_START_FAILED')
def stop():
    global proc
    if proc is not None and proc.poll() is None:proc.terminate();proc.wait(timeout=10)
    proc=None
# All SQL connections are to this runner's disposable service only.
DB='sokna_clean_35ju_qa';RESTORE='sokna_first_transition_restored_qa'
env=dict(os.environ,MYSQL_PWD='fixture-db-only')
args=['--no-defaults','--host=127.0.0.1','--port=3306','--protocol=tcp','--user=root']
def sql(db,stmt):
    assert db in ('',DB,RESTORE,'sokna_integrated_restored_qa') or (chain and db==RESTORE+'_jt')
    cmd=['mariadb',*args,'--batch','--skip-column-names']+([db] if db else [])+['--execute='+stmt]
    return subprocess.check_output(cmd,env=env,stderr=log)
def ident(t):
    assert re.fullmatch(r'[a-z_]+',t);return '`'+t+'`'
def snapshot(db,expected):
    tables=sql(db,"SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_TYPE='BASE TABLE' ORDER BY TABLE_NAME").decode().splitlines();tables=sorted(tables);assert tables==expected,(tables,expected)
    out={}
    for t in tables:
        ddl=sql(db,'SHOW CREATE TABLE '+ident(t));rows=sql(db,'SELECT * FROM '+ident(t)).splitlines()
        out[t]={'ddl_sha256':H(ddl),'ddl_structure_sha256':H(re.sub(rb' AUTO_INCREMENT=\d+',b'',ddl)),'rows_sha256':H(b'\n'.join(sorted(rows))),'rows':len(rows)}
    return out

def run_receiver_continuity():
    """Only new chain evidence; no replacement install, no direct ledger edits."""
    receipt_path=r/'receiver-continuity.json'
    result=dict(scope=proof['scope'],status='IN_PROGRESS',production_authorized=False,
        local_sender_acceptance=False,field_installation=False,
        exact_origin_sha256=proof['origin']['sha256'],jo_input_recovered_byte_identical=True,
        helper_sha256=proof['bridge_helper']['files'],steps=[],pretransition_backups=[],
        first_foundation_automatic_backup_proven=False,clean_setup_count=0,pairing_count=0)
    phase='setup'
    def persist():receipt_path.write_text(json.dumps(result,indent=2)+'\n')
    persist()
    def state():return json.loads((storage/'routine-update-v2/state.json').read_bytes())
    def signed_path(path,fields=None):
        data=json.dumps({'authority_epoch':1,**(fields or {})},separators=(',',':')).encode()
        ts=str(int(time.time()));nonce=secrets.token_hex(18)
        signature=hmac.new(pair['shared_secret'].encode(),'\n'.join(['sokna-relay-v1','POST',path,ts,nonce,H(data)]).encode(),'sha256').hexdigest()
        code,raw=req(path,data,headers={'Content-Type':'application/json','X-Sokna-Installation':pair['installation_id'],'X-Sokna-Timestamp':ts,'X-Sokna-Nonce':nonce,'X-Sokna-Signature':signature})
        response=json.loads(raw);assert code==200 and response.get('ok') is True,(path,code,response.get('error'))
        return response
    def good(action,fields=None):return signed_path('/api/v1/local/update/'+action,fields)
    audit_tables={'request_nonces','public_emergency_audit','auth_security_audit'}
    tables=target_profile['tables']
    external=[]
    def verify_db_preservation(before,after):
        assert set(before)==set(after)==set(tables)
        assert all(before[n]['ddl_structure_sha256']==after[n]['ddl_structure_sha256'] for n in tables)
        assert all(before[n]==after[n] for n in tables if n not in audit_tables),[n for n in tables if n not in audit_tables and before[n]!=after[n]]
    def check_health(version):
        code,raw=req('/health');health=json.loads(raw)
        assert code==200 and health['ok'] is True and health['version']==version and health['applied_migrations']==proof['migrations'] and health['pending_migrations']==0
        return health
    try:
        start();code,s=api('status');assert code==200 and s['success'] and not s['setup']['installed']
        body=dict(csrf=s['csrf'],storage_dir=str(storage),db=dict(host='127.0.0.1',port='3306',name=DB,user='root',password='fixture-db-only'),create_database=True,routing_probe_ok=True,owner_password='DisposableOwnerQA-123',emergency_password='DisposableEmergencyQA-123')
        body['db']['pass']=body['db'].pop('password')
        code,installed=api('install',body);assert code==200 and installed['success'] and installed['installed'] and installed['owner_initialized'] and not installed['paired']
        result['clean_setup_count']=1
        pair=dict(pairing_code=installed['pairing_code'],installation_id='fixture-first-transition',shared_secret=secrets.token_hex(32),display_name='Synthetic QA')
        code,paired=api('pair',pair);assert code==200 and paired['paired'] and paired['authority_epoch']==1
        result['pairing_count']=1
        check_health(proof['origin']['version'])
        sql(DB,"INSERT INTO guest_publish_revisions(installation_id,revision_id,content_hash,snapshot_json,media_manifest_json,generated_at) VALUES('fixture-first-transition','qa-revision',SHA2('qa-revision',256),'{}','[]',UTC_TIMESTAMP())")
        sql(DB,"INSERT INTO guest_active_revisions(installation_id,revision_id,activated_at) VALUES('fixture-first-transition','qa-revision',UTC_TIMESTAMP())")
        sql(DB,"INSERT INTO guest_availability_state(installation_id,version,payload_json,generated_at,last_sync_at) VALUES('fixture-first-transition',SHA2('qa-availability',256),'{}',UTC_TIMESTAMP(),UTC_TIMESTAMP())")
        keep={n:H((root/n).read_bytes()) for n in ['config.php','install.lock']+[n for n in old_files if b.stable(n) or b.recovery(n)]}
        stop();initial=snapshot(DB,tables)
        assert initial['guest_publish_revisions']['rows']==initial['guest_active_revisions']['rows']==initial['guest_availability_state']['rows']==1
        ledger=sql(DB,'SELECT * FROM schema_migrations ORDER BY version')
        assert initial['schema_migrations']['rows']==proof['migrations'] and sql(DB,'SELECT version FROM schema_migrations ORDER BY version').decode().splitlines()==list(target_profile['migrations'])
        result['initial_database_snapshot_sha256']=H(json.dumps(initial,sort_keys=True).encode())
        result['migration_ledger_sha256']=H(ledger);result['preserved_install_identity_sha256']=keep['install.lock']
        current=proof['origin']['version'];tree=proof['origin']['managed_tree_sha256'];committed=[];transactions=[]
        for index,(step,package,files) in enumerate(chain_inputs):
            phase='pretransition_backup_'+str(index)
            before=snapshot(DB,tables);verify_db_preservation(initial,before)
            assert sql(DB,'SELECT * FROM schema_migrations ORDER BY version')==ledger
            if index<2:
                restored=RESTORE if index==0 else RESTORE+'_jt'
                dump=r/('chain-before-'+str(index)+'.sql')
                with dump.open('xb') as fh:subprocess.run(['mariadb-dump',*args,'--single-transaction','--quick',DB],env=env,stdout=fh,stderr=log,check=True)
                assert dump.stat().st_size>100;backup_sha=H(dump.read_bytes())
                sql('',f'CREATE DATABASE {restored} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
                with dump.open('rb') as fh:subprocess.run(['mariadb',*args,restored],env=env,stdin=fh,stdout=subprocess.DEVNULL,stderr=log,check=True)
                assert snapshot(restored,tables)==before and snapshot(DB,tables)==before and H(dump.read_bytes())==backup_sha
                external.append((dump,backup_sha,restored,before))
                result['pretransition_backups'].append(dict(origin=current,backup_sha256=backup_sha,tables_restored=len(tables),exact_restore_before_upload=True,automatic_product_backup=False))
                persist();print('PASS independent pretransition restore before any upload:',current,flush=True)
            phase='stage_'+str(index)
            start();check_health(current);status=good('status')
            rs=status['routine_update']
            assert rs['active_version']==rs['current_version']==current and rs['managed_tree_sha256']==tree and rs['pending_verification'] is None and rs['activation_journal'] is None
            if index:
                assert rs['managed_tree_matches_expected'] is True and state()['active_product_tree_sha256']==tree
            wire=package;wire_raw=package.read_bytes();wire_sha=step['sha256']
            if index==0:
                diag=signed_path('/api/v1/local/diagnostics')
                inp=r/'live-bridge-input.json';inp.write_text(json.dumps({'status':status,'diagnostics':diag}))
                php=r'''require $argv[1].'/PublicEdgeSyncException.php';require $argv[1].'/PublicUpdatePackagePreflight.php';require $argv[1].'/PublicLegacyBridgePackage.php';$d=json_decode(file_get_contents($argv[2]),true,64,JSON_THROW_ON_ERROR);$c='Sokna\\Local\\Domain\\PublicEdge\\PublicLegacyBridgePackage';if(!$c::wantsBridge($argv[3],$d['status']))throw new RuntimeException('actual legacy bridge not selected');echo json_encode($c::materialize($argv[3],$d['status'],$d['diagnostics']),JSON_THROW_ON_ERROR);'''
                bridge=json.loads(subprocess.check_output(['php8.3','-r',php,str(r/'bridge-helper'),str(inp),str(package)]))
                inp.unlink();wire=P(bridge['path']);wire_raw=wire.read_bytes();wire_sha=H(wire_raw)
                prov=bridge['manifest']['provenance']['legacy_bridge_v1']
                assert bridge['input_sha256']==prov['input_sha256']==step['sha256'] and prov['base_product_tree_sha256']==tree and prov['target_product_tree_sha256']==step['tree']
            ep=step['route']
            try:
                upload=good(ep+'/upload/start',{'sha256':wire_sha,'size_bytes':len(wire_raw)})['upload']
                uid=upload['upload_id'];offset=upload['received_bytes'];assert offset==0
                for off in range(offset,len(wire_raw),65536):
                    chunk=wire_raw[off:off+65536]
                    result_chunk=good(ep+'/upload/chunk',{'upload_id':uid,'offset':off,'chunk_base64':base64.b64encode(chunk).decode(),'chunk_sha256':H(chunk)})['upload']
                    assert result_chunk['received_bytes']==off+len(chunk)
                good(ep+'/upload/finish',{'upload_id':uid})
                assert state()['staged']['package_sha256']==wire_sha and (root/'VERSION.txt').read_text().strip()==current
            finally:
                if index==0:wire.unlink(missing_ok=True)
            phase='activate_'+str(index)
            good(ep+'/activate');pending=state()['pending_verification'];journal=state()['activation_journal'];marker=storage/'routine-update-v2/activation.lock'
            assert pending['version']==step['version'] and marker.exists() and all((root/n).read_bytes()==v for n,v in files.items())
            tx=pending['transaction_id'];assert tx not in transactions;transactions.append(tx)
            if index==2:
                assert journal.get('lab_db_backup_required') is True and journal.get('lab_db_backup_verified') is True and pending.get('lab_db_backup_required') is True
                vault=storage/'maintenance-v4/public-db-recovery-v1';backup=vault/(tx+'.sokna-db');bound=vault/(tx+'.receipt')
                assert backup.is_file() and bound.is_file() and backup.stat().st_size>100
                backup_sha=H(backup.read_bytes());bound_sha=H(bound.read_bytes())
                helper=P(__file__).resolve().parent.parent/'db-backup-qa/backup-integration/restore_actual_fixture.php'
                profile_path=r/'origin-backup-profile.json';profile_path.write_text(json.dumps(target_profile))
                subprocess.run(['php8.3',str(helper),str(root),str(storage),tx,str(profile_path),H(profile_path.read_bytes())],check=True)
                restored=snapshot('sokna_integrated_restored_qa',tables);verify_db_preservation(before,restored)
                print('PASS guarded-owner encrypted backup independently restored before commit:',current,flush=True)
            phase='restart_and_commit_'+str(index)
            stop();assert state()['pending_verification']==pending and marker.exists();start()
            good(ep+'/commit');post=good('status')['routine_update'];st=state()
            assert st['active_version']==post['active_version']==step['version'] and st['active_product_tree_sha256']==post['managed_tree_sha256']==step['tree']
            assert post['managed_tree_matches_expected'] is True and st['previous_version']==current and st['pending_verification'] is None and st['activation_journal'] is None and st['staged'] is None and st['db_forward_fence'] is None and not marker.exists()
            if index==0:
                bridge_commit=st['legacy_bridge_commit']
                assert bridge_commit['transaction_id']==tx and bridge_commit['package_sha256']==wire_sha and bridge_commit['product_target_tree_sha256']==step['tree'] and st.get('bridge_unlock_pending') is False
            committed.append(step['version'])
            assert all(any(e['action']=='activate_commit' and e['version']==v for e in st['history']) for v in committed)
            check_health(step['version']);stop()
            after=snapshot(DB,tables);verify_db_preservation(before,after);verify_db_preservation(initial,after)
            assert sql(DB,'SELECT * FROM schema_migrations ORDER BY version')==ledger
            assert all(H((root/n).read_bytes())==v for n,v in keep.items())
            assert all((root/n).read_bytes()==v for n,v in files.items()) and H(package.read_bytes())==step['sha256']
            for dump,pin,restore_db,snap in external:assert H(dump.read_bytes())==pin and snapshot(restore_db,tables)==snap
            if index==2:assert H(backup.read_bytes())==backup_sha and H(bound.read_bytes())==bound_sha
            result['steps'].append(dict(origin=current,target=step['version'],package_sha256=step['sha256'],wire_sha256=wire_sha,
                target_tree_sha256=step['tree'],protocol=ep,transaction_id=tx,backup_sha256=backup_sha,
                independent_restore=True,tables_restored=len(tables),automatic_guarded_owner_backup=(index==2),
                previous_version=st['previous_version'],ledger_sha256=H(ledger),history_commits=list(committed),
                same_installation=True,protected_files_unchanged=True,non_audit_tables_preserved=True,
                restart_before_commit=True,pending_cleared=True,committed=True))
            persist();print('PASS continuous receiver commit:',current,'->',step['version'],flush=True)
            current=step['version'];tree=step['tree']
        assert H(archive.read_bytes())==proof['origin']['sha256'] and len(result['steps'])==3
        assert result['clean_setup_count']==result['pairing_count']==1
        result.update(status='PASS_EXACT_PUBLIC_RECEIVER_CONTINUITY_ONLY',database_continuity=True,ledger_continuity=True,
            same_paired_installation=True,all_package_inputs_unchanged=True,final_version=current,final_tree_sha256=tree,
            runtime_environment=dict(scope='DISPOSABLE_UBUNTU_PHP83_MARIADB114',php=subprocess.check_output(['php8.3','-r','echo PHP_VERSION;']).decode(),mariadb=sql(DB,'SELECT VERSION()').decode().strip()))
        persist();print('PASS JO JT JW JX continuous receiver, not Local sender or field acceptance',flush=True)
    except Exception as e:
        result.update(status='FAIL',failed_phase=phase,failure_type=type(e).__name__);persist();raise

if chain:
    try:run_receiver_continuity()
    finally:stop();log.close()
    sys.exit(0)

try:
    start();code,s=api('status');assert code==200 and s['success'] and not s['setup']['installed']
    body=dict(csrf=s['csrf'],storage_dir=str(storage),db=dict(host='127.0.0.1',port='3306',name=DB,user='root',password='fixture-db-only',pass_='fixture-db-only'),create_database=True,routing_probe_ok=True,owner_password='DisposableOwnerQA-123',emergency_password='DisposableEmergencyQA-123');body['db']['pass']=body['db'].pop('pass_')
    code,bad=api('install',dict(body,csrf='invalid'));assert code==403 and not (root/'config.php').exists()
    code,installed=api('install',body);assert code==200 and installed['success'] and installed['installed'] and installed['owner_initialized'] and not installed['paired']
    pair=dict(pairing_code=installed['pairing_code'],installation_id='fixture-first-transition',shared_secret=secrets.token_hex(32),display_name='Synthetic QA')
    code,paired=api('pair',pair);assert code==200 and paired['paired'] and paired['authority_epoch']==1
    code,h=req('/health');health=json.loads(h);assert code==200 and health['ok'] and health['version']==proof['origin']['version'] and health['applied_migrations']==proof['migrations'] and health['pending_migrations']==0
    state=lambda:json.loads((storage/'routine-update-v2/state.json').read_bytes())
    assert state()['active_product_tree_sha256']==proof['origin']['managed_tree_sha256']
    # Seed nonempty business-like data, then quiesce the isolated HTTP process
    # before the independent snapshot. There are no external writers here.
    sql(DB,"INSERT INTO guest_publish_revisions(installation_id,revision_id,content_hash,snapshot_json,media_manifest_json,generated_at) VALUES('fixture-first-transition','qa-revision',SHA2('qa-revision',256),'{}','[]',UTC_TIMESTAMP())")
    stop();before=snapshot(DB,origin_profile['tables']);assert before['schema_migrations']['rows']==len(origin_profile['migrations']) and before['guest_publish_revisions']['rows']==1
    assert sql(DB,'SELECT version FROM schema_migrations ORDER BY version').decode().splitlines()==list(origin_profile['migrations'])
    ledger_before=sql(DB,'SELECT * FROM schema_migrations ORDER BY version').splitlines()
    audit_tables={'request_nonces','public_emergency_audit','auth_security_audit'}
    if not guarded:
        dump=r/'pretransition-fixture.sql'
        with dump.open('xb') as f:subprocess.run(['mariadb-dump',*args,'--single-transaction','--quick',DB],env=env,stdout=f,stderr=log,check=True)
        assert dump.stat().st_size>100;dump_sha=H(dump.read_bytes())
        sql('',f'CREATE DATABASE {RESTORE} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
        with dump.open('rb') as f:subprocess.run(['mariadb',*args,RESTORE],env=env,stdin=f,stdout=subprocess.DEVNULL,stderr=log,check=True)
        assert snapshot(RESTORE,origin_profile['tables'])==before and snapshot(DB,origin_profile['tables'])==before and H(dump.read_bytes())==dump_sha
        print('PASS independent fixture backup and restore of all '+str(len(before))+' origin tables before transition',flush=True)
    protected=['config.php','install.lock','emergency.php','recovery.php','src/Recovery/StableRecoveryService.php']
    with zipfile.ZipFile(archive) as z:protected+=list(n for n in z.namelist() if n.startswith('src/Emergency/'))
    keep={n:H((root/n).read_bytes()) for n in protected};trust=root/'resources/update-trust-v1.json';trust_hash=H(trust.read_bytes()) if trust.is_file() else None
    start()
    def signed(action,fields=None):
        path='/api/v1/local/update/'+action;data=json.dumps({'authority_epoch':1,**(fields or {})},separators=(',',':')).encode();ts=str(int(time.time()));nonce=secrets.token_hex(18)
        signature=hmac.new(pair['shared_secret'].encode(),'\n'.join(['sokna-relay-v1','POST',path,ts,nonce,H(data)]).encode(),'sha256').hexdigest()
        code,res=req(path,data,headers={'Content-Type':'application/json','X-Sokna-Installation':pair['installation_id'],'X-Sokna-Timestamp':ts,'X-Sokna-Nonce':nonce,'X-Sokna-Signature':signature});return code,json.loads(res)
    def good(action,fields=None):
        code,res=signed(action,fields);assert code==200 and res.get('ok') is True,(action,code,res.get('error'));return res
    emergency_client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def emergency(action='',fields=None,multipart=False):
        data=None;headers={}
        if fields is not None:
            if multipart:
                boundary='fixture-'+secrets.token_hex(10)
                parts=[('--'+boundary+'\r\nContent-Disposition: form-data; name="'+n+'"\r\n\r\n'+v+'\r\n').encode() for n,v in fields.items()]
                parts += [('--'+boundary+'\r\nContent-Disposition: form-data; name="package"; filename="fixture.zip"\r\nContent-Type: application/zip\r\n\r\n').encode(),raw,b'\r\n',('--'+boundary+'--\r\n').encode()]
                data=b''.join(parts);headers={'Content-Type':'multipart/form-data; boundary='+boundary}
            else:data=urllib.parse.urlencode(fields).encode();headers={'Content-Type':'application/x-www-form-urlencoded'}
        code,res=req('/emergency.php'+('?action='+action if action else ''),data,emergency_client,headers);assert code==200,(action,code);return res.decode()
    def token(page):
        m=re.search(r'name="csrf" value="([a-f0-9]{48})"',page);assert m,'CSRF_FIELD';return m.group(1)
    if route=='routine':
        u=good('v3/upload/start',{'sha256':H(raw),'size_bytes':len(raw)})['upload']['upload_id']
        for off in range(0,len(raw),262144):
            chunk=raw[off:off+262144];good('v3/upload/chunk',{'upload_id':u,'offset':off,'chunk_base64':base64.b64encode(chunk).decode(),'chunk_sha256':H(chunk)})
        good('v3/upload/finish',{'upload_id':u});assert state()['staged']['package_sha256']==H(raw)
        assert (root/'VERSION.txt').read_text().strip()==proof['origin']['version'];good('v3/activate')
    else:
        page=emergency('login',{'csrf':token(emergency()),'emergency_password':body['emergency_password']});page=emergency('stage',{'csrf':token(page)},multipart=True)
        assert state()['staged']['package_sha256']==H(raw) and (root/'VERSION.txt').read_text().strip()==proof['origin']['version']
        emergency('activate',{'csrf':token(page),'confirmation':'activate'})
    pending=state()['pending_verification'];journal=state()['activation_journal'];marker=storage/'routine-update-v2/activation.lock'
    assert pending['version']==proof['target_version'] and marker.exists()
    assert all(H((root/n).read_bytes())==h for n,h in payload.items())
    if guarded:
        assert journal.get('lab_db_backup_required') is True and journal.get('lab_db_backup_verified') is True and pending.get('lab_db_backup_required') is True
        tx=pending['transaction_id'];vault=storage/'maintenance-v4/public-db-recovery-v1';backup=vault/(tx+'.sokna-db');bound=vault/(tx+'.receipt')
        assert backup.is_file() and bound.is_file() and backup.stat().st_size>100
        dump_sha=H(backup.read_bytes());bound_sha=H(bound.read_bytes())
        helper=P(__file__).resolve().parent.parent/'db-backup-qa/backup-integration/restore_actual_fixture.php'
        profile_path=r/'origin-backup-profile.json';profile_path.write_text(json.dumps(origin_profile))
        subprocess.run(['php8.3',str(helper),str(root),str(storage),tx,str(profile_path),H(profile_path.read_bytes())],check=True)
        # The independent restore is compared to the pre-activation snapshot, not merely the live post-activation database.
        restored=snapshot('sokna_integrated_restored_qa',origin_profile['tables'])
        assert all(restored[n]==before[n] for n in before if n not in audit_tables)
        assert all(restored[n]['ddl_structure_sha256']==before[n]['ddl_structure_sha256'] for n in before)
        print('PASS actual guarded-owner encrypted transaction backup independently restored',flush=True)
    # Restart between activation and commit. This exercises an actual process
    # restart, not an injected failure during file replacement or DDL.
    stop();assert state()['pending_verification']==pending and marker.exists();start()
    if route=='routine':
        code,denied=signed('v2/commit');assert code==409 and denied['error']=='public_update_v3_required';good('v3/commit')
    else:emergency('commit',{'csrf':token(emergency()),'confirmation':'commit'})
    st=state();assert st['active_version']==proof['target_version'] and st['active_product_tree_sha256']==proof['target_tree_sha256'] and st['pending_verification'] is None and not marker.exists()
    code,h=req('/health');health=json.loads(h);assert code==200 and health['ok'] and health['version']==proof['target_version'] and health['applied_migrations']==len(target_profile['migrations']) and health['pending_migrations']==0
    stop();after=snapshot(DB,target_profile['tables']);assert sql(DB,'SELECT version FROM schema_migrations ORDER BY version').decode().splitlines()==list(target_profile['migrations'])
    # This generic scenario proves append-only migration ledgers and exact existing table preservation.
    # Schema/data transformations of an existing table require separate reviewed scenario evidence.
    if registered:assert all(before[n]['ddl_structure_sha256']==after[n]['ddl_structure_sha256'] for n in before),'EXISTING_TABLE_SCHEMA_CHANGED_REQUIRES_TARGETED_QA'
    assert sql(DB,'SELECT * FROM schema_migrations ORDER BY version').splitlines()[:len(ledger_before)]==ledger_before
    changed={n for n in before if before[n]!=after[n]}
    allowed=set(audit_tables)
    if origin_profile['migrations']!=target_profile['migrations']:allowed.add('schema_migrations')
    assert changed <= allowed,sorted(changed)
    assert after['schema_migrations']['rows']==len(target_profile['migrations'])
    if guarded:assert H(backup.read_bytes())==dump_sha and H(bound.read_bytes())==bound_sha
    else:assert snapshot(RESTORE,origin_profile['tables'])==before and H(dump.read_bytes())==dump_sha
    assert all(H((root/n).read_bytes())==h for n,h in keep.items()) and (H(trust.read_bytes()) if trust.is_file() else None)==trust_hash
    assert all(H((root/n).read_bytes())==h for n,h in payload.items()) and H(update.read_bytes())==H(raw)
    result={**proof,'native_acceptance':('PASS_REGISTERED_GUARDED_ORIGIN_FIXTURE_ONLY' if registered else 'PASS_EXACT_GUARDED_ORIGIN_FIXTURE_ONLY' if guarded else 'PASS_EXACT_DISPOSABLE_TRANSITION_ONLY'),'route':route,'exact_update_committed':True,'restart_before_commit':True,'independent_fixture_backup_restore':not guarded,'automatic_guarded_owner_backup_restore':guarded,'backup_sha256':dump_sha,'tables_restored':len(before),'origin_tables':origin_profile['tables'],'target_tables':target_profile['tables'],'origin_migrations':origin_profile['migrations'],'target_migrations':target_profile['migrations'],'new_tables':sorted(set(after)-set(before)),'business_tables_preserved':True,'changed_audit_tables':sorted(changed),'automatic_first_transition_backup_proven':False,'guarded_origin_backup_required':bool(journal.get('lab_db_backup_required',False)),'production_authorized':False}
    if registered:
        result['runtime_environment']=dict(scope='DISPOSABLE_UBUNTU_PHP83_MARIADB114',php=subprocess.check_output(['php8.3','-r','echo PHP_VERSION;']).decode(),mariadb=sql(DB,'SELECT VERSION()').decode().strip(),runner_image=os.environ.get('ImageVersion','UNKNOWN'))
    (r/'transition-receipt.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS '+profile+' in disposable CI only',flush=True)
finally:
    stop();log.close()
