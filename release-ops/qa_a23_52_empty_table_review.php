<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('GITHUB_ACTIONS')!=='true')exit(2);
$w=realpath($argv[1]);if(!$w||!str_starts_with($w,getenv('RUNNER_TEMP').'/'))exit(2);
require $w.'/local/bootstrap.php';$cfg=require $w.'/config.php';
if(($cfg['db']['host']??'')!=='127.0.0.1'||($cfg['db']['name']??'')!=='sokna_cp150')exit(2);
$c=sokna_local_bootstrap($cfg);$p=$c->database();$actor=$p->query("SELECT id,role FROM users WHERE username='qa-target'")->fetch(PDO::FETCH_ASSOC);
function ck($ok,$msg){if(!$ok)throw new RuntimeException($msg);echo "PASS $msg\n";}
function reject(callable $fn,string $code){try{$fn();}catch(Throwable $e){ck(($e->errorCode??'')===$code,'rejected '.$code.' actual '.($e->errorCode??get_class($e)));return;}throw new RuntimeException('unexpected success '.$code);}
$f=json_decode(file_get_contents($w.'/cp144-fixture.json'),true,512,JSON_THROW_ON_ERROR);
$item=(int)$f['tax_item'];$clock=$c->businessClock()->assignment();$cases=[];
foreach(['zero-adjusted','empty','cancelled','positive-zero-price','pending','unknown-status'] as $i=>$kind){
 $n=30+$i;$p->prepare('INSERT INTO cafe_tables(name,table_number,code,access_token,sort_order) VALUES(?,?,?,?,?)')->execute(['QA '.$kind,$n,'qa52-'.$n,'qa52-access-'.$n,$n]);$tid=(int)$p->lastInsertId();
 $p->prepare("INSERT INTO table_sessions(public_token,table_id,status,live_table_guard,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES(?,?,'active',?,?,?,?,?)")->execute(['qa52-session-'.$n,$tid,$tid,$clock['business_date'],$clock['shift_key'],$clock['shift_label'],$clock['cutoff']]);$sid=(int)$p->lastInsertId();$oid=0;$lid=0;
 if($kind!=='empty'){
  $status=match($kind){'cancelled'=>'cancelled','pending'=>'pending_approval','unknown-status'=>'unrecognized_qa',default=>'accounted'};
  $price=$kind==='positive-zero-price'?0:100000;
  $p->prepare("INSERT INTO orders(public_code,client_token,table_id,session_id,order_source,status,total_amount,business_order_number,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES(?,?,?,?,'staff',?,?,?,?,?,?,?)")->execute(['qa52-order-'.$n,'qa52-token-'.$n,$tid,$sid,$status,$price,17000+$n,$clock['business_date'],$clock['shift_key'],$clock['shift_label'],$clock['cutoff']]);$oid=(int)$p->lastInsertId();
  $p->prepare('INSERT INTO order_items(order_id,item_id,item_name,unit_price,quantity,ordered_quantity,preparation_station,line_total) VALUES(?,?,?,?,1,1,?,?)')->execute([$oid,$item,'Synthetic item',$price,'other',$price]);$lid=(int)$p->lastInsertId();
  if($kind==='zero-adjusted'){
   $a=$c->orderStaffActions()->adjustItemQuantity(['order_item_id'=>$lid,'quantity'=>0,'request_id'=>'qa52-actual-adjustment-001','reason'=>'QA only'],$actor);
   ck(($a['success']??false)===true,'real canonical adjustment to zero');
  }
 }
 $view=$c->orderWorkspace()->tableAccount($tid,$actor);
 $cases[$kind]=['table'=>$tid,'session'=>$sid,'order'=>$oid,'item'=>$lid,'lines'=>count($view['lines']),'rounds'=>count($view['order_rounds']),'pending'=>count($view['pending_orders']),'order_round_count'=>$view['table']['order_round_count']];
}
$z=$cases['zero-adjusted'];ck($z['lines']===0&&$z['rounds']===0&&$z['pending']===0&&$z['order_round_count']===1,'zero-adjusted order hidden by actual hall projection');
$q=$p->prepare('SELECT o.status,o.total_amount,i.quantity,i.line_total FROM orders o JOIN order_items i ON i.order_id=o.id WHERE o.id=?');$q->execute([$z['order']]);$row=$q->fetch(PDO::FETCH_ASSOC);ck($row['status']==='accounted'&&(int)$row['total_amount']===0&&(int)$row['quantity']===0&&(int)$row['line_total']===0,'real zero adjustment retains accounted order history');
try{$c->settlements()->account($z['session']);throw new RuntimeException('expected no_lines');}catch(Throwable $e){ck(($e->errorCode??'')==='no_lines','finance no_lines matches field alert');}
function closeArgs($x,$id){return ['table_id'=>$x['table'],'expected_session_id'=>$x['session'],'request_id'=>'qa52-close-'.$id.'-001'];}
foreach(['zero-adjusted','positive-zero-price','pending','unknown-status'] as $kind){
 $x=$cases[$kind];reject(fn()=>$c->tableChanges()->closeEmpty(closeArgs($x,$kind),$actor),'empty_close_order_exists');
}
foreach(['empty','cancelled'] as $kind){
 $x=$cases[$kind];$args=closeArgs($x,$kind);$r=$c->tableChanges()->closeEmpty($args,$actor);ck(($r['closed']??false)&&!$r['idempotent'],'actual safe close '.$kind);
 $again=$c->tableChanges()->closeEmpty($args,$actor);ck($again['idempotent']===true,'idempotent '.$kind);
}
$history=$f['hall']['partial'];reject(fn()=>$c->tableChanges()->closeEmpty(closeArgs($history,'paid'),$actor),'empty_close_order_exists');
$q=$p->prepare("SELECT status,live_table_guard,ended_reason FROM table_sessions WHERE id=?");$q->execute([$z['session']]);$session=$q->fetch(PDO::FETCH_ASSOC);ck($session['status']==='active'&&(int)$session['live_table_guard']===$z['table'],'blocked close preserves live session');
$q=$p->prepare('SELECT COUNT(*) FROM settlement_records WHERE session_id=?');$q->execute([$z['session']]);ck((int)$q->fetchColumn()===0,'no receipt fabricated');
$q=$p->prepare('SELECT COUNT(*) FROM order_item_adjustments WHERE order_item_id=? AND to_quantity=0');$q->execute([$z['item']]);ck((int)$q->fetchColumn()===1,'canonical correction history preserved');
file_put_contents($w.'/receipts/empty-close-review.json',json_encode(['status'=>'PASS_DEFECT_REPRODUCED','scope'=>'real MariaDB service and hall projection; no browser action, no field data','version'=>trim(file_get_contents($w.'/local/VERSION.txt')),'cases'=>$cases,'zero_order'=>$row,'zero_session'=>$session,'production_authorized'=>false,'product_changed'=>false],JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));
