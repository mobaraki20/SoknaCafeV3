<?php
declare(strict_types=1);
// Disposable MariaDB fixture and a TLS-verified localhost synthetic bridge.
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$w=realpath($argv[1]);if($w!==realpath(getenv('RUNNER_TEMP').'/next-c21'))exit(2);
$mode=$argv[2];$out=$argv[3];$root=$w.'/HN';$hm=$w.'/HK';$base=$w.'/base/HK';$bridge=$out.'/bridge';
$pdo=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_c21_notification;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_TIMEOUT=>3]);$pdo->exec("SET time_zone='+00:00'");
if($mode==='main'&&!copy(dirname($base).'/config.php',dirname($root).'/config.php'))throw new RuntimeException('fixture config');
require $root.'/bootstrap.php';
if(!class_exists(\Sokna\Local\Domain\Notifications\PushBridgeResult::class,false))throw new RuntimeException('actual_bootstrap_missing_bridge_parser');
$svc=new \Sokna\Local\Domain\Notifications\NotificationService($pdo,\Sokna\Local\Core\Config::fromArray(['public'=>['base_url'=>'https://qa.invalid/cafe']]));
if($mode==='worker'){
 $tag=$argv[4];$r=$svc->processPending(100,(int)floor(microtime(true)*1000)+8000);
 file_put_contents($out.'/worker-'.$tag.'.json',json_encode($r,JSON_THROW_ON_ERROR));exit;
}
if($mode!=='main'||!is_file($bridge.'/port'))exit(2);
$checks=[];function ck($v,$n){global $checks,$pdo,$out;if(!$v){$proof=['check'=>$n,'passed'=>$checks,'outbox'=>$pdo->query("SELECT id,event_key,state,attempts,last_error,next_attempt_at,delivery_receipt_json FROM notification_outbox WHERE event_key LIKE 'c32-%' ORDER BY id")->fetchAll(PDO::FETCH_ASSOC),'deliveries'=>$pdo->query("SELECT d.* FROM notification_push_deliveries d JOIN notification_outbox o ON o.id=d.outbox_id WHERE o.event_key LIKE 'c32-%' ORDER BY d.outbox_id")->fetchAll(PDO::FETCH_ASSOC),'owners'=>$pdo->query('SELECT endpoint_hash,user_id,generation FROM notification_push_endpoint_owners ORDER BY endpoint_hash')->fetchAll(PDO::FETCH_ASSOC)];file_put_contents($out.'/c32-failure-detail.json',json_encode($proof,JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));echo json_encode($proof,JSON_THROW_ON_ERROR)."\n";throw new RuntimeException($n);}$checks[]=$n;echo "PASS $n\n";}
$m=new \Sokna\Local\Core\Migrations($pdo,$hm.'/database/migrations');$history=$m->appliedVersions();
ck(count($history)===95&&str_starts_with(end($history),'0095_'),'exact_HL_origin');
ck($m->migrate()===['0096_notification_endpoint_generation','0097_notification_legacy_registration_generation'],'HM_official_migrations');
foreach(glob($hm.'/database/migrations/*.sql') as $f)if(hash_file('sha256',$f)!==hash_file('sha256',$root.'/database/migrations/'.basename($f)))throw new RuntimeException('historical migration changed');
$target=new \Sokna\Local\Core\Migrations($pdo,$root.'/database/migrations');ck($target->migrate()===[]&&count($target->appliedVersions())===97,'HN_code_only_same_ledger');
$port=(int)file_get_contents($bridge.'/port');if($port<1024||$port>65535)throw new RuntimeException('invalid fixture port');
$pdo->prepare('INSERT INTO settings(setting_key,setting_value) VALUES(?,?) ON DUPLICATE KEY UPDATE setting_value=VALUES(setting_value)')->execute(['notifications.push_bridge_url','https://127.0.0.1:'.$port.'/synthetic-bridge']);
$pdo->prepare('INSERT INTO settings(setting_key,setting_value) VALUES(?,?) ON DUPLICATE KEY UPDATE setting_value=VALUES(setting_value)')->execute(['notifications.push_bridge_token','']);
function user($name){global $pdo;$pdo->prepare("INSERT INTO users(username,password_hash,display_name,role,active) VALUES(?,'fixture-only',?,'operator',1)")->execute([$name,$name]);$uid=(int)$pdo->lastInsertId();$pdo->prepare('INSERT INTO notification_preferences(user_id,in_app_enabled,push_enabled,push_operations_enabled,push_management_enabled) VALUES(?,0,1,1,1) ON DUPLICATE KEY UPDATE in_app_enabled=0,push_enabled=1,push_operations_enabled=1,push_management_enabled=1')->execute([$uid]);return $uid;}
function subscribe($uid,$case){global $svc;return $svc->registerPush(['endpoint'=>'https://endpoint.invalid/'.$case,'keys'=>['p256dh'=>'synthetic-key','auth'=>'synthetic-auth']],['id'=>$uid])['endpoint_hash'];}
function queue($uid,$case){global $svc,$pdo;$svc->queueForUser($uid,$case,$case,'fixture','/',['notification_category'=>'operations'],50,300);$q=$pdo->prepare('SELECT id FROM notification_outbox WHERE event_key=? AND channel=\'web_push\'');$q->execute([$case]);return (int)$q->fetchColumn();}
function row($id){global $pdo;$q=$pdo->prepare('SELECT state,processing_token,lease_expires_at,attempts,last_error,next_attempt_at,delivery_receipt_json FROM notification_outbox WHERE id=?');$q->execute([$id]);return $q->fetch(PDO::FETCH_ASSOC);}
function delivery($id,$hash){global $pdo;$q=$pdo->prepare('SELECT state,attempts,last_http_status,last_error FROM notification_push_deliveries WHERE outbox_id=? AND endpoint_hash=?');$q->execute([$id,$hash]);return $q->fetch(PDO::FETCH_ASSOC);}
function owner($hash){global $pdo;$q=$pdo->prepare('SELECT user_id,generation FROM notification_push_endpoint_owners WHERE endpoint_hash=?');$q->execute([$hash]);return $q->fetch(PDO::FETCH_ASSOC);}
function awaitFile($file,$ms=2000){$end=microtime(true)+$ms/1000;while(!is_file($file)&&microtime(true)<$end)usleep(10000);if(!is_file($file))throw new RuntimeException('barrier missing '.basename($file));}
function waitRequest($tag){global $bridge;awaitFile($bridge.'/'.$tag.'.request');}
function releaseBridge($tag,$action){global $bridge;$tmp=$bridge.'/'.$tag.'.tmp';file_put_contents($tmp,$action);rename($tmp,$bridge.'/'.$tag.'.release');}
function spawnWorker($tag){global $w,$out;$p=proc_open([PHP_BINARY,'-d','openssl.cafile='.getenv('C32_QA_TLS_CERT'),__FILE__,$w,'worker',$out,$tag],[0=>['pipe','r'],1=>['file',$out.'/stdout-'.$tag.'.txt','w'],2=>['file',$out.'/stderr-'.$tag.'.txt','w']],$pipes);if(!is_resource($p))throw new RuntimeException('worker launch');fclose($pipes[0]);return $p;}
function finishWorker($p,$tag){global $out;if(proc_close($p)!==0)throw new RuntimeException('worker failed '.$tag);awaitFile($out.'/worker-'.$tag.'.json');return json_decode(file_get_contents($out.'/worker-'.$tag.'.json'),true,512,JSON_THROW_ON_ERROR);}
function due($id){global $pdo;$pdo->prepare('UPDATE notification_outbox SET next_attempt_at=UTC_TIMESTAMP() WHERE id=?')->execute([$id]);}
function resetCase($case){$uid=user($case);$hash=subscribe($uid,$case);$id=queue($uid,$case);return [$uid,$hash,$id];}
// With A held in actual HTTPS, expire its fixture lease and let B claim the same row.
// A must not write a gone result or a transient receipt while B still owns it.
foreach(['gone','http503'] as $action){
 $case='c32-late-'.$action;[$uid,$hash,$id]=resetCase($case);$a=spawnWorker($case.'-a');waitRequest($case.'-1');$old=row($id);$gen=owner($hash);
 ck($old['state']==='processing'&&strlen($old['processing_token'])===32,$case.'-A_claim');
 $pdo->prepare('UPDATE notification_outbox SET lease_expires_at=DATE_SUB(UTC_TIMESTAMP(),INTERVAL 1 SECOND) WHERE id=?')->execute([$id]);
 $b=spawnWorker($case.'-b');waitRequest($case.'-2');$new=row($id);
 ck($new['state']==='processing'&&$new['processing_token']!==$old['processing_token'],$case.'-B_reclaimed');
 releaseBridge($case.'-1',$action);$ra=finishWorker($a,$case.'-a');
 $d=delivery($id,$hash);$still=row($id);
 ck($d['state']==='pending'&&(int)$d['attempts']===0&&$still['processing_token']===$new['processing_token']&&owner($hash)===$gen&&$ra['claimed_elsewhere']===1,$case.'-stale_response_rejected');
 releaseBridge($case.'-2','accept');$rb=finishWorker($b,$case.'-b');$d=delivery($id,$hash);
 ck(row($id)['state']==='delivered'&&$d['state']==='accepted'&&(int)$d['attempts']===1&&$rb['delivered']===1,$case.'-only_current_worker_persisted');
}
$case='c32-retry';[$uid,$hash,$id]=resetCase($case);$a=spawnWorker($case.'-a');waitRequest($case.'-1');releaseBridge($case.'-1','http503');finishWorker($a,$case.'-a');
$d=delivery($id,$hash);$r=row($id);ck($d['state']==='transient'&&(int)$d['attempts']===1&&$r['state']==='pending'&&strtotime($r['next_attempt_at'].' UTC')>time(),'current_transport_failure_retries');
$b=spawnWorker($case.'-not-due');$rb=finishWorker($b,$case.'-not-due');ck($rb['selected']===0&&!is_file($bridge.'/'.$case.'-2.request'),'no_retry_before_due');
due($id);$b=spawnWorker($case.'-b');waitRequest($case.'-2');releaseBridge($case.'-2','accept');finishWorker($b,$case.'-b');$d=delivery($id,$hash);ck(row($id)['state']==='delivered'&&$d['state']==='accepted'&&(int)$d['attempts']===2,'current_retry_acceptance');
$case='c32-ttl';[$uid,$hash,$id]=resetCase($case);$a=spawnWorker($case.'-a');waitRequest($case.'-1');$pdo->prepare('UPDATE notification_outbox SET ttl_expires_at=DATE_SUB(UTC_TIMESTAMP(),INTERVAL 1 SECOND) WHERE id=?')->execute([$id]);releaseBridge($case.'-1','accept');finishWorker($a,$case.'-a');$d=delivery($id,$hash);ck(row($id)['state']==='skipped'&&row($id)['last_error']==='ttl_expired'&&$d['state']==='pending'&&(int)$d['attempts']===0,'TTL_expired_during_bridge_no_receipt');
$case='c32-generation';[$uid,$hash,$id]=resetCase($case);$old=owner($hash);$a=spawnWorker($case.'-a');waitRequest($case.'-1');$newuid=user('c32-new-owner');subscribe($newuid,$case);$new=owner($hash);ck((int)$new['user_id']===$newuid&&$new['generation']!==$old['generation'],'actual_registerPush_transferred_generation');
releaseBridge($case.'-1','gone');finishWorker($a,$case.'-a');$d=delivery($id,$hash);ck(owner($hash)===$new&&$d['state']==='pending'&&(int)$d['attempts']===0&&row($id)['state']==='pending','old_generation_410_cannot_mutate_receipt_or_owner');
due($id);$b=spawnWorker($case.'-b');finishWorker($b,$case.'-b');$d=delivery($id,$hash);ck(row($id)['state']==='skipped'&&$d['state']==='gone'&&owner($hash)===$new&&!is_file($bridge.'/'.$case.'-2.request'),'retry_no_delivery_to_new_owner');
$case='c32-reregister';[$uid,$hash,$id]=resetCase($case);$old=owner($hash);$a=spawnWorker($case.'-a');waitRequest($case.'-1');subscribe($uid,$case);$new=owner($hash);ck($new['generation']!==$old['generation'],'same_user_reregister_new_generation');releaseBridge($case.'-1','accept');finishWorker($a,$case.'-a');$d=delivery($id,$hash);ck($d['state']==='pending'&&(int)$d['attempts']===0&&row($id)['state']==='pending','old_generation_accept_cannot_complete');due($id);$b=spawnWorker($case.'-b');waitRequest($case.'-2');releaseBridge($case.'-2','accept');finishWorker($b,$case.'-b');$d=delivery($id,$hash);ck($d['state']==='accepted'&&(int)$d['attempts']===1&&row($id)['state']==='delivered'&&owner($hash)===$new,'new_generation_retry_accepted');
$case='c32-valid-gone';[$uid,$hash,$id]=resetCase($case);$a=spawnWorker($case.'-a');waitRequest($case.'-1');releaseBridge($case.'-1','gone');finishWorker($a,$case.'-a');$d=delivery($id,$hash);ck($d['state']==='gone'&&(int)$d['attempts']===1&&row($id)['state']==='skipped'&&owner($hash)===false,'current_claim_current_generation_gone_cleanup_preserved');
// Regression for shared finalization: concurrent in-app workers produce exactly one receipt/inbox per event.
$uid=user('c32-inapp');$pdo->prepare('UPDATE notification_preferences SET in_app_enabled=1,push_enabled=0 WHERE user_id=?')->execute([$uid]);for($i=0;$i<30;$i++)$svc->queueForUser($uid,'c32-inapp-'.$i,'fixture','fixture','/',[],50,300);
$a=spawnWorker('inapp-a');$b=spawnWorker('inapp-b');finishWorker($a,'inapp-a');finishWorker($b,'inapp-b');
$q=$pdo->query("SELECT COUNT(*) FROM notification_inbox i JOIN notification_outbox o ON o.id=i.outbox_id WHERE o.event_key LIKE 'c32-inapp-%' AND o.state='delivered'");ck((int)$q->fetchColumn()===30,'concurrent_inapp_finalization_preserved');
ck(!is_file($bridge.'/bridge.error'),'TLS_bridge_barriers_completed');
file_put_contents($out.'/c32-hn-fence-receipt.json',json_encode(['status'=>'PASS_EXACT_HN_CLAIM_LEASE_TTL_GENERATION_FENCE_SCOPE','source_commit'=>getenv('GITHUB_SHA'),'checks'=>$checks,'actual_bridge_transport'=>'HTTPS_LOCAL_SYNTHETIC_TLS_VERIFIED','real_web_push'=>'NOT_RUN','old_sender_quiescence'=>'NOT_RUN','production_authorized'=>false],JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));
