<?php
declare(strict_types=1);
// Only the exact disposable HL/HM fixture; no real endpoints or credentials.
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$w=realpath($argv[1]);if($w!==realpath(getenv('RUNNER_TEMP').'/next-c21'))exit(2);
$mode=$argv[2];$out=$argv[3];$root=$w.'/HK';$base=$w.'/base/HK';
$pdo=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_c21_notification;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_TIMEOUT=>3]);
$pdo->exec("SET time_zone='+00:00'");
if($mode==='worker'){
 require $root.'/bootstrap.php';
 $svc=new \Sokna\Local\Domain\Notifications\NotificationService($pdo,\Sokna\Local\Core\Config::fromArray(['public'=>['base_url'=>'https://qa.invalid/cafe']]));
 $id=$argv[4];if(!in_array($id,['a','b'],true))exit(2);
 file_put_contents($out.'/ready-'.$id,'ready');
 for($i=0;!is_file($out.'/start')&&$i<100;$i++)usleep(50000);
 if(!is_file($out.'/start'))throw new RuntimeException('worker barrier timeout');
 $result=$svc->processPending(100,(int)floor(microtime(true)*1000)+8000);
 file_put_contents($out.'/worker-'.$id.'.json',json_encode($result,JSON_THROW_ON_ERROR));exit;
}
if($mode!=='main')exit(2);
if(!copy(dirname($base).'/config.php',dirname($root).'/config.php'))throw new RuntimeException('fixture config');
require $root.'/bootstrap.php';
$checks=[];function ck($v,$n){global $checks;if(!$v)throw new RuntimeException($n);$checks[]=$n;echo "PASS $n\n";}
$m=new \Sokna\Local\Core\Migrations($pdo,$root.'/database/migrations');$history=$m->appliedVersions();
ck(count($history)===95&&str_starts_with(end($history),'0095_'),'actual_HL_095_origin');
foreach(glob($base.'/database/migrations/*.sql') as $f)if(hash_file('sha256',$f)!==hash_file('sha256',$root.'/database/migrations/'.basename($f)))throw new RuntimeException('historical migration changed');
ck($m->migrate()===['0096_notification_endpoint_generation','0097_notification_legacy_registration_generation'],'actual_HM_official_migration');
ck($m->appliedVersions()===array_merge($history,['0096_notification_endpoint_generation','0097_notification_legacy_registration_generation']),'official_ledger_preserved');
$pdo->prepare("INSERT INTO users(username,password_hash,display_name,role,active) VALUES(?,'fixture-only',?,'operator',1)")->execute(['c31-worker','c31-worker']);
$uid=(int)$pdo->lastInsertId();
$pdo->prepare('INSERT INTO notification_preferences(user_id,in_app_enabled,push_enabled,push_operations_enabled,push_management_enabled) VALUES(?,1,0,0,0) ON DUPLICATE KEY UPDATE in_app_enabled=1,push_enabled=0,push_operations_enabled=0,push_management_enabled=0')->execute([$uid]);
$svc=new \Sokna\Local\Domain\Notifications\NotificationService($pdo,\Sokna\Local\Core\Config::fromArray(['public'=>['base_url'=>'https://qa.invalid/cafe']]));
for($i=0;$i<30;$i++)$svc->queueForUser($uid,'c31-concurrent-'.$i,'fixture','fixture','/',[],50,300);
$svc->queueForUser($uid,'c31-expired','expired','fixture','/',[],50,30,gmdate('Y-m-d H:i:s',time()-60));
$svc->queueForUser($uid,'c31-stale','stale','fixture','/',[],50,300);
$svc->queueForUser($uid,'c31-not-due','future','fixture','/',[],50,300);
$pdo->exec("UPDATE notification_outbox SET state='processing',processing_token='11111111111111111111111111111111',processing_started_at=DATE_SUB(UTC_TIMESTAMP(),INTERVAL 60 SECOND),lease_expires_at=DATE_SUB(UTC_TIMESTAMP(),INTERVAL 30 SECOND),attempts=1 WHERE event_key='c31-stale'");
$pdo->exec("UPDATE notification_outbox SET next_attempt_at=DATE_ADD(UTC_TIMESTAMP(),INTERVAL 90 SECOND) WHERE event_key='c31-not-due'");
$workers=[];foreach(['a','b'] as $id){$p=proc_open([PHP_BINARY,__FILE__,$w,'worker',$out,$id],[0=>['pipe','r'],1=>['file',$out.'/stdout-'.$id.'.txt','w'],2=>['file',$out.'/stderr-'.$id.'.txt','w']],$pipes);if(!is_resource($p))throw new RuntimeException('worker launch');fclose($pipes[0]);$workers[]=$p;}
for($i=0;(!is_file($out.'/ready-a')||!is_file($out.'/ready-b'))&&$i<100;$i++)usleep(50000);
ck(is_file($out.'/ready-a')&&is_file($out.'/ready-b'),'two_actual_worker_processes_ready');
touch($out.'/start');
foreach($workers as $p)if(proc_close($p)!==0)throw new RuntimeException('worker failed');
ck(is_file($out.'/worker-a.json')&&is_file($out.'/worker-b.json'),'two_worker_results');
$rows=$pdo->query("SELECT event_key,state,last_error,attempts FROM notification_outbox WHERE event_key LIKE 'c31-%' ORDER BY event_key")->fetchAll(PDO::FETCH_ASSOC);
$by=array_column($rows,null,'event_key');
for($i=0;$i<30;$i++)if(($by['c31-concurrent-'.$i]['state']??null)!=='delivered')throw new RuntimeException('missing delivery '.$i);
ck((int)$pdo->query("SELECT COUNT(*) FROM notification_inbox i JOIN notification_outbox o ON o.id=i.outbox_id WHERE o.event_key LIKE 'c31-concurrent-%'")->fetchColumn()===30,'concurrent_delivery_exactly_one_inbox_per_event');
ck($by['c31-expired']['state']==='skipped'&&$by['c31-expired']['last_error']==='ttl_expired','expired_not_delivered');
ck($by['c31-stale']['state']==='delivered'&&(int)$by['c31-stale']['attempts']>=2,'expired_claim_recovered_by_actual_worker');
ck($by['c31-not-due']['state']==='pending'&&(int)$by['c31-not-due']['attempts']===0,'retry_schedule_not_due_is_not_claimed');
ck((int)$pdo->query("SELECT COUNT(*) FROM notification_inbox i JOIN notification_outbox o ON o.id=i.outbox_id WHERE o.event_key IN ('c31-expired','c31-not-due')")->fetchColumn()===0,'no_expired_or_future_inbox');
file_put_contents($out.'/c31-hm-worker-receipt.json',json_encode(['status'=>'PASS_EXACT_HM_MIGRATION_CONCURRENT_IN_APP_WORKER_SCOPE','source_commit'=>getenv('GITHUB_SHA'),'checks'=>$checks,'rows'=>$rows,'old_sender_quiescence'=>'NOT_RUN','real_web_push'=>'NOT_RUN','retry_transport'=>'NOT_RUN','production_authorized'=>false],JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));
