<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$w=realpath($argv[1]);if(!$w||!is_file($w.'/.disposable-gate'))exit(2);
$cfg=require $w.'/config.php';
if(($cfg['db']['host']??'')!=='127.0.0.1'||($cfg['db']['name']??'')!=='sokna_cp150'||($cfg['db']['pass']??'')!==getenv('QA_DB_PASSWORD'))exit(2);
require $w.'/local/bootstrap.php';$c=sokna_local_bootstrap($cfg);$p=$c->database();
$f=json_decode(file_get_contents($w.'/cp144-fixture.json'),true,64,JSON_THROW_ON_ERROR);
$actor=$p->query("SELECT id,role FROM users WHERE username='qa-target'")->fetch(PDO::FETCH_ASSOC);
$sid=(int)$f['hall']['partial']['session'];$sid2=(int)$f['hall']['race']['session'];
function snapshot(PDO $p):array{
  $out=[];foreach(['settlement_records','settlement_record_lines','subscriber_ledger','table_sessions','orders','order_items'] as $t){$out[$t]=hash('sha256',json_encode($p->query('SELECT * FROM '.$t.' ORDER BY id')->fetchAll(PDO::FETCH_ASSOC),JSON_THROW_ON_ERROR));}return $out;
}
function jobs(PDO $p,int $sid):array{$q=$p->prepare("SELECT id,status,idempotency_key FROM print_jobs WHERE entity_type='account_preview' AND entity_id=? ORDER BY id");$q->execute([(string)$sid]);return $q->fetchAll(PDO::FETCH_ASSOC);}
switch($argv[2]??''){
case 'setup':
 $p->exec("UPDATE print_destinations SET active=1 WHERE destination_key='customer_receipt'");
 $p->exec("INSERT INTO settings(setting_key,setting_value) VALUES('printing.quick.auto_direct','0'),('printing.quick.auto_preparation','0') ON DUPLICATE KEY UPDATE setting_value=VALUES(setting_value)");
 $t=$c->printTemplates();$id=(int)$t->installStandard('customer',$actor)['package_id'];$t->activate($id,$actor);
 $a=$c->settlements()->account($sid);$b=$c->settlements()->account($sid2);
 file_put_contents($w.'/ops-print-fixture.json',json_encode(['session'=>$sid,'session2'=>$sid2,'payload'=>['session_id'=>$sid,'expected_session_id'=>$sid,'expected_remaining_total'=>$a['remaining_total'],'expected_signature'=>$a['signature']],'payload2'=>['session_id'=>$sid2,'expected_session_id'=>$sid2,'expected_remaining_total'=>$b['remaining_total'],'expected_signature'=>$b['signature']],'snapshot'=>snapshot($p)],JSON_THROW_ON_ERROR));
 echo "PASS auto-off synthetic fixture prepared\n";break;
case 'probe':
 $r=$c->publicEdgeRelay()->diagnosticProbe(3);if(!($r['success']??false))throw new RuntimeException('actual signed relay probe '.json_encode(['hop'=>$r['hop']??null,'error'=>$r['error_code']??null]));
 echo "PASS signed HTTP probe ".json_encode(['latency_ms'=>$r['latency_ms']??null,'protocol'=>$r['transport_protocol']??null])."\n";break;
case 'exchange':
 $r=$c->publicEdgeRelay()->syncRealtimeExchange(8,3,(int)(microtime(true)*1000)+15000);echo json_encode(['processed'=>$r['processed']??null,'acked'=>$r['acked']??null])."\n";break;
case 'local-call':
 $a=json_decode(file_get_contents($w.'/ops-print-fixture.json'),true)['payload2'];
 $ready=$w.'/barrier-'.$argv[3];file_put_contents($ready,'ready');
 $end=microtime(true)+12;while(!is_file($w.'/barrier-go')){if(microtime(true)>$end)throw new RuntimeException('barrier timeout');usleep(1000);}
 try{$r=$c->settlements()->printOpenAccount($sid2,(int)$a['expected_remaining_total'],$a['expected_signature'],$argv[3],$actor,true);echo json_encode(['ok'=>true,'job_id'=>$r['job_id']??null])."\n";}catch(Throwable $e){echo json_encode(['ok'=>false,'error'=>$e->errorCode??get_class($e)])."\n";}break;
case 'verify-compat':
 $f2=json_decode(file_get_contents($w.'/ops-print-fixture.json'),true);$a=jobs($p,$sid);$b=jobs($p,$sid2);
 $want=getenv('COMBO')==='hj-jy'?1:0;
 if(count($a)!==$want||count($b)!==0||snapshot($p)!==$f2['snapshot'])throw new RuntimeException('unexpected jobs or financial change');
 echo "PASS compatibility job count and financial rows preserved\n";break;
case 'verify':
 $f2=json_decode(file_get_contents($w.'/ops-print-fixture.json'),true);$a=jobs($p,$sid);$b=jobs($p,$sid2);
 if(count($a)!==1||count($b)!==1)throw new RuntimeException('expected one job per session: '.count($a).'/'.count($b));
 if(snapshot($p)!==$f2['snapshot'])throw new RuntimeException('financial snapshot changed');
 echo "PASS exact one job per session; financial rows byte-equivalent\n";break;
default:exit(2);
}
