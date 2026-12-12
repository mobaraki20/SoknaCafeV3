<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=realpath($argv[1]);if(!$root||basename($root)!=='local'||!is_file(dirname($root).'/.disposable-gate'))exit(2);
require $root.'/bootstrap.php';$core=sokna_local_bootstrap(require dirname($root).'/config.php');$pdo=$core->database();
$Q=json_decode(file_get_contents(dirname($root).'/c05-finance.json'),true,512,JSON_THROW_ON_ERROR);
$sid=(int)$Q['session'];$line=(int)$Q['line'];$actor=$pdo->query("SELECT id,role FROM users WHERE username='qa-target'")->fetch(PDO::FETCH_ASSOC);
function ck($v,$name){if(!$v)throw new RuntimeException($name);echo "PASS $name\n";}
function reject(callable $f,string $code){try{$f();}catch(\Sokna\Local\Domain\Integrations\IntegrationException|\Sokna\Local\Domain\Finance\SettlementException $e){ck(($e->errorCode??'')===$code,'rejected '.$code);return;}throw new RuntimeException("accepted $code");}
$h=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_house_c07;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
$transport=new \Sokna\Local\Domain\Integrations\AccommodationTransport(\Sokna\Local\Core\Config::fromArray(['integrations'=>['accommodation'=>['enabled'=>true,'base_url'=>'http://127.0.0.1:18889','api_key'=>'synthetic-c07-house-only']]]));
$service=new \Sokna\Local\Domain\Integrations\AccommodationService($pdo,$core->identityRepository(),$core->capabilities(),$core->settlements(),$transport);
$settle=$core->settlements();$sel=[['order_item_id'=>$line,'quantity'=>1]];
$account=$settle->account($sid);$start=$account['remaining_total'];$e=['expected_session_id'=>$sid,'expected_remaining_total'=>$start,'expected_signature'=>$account['signature']];
$req='qa-actual-lost-ack';$a=$service->prepareItemized($sid,'QA-R1',$sel,$e,$req,$actor);$id=(int)$a['id'];
$x=$service->attemptCharge($id,$actor);
ck(empty($x['success'])&&!empty($x['ambiguous']),'actual HTTP response disconnected after remote commit');
$q=$h->prepare('SELECT transaction_id,payload_hash,amount FROM c07h_cafe_charges WHERE external_order_id=?');$q->execute([$a['external_order_id']]);$r=$q->fetch(PDO::FETCH_ASSOC);ck(is_array($r)&&$r['payload_hash']===$a['payload_hash']&&(int)$r['amount']===(int)$a['amount'],'remote ledger actually committed immutable charge');
ck($settle->account($sid)['remaining_total']===$start,'local balance unchanged without verified ACK');
ck($service->transferStatusForSession($sid,$actor,$req,$id)['state']==='remote_result_unknown','durable uncertain transfer status');
reject(fn()=>$service->attemptCharge($id,$actor),'remote_result_unknown');
reject(fn()=>$service->recoverItemizedCharge($id,'wrong-identity',$actor),'transfer_identity_conflict');
$lockName='sokna_house_charge_'.substr(hash('sha256',(string)$pdo->query('SELECT DATABASE()')->fetchColumn().':'.$id),0,40);
$other=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_cp150;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
$l=$other->prepare('SELECT GET_LOCK(?,0)');$l->execute([$lockName]);ck((int)$l->fetchColumn()===1,'separate connection holds active sender lock');$l->closeCursor();
reject(fn()=>$service->recoverItemizedCharge($id,$req,$actor),'accommodation_charge_in_progress');
$l=$other->prepare('SELECT RELEASE_LOCK(?)');$l->execute([$lockName]);$l->closeCursor();
$x=$service->recoverItemizedCharge($id,$req,$actor);
ck(!empty($x['success'])&&$service->byId($id)['remote_transaction_id']===$r['transaction_id'],'explicit exact recovery verifies original real House receipt');
ck((int)$h->query('SELECT COUNT(*) FROM c07h_cafe_charges')->fetchColumn()===1,'no duplicate actual charge');
ck($settle->account($sid)['remaining_total']===$start-(int)$a['amount'],'local remainder decremented exactly once');
$q=$pdo->prepare("SELECT COUNT(*) FROM settlement_records WHERE accommodation_transfer_id=? AND status='completed'");$q->execute([$id]);ck((int)$q->fetchColumn()===1,'one Local receipt');
$x=$service->recoverItemizedCharge($id,$req,$actor);ck(!empty($x['success'])&&$settle->account($sid)['remaining_total']===$start-(int)$a['amount'],'recovery after success read-only replay');
echo json_encode(['scope'=>'actual House HTTP response loss after commit, explicit exact recovery, two DB connections, synthetic data; no field or full UI acceptance','external_order_id'=>$a['external_order_id'],'remaining'=>$settle->account($sid)['remaining_total']],JSON_THROW_ON_ERROR).PHP_EOL;
