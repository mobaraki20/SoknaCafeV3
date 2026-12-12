<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=realpath($argv[1]);if(!$root||basename($root)!=='local'||!is_file(dirname($root).'/.disposable-gate'))exit(2);
require $root.'/bootstrap.php';$core=sokna_local_bootstrap(require dirname($root).'/config.php');$pdo=$core->database();
$Q=json_decode(file_get_contents(dirname($root).'/c05-finance.json'),true,512,JSON_THROW_ON_ERROR);
$sid=(int)$Q['session'];$line=(int)$Q['line'];$actor=$pdo->query("SELECT id,role FROM users WHERE username='qa-target'")->fetch(PDO::FETCH_ASSOC);
function ck($v,$name){if(!$v)throw new RuntimeException($name);echo "PASS $name\n";}
function reject(callable $f,string $name){try{$f();}catch(\Sokna\Local\Domain\Integrations\IntegrationException|\Sokna\Local\Domain\Finance\SettlementException $e){echo "PASS $name\n";return;}throw new RuntimeException("accepted $name");}
$h=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_house_c07;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
$transport=new \Sokna\Local\Domain\Integrations\AccommodationTransport(\Sokna\Local\Core\Config::fromArray(['integrations'=>['accommodation'=>['enabled'=>true,'base_url'=>'http://127.0.0.1:18888','api_key'=>'synthetic-c07-house-only']]]));
$service=new \Sokna\Local\Domain\Integrations\AccommodationService($pdo,$core->identityRepository(),$core->capabilities(),$core->settlements(),$transport);
$settle=$core->settlements();$sel=[['order_item_id'=>$line,'quantity'=>1]];
$expected=function()use($settle,$sid){$a=$settle->account($sid);return ['expected_session_id'=>$sid,'expected_remaining_total'=>$a['remaining_total'],'expected_signature'=>$a['signature']];};
$prepare=function($code,$req,$e=null)use($service,$sid,$sel,$expected,$actor){return $service->prepareItemized($sid,$code,$sel,$e??$expected(),$req,$actor);};
$count=fn()=>(int)$h->query('SELECT COUNT(*) FROM c07h_cafe_charges')->fetchColumn();
$read=function($external)use($h){$q=$h->prepare('SELECT c.*,r.code FROM c07h_cafe_charges c JOIN c07h_reservations r ON r.id=c.reservation_id WHERE c.external_order_id=?');$q->execute([$external]);return $q->fetch(PDO::FETCH_ASSOC);};
$start=$expected()['expected_remaining_total'];$e=$expected();
reject(fn()=>$prepare('QA-MULTI','qa-real-multi'),'real House multi-room identity rejected');
ck($count()===0,'no external charge on ambiguous reservation');
$a=$prepare('QA-R1','qa-real-one',$e);$id=(int)$a['id'];
ck($a['room_name_snapshot']==='Room A'&&(int)$a['amount']<$start,'actual HTTP reservation identity and partial amount');
$t=$service->byId($id);
$wire=['external_order_id'=>$t['external_order_id'],'reservation_code'=>$t['reservation_code'],'amount'=>(int)$t['amount'],'currency'=>'TOMAN','invoice'=>json_decode($t['wire_invoice_snapshot_json'],true,512,JSON_THROW_ON_ERROR),'payload_hash'=>$t['payload_hash'],'requested_at'=>date(DATE_ATOM)];
$first=$transport->charge($wire);ck(!empty($first['success'])&&$count()===1,'real House HTTP commit before Local finalization');
ck($expected()['expected_remaining_total']===$start,'unfinalized remote commit leaves Local balance unchanged');
$x=$service->attemptCharge($id,$actor);$r=$read($t['external_order_id']);
ck(!empty($x['success'])&&$count()===1&&$r['code']==='QA-R1'&&$r['status']==='posted'&&$r['payload_hash']===$t['payload_hash']&&(int)$r['amount']===(int)$t['amount'],'same identity retry obtains existing real House ledger');
ck($service->byId($id)['remote_transaction_id']===$r['transaction_id'],'identical House receipt persisted locally');
ck($expected()['expected_remaining_total']===$start-(int)$a['amount'],'first partial leaves exact remainder');
$x=$service->attemptCharge($id,$actor);ck(!empty($x['success'])&&$count()===1,'Local posted replay no duplicate House record');
$b=$prepare('QA-R2','qa-real-two');$id2=(int)$b['id'];$x=$service->attemptCharge($id2,$actor);
$r2=$read($b['external_order_id']);
ck(!empty($x['success'])&&$count()===2&&$r2['code']==='QA-R2'&&(int)$r2['amount']===(int)$b['amount'],'second independent reservation real ledger');
reject(fn()=>$service->attemptVoid($id,'older reversal',$actor),'older receipt rejected before remote void');
$x=$service->attemptVoid($id2,'QA reversal',$actor);ck(!empty($x['success'])&&$read($b['external_order_id'])['status']==='voided','real House void followed by Local reversal');
$v=$transport->void(['external_order_id'=>$b['external_order_id'],'reason'=>'QA reversal','requested_at'=>date(DATE_ATOM)]);
ck(!empty($v['success'])&&!empty($v['idempotent'])&&(int)$h->query('SELECT COUNT(*) FROM c07h_cafe_charge_voids')->fetchColumn()===1,'actual House void replay retains one reversal');
ck($expected()['expected_remaining_total']===$start-(int)$a['amount'],'void restores exact Local remainder');
$e=$expected();$d=$e+['session_id'=>$sid,'mode'=>'itemized','destination'=>'direct','selection'=>$sel,'request_id'=>'qa-real-direct','print_receipt'=>false];$r=$settle->review($d,$actor);$d['tenders']=[['type'=>'cash','amount'=>$r['total']]];$r=$settle->settle($d,$actor);
ck(empty($r['closes_session']),'direct payment after House allocation keeps account open');
foreach($Q['subs'] as $n=>$sub){$e=$expected();$r=$settle->settle($e+['session_id'=>$sid,'mode'=>'itemized','destination'=>'subscriber','selection'=>$sel,'subscriber_id'=>$sub,'request_id'=>'qa-real-sub-'.$n,'print_receipt'=>false],$actor,false,true);ck(!empty($r['settlement_id']),'separate subscriber allocation '.$n);}
$q=$pdo->prepare("SELECT COALESCE(SUM(CASE WHEN status='completed' THEN total WHEN status='reversal' THEN -total ELSE 0 END),0) FROM settlement_records WHERE session_id=?");$q->execute([$sid]);
ck(!empty($r['closes_session'])&&(int)$r['remaining_total']===0&&(int)$q->fetchColumn()===$start,'mixed real House direct and two subscribers settle exactly');
echo json_encode(['scope'=>'actual HTTP transport and separate exact House API/schema/ledger; remote-first commit replay before Local attempt, not network timeout recovery; no field or UI acceptance','charges'=>$count(),'remaining'=>(int)$r['remaining_total']],JSON_THROW_ON_ERROR).PHP_EOL;
