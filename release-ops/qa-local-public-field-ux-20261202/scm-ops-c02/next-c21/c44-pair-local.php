<?php
declare(strict_types=1);
// Disposable source-only integration: no Maintenance admission, slot activation or native faults.
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$r=realpath(getenv('RUNNER_TEMP'));$root=realpath($r.'/next-c21/HK');
if($root!==$r.'/next-c21/HK')exit(3);
$cfg=require dirname($root).'/config.php';
if(($cfg['db']['host']??null)!=='127.0.0.1'||($cfg['db']['name']??null)!=='sokna_c21_notification')exit(4);
require $root.'/bootstrap.php';$core=sokna_local_bootstrap($cfg);$pdo=$core->database();
function need(bool $ok,string $n):void{if(!$ok)throw new RuntimeException($n);}
need((int)$pdo->query('SELECT COUNT(*) FROM schema_migrations')->fetchColumn()===97,'fixture_HN3_ledger');
$actor=$pdo->query("SELECT id,role FROM users WHERE username='c21-fixture-admin' AND active=1")->fetch(PDO::FETCH_ASSOC);
need(is_array($actor)&&$actor['role']==='admin','fixture_admin');$uid=(int)$actor['id'];
$install=$core->publicEdgeSyncClient()->installationId();$endpoint='https://endpoint.invalid/c44-disposable';$hash=hash('sha256',$endpoint);
$mode=$argv[1]??'';$result=[];
function setting(PDO $p,string $key,string $value):void{$p->prepare('INSERT INTO settings(setting_key,setting_value) VALUES(?,?) ON DUPLICATE KEY UPDATE setting_value=VALUES(setting_value)')->execute([$key,$value]);}
function one(PDO $p,string $sql,array $args=[]):mixed{$q=$p->prepare($sql);$q->execute($args);return $q->fetchColumn();}
function owners(PDO $p,string $hash,int $uid):array{$q=$p->prepare('SELECT user_id,generation FROM notification_push_endpoint_owners WHERE endpoint_hash=?');$q->execute([$hash]);$v=$q->fetch(PDO::FETCH_ASSOC);return ['present'=>is_array($v),'owned'=>is_array($v)&&(int)$v['user_id']===$uid,'generation'=>is_array($v)?(string)$v['generation']:'','active'=>(int)one($p,'SELECT COUNT(*) FROM notification_push_subscriptions WHERE endpoint_hash=? AND user_id=? AND active=1',[$hash,$uid])];}
if($mode==='pair'){
 $code=trim(stream_get_contents(STDIN));need($code!==''&&!$core->publicEdgeSyncClient()->configured(),'fresh_pairing_only');
 $out=$core->publicReenrollment()->initialPair('http://127.0.0.1:18080',$code,'C44 disposable pairing',$uid);
 need(($out['ok']??false)===true,'real_pair');
 $result=['paired'=>true,'installation_id'=>$install,'projection_id'=>'user:'.$uid];
}elseif($mode==='heartbeat'){
 $v=$core->publicEdgePublisher()->syncHeartbeat(8);$q=$pdo->query("SELECT last_http_status,detail_json FROM public_sync_state WHERE channel='heartbeat'")->fetch(PDO::FETCH_ASSOC);$detail=json_decode((string)($q['detail_json']??''),true);
 $result=['success'=>(bool)($v['success']??false),'http_status'=>(int)($q['last_http_status']??0),'code'=>(string)($detail['code']??'')];
}elseif($mode==='sync'){
 need($core->publicEdgeSyncClient()->publicBaseUrl()==='http://127.0.0.1:18080'&&$core->publicEdgeSyncClient()->configured(),'paired_fixture_only');
 $port=(int)file_get_contents($r.'/c44-bridge/port');need($port>1024&&$port<=65535,'fixture_bridge_port');
 setting($pdo,'notifications.push_bridge_url','https://127.0.0.1:'.$port.'/synthetic-bridge');
 setting($pdo,'notifications.push_bridge_token','c44-disposable-token');
 setting($pdo,'notifications.vapid_public_key','c44-fixture-not-a-real-vapid-key');
 $res=$core->publicEdgePublisher()->syncAll(10);
 foreach(['installation','auth','heartbeat'] as $k)need(($res['channels'][$k]['ok']??false)===true,'sync_'.$k);
 $core->publicEdgePublisher()->seedProjectionInvalidations(['notifications'],'qa.c44.initial');
 $models=$core->publicEdgePublisher()->syncProjectionModelsV2(250,4,8,null,['notifications']);
 need(($models['success']??false)===true,'sync_notifications');
 $result=['signed_sync'=>true,'authority_epoch'=>$core->publicAuthorityState()->epoch()];
}elseif($mode==='exchange'){
 $v=$core->publicEdgeRelay()->syncRealtimeExchange(8,8,(int)floor(microtime(true)*1000)+18000);
 need(($v['success']??false)===true&&($v['configured']??false)===true&&($v['protocol']??null)===2,'actual_realtime_v2');
 $result=['processed'=>(int)($v['processed']??0),'acked'=>(int)($v['acked']??0),'pending_acks'=>(int)($v['pending_acks']??0),'flush_success'=>(bool)($v['commit_flush']['success']??false)];
}elseif($mode==='periodic'){
 // The existing scheduled replication lane processes actual durable pending models.
 // Do not seed an event, overwrite sequence state, or manufacture a Public receipt.
 $v=$core->publicEdgePublisher()->syncProjectionModelsV2(250,4,4,(int)floor(microtime(true)*1000)+18000);
 $attempted=[];foreach(($v['models']??$v['attempted']??[]) as $k=>$x){if(is_array($x))$attempted[$k]=['ok'=>(bool)($x['ok']??false),'error_code'=>(string)($x['error_code']??'')];}
 $result=['success'=>(bool)($v['success']??false),'attempted_models'=>(int)($v['attempted_models']??0),'delivered_events'=>(int)($v['delivered_events']??0),'models'=>$attempted,'keys'=>array_keys($v)];
}elseif($mode==='owner'){
 $result=owners($pdo,$hash,$uid);
}elseif($mode==='queue'){
 $event='qa.c44.pair-notification';$title='c32-c44-pair';
 $count=$core->notifications()->queueForUser($uid,$event,$title,'Disposable test only','/staff/',['notification_category'=>'management'],100,300);
 need($count===2,'two_channels_queued');
 need($core->notifications()->queueForUser($uid,$event,$title,'Disposable test only','/staff/',['notification_category'=>'management'],100,300)===0,'queue_same_event_deduplicated');
 $result=['queued'=>2,'duplicate'=>0];
}elseif($mode==='send'){
 $core->notifications()->processPending(100,(int)floor(microtime(true)*1000)+12000);
 $event='qa.c44.pair-notification';
 $q=$pdo->prepare('SELECT channel,state,delivery_receipt_json FROM notification_outbox WHERE user_id=? AND event_key=? ORDER BY channel');$q->execute([$uid,$event]);$rows=$q->fetchAll(PDO::FETCH_ASSOC);
 need(count($rows)===2,'two_exact_outbox_rows');
 $states=[];$accepted=false;$unknown=false;
 foreach($rows as $row){$states[$row['channel']]=$row['state'];if($row['channel']==='web_push'){$v=json_decode((string)$row['delivery_receipt_json'],true,32,JSON_THROW_ON_ERROR);$accepted=($v['state']??null)==='server_accepted'&&($v['accepted_endpoint_hashes']??[])===[$hash];$unknown=($v['device_display']??null)==='unknown';}}
 $inbox=(int)one($pdo,'SELECT COUNT(*) FROM notification_inbox i JOIN notification_outbox o ON i.outbox_id=o.id WHERE i.user_id=? AND o.event_key=?',[$uid,$event]);
 need($states===['in_app'=>'delivered','web_push'=>'delivered']&&$accepted&&$unknown&&$inbox===1,'actual_inbox_and_bridge_boundary');
 $result=['states'=>$states,'synthetic_bridge_accepted'=>$accepted,'device_display_unknown'=>$unknown,'inbox_rows'=>$inbox];
}elseif($mode==='publish'){
 $core->publicEdgePublisher()->seedProjectionInvalidations(['notifications'],'qa.c44.publish');
 $v=$core->publicEdgePublisher()->syncProjectionModelsV2(250,4,8,null,['notifications']);
 need(($v['success']??false)===true,'notification_projection_synced');$result=['published'=>true];
}elseif($mode==='after-unsubscribe'){
 $v=owners($pdo,$hash,$uid);need(!$v['present']&&$v['active']===0,'actual_owner_removed');
 $event='qa.c44.after-unsubscribe';
 need($core->notifications()->queueForUser($uid,$event,'c32-c44-unsub','Disposable test only','/staff/',['notification_category'=>'management'],100,300)===2,'queue_after_unsubscribe');
 $core->notifications()->processPending(100,(int)floor(microtime(true)*1000)+12000);
 $q=$pdo->prepare('SELECT channel,state FROM notification_outbox WHERE user_id=? AND event_key=? ORDER BY channel');$q->execute([$uid,$event]);$states=$q->fetchAll(PDO::FETCH_KEY_PAIR);
 need($states===['in_app'=>'delivered','web_push'=>'skipped'],'no_push_after_unsubscribe');$result=['states'=>$states,'owner_removed'=>true];
}else exit(5);
echo json_encode($result,JSON_THROW_ON_ERROR);
