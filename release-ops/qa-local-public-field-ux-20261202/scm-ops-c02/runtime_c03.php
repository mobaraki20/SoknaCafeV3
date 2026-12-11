<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$w=realpath($argv[1]);$cfg=require $w.'/config.php';
if(($cfg['db']['host']??'')!=='127.0.0.1'||($cfg['db']['name']??'')!=='sokna_cp150'||($cfg['db']['pass']??'')!==getenv('QA_DB_PASSWORD'))exit(2);
require $w.'/local/bootstrap.php';$c=sokna_local_bootstrap($cfg);$p=$c->database();
function ck(bool $b,string $label):void{if(!$b)throw new RuntimeException($label);echo "PASS $label\n";}
function rq(string $id):array{return ['request_id'=>'c03-qa-'.$id,'runtime_instance_id'=>'c03-qa-instance','trigger_key'=>'maintenance.health','correlation_id'=>'c03-qa-correlation','requested_at'=>gmdate('c'),'budget_ms'=>30000];}
use Sokna\Local\Runtime\RuntimeTriggerService;
$r=rq('maintenance-recovery');$n=0;
$first=new RuntimeTriggerService($p,['maintenance.health'=>function()use(&$n){$n++;return ['success'=>true];}]);
ck($first->accept($r)['worker_success']===true,'initial receipt');
$initial=$p->prepare('SELECT result_json FROM runtime_trigger_receipts WHERE request_id=?');
ck($n===1,'first worker once');
$running=['execution'=>['state'=>'running','attempt'=>1,'worker_completed'=>false,'started_at'=>gmdate('c')]];
$q=$p->prepare("UPDATE runtime_trigger_receipts SET state='accepted',accepted_at=DATE_SUB(CURRENT_TIMESTAMP(),INTERVAL 70 SECOND),result_json=? WHERE request_id=?");$q->execute([json_encode($running),$r['request_id']]);
$recovery=$c->runtimeTriggers()->recoverAbandonedAccepted();ck($recovery['recovered']>=1,'real abandoned receipt recovery');
$initial->execute([$r['request_id']]);$marker=json_decode($initial->fetchColumn(),true);ck($marker['error_code']==='worker_interrupted_after_acceptance'&&$marker['execution']['worker_completed']===false,'real interruption marker');
$a=$c->runtimeTriggers()->accept($r);ck($a['worker_success']===true&&$a['worker_completed']===true,'actual maintenance handler resumed');
$initial->execute([$r['request_id']]);$result=json_decode($initial->fetchColumn(),true);ck($result['execution']['attempt']===2&&$result['execution']['resumed']===true,'exact second attempt');
$b=$c->runtimeTriggers()->accept($r);ck($b['deduplicated']===true&&$b['worker_success']===true,'completed maintenance retry deduplicated');
$initial->execute([$r['request_id']]);ck(json_decode($initial->fetchColumn(),true)===$result,'completed result immutable');
$f=rq('terminal-failure');$count=0;$s=new RuntimeTriggerService($p,['maintenance.health'=>function()use(&$count){$count++;return ['success'=>false,'error_code'=>'qa_terminal'];}]);
$s->accept($f);$b=$s->accept($f);ck($b['worker_error_code']==='qa_terminal'&&$count===1,'terminal failure remains failure and not retried');
echo "PASS runtime narrow recovery; synthetic interruption state, real MariaDB and actual maintenance handler; no Windows service claim\n";
