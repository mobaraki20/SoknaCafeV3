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
$pdo->prepare("INSERT INTO orders(public_code,client_token,table_id,session_id,order_source,status,total_amount,business_order_number,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES('qa-c05-mix','qa-c05-mix-token',?,?,'staff','accounted',500005,70002,?,?,?,?)")->execute([$table,$sid,$day,$clock['shift_key'],$clock['shift_label'],$clock['cutoff']]);$oid=(int)$pdo->lastInsertId();
$pdo->prepare("INSERT INTO order_items(order_id,item_id,item_name,unit_price,quantity,ordered_quantity,preparation_station,line_total) VALUES(?,?,'QA mixed',100001,5,5,'hot_bar',500005)")->execute([$oid,$f['tax_item']]);$line=(int)$pdo->lastInsertId();
$add=$pdo->prepare("INSERT INTO order_item_bundle_components(order_item_id,component_item_id,item_name_snapshot,quantity,preparation_station_snapshot,component_mode) VALUES(?,?,?,5,?,'fixed')");
$add->execute([$line,$f['tax_item'],'QA kitchen','kitchen']);$add->execute([$line,$f['tax_item'],'QA hot bar','hot_bar']);
$p=$settle->previewDiscount($sid,'fixed',1000,$actor);$settle->setDiscount($sid,'fixed',1000,$actor,(string)($p['expected_signature']??''));
$subs=[];for($i=0;$i<2;$i++){
 $pdo->prepare('INSERT INTO subscribers(name,mobile,mobile_normalized,active) VALUES(?,?,?,1)')->execute(['QA C05 subscriber '.$i,'0000000000'.$i,'0000000000'.$i.'-c04']);$subs[]=(int)$pdo->lastInsertId();
}
file_put_contents(dirname($root).'/c05-finance.json',json_encode(['session'=>$sid,'line'=>$line,'subs'=>$subs,'account'=>$settle->account($sid),'day'=>$day],JSON_THROW_ON_ERROR));
echo "PASS independent five-unit mixed UI finance fixture\n";
