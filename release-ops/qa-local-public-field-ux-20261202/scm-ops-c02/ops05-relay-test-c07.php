<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=realpath($argv[1]);if(!$root||basename($root)!=='local'||!is_file(dirname($root).'/.disposable-gate'))exit(2);
require $root.'/bootstrap.php';$core=sokna_local_bootstrap(require dirname($root).'/config.php');$pdo=$core->database();
$Q=json_decode(file_get_contents(dirname($root).'/c05-finance.json'),true,512,JSON_THROW_ON_ERROR);
$F=json_decode(file_get_contents(dirname($root).'/cp144-fixture.json'),true,512,JSON_THROW_ON_ERROR);
$sid=(int)$Q['session'];$line=(int)$Q['line'];$actor=$pdo->query("SELECT id,role FROM users WHERE username='qa-target'")->fetch(PDO::FETCH_ASSOC);
function ck($v,$name){if(!$v)throw new RuntimeException($name);echo "PASS $name\n";}
$gateway=$core->lanStaffGateway();$session=['installation_id'=>$F['installation'],'projection_id'=>'user:'.$actor['id'],'capabilities'=>['finance.settle']];
$send=function($kind,$payload,$id)use($gateway,$session){return $gateway->realtime($session,['kind'=>'settlement.accommodation_'.$kind,'request_id'=>$id,'created_at'=>gmdate('c'),'expires_at'=>gmdate('c',time()+180),'payload'=>$payload]);};
$a=$core->settlements()->account($sid);$start=$a['remaining_total'];
$req='qa-lan-house-prepare-identity';
$p=['mode'=>'itemized','session_id'=>$sid,'expected_session_id'=>$sid,'expected_remaining_total'=>$start,'expected_signature'=>$a['signature'],'selection'=>[['order_item_id'=>$line,'quantity'=>1]],'reservation_code'=>'QA-R1','prepare_request_id'=>$req];
$r=$gateway->realtime($session+[],['kind'=>'settlement.accommodation_search','request_id'=>'qa-lan-house-search','created_at'=>gmdate('c'),'expires_at'=>gmdate('c',time()+180),'payload'=>['q'=>'QA-R1']]);
ck($r['state']==='committed'&&!empty($r['result']['rows']),'LAN actual House search');
$no=$gateway->realtime(array_replace($session,['capabilities'=>[]]),['kind'=>'settlement.accommodation_prepare','request_id'=>'qa-no-access','created_at'=>gmdate('c'),'expires_at'=>gmdate('c',time()+180),'payload'=>$p]);ck(($no['status']??0)===403,'LAN capability denied');
$r=$send('prepare',$p,'qa-lan-house-prepare-cmd');ck($r['state']==='committed'&&$r['result']['id']>0,'LAN non-atomic prepared exact domain transfer');
$target=['session_id'=>$sid,'transfer_id'=>(int)$r['result']['id'],'prepare_request_id'=>$req];
$r=$send('charge',$target,'qa-lan-house-charge-cmd');ck($r['state']==='unknown_review','LAN outer receipt never falsely claims rollback after remote commit');
ck($core->settlements()->account($sid)['remaining_total']===$start,'local balance unchanged without ACK');
$r=$send('status',$target,'qa-lan-house-status-cmd');ck($r['state']==='committed'&&$r['result']['state']==='remote_result_unknown','LAN exact status read');
$r=$send('recover',$target,'qa-lan-house-recover-cmd');ck($r['state']==='committed'&&$r['result']['destination']==='accommodation'&&$r['result']['settlement_id']>0,'LAN exact recovery returned Local receipt');
$h=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_house_c07;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'));ck((int)$h->query('SELECT COUNT(*) FROM c07h_cafe_charges')->fetchColumn()===1,'one actual House charge after LAN recovery');
ck($core->settlements()->account($sid)['remaining_total']<$start,'Local remainder reduced');
echo json_encode(['scope'=>'actual LAN gateway service, capability policy and realtime receipts, real House API loss and replay; not LAN browser or Public network'],JSON_THROW_ON_ERROR).PHP_EOL;
