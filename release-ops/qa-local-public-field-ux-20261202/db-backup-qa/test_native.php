<?php
declare(strict_types=1);
if(getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_DB_BACKUP_QA')!=='YES')throw new RuntimeException('isolated CI only');
$fixture=getenv('RUNNER_TEMP').'/public-fixture';
require $fixture.'/src/Core/Migrations.php';
require $fixture.'/src/Maintenance/MaintenanceException.php';
require $fixture.'/src/Maintenance/PublicMaintenanceStorage.php';
require __DIR__.'/PublicBackupEnvelope.php';
require __DIR__.'/PublicDatabaseRecovery.php';
use Sokna\PublicEdge\Core\Migrations;
use Sokna\PublicEdge\Maintenance\PublicMaintenanceStorage;
use Sokna\PublicEdge\Backup\PublicBackupEnvelope as Envelope;
use Sokna\PublicEdge\Backup\PublicDatabaseRecovery as Backup;
function ck(bool $b,string $label):void {if(!$b)throw new RuntimeException($label);echo 'PASS '.$label.PHP_EOL;}
function denied(callable $fn,string $label,?string $code=null):void{
    try{$fn();}catch(Throwable $e){ck($code===null||$e->getMessage()===$code,$label);return;}
    throw new RuntimeException('unexpected acceptance '.$label);
}
function connect(string $name=''):PDO{
    if(!in_array($name,['','sokna_backup_fixture','sokna_backup_restored'],true))throw new RuntimeException('fixture schema only');
    $p=new PDO('mysql:host=127.0.0.1;port=3306;charset=utf8mb4'.($name===''?'':';dbname='.$name),'root','fixture-db-only',[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_STRINGIFY_FETCHES=>true,PDO::ATTR_EMULATE_PREPARES=>false]);
    $p->exec("SET time_zone='+00:00'");return $p;
}
function ident(string $s):string{if(!preg_match('/^[a-zA-Z0-9_]+$/D',$s))throw new RuntimeException('fixture identifier');return chr(96).$s.chr(96);}
function fingerprint(PDO $p,array $tables):array{
    $out=[];
    foreach($tables as $t){
        $q=ident($t);$ddl=$p->query('SHOW CREATE TABLE '.$q)->fetch(PDO::FETCH_NUM)[1];
        $rows=[];foreach($p->query('SELECT * FROM '.$q)->fetchAll(PDO::FETCH_NUM) as $r)
            $rows[]=json_encode(array_map(fn($v)=>$v===null?null:base64_encode((string)$v),$r),JSON_THROW_ON_ERROR);
        sort($rows,SORT_STRING);$out[$t]=[$ddl,count($rows),hash('sha256',implode("\n",$rows))];
    }
    return $out;
}
$admin=connect();$admin->exec('CREATE DATABASE sokna_backup_fixture CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci');$admin->exec('CREATE DATABASE sokna_backup_restored CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci');
$p=connect('sokna_backup_fixture');$migration=new Migrations($p,$fixture.'/database/migrations');$migration->migrate();$versions=$migration->verifiedAppliedVersions();
ck(count($versions)===13,'real unchanged Public 13 migrations');
$tables=explode(' ','auth_login_throttle auth_projections auth_security_audit auth_snapshot_watermarks deferred_work guest_active_revisions guest_availability_state guest_publish_revisions installation_authority_reenrollments installation_heartbeats installation_pairing_secrets installation_takeovers installations public_emergency_audit public_move_owner_accounts public_move_owner_receipts public_move_owner_sessions public_move_owner_setup_claims public_move_owner_slots public_sessions public_user_ui_preferences realtime_requests remote_projection_cursors remote_projection_events remote_projection_model_cursors remote_read_models request_nonces schema_migrations');sort($tables,SORT_STRING);
$actual=$p->query('SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME')->fetchAll(PDO::FETCH_COLUMN);sort($actual,SORT_STRING);if($actual!==$tables)echo 'CATALOG_DIFF missing='.implode(',',array_diff($tables,$actual)).' extra='.implode(',',array_diff($actual,$tables)).PHP_EOL;ck($actual===$tables,'all 28 expected Public base tables');
$p->prepare('INSERT INTO installations(installation_id,display_name) VALUES(?,?)')->execute(['fixture','نام آزمایشی "quoted"']);
$p->prepare('INSERT INTO guest_publish_revisions(installation_id,revision_id,content_hash,snapshot_json,media_manifest_json,generated_at) VALUES(?,?,?,?,?,UTC_TIMESTAMP())')->execute(['fixture','one',hash('sha256','fixture'),'{"text":"فارسی"}','[]']);
$p->prepare('INSERT INTO public_emergency_audit(action,installation_id,actor_hint,details_json) VALUES(?,?,?,?)')->execute(['fixture_backup','fixture',null,'{"synthetic":true}']);
$before=fingerprint($p,$tables);
$private=getenv('RUNNER_TEMP').'/private-db-recovery';mkdir($private,0700);
$storage=new PublicMaintenanceStorage($fixture,$private,$fixture);
$key=random_bytes(32);$id='20261203-120000-0123456789';
$receipt=Backup::create(connect('sokna_backup_fixture'),$storage,$id,$key,$tables,$versions);
$dir=$storage->basePath().'/public-db-recovery-v1';$path=$dir.'/'.$receipt['artifact'];
ck($receipt['verified']===true&&$receipt['tables']===28&&$receipt['migration_count']===13&&hash_file('sha256',$path)===$receipt['sha256']&&filesize($path)===$receipt['size'],'encrypted recovery receipt readback');
ck((fileperms($path)&0077)===0&&!str_contains(file_get_contents($path),'fixture_backup'),'private ciphertext no synthetic plaintext marker');
$records=iterator_to_array(Envelope::open($path,$id,$key),false);
ck(count($records)===$receipt['records']&&$records[0]['kind']==='schema'&&end($records)['kind']==='complete','authenticated final record and count');
$q=connect('sokna_backup_restored');$q->exec('SET FOREIGN_KEY_CHECKS=0');$active=null;$stmt=null;
try{
    foreach($records as $r){
        if($r['kind']==='schema'){$q->exec('SET SESSION sql_mode='.$q->quote($r['sql_mode']));continue;}
        if($r['kind']==='table'){
            $active=$r['name'];$q->exec($r['ddl']);$cols=$r['columns'];
            $stmt=$q->prepare('INSERT INTO '.ident($active).' ('.implode(',',array_map('ident',$cols)).') VALUES ('.implode(',',array_fill(0,count($cols),'?')).')');
        }elseif($r['kind']==='row'){
            if($active!==$r['table']||$stmt===null)throw new RuntimeException('fixture restore order');
            $stmt->execute(array_map(fn($v)=>$v===null?null:base64_decode($v,true),$r['values']));
        }
    }
}finally{$q->exec('SET FOREIGN_KEY_CHECKS=1');}
ck(fingerprint($q,$tables)===$before,'independent restore exact DDL and all rows all tables');
ck(fingerprint($p,$tables)===$before,'source data unchanged');
denied(fn()=>iterator_to_array(Envelope::open($path,$id,random_bytes(32))),'wrong key rejected','backup_authentication_failed');
denied(fn()=>iterator_to_array(Envelope::open($path,'20261203-120000-1111111111',$key)),'wrong transaction rejected','backup_authentication_failed');
$raw=file_get_contents($path);$bad=$private.'/damaged';file_put_contents($bad,substr($raw,0,-1));
denied(fn()=>iterator_to_array(Envelope::open($bad,$id,$key)),'truncation rejected','backup_truncated');
file_put_contents($bad,$raw.'X');denied(fn()=>iterator_to_array(Envelope::open($bad,$id,$key)),'extra bytes rejected','backup_footer_invalid');
$raw[100]=chr(ord($raw[100])^1);file_put_contents($bad,$raw);denied(fn()=>iterator_to_array(Envelope::open($bad,$id,$key)),'tampering rejected','backup_authentication_failed');unlink($bad);
denied(fn()=>Backup::create(connect('sokna_backup_fixture'),$storage,$id,$key,$tables,$versions),'immutable artifact cannot be overwritten','backup_exists');
denied(fn()=>Backup::create(connect('sokna_backup_fixture'),$storage,'20261203-120000-2222222222',$key,$tables,$versions,1024),'bounded artifact fails closed','backup_size_limit');
$other=connect('sokna_backup_fixture');$other->query("SELECT GET_LOCK('sokna_v3_public_migrations',0)")->closeCursor();
denied(fn()=>Backup::create(connect('sokna_backup_fixture'),$storage,'20261203-120000-3333333333',$key,$tables,$versions),'existing migration owner blocks backup','backup_schema_busy');
$other->query("SELECT RELEASE_LOCK('sokna_v3_public_migrations')")->closeCursor();
$p->exec('CREATE TABLE fixture_extra(id INT) ENGINE=InnoDB');
denied(fn()=>Backup::create(connect('sokna_backup_fixture'),$storage,'20261203-120000-4444444444',$key,$tables,$versions),'unexpected table blocks rather than silently exporting or omitting','backup_table_catalog_mismatch');$p->exec('DROP TABLE fixture_extra');
$p->exec('CREATE TABLE fixture_extra(id INT) ENGINE=MyISAM');
denied(fn()=>Backup::create(connect('sokna_backup_fixture'),$storage,'20261203-120000-5555555555',$key,$tables,$versions),'nontransactional table blocks','backup_unsupported_table');$p->exec('DROP TABLE fixture_extra');
denied(fn()=>Backup::create(connect('sokna_backup_fixture'),$storage,'20261203-120000-6666666666',$key,$tables,array_slice($versions,0,-1)),'unexpected migration ledger blocks','backup_migration_catalog_mismatch');
$existing=connect('sokna_backup_fixture');$existing->beginTransaction();denied(fn()=>Backup::create($existing,$storage,'20261203-120000-7777777777',$key,$tables,$versions),'caller transaction is never reused','backup_transaction_busy');$existing->rollBack();
ck(count(glob($dir.'/*.sokna-db'))===1&&count(glob($dir.'/*.part'))===0,'failed backups never published and no partial files');
ck(fingerprint($p,$tables)===$before&&hash_file('sha256',$path)===$receipt['sha256'],'all controls preserve source and first snapshot');
echo 'PASS EXACT_PUBLIC_DB_BACKUP_NATIVE_QA_ONLY'.PHP_EOL;
