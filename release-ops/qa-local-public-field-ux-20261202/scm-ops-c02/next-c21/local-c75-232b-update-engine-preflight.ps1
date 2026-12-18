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
$baselineIds=@(
 'sokna-local-231hh-n08-retired-history-compat-controlled-20261211',
 'sokna-local-231hn5-bound-recovery-20261218',
 'sokna-local-232a-c72'
)
$baselineResults=[System.Collections.Generic.List[object]]::new()
foreach($baselineId in $baselineIds){
 $baseline=$manifest.supported_baselines|Where-Object{$_.local.release_id-eq$baselineId}|Select-Object -First 1
 Need ($null-ne$baseline) ('BASELINE_NOT_DECLARED_'+$baselineId)
 $dataRoot=Join-Path $proof ('data-'+($baselineId -replace '[^a-zA-Z0-9]+','-'))
 $inbox=Join-Path $dataRoot 'update/inbox'
 New-Item $inbox -ItemType Directory -Force|Out-Null
 $inboxPackage=Join-Path $inbox ($packageHash+'.zip')
 Copy-Item $package $inboxPackage -Force
 Need ((HashFile $inboxPackage)-ceq$packageHash) ('INBOX_PACKAGE_HASH_'+$baselineId)
 $identity=[ordered]@{
  local=$baseline.local
  public=$null
  maintenance_supervisor_version='0.3.31'
  update_engine_version='0.3.31'
  backup_recovery_engine_version=$null
  public_maintenance_kernel_version=$null
 }
 $identityPath=Join-Path $dataRoot 'installed-release-identity.json'
 $identity|ConvertTo-Json -Depth 12|Set-Content $identityPath -Encoding utf8NoBOM
 $output=& dotnet $engineDll verify-only --package $inboxPackage --identity $identityPath --data-root $dataRoot 2>&1
 $exit=$LASTEXITCODE
 $raw=$output -join [Environment]::NewLine
 $raw|Set-Content (Join-Path $proof ('verify-only-'+($baselineId -replace '[^a-zA-Z0-9]+','-')+'.json')) -Encoding utf8NoBOM
 Need ($exit-eq0) ('VERIFY_ONLY_EXIT_'+$baselineId+'_'+$exit+'_'+$raw)
 $result=$raw|ConvertFrom-Json
 Need ($result.ok-eq$true -and $result.phase-eq'VERIFIED_READ_ONLY' -and !$result.installation_allowed -and !$result.stage_performed -and !$result.activation_performed -and !$result.database_mutation_performed) ('VERIFY_ONLY_FLAGS_'+$baselineId)
 Need ($result.receipt.operator_authorized-eq$true -and $result.receipt.signature_verified-eq$false) ('VERIFY_ONLY_INBOX_ORIGIN_'+$baselineId)
 $baselineResults.Add([ordered]@{baseline=$baselineId;phase=$result.phase;release_set_id=$result.receipt.release_set_id;sequence=$result.receipt.sequence;package_sha256=$result.receipt.package_sha256;manifest_sha256=$result.receipt.manifest_sha256;operator_inbox_origin_simulated=$true;installation_allowed=$false;stage_performed=$false})|Out-Null
}
# The two declared minimums are enforced independently by the real 0.3.31 Update Engine.
$baseline=$manifest.supported_baselines|Where-Object{$_.local.release_id-eq'sokna-local-232a-c72'}|Select-Object -First 1
$minData=Join-Path $proof 'minimum-version-negative'
$minInbox=Join-Path $minData 'update/inbox'
New-Item $minInbox -ItemType Directory -Force|Out-Null
$minPackage=Join-Path $minInbox ($packageHash+'.zip');Copy-Item $package $minPackage -Force
$minIdentity=[ordered]@{local=$baseline.local;public=$null;maintenance_supervisor_version='0.3.30';update_engine_version='0.3.31';backup_recovery_engine_version=$null;public_maintenance_kernel_version=$null}
$minIdentityPath=Join-Path $minData 'installed-release-identity.json'
$minIdentity|ConvertTo-Json -Depth 12|Set-Content $minIdentityPath -Encoding utf8NoBOM
$minOut=& dotnet $engineDll verify-only --package $minPackage --identity $minIdentityPath --data-root $minData 2>&1
$minExit=$LASTEXITCODE;$minRaw=$minOut -join [Environment]::NewLine
$minRaw|Set-Content (Join-Path $proof 'minimum-supervisor-rejection.json') -Encoding utf8NoBOM
$minResult=$minRaw|ConvertFrom-Json
Need ($minExit-eq2 -and $minResult.error -match 'Maintenance Supervisor does not meet') 'SUPERVISOR_MINIMUM_NOT_ENFORCED'
$minIdentity.maintenance_supervisor_version='0.3.31';$minIdentity.update_engine_version='0.3.30'
$minIdentity|ConvertTo-Json -Depth 12|Set-Content $minIdentityPath -Encoding utf8NoBOM
$minOut=& dotnet $engineDll verify-only --package $minPackage --identity $minIdentityPath --data-root $minData 2>&1
$minExit=$LASTEXITCODE;$minRaw=$minOut -join [Environment]::NewLine
$minRaw|Set-Content (Join-Path $proof 'minimum-update-engine-rejection.json') -Encoding utf8NoBOM
$minResult=$minRaw|ConvertFrom-Json
Need ($minExit-eq2 -and $minResult.error -match 'Update Engine does not meet') 'UPDATE_ENGINE_MINIMUM_NOT_ENFORCED'
# The exact candidate is intentionally QA_ONLY_NOT_INSTALL. Real Stage must refuse before staging or anti-rollback state.
$stageData=Join-Path $proof 'stage-refusal-232a'
$stageInbox=Join-Path $stageData 'update/inbox'
New-Item $stageInbox -ItemType Directory -Force|Out-Null
$stagePackage=Join-Path $stageInbox ($packageHash+'.zip');Copy-Item $package $stagePackage -Force
$stageIdentityPath=Join-Path $stageData 'installed-release-identity.json'
[ordered]@{local=$baseline.local;public=$null;maintenance_supervisor_version='0.3.31';update_engine_version='0.3.31';backup_recovery_engine_version=$null;public_maintenance_kernel_version=$null}|ConvertTo-Json -Depth 12|Set-Content $stageIdentityPath -Encoding utf8NoBOM
$stageOut=& dotnet $engineDll verify-stage --package $stagePackage --identity $stageIdentityPath --data-root $stageData 2>&1
$stageExit=$LASTEXITCODE;$stageRaw=$stageOut -join [Environment]::NewLine
$stageRaw|Set-Content (Join-Path $proof 'stage-refusal.json') -Encoding utf8NoBOM
$stageResult=$stageRaw|ConvertFrom-Json
Need ($stageExit-eq2 -and $stageResult.error-eq'RELEASE_SET_NOT_INSTALLABLE_STAGE_FORBIDDEN' -and !$stageResult.activation_performed -and !$stageResult.database_mutation_performed) 'QA_CANDIDATE_STAGE_GATE_NOT_ENFORCED'
$paths=[ordered]@{
 staging_root=Join-Path $stageData 'staging/release-sets'
 sequence_state=Join-Path $stageData 'update/release-sequence.json'
}
Need (!(Test-Path $paths.staging_root) -and !(Test-Path $paths.sequence_state)) 'QA_STAGE_CREATED_DURABLE_STATE'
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
Write-Output $receipt
