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
need((int)$pdo->query('SELECT COUNT(*) FROM schema_migrations')->fetchColumn()===98,'fixture_local_ledger');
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
 }elseif($mode==='seed'){
  $clock=$core->businessClock()->assignment();$table=(int)$pdo->query('SELECT id FROM cafe_tables ORDER BY id LIMIT 1')->fetchColumn();
  $pdo->prepare("INSERT INTO table_sessions(public_token,table_id,status,live_table_guard,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES(?,?,'active',?,?,?,?,?)")->execute(['qa-c50-session',$table,$table,$clock['business_date'],$clock['shift_key'],$clock['shift_label'],$clock['cutoff']]);
  $sid=(int)$pdo->lastInsertId();
  $pdo->exec("INSERT INTO categories(category_key,name) VALUES('qa-c50-cat','QA C50 category')");$cat=(int)$pdo->lastInsertId();
  $pdo->prepare("INSERT INTO items(item_code,category_id,name,price) VALUES('QA-C50-ITEM',?,'QA C50 item',100000)")->execute([$cat]);$item=(int)$pdo->lastInsertId();
  $ids=[];for($i=1;$i<=2;$i++){
   $pdo->prepare("INSERT INTO orders(public_code,client_token,table_id,session_id,order_source,status,total_amount,business_order_number,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES(?,?,?,?,'staff','accounted',200000,?,?,?,?,?)")->execute(['qa-c50-order-'.$i,'qa-c50-token-'.$i,$table,$sid,70000+$i,$clock['business_date'],$clock['shift_key'],$clock['shift_label'],$clock['cutoff']]);$oid=(int)$pdo->lastInsertId();$ids[]=$oid;
   $pdo->prepare("INSERT INTO order_items(order_id,item_id,item_name,unit_price,quantity,ordered_quantity,preparation_station,line_total) VALUES(?,?,'QA C50 item',100000,2,2,'hot_bar',200000)")->execute([$oid,$item]);
  }
  $core->publicEdgePublisher()->seedProjectionInvalidations(['operations','operations_workspace','preparation','table_draft_context'],'qa.c50.reprint');
  $core->publicEdgePublisher()->syncProjectionModelsV2(250,4,8,null);
  $result=['session'=>$sid,'table'=>$table,'orders'=>$ids];
 }elseif($mode==='field-report-seed'){
  $seed=json_decode(stream_get_contents(STDIN),true,64,JSON_THROW_ON_ERROR);
  $sid=(int)$seed['session'];$oid=(int)$seed['orders'][0];
  $line=(int)$pdo->query("SELECT id FROM order_items WHERE order_id=".$oid." ORDER BY id LIMIT 1")->fetchColumn();
  need($line>0&&$sid>0,'field_fixture_order');
  $core->tax()->setEnabled(false,$actor);
  $a=$core->settlements()->account($sid);
  $args=['session_id'=>$sid,'expected_session_id'=>$sid,'expected_remaining_total'=>$a['remaining_total'],'expected_signature'=>$a['signature'],'mode'=>'itemized','destination'=>'direct','selection'=>[['order_item_id'=>$line,'quantity'=>1]],'request_id'=>'qa-field-report-settlement','print_receipt'=>false];
  $v=$core->settlements()->review($args,$actor);$args['tenders']=[['type'=>'cash','amount'=>$v['total']]];
  $v=$core->settlements()->settle($args,$actor);
  need((int)($v['settlement_id']??0)>0,'field_actual_settlement');
  $day=(string)$pdo->query('SELECT business_date FROM table_sessions WHERE id='.$sid)->fetchColumn();
  $expected=$core->reporting()->report($day,$day);
  need((int)$expected['summary']['net_sales']===100000,'field_actual_report_net');
  $core->publicEdgePublisher()->seedProjectionInvalidations(['reports'],'qa.field.signed.report');
  $v=$core->publicEdgePublisher()->syncProjectionModelsV2(250,4,8,null,['reports']);
  need(($v['success']??false)===true,'field_actual_signed_report_sync');
  $result=['day'=>$day,'expected_net'=>(int)$expected['summary']['net_sales'],'settlement_id'=>(int)$pdo->query('SELECT MAX(id) FROM settlement_records')->fetchColumn()];
 }elseif($mode==='c72-f04'){
  $clock=$core->businessClock()->assignment();$day=$clock['business_date'];
  $core->tax()->setEnabled(true,$actor);
  $table=(int)$pdo->query('SELECT id FROM cafe_tables ORDER BY id LIMIT 1')->fetchColumn();
  $pdo->prepare("INSERT INTO table_sessions(public_token,table_id,status,live_table_guard,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES(?,?,'active',?,?,?,?,?)")->execute(['qa-c72-session',$table,$table,$day,$clock['shift_key'],$clock['shift_label'],$clock['cutoff']]);
  $sid=(int)$pdo->lastInsertId();
  $pdo->exec("INSERT INTO categories(category_key,name) VALUES('qa-c72-cat','Historical C72')");$cat=(int)$pdo->lastInsertId();
  $pdo->exec("INSERT INTO categories(category_key,name) VALUES('qa-c72-moved','Moved C72')");$moved=(int)$pdo->lastInsertId();
  $lines=[];$items=[];$i=0;
  foreach(['kitchen','hot_bar','cold_bar','mixed','kitchen','cold_bar'] as $station){
   $i++;$price=100000*$i;$itemName='C72 Synthetic '.$i;
   $pdo->prepare("INSERT INTO items(item_code,category_id,name,price) VALUES(?,?,?,?)")->execute(['QA-C72-'.$i,$cat,$itemName,$price]);$item=(int)$pdo->lastInsertId();$items[]=$item;
   $pdo->prepare("INSERT INTO orders(public_code,client_token,table_id,session_id,order_source,status,total_amount,business_order_number,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES(?,?,?,?,'staff','accounted',?,?,?,?,?,?)")->execute(['qa-c72-order-'.$i,'qa-c72-token-'.$i,$table,$sid,$price,72000+$i,$day,$clock['shift_key'],$clock['shift_label'],$clock['cutoff']]);$oid=(int)$pdo->lastInsertId();
   $quality=$i===5?'migrated_current':($i===6?'unknown':'exact_order');
   $pdo->prepare("INSERT INTO order_items(order_id,item_id,item_name,unit_price,quantity,ordered_quantity,preparation_station,line_total,category_id_snapshot,category_name_snapshot,category_snapshot_quality,tax_policy_snapshot,tax_rate_bps_snapshot) VALUES(?,?,?,?,1,1,?,?,?,?,?,'custom_rate',1000)")->execute([$oid,$item,$itemName,$price,$station==='mixed'?'none':$station,$price,$quality==='unknown'?null:$cat,$quality==='unknown'?null:'Historical C72',$quality]);$line=(int)$pdo->lastInsertId();$lines[]=$line;
   if($station==='mixed')foreach(['kitchen','hot_bar'] as $component)$pdo->prepare("INSERT INTO order_item_bundle_components(order_item_id,item_name_snapshot,quantity,preparation_station_snapshot) VALUES(?,?,1,?)")->execute([$line,'C72 component '.$component,$component]);
  }
  $core->settlements()->setDiscount($sid,'percent',10,$actor);
  $settle=function(array $selection,string $key)use($core,$sid,$actor){
   $a=$core->settlements()->account($sid);
   $args=['session_id'=>$sid,'expected_session_id'=>$sid,'expected_remaining_total'=>$a['remaining_total'],'expected_signature'=>$a['signature'],'mode'=>'itemized','destination'=>'direct','selection'=>array_map(fn($line)=>['order_item_id'=>$line,'quantity'=>1],$selection),'request_id'=>$key,'print_receipt'=>false];
   $v=$core->settlements()->review($args,$actor);$args['tenders']=[['type'=>'cash','amount'=>$v['total']]];
   $v=$core->settlements()->settle($args,$actor);need((int)($v['settlement_id']??0)>0,'actual_settlement');return (int)$v['settlement_id'];
  };
  $first=$settle([$lines[0]],'qa-c72-first');$core->settlements()->reverse($first,'C72 disposable reversal','qa-c72-reverse',$actor);
  // Only the other five lines are sold. The first is fully reversed.
  $settle(array_slice($lines,1),'qa-c72-final');
  $pdo->prepare('UPDATE categories SET name=? WHERE id=?')->execute(['Renamed C72',$cat]);
  $pdo->prepare('UPDATE items SET category_id=? WHERE category_id=?')->execute([$moved,$cat]);
  $pdo->prepare('DELETE FROM items WHERE id=?')->execute([$items[1]]);
  $rep=$core->reporting()->report($day,$day);
  $summary=$rep['summary'];need((int)$summary['net_sales']>0&&(int)$summary['discount_total']>0&&(int)$summary['net_tax_amount']>0&&(int)$summary['reversals']===1,'actual_finance_discount_tax_reversal');
  $department=\Sokna\Local\Domain\Reporting\PublicDepartmentSalesSnapshot::build($pdo,$day);
  need(($department['historical_categories']['status']??'')==='available','local_historical_categories');
  $core->publicEdgePublisher()->seedProjectionInvalidations(['reports'],'qa.c72.department.signed');
  $v=$core->publicEdgePublisher()->syncProjectionModelsV2(250,4,8,null,['reports']);
  need(($v['success']??false)===true,'actual_report_projection');
  $result=['day'=>$day,'summary'=>array_intersect_key($summary,array_flip(['gross_sales','discount_total','net_sales','net_tax_amount','reversals'])),'department'=>$core->reporting()->departmentSalesReport($day,$day),'selected'=>$core->reporting()->departmentSalesReport($day,$day,['kitchen','hot_bar']),'category_id'=>$cat];
 }elseif($mode==='state'){
  $f=[];foreach(['orders','order_items','table_sessions','settlement_records','settlement_record_lines','settlement_tender_allocations','subscriber_ledger'] as $tab)$f[$tab]=$pdo->query('SELECT * FROM '.$tab.' ORDER BY id')->fetchAll(PDO::FETCH_ASSOC);
  $result=['jobs'=>(int)$pdo->query("SELECT COUNT(*) FROM print_jobs WHERE job_type='preparation_reprint'")->fetchColumn(),'all_jobs'=>(int)$pdo->query("SELECT COUNT(*) FROM print_jobs WHERE entity_type='session_preparation_reprint'")->fetchColumn(),'round_jobs'=>(int)$pdo->query("SELECT COUNT(*) FROM print_jobs WHERE entity_type='order_reprint'")->fetchColumn(),'finance'=>hash('sha256',json_encode($f,JSON_THROW_ON_ERROR)),'ledger'=>(int)$pdo->query('SELECT COUNT(*) FROM schema_migrations')->fetchColumn()];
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
