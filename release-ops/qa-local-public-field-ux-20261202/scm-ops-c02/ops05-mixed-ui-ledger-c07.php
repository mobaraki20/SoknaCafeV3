<?php
declare(strict_types=1);
// Read-only reconciliation of actual disposable UI transactions. No synthetic
// results, financial mutations, or production/field authorization.
if(PHP_SAPI!=='cli'||getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=realpath($argv[1]??'');$lab=realpath((string)getenv('RUNNER_TEMP').'/ops');
if(!$lab||$root!==$lab.'/local'||!is_file($lab.'/.disposable-gate'))exit(2);
$phase=$argv[2]??'';if(!in_array($phase,['before','after'],true))exit(2);
function need($ok,string $label):void{if(!$ok)throw new RuntimeException($label);}
function rows(PDO $db,string $sql,array $args=[]):array{$s=$db->prepare($sql);$s->execute($args);return $s->fetchAll(PDO::FETCH_ASSOC);}
function one(PDO $db,string $sql,array $args=[]):array{$r=rows($db,$sql,$args);need(count($r)===1,'EXPECTED_ONE_ROW');return $r[0];}
function digest($value):string{return hash('sha256',json_encode($value,JSON_THROW_ON_ERROR));}
function out(array $v):void{echo json_encode($v,JSON_THROW_ON_ERROR).PHP_EOL;}
require $root.'/bootstrap.php';$core=sokna_local_bootstrap(require $lab.'/config.php');$pdo=$core->database();
need($pdo->query('SELECT DATABASE()')->fetchColumn()==='sokna_cp150','WRONG_DISPOSABLE_LOCAL_DB');
$h=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_house_c07;charset=utf8mb4','root',(string)getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
$Q=json_decode(file_get_contents($lab.'/c05-finance.json'),true,512,JSON_THROW_ON_ERROR);
$sid=(int)$Q['session'];$line=(int)$Q['line'];$subs=array_map('intval',$Q['subs']);
need($sid>0&&$line>0&&count($subs)===2&&count(array_unique($subs))===2,'FIXTURE_IDENTITY');
$all=rows($pdo,'SELECT * FROM settlement_records WHERE session_id=? ORDER BY id',[$sid]);
$houses=rows($h,'SELECT c.*,r.code FROM c07h_cafe_charges c JOIN c07h_reservations r ON r.id=c.reservation_id ORDER BY c.id');
$baseline=$lab.'/mixed-ledger-baseline.json';
if($phase==='before'){
 $a=$core->settlements()->account($sid);
 need((int)$a['remaining_total']===499005,'OPENING_BALANCE');
 need(count($houses)===0,'HOUSE_LEDGER_NOT_EMPTY');
 need(count(rows($pdo,'SELECT id FROM accommodation_transfers WHERE session_id=?',[$sid]))===0,'PRIOR_TRANSFERS');
 foreach($subs as $sub)need(count(rows($pdo,'SELECT id FROM subscriber_ledger WHERE subscriber_id=?',[$sub]))===0,'PRIOR_SUBSCRIBER_ENTRIES');
 need(!is_file($baseline),'BASELINE_ALREADY_EXISTS');
 $old=[];foreach($all as $r)$old[(string)$r['id']]=digest($r);
 $b=['session'=>$sid,'line'=>$line,'subs'=>$subs,'opening'=>(int)$a['remaining_total'],'account_total'=>(int)$a['total'],'old_records'=>$old];
 need(file_put_contents($baseline,json_encode($b,JSON_THROW_ON_ERROR),LOCK_EX)!==false,'BASELINE_WRITE');out(['opening'=>$b['opening']]);exit;
}
$b=json_decode(file_get_contents($baseline),true,512,JSON_THROW_ON_ERROR);
need($b['session']===$sid&&$b['line']===$line&&$b['subs']===$subs&&$b['opening']===499005,'BASELINE_IDENTITY');
$new=[];$oldSeen=[];foreach($all as $r){$k=(string)$r['id'];if(isset($b['old_records'][$k])){need(digest($r)===$b['old_records'][$k],'PRIOR_RECEIPT_CHANGED');$oldSeen[]=$k;}else $new[]=$r;}
need(count($oldSeen)===count($b['old_records']),'PRIOR_RECEIPT_REMOVED');
need(count($new)===5&&array_column($new,'destination')===['accommodation','accommodation','direct','subscriber','subscriber'],'EXACT_FIVE_RECEIPTS');
need(count($houses)===2,'EXACT_TWO_HOUSE_CHARGES');
$transfers=rows($pdo,'SELECT * FROM accommodation_transfers WHERE session_id=? ORDER BY id',[$sid]);
need(count($transfers)===2,'EXACT_TWO_LOCAL_TRANSFERS');
$remoteByOrder=[];foreach($houses as $r)$remoteByOrder[(string)$r['external_order_id']]=$r;
need(count($remoteByOrder)===2,'DISTINCT_EXTERNAL_ORDER_IDS');
$invoices=[];$requests=[];$amount=0;$quantity=0;$proof=[];
foreach($new as $i=>$r){
 $id=(int)$r['id'];$total=(int)$r['total'];$dest=$r['destination'];$remaining=499005-($i+1)*99801;
 need($r['status']==='completed'&&$r['settlement_kind']==='itemized'&&$total===99801&&(int)$r['remaining_total']===$remaining&&(int)$r['closes_session']===($i===4?1:0),'RECEIPT_TOTAL_OR_CLOSURE');
 need((string)$r['invoice_number']!==''&&(string)$r['request_id']!=='','RECEIPT_IDENTITY');
 $invoices[]=(string)$r['invoice_number'];$requests[]=(string)$r['request_id'];
 $snap=json_decode($r['invoice_snapshot_json'],true,512,JSON_THROW_ON_ERROR);
 need((string)$snap['number']===$r['invoice_number']&&(int)$snap['total']===$total&&(int)$snap['remaining_after']===$remaining,'RECEIPT_SNAPSHOT');
 $l=one($pdo,'SELECT * FROM settlement_record_lines WHERE settlement_id=?',[$id]);
 need((int)$l['order_item_id']===$line&&(int)$l['quantity']===1&&(int)$l['final_amount']===$total,'EXACT_ALLOCATED_LINE');
 $t=rows($pdo,'SELECT tender_type,amount FROM settlement_tender_allocations WHERE settlement_id=?',[$id]);
 if($dest==='direct')need(count($t)===1&&$t[0]['tender_type']==='cash'&&(int)$t[0]['amount']===$total,'DIRECT_CASH_LEDGER');
 else need(count($t)===0,'NO_NONCASH_TENDER');
 if($dest==='accommodation'){
  $at=$transfers[$i];$remote=$remoteByOrder[$at['external_order_id']]??null;
  need(is_array($remote)&&(int)$r['accommodation_transfer_id']===(int)$at['id']&&$at['status']==='posted'&&$at['allocation_mode']==='itemized'&&$at['resolved_at']!==null&&$at['active_session_guard']===null&&(int)$at['local_finalize_pending']===0,'EXACT_RESOLVED_LOCAL_TRANSFER');
  need($at['prepare_request_id']!==null&&$at['prepare_request_id']!==''&&$at['reservation_code']===($i===0?'QA-R1':'QA-R2')&&$remote['code']===$at['reservation_code']&&$remote['status']==='posted','HOUSE_RESERVATION_IDENTITY');
  need((int)$at['amount']===$total&&(int)$remote['amount']===$total&&$remote['payload_hash']===$at['payload_hash']&&$remote['transaction_id']===$at['remote_transaction_id'],'EXACT_REMOTE_RECEIPT');
 }elseif($dest==='subscriber'){
  $sl=one($pdo,'SELECT * FROM subscriber_ledger WHERE id=?',[(int)$r['subscriber_ledger_entry_id']]);
  need((int)$sl['subscriber_id']===$subs[$i-3]&&(int)$sl['table_session_id']===$sid&&$sl['entry_type']==='invoice'&&(int)$sl['amount_delta']===$total&&(int)$sl['balance_after']===$total,'EXACT_SUBSCRIBER_LEDGER');
  need(count(rows($pdo,'SELECT id FROM subscriber_ledger WHERE subscriber_id=?',[$subs[$i-3]]))===1,'NO_DUPLICATE_SUBSCRIBER_CHARGE');
 }
 $amount+=$total;$quantity+=(int)$l['quantity'];$proof[]=['destination'=>$dest,'amount'=>$total,'remaining'=>$remaining,'invoice_sha256'=>hash('sha256',$r['invoice_number'])];
}
need(count(array_unique($invoices))===5&&count(array_unique($requests))===5,'NO_DUPLICATE_RECEIPT_IDENTITY');
need($amount===$b['opening']&&$quantity===5,'EXACT_TOTAL_ALLOCATION');
$session=one($pdo,'SELECT status,live_table_guard,checkout_total FROM table_sessions WHERE id=?',[$sid]);
need($session['status']==='closed'&&$session['live_table_guard']===null&&(int)$session['checkout_total']===$b['account_total'],'FINAL_SESSION_CLOSED');
need(count(rows($pdo,"SELECT id FROM orders WHERE session_id=? AND status IN ('accounted','pending_approval','new')",[$sid]))===0,'NO_OPEN_ORDERS');
$last=$new[4];out(['scope'=>'actual disposable mixed UI ledger; no field or release approval','opening'=>$b['opening'],'total'=>$amount,'remaining'=>(int)$last['remaining_total'],'allocated_quantity'=>$quantity,'receipt_count'=>count($new),'house_charge_count'=>count($houses),'subscriber_count'=>count($subs),'session_closed'=>true,'receipts'=>$proof,'final_settlement_id'=>(int)$last['id'],'final_request_id'=>(string)$last['request_id'],'production_authorized'=>false]);
