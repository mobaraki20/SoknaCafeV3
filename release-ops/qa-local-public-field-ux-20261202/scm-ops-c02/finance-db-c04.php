<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=realpath($argv[1]);if(!$root||basename($root)!=='local')exit(2);
require $root.'/bootstrap.php';$cfg=require dirname($root).'/config.php';
$core=sokna_local_bootstrap($cfg);$pdo=$core->database();$f=json_decode(file_get_contents(dirname($root).'/cp144-fixture.json'),true,512,JSON_THROW_ON_ERROR);
function ck($v,$name){if(!$v)throw new RuntimeException($name);echo "PASS $name\n";}
$actor=$pdo->query("SELECT id,role FROM users WHERE username='qa-target'")->fetch(PDO::FETCH_ASSOC);
$sid=(int)$f['hall']['tax']['session'];$table=(int)$f['hall']['tax']['table'];$day=$f['day'];$clock=$core->businessClock()->assignment();$settle=$core->settlements();
$before=$core->reporting()->departmentSalesReport($day,$day);
$pdo->prepare("INSERT INTO orders(public_code,client_token,table_id,session_id,order_source,status,total_amount,business_order_number,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES('qa-c04-mix','qa-c04-mix-token',?,?,'staff','accounted',300003,70002,?,?,?,?)")->execute([$table,$sid,$day,$clock['shift_key'],$clock['shift_label'],$clock['cutoff']]);$oid=(int)$pdo->lastInsertId();
$pdo->prepare("INSERT INTO order_items(order_id,item_id,item_name,unit_price,quantity,ordered_quantity,preparation_station,line_total) VALUES(?,?,'QA mixed',100001,3,3,'hot_bar',300003)")->execute([$oid,$f['tax_item']]);$line=(int)$pdo->lastInsertId();
$add=$pdo->prepare("INSERT INTO order_item_bundle_components(order_item_id,component_item_id,item_name_snapshot,quantity,preparation_station_snapshot,component_mode) VALUES(?,?,?,1,?,'fixed')");
$add->execute([$line,$f['tax_item'],'QA kitchen','kitchen']);$add->execute([$line,$f['tax_item'],'QA hot bar','hot_bar']);
$p=$settle->previewDiscount($sid,'fixed',1000,$actor);$settle->setDiscount($sid,'fixed',1000,$actor,(string)($p['expected_signature']??''));
$subs=[];for($i=0;$i<2;$i++){
 $pdo->prepare('INSERT INTO subscribers(name,mobile,mobile_normalized,active) VALUES(?,?,?,1)')->execute(['QA C04 subscriber '.$i,'0000000000'.$i,'0000000000'.$i.'-c04']);$subs[]=(int)$pdo->lastInsertId();
}
function args($settle,$sid,$line,$sub,$req){
 $a=$settle->account($sid);return ['session_id'=>$sid,'expected_session_id'=>$sid,'expected_remaining_total'=>$a['remaining_total'],'expected_signature'=>$a['signature'],'mode'=>'itemized','destination'=>'subscriber','subscriber_id'=>$sub,'selection'=>[['order_item_id'=>$line,'quantity'=>1]],'request_id'=>$req,'print_receipt'=>false];
}
$x=args($settle,$sid,$line,$subs[0],'qa-c04-sub-1');
try{$settle->settle($x,$actor);throw new RuntimeException('default admission unexpectedly succeeded');}catch(\Sokna\Local\Domain\Finance\SettlementException $e){ck($e->errorCode==='adapter_requires_full','default HTTP-facing guard retained');}
$a=$settle->review($x,$actor);$first=$settle->settle($x,$actor,false,true);ck((int)$first['settlement_id']>0,'itemized first subscriber');$repeat=$settle->settle($x,$actor,false,true);ck($repeat['settlement_id']===$first['settlement_id'],'lost ACK retry idempotency');
$x=args($settle,$sid,$line,$subs[1],'qa-c04-sub-2');$b=$settle->review($x,$actor);$second=$settle->settle($x,$actor,false,true);ck((int)$second['settlement_id']>0,'itemized second subscriber same session');
$balance=$pdo->prepare('SELECT balance_after FROM subscriber_ledger WHERE subscriber_id=? ORDER BY id DESC LIMIT 1');$balance->execute([$subs[0]]);ck((int)$balance->fetchColumn()===(int)$a['total'],'first ledger exact selected amount');$balance->execute([$subs[1]]);ck((int)$balance->fetchColumn()===(int)$b['total'],'second ledger exact selected amount');
$acc=$settle->account($sid);ck($acc['remaining_total']+$a['total']+$b['total']===299003,'partial rounding conservation');
$rv=$settle->reverse((int)$second['settlement_id'],'QA correction','qa-c04-reverse',$actor);ck((int)$rv['settlement_id']>0,'second subscriber reversed');$balance->execute([$subs[1]]);ck((int)$balance->fetchColumn()===0,'reversal zeros only second subscriber balance');
$balance->execute([$subs[0]]);ck((int)$balance->fetchColumn()===(int)$a['total'],'first ledger unchanged');
$all=$core->reporting()->departmentSalesReport($day,$day);
$rows=$pdo->prepare("SELECT SUM(CASE WHEN r.status='completed' THEN l.final_amount ELSE -l.final_amount END) net FROM settlement_record_lines l JOIN settlement_records r ON r.id=l.settlement_id JOIN table_sessions t ON t.id=r.session_id WHERE t.business_date=? AND r.status IN ('completed','reversal')");$rows->execute([$day]);
ck((int)$rows->fetchColumn()===$all['all_totals']['net_sales'],'actual SQL financial sum matches department report');
ck($all['all_totals']['net_sales']-$before['all_totals']['net_sales']===(int)$a['total'],'new net movement after reversal');
$one=$core->reporting()->departmentSalesReport($day,$day,['kitchen']);$two=$core->reporting()->departmentSalesReport($day,$day,['kitchen','hot_bar']);$mix=$core->reporting()->departmentSalesReport($day,$day,['mixed']);
ck($one['totals']['net_sales']===(int)$a['total']&&$mix['totals']['net_sales']===(int)$a['total'],'mixed related sale includes whole amount once');
ck(count(array_filter($two['groups'],static fn($g)=>$g['section']==='mixed'))===1,'combined selection exactly one mixed bucket');
ck($two['totals']['net_sales']===$all['all_totals']['net_sales'],'combined total avoids duplication');
echo json_encode(['day'=>$day,'mixed_net'=>$a['total'],'combined_net'=>$two['totals']['net_sales'],'scope'=>'local DB, subscriber opt-in only, no accommodation or remote mutation'],JSON_THROW_ON_ERROR)."\n";
