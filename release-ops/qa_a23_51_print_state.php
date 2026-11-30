<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('GITHUB_ACTIONS')!=='true')exit(2);
$w=realpath($argv[1]);if(!$w||!str_starts_with($w,getenv('RUNNER_TEMP').'/'))exit(2);
require $w.'/local/bootstrap.php';$cfg=require $w.'/config.php';
if(($cfg['db']['host']??'')!=='127.0.0.1'||($cfg['db']['name']??'')!=='sokna_cp150')exit(2);
$c=sokna_local_bootstrap($cfg);$p=$c->database();
if($argv[2]==='init'){
 $token=bin2hex(random_bytes(32));$p->prepare("INSERT INTO print_agents(name,token_hash,token_hint) VALUES('Synthetic receipt agent',?,?)")->execute([hash('sha256',$token),substr($token,-8)]);
 $id=(int)$p->lastInsertId();
 $p->prepare("UPDATE print_destinations SET agent_id=?,windows_queue_name='Synthetic receipt queue',active=1 WHERE destination_key='customer_receipt'")->execute([$id]);
 file_put_contents($w.'/qa-agent-token',$token);chmod($w.'/qa-agent-token',0600);
 echo "PASS synthetic print destination configured\n";exit;
}
$sid=(int)$argv[2];$a=null;
try{$a=$c->settlements()->account($sid);}catch(Throwable $e){if(($e->errorCode??'')!=='session_closed')throw $e;}
$jobs=$p->prepare('SELECT id,job_type,destination_key,status,entity_type,entity_id,requested_by_user_id,idempotency_key,payload_json FROM print_jobs WHERE (entity_type="account_preview" AND entity_id=?) OR (entity_type IN("settlement","settlement_reprint") AND entity_id IN(SELECT id FROM settlement_records WHERE session_id=?)) ORDER BY id');$jobs->execute([$sid,$sid]);$rows=$jobs->fetchAll(PDO::FETCH_ASSOC);
foreach($rows as &$j){$j['id']=(int)$j['id'];$j['payload']=json_decode($j['payload_json'],true,512,JSON_THROW_ON_ERROR);unset($j['payload_json']);}unset($j);
$financial=[];foreach(['table_sessions'=>'id','orders'=>'session_id','settlement_records'=>'session_id'] as $t=>$field){$q=$p->prepare("SELECT * FROM $t WHERE $field=? ORDER BY id");$q->execute([$sid]);$financial[$t]=$q->fetchAll(PDO::FETCH_ASSOC);}
echo json_encode(['account'=>$a?array_intersect_key($a,array_flip(['remaining_total','remaining_discount','paid_total','signature','subtotal','discount','tax','total'])):null,'financial_sha'=>hash('sha256',json_encode($financial,JSON_THROW_ON_ERROR)),'receipt_count'=>count($financial['settlement_records']),'session_status'=>$financial['table_sessions'][0]['status']??null,'jobs'=>$rows],JSON_THROW_ON_ERROR|JSON_UNESCAPED_UNICODE);
