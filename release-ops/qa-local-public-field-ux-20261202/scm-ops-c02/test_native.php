<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_OPS_SQL_QA')!=='YES'||$argc!==2)throw new RuntimeException('DISPOSABLE_ONLY');
date_default_timezone_set('UTC');
$root=$argv[1];
function conn(string $schema=''):PDO {return new PDO('mysql:host=127.0.0.1;port=3306;'.($schema?'dbname='.$schema.';':'').'charset=utf8mb4','root','disposable-ops-qa',[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_EMULATE_PREPARES=>false]);}
function schema(string $name,array $paths):PDO{
    $p=conn();$p->exec('CREATE DATABASE '.$name);$p=conn($name);$p->exec("SET time_zone='+00:00'");
    foreach($paths as $f){$sql=preg_replace('/^--.*$/m','',file_get_contents($f));foreach(explode(';',$sql) as $s)if(trim($s)!=='')$p->exec($s);}
    return $p;
}
function ck(bool $b,string $label):void{if(!$b)throw new RuntimeException($label);echo 'PASS '.$label.PHP_EOL;}
$j=$root.'/jx';$h=$root.'/hh';
if(getenv('SOKNA_OPS_SQL_SCOPE')!=='local'){
foreach(['Shared/IranTime.php','Connectivity/ConnectivityService.php','Remote/RemoteReadModelService.php','Realtime/RealtimeService.php'] as $f)require $j.'/src/'.$f;
$files=glob($j.'/database/migrations/*.sql');sort($files);
$p=schema('sokna_ops_public_qa',$files);
$p->exec("INSERT INTO installations(installation_id) VALUES('qa-ops')");
$c=new Sokna\PublicEdge\Connectivity\ConnectivityService($p);
$r=new Sokna\PublicEdge\Realtime\RealtimeService($p,$c,new Sokna\PublicEdge\Remote\RemoteReadModelService($p,$c));
$c->heartbeat('qa-ops','HH-test','observed_recently',['runtime_unresolved_failure'=>true]);
$s=['installation_id'=>'qa-ops','projection_id'=>'qa-operator','capabilities'=>['finance.settle']];
$e=['request_id'=>'ops-preview-001','kind'=>'settlement.account_preview_print','created_at'=>gmdate('c'),'expires_at'=>gmdate('c',time()+120),'payload'=>['session_id'=>1]];
ck($r->enqueue($s,$e)['status']===202,'manual preview queued');
ck(($r->enqueue($s,$e)['body']['deduplicated']??false)===true,'same request replay');
$d=$e;$d['request_id']='ops-preview-002';ck($r->enqueue($s,$d)['status']===409,'other tab blocked by DB');
ck(($r->enqueueDiagnosticProbe('qa-ops','ops-probe-001','qa-correlation',true)['body']['state']??null)==='suppressed','business before automatic probe');
$claim=$r->claim('qa-ops')['body'];ck(($claim['request']['request_id']??null)===$e['request_id'],'claim exact request');
ck($r->enqueue($s,$d)['status']===409,'claimed other tab blocked');
$a=['request_id'=>$e['request_id'],'lease_token'=>$claim['lease_token'],'state'=>'committed','result'=>['job_id'=>1]];
ck($r->ack('qa-ops',$a)['status']===200,'ACK commit');
ck(($r->ack('qa-ops',$a)['body']['deduplicated']??false)===true,'ACK retry');
ck($r->enqueue($s,$d)['status']===409,'recent committed click guarded');
ck($r->enqueueDiagnosticProbe('qa-ops','ops-probe-002','qa-correlation',true)['status']===202,'idle automatic probe');
ck(($r->enqueueDiagnosticProbe('qa-ops','ops-probe-003','qa-correlation',true)['body']['state']??null)==='suppressed','second auto probe suppressed');
$q=$r->claim('qa-ops')['body'];ck(($q['request']['request_id']??null)==='ops-probe-002','claim probe');
ck($r->ack('qa-ops',['request_id'=>'ops-probe-002','lease_token'=>$q['lease_token'],'state'=>'committed','result'=>['success'=>true,'kind'=>'diagnostics.ping','probe_id'=>'ops-probe-002']])['status']===200,'probe ACK');
$health=fn()=>Sokna\PublicEdge\Connectivity\ConnectivityService::healthDecision($c->status('qa-ops'),$r->diagnostics('qa-ops'),time());
ck($health()['health_reason']==='runtime_unverified','fresh heartbeat and ACK cannot mask runtime failure');
$c->heartbeat('qa-ops','HH-test','observed_recently',['runtime_unresolved_failure'=>false]);ck($health()['state']==='ok','fresh runtime and current round trip');
$p->exec("UPDATE installations SET authority_epoch=2 WHERE installation_id='qa-ops'");ck($health()['health_reason']==='round_trip_unverified','old authority evidence rejected');
$old=$e;$old['request_id']='ops-expired-001';$old['created_at']=gmdate('c',time()-180);$old['expires_at']=gmdate('c',time()-60);
ck($r->enqueue($s,$old)['status']===202,'expiry queue admission contract');
$r->claim('qa-ops');ck($p->query("SELECT state FROM realtime_requests WHERE request_id='ops-expired-001'")->fetchColumn()==='expired','expiry before execution');
$none=$s;$none['capabilities']=[];$forbidden=$e;$forbidden['request_id']='ops-forbidden-001';ck($r->enqueue($none,$forbidden)['status']===403,'finance capability preserved');
}
foreach(['Core/IdentityRepository.php','Core/PdoIdentityRepository.php','Domain/Printing/PrintException.php','Domain/Printing/PrintTemplatePackageService.php','Domain/Printing/PrintService.php'] as $f)require $h.'/src/'.$f;
$migrations=glob($h.'/database/migrations/*.sql');sort($migrations);
$l=schema('sokna_ops_local_qa',array_slice($migrations,0,15));
$l->exec("INSERT INTO users(id,username,password_hash,display_name,role,active) VALUES(1,'qa','not-a-login','QA','operator',1)");
$l->exec("UPDATE print_destinations SET active=1 WHERE destination_key='customer_receipt'");
$service=new Sokna\Local\Domain\Printing\PrintService($l,new Sokna\Local\Core\PdoIdentityRepository($l),new Sokna\Local\Domain\Printing\PrintTemplatePackageService($l));
$m=new ReflectionMethod($service,'assertCustomerPrintAdmissionTx');
$key='account:preview:session:10:ops-print-1';$l->beginTransaction();$m->invoke($service,'account_preview','10',$key);$job=$service->enqueueTx('customer_account_preview','customer_receipt',['qa'=>true],'account_preview','10',1,$key);$l->commit();
foreach(['pending','claimed','started','blocked','unknown','recovery_hold','submitted'] as $state){
 $l->prepare("UPDATE print_jobs SET status=?,submitted_at=NOW() WHERE id=?")->execute([$state,$job['job_id']]);
 $l->beginTransaction();$m->invoke($service,'account_preview','10',$key);$denied=false;
 try{$m->invoke($service,'account_preview','10','other-tab-request');}catch(Sokna\Local\Domain\Printing\PrintException $x){$denied=$x->errorCode==='print_request_in_progress';}
 $l->rollBack();ck($denied,'distinct Local request blocked '.$state);
}
$l->exec("UPDATE print_jobs SET status='submitted',submitted_at=DATE_SUB(NOW(),INTERVAL 10 SECOND)");$l->beginTransaction();$m->invoke($service,'account_preview','10','later-manual-request');$l->rollBack();ck(true,'later intentional manual reprint allowed');
ck((int)$l->query('SELECT COUNT(*) FROM print_jobs')->fetchColumn()===1,'one Local synthetic job only');
echo json_encode(['status'=>'PASS','scope'=>'real MariaDB service methods with synthetic ACK; not actual cross-host HTTP, browser, spooler or installed runtime','production_authorized'=>false]).PHP_EOL;
