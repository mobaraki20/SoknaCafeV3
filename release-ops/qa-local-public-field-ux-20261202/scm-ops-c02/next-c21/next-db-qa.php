<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$root=realpath($argv[1]);$base=realpath($argv[2]);$out=$argv[3];
if(!$root||!$base||basename($root)!=='HK'||basename($base)!=='HK'||!str_starts_with($root,getenv('RUNNER_TEMP').DIRECTORY_SEPARATOR))exit(2);
$pdo=new PDO('mysql:host=127.0.0.1;port=3306;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_TIMEOUT=>3]);
if(!str_contains((string)$pdo->query('SELECT VERSION()')->fetchColumn(),'MariaDB'))throw new RuntimeException('actual MariaDB required');
if(array_diff($pdo->query('SHOW DATABASES')->fetchAll(PDO::FETCH_COLUMN),['information_schema','mysql','performance_schema','sys','sokna_c21_notification']))throw new RuntimeException('nonempty DB host');
$pdo->exec('USE sokna_c21_notification');
require $root.'/bootstrap.php';
$checks=[];function ck($ok,$label){global $checks;if(!$ok)throw new RuntimeException($label);$checks[]=$label;echo "PASS $label\n";}
$pdo->exec("SET time_zone='+00:00'");
$users=[];foreach(['c21a','c21b','c21inactive'] as $name){$pdo->prepare('INSERT INTO users(username,password_hash,display_name,role,active) VALUES(?,?,?,?,?)')->execute([$name,'fixture-only',$name,'operator',$name==='c21inactive'?0:1]);$uid=(int)$pdo->lastInsertId();$users[]=$uid;$pdo->prepare('INSERT INTO notification_preferences(user_id,in_app_enabled,push_enabled,push_operations_enabled,push_management_enabled) VALUES(?,1,1,1,1) ON DUPLICATE KEY UPDATE in_app_enabled=1,push_enabled=1,push_operations_enabled=1,push_management_enabled=1')->execute([$uid]);}
[$a,$b,$inactive]=$users;
// Existing historical endpoint is populated before the forward migration.
$legacy='https://push.invalid/legacy';$lh=hash('sha256',$legacy);
$pdo->prepare('INSERT INTO notification_push_endpoint_owners(endpoint_hash,user_id,endpoint_url,last_seen_at) VALUES(?,?,?,UTC_TIMESTAMP())')->execute([$lh,$a,$legacy]);
$pdo->exec(file_get_contents($root.'/database/migrations/0096_notification_endpoint_generation.sql'));
ck(strlen((string)$pdo->query("SELECT generation FROM notification_push_endpoint_owners WHERE endpoint_hash='$lh'")->fetchColumn())===32,'historical endpoint backfill');
$cfg=\Sokna\Local\Core\Config::fromArray(['public'=>['base_url'=>'https://qa.invalid/cafe']]);
$svc=new \Sokna\Local\Domain\Notifications\NotificationService($pdo,$cfg);$reflection=new ReflectionClass($svc);$gone=$reflection->getMethod('deactivateGoneEndpoint');
$sub=['endpoint'=>'https://push.invalid/shared','keys'=>['p256dh'=>'fixture-key','auth'=>'fixture-auth']];$h=hash('sha256',$sub['endpoint']);
$owner=function()use($pdo,$h){$q=$pdo->prepare('SELECT user_id,generation FROM notification_push_endpoint_owners WHERE endpoint_hash=?');$q->execute([$h]);return $q->fetch(PDO::FETCH_ASSOC);};
$active=function($uid)use($pdo,$h){$q=$pdo->prepare('SELECT active FROM notification_push_subscriptions WHERE endpoint_hash=? AND user_id=?');$q->execute([$h,$uid]);return (int)$q->fetchColumn();};
$svc->registerPush($sub,['id'=>$a]);$g1=$owner();$svc->registerPush($sub,['id'=>$b]);$g2=$owner();ck($g1['generation']!==$g2['generation']&&(int)$g2['user_id']===$b&&$active($a)===0&&$active($b)===1,'actual shared-device owner transfer');
$gone->invoke($svc,$h,$a,$g1['generation']);ck($owner()===$g2&&$active($b)===1,'late old-owner gone does not revoke new owner');
$svc->unregisterPush($sub['endpoint'],['id'=>$b]);$svc->registerPush($sub,['id'=>$b]);$g3=$owner();ck($g3['generation']!==$g2['generation'],'same owner re-registration creates fresh generation');
$gone->invoke($svc,$h,$b,$g2['generation']);ck($owner()===$g3&&$active($b)===1,'stale same-owner gone does not revoke new generation');
$gone->invoke($svc,$h,$b,'');ck($owner()===$g3,'unknown generation cannot revoke');
$gone->invoke($svc,$h,$b,$g3['generation']);ck($owner()===false&&$active($b)===0,'matching generation gone revokes only intended owner');
try{$svc->registerPush($sub,['id'=>$inactive]);throw new RuntimeException('inactive registration accepted');}catch(\Sokna\Local\Domain\Notifications\NotificationException $e){ck($e->errorCode==='push_preferences_disabled','inactive registration refused');}
// Actual worker, real SQL, no external push endpoint or bridge.
$pdo->exec('UPDATE notification_preferences SET push_enabled=0 WHERE user_id IN ('.implode(',',$users).')');
$svc->queueForUser($a,'c21-expired','expired','fixture','/finance/?tab=receipts&invoice_id=123',[],50,30,gmdate('Y-m-d H:i:s',time()-60));
$svc->queueForUser($inactive,'c21-inactive','inactive','fixture','/',[],50,300);
$svc->queueForUser($a,'c21-live','live','fixture','/finance/?tab=receipts&invoice_id=123',[],50,300);
$r=$svc->processPending(20,(int)floor(microtime(true)*1000)+4000);
$states=$pdo->query("SELECT event_key,state,last_error FROM notification_outbox WHERE event_key LIKE 'c21-%' ORDER BY event_key")->fetchAll(PDO::FETCH_ASSOC);
$by=array_column($states,null,'event_key');ck($by['c21-expired']['state']==='skipped'&&$by['c21-expired']['last_error']==='ttl_expired','expired outbox skipped by real SQL');ck($by['c21-inactive']['state']==='skipped'&&$by['c21-inactive']['last_error']==='user_inactive_or_notification_preference_off','inactive account rejected at real delivery');ck($by['c21-live']['state']==='delivered','active valid notification delivered to actual inbox');
ck((int)$pdo->query("SELECT COUNT(*) FROM notification_inbox i JOIN notification_outbox o ON o.id=i.outbox_id WHERE o.event_key LIKE 'c21-%'")->fetchColumn()===1,'no expired or inactive inbox row');
// Durable short-budget turn uses independent DB sessions, actual GET_LOCK and settings.
$svc->queueForUser($a,'c21-short-live','short','fixture','/',[],50,300);
$pdo->exec("INSERT INTO notification_domain_events(event_key,event_type,entity_type,entity_id,occurred_at,payload_json) VALUES('c21-short-event','qa.unsupported','qa',1,UTC_TIMESTAMP(),'{}')");
$pdo->exec("DELETE FROM settings WHERE setting_key='notifications.short_budget_next_lane'");
$p2=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_c21_notification;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);$svc2=new \Sokna\Local\Domain\Notifications\NotificationService($p2,$cfg);$lane=$reflection->getMethod('shortBudgetLane');
$turns=[];foreach([$svc,$svc2,$svc,$svc2] as $worker)$turns[]=$lane->invoke($worker,(int)floor(microtime(true)*1000)+700);ck($turns===['outbox','events','outbox','events'],'two DB sessions alternate short-budget lanes');
$pdo->exec("INSERT INTO settings(setting_key,setting_value) VALUES('notifications.short_budget_next_lane','events') ON DUPLICATE KEY UPDATE setting_value='events'");$short=$svc->processPending(10,(int)floor(microtime(true)*1000)+850);ck((int)$pdo->query("SELECT COUNT(*) FROM notification_domain_events WHERE event_key='c21-short-event' AND dispatched_at IS NOT NULL")->fetchColumn()===1,'actual worker makes event progress in short budget');
$short=$svc2->processPending(10,(int)floor(microtime(true)*1000)+850);ck($pdo->query("SELECT state FROM notification_outbox WHERE event_key='c21-short-live'")->fetchColumn()==='delivered','actual worker makes delivery progress in short budget');
$receipt=['scope'=>'ACTUAL_MARIADB_SCHEMA_WORKER_AND_GENERATION_CLEANUP','checks'=>$checks,'turns'=>$turns,'real_push_bridge'=>false,'browser_device_display'=>false,'full_migration_upgrade'=>false,'production_authorized'=>false];file_put_contents($out.'/db-receipt.json',json_encode($receipt,JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));
