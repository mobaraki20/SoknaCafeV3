<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$w=realpath($argv[1]);if($w!==realpath(getenv('RUNNER_TEMP').'/next-c21'))exit(2);
$mode=$argv[2];$out=$argv[3];$root=$w.'/HK';$base=$w.'/base/HK';
$pdo=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_c21_notification;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
$cfg=['public'=>['base_url'=>'https://qa.invalid/cafe']];
$sub=['endpoint'=>'https://push.invalid/c24-shared','keys'=>['p256dh'=>'fixture-key','auth'=>'fixture-auth']];$h=hash('sha256',$sub['endpoint']);
$checks=[];function ck($v,$n){global $checks;if(!$v)throw new RuntimeException($n);$checks[]=$n;echo "PASS $n\n";}
if($mode==='old'){
 require $base.'/bootstrap.php';$uid=(int)$argv[4];
 $svc=new \Sokna\Local\Domain\Notifications\NotificationService($pdo,\Sokna\Local\Core\Config::fromArray($cfg));
 $svc->registerPush($sub,['id'=>$uid]);exit;
}
if($mode!=='new')exit(2);
if(!copy(dirname($base).'/config.php',dirname($root).'/config.php'))throw new RuntimeException('fixture config');
require $root.'/bootstrap.php';
$m=new \Sokna\Local\Core\Migrations($pdo,$root.'/database/migrations');$history=$m->appliedVersions();
ck(str_starts_with(end($history),'0095_'),'historical_origin_0095');
$uid=[];foreach(['c24a','c24b'] as $name){
 $pdo->prepare("INSERT INTO users(username,password_hash,display_name,role,active) VALUES(?,'fixture-only',?,'operator',1)")->execute([$name,$name]);$u=(int)$pdo->lastInsertId();$uid[]=$u;
 $pdo->prepare('INSERT INTO notification_preferences(user_id,in_app_enabled,push_enabled,push_operations_enabled,push_management_enabled) VALUES(?,1,1,1,1) ON DUPLICATE KEY UPDATE push_enabled=1,push_operations_enabled=1,push_management_enabled=1')->execute([$u]);
}
[$a,$b]=$uid;
ck($m->migrate()===['0096_notification_endpoint_generation','0097_notification_legacy_registration_generation'],'official_append_only_migration');
ck($m->appliedVersions()===array_merge($history,['0096_notification_endpoint_generation','0097_notification_legacy_registration_generation']),'historical_ledger_preserved');
$triggers=$pdo->query("SELECT TRIGGER_NAME,EVENT_MANIPULATION,ACTION_TIMING,ACTION_STATEMENT FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE() AND EVENT_OBJECT_TABLE='notification_push_endpoint_owners' ORDER BY TRIGGER_NAME")->fetchAll(PDO::FETCH_ASSOC);
ck(count($triggers)===2&&array_column($triggers,'EVENT_MANIPULATION')===['INSERT','UPDATE']&&array_unique(array_column($triggers,'ACTION_TIMING'))===['BEFORE'],'both_trigger_contracts');
$svc=new \Sokna\Local\Domain\Notifications\NotificationService($pdo,\Sokna\Local\Core\Config::fromArray($cfg));
$gone=(new ReflectionClass($svc))->getMethod('deactivateGoneEndpoint');
$owner=function()use($pdo,$h){return $pdo->query("SELECT user_id,generation FROM notification_push_endpoint_owners WHERE endpoint_hash='$h'")->fetch(PDO::FETCH_ASSOC);};
$active=function($u)use($pdo,$h){return (int)$pdo->query("SELECT active FROM notification_push_subscriptions WHERE endpoint_hash='$h' AND user_id=$u")->fetchColumn();};
$old=function($u)use($w,$out){$p=proc_open([PHP_BINARY,__FILE__,$w,'old',$out,(string)$u],[0=>['pipe','r'],1=>['pipe','w'],2=>['pipe','w']],$pipes);if(!is_resource($p))throw new RuntimeException('old launch');fclose($pipes[0]);$o=stream_get_contents($pipes[1]);$e=stream_get_contents($pipes[2]);fclose($pipes[1]);fclose($pipes[2]);if(proc_close($p)!==0)throw new RuntimeException('old writer '.$e);};
$svc->registerPush($sub,['id'=>$a]);$g=$owner();
$old($a);$next=$owner();
ck($g['generation']!==$next['generation']&&strlen($next['generation'])===32,'legacy_same_owner_reregister_rotates_generation');
$gone->invoke($svc,$h,$a,$g['generation']);
ck($owner()===$next&&$active($a)===1,'late_gone_cannot_revoke_legacy_reregister');
$old($b);$other=$owner();
ck((int)$other['user_id']===$b&&$other['generation']!==$next['generation']&&$active($a)===0&&$active($b)===1,'legacy_shared_device_owner_transfer');
$gone->invoke($svc,$h,$a,$next['generation']);ck($owner()===$other&&$active($b)===1,'old_owner_gone_cannot_revoke_new_owner');
$svc->unregisterPush($sub['endpoint'],['id'=>$b]);$old($a);$fresh=$owner();
ck(strlen($fresh['generation'])===32&&$fresh['generation']!==$other['generation'],'legacy_insert_gets_generation');
$svc->registerPush($sub,['id'=>$a]);$new=$owner();ck($new['generation']!==$fresh['generation'],'new_writer_keeps_unique_generation');
$gone->invoke($svc,$h,$a,$fresh['generation']);ck($owner()===$new&&$active($a)===1,'stale_gone_new_registration_preserved');
$gone->invoke($svc,$h,$a,$new['generation']);ck($owner()===false&&$active($a)===0,'matching_gone_still_revokes');
ck($m->migrate()===[],'idempotent_migration');
file_put_contents($out.'/c24-generation-receipt.json',json_encode(['status'=>'PASS_LEGACY_REGISTRATION_GENERATION_SCOPE','checks'=>$checks,'migration_0097_sha256'=>hash_file('sha256',$root.'/database/migrations/0097_notification_legacy_registration_generation.sql'),'old_registration_preserved_generation'=>false,'stale_gone_deactivated_new_registration'=>false,'old_sender_quiescence'=>'NOT_PROVEN','real_push'=>'NOT_RUN','production_authorized'=>false],JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));
