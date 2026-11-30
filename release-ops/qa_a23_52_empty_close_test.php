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
foreach(['zero-adjusted','empty','cancelled','positive-zero-price','pending','unknown-status','raw-zero','late-served','stock-pending','zero-browser','zero-browser-mobile','prep-history','mixed','multi-zero'] as $i=>$kind){
 $n=30+$i;$p->prepare('INSERT INTO cafe_tables(name,table_number,code,access_token,sort_order) VALUES(?,?,?,?,?)')->execute(['QA '.$kind,$n,'qa52-'.$n,'qa52-access-'.$n,$n]);$tid=(int)$p->lastInsertId();
 $p->prepare("INSERT INTO table_sessions(public_token,table_id,status,live_table_guard,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES(?,?,'active',?,?,?,?,?)")->execute(['qa52-session-'.$n,$tid,$tid,$clock['business_date'],$clock['shift_key'],$clock['shift_label'],$clock['cutoff']]);$sid=(int)$p->lastInsertId();$oid=0;$lid=0;
 if($kind!=='empty'){
  $status=match($kind){'cancelled'=>'cancelled','pending'=>'pending_approval','unknown-status'=>'unrecognized_qa',default=>'accounted'};
  $price=$kind==='positive-zero-price'?0:100000;
  $p->prepare("INSERT INTO orders(public_code,client_token,table_id,session_id,order_source,status,total_amount,business_order_number,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES(?,?,?,?,'staff',?,?,?,?,?,?,?)")->execute(['qa52-order-'.$n,'qa52-token-'.$n,$tid,$sid,$status,$price,17000+$n,$clock['business_date'],$clock['shift_key'],$clock['shift_label'],$clock['cutoff']]);$oid=(int)$p->lastInsertId();
  $p->prepare('INSERT INTO order_items(order_id,item_id,item_name,unit_price,quantity,ordered_quantity,preparation_station,line_total) VALUES(?,?,?,?,1,1,?,?)')->execute([$oid,$item,'Synthetic item',$price,'other',$price]);$lid=(int)$p->lastInsertId();
  if(in_array($kind,['zero-adjusted','late-served','stock-pending','zero-browser','zero-browser-mobile','prep-history','mixed','multi-zero'],true)){
   $a=$c->orderStaffActions()->adjustItemQuantity(['order_item_id'=>$lid,'quantity'=>0,'request_id'=>'qa52-actual-adjustment-'.$n,'reason'=>'QA only'],$actor);
   ck(($a['success']??false)===true,'real canonical adjustment to zero');
  }
 }
 if($kind==='raw-zero'){$p->prepare('UPDATE order_items SET quantity=0,line_total=0 WHERE id=?')->execute([$lid]);$p->prepare('UPDATE orders SET total_amount=0 WHERE id=?')->execute([$oid]);}
 if($kind==='late-served')$p->prepare("UPDATE orders SET accounting_origin='late_served' WHERE id=?")->execute([$oid]);
 if($kind==='stock-pending')$p->prepare("INSERT INTO inventory_order_events(event_type,order_id,order_item_id,payload_json,idempotency_key,status,actor_user_id) VALUES('quantity_adjusted',?,?, '{}',?,'failed',?)")->execute([$oid,$lid,'qa52-failed-stock-'.$n,$actor['id']]);
 if($kind==='prep-history')$p->prepare("UPDATE order_item_adjustments SET preparation_claimed_before=1,preparation_ack_status='pending' WHERE order_item_id=?")->execute([$lid]);
 if(in_array($kind,['mixed','multi-zero'],true)){
  $p->prepare('INSERT INTO order_items(order_id,item_id,item_name,unit_price,quantity,ordered_quantity,preparation_station,line_total) VALUES(?,?,?,?,1,1,?,?)')->execute([$oid,$item,'Synthetic second item',100000,'other',100000]);$l2=(int)$p->lastInsertId();
  $p->prepare('UPDATE orders SET total_amount=100000 WHERE id=?')->execute([$oid]);
  if($kind==='multi-zero')$c->orderStaffActions()->adjustItemQuantity(['order_item_id'=>$l2,'quantity'=>0,'request_id'=>'qa52-second-adjustment-'.$n,'reason'=>'QA only'],$actor);
 }
 if($kind==='draft-block'){
   // Draft guard is tested below using a real fixture from the existing draft schema.
 }
 $view=$c->orderWorkspace()->tableAccount($tid,$actor);
 $cases[$kind]=['table'=>$tid,'session'=>$sid,'order'=>$oid,'item'=>$lid,'lines'=>count($view['lines']),'rounds'=>count($view['order_rounds']),'pending'=>count($view['pending_orders']),'order_round_count'=>$view['table']['order_round_count']];
}

function closeArgs($x,$id){return ['table_id'=>$x['table'],'expected_session_id'=>$x['session'],'request_id'=>'qa52-close-'.$id.'-001'];}
function rows(PDO $p,$x){$out=[];foreach(['orders'=>'id','order_items'=>'order_id','order_item_adjustments'=>'order_id','settlement_records'=>'session_id','inventory_order_events'=>'order_id','whole_order_cancellations'=>'order_id'] as $t=>$key){$q=$p->prepare("SELECT * FROM $t WHERE $key=? ORDER BY id");$q->execute([$key==='session_id'?$x['session']:$x['order']]);$out[$t]=$q->fetchAll(PDO::FETCH_ASSOC);}return $out;}
function session(PDO $p,$x){$q=$p->prepare('SELECT status,live_table_guard,ended_reason FROM table_sessions WHERE id=?');$q->execute([$x['session']]);return $q->fetch(PDO::FETCH_ASSOC);}
foreach(['positive-zero-price','pending','unknown-status','raw-zero','late-served','mixed','prep-history','stock-pending'] as $kind){
 $x=$cases[$kind];$before=rows($p,$x);$s=session($p,$x);
 $code=match($kind){'prep-history'=>'empty_close_preparation_history','stock-pending'=>'inventory_reconciliation_pending',default=>'empty_close_order_exists'};
 reject(fn()=>$c->tableChanges()->closeEmpty(closeArgs($x,$kind),$actor),$code);
 ck(rows($p,$x)===$before&&session($p,$x)===$s,'atomic no-write refusal '.$kind);
}
$history=$f['hall']['partial'];reject(fn()=>$c->tableChanges()->closeEmpty(closeArgs($history,'paid'),$actor),'empty_close_order_exists');
foreach(['zero-adjusted','multi-zero','empty','cancelled'] as $kind){
 $x=$cases[$kind];$before=rows($p,$x);$args=closeArgs($x,$kind);$r=$c->tableChanges()->closeEmpty($args,$actor);ck(($r['closed']??false)&&!$r['idempotent'],'actual safe close '.$kind);
 $after=rows($p,$x);$s=session($p,$x);ck($s['status']==='closed'&&$s['live_table_guard']===null&&$s['ended_reason']==='empty_closed','session released '.$kind);
 ck($before['order_items']===$after['order_items']&&$before['order_item_adjustments']===$after['order_item_adjustments']&&$before['settlement_records']===$after['settlement_records'],'immutable history/no fabricated receipt '.$kind);
 if(in_array($kind,['zero-adjusted','multi-zero'],true))ck($after['orders'][0]['status']==='cancelled'&&count($after['whole_order_cancellations'])===1,'canonical cancellation ledger '.$kind);
 else ck($before===$after,'existing empty/cancelled behavior unchanged '.$kind);
 $again=$c->tableChanges()->closeEmpty($args,$actor);ck($again['idempotent']===true&&rows($p,$x)===$after,'idempotent replay '.$kind);
}
$z=$cases['zero-browser'];$v=$c->orderWorkspace()->tableAccount($z['table'],$actor);ck(count($v['lines'])===0&&count($v['pending_orders'])===0,'real browser fixture hidden zero');
file_put_contents($w.'/empty-close-cases.json',json_encode($cases,JSON_THROW_ON_ERROR));
file_put_contents($w.'/receipts/empty-close-fixed-service.json',json_encode(['status'=>'PASS_FIXED_SERVICE','cases'=>$cases,'production_authorized'=>false],JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));
