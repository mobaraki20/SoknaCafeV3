"""Independent database-only backup/restore test of the existing R1 helper and immutable HN3. No Windows stage, activation, faults, or slot changes."""
import hashlib,io,json,os,pathlib,subprocess,sys,zipfile
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
B=lambda b:hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
here=P(__file__).resolve().parent
r=P(os.environ['RUNNER_TEMP']).resolve()
assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_ENVIRONMENT')=='github-hosted' and os.getenv('SOKNA_QA_DISPOSABLE')=='YES'
assert os.getenv('QA_DB_PASSWORD')=='synthetic-cp116-ci-only'
out=r/'c40-backup-receipts';out.mkdir()
receipt={'status':'FAIL','source_commit':os.environ['GITHUB_SHA'],'scope':'EXACT_R1_PHP_BACKUP_AND_SEPARATE_MARIADB_RESTORE_ONLY','native_panel':'NOT_RUN','distribution_authorized':False,'checks':{},'helper_calls':{}}
def save():
    (out/'backup-contract-receipt.json').write_text(json.dumps(receipt,indent=2))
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
os.umask(0o077)
import tempfile,shutil,re
receipt['package_sha256']='db9f436772b1832683f1014e0963a1bf5286a8bca2ddcde1083e6196ead21782'
receipt['maintenance_source']='a72325a1828b019cecdb71d7e72e98c6df0797a0'
receipt['native_recovery']='NOT_RUN'
receipt['production_authorized']=False
receipt['global_database_accounts_or_grants']='NOT_TESTED'
receipt['media_restore']='NOT_TESTED'
save()
try:
    hl,old=exact(r/'hl/LOCAL-231HL-PURCHASE-QA-NOT-INSTALL.zip','ae83d160bdd546a7a94f9e61f39546248fc70cfea137b4a7a3b33bd6e8270792','e3b2ae86171a9174e9fc51d4159902d60dd514e2337571002257f6f51c95b20d')
    hn,new=exact(r/'hn3/LOCAL-231HN3-CUMULATIVE-HL-QA-NOT-INSTALL.zip',receipt['package_sha256'],'4b1594e58a632e144271fd6ad26484f5df0cd96c8b528756392833429b74fa3e')
    ck(hn['supported_baselines']==[{'local':hl['targets']['local']}],'unchanged_exact_cumulative_origin')
    f0,c0=fp(old);f1,c1=fp(new)
    ck(len(c0)==95 and len(c1)==97 and all(c1[n]==v for n,v in c0.items()) and f0==hl['targets']['local']['schema_fingerprint'] and f1==hn['targets']['local']['schema_fingerprint'],'catalog_pins_for_backup')
    w=r/'next-c21';source=w/'base/HK';target=w/'HK'
    write(old,source);write(new,target)
    before=snapshot(source);target_pin=snapshot(target)
    maint=P('maintenance-r1/windows/maintenance/src/Sokna.Maintenance.Core')
    head=subprocess.check_output(['git','-C','maintenance-r1','rev-parse','HEAD'],text=True).strip()
    helper=(maint/'RoutineLocalDatabase.php').read_bytes()
    ck(head==receipt['maintenance_source'] and B(helper)=='d15da6e2a8bc178666d1289b1c227c4e74a0446c' and B((maint/'RoutineLocalDatabase.cs').read_bytes())=='c38a01f4da7f686f9f4f4966097a7e661b0096a0','unchanged_exact_R1_helper')
    receipt['php_version']=subprocess.check_output(['php','-r','echo PHP_VERSION;'],text=True).strip()
    ck(receipt['php_version'].startswith('8.5.'),'affected_php85_runtime')
    dump=shutil.which('mariadb-dump');client=shutil.which('mariadb')
    ck(bool(dump and client),'native_mariadb_client_tools')
    receipt['dump_client_version']=subprocess.check_output([dump,'--version'],text=True).strip()
    seed=php(here/'next-db-setup.php',target,source,out)
    ck(seed.returncode==0 and b'PASS baseline actual setup' in seed.stdout,'standard_HL_fixture_only')
    installed=snapshot(source)
    ck(sorted(set(installed)-set(before))==['.sokna-installation.json'] and all(installed[n]==v for n,v in before.items()),'setup_preserves_all_managed_source_bytes')
    cfg=source.parent/'config.php'
    ck(cfg.is_file(),'fixture_config_exists')
    cfg_pin=H(cfg.read_bytes())
    (target.parent/'config.php').write_bytes(cfg.read_bytes())
    plan={'SourceFingerprint':f0,'TargetFingerprint':f1,'SourceHead':sorted(c0)[-1],'TargetHead':sorted(c1)[-1],'SourceCount':95,'TargetCount':97}
    def call(label,mode,backup,dump_path):
        q=php('-r',helper.decode().replace('<?php',''),source.parent,source,target,mode,json.dumps(plan),backup,dump_path)
        info={'exit':q.returncode,'exact_sentinel':q.stdout.strip()==b'SOKNA_DATABASE_OK','sentinel_present':b'SOKNA_DATABASE_OK' in q.stdout,'diagnostic_output':bool(q.stderr.strip()),'deprecation':b'Deprecated' in q.stdout+q.stderr}
        receipt['helper_calls'][label]=info;save();return info
    witness=r/'c40-backup-witness.php'
    witness.write_text(r"""<?php
declare(strict_types=1);
[$_, $target,$config,$port,$mode]=$argv;
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted'||!in_array($port,['3306','3307'],true))exit(2);
require $target.'/bootstrap.php';
$cfg=require $config;
if(($cfg['db']['host']??null)!=='127.0.0.1'||($cfg['db']['name']??null)!=='sokna_c21_notification')exit(3);
$cfg['db']['port']=(int)$port;
if($mode==='empty'){
 $p=new PDO('mysql:host=127.0.0.1;port='.$port.';charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
 if(array_diff($p->query('SHOW DATABASES')->fetchAll(PDO::FETCH_COLUMN),['information_schema','mysql','performance_schema','sys']))exit(4);
 echo json_encode(['empty'=>true,'server'=>(string)$p->query('SELECT @@hostname')->fetchColumn()],JSON_THROW_ON_ERROR);
 exit;
}
$p=\Sokna\Local\Core\Database::connect(\Sokna\Local\Core\Config::fromArray($cfg));
if((int)$p->query('SELECT COUNT(*) FROM schema_migrations')->fetchColumn()!==95)exit(5);
if((int)$p->query("SELECT COUNT(*) FROM schema_migration_statements WHERE state<>'applied'")->fetchColumn()!==0)exit(6);
$tables=$p->query("SELECT TABLE_NAME,TABLE_TYPE,ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME")->fetchAll(PDO::FETCH_ASSOC);
$all=[];$rowCount=0;$baseCount=0;
foreach($tables as $t){
 $n=$t['TABLE_NAME'];if(!preg_match('/^[a-zA-Z0-9_]+$/D',$n))exit(7);
 $ddl=$p->query('SHOW CREATE TABLE '.$n)->fetch(PDO::FETCH_NUM)[1];
 if($t['TABLE_TYPE']==='BASE TABLE'){
  if($t['ENGINE']!=='InnoDB')exit(8);
  $baseCount++;$rows=$p->query('SELECT * FROM '.$n)->fetchAll(PDO::FETCH_ASSOC);$rowCount+=count($rows);
  $rows=array_map('serialize',$rows);sort($rows,SORT_STRING);$all[$n]=['definition'=>$ddl,'rows'=>$rows];
 }else{$all[$n]=['definition'=>$ddl];}
}
if($baseCount<50||(int)$p->query('SELECT COUNT(*) FROM users')->fetchColumn()<1)exit(9);
$triggers=$p->query("SELECT TRIGGER_NAME,EVENT_MANIPULATION,EVENT_OBJECT_TABLE,ACTION_ORDER,ACTION_STATEMENT,ACTION_TIMING,SQL_MODE FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE() ORDER BY TRIGGER_NAME")->fetchAll(PDO::FETCH_ASSOC);
$routines=$p->query("SELECT ROUTINE_NAME,ROUTINE_TYPE,ROUTINE_DEFINITION,SQL_MODE FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA=DATABASE() ORDER BY ROUTINE_NAME")->fetchAll(PDO::FETCH_ASSOC);
$events=$p->query("SELECT EVENT_NAME,EVENT_DEFINITION,STATUS FROM information_schema.EVENTS WHERE EVENT_SCHEMA=DATABASE() ORDER BY EVENT_NAME")->fetchAll(PDO::FETCH_ASSOC);
// Digests are private in-memory comparison values. Never included in the exported receipt.
echo json_encode(['digest'=>hash('sha256',serialize([$all,$triggers,$routines,$events])),'tables'=>$baseCount,'rows'=>$rowCount,'triggers'=>count($triggers),'routines'=>count($routines),'events'=>count($events),'server'=>(string)$p->query('SELECT @@hostname')->fetchColumn(),'server_version'=>(string)$p->query('SELECT VERSION()')->fetchColumn()],JSON_THROW_ON_ERROR);
""",encoding='utf-8')
    def snap(port,mode='snapshot'):
        q=php(witness,target,cfg,str(port),mode)
        if q.returncode!=0 or q.stderr.strip():raise RuntimeError('DATABASE_WITNESS_FAILED_'+str(port)+'_'+str(q.returncode))
        return json.loads(q.stdout)
    original=snap(3306);empty=snap(3307,'empty')
    ck(empty['empty'] and empty['server']!=original['server'],'separate_restore_engine_initially_empty')
    with tempfile.TemporaryDirectory(prefix='c40-private-db-',dir=r) as d:
        private=P(d);backup=private/'before.sql'
        invalid=call('absent_dump_tool','backup-preflight','',str(private/'absent'))
        ck(invalid['exit']==82 and not invalid['sentinel_present'],'missing_dump_tool_rejected')
        preflight=call('backup_preflight','backup-preflight','',dump)
        ck(preflight['exit']==0 and preflight['exact_sentinel'] and not preflight['diagnostic_output'] and not preflight['deprecation'] and not list(private.iterdir()),'backup_preflight_exact_without_creating_files')
        actual=call('backup','backup',str(backup),dump)
        ck(actual['exit']==0 and actual['exact_sentinel'] and not actual['diagnostic_output'] and not actual['deprecation'],'real_R1_backup_exact_contract')
        ck(backup.is_file() and backup.stat().st_size>=200 and sorted(p.name for p in private.iterdir())==['before.sql'],'actual_dump_and_private_temporary_files_removed')
        bsha=H(backup.read_bytes());receipt['backup_bytes']=backup.stat().st_size
        ck(snap(3306)==original,'source_database_unchanged_after_backup')
        env=dict(os.environ);env['MYSQL_PWD']=os.environ['QA_DB_PASSWORD']
        with backup.open('rb') as f:
            p=subprocess.run([client,'--no-defaults','--protocol=tcp','--host=127.0.0.1','--port=3307','--user=root','--binary-mode'],stdin=f,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,timeout=240)
        ck(p.returncode==0,'separate_mariadb_restore_success')
        restored=snap(3307)
        ck(restored['server']==empty['server'] and restored['server']!=original['server'],'restored_database_on_separate_engine')
        ck(all(restored[k]==original[k] for k in ('digest','tables','rows','triggers','routines','events','server_version')),'all_application_rows_and_schema_restored')
        ck(H(backup.read_bytes())==bsha and snap(3306)==original,'backup_bytes_and_original_database_preserved')
        receipt['restored_base_tables']=restored['tables'];receipt['restored_rows']=restored['rows'];receipt['restored_triggers']=restored['triggers'];receipt['server_version']=restored['server_version'];receipt['ledger']=95
    ck(not private.exists(),'private_dump_removed_after_test')
    ck(H(cfg.read_bytes())==cfg_pin and H((target.parent/'config.php').read_bytes())==cfg_pin and snapshot(source)==installed and snapshot(target)==target_pin,'original_config_binding_and_exact_HN3_web_preserved')
    receipt['status']='PASS_EXACT_HN3_R1_PHP_BACKUP_INDEPENDENT_MARIADB_RESTORE_SCOPE';save()
    print(receipt['status'],receipt['php_version'])
except Exception:
    save();raise
