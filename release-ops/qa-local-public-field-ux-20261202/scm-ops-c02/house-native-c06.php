<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=realpath($argv[1]);if(!$root||basename($root)!=='local'||!is_file(dirname($root).'/.disposable-gate'))exit(2);
require $root.'/bootstrap.php';require $argv[2].'/app/Jalali.php';require $argv[2].'/app/CafeApiV2.php';
$core=sokna_local_bootstrap(require dirname($root).'/config.php');$pdo=$core->database();
$Q=json_decode(file_get_contents(dirname($root).'/c05-finance.json'),true,512,JSON_THROW_ON_ERROR);
$sid=(int)$Q['session'];$line=(int)$Q['line'];$actor=$pdo->query("SELECT id,role FROM users WHERE username='qa-target'")->fetch(PDO::FETCH_ASSOC);
function ck($v,$name){if(!$v)throw new RuntimeException($name);echo "PASS $name\n";}
function reject(callable $f,string $name){try{$f();}catch(\Sokna\Local\Domain\Integrations\IntegrationException|\Sokna\Local\Domain\Finance\SettlementException $e){echo "PASS $name\n";return;}throw new RuntimeException("accepted $name");}
$rooms=['QA-R1'=>['Room A'],'QA-R2'=>['Room B'],'QA-MULTI'=>['Room A','Room B']];$remote=[];$charges=0;$voids=0;$unknown=false;$malformed=false;
$transport=new \Sokna\Local\Domain\Integrations\AccommodationTransport(\Sokna\Local\Core\Config::fromArray(['integrations'=>['accommodation'=>['enabled'=>true]]]),function($action,$method,$data,$timeout)use(&$remote,&$charges,&$voids,&$unknown,&$malformed,$rooms){
 if($action==='reservation'){
  $code=$data['reservation_code'];return ['success'=>true,'payload'=>['reservation'=>['reservation_code'=>$code,'guest_name'=>'QA Guest','room_names'=>$rooms[$code]??[],'charge_allowed'=>isset($rooms[$code])]]];
 }
 if($action==='charge'){
  $charges++;
  // Real destination validator from exact read-only House source. Ledger and network outcomes simulated here.
  $v=\CafeApiV2::validateChargePayload($data);$id=$v['external_order_id'];
  if(isset($remote[$id])&&!hash_equals($remote[$id]['hash'],$v['payload_hash']))throw new RuntimeException('external id conflict');
  $remote[$id]=['hash'=>$v['payload_hash'],'amount'=>$v['amount'],'reservation'=>$v['reservation_code'],'transaction_id'=>'QA-TRX-'.$id,'status'=>'posted'];
  if($unknown)return ['success'=>false,'ambiguous'=>true,'code'=>'timeout'];
  $transaction=$remote[$id]['transaction_id'];return ['success'=>true,'transaction_id'=>$transaction,'payload'=>['external_order_id'=>$malformed?'wrong':$id,'status'=>'posted']];
 }
 if($action==='void'){
  $voids++;$id=$data['external_order_id'];$v=\CafeApiV2::validateVoidPayload($data);if(!isset($remote[$id]))throw new RuntimeException('missing simulated ledger');$remote[$id]['status']='voided';
  return ['success'=>true,'transaction_id'=>'QA-VOID-'.$id,'original_transaction_id'=>$remote[$id]['transaction_id'],'payload'=>['external_order_id'=>$id,'status'=>'voided']];
 }
 throw new RuntimeException('unexpected action');
});
$service=new \Sokna\Local\Domain\Integrations\AccommodationService($pdo,$core->identityRepository(),$core->capabilities(),$core->settlements(),$transport);
$settle=$core->settlements();$sel=[['order_item_id'=>$line,'quantity'=>1]];
$expected=function()use($settle,$sid){$a=$settle->account($sid);return ['expected_session_id'=>$sid,'expected_remaining_total'=>$a['remaining_total'],'expected_signature'=>$a['signature']];};
$prepare=function($code,$req,$e=null)use($service,$sid,$sel,$expected,$actor){return $service->prepareItemized($sid,$code,$sel,$e??$expected(),$req,$actor);};
$start=$expected()['expected_remaining_total'];$e=$expected();
reject(fn()=>$prepare('QA-MULTI','qa-house-multi'),'multi-room reservation identity rejected');
ck($charges===0,'no external charge on ambiguous room');
ck((int)$pdo->query("SELECT COUNT(*) FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE() AND TRIGGER_NAME IN ('trg_accommodation_active_guard_bi','trg_accommodation_active_guard_bu')")->fetchColumn()===2,'database guard triggers installed');
$a=$prepare('QA-R1','qa-house-1',$e);$id=(int)$a['id'];
ck($a['room_name_snapshot']==='Room A'&&(int)$a['amount']<$start,'authoritative room and partial amount');
ck((int)$service->byId($id)['active_session_guard']===$sid,'database derives pending guard');
$pdo->prepare('UPDATE accommodation_transfers SET active_session_guard=NULL WHERE id=?')->execute([$id]);
ck((int)$service->byId($id)['active_session_guard']===$sid,'database prevents guard clearing while unresolved');
$retry=$prepare('QA-R1','qa-house-1',$e);ck((int)$retry['id']===$id&&!empty($retry['idempotent']),'prepare lost ACK exact replay');
reject(fn()=>$prepare('QA-R2','qa-house-1',$e),'same request different reservation blocked');
reject(fn()=>$prepare('QA-R2','qa-house-pending'),'one unresolved transfer per session');
reject(fn()=>$settle->settle($e+['session_id'=>$sid,'mode'=>'itemized','destination'=>'subscriber','selection'=>$sel,'subscriber_id'=>$Q['subs'][0],'request_id'=>'qa-house-block','print_receipt'=>false],$actor,false,true),'pending room blocks subscriber');
$x=$service->attemptCharge($id,$actor);ck(!empty($x['success'])&&$charges===1,'first room local settlement after actual House payload validator');
ck($expected()['expected_remaining_total']===$start-(int)$a['amount'],'first partial leaves remainder');
ck($service->byId($id)['resolved_at']!==null&&$service->byId($id)['active_session_guard']===null,'resolved first allocation releases session guard');
$x=$service->attemptCharge($id,$actor);ck(!empty($x['success'])&&$charges===1,'posted retry does not recharge');
$b=$prepare('QA-R2','qa-house-2');$id2=(int)$b['id'];ck($id2!==$id&&$b['external_order_id']!==$a['external_order_id'],'second room independent external identity');
$x=$service->attemptCharge($id2,$actor);ck(!empty($x['success'])&&$charges===2,'second room actual Local allocation');
reject(fn()=>$service->attemptVoid($id,'older reversal',$actor),'older receipt rejected before remote void');
ck($voids===0,'no premature remote void');
$x=$service->attemptVoid($id2,'QA reversal',$actor);ck(!empty($x['success'])&&$voids===1,'latest room remote then local reversal');
ck($expected()['expected_remaining_total']===$start-(int)$a['amount'],'reversal restores exact remainder');
$e=$expected();
$direct=$e+['session_id'=>$sid,'mode'=>'itemized','destination'=>'direct','selection'=>$sel,'request_id'=>'qa-house-direct','print_receipt'=>false];
$r=$settle->review($direct,$actor);$direct['tenders']=[['type'=>'cash','amount'=>$r['total']]];
$r=$settle->settle($direct,$actor);ck(empty($r['closes_session']),'direct payment after room keeps order open');
$e=$expected();$sub=$settle->settle($e+['session_id'=>$sid,'mode'=>'itemized','destination'=>'subscriber','selection'=>$sel,'subscriber_id'=>$Q['subs'][0],'request_id'=>'qa-house-subscriber','print_receipt'=>false],$actor,false,true);
ck(empty($sub['closes_session']),'subscriber after room/direct remains open');
$c=$prepare('QA-R2','qa-house-unknown');$id3=(int)$c['id'];$unknown=true;$x=$service->attemptCharge($id3,$actor);
ck(empty($x['success'])&&!empty($x['ambiguous']),'external timeout leaves unknown state');
$before=$charges;reject(fn()=>$service->attemptCharge($id3,$actor),'unknown result blocks blind replay');
ck($charges===$before&&$expected()['expected_remaining_total']>0,'unknown never decrements local balance or sends again');
reject(fn()=>$prepare('QA-R1','qa-house-after-unknown'),'unknown holds all further allocations');
ck($service->transferStatusForSession($sid,$actor,'qa-house-1')['state']==='committed','exact prior receipt lookup despite new unknown allocation');
ck($service->transferStatusForSession($sid,$actor,'qa-house-unknown')['state']==='remote_result_unknown','exact current uncertain request lookup');
ck($service->transferStatusForSession($sid,$actor,'qa-house-nonexistent')['state']==='unconfirmed','missing request never resolves to older receipt');
ck($service->transferStatusForSession($sid,$actor,'qa-house-1',$id3)['state']==='unconfirmed','mismatching transfer ID and request rejected');
ck($service->transferStatusForSession($sid,$actor)['state']==='requires_review','ambiguous session-only lookup refuses historical receipt');
$again=$settle->settle($direct,$actor);
ck(!empty($again['idempotent'])&&(int)$again['settlement_id']===(int)$r['settlement_id'],'prior direct exact replay remains read-only during unknown allocation');
echo json_encode(['scope'=>'actual Local MariaDB, real House 2.1 payload validator, simulated external ledger and network; no field or full House HTTP acceptance','charges'=>$charges,'voids'=>$voids,'remaining'=>$expected()['expected_remaining_total']],JSON_THROW_ON_ERROR).PHP_EOL;
