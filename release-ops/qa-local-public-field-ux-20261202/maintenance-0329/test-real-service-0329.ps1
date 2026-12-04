param([Parameter(Mandatory=$true)][string]$Installer,[Parameter(Mandatory=$true)][string]$BuildRoot,[Parameter(Mandatory=$true)][string]$Output,[Parameter(Mandatory=$true)][string]$PriorInstaller,[Parameter(Mandatory=$true)][string]$FixedPairDir)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
if($env:GITHUB_ACTIONS-ne'true' -or $env:RUNNER_OS-ne'Windows'){throw 'DISPOSABLE_GITHUB_WINDOWS_ONLY'}
if(Get-Service -Name 'SoknaMaintenanceSupervisor' -ErrorAction SilentlyContinue){throw 'REFUSE_EXISTING_SERVICE'}
$data=Join-Path ([Environment]::GetFolderPath('CommonApplicationData')) 'SOKNA'
if(Test-Path (Join-Path $data 'Maintenance/installed-release-identity.json')){throw 'REFUSE_EXISTING_INSTALLED_IDENTITY'}
function Hash([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Need([bool]$ok,[string]$label){if(-not$ok){throw ('REAL_0327_SERVICE_QA_'+$label)};Write-Host ('PASS '+$label)}
function Json([string]$p,[object]$o){New-Item -ItemType Directory -Path (Split-Path -Parent $p) -Force|Out-Null;$o|ConvertTo-Json -Depth 20|Set-Content -LiteralPath $p -Encoding UTF8}
function Install(){ $p=Start-Process -FilePath $Installer -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-') -Wait -PassThru;if($null-eq$p){throw 'INSTALL_PROCESS_FAILED'};return $p.ExitCode}
$dir=Join-Path $env:RUNNER_TEMP 'sokna-0327-native-service'
$install=Join-Path $dir 'SOKNA Windows Services'
$names=@('Maintenance/App/SoknaMaintenanceSupervisor.exe','Maintenance/App/SoknaMaintenanceUpdateEngine.exe','Maintenance/Recovery/SoknaMaintenanceRecoveryConsole.exe')
$old=@('old-0/SoknaMaintenanceSupervisor.exe','old-1/SoknaMaintenanceUpdateEngine.exe','recovery/SoknaMaintenanceRecoveryConsole.exe')
$before=@('v25-0/SoknaMaintenanceSupervisor.exe','v25-1/SoknaMaintenanceUpdateEngine.exe')
foreach($i in 0..2){
 $dest=Join-Path $install $names[$i];New-Item -ItemType Directory -Force (Split-Path -Parent $dest)|Out-Null
 Copy-Item -LiteralPath (Join-Path $BuildRoot $old[$i]) -Destination $dest -Force
}
$recoveryHash=Hash (Join-Path $install $names[2])
$binaryHashes=@((Hash (Join-Path $install $names[0])),(Hash (Join-Path $install $names[1])))
Need ($binaryHashes[0]-eq'88ba73a97e273a4f818f0200bcc32f7b8cc9df4522b554cca6b88e32e0832aae' -and
      $binaryHashes[1]-eq'd9f8295976a1a549191797303f6a6046877a96d3f1e23fe022bf3ebcfce61199') 'PUBLISHED_BASELINE_SHA'
$identity=Join-Path $data 'Maintenance/installed-release-identity.json'
Json $identity @{
 maintenance_supervisor_version='0.3.26';update_engine_version='0.3.26'
 local=@{release_id='qa-r112';version='synthetic-R112';managed_tree_sha256=('a'*64)}
 public=@{release_id='qa-r149';version='synthetic-R149';managed_tree_sha256=('b'*64)}
}
$localSentinel=Join-Path $data 'SOKNA-R125-KEEP-LOCAL-SENTINEL'
Json $localSentinel @{local='PRESERVE';public='PRESERVE';business_data_never_tested=$true}
$localHash=Hash $localSentinel
$markerRoot=Join-Path $data 'setup/maintenance-independent-pair-v1'
$id='abcdef0123456789abcdef0123456789'
$tx=Join-Path $markerRoot ('tx-'+$id)
$archive=Join-Path $tx 'before'
New-Item -ItemType Directory -Force $archive|Out-Null
Json (Join-Path $markerRoot 'active.json') @{
 format='sokna-maintenance-independent-transaction-v1';id=$id;phase='COMMITTED'
 baseline='0.3.25';target='0.3.26';database_mutated=$false;local_mutated=$false;public_mutated=$false;print_mutated=$false
}
$approved=@();$original=@()
for($i=0;$i-lt2;$i++){
 $dest=Join-Path $archive ([IO.Path]::GetFileName($names[$i]))
 Copy-Item (Join-Path $BuildRoot $before[$i]) $dest
 $approved+=@{path=$names[$i];bytes=(Get-Item (Join-Path $install $names[$i])).Length;sha256=$binaryHashes[$i]}
 $original+=@{name=$names[$i];sha256=(Hash $dest)}
}
$preimage=Join-Path $archive 'installed-release-identity.json'
Json $preimage @{
 maintenance_supervisor_version='0.3.25';update_engine_version='0.3.25'
 local=@{release_id='qa-r112';version='synthetic-R112';managed_tree_sha256=('a'*64)}
 public=@{release_id='qa-r149';version='synthetic-R149';managed_tree_sha256=('b'*64)}
}
Json (Join-Path $tx 'snapshot.json') @{
 format='sokna-maintenance-independent-snapshot-v1';identity_sha256=(Hash $preimage)
 recovery_sha256=$recoveryHash;files=$original
}
$versionInfo=[Diagnostics.FileVersionInfo]::GetVersionInfo((Join-Path $install $names[2]))
$recVer="$($versionInfo.FileMajorPart).$($versionInfo.FileMinorPart).$($versionInfo.FileBuildPart)"
Json (Join-Path $tx 'result.json') @{
 format='sokna-maintenance-independent-result-v1';status='COMMITTED'
 supervisor_version='0.3.26';engine_version='0.3.26';source_version='0.3.25';source_commit='aba774d67e9d3890aa0f69d00f214ae82b395927'
 recovery_console_version=$recVer;recovery_preserved=$true;archive_reconciled=$false
 database_mutated=$false;local_mutated=$false;public_mutated=$false;print_mutated=$false;files=$approved
}
New-Item -ItemType Directory -Force (Join-Path $data 'Maintenance/operations')|Out-Null
$oldMarkerHash=Hash (Join-Path $markerRoot 'active.json')
$oldIdentityHash=Hash $identity
$svc=$null
try {
 $exe=Join-Path $install $names[0]
 $svc=New-Service -Name SoknaMaintenanceSupervisor -BinaryPathName ('"'+$exe+'"') -StartupType Automatic
 Start-Service SoknaMaintenanceSupervisor
 . ./packaging/windows/scripts/maintenance-signed-health-v1.ps1
 Assert-MaintenanceSignedHealth -ExpectedVersion '0.3.26' -Attempts 40
 Need $true 'PINNED_0326_ACTUAL_WINDOWS_SERVICE_SIGNED_HEALTH'

 # The previous release is used only to establish the exact baseline and
 # its authentic committed receipt; previous QA is not repeated.
 Need ((Hash $PriorInstaller)-ceq'cd55273e84cba349cc59fc260a7457f720f3b2752876277ad4f404868e598dd5') 'PINNED_PRIOR_INSTALLER'
 $p=Start-Process $PriorInstaller -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-') -Wait -PassThru
 Need ($p.ExitCode-eq0) 'BASELINE_0327_ESTABLISHED_BY_REAL_INSTALLER'
 Assert-MaintenanceSignedHealth -ExpectedVersion '0.3.27' -Attempts 40
 $previous=Join-Path $data 'setup/maintenance-independent-pair-027-v1'
 $previousMarker=Join-Path $previous 'active.json'
 $previousMarkerSha=Hash $previousMarker
 $prior=Get-Content $previousMarker -Raw|ConvertFrom-Json
 Need ($prior.phase-eq'COMMITTED' -and $prior.target-eq'0.3.27') 'BASELINE_0327_RECEIPT'
 $priorResult=Join-Path $previous ('tx-'+$prior.id+'/result.json')
 $priorResultSha=Hash $priorResult
 $beforeId=Hash $identity
 $beforePair=@((Hash (Join-Path $install $names[0])),(Hash (Join-Path $install $names[1])))
 $engineFile=Join-Path $install $names[1]
 $held=[IO.File]::Open($engineFile,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
 try{Need ((Install)-ne0) '0329_LOCKED_ENGINE_REFUSAL'}finally{$held.Dispose()}
 Assert-MaintenanceSignedHealth -ExpectedVersion '0.3.27' -Attempts 40
 Need ((Hash $identity)-eq$beforeId -and (Hash (Join-Path $install $names[0]))-eq$beforePair[0] -and (Hash $engineFile)-eq$beforePair[1]) '0329_ROLLBACK_EXACT'
 Need ((Install)-eq0) 'REAL_EXE_0329_INSTALL'
 Assert-MaintenanceSignedHealth -ExpectedVersion '0.3.29' -Attempts 40
 $new=Get-Content $identity -Raw|ConvertFrom-Json
 Need ($new.maintenance_supervisor_version-eq'0.3.29' -and $new.update_engine_version-eq'0.3.29' -and $new.local.version-eq'synthetic-R112' -and $new.public.version-eq'synthetic-R149') '0329_IDENTITY_SCOPE'
 $pair=Get-Content (Join-Path $FixedPairDir 'BUILD-QA.json') -Raw|ConvertFrom-Json
 foreach($file in $pair.files){Need ((Hash (Join-Path $install ('Maintenance/App/'+$file.file)))-ceq$file.sha256) 'FROZEN_0329_INSTALLED_SHA'}
 Need ((Hash (Join-Path $install $names[2]))-eq$recoveryHash -and (Hash $localSentinel)-eq$localHash) 'RECOVERY_AND_BUSINESS_UNCHANGED'
 Need ((Hash $previousMarker)-eq$previousMarkerSha -and (Hash $priorResult)-eq$priorResultSha -and (Hash (Join-Path $markerRoot 'active.json'))-eq$oldMarkerHash) 'HISTORICAL_RECEIPTS_UNCHANGED'
 $committedPath=Join-Path $data 'setup/maintenance-independent-pair-029-v1/active.json'
 $committed=Get-Content $committedPath -Raw|ConvertFrom-Json
 Need ($committed.phase-eq'COMMITTED' -and $committed.baseline-eq'0.3.27' -and $committed.target-eq'0.3.29') '0329_COMMITTED_RECEIPT'
 $committedSha=Hash $committedPath;$newId=Hash $identity
 Need ((Install)-eq0) '0329_REPLAY'
 Assert-MaintenanceSignedHealth -ExpectedVersion '0.3.29' -Attempts 40
 Need ((Hash $committedPath)-eq$committedSha -and (Hash $identity)-eq$newId) '0329_REPLAY_UNCHANGED'
 Json $Output @{format='sokna-0329-native-windows-service-qa-v1';installer_sha256=(Hash $Installer);origin='0.3.27';target='0.3.29';real_service_activation='PASS';locked_binary_rollback='PASS';rerun_idempotent='PASS';fixed_binary_hashes=$pair.files;recovery_sha_preserved=$true;local_public_identity_preserved=$true;historical_receipts_retained=$true;production_approved=$false;physical_cafe_tested=$false}
}finally{
 try{Stop-Service SoknaMaintenanceSupervisor -ErrorAction SilentlyContinue}catch{}
 & sc.exe delete SoknaMaintenanceSupervisor|Out-Null
}
