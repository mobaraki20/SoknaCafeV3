<?php
declare(strict_types=1);
// Base test creates the disposable synthetic schema fixtures and verifies core paths.
require __DIR__.'/qa_a23_52_empty_close_test.php';
// The CP160 historical fixture supplies item snapshots but no menu membership.
// Set up a real active synthetic menu for canonical order creation.
$p->exec("INSERT INTO menus(menu_key,name,status) VALUES('qa52-real-menu','QA52 real menu','active')");
$menuId=(int)$p->lastInsertId();
$p->prepare('INSERT INTO menu_categories(menu_id,category_id) VALUES(?,?)')->execute([$menuId,$f['category_id']]);
$p->prepare('INSERT INTO menu_items(menu_id,item_id) VALUES(?,?)')->execute([$menuId,$item]);
$serial=100;
function freshZero(string $label,?array $existing=null): array {
 global $serial,$p,$c,$clock,$actor,$item;
 $n=++$serial;
 if($existing===null){
  $p->prepare('INSERT INTO cafe_tables(name,table_number,code,access_token,sort_order) VALUES(?,?,?,?,?)')->execute(['QA '.$label,$n,'qa52-extra-'.$n,'qa52-extra-access-'.$n,$n]);$tid=(int)$p->lastInsertId();
  $p->prepare("INSERT INTO table_sessions(public_token,table_id,status,live_table_guard,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES(?,?,'active',?,?,?,?,?)")->execute(['qa52-extra-session-'.$n,$tid,$tid,$clock['business_date'],$clock['shift_key'],$clock['shift_label'],$clock['cutoff']]);$sid=(int)$p->lastInsertId();
 }else{$tid=$existing['table'];$sid=$existing['session'];}
 // Actual commit (not just synthetic order rows) emits inventory and print events.
 $r=$c->orders()->commit(['source'=>'staff','status'=>'accounted','table_id'=>$tid,'session_id'=>$sid,'actor_user_id'=>(int)$actor['id'],'client_token'=>'qa52-extra-order-'.str_repeat('x',10).$n,'items'=>[['id'=>$item,'quantity'=>1,'expected_price'=>100000]]]);
 ck($r['success']===true,'real committed order '.$label);
 $oid=(int)$r['order_id'];$q=$p->prepare('SELECT id FROM order_items WHERE order_id=?');$q->execute([$oid]);$lid=(int)$q->fetchColumn();
 $a=$c->orderStaffActions()->adjustItemQuantity(['order_item_id'=>$lid,'quantity'=>0,'request_id'=>'qa52-extra-adjustment-'.$n,'reason'=>'QA only'],$actor);
 ck($a['success']===true,'real zero correction '.$label);
 return ['table'=>$tid,'session'=>$sid,'order'=>$oid,'item'=>$lid];
}
function guardCase(string $name,array $x,string $code):void{
 global $p,$c,$actor;
 $before=rows($p,$x);$s=session($p,$x);
 reject(fn()=>$c->tableChanges()->closeEmpty(closeArgs($x,$name),$actor),$code);
 ck(rows($p,$x)===$before&&session($p,$x)===$s,'atomic no-write extra guard '.$name);
}
$x=freshZero('draft');
$p->prepare("INSERT INTO table_drafts(table_id,state,active_table_guard,expected_session_id,created_by_user_id) VALUES(?,'active',?,?,?)")->execute([$x['table'],$x['table'],$x['session'],$actor['id']]);
guardCase('draft',$x,'empty_close_draft_active');
$x=freshZero('waiter');
$p->prepare("INSERT INTO waiter_calls(public_code,client_token,table_id,session_id,status,active_table_guard,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES('qa52-call','qa52-call-token',?,?,'new',?,?,?,?,?)")->execute([$x['table'],$x['session'],$x['table'],$clock['business_date'],$clock['shift_key'],$clock['shift_label'],$clock['cutoff']]);
guardCase('waiter',$x,'empty_close_waiter_active');
$x=freshZero('followup');
$p->prepare("INSERT INTO settlement_followup_events(session_id,event_type,actor_user_id) VALUES(?,'detached',?)")->execute([$x['session'],$actor['id']]);
guardCase('followup',$x,'empty_close_finance_followup');
$x=freshZero('discount-grant');
$p->prepare("INSERT INTO remaining_account_discount_grants(session_id,discount_type,discount_value,base_unpaid_subtotal,discount_amount,actor_user_id) VALUES(?,'fixed',100,1000,100,?)")->execute([$x['session'],$actor['id']]);
guardCase('discount-grant',$x,'empty_close_financial_history');
$x=freshZero('prep-claim');
$p->prepare("INSERT INTO order_preparation_claims(order_id,area_key,item_signature,claimed_by_user_id) VALUES(?,'bar',?,?)")->execute([$x['order'],str_repeat('a',64),$actor['id']]);
guardCase('prep-claim',$x,'empty_close_preparation_history');
// Deliberately inconsistent historic fixture: hidden/cancelled order but a real
// prior payment remains. Never permit the empty-close path to erase it.
$h=$f['hall']['partial'];$q=$p->prepare("SELECT id FROM orders WHERE session_id=? LIMIT 1");$q->execute([$h['session']]);$h['order']=(int)$q->fetchColumn();
$p->prepare("UPDATE orders SET status='cancelled' WHERE session_id=?")->execute([$h['session']]);
guardCase('hidden-paid',$h,'empty_close_financial_history');
$x=freshZero('multi-order-first');$y=freshZero('multi-order-second',$x);
$p->prepare("INSERT INTO inventory_order_events(event_type,order_id,order_item_id,payload_json,idempotency_key,status,actor_user_id) VALUES('quantity_adjusted',?,?, '{}','qa52-extra-multi-failed','failed',?)")->execute([$y['order'],$y['item'],$actor['id']]);
$beforeX=rows($p,$x);$beforeY=rows($p,$y);$s=session($p,$x);
reject(fn()=>$c->tableChanges()->closeEmpty(closeArgs($x,'atomic-multi'),$actor),'inventory_reconciliation_pending');
ck(rows($p,$x)===$beforeX&&rows($p,$y)===$beforeY&&session($p,$x)===$s,'multiple orders atomic rollback including first canonical cancellation');
$x=freshZero('real-order-first');$y=freshZero('real-order-second',$x);
$args=closeArgs($x,'real-order-multi');$beforeX=rows($p,$x);$beforeY=rows($p,$y);
$r=$c->tableChanges()->closeEmpty($args,$actor);ck($r['closed']===true&&session($p,$x)['status']==='closed','canonical commit + correction + multi-order close');
foreach([[$x,$beforeX],[$y,$beforeY]] as [$z,$old]){
 $new=rows($p,$z);ck($new['orders'][0]['status']==='cancelled'&&count($new['whole_order_cancellations'])===1&&$new['order_items']===$old['order_items']&&$new['order_item_adjustments']===$old['order_item_adjustments']&&$new['settlement_records']===$old['settlement_records'],'real order history preserved');
 ck(count($new['inventory_order_events'])>=1&&array_reduce($new['inventory_order_events'],fn($ok,$e)=>$ok&&$e['status']==='done',true),'real order inventory reconciled');
}
ck($c->tableChanges()->closeEmpty($args,$actor)['idempotent']===true,'multi-order close replay');
$other=freshZero('conflict');$bad=$args;$bad['table_id']=$other['table'];$bad['expected_session_id']=$other['session'];
reject(fn()=>$c->tableChanges()->closeEmpty($bad,$actor),'request_id_conflict');
$bad=closeArgs($other,'stale');$bad['expected_session_id']=$x['session'];
reject(fn()=>$c->tableChanges()->closeEmpty($bad,$actor),'session_changed');
$unauth=$p->query("SELECT id,role FROM users WHERE username='qa-bar-a'")->fetch(PDO::FETCH_ASSOC);
reject(fn()=>$c->tableChanges()->closeEmpty(closeArgs($other,'unauthorized'),$unauth),'forbidden');
ck(session($p,$other)['status']==='active','invalid requests leave other session open');
file_put_contents($w.'/receipts/empty-close-extra.json',json_encode(['status'=>'PASS_EXTRA_GUARDS','guards'=>['draft','waiter','followup','discount_grant','prep_claim','hidden_paid','multi_order_atomic_rollback','real_commit_multi_order_close','idempotent','request_conflict','stale_session','unauthorized'],'production_authorized'=>false],JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));
