<?php
declare(strict_types=1);
// Synthetic loopback CI fixture; not a product endpoint or installer.
if(getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_DB_BACKUP_QA')!=='YES')throw new RuntimeException('isolated CI only');
$r=getenv('RUNNER_TEMP'); $fixture=$r.'/public-fixture'; $private=$r.'/drain-private';
require $fixture.'/src/Core/Migrations.php';
require $fixture.'/src/Maintenance/MaintenanceException.php';
require $fixture.'/src/Maintenance/PublicMaintenanceStorage.php';
require __DIR__.'/PublicBackupEnvelope.php';
require __DIR__.'/PublicDatabaseRecovery.php';
require __DIR__.'/PublicDatabaseWriteGate.php';
use Sokna\PublicEdge\Core\Migrations;
use Sokna\PublicEdge\Maintenance\PublicMaintenanceStorage;
use Sokna\PublicEdge\Backup\PublicBackupEnvelope as Envelope;
use Sokna\PublicEdge\Backup\PublicDatabaseRecovery as Backup;
use Sokna\PublicEdge\Backup\PublicDatabaseWriteGate as Gate;
function db(bool $schema=true):PDO{
    $pdo=new PDO('mysql:host=127.0.0.1;port=3306;charset=utf8mb4'.($schema?';dbname=sokna_drain_fixture':''),'root','fixture-db-only',[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_STRINGIFY_FETCHES=>true,PDO::ATTR_EMULATE_PREPARES=>false]);
    $pdo->exec("SET time_zone='+00:00'");return $pdo;
}
function until(string $path):void{
    $end=hrtime(true)+15000000000;
    while(true){clearstatcache(true,$path);if(is_file($path))return;if(hrtime(true)>$end)throw new RuntimeException('fixture barrier timeout');usleep(10000);}
}
function check(bool $ok,string $why):void{if(!$ok)throw new RuntimeException($why);}
function audit(PDO $pdo,string $action):void{
    $pdo->prepare('INSERT INTO public_emergency_audit(action,installation_id,actor_hint,details_json) VALUES(?,?,?,?)')->execute([$action,'fixture',null,'{"synthetic":true}']);
}
function auditActions(PDO $pdo):array{return $pdo->query('SELECT action FROM public_emergency_audit ORDER BY action')->fetchAll(PDO::FETCH_COLUMN);}
$tx='20261203-120000-0123456789';
$tables=explode(' ','auth_login_throttle auth_projections auth_security_audit auth_snapshot_watermarks deferred_work guest_active_revisions guest_availability_state guest_publish_revisions installation_authority_reenrollments installation_heartbeats installation_pairing_secrets installation_takeovers installations public_emergency_audit public_move_owner_accounts public_move_owner_receipts public_move_owner_sessions public_move_owner_setup_claims public_move_owner_slots public_sessions public_user_ui_preferences realtime_requests remote_projection_cursors remote_projection_events remote_projection_model_cursors remote_read_models request_nonces schema_migrations');sort($tables,SORT_STRING);
if(PHP_SAPI==='cli'){
    check(($argv[1]??'')==='prepare','prepare only');
    check(mkdir($private,0700),'private mkdir');
    db(false)->exec('CREATE DATABASE sokna_drain_fixture CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci');
    $p=db();$m=new Migrations($p,$fixture.'/database/migrations');$m->migrate();
    check(count($m->verifiedAppliedVersions())===13,'13 migrations');
    $actual=$p->query('SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE()')->fetchAll(PDO::FETCH_COLUMN);sort($actual,SORT_STRING);check($actual===$tables,'28 tables');
    $p->prepare('INSERT INTO installations(installation_id,display_name) VALUES(?,?)')->execute(['fixture','Synthetic']);
    check(file_put_contents($private.'/key',random_bytes(32))===32,'fixture key');chmod($private.'/key',0600);
    echo "PASS exact 13 migrations and 28 real tables\n";exit;
}
$marker=$private.'/activation.lock';$gate=new Gate($private.'/writer.lock',$marker);
header('Content-Type: application/json');
try{
    $path=parse_url($_SERVER['REQUEST_URI'],PHP_URL_PATH);
    if($path==='/health'){$out=['ok'=>true];}
    elseif($path==='/writer'||$path==='/independent-get'){
        $action=(string)($_GET['label']??'');
        check(in_array($action,['before','inflight','blocked-drain','blocked-exclusive','blocked-marker','after','after-get'],true),'fixture label');
        $out=$gate->withWriter(function()use($private,$action){
            $p=db();$p->beginTransaction();audit($p,$action);
            if($action==='inflight'){touch($private.'/writer-ready');until($private.'/writer-release');}
            $p->commit();return ['ok'=>true,'pid'=>getmypid()];
        });
    }elseif($path==='/owner'){
        $f=fopen($marker,'xb');check(is_resource($f),'marker exists');
        $wire=json_encode(['transaction_id'=>$tx],JSON_THROW_ON_ERROR);
        check(fwrite($f,$wire)===strlen($wire)&&fflush($f)&&fsync($f),'marker sync');fclose($f);
        touch($private.'/drain-started');
        $out=$gate->withDrainedWriters($tx,function()use($private,$fixture,$tx,$tables){
            $p=db();$m=new Migrations($p,$fixture.'/database/migrations');
            $storage=new PublicMaintenanceStorage($fixture,$private,$fixture);
            $key=file_get_contents($private.'/key');
            $receipt=Backup::create($p,$storage,$tx,$key,$tables,$m->verifiedAppliedVersions());
            $path=$storage->basePath().'/public-db-recovery-v1/'.$receipt['artifact'];
            check($receipt['verified']===true&&$receipt['tables']===28&&hash_file('sha256',$path)===$receipt['sha256'],'backup receipt');
            $actions=[];$active=false;$col=null;
            foreach(Envelope::open($path,$tx,$key) as $rec){
                if($rec['kind']==='table'){$active=$rec['name']==='public_emergency_audit';$col=$active?array_search('action',$rec['columns'],true):null;}
                if($rec['kind']==='row'&&$active){check($col!==false,'audit action column');$actions[]=base64_decode($rec['values'][$col],true);}
            }
            sort($actions,SORT_STRING);check($actions===['before','inflight'],'backup includes committed inflight only');
            touch($private.'/backup-ready');until($private.'/owner-release');
            return ['ok'=>true,'pid'=>getmypid(),'tables'=>28,'actions'=>$actions,'sha256'=>$receipt['sha256']];
        },15000);
    }elseif($path==='/resume'){
        $out=$gate->withDrainedWriters($tx,function()use($marker){
            check(unlink($marker),'remove exact marker');return ['ok'=>true,'pid'=>getmypid()];
        });
    }elseif($path==='/audit'){$out=['ok'=>true,'actions'=>auditActions(db())];}
    else{http_response_code(404);$out=['ok'=>false];}
    echo json_encode($out,JSON_THROW_ON_ERROR);
}catch(Throwable $e){
    $code=$e->getMessage();
    http_response_code($code==='write_gate_maintenance'?503:500);
    echo json_encode(['ok'=>false,'error'=>$code],JSON_THROW_ON_ERROR);
}
