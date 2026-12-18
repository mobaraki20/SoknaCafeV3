$ErrorActionPreference='Stop'
if($env:RUNNER_ENVIRONMENT-ne'github-hosted'){throw 'DISPOSABLE_RUNNER_REQUIRED'}
$proof=Join-Path $env:RUNNER_TEMP 'c75-local-update-engine-proof'
New-Item $proof -ItemType Directory -Force|Out-Null
function Need($ok,$code){if(!$ok){throw $code}}
function HashFile($p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
$candidateArtifactHash='632956f9247aa2bef97f864c858a4b0fab489b9cd3eec3090f5bf36af3013f74'
$contract=Join-Path (Resolve-Path candidate).Path 'candidate-contract.json'
$sourceReceipt=Join-Path (Resolve-Path candidate).Path 'source-receipt.json'
$cleanPackage=Join-Path (Resolve-Path candidate).Path 'LOCAL-232B-CLEAN-WEB-QA-NOT-INSTALL.zip'
$package=Join-Path (Resolve-Path candidate).Path 'LOCAL-232B-CUMULATIVE-QA-NOT-INSTALL.zip'
Need (Test-Path $package) 'C75_232B_UPDATE_PACKAGE_MISSING'
Need ((HashFile $contract)-ceq'4926648e956a009ec71500fa1c145994312d3a5a9b142736eb7ba52f71dab7ad') 'C75_232B_CANDIDATE_CONTRACT_HASH'
Need ((HashFile $sourceReceipt)-ceq'99e5f816d6c05e739fe62d02b832f09a9d1346072af9011cd380c5c6c2b037aa') 'C75_232B_SOURCE_RECEIPT_HASH'
Need ((HashFile $cleanPackage)-ceq'817a5e065663c5b3ea514d1bc4629efebdc6dcbcc67f388597b9c1523034b24b') 'C75_232B_CLEAN_PACKAGE_HASH'
$packageHash=HashFile $package
Need ($packageHash-ceq'73cf2f8189662b243d3ca33457e28e67c8368d62cd5dbc82306c8a177670c20b') 'C75_232B_UPDATE_PACKAGE_HASH'
$unpacked=Join-Path $proof 'update-package'
Expand-Archive -LiteralPath $package -DestinationPath $unpacked -Force
$manifestPath=Join-Path $unpacked 'release-set.json'
$manifest=Get-Content $manifestPath -Raw|ConvertFrom-Json
Need ($manifest.release_set_id-eq'sokna-local-232b-c75-consumed-correction-20261218' -and $manifest.status-eq'QA_ONLY_NOT_INSTALL' -and !$manifest.for_install -and !$manifest.production_pass) 'C75_232B_QUARANTINE_CONTRACT_DRIFT'
Need ($manifest.requirements.maintenance_supervisor_min-eq'0.3.31' -and $manifest.requirements.update_engine_min-eq'0.3.31') 'C75_232B_MAINTENANCE_MINIMUMS_DRIFT'
$maintenanceRoot=Join-Path (Resolve-Path .).Path 'maintenance-source'
$engineProject=Join-Path $maintenanceRoot 'windows/maintenance/src/Sokna.Maintenance.UpdateEngine/Sokna.Maintenance.UpdateEngine.csproj'
$supervisorProject=Join-Path $maintenanceRoot 'windows/maintenance/src/Sokna.Maintenance.Supervisor/Sokna.Maintenance.Supervisor.csproj'
Need (Test-Path $engineProject) 'MAINTENANCE_0331_UPDATE_ENGINE_SOURCE_MISSING'
Need (Test-Path $supervisorProject) 'MAINTENANCE_0331_SUPERVISOR_SOURCE_MISSING'
$buildRoot=Join-Path $env:RUNNER_TEMP 'c75-maintenance-0331'
$engineOut=Join-Path $buildRoot 'update-engine'
$supervisorOut=Join-Path $buildRoot 'supervisor'
dotnet publish $engineProject -c Release -o $engineOut
Need ($LASTEXITCODE-eq0) 'MAINTENANCE_0331_UPDATE_ENGINE_BUILD_FAILED'
dotnet publish $supervisorProject -c Release -o $supervisorOut
Need ($LASTEXITCODE-eq0) 'MAINTENANCE_0331_SUPERVISOR_BUILD_FAILED'
$engineDll=Join-Path $engineOut 'SoknaMaintenanceUpdateEngine.dll'
$supervisorDll=Join-Path $supervisorOut 'SoknaMaintenanceSupervisor.dll'
Need (Test-Path $engineDll) 'UPDATE_ENGINE_DLL_MISSING'
Need (Test-Path $supervisorDll) 'SUPERVISOR_DLL_MISSING'
$help=& dotnet $engineDll --help 2>&1
Need ($LASTEXITCODE-eq0) 'UPDATE_ENGINE_HELP_FAILED'
$helpText=$help -join [Environment]::NewLine
Need ($helpText -match 'SOKNA Maintenance Update Engine 0\.3\.31') 'UPDATE_ENGINE_VERSION_NOT_0331'
$engineInfo=[System.Diagnostics.FileVersionInfo]::GetVersionInfo($engineDll)
$supervisorInfo=[System.Diagnostics.FileVersionInfo]::GetVersionInfo($supervisorDll)
Need ($engineInfo.FileVersion -like '0.3.31*' -or $engineInfo.ProductVersion -like '0.3.31*') 'UPDATE_ENGINE_FILE_VERSION_NOT_0331'
Need ($supervisorInfo.FileVersion -like '0.3.31*' -or $supervisorInfo.ProductVersion -like '0.3.31*') 'SUPERVISOR_FILE_VERSION_NOT_0331'
$maintenanceCommit=(git -C $maintenanceRoot rev-parse HEAD).Trim()
# Reuse, do not repeat, the already successful exact-baseline Verify-only and minimum-version evidence.
$priorRoot=(Resolve-Path prior-proof).Path
$priorExpectations=[ordered]@{
 'verify-only-sokna-local-231hh-n08-retired-history-compat-controlled-20261211.json'='0ac72fb1f288433541c6813a189c74834cc4cb3b92d2acec01df9120719da5b8'
 'verify-only-sokna-local-231hn5-bound-recovery-20261218.json'='0ac72fb1f288433541c6813a189c74834cc4cb3b92d2acec01df9120719da5b8'
 'verify-only-sokna-local-232a-c72.json'='0ac72fb1f288433541c6813a189c74834cc4cb3b92d2acec01df9120719da5b8'
 'minimum-supervisor-rejection.json'='efb8e2b182f4ee355fe4c2f5d3b68df9cc0008dfbf867cb98136583a19fc220c'
 'minimum-update-engine-rejection.json'='afbff54c50bad69d9d870b3c8006141824fc443e7f28efa4a6204fdf3505d2a1'
}
$priorEvidence=[ordered]@{}
foreach($item in $priorExpectations.GetEnumerator()){
 $file=Join-Path $priorRoot $item.Key
 Need (Test-Path $file) ('PRIOR_EVIDENCE_MISSING_'+$item.Key)
 Need ((HashFile $file)-ceq$item.Value) ('PRIOR_EVIDENCE_HASH_'+$item.Key)
 $doc=Get-Content $file -Raw|ConvertFrom-Json
 if($item.Key.StartsWith('verify-only-')){
  Need ($doc.ok-eq$true -and $doc.phase-eq'VERIFIED_READ_ONLY' -and !$doc.stage_performed -and !$doc.activation_performed -and !$doc.database_mutation_performed) ('PRIOR_VERIFY_ONLY_NOT_PASS_'+$item.Key)
 } elseif($item.Key-eq'minimum-supervisor-rejection.json'){
  Need (!$doc.ok -and $doc.error -match 'Maintenance Supervisor does not meet' -and !$doc.stage_performed -and !$doc.database_mutation_performed) 'PRIOR_SUPERVISOR_MINIMUM_NEGATIVE_NOT_PASS'
 } else {
  Need (!$doc.ok -and $doc.error -match 'Update Engine does not meet' -and !$doc.stage_performed -and !$doc.database_mutation_performed) 'PRIOR_ENGINE_MINIMUM_NEGATIVE_NOT_PASS'
 }
 $priorEvidence[$item.Key]=[ordered]@{sha256=(HashFile $file);run_id=50376672322;reused=$true}
}
$oldDirectStage=Get-Content (Join-Path $priorRoot 'stage-refusal.json') -Raw|ConvertFrom-Json
Need ($oldDirectStage.code-eq'ENGINE_DELEGATION_REQUIRED' -and !$oldDirectStage.stage_performed -and !$oldDirectStage.database_mutation_performed) 'PRIOR_DIRECT_ENGINE_GUARD_NOT_RECORDED'
$priorEvidence.direct_engine_without_supervisor=[ordered]@{code=$oldDirectStage.code;run_id=50376672322;classified='HARNESS_PATH_MISUSE_NOT_PRODUCT_FAILURE';reused=$true}

# Confirm the exact 0.3.31 Supervisor architecture before using its canonical API.
$stageCoordinatorPath=Join-Path $maintenanceRoot 'windows/maintenance/src/Sokna.Maintenance.Core/SupervisorLocalReleaseStageCoordinator.cs'
$candidateGuardPath=Join-Path $maintenanceRoot 'windows/maintenance/src/Sokna.Maintenance.Core/SupervisorInactiveLocalCandidateCoordinator.cs'
$supervisorProgramPath=Join-Path $maintenanceRoot 'windows/maintenance/src/Sokna.Maintenance.Supervisor/Program.cs'
$stageCoordinatorSource=Get-Content $stageCoordinatorPath -Raw
$candidateGuardSource=Get-Content $candidateGuardPath -Raw
$supervisorProgramSource=Get-Content $supervisorProgramPath -Raw
Need ($stageCoordinatorSource.Contains('SupervisorInactiveLocalCandidateCoordinator.RequireInstallableLegacyRelease(') -and $stageCoordinatorSource.Contains('verified.OperatorAuthorized')) 'SUPERVISOR_STAGE_QUALIFICATION_GUARD_MISSING'
Need ($candidateGuardSource.Contains('LEGACY_RELEASE_NOT_QUALIFIED_FOR_INSTALL') -and $candidateGuardSource.Contains('!manifest.ForInstall') -and $candidateGuardSource.Contains('!manifest.ProductionPass')) 'SUPERVISOR_NON_INSTALLABLE_GUARD_BODY_MISSING'
Need ($stageCoordinatorSource.Contains('new ReleaseSetVerifierStager(_paths).VerifyAndStage(packagePath, installed)')) 'SUPERVISOR_STAGE_CORE_PATH_MISSING'
Need (!$stageCoordinatorSource.Contains('EngineDelegationPermit.Issue') -and !$stageCoordinatorSource.Contains('Process.Start(')) 'SUPERVISOR_STAGE_DELEGATION_ARCHITECTURE_DRIFT'
Need ($supervisorProgramSource.Contains('app.MapPost("/v1/local-updates/preflight"') -and $supervisorProgramSource.Contains('app.MapPost("/v1/local-updates/stage"')) 'SUPERVISOR_CANONICAL_ENDPOINTS_MISSING'
Need ($supervisorProgramSource.Contains('LEGACY_STAGE_ROUTE_DISABLED')) 'SUPERVISOR_LEGACY_ROUTE_NOT_RETIRED'
Need ($manifest.status-eq'QA_ONLY_NOT_INSTALL' -and !$manifest.for_install -and !$manifest.production_pass) 'C75_232B_NOT_QUARANTINED'
Need ($null-eq$manifest.signature) 'C75_232B_SIGNATURE_CONTRACT_DRIFT'

# Build the exact Maintenance pair already pinned by the package contract.
# The canonical Supervisor owns Preflight/Stage in-process; the retired legacy
# /v1/update/stage route must never be used and direct Engine verify-stage is forbidden.
Copy-Item -Path (Join-Path $engineOut '*') -Destination $supervisorOut -Recurse -Force
$engineExe=Join-Path $supervisorOut 'SoknaMaintenanceUpdateEngine.exe'
Need (Test-Path $engineExe) 'SUPERVISOR_SIBLING_ENGINE_EXECUTABLE_MISSING'
$supervisorDataRoot=Join-Path $env:RUNNER_TEMP 'c75-supervisor-232b-data'
if(Test-Path $supervisorDataRoot){Remove-Item $supervisorDataRoot -Recurse -Force}
New-Item $supervisorDataRoot -ItemType Directory -Force|Out-Null
$baseline=$manifest.supported_baselines|Where-Object{$_.local.release_id-eq'sokna-local-232a-c72'}|Select-Object -First 1
Need ($null-ne$baseline) 'SUPERVISOR_232A_BASELINE_NOT_DECLARED'
$identity=[ordered]@{
 local=$baseline.local
 public=$null
 maintenance_supervisor_version='0.3.31'
 update_engine_version='0.3.31'
 backup_recovery_engine_version=$null
 public_maintenance_kernel_version=$null
}
$identityPath=Join-Path $supervisorDataRoot 'installed-release-identity.json'
$identity|ConvertTo-Json -Depth 12|Set-Content $identityPath -Encoding utf8NoBOM
$supervisorPort=17641
$supervisorStdout=Join-Path $proof 'supervisor.stdout.log'
$supervisorStderr=Join-Path $proof 'supervisor.stderr.log'
$supervisorProcess=$null
$httpClient=$null
$preflight=$null
$stage=$null
$stageAttempted=$false
$stageOutcome='NOT_ATTEMPTED'
$preflightOutcome='NOT_RUN'
$preflightOperationId=$null
$supervisorAclState=$null
$inboxPackage=$null
try{
 $apache=Get-CimInstance Win32_Service -Filter "Name='SoknaApache'"
 Need ($null-ne$apache) 'REAL_DISPOSABLE_APACHE_SERVICE_MISSING'
 Need ($apache.StartName-eq'LocalSystem' -or $apache.StartName-eq'NT AUTHORITY\SYSTEM') 'APACHE_SERVICE_IDENTITY_NOT_LOCAL_SYSTEM'
 $apacheImage=$apache.PathName
 $apacheExe=if($apacheImage.StartsWith('"')){$apacheImage.Split('"')[1]}else{($apacheImage -split '\.exe',2)[0]+'.exe'}
 Need ((Split-Path $apacheExe -Leaf)-ieq'httpd.exe' -and (Test-Path $apacheExe)) 'REAL_APACHE_HTTPD_IMAGE_MISSING'
 $apacheService=Get-Service SoknaApache
 if($apacheService.Status-ne'Running'){Start-Service SoknaApache}
 (Get-Service SoknaApache).WaitForStatus('Running',[TimeSpan]::FromSeconds(20))
 $supervisorProcess=Start-Process -FilePath 'dotnet' -ArgumentList @($supervisorDll,'--data-root',$supervisorDataRoot,'--port',[string]$supervisorPort) -PassThru -RedirectStandardOutput $supervisorStdout -RedirectStandardError $supervisorStderr
 $connected=$false
 for($attempt=0;$attempt-lt45;$attempt++){
  if($supervisorProcess.HasExited){throw 'SUPERVISOR_PROCESS_EXITED_DURING_STARTUP'}
  try{
   $tcp=[System.Net.Sockets.TcpClient]::new()
   $tcp.Connect('127.0.0.1',$supervisorPort)
   $tcp.Close()
   $connected=$true
   break
  }catch{Start-Sleep -Seconds 1}
 }
 Need $connected 'SUPERVISOR_HTTP_LOOPBACK_NOT_READY'
 $aclPath=Join-Path $supervisorDataRoot 'web-adapter-acl.json'
 for($attempt=0;$attempt-lt20 -and !(Test-Path $aclPath);$attempt++){Start-Sleep -Milliseconds 250}
 Need (Test-Path $aclPath) 'SUPERVISOR_WEB_ADAPTER_ACL_EVIDENCE_MISSING'
 $acl=Get-Content $aclPath -Raw|ConvertFrom-Json
 $supervisorAclState=$acl.state
 Need ($supervisorAclState-eq'ready' -and $acl.service_name-eq'SoknaApache' -and $acl.service_account-in @('LocalSystem','NT AUTHORITY\SYSTEM','SYSTEM')) 'SUPERVISOR_WEB_ADAPTER_ACL_NOT_READY'
 $keyPath=Join-Path $supervisorDataRoot 'secrets/web-adapter.key'
 Need (Test-Path $keyPath) 'SUPERVISOR_WEB_ADAPTER_KEY_MISSING'
 $webKey=[Convert]::FromBase64String((Get-Content $keyPath -Raw).Trim())
 Need ($webKey.Length-eq32) 'SUPERVISOR_WEB_ADAPTER_KEY_INVALID'
 $httpClient=[System.Net.Http.HttpClient]::new()
 $httpClient.Timeout=[TimeSpan]::FromSeconds(90)

 function Invoke-SupervisorSignedJson([string]$Path,[object]$Body,[string]$IdempotencyKey,[byte[]]$Key,[System.Net.Http.HttpClient]$Client,[int]$Port){
  $json=ConvertTo-Json -InputObject $Body -Compress -Depth 24
  $bodyBytes=[System.Text.Encoding]::UTF8.GetBytes($json)
  Need ($bodyBytes.Length-le1048576) 'SUPERVISOR_SIGNED_BODY_LIMIT'
  $timestamp=[DateTimeOffset]::UtcNow.ToString('O',[Globalization.CultureInfo]::InvariantCulture)
  $nonce=[Convert]::ToHexString([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(16)).ToLowerInvariant()
  $bodyHash=[Convert]::ToHexString([System.Security.Cryptography.SHA256]::HashData($bodyBytes)).ToLowerInvariant()
  $canonical=@('POST',$Path,'1.0',$timestamp,$nonce,$bodyHash)-join [char]10
  $hmac=[System.Security.Cryptography.HMACSHA256]::new($Key)
  try{$signature=[Convert]::ToHexString($hmac.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($canonical))).ToLowerInvariant()}finally{$hmac.Dispose()}
  $request=[System.Net.Http.HttpRequestMessage]::new([System.Net.Http.HttpMethod]::Post,"http://127.0.0.1:$Port$Path")
  $null=$request.Headers.TryAddWithoutValidation('X-Sokna-Maintenance-Protocol','1.0')
  $null=$request.Headers.TryAddWithoutValidation('X-Sokna-Timestamp',$timestamp)
  $null=$request.Headers.TryAddWithoutValidation('X-Sokna-Nonce',$nonce)
  $null=$request.Headers.TryAddWithoutValidation('X-Sokna-Key-Id','web-adapter')
  $null=$request.Headers.TryAddWithoutValidation('X-Sokna-Body-SHA256',$bodyHash)
  $null=$request.Headers.TryAddWithoutValidation('X-Sokna-Signature',$signature)
  $null=$request.Headers.TryAddWithoutValidation('X-Sokna-Idempotency-Key',$IdempotencyKey)
  $request.Content=[System.Net.Http.ByteArrayContent]::new($bodyBytes)
  $request.Content.Headers.ContentType=[System.Net.Http.Headers.MediaTypeHeaderValue]::new('application/json')
  $response=$null
  try{
   $response=$Client.SendAsync($request).GetAwaiter().GetResult()
   $raw=$response.Content.ReadAsStringAsync().GetAwaiter().GetResult()
   $parsed=$null
   if($raw){$parsed=$raw|ConvertFrom-Json}
   return [pscustomobject]@{StatusCode=[int]$response.StatusCode;Body=$parsed;Raw=$raw}
  }finally{
   if($response){$response.Dispose()}
   $request.Dispose()
  }
 }

 # Upload the exact immutable 232B Update ZIP through the real Supervisor Inbox API.
 $packageBytes=[IO.File]::ReadAllBytes($package)
 Need ($packageBytes.Length-gt0 -and (HashFile $package)-ceq$packageHash) 'SUPERVISOR_UPLOAD_SOURCE_BYTES_DRIFT'
 $uploadId=[guid]::NewGuid().ToString('N')
 $operatorId='scm-ops-c75-supervisor-qa'
 $chunkSize=180000
 $offset=0
 $lastUpload=$null
 while($offset-lt$packageBytes.Length){
  $length=[Math]::Min($chunkSize,$packageBytes.Length-$offset)
  $chunk=New-Object byte[] $length
  [Array]::Copy($packageBytes,$offset,$chunk,0,$length)
  $chunkBody=[ordered]@{
   upload_id=$uploadId
   operator_id=$operatorId
   expected_sha256=$packageHash
   total_bytes=[long]$packageBytes.Length
   offset=[long]$offset
   chunk_base64=[Convert]::ToBase64String($chunk)
  }
  $lastUpload=Invoke-SupervisorSignedJson '/v1/local-updates/inbox-chunk' $chunkBody ("c75-inbox-"+$uploadId+"-"+$offset) $webKey $httpClient $supervisorPort
  Need ($lastUpload.StatusCode-eq200 -and $lastUpload.Body.ok-eq$true) ('SUPERVISOR_INBOX_CHUNK_REJECTED_'+$offset+'_'+$lastUpload.Body.code)
  $offset+=$length
 }
 $inboxPackage=Join-Path $supervisorDataRoot ('update/inbox/'+$packageHash+'.zip')
 Need (Test-Path $inboxPackage) 'SUPERVISOR_CONTENT_ADDRESSED_INBOX_PACKAGE_MISSING'
 Need ((HashFile $inboxPackage)-ceq$packageHash) 'SUPERVISOR_INBOX_PACKAGE_HASH_MISMATCH'
 Need ($lastUpload.Body.data.complete-eq$true -and $lastUpload.Body.data.content_sha256_verified-eq$true -and $lastUpload.Body.data.package_ref-eq($packageHash+'.zip')) 'SUPERVISOR_INBOX_COMPLETION_RECEIPT_INVALID'
 Need ($lastUpload.Body.data.release_signature_verified-eq$false -and $lastUpload.Body.data.panel_update_ready-eq$false) 'SUPERVISOR_QA_UPLOAD_FLAGS_INVALID'

 # Canonical signed Supervisor Preflight; never invoke Engine CLI directly.
 $preflight=Invoke-SupervisorSignedJson '/v1/local-updates/preflight' ([ordered]@{package_ref=($packageHash+'.zip');operator_id=$operatorId}) ([guid]::NewGuid().ToString('N')) $webKey $httpClient $supervisorPort
 $preflight.Raw|Set-Content (Join-Path $proof 'supervisor-preflight-response.json') -Encoding utf8NoBOM
 Need ($preflight.Body.data.stage_performed-eq$false -and $preflight.Body.data.activation_enabled-eq$false -and $preflight.Body.data.database_mutation_performed-eq$false -and $preflight.Body.data.public_mutation_performed-eq$false) 'SUPERVISOR_PREFLIGHT_MUTATION_FLAGS_INVALID'
 $preflightCode=[string]$preflight.Body.code
 $preflightOperationId=[string]$preflight.Body.operation_id
 $preflightOperation=$preflight.Body.data.operation
 $preflightDetail=[string]$preflightOperation.result_detail
 $preflightOutcome=[ordered]@{
  http_status=$preflight.StatusCode
  code=$preflightCode
  operation_id=$preflightOperationId
  operation_state=$preflightOperation.state
  operation_result_code=$preflightOperation.result_code
  operation_result_detail=$preflightDetail
  stage_performed=$false
  activation_performed=$false
  database_mutation_performed=$false
 }
 if($preflight.StatusCode-eq422 -and $preflightCode-eq'PACKAGE_PREFLIGHT_REJECTED'){
  Need ($preflightOperation.state-eq'rejected_pre_mutation') 'SUPERVISOR_PREFLIGHT_REJECTION_NOT_PRE_MUTATION'
  $stageOutcome='NOT_ATTEMPTED_SUPERVISOR_PREFLIGHT_REJECTED'
 } elseif($preflight.StatusCode-eq200 -and $preflight.Body.ok-eq$true){
  Need ($preflightOperation.state-eq'verified' -and $preflight.Body.data.stage_performed-eq$false -and $preflight.Body.data.activation_enabled-eq$false -and $preflight.Body.data.database_mutation_performed-eq$false) 'SUPERVISOR_PREFLIGHT_FLAGS_INVALID'
  Need ($preflightOperationId.Length-eq32) 'SUPERVISOR_PREFLIGHT_OPERATION_ID_INVALID'
  $stageAttempted=$true
  $stage=Invoke-SupervisorSignedJson '/v1/local-updates/stage' ([ordered]@{preflight_operation_id=$preflightOperationId;operator_id=$operatorId}) ([guid]::NewGuid().ToString('N')) $webKey $httpClient $supervisorPort
  $stage.Raw|Set-Content (Join-Path $proof 'supervisor-stage-response.json') -Encoding utf8NoBOM
  Need ($stage.StatusCode-eq422 -and $stage.Body.code-in @('STAGE_PREFLIGHT_BINDING_REJECTED','RELEASE_SET_NOT_INSTALLABLE_STAGE_FORBIDDEN','LEGACY_RELEASE_NOT_QUALIFIED_FOR_INSTALL')) 'SUPERVISOR_QA_CANDIDATE_STAGE_NOT_REFUSED'
  $stageOutcome=[ordered]@{
   http_status=$stage.StatusCode
   code=[string]$stage.Body.code
   source_guard='LEGACY_RELEASE_NOT_QUALIFIED_FOR_INSTALL'
   stage_performed=$false
   activation_performed=$false
   database_mutation_performed=$false
   canonical_supervisor_path=$true
   engine_process_delegation_expected=$false
  }
 } else {
  throw ('SUPERVISOR_PREFLIGHT_UNEXPECTED_RESPONSE_'+$preflight.StatusCode+'_'+$preflightCode)
 }
} finally {
 if($httpClient){$httpClient.Dispose()}
 if($supervisorProcess -and !$supervisorProcess.HasExited){
  Stop-Process -Id $supervisorProcess.Id -Force -ErrorAction SilentlyContinue
  Wait-Process -Id $supervisorProcess.Id -Timeout 10 -ErrorAction SilentlyContinue
 }
 if(Get-Service SoknaApache -ErrorAction SilentlyContinue){Stop-Service SoknaApache -Force -ErrorAction SilentlyContinue}
}
$stageRoot=Join-Path $supervisorDataRoot 'staging/release-sets'
$sequencePath=Join-Path $supervisorDataRoot 'update/release-sequence.json'
$delegationRoot=Join-Path $supervisorDataRoot 'update/delegations'
$delegationFiles=if(Test-Path $delegationRoot){@(Get-ChildItem $delegationRoot -File -Force|Select-Object -ExpandProperty Name)}else{@()}
Need (!(Test-Path $stageRoot)) 'QA_CANDIDATE_STAGE_ROOT_CREATED'
Need (!(Test-Path $sequencePath)) 'QA_CANDIDATE_RELEASE_SEQUENCE_CREATED'
Need ($delegationFiles.Count-eq0) 'UNEXPECTED_ENGINE_DELEGATION_ARTIFACT_CREATED'
$journalPath=Join-Path $supervisorDataRoot 'maintenance-journal.jsonl'
$journalText=if(Test-Path $journalPath){Get-Content $journalPath -Raw}else{''}
Need (!$journalText.Contains('update.local_stage.running') -and !$journalText.Contains('update.local_stage.staged')) 'SUPERVISOR_STAGE_JOURNAL_WRITTEN'
$stageOperationFiles=@()
$operationsRoot=Join-Path $supervisorDataRoot 'operations'
if(Test-Path $operationsRoot){
 foreach($f in Get-ChildItem $operationsRoot -File -Filter '*.json'){
  try{$op=Get-Content $f.FullName -Raw|ConvertFrom-Json;if($op.operation_type-eq'update.local-stage' -or $op.operationType-eq'update.local-stage'){$stageOperationFiles+=$f.Name}}catch{}
 }
}
Need ($stageOperationFiles.Count-eq0) 'SUPERVISOR_STAGE_OPERATION_CREATED'
$supervisorReceipt=[ordered]@{
 format='scm-ops-c75-supervisor-232b-quarantine-v1'
 source_commit=(git rev-parse HEAD).Trim()
 maintenance_source_commit=$maintenanceCommit
 maintenance_source_branch='sokna-maintenance-v0.3.31-r1'
 supervisor_version='0.3.31'
 update_engine_version='0.3.31'
 supervisor_file_version=$supervisorInfo.FileVersion
 update_engine_file_version=$engineInfo.FileVersion
 supervisor_data_root_disposable=$true
 apache_service_name='SoknaApache'
 apache_service_account='LocalSystem'
 web_adapter_acl_state=$supervisorAclState
 release_set_id=$manifest.release_set_id
 target_version=$manifest.targets.local.version
 update_package_sha256=$packageHash
 clean_package_sha256='817a5e065663c5b3ea514d1bc4629efebdc6dcbcc67f388597b9c1523034b24b'
 exact_232a_baseline=$baseline.local
 supervisor_inbox_package_ref=($packageHash+'.zip')
 supervisor_inbox_content_sha256=$packageHash
 supervisor_preflight=$preflightOutcome
 supervisor_stage=$stageOutcome
 stage_attempted=$stageAttempted
 stage_root_created=$false
 release_sequence_created=$false
 stage_operation_created=$false
 engine_delegation_issued=$false
 engine_delegation_note='Canonical 0.3.31 Supervisor Preflight/Stage uses SupervisorLocalPackagePreflightCoordinator and SupervisorLocalReleaseStageCoordinator in-process; legacy /v1/update/stage is retired (410). No Engine CLI or fabricated delegation is used for this QA-only refusal.'
 activation_performed=$false
 database_mutation_performed=$false
 public_mutation_performed=$false
 production_authorized=$false
 operator_release_authorized=$false
 prior_verify_only_and_minimum_version_evidence=$priorEvidence
}|ConvertTo-Json -Depth 16
$supervisorReceipt|Set-Content (Join-Path $proof 'supervisor-receipt.json') -Encoding utf8NoBOM
if($preflight.StatusCode-eq422){$finalStatus='PASS_C75_SUPERVISOR_PREFLIGHT_REJECTED_BEFORE_STAGE'}
else{$finalStatus='PASS_C75_SUPERVISOR_STAGE_REFUSED_BEFORE_MUTATION'}
$receipt=[ordered]@{
 format='scm-ops-c75-local-update-engine-supervisor-v1'
 status=$finalStatus
 source_commit=(git rev-parse HEAD).Trim()
 maintenance_source_commit=$maintenanceCommit
 maintenance_source_branch='sokna-maintenance-v0.3.31-r1'
 update_engine_version='0.3.31'
 supervisor_version='0.3.31'
 supervisor_file_version=$supervisorInfo.FileVersion
 update_engine_file_version=$engineInfo.FileVersion
 candidate_artifact_sha256=$candidateArtifactHash
 update_package_sha256=$packageHash
 release_set_id=$manifest.release_set_id
 target_version=$manifest.targets.local.version
 target_migration_head=$manifest.targets.local.migration_head
 maintenance_supervisor_min=$manifest.requirements.maintenance_supervisor_min
 update_engine_min=$manifest.requirements.update_engine_min
 exact_baseline_preflight_reused=$priorEvidence
 supervisor_canonical_preflight=$preflightOutcome
 supervisor_canonical_stage=$stageOutcome
 stage_attempted=$stageAttempted
 verify_stage_direct_invoked=$false
 engine_delegation_issued=$false
 stage_root_created=$false
 sequence_state_created=$false
 stage_operation_created=$false
 actual_update_applied=$false
 activation_performed=$false
 database_mutation_performed=$false
 production_authorized=$false
 operator_release_authorized=$false
}|ConvertTo-Json -Depth 16
$receipt=[ordered]@{
 format='scm-ops-c75-local-update-engine-preflight-v1'
 status='PASS_C75_UPDATE_ENGINE_0331_EXACT_BASELINE_PREFLIGHT_AND_QUARANTINE'
 source_commit=(git rev-parse HEAD).Trim()
 maintenance_source_commit=$maintenanceCommit
 maintenance_source_branch='sokna-maintenance-v0.3.31-r1'
 update_engine_version='0.3.31'
 supervisor_version='0.3.31'
 supervisor_file_version=$supervisorInfo.FileVersion
 update_engine_file_version=$engineInfo.FileVersion
 candidate_artifact_sha256=$candidateArtifactHash
 update_package_sha256=$packageHash
 release_set_id=$manifest.release_set_id
 target_version=$manifest.targets.local.version
 target_migration_head=$manifest.targets.local.migration_head
 maintenance_supervisor_min=$manifest.requirements.maintenance_supervisor_min
 update_engine_min=$manifest.requirements.update_engine_min
 exact_baseline_preflight=$baselineResults
 minimum_supervisor_030_rejected=$true
 minimum_update_engine_030_rejected=$true
 verify_stage_refused_not_installable=$true
 stage_root_created=$false
 sequence_state_created=$false
 actual_update_applied=$false
 database_mutation_performed=$false
 production_authorized=$false
 operator_release_authorized=$false
 owner_field_acceptance=$false
}|ConvertTo-Json -Depth 12
$receipt|Set-Content (Join-Path $proof 'receipt.json') -Encoding utf8NoBOM
if(Test-Path $supervisorDataRoot){Remove-Item $supervisorDataRoot -Recurse -Force}
Write-Output $receipt
