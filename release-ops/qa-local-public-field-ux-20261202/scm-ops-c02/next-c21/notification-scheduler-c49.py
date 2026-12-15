"""Independent natural scheduler acceptance using exact HN3 Web and original Runtime 1.0.7.
Fresh disposable Web/DB fixture; no repeated transition or panel test and no product changes."""
import os,pathlib,sys
P=pathlib.Path
assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_OS')=='Windows' and os.getenv('SOKNA_R186_CI_ONLY')=='YES'
ref=P.cwd();temp=P(os.environ['RUNNER_TEMP']).resolve()
prep=ref/'scoped-fix/release-ops/qa-local-public-field-ux-20261202/scm-ops-c02/next-c21/notification-native-c49.py'
src=prep.read_text();anchor='from c49_native_worker_witness import attach\ns=attach(s,native)'
assert src.count(anchor)==1
exec(compile(src.replace(anchor,'# no repeated cutover witness'),str(prep),'exec'),{'__file__':str(prep),'__name__':'__main__'})
ps=temp/'native-matrix.ps1';s=ps.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
# All original archive pins checked first. Then set up exact HN3 directly,
# rather than replay the already qualified upgrade/backup/fault cases.
anchor='R301_NEW_MIGRATION_MISSING'
line=next(x for x in s.splitlines() if anchor in x)
replace(line,line+r"""
$old=Join-Path $root 'Web.release.hn3'
Expand-Archive (Join-Path $expanded 'artifacts/local/web.zip') $old
$env:SOKNA_BASE_LEDGER='97'
""")
# Exact product .htaccess implements the canonical extensionless Runtime route.
replace('LoadModule authz_host_module modules/mod_authz_host.so','LoadModule authz_host_module modules/mod_authz_host.so\nLoadModule rewrite_module modules/mod_rewrite.so')
replace('AllowOverride None','AllowOverride All')
# Preserve genuine setup/runtime/vendor gates, skip the already accepted
# maintenance transition itself. Test fresh exact target against authentic SCM.
a=s.index(" $build=Join-Path $lab 'build'")
b=s.index("\n} finally {",a)
s=s[:a]+r"""
 Need ($oldVersion -ceq [string]$targetInfo.version -and [string]$priorLedger -eq '97') 'C49_EXACT_HN3_FIXTURE'
 Need (!(Get-Service SoknaRuntime -ErrorAction SilentlyContinue)) 'C49_EXISTING_RUNTIME'
 $exe=Join-Path $env:RUNNER_TEMP 'exact-runtime/SoknaRuntimeService.exe'
 $pin='514772f637aaee832c4f1e03ce3ecbf5dabad7c0e041863ed4d5da9f95ad28ca'
 Need ((Get-FileHash $exe).Hash.ToLowerInvariant()-ceq$pin) 'C49_RUNTIME_PIN'
 $rt=Join-Path $root 'RuntimeFixture'
 New-Item -ItemType Directory -Force (Join-Path $rt 'logs')|Out-Null
 $tokenFile=Join-Path $root 'Data/secrets/runtime-local.token'
 Need (Test-Path $tokenFile) 'C49_LOCAL_TOKEN'
 $healthTokenFile=Join-Path $rt 'health.token'
 [IO.File]::WriteAllText($healthTokenFile,([guid]::NewGuid().ToString('N')+[guid]::NewGuid().ToString('N')))
 $config=Join-Path $rt 'runtime.json'
 @{ContractVersion=1;InstanceId='qa-c49-hn3-runtime';DataRoot=$rt;HealthPort=39842;RuntimeTokenFile=$healthTokenFile;LocalTokenFile=$tokenFile;LocalBaseUrl='http://127.0.0.1:39841/';SupervisePrintAgent=$false;Triggers=@(@{Key='notifications.outbox';IntervalSeconds=5},@{Key='public.projection_sync';IntervalSeconds=5})}|ConvertTo-Json -Depth 6|Set-Content $config -Encoding utf8NoBOM
 function Scalar([string]$sql){
   $v=& $mysql --no-defaults --protocol=tcp --host=127.0.0.1 "--port=$dbPort" --user=root --batch --skip-column-names "--execute=$sql"
   Need ($LASTEXITCODE-eq0) 'C49_RUNTIME_DB_QUERY'
   return ([string]$v).Trim()
 }
 $countSql="SELECT COUNT(*) FROM sokna_r186_exact.notification_inbox i JOIN sokna_r186_exact.notification_outbox o ON i.outbox_id=o.id WHERE o.event_key='qa.c35.legacy_sender'"
 Need ((Scalar $countSql)-eq'0') 'C49_EVENT_NOT_PENDING'
 Need ((Scalar "SELECT COUNT(*) FROM sokna_r186_exact.runtime_trigger_receipts WHERE runtime_instance_id='qa-c49-hn3-runtime'")-eq'0') 'C49_RUNTIME_RECEIPT_PREEXISTS'
 $created=$false
 try{
   New-Service -Name SoknaRuntime -BinaryPathName ('"'+$exe+'" --config "'+$config+'"') -StartupType Automatic|Out-Null
   $created=$true
   Start-Service SoknaRuntime
   $outbox=0;$projection=0;$projectionUnpaired=0;$projectionUnexpected=0;$count=0;$health=$null
   for($i=0;$i-lt60;$i++){
     $outbox=[int](Scalar "SELECT COUNT(*) FROM sokna_r186_exact.runtime_trigger_receipts WHERE runtime_instance_id='qa-c49-hn3-runtime' AND trigger_key='notifications.outbox' AND state='completed' AND request_id LIKE 'rt-%'")
     $projection=[int](Scalar "SELECT COUNT(*) FROM sokna_r186_exact.runtime_trigger_receipts WHERE runtime_instance_id='qa-c49-hn3-runtime' AND trigger_key='public.projection_sync' AND state='completed' AND request_id LIKE 'rt-%'")
     # An unpaired Local must not silently report successful Public transmission.
     # The exact HN3 handler returns public_not_configured on its control lane.
     $projectionUnpaired=[int](Scalar "SELECT COUNT(*) FROM sokna_r186_exact.runtime_trigger_receipts WHERE runtime_instance_id='qa-c49-hn3-runtime' AND trigger_key='public.projection_sync' AND state='failed' AND request_id LIKE 'rt-%' AND JSON_UNQUOTE(JSON_EXTRACT(result_json,'$.control.error_code'))='public_not_configured' AND JSON_EXTRACT(result_json,'$.execution.worker_completed')=true")
     $projectionUnexpected=[int](Scalar "SELECT COUNT(*) FROM sokna_r186_exact.runtime_trigger_receipts WHERE runtime_instance_id='qa-c49-hn3-runtime' AND trigger_key='public.projection_sync' AND state='failed' AND COALESCE(JSON_UNQUOTE(JSON_EXTRACT(result_json,'$.control.error_code')),'')<>'public_not_configured'")

     $count=[int](Scalar $countSql)
     try{$health=Get-Content (Join-Path $rt 'runtime-state.json') -Raw|ConvertFrom-Json}catch{}
     if($outbox-ge2 -and $projectionUnpaired-ge1 -and $projectionUnexpected-eq0 -and $count-eq1 -and $health -and $health.scheduler_last_cycle_at){break}
     Start-Sleep -Seconds 1
   }
   Need ((Get-Service SoknaRuntime).Status-eq'Running') 'C49_RUNTIME_NOT_RUNNING'
   # Sanitized observation is written even when qualification is refused.
   $diag=@{outbox_completed=$outbox;projection_completed=$projection;projection_expected_unpaired=$projectionUnpaired;projection_unexpected_failed=$projectionUnexpected;inbox_event_count=$count;actual_service_status=[string](Get-Service SoknaRuntime).Status}
   if($health){$diag['runtime_version']=$health.runtime_version;$diag['scheduler_observed']=[bool]$health.scheduler_last_cycle_at;$diag['scheduler_error']=$health.scheduler_error;$diag['trigger_health']=$health.triggers}
   $diag|ConvertTo-Json -Depth 7|Set-Content (Join-Path $env:RUNNER_TEMP 'c49-scheduler-observation.json') -Encoding utf8NoBOM
   Need ($outbox-ge2 -and $projectionUnpaired-ge1 -and $projectionUnexpected-eq0 -and $count-eq1) 'C49_NATURAL_SCHEDULER_NOT_QUALIFIED'
   Need ($health -and $health.runtime_version-eq'1.0.7' -and $health.scheduler_last_cycle_at) 'C49_SCHEDULER_HEALTH'
   @{status='PASS_EXACT_HN3_NATURAL_RUNTIME_SCHEDULER';target_version=$oldVersion;target_web_sha256=(Get-FileHash (Join-Path $expanded 'artifacts/local/web.zip')).Hash.ToLowerInvariant();runtime_sha256=$pin;runtime_version=$health.runtime_version;actual_scm_service=$true;natural_scheduler=$true;manual_trigger_count=0;outbox_completed=$outbox;projection_completed=$projection;projection_expected_unpaired=$projectionUnpaired;projection_unexpected_failed=$projectionUnexpected;paired_projection_transmission_verified=$false;inbox_event_count=$count;ledger=97;public_paired=$false;real_web_push=$false;disposable_only=$true;distribution_authorized=$false}|ConvertTo-Json -Depth 6|Set-Content (Join-Path $env:RUNNER_TEMP 'c49-scheduler-receipt.json') -Encoding utf8NoBOM
 }finally{
   if($created){Stop-Service SoknaRuntime -ErrorAction SilentlyContinue; & sc.exe delete SoknaRuntime|Out-Null}
 }
""" +s[b:]
ps.write_text(s,encoding='utf-8')
print('PASS independent fixture prepared; no maintenance acceptance repeated')
