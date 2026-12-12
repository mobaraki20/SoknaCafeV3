<?php
declare(strict_types=1);
// Only the disposable service DBs on a GitHub-hosted CI runner.
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$w=realpath($argv[1]);$db=$argv[2];$mode=$argv[3];$tmp=realpath((string)getenv('RUNNER_TEMP'));
if(!$w||!$tmp||$w!==$tmp.'/next-c21'||!in_array($db,['sokna_c21_notification','sokna_c23_restore'],true))exit(2);
$pdo=new PDO("mysql:host=127.0.0.1;port=3306;dbname=$db;charset=utf8mb4",'root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
$root=$w.'/HK';$base=$w.'/base/HK';
function ck($ok,$label){if(!$ok)throw new RuntimeException($label);echo "PASS $label\n";}
function witness(PDO $p):array{
  $t=['users','schema_migrations','schema_migration_statements','notification_preferences','notification_push_endpoint_owners','notification_push_subscriptions'];
  $v=[];
  foreach($t as $name){$rows=$p->query("SELECT * FROM $name")->fetchAll(PDO::FETCH_ASSOC);usort($rows,fn($a,$b)=>strcmp(json_encode($a),json_encode($b)));$v[$name]=hash('sha256',json_encode($rows,JSON_THROW_ON_ERROR));}
  return $v;
}
$cfgData=['public'=>['base_url'=>'https://qa.invalid/cafe']];
$sub=['endpoint'=>'https://push.invalid/c23-mixed','keys'=>['p256dh'=>'fixture-key','auth'=>'fixture-auth']];
$h=hash('sha256',$sub['endpoint']);
if($mode==='seed'||$mode==='old-register'){
 require $base.'/bootstrap.php';
 if($mode==='seed'){
   $pdo->prepare("INSERT INTO users(username,password_hash,display_name,role,active) VALUES('c23mixed','fixture-only','c23mixed','operator',1)")->execute();
 }
 $uid=(int)$pdo->query("SELECT id FROM users WHERE username='c23mixed'")->fetchColumn();
 ck($uid>0,'old runtime user');
 if($mode==='seed')$pdo->prepare('INSERT INTO notification_preferences(user_id,in_app_enabled,push_enabled,push_operations_enabled,push_management_enabled) VALUES(?,1,1,1,1) ON DUPLICATE KEY UPDATE push_enabled=1,push_operations_enabled=1,push_management_enabled=1')->execute([$uid]);
 $svc=new \Sokna\Local\Domain\Notifications\NotificationService($pdo,\Sokna\Local\Core\Config::fromArray($cfgData));
 $svc->registerPush($sub,['id'=>$uid]);
 ck((int)$pdo->query("SELECT active FROM notification_push_subscriptions WHERE endpoint_hash='$h' AND user_id=$uid")->fetchColumn()===1,'actual old runtime registration');
 if($mode==='seed')file_put_contents($w.'/c23-0095-witness.json',json_encode(witness($pdo),JSON_THROW_ON_ERROR));
 exit;
}
if($mode!=='restore'||$db!=='sokna_c23_restore')exit(2);
$checks=[];$before=json_decode(file_get_contents($w.'/c23-0095-witness.json'),true,512,JSON_THROW_ON_ERROR);
ck(witness($pdo)===$before,'independent SQL restoration matches all six 0095 tables');$checks[]='independent_0095_restore';
$src=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_c21_notification;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
ck(witness($src)===$before,'source untouched');$checks[]='source_untouched';
if(!is_file(dirname($root).'/config.php')&&!copy(dirname($base).'/config.php',dirname($root).'/config.php'))throw new RuntimeException('fixture config copy');
require $root.'/bootstrap.php';
$m=new \Sokna\Local\Core\Migrations($pdo,$root.'/database/migrations');
$history=$m->appliedVersions();ck(str_starts_with(end($history),'0095_'),'restored history ends 0095');
ck($m->migrate()===['0096_notification_endpoint_generation'],'official migration on restored DB');$checks[]='official_0096_after_restore';
ck($m->appliedVersions()===array_merge($history,['0096_notification_endpoint_generation']),'ledger history intact');$checks[]='ledger_history_intact';
$after=witness($pdo);foreach(['users','notification_preferences','notification_push_subscriptions'] as $name)ck($after[$name]===$before[$name],"preserved $name");
$checks[]='users_preferences_subscriptions_preserved';
$uid=(int)$pdo->query("SELECT id FROM users WHERE username='c23mixed'")->fetchColumn();
$owner=fn()=>($pdo->query("SELECT generation FROM notification_push_endpoint_owners WHERE endpoint_hash='$h'")->fetchColumn());
$svc=new \Sokna\Local\Domain\Notifications\NotificationService($pdo,\Sokna\Local\Core\Config::fromArray($cfgData));
$svc->registerPush($sub,['id'=>$uid]);$generation=$owner();ck(is_string($generation)&&preg_match('/^[a-f0-9]{32}$/D',$generation)===1,'new generation');
$cmd=[PHP_BINARY,__FILE__,$w,$db,'old-register'];$proc=proc_open($cmd,[0=>['pipe','r'],1=>['pipe','w'],2=>['pipe','w']],$pipes);if(!is_resource($proc))throw new RuntimeException('old runtime launch');
fclose($pipes[0]);$stdout=stream_get_contents($pipes[1]);$stderr=stream_get_contents($pipes[2]);fclose($pipes[1]);fclose($pipes[2]);$code=proc_close($proc);if($code!==0)throw new RuntimeException('old registration failed '.$stderr);echo $stdout;
$legacyGeneration=$owner();
$gone=(new ReflectionClass($svc))->getMethod('deactivateGoneEndpoint');
$gone->invoke($svc,$h,$uid,$generation);
$active=(int)$pdo->query("SELECT active FROM notification_push_subscriptions WHERE endpoint_hash='$h' AND user_id=$uid")->fetchColumn();
$mixedSafe=$legacyGeneration!==$generation&&$active===1;
ck(witness($src)===$before,'source still untouched after mixed test');
$receipt=['scope'=>'DISPOSABLE_0095_SQL_BACKUP_RESTORE_AND_MIXED_RUNTIME_BOUNDARY','backup_restore'=>'PASS','backup_sha256'=>hash_file('sha256',$argv[5]),'checks'=>$checks,'old_registration_preserved_generation'=>$legacyGeneration===$generation,'stale_gone_deactivated_new_registration'=>$active===0,'mixed_runtime_safe'=>$mixedSafe,'mixed_runtime_disposition'=>$mixedSafe?'SCOPED_PASS':'BLOCKED_REQUIRES_OLD_WRITER_QUIESCENCE_OR_COMPATIBILITY_FIX','real_push'=>'NOT_RUN','production_authorized'=>false];
file_put_contents($argv[4].'/c23-migration-restore-receipt.json',json_encode($receipt,JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));echo json_encode($receipt,JSON_THROW_ON_ERROR).PHP_EOL;
