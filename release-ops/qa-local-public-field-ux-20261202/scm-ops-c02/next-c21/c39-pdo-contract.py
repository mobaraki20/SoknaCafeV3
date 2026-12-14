"""C39: exercise the unchanged Maintenance PHP helper and accepted PDO patch
against a genuine, disposable HL database. No stage, activation or package build."""
import hashlib,io,json,os,pathlib,subprocess,sys,zipfile
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
B=lambda b:hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
here=P(__file__).resolve().parent
r=P(os.environ['RUNNER_TEMP']).resolve()
assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_ENVIRONMENT')=='github-hosted' and os.getenv('SOKNA_QA_DISPOSABLE')=='YES'
assert os.getenv('QA_DB_PASSWORD')=='synthetic-cp116-ci-only'
out=r/'c39-pdo-receipts';out.mkdir()
receipt={'status':'FAIL','source_commit':os.environ['GITHUB_SHA'],'scope':'REAL_PDO_AND_UNCHANGED_EMBEDDED_PHP_HELPER_ONLY','native_panel':'NOT_RUN','distribution_authorized':False,'checks':{},'helper_calls':{}}
def save():
    (out/'pdo-contract-receipt.json').write_text(json.dumps(receipt,indent=2))
def ck(v,n):
    receipt['checks'][n]=bool(v);save()
    if not v:raise RuntimeError(n)
def unzip(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None
        names=z.namelist()
        assert len(names)==len(set(names)) and all(not P(n).is_absolute() and '..' not in P(n).parts and '\\' not in n for n in names)
        return {n:z.read(n) for n in names if not n.endswith('/')}
def exact(path,outer,websha):
    raw=path.read_bytes();assert H(raw)==outer
    d=unzip(raw);m=json.loads(d['release-set.json']);w=d['artifacts/local/web.zip']
    assert H(w)==websha and m['status']=='QA_ONLY_NOT_INSTALL' and not m['for_install'] and not m['production_pass'] and m['signature'] is None
    return m,unzip(w)
def write(d,root):
    for name,value in d.items():
        p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(value)
def snapshot(root):
    return {p.relative_to(root).as_posix():H(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
def run(argv):
    return subprocess.run(argv,capture_output=True,timeout=240)
def php(*args):
    return run(['php','-d','error_reporting=-1','-d','display_errors=1','-d','log_errors=1',*map(str,args)])
def fp(d):
    entries={P(n).stem:H(v) for n,v in d.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
    return ('migration-ledger-sha256-v1:'+H(''.join(n+'\0'+h+'\n' for n,h in sorted(entries.items())).encode()),entries)
try:
    hl,old=exact(r/'hl/LOCAL-231HL-PURCHASE-QA-NOT-INSTALL.zip','ae83d160bdd546a7a94f9e61f39546248fc70cfea137b4a7a3b33bd6e8270792','e3b2ae86171a9174e9fc51d4159902d60dd514e2337571002257f6f51c95b20d')
    hn,new=exact(r/'hn2/LOCAL-231HN2-CUMULATIVE-HL-QA-NOT-INSTALL.zip','617b4637bfa6b0fe47afd5737b79e35fcbdd910763899be4480e819bf04f2536','cc475f52e495dbe5275b7015f6c8d45139c939ddfad24e0bf0bdc69538496dfb')
    ck(hn['supported_baselines']==[{'local':hl['targets']['local']}],'exact_cumulative_origin')
    f0,c0=fp(old);f1,c1=fp(new)
    ck(len(c0)==95 and len(c1)==97 and all(c1[n]==v for n,v in c0.items()) and f0==hl['targets']['local']['schema_fingerprint'] and f1==hn['targets']['local']['schema_fingerprint'],'exact_95_97_append_only_catalog')
    w=r/'next-c21';source=w/'base/HK';target=w/'HK';original=w/'original-HN2'
    write(old,source);write(new,target);write(new,original)
    before=snapshot(source);original_before=snapshot(original)
    patch=here/'C38-PDO-COMPATIBILITY-SOURCE-ONLY.patch'
    ck(H(patch.read_bytes())=='e2fc2a5de347707b1bcb133eb5d4e462308f3c657523ec8cb4d99eab2192419b','exact_accepted_C38_patch')
    expected={'src/Core/Database.php':('ebffc3d17f94e0793bcacedead33ea520199c730298b12ff32b4ab23cbef6265','1fd882feaa4c2c97c31cff2219aa12b3553bddc10a20eb3974bd39b77306f643'),'src/Setup/BrowserSetupService.php':('762becd3775f94ff42f76e8498f1a085b7900fbc32a8dabd342c3722b819c70f','f20d2fc86caf22cda3dde4be9732eb00e142e6501b7e2614b76927a1648acd2f')}
    ck(all(H(old[n])==H(new[n])==h[0] for n,h in expected.items()),'exact_source_target_before')
    q=subprocess.run(['git','apply','--check',str(patch)],cwd=target,capture_output=True);ck(q.returncode==0,'patch_applies_to_exact_HN2')
    q=subprocess.run(['git','apply',str(patch)],cwd=target,capture_output=True);ck(q.returncode==0,'patch_applied_to_workspace_only')
    delta={n for n,h in snapshot(target).items() if original_before.get(n)!=h}
    ck(delta==set(expected) and all(H((target/n).read_bytes())==h[1] for n,h in expected.items()),'only_two_expected_after_bytes')
    maint=P('maintenance-r1/windows/maintenance/src/Sokna.Maintenance.Core')
    head=subprocess.check_output(['git','-C','maintenance-r1','rev-parse','HEAD'],text=True).strip()
    helper=(maint/'RoutineLocalDatabase.php').read_bytes()
    ck(head=='a72325a1828b019cecdb71d7e72e98c6df0797a0' and B(helper)== 'd15da6e2a8bc178666d1289b1c227c4e74a0446c' and B((maint/'RoutineLocalDatabase.cs').read_bytes())=='c38a01f4da7f686f9f4f4966097a7e661b0096a0','exact_R1_helper_and_csharp_contract')
    receipt['php_version']=subprocess.check_output(['php','-r','echo PHP_VERSION;'],text=True).strip()
    series=os.environ['C39_PHP_SERIES'];ck(receipt['php_version'].startswith(series+'.'),'requested_php_runtime')
    # Original HL setup is only a disposable baseline fixture, not a new clean acceptance.
    seed=php(here/'next-db-setup.php',target,source,out)
    ck(seed.returncode==0 and b'PASS baseline actual setup' in seed.stdout,'actual_HL_setup_fixture')
    installed=snapshot(source)
    receipt['setup_extra_paths']=sorted(set(installed)-set(before))
    receipt['setup_managed_changes']=sorted(n for n,v in before.items() if installed.get(n)!=v)
    ck(receipt['setup_extra_paths']==['.sokna-installation.json'] and not receipt['setup_managed_changes'],'standard_setup_adds_only_binding_preserves_managed_bytes')
    binding=json.loads((source/'.sokna-installation.json').read_bytes())
    ck(binding['format']=='sokna-local-installation-binding-v1' and binding['web_version']==hl['targets']['local']['version'] and bool(binding['installation_id']),'standard_fixture_binding_valid')
    cfg=source.parent/'config.php'
    ck(cfg.is_file(),'actual_fixture_config')
    # Same fixture configuration placement used by the accepted C33 direct test.
    # Both extracted candidate roots have their real product-required parent config.
    (target.parent/'config.php').write_bytes(cfg.read_bytes())
    ck(H((target.parent/'config.php').read_bytes())==H(cfg.read_bytes()),'fixture_parent_config_contract')
    plan={'SourceFingerprint':f0,'TargetFingerprint':f1,'SourceHead':sorted(c0)[-1],'TargetHead':sorted(c1)[-1],'SourceCount':95,'TargetCount':97}
    def call(label,tgt,mode,p):
        # Same arguments and exact embedded code as RoutineLocalDatabase.Run.
        code=helper.decode().replace('<?php','')
        q=php('-r',code,source.parent,source,tgt,mode,json.dumps(p),'','')
        raw=q.stdout.strip()
        info={'exit':q.returncode,'exact_sentinel':raw==b'SOKNA_DATABASE_OK','stdout_deprecation':b'Deprecated' in q.stdout,'stderr_deprecation':b'Deprecated' in q.stderr,'sentinel_present':b'SOKNA_DATABASE_OK' in q.stdout}
        receipt['helper_calls'][label]=info;save();return info
    # Test the real public setup connectivity function, plus native prepared
    # statements and buffered results on the actual product connection.
    witness=r/'c39-pdo-witness.php'
    witness.write_text(r"""<?php
declare(strict_types=1);
[$_, $target,$config,$mode]=$argv;
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted')exit(2);
require $target.'/bootstrap.php';require_once $target.'/src/Setup/BrowserSetupService.php';
$cfg=require $config;
if(($cfg['db']['host']??null)!=='127.0.0.1'||($cfg['db']['name']??null)!=='sokna_c21_notification')exit(3);
$p=\Sokna\Local\Core\Database::connect(\Sokna\Local\Core\Config::fromArray($cfg));
if((int)$p->query('SELECT COUNT(*) FROM schema_migrations')->fetchColumn()!==($mode==='accounts-after'?97:95))exit(4);
if((int)$p->query("SELECT COUNT(*) FROM schema_migration_statements WHERE state<>'applied'")->fetchColumn()!==0)exit(5);
if($p->getAttribute(PDO::ATTR_EMULATE_PREPARES)||$p->getAttribute(PDO::ATTR_ERRMODE)!==PDO::ERRMODE_EXCEPTION||$p->query('SELECT @@session.time_zone')->fetchColumn()!=='+03:30')exit(6);
$s=$p->prepare('SELECT ? AS witness UNION ALL SELECT ?');$s->execute([17,19]);
if((int)$p->query('SELECT 23')->fetchColumn()!==23||$s->fetch(PDO::FETCH_ASSOC)['witness']!=17||$s->fetch(PDO::FETCH_ASSOC)['witness']!=19)exit(7);
$s->closeCursor();
if($mode==='connection'){
 $setup=new \Sokna\Local\Setup\BrowserSetupService(dirname($target),$target);
 $a=$setup->testDatabase($cfg['db'],false);
 if(empty($a['ok'])||empty($a['compatible']))exit(8);
 echo 'C39_REAL_PDO_OK';
}else{
 // Fixture-only digest, held in memory and never included in the receipt.
 $tables=str_starts_with($mode,'accounts-')?['users','personnel','remote_user_credentials','user_capabilities','user_preparation_areas','items','categories']:['schema_migrations','schema_migration_statements','users','personnel'];
 $rows=[];foreach($tables as $t){$v=$p->query('SELECT * FROM '.$t)->fetchAll(PDO::FETCH_ASSOC);$v=array_map('serialize',$v);sort($v,SORT_STRING);$rows[$t]=$v;}
 echo hash('sha256',serialize($rows));
}
""",encoding='utf-8')
    # Use patched client for read-only inspection; no operation on original HL files.
    before_db=php(witness,target,cfg,'digest')
    ck(before_db.returncode==0 and len(before_db.stdout.strip())==64 and not before_db.stderr,'actual_95_ledger_and_account_digest')
    # Compare original target with patched target, with E_ALL and display_errors=1.
    legacy=call('original_HN2_inspect',original,'inspect',plan)
    if series=='8.5':
        ck(legacy['exit']==0 and legacy['sentinel_present'] and legacy['stdout_deprecation'] and not legacy['exact_sentinel'],'actual_legacy_PHP85_contract_failure')
    else:
        ck(legacy['exit']==0 and legacy['exact_sentinel'],'actual_legacy_PHP83_baseline')
    # Independently use original HL itself as helper code root, not as the normal target.
    same={**plan,'TargetFingerprint':f0,'TargetHead':sorted(c0)[-1],'TargetCount':95}
    oldcall=call('HL_same_root_inspect',source,'inspect',same)
    ck(oldcall['exit']==0 and oldcall['sentinel_present'] and (oldcall['exact_sentinel']==(series=='8.3')),'actual_old_code_root_behavior')
    for mode in ('inspect','preflight'):
        x=call('patched_HN2_'+mode,target,mode,plan)
        ck(x['exit']==0 and x['exact_sentinel'] and not x['stdout_deprecation'] and not x['stderr_deprecation'],'patched_target_'+mode+'_exact_contract')
    bad=call('wrong_catalog_rejected',target,'inspect',{**plan,'SourceFingerprint':'invalid'})
    ck(bad['exit']==66 and not bad['sentinel_present'],'catalog_guard_unchanged')

    conn=php(witness,target,cfg,'connection')
    ck(conn.returncode==0 and conn.stdout.strip()==b'C39_REAL_PDO_OK' and not conn.stderr,'actual_PDO_buffered_native_prepare_setup_connection')
    after_db=php(witness,target,cfg,'digest')
    ck(after_db.returncode==0 and before_db.stdout==after_db.stdout,'readonly_helper_and_connection_preserve_fixture_rows')
    ck(snapshot(source)==installed and snapshot(original)==original_before,'original_HL_installed_binding_and_HN2_web_bytes_unchanged_after_readonly')
    # Exercise the unchanged embedded apply operation on the disposable
    # already-qualified HL schema only, never a package admission/slot switch.
    account_before=php(witness,target,cfg,'accounts-before')
    ck(account_before.returncode==0 and len(account_before.stdout.strip())==64 and not account_before.stderr,'actual_preservation_digest_before_forward')
    cfg_pin=H(cfg.read_bytes());target_pin=snapshot(target)
    result=call('patched_HN2_apply',target,'apply',plan)
    ck(result['exit']==0 and result['exact_sentinel'] and not result['stdout_deprecation'] and not result['stderr_deprecation'],'actual_R1_helper_forward_migration')
    account_after=php(witness,target,cfg,'accounts-after')
    ck(account_after.returncode==0 and account_after.stdout==account_before.stdout and not account_after.stderr,'ledger_97_and_account_catalog_preserved')
    repeat=call('patched_HN2_apply_retry',target,'apply',plan)
    ck(repeat['exit']==0 and repeat['exact_sentinel'] and not repeat['stdout_deprecation'] and not repeat['stderr_deprecation'],'actual_R1_helper_forward_idempotent')
    again=php(witness,target,cfg,'accounts-after')
    ck(again.returncode==0 and again.stdout==account_before.stdout,'forward_retry_preserves_account_catalog')
    ck(H(cfg.read_bytes())==cfg_pin and snapshot(source)==installed and snapshot(original)==original_before and snapshot(target)==target_pin,'all_web_config_binding_bytes_unchanged_after_forward')
    receipt['status']='PASS_REAL_PDO_AND_EXACT_R1_PHP_HELPER_READONLY_FORWARD_SCOPE'
    save()
    print(receipt['status'],receipt['php_version'])
except Exception:
    save();raise
