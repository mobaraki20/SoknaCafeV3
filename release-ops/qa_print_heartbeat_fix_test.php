<?php
declare(strict_types=1);
// Synthetic only. Never use live support data or installed host credentials.
if(PHP_SAPI!=='cli'||getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$root=realpath($argv[1]);if(!$root||basename($root)!=='local'||!str_starts_with($root,getenv('RUNNER_TEMP').'/'))exit(2);
require $root.'/bootstrap.php';require_once $root.'/src/Setup/BrowserSetupService.php';
function ck($ok,$n){if(!$ok)throw new RuntimeException($n);echo "PASS $n\n";}
$server=new PDO('mysql:host=127.0.0.1;port=3306;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
$extra=array_diff($server->query('SHOW DATABASES')->fetchAll(PDO::FETCH_COLUMN),['information_schema','mysql','performance_schema','sys']);ck(!$extra,'empty disposable DB');
$server->exec('CREATE DATABASE sokna_print_qa CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci');
$setup=new \Sokna\Local\Setup\BrowserSetupService(dirname($root),$root);
$status=$setup->installNew(['data_dir'=>dirname($root).'/data','db'=>['host'=>'127.0.0.1','port'=>'3306','name'=>'sokna_print_qa','user'=>'root','pass'=>getenv('QA_DB_PASSWORD')],'admin_user'=>'qa-print','admin_password'=>'synthetic-qa-admin-only','cafe_name'=>'QA print','table_count'=>2]);
ck($status['success']??false,'real clean setup');
$cfg=require dirname($root).'/config.php';$core=sokna_local_bootstrap($cfg);$pdo=$core->database();
$applied=$pdo->query('SELECT version FROM schema_migrations ORDER BY version')->fetchAll(PDO::FETCH_COLUMN);$catalog=array_keys($core->migrations()->catalog());ck(count($catalog)===93&&$applied===$catalog,'93 actual migrations, exact ledger');
$pdo->exec("SET SESSION sql_mode='STRICT_TRANS_TABLES,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION'");
$token=bin2hex(random_bytes(32));$pdo->prepare("INSERT INTO print_agents(name,token_hash,token_hint) VALUES('Synthetic agent',?,?)")->execute([hash('sha256',$token),substr($token,-8)]);
$id=(int)$pdo->lastInsertId();$pdo->prepare("UPDATE print_destinations SET agent_id=?,windows_queue_name='Synthetic queue',active=1")->execute([$id]);
$cmd=[PHP_BINARY,'-S','127.0.0.1:18765','-t',$root.'/public'];$log=dirname($root).'/http.log';
$proc=proc_open($cmd,[0=>['pipe','r'],1=>['file',$log,'a'],2=>['file',$log,'a']],$pipes);
if(!is_resource($proc))throw new RuntimeException('HTTP server');fclose($pipes[0]);sleep(2);
function http($action,$body,$token){
 $c=curl_init('http://127.0.0.1:18765/print-agent/v4/api.php?action='.$action);
 curl_setopt_array($c,[CURLOPT_RETURNTRANSFER=>true,CURLOPT_POST=>true,CURLOPT_HTTPHEADER=>['Content-Type: application/json','Authorization: Bearer '.$token],CURLOPT_POSTFIELDS=>json_encode($body,JSON_THROW_ON_ERROR),CURLOPT_TIMEOUT=>10]);
 $raw=curl_exec($c);$code=curl_getinfo($c,CURLINFO_HTTP_CODE);curl_close($c);
 return ['status'=>$code,'body'=>json_decode((string)$raw,true)];
}
$agent=$core->printing()->authenticate('Bearer '.$token);
$base=['agent_version'=>'6.2.11','hostname'=>'QA-SYNTHETIC','os_version'=>'Microsoft Windows NT 10.0.19044.0','printers'=>[],'health'=>[],'bridge_protocol_version'=>1,'bridge_port'=>17653,'bridge_pairing_id'=>'synthetic-pairing','bridge_origin'=>'http://127.0.0.1:18080','uptime_seconds'=>60,'local_backlog_count'=>0,'local_unknown_count'=>0,'sqlite_health'=>'ok','disk_free_mb'=>1000];
$cases=['omitted'=>null,'explicit-null'=>null,'sql-wall-time'=>'2026-11-30 15:57:00','iso-z'=>'2026-11-30T12:27:00Z','iso-offset'=>'2026-11-30T12:27:00+00:00','dotnet-roundtrip'=>'2026-11-30T12:27:00.4886523+00:00','dotnet-nonzero-offset'=>'2026-11-30T15:57:00.4886523+03:30','cross-midnight'=>'2026-11-30T22:15:00.1234567Z','legacy-minute'=>'2026-11-30 15:57','empty'=>'','invalid'=>'not-a-datetime','invalid-calendar'=>'2026-02-30T12:27:00Z','invalid-type'=>['not-a-time'],'too-long'=>str_repeat('x',65),'out-of-range'=>'0001-01-01T00:00:00Z'];
$results=[];$beforeJobs=(int)$pdo->query('SELECT COUNT(*) FROM print_jobs')->fetchColumn();
try{
 ck(http('probe',['agent_version'=>'6.2.11'],$token)['status']===200,'authenticated probe');
 foreach($cases as $name=>$value){
  $body=$base;if($name!=='omitted')$body['last_submission_at']=$value;
  $pdo->prepare("UPDATE print_agents SET last_heartbeat_at='2026-01-01 00:00:00',last_submission_at=NULL WHERE id=?")->execute([$id]);
  $r=http('heartbeat',$body,$token);
  $row=$pdo->query('SELECT last_heartbeat_at,last_submission_at FROM print_agents WHERE id='.$id)->fetch(PDO::FETCH_ASSOC);
  $direct='OK';$sqlstate=null;$driver=null;
  try{$core->printing()->heartbeat($agent,$body);}catch(Throwable $e){$direct=get_class($e);if($e instanceof PDOException){$sqlstate=$e->errorInfo[0]??null;$driver=$e->errorInfo[1]??null;}}
  $out=['case'=>$name,'http_status'=>$r['status'],'response_code'=>$r['body']['code']??null,'success'=>$r['body']['success']??false,'heartbeat_advanced'=>$row['last_heartbeat_at']!=='2026-01-01 00:00:00','stored_submission'=>$row['last_submission_at'],'direct_exception'=>$direct,'sqlstate'=>$sqlstate,'driver_code'=>$driver];
  $results[$name]=$out;echo json_encode($out,JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR).PHP_EOL;
  $expected=['omitted'=>null,'explicit-null'=>null,'sql-wall-time'=>'2026-11-30 15:57:00','iso-z'=>'2026-11-30 15:57:00','iso-offset'=>'2026-11-30 15:57:00','dotnet-roundtrip'=>'2026-11-30 15:57:00','dotnet-nonzero-offset'=>'2026-11-30 15:57:00','cross-midnight'=>'2026-12-01 01:45:00','legacy-minute'=>'2026-11-30 15:57:00','empty'=>null];
  if(array_key_exists($name,$expected)){
    ck($r['status']===200&&$out['success']===true&&$out['heartbeat_advanced']&&$direct==='OK'&&$out['stored_submission']===$expected[$name],'correct heartbeat and Tehran storage '.$name);
  }else{
    ck($r['status']===422&&$out['response_code']==='invalid_last_submission_at'&&!$out['heartbeat_advanced']&&$out['stored_submission']===null&&$direct==='Sokna\\Local\\Domain\\Printing\\PrintException'&&$sqlstate===null,'structured rejection with no partial update '.$name);
  }
 }
 ck(http('probe',['agent_version'=>'6.2.11'],'invalid')['status']===401,'invalid auth denied');
 ck(http('probe',['agent_version'=>'6.2.11'],$token)['status']===200,'probe still works after heartbeat failures');
 ck((int)$pdo->query('SELECT COUNT(*) FROM print_jobs')->fetchColumn()===$beforeJobs,'no print job created or mutated');
 $receipt=['status'=>'PASS_LOCAL_TIMESTAMP_FIX_QA_ONLY','version'=>trim(file_get_contents($root.'/VERSION.txt')),'mariadb'=>$pdo->query('SELECT VERSION()')->fetchColumn(),'sql_mode'=>$pdo->query('SELECT @@SESSION.sql_mode')->fetchColumn(),'session_timezone'=>$pdo->query('SELECT @@SESSION.time_zone')->fetchColumn(),'results'=>$results,'production_authorized'=>false,'product_source_changed'=>true,'change_scope'=>'ONE_LOCAL_FILE_ONLY'];
 file_put_contents(dirname($root).'/receipt.json',json_encode($receipt,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR));
}finally{proc_terminate($proc);proc_close($proc);}
