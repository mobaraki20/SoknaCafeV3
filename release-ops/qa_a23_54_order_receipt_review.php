<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('GITHUB_ACTIONS')!=='true'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$w=realpath($argv[1]);if(!$w||!str_starts_with($w,getenv('RUNNER_TEMP').'/'))exit(2);
require $w.'/local/bootstrap.php';$cfg=require $w.'/config.php';
if(($cfg['db']['host']??'')!=='127.0.0.1'||($cfg['db']['name']??'')!=='sokna_cp150')exit(2);
$c=sokna_local_bootstrap($cfg);$p=$c->database();$f=json_decode(file_get_contents($w.'/outcome-private.json'),true,512,JSON_THROW_ON_ERROR);$iid=$cfg['installation']['id'];$actor=$f['actor'];
function ck($x,$m){if(!$x)throw new RuntimeException($m);echo "PASS $m\n";}
function atomic($name){global $c,$iid,$actor,$f;$env=$f['cases'][$name]['envelope']+['actor_projection_id'=>$actor];return $c->lanStaffRealtimeReceipts()->dispatchAtomic($iid,$env,fn()=>$c->realtimeDispatch()->dispatch($env));}
function review($name,?string $who=null,?int $table=null):array{
 global $w,$f,$actor;
 $x=$f['cases'][$name];$tool=__DIR__.'/a2354-order-review/local-order-receipt-readonly.php';
 $cmd=[PHP_BINARY,$tool,$w.'/local',$x['request'],$who??$actor,(string)($table??$x['table'])];
 $pipes=[];$proc=proc_open($cmd,[1=>['pipe','w'],2=>['pipe','w']],$pipes);
 $v=stream_get_contents($pipes[1]);$err=stream_get_contents($pipes[2]);fclose($pipes[1]);fclose($pipes[2]);ck(proc_close($proc)===0,'real CLI '+$name);
 $r=json_decode($v,true,64,JSON_THROW_ON_ERROR);
 ck($r['read_only']===true&&$r['unlock_authorized']===false&&$r['resubmit_authorized']===false&&!$r['production_authorized'],'no release authority '.$name);return $r;
}
function snapshot():string{global $p;$a=[];foreach(['orders','order_items','table_drafts','table_draft_items','lan_staff_realtime_receipts','public_realtime_ack_outbox','audit_log','print_jobs','inventory_order_events'] as $t)$a[$t]=$p->query('SELECT * FROM '.$t.' ORDER BY '.($t==='public_realtime_ack_outbox'?'request_id':'id'))->fetchAll(PDO::FETCH_ASSOC);return hash('sha256',serialize($a));}
$commit=atomic('lan-only');ck($commit['state']==='committed','real canonical committed order');
$rej=atomic('stale-session');ck($rej['state']==='rejected'&&$rej['error_code']==='session_changed','real canonical rejection');
$before=snapshot();$results=[];
foreach(['lan-only'=>'CANONICAL_COMMIT_VERIFIED','stale-session'=>'CANONICAL_REJECTION_FOUND_TABLE_NOT_PROVEN','legacy-unknown'=>'LEGACY_OR_UNKNOWN_KEEP_FENCED','not-sent'=>'UNKNOWN_KEEP_FENCED'] as $name=>$expect){
 $r=review($name);ck($r['status']===$expect,$name.' '.$expect);$results[]=$name;
 if($name==='lan-only')ck($r['order']['id']===$commit['result']['order_id']&&$r['original_table_verified'],'correct linked order and original table');
 if($name==='stale-session')ck(!$r['original_table_verified']&&!isset($r['order']),'reject report does not pretend table proof');
}
$r=review('lan-only','user:999999');ck($r['status']==='IDENTITY_MISMATCH_KEEP_FENCED'&&!isset($r['order'])&&$r['receipt_state']===null,'wrong actor no receipt disclosure');$results[]='actor-mismatch';
$r=review('lan-only',null,999999);ck($r['status']==='COMMITTED_RECEIPT_LINK_UNVERIFIED_KEEP_FENCED'&&!isset($r['order']),'wrong original table fails closed');$results[]='table-mismatch';
ck(snapshot()===$before,'read-only CLI leaves all business, receipt, audit, stock and print rows unchanged');
$req=$f['cases']['not-sent']['request'];$p->prepare("INSERT INTO public_realtime_ack_outbox(request_id,lease_token,state,result_json,error_code) VALUES(?,'synthetic-only','committed','{}',NULL)")->execute([$req]);
$before=snapshot();$r=review('not-sent');ck($r['status']==='ACK_ONLY_KEEP_FENCED'&&!isset($r['order']),'orphan ACK is not proof');$results[]='ack-only';ck(snapshot()===$before,'orphan ACK check no mutation');
$req=$f['cases']['lan-only']['request'];$p->prepare("INSERT INTO public_realtime_ack_outbox(request_id,lease_token,state,result_json,error_code) VALUES(?,'synthetic-only','rejected','{}','synthetic-conflict')")->execute([$req]);
$before=snapshot();$r=review('lan-only');ck($r['status']==='ACK_RECEIPT_CONFLICT_KEEP_FENCED'&&!isset($r['order']),'conflicting ACK and receipt fail closed');$results[]='ack-conflict';ck(snapshot()===$before,'conflict check no mutation');
file_put_contents($w.'/receipts/order-review.json',json_encode(['status'=>'PASS_LOCAL_READ_ONLY_ORDER_REVIEW','cases'=>$results,'source'=>'231gq exact','actual_mariadb'=>true,'business_mutated_by_tool'=>false,'unlock_authorized'=>false,'production_authorized'=>false],JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));
