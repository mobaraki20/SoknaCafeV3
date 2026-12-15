<?php
declare(strict_types=1);
// Public compatibility only: exact historical HH source, no native Windows transition.
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$r=realpath(getenv('RUNNER_TEMP'));$root=realpath($r.'/next-c21/HK');
if($root!==$r.'/next-c21/HK')exit(3);
$cfg=require dirname($root).'/config.php';
if(($cfg['db']['host']??null)!=='127.0.0.1'||($cfg['db']['name']??null)!=='sokna_c21_notification')exit(4);
require $root.'/bootstrap.php';$core=sokna_local_bootstrap($cfg);$pdo=$core->database();
function need(bool $ok,string $n):void{if(!$ok)throw new RuntimeException($n);}
need((int)$pdo->query('SELECT COUNT(*) FROM schema_migrations')->fetchColumn()===94,'fixture_HH_ledger');
$actor=$pdo->query("SELECT id,role FROM users WHERE username='c21-fixture-admin' AND active=1")->fetch(PDO::FETCH_ASSOC);
need(is_array($actor)&&$actor['role']==='admin','fixture_admin');$uid=(int)$actor['id'];
$mode=$argv[1]??'';$result=[];$install=$core->publicEdgeSyncClient()->installationId();
function setting(PDO $p,string $key,string $value):void{$p->prepare('INSERT INTO settings(setting_key,setting_value) VALUES(?,?) ON DUPLICATE KEY UPDATE setting_value=VALUES(setting_value)')->execute([$key,$value]);}
if($mode==='pair'){
 $code=trim(stream_get_contents(STDIN));need($code!==''&&!$core->publicEdgeSyncClient()->configured(),'fresh_pairing_only');
 $out=$core->publicReenrollment()->initialPair('http://127.0.0.1:18080',$code,'C48 disposable pairing',$uid);
 need(($out['ok']??false)===true,'real_pair');
 $result=['paired'=>true,'installation_id'=>$install,'projection_id'=>'user:'.$uid];
}else{
 need($core->publicEdgeSyncClient()->publicBaseUrl()==='http://127.0.0.1:18080'&&$core->publicEdgeSyncClient()->configured(),'paired_fixture_only');
 if($mode==='sync'){
  // Fixture binding only. No transport is called, no actual Push or real endpoint.
  setting($pdo,'notifications.push_bridge_url','https://127.0.0.1:18443/synthetic-bridge');
  setting($pdo,'notifications.push_bridge_token','c48-disposable-token');
  setting($pdo,'notifications.vapid_public_key','c48-fixture-not-a-real-vapid-key');
  $v=$core->publicEdgePublisher()->syncAll(10);
  foreach(['installation','auth','heartbeat'] as $k)need(($v['channels'][$k]['ok']??false)===true,'sync_'.$k);
  $core->publicEdgePublisher()->seedProjectionInvalidations(['notifications'],'qa.c48.initial');
  $v=$core->publicEdgePublisher()->syncProjectionModelsV2(250,4,8,null,['notifications']);
  need(($v['success']??false)===true,'sync_notifications');$result=['signed_sync'=>true];
 }elseif($mode==='exchange'){
  $v=$core->publicEdgeRelay()->syncRealtimeExchange(8,8,(int)floor(microtime(true)*1000)+18000);
  need(($v['success']??false)===true&&($v['configured']??false)===true&&($v['protocol']??null)===2,'actual_realtime_v2');
  $result=['processed'=>(int)($v['processed']??0),'acked'=>(int)($v['acked']??0)];
 }elseif($mode==='periodic'){
  $v=$core->publicEdgePublisher()->syncProjectionModelsV2(250,4,4,(int)floor(microtime(true)*1000)+18000);
  $result=['success'=>(bool)($v['success']??false),'delivered_events'=>(int)($v['delivered_events']??0)];
 }elseif($mode==='subscription'){
  $q=$pdo->prepare('SELECT COUNT(*) FROM notification_push_subscriptions WHERE endpoint_hash=? AND user_id=? AND active=1');
  $q->execute([hash('sha256','https://endpoint.invalid/c48-disposable'),$uid]);
  $result=['active'=>(int)$q->fetchColumn()];
 }else exit(5);
}
echo json_encode($result,JSON_THROW_ON_ERROR);
