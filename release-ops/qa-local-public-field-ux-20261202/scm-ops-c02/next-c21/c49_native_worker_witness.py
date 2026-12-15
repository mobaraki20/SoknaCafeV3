"""Observe a real authenticated HH N08 HTTP runtime worker during native SCM cutover.
No network endpoint other than the disposable loopback Cafe and MariaDB."""
import os,pathlib,hashlib
P=pathlib.Path
def attach(s,native):
    tmp=P(os.environ['RUNNER_TEMP'])
    guard=tmp/'c35-lock.php'
    guard.write_text(r'''<?php
declare(strict_types=1);
[$_, $port,$root,$ready,$release]=array_pad($argv,5,'');
if(PHP_SAPI!=='cli'||getenv('SOKNA_R186_CI_ONLY')!=='YES'||getenv('RUNNER_OS')!=='Windows'||!is_file($root.'/.u01-ci-only')||!ctype_digit($port))exit(91);
$p=new PDO("mysql:host=127.0.0.1;port=$port;dbname=sokna_r186_exact;charset=utf8mb4",'root','',[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
$p->beginTransaction();
try{
 $id=$p->query("SELECT id FROM notification_outbox WHERE event_key='qa.c35.legacy_sender' AND state='pending' FOR UPDATE")->fetchColumn();
 if(!$id)exit(92);
 file_put_contents($ready,(string)$p->query('SELECT CONNECTION_ID()')->fetchColumn());
 $until=microtime(true)+120;
 while(!is_file($release)&&microtime(true)<$until)usleep(50000);
 if(!is_file($release))exit(93);
}finally{if($p->inTransaction())$p->rollBack();}
''',encoding='utf-8')
    lock='sokna_rt_job_'+hashlib.sha256(b'qa-c35-legacy-sender').hexdigest()[:48]
    h=native/'qa/sokna-r186/R186Harness.cs';q=h.read_text()
    anchor='phase=>{if(command=="activate" && phase=="ROUTINE_"+fault)Environment.Exit(97);}'
    assert q.count(anchor)==1
    callback=r'''phase=>{
        if(command=="activate" && fault=="none" && phase=="ROUTINE_APACHE_STOP_INTENT"){
            if(DbScalar("SELECT IF(IS_USED_LOCK('__LOCK__') IS NULL,0,1)")!="1")throw new InvalidOperationException("C35_OLD_WORKER_NOT_ACTIVE_AT_STOP_INTENT");
            if(DbScalar("SELECT COUNT(*) FROM information_schema.INNODB_LOCK_WAITS w JOIN information_schema.INNODB_TRX r ON r.trx_id=w.requesting_trx_id JOIN information_schema.INNODB_TRX b ON b.trx_id=w.blocking_trx_id JOIN information_schema.INNODB_LOCKS l ON l.lock_id=w.requested_lock_id WHERE r.trx_mysql_thread_id=IS_USED_LOCK('__LOCK__') AND b.trx_mysql_thread_id=__BLOCKER__ AND l.lock_table LIKE '%notification_outbox%'".Replace("__BLOCKER__",Environment.GetEnvironmentVariable("C49_BLOCKER_ID")!))=="0")throw new InvalidOperationException("C35_OLD_WORKER_NOT_BLOCKED_AT_STOP_INTENT");
            oldPids=ApachePids();
            if(oldPids.Length==0)throw new InvalidOperationException("C35_OLD_APACHE_NOT_RUNNING");
            File.WriteAllText(Environment.GetEnvironmentVariable("C35_LOCK_RELEASE")!,"release");
        }
        if(command=="activate" && fault=="none" && phase=="ROUTINE_APACHE_STOPPED"){
            if(oldPids.Length==0||ApachePids().Length!=0||DbScalar("SELECT IF(IS_USED_LOCK('__LOCK__') IS NULL,0,1)")!="0")throw new InvalidOperationException("C35_OLD_WORKER_NOT_QUIESCED");
            stopped=true;
        }
        if(command=="activate" && fault=="none" && phase=="ROUTINE_DATABASE_FORWARD_INTENT"){
            if(!stopped||ApachePids().Length!=0||DbScalar("SELECT COUNT(*) FROM sokna_r186_exact.schema_migrations")!="94")throw new InvalidOperationException("C35_FORWARD_WITHOUT_QUIESCENCE");
            File.WriteAllText(Path.Combine(Environment.GetEnvironmentVariable("RUNNER_TEMP")!,"c35-quiescence-receipt.json"),JsonSerializer.Serialize(new{status="PASS_OLD_AUTHENTICATED_HTTP_WORKER_QUIESCED_BEFORE_DATABASE_FORWARD",old_apache_processes=oldPids,old_sender_active_at_stop_intent=true,old_apache_exit_before_forward=true,old_runtime_lock_released=true,ledger_before_forward=94,real_web_push=false,distribution_authorized=false},AtomicFile.JsonOptions));
        }
        if(command=="activate" && phase=="ROUTINE_"+fault)Environment.Exit(97);
    }'''.replace('__LOCK__',lock)
    q=q.replace(anchor,callback)
    a='var bridge=new ProductionLocalSlotMigrationBridge('
    assert q.count(a)==1
    q=q.replace(a,r'''int[] oldPids=Array.Empty<int>();bool stopped=false;
int[] ApachePids(){
    string expected=Path.GetFullPath(Path.Combine(root,"Infrastructure","Apache","bin","httpd.exe"));
    var found=new System.Collections.Generic.List<int>();
    foreach(var p in System.Diagnostics.Process.GetProcessesByName("httpd")){
        using(p){try{if(String.Equals(p.MainModule?.FileName,expected,StringComparison.OrdinalIgnoreCase))found.Add(p.Id);}catch(InvalidOperationException){if(!p.HasExited)throw;}}
    }
    return found.ToArray();
}
string DbScalar(string sql){
    var psi=new System.Diagnostics.ProcessStartInfo(Environment.GetEnvironmentVariable("C35_MYSQL")!){UseShellExecute=false,RedirectStandardOutput=true,RedirectStandardError=true};
    foreach(var a in new[]{"--no-defaults","--protocol=tcp","--host=127.0.0.1","--port=39745","--user=root","--batch","--skip-column-names","--execute="+sql})psi.ArgumentList.Add(a);
    using var p=System.Diagnostics.Process.Start(psi)!;
    string result=p.StandardOutput.ReadToEnd().Trim();p.StandardError.ReadToEnd();p.WaitForExit();
    if(p.ExitCode!=0)throw new InvalidOperationException("C35_WITNESS_SQL_FAILED");
    return result;
}
'''+a)
    h.write_text(q,encoding='utf-8')
    anchor="    Run $harness (@('activate')+$args)"
    assert s.count(anchor)==1
    before=r'''
    $env:C35_MYSQL=$mysql
    $env:C35_LOCK_RELEASE=Join-Path $lab 'c35-release'
    $readyFile=Join-Path $lab 'c35-locked'
    $guard=Join-Path $env:RUNNER_TEMP 'c35-lock.php'
    $blocker=Start-Process $php -ArgumentList @('-c',('"'+(Join-Path $infra 'PHP/php.ini')+'"'),('"'+$guard+'"'),"$dbPort",('"'+$root+'"'),('"'+$readyFile+'"'),('"'+$env:C35_LOCK_RELEASE+'"')) -PassThru -NoNewWindow
    for($i=0;$i-lt100 -and !(Test-Path $readyFile);$i++){if($blocker.HasExited){break};Start-Sleep -Milliseconds 100}
    Need (Test-Path $readyFile) 'C35_FIXTURE_LOCK_NOT_HELD'
    $env:C49_BLOCKER_ID=(Get-Content $readyFile -Raw).Trim()
    Need ($env:C49_BLOCKER_ID -match '^[1-9][0-9]*$') 'C49_BLOCKER_CONNECTION_INVALID'
    $runtimeToken=(Get-Content (Join-Path $root 'Data/secrets/runtime-local.token') -Raw).Trim()
    Need ($runtimeToken.Length-gt20) 'C35_RUNTIME_TOKEN_MISSING'
    $worker=Start-Job -ArgumentList $runtimeToken -ScriptBlock {
      param($token)
      $body=@{request_id='qa-c35-legacy-sender';runtime_instance_id='qa-c35-runtime';trigger_key='notifications.outbox';requested_at=[DateTimeOffset]::UtcNow.ToString('o');correlation_id='qa-c35-legacy';budget_ms=60000}
      try{$response=Invoke-RestMethod 'http://127.0.0.1:39841/internal/runtime/v1/trigger.php' -Method Post -Headers @{Authorization=('Bearer '+$token);'X-Sokna-Runtime-Contract'='1'} -ContentType 'application/json' -Body ($body|ConvertTo-Json -Compress) -TimeoutSec 90; @{status=200;worker_completed=$response.worker_completed;worker_success=$response.worker_success;code=([string]$response.worker_error_code -replace '[^a-zA-Z0-9_.-]','')}|ConvertTo-Json -Compress}catch{$status=0;if($_.Exception.Response){$status=[int]$_.Exception.Response.StatusCode};@{status=$status;worker_completed=$false;worker_success=$false;code='HTTP_OR_TRANSPORT_FAILURE'}|ConvertTo-Json -Compress}
    }
    function C35Scalar([string]$sql){
       $answer=& $mysql --no-defaults --protocol=tcp --host=127.0.0.1 "--port=$dbPort" --user=root --batch --skip-column-names "--execute=$sql"
       Need ($LASTEXITCODE-eq0) 'C35_SQL_FAILED'
       return ([string]$answer).Trim()
    }
    try{
      $active=$false
      for($i=0;$i-lt220;$i++){
        if((C35Scalar "SELECT IF(IS_USED_LOCK('__LOCK__') IS NULL,0,1)")-eq'1' -and [int](C35Scalar ("SELECT COUNT(*) FROM information_schema.INNODB_LOCK_WAITS w JOIN information_schema.INNODB_TRX r ON r.trx_id=w.requesting_trx_id JOIN information_schema.INNODB_TRX b ON b.trx_id=w.blocking_trx_id JOIN information_schema.INNODB_LOCKS l ON l.lock_id=w.requested_lock_id WHERE r.trx_mysql_thread_id=IS_USED_LOCK('__LOCK__') AND b.trx_mysql_thread_id=__BLOCKER__ AND l.lock_table LIKE '%notification_outbox%'".Replace('__BLOCKER__',$env:C49_BLOCKER_ID)))-gt0){$active=$true;break}
        if($worker.State -eq 'Completed' -or $worker.State -eq 'Failed'){break}
        Start-Sleep -Milliseconds 100
      }
      if(!$active){
        $d=@{status='FAILED_OLD_SENDER_LOCK_WITNESS';job_state=[string]$worker.State;runtime_lock=(C35Scalar "SELECT IF(IS_USED_LOCK('__LOCK__') IS NULL,0,1)");runtime_receipt_count=(C35Scalar "SELECT COUNT(*) FROM sokna_r186_exact.runtime_trigger_receipts WHERE request_id='qa-c35-legacy-sender'");runtime_receipt_state=(C35Scalar "SELECT COALESCE(MAX(state),'missing') FROM sokna_r186_exact.runtime_trigger_receipts WHERE request_id='qa-c35-legacy-sender'");actual_outbox_lock_wait=(C35Scalar ("SELECT COUNT(*) FROM information_schema.INNODB_LOCK_WAITS w JOIN information_schema.INNODB_TRX r ON r.trx_id=w.requesting_trx_id JOIN information_schema.INNODB_TRX b ON b.trx_id=w.blocking_trx_id JOIN information_schema.INNODB_LOCKS l ON l.lock_id=w.requested_lock_id WHERE r.trx_mysql_thread_id=IS_USED_LOCK('__LOCK__') AND b.trx_mysql_thread_id=__BLOCKER__ AND l.lock_table LIKE '%notification_outbox%'".Replace('__BLOCKER__',$env:C49_BLOCKER_ID)));total_db_lock_waits=(C35Scalar "SELECT COUNT(*) FROM information_schema.INNODB_LOCK_WAITS")}
        $d|ConvertTo-Json -Compress|Set-Content (Join-Path $env:RUNNER_TEMP 'c49-worker-diagnostic.json') -Encoding utf8NoBOM
      }
      Need $active 'C35_ACTUAL_HTTP_WORKER_NOT_BLOCKED'
      Run $harness (@('activate')+$args)
      Need (Test-Path (Join-Path $env:RUNNER_TEMP 'c35-quiescence-receipt.json')) 'C35_QUIESCENCE_WITNESS_MISSING'
    }finally{
      Set-Content $env:C35_LOCK_RELEASE 'release' -Encoding ascii
      if(!$blocker.WaitForExit(10000)){$blocker.Kill()}
      if(!$active){
        $null=Wait-Job $worker -Timeout 8
        $summary=Receive-Job $worker -ErrorAction SilentlyContinue
        $diag=Join-Path $env:RUNNER_TEMP 'c49-worker-diagnostic.json'
        if(Test-Path $diag){$d=Get-Content $diag -Raw|ConvertFrom-Json -AsHashtable}else{$d=@{status='FAILED_OLD_SENDER_DIAGNOSTIC'}}
        $d['final_job_state']=[string]$worker.State
        if($summary){try{$d['http_response']=$summary|ConvertFrom-Json -AsHashtable}catch{$d['http_response']='unclassified'}}
        $d|ConvertTo-Json -Depth 4 -Compress|Set-Content $diag -Encoding utf8NoBOM
      }
      Remove-Job $worker -Force -ErrorAction SilentlyContinue
    }
    # Reuse the authentic runtime endpoint after activation, with a different
    # trigger request ID. Wait for old claim lease only if still outstanding.
    $countSql="SELECT COUNT(*) FROM sokna_r186_exact.notification_inbox i JOIN sokna_r186_exact.notification_outbox o ON i.outbox_id=o.id WHERE o.event_key='qa.c35.legacy_sender'"
    if((C35Scalar $countSql)-ne'1'){
      Start-Sleep -Seconds 22
      $body=@{request_id='qa-c35-new-sender';runtime_instance_id='qa-c35-runtime';trigger_key='notifications.outbox';requested_at=[DateTimeOffset]::UtcNow.ToString('o');correlation_id='qa-c35-new';budget_ms=30000}
      $res=Invoke-RestMethod 'http://127.0.0.1:39841/internal/runtime/v1/trigger.php' -Method Post -Headers @{Authorization=('Bearer '+$runtimeToken);'X-Sokna-Runtime-Contract'='1'} -ContentType 'application/json' -Body ($body|ConvertTo-Json -Compress) -TimeoutSec 45
      Need ([bool]$res.worker_success) 'C35_TARGET_RUNTIME_SEND_FAILED'
    }
    Need ((C35Scalar $countSql)-eq'1') 'C35_NOTIFICATION_NOT_EXACTLY_ONCE'
    @{status='PASS_ONE_IN_APP_DELIVERY_ACROSS_CUTOVER';real_web_push=$false;distribution_authorized=$false}|ConvertTo-Json|Set-Content (Join-Path $env:RUNNER_TEMP 'c35-delivery-receipt.json') -Encoding utf8NoBOM
'''.replace('__LOCK__',lock)
    return s.replace(anchor,before)
