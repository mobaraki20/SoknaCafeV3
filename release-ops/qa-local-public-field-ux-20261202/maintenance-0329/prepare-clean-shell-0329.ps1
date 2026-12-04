param([Parameter(Mandatory)][string]$PriorExe,[Parameter(Mandatory)][string]$PriorIndex,[Parameter(Mandatory)][string]$PriorArtifactDir,[Parameter(Mandatory)][string]$RepoRoot,[Parameter(Mandatory)][string]$OutputRoot)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if($env:GITHUB_ACTIONS-ne'true' -or $env:RUNNER_OS-ne'Windows'){throw 'DISPOSABLE_ONLY'}
function Get-ExactSha([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Need([bool]$b,[string]$why){if(!$b){throw $why}}
function CheckServicesAbsent {
  Need (@(Get-Service -ErrorAction Stop|Where-Object{$_.Name-in@('SoknaRuntime','SoknaPrintWorker','SoknaMaintenanceSupervisor','SoknaApache','SoknaMariaDB')}).Count-eq0) 'REFUSE_EXISTING_SERVICES'
}
CheckServicesAbsent
Need (!(Test-Path (Join-Path ([Environment]::GetFolderPath('CommonApplicationData')) 'SOKNA'))) 'REFUSE_EXISTING_DATA'
Need ((Get-ExactSha $PriorExe)-ceq'8c1c5d80cd920510c4cbe3cb99d8f328f831274d83fc282b339910cd15c554f0') 'PRIOR_SHELL_EXE_SHA'
$idx=Get-Content $PriorIndex -Raw|ConvertFrom-Json
Need ($idx.package_version-eq'1.1.29' -and $idx.distributable_sha256-ceq(Get-ExactSha $PriorExe)) 'PRIOR_SHELL_INDEX'
$lab=Join-Path $env:RUNNER_TEMP ('sokna-clean-shell-'+[Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force $lab|Out-Null
$core=Join-Path $lab 'original-core.exe'
$ctx=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'SOKNA/Installer/active-context.json'
$prior=Start-Process -FilePath $PriorExe -PassThru
try{
  $ready=$false;$child=$null
  for($i=0;$i-lt240;$i++){
    if($prior.HasExited){throw 'PRIOR_BOOTSTRAP_EXITED'}
    if(Test-Path $ctx){
      try{
        $c=Get-Content $ctx -Raw|ConvertFrom-Json
        $events=Join-Path $c.log_directory 'bootstrap-events.jsonl'
        if(Test-Path $events){
          $rows=@(Get-Content $events|ForEach-Object{$_|ConvertFrom-Json})
          $started=@($rows|Where-Object event_name -eq 'setup_bootstrap_started')
          $e=@($rows|Where-Object event_name -eq 'elevation_succeeded')
          if($started.Count-eq1 -and $started[0].data.process_id-eq$prior.Id -and $e.Count-eq1){
            $child=Get-Process -Id $e[0].data.child_process_id -ErrorAction Stop
            $path=Join-Path ([IO.Path]::GetTempPath()) ('SOKNA/Installer/'+$c.transaction_id+'/SOKNA-Windows-Services-Core.exe')
            if((Test-Path $path) -and (Get-Item $path).Length-gt100000000){
              Copy-Item $path $core
              Need ((Get-ExactSha $core)-ceq(Get-ExactSha $path)) 'CORE_CAPTURE_CHANGED'
              $ready=$true;break
            }
          }
        }
      }catch{if($_.Exception.Message-eq'CORE_CAPTURE_CHANGED'){throw}}
    }
    Start-Sleep -Milliseconds 500
  }
  Need $ready 'PRIOR_BOOTSTRAP_CORE_UNAVAILABLE'
}finally{
  # Stop only the two exact processes of the disposable original installer.
  # No UI install button has been pressed, and no service action is started.
  if(!$prior.HasExited){Stop-Process -Id $prior.Id -Force}
  if($child -and !$child.HasExited){Stop-Process -Id $child.Id -Force}
}
CheckServicesAbsent
$original=Join-Path $lab 'original-shell'
$p=Start-Process -FilePath $core -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-',('/DIR="'+$original+'"'),'/NOICONS') -Wait -PassThru
Need ($p.ExitCode-eq0) 'PRIOR_CORE_SHELL_COPY_FAILED'
CheckServicesAbsent
$mp=Join-Path $original 'payload-manifest.json'
$cp=Join-Path $original 'windows-services-component-manifest-v2.json'
Need ((Get-ExactSha $mp)-ceq$idx.shell_manifest_sha256 -and (Get-ExactSha $mp)-ceq(Get-ExactSha (Join-Path $PriorArtifactDir 'payload-manifest.json')) -and (Get-ExactSha $cp)-ceq(Get-ExactSha (Join-Path $PriorArtifactDir 'windows-services-component-manifest-v2.json'))) 'PUBLISHED_SHELL_MANIFEST_DRIFT'
$m=Get-Content $mp -Raw|ConvertFrom-Json
$c=Get-Content $cp -Raw|ConvertFrom-Json
Need ($m.format-eq'sokna-windows-services-shell-v3' -and $m.package_version-eq'1.1.29' -and $c.package_version-eq'1.1.29') 'PUBLISHED_SHELL_CONTRACT'
$shell=Join-Path $lab 'new-shell';New-Item -ItemType Directory $shell|Out-Null
$before=@{}
foreach($row in $m.files){
  $rel=[string]$row.path
  Need ($rel-notmatch '(^/|\\|(^|/)\.\.(/|$)|:)' -and !$before.ContainsKey($rel)) 'SHELL_MANIFEST_PATH_UNSAFE'
  $src=Join-Path $original $rel
  Need ((Test-Path $src -PathType Leaf) -and (Get-Item $src).Length-eq[long]$row.size -and (Get-ExactSha $src)-ceq$row.sha256) 'PUBLISHED_SHELL_FILE_DRIFT'
  Need (((Get-Item $src -Force).Attributes-band[IO.FileAttributes]::ReparsePoint)-eq0) 'SHELL_REPARSE_FILE'
  $dst=Join-Path $shell $rel;New-Item -ItemType Directory -Force (Split-Path $dst -Parent)|Out-Null
  Copy-Item $src $dst
  $before[$rel]=$row.sha256
}
# Restore the first-provision capability in the existing planner and privileged
# transaction. Never replace or repair existing Recovery bytes.
$version='1.1.29'
$planner=Join-Path $RepoRoot 'packaging/windows/setup-ui/ComponentUpdatePlanner.cs'
$dialog=Join-Path $RepoRoot 'packaging/windows/setup-ui/ComponentPlanDialog.cs'
Need ((& git -C $RepoRoot rev-parse 'HEAD:packaging/windows/setup-ui/ComponentUpdatePlanner.cs').Trim()-ceq'd93b83be8e96983e3ca185f01822a802e2b19ace') 'PLANNER_SOURCE_DRIFT'
Need ((& git -C $RepoRoot rev-parse 'HEAD:packaging/windows/setup-ui/ComponentPlanDialog.cs').Trim()-ceq'5eae2f6c167b852fb9b2ce9c5995b1badb74766b') 'DIALOG_SOURCE_DRIFT'
Copy-Item (Join-Path $PSScriptRoot 'ComponentUpdatePlanner.cs') $planner -Force
Copy-Item (Join-Path $PSScriptRoot 'ComponentPlanDialog.cs') $dialog -Force
Set-Content (Join-Path $RepoRoot 'packaging/windows/WINDOWS_SERVICES_VERSION.txt') $version -Encoding UTF8
& (Join-Path $RepoRoot 'packaging/windows/scripts/build-setup-ui.ps1') -RepoRoot $RepoRoot -OutputPath (Join-Path $shell 'SoknaSetupUi.exe')
foreach($n in @('SoknaSetupUi.exe','SoknaSetupHost.exe')){
  $p=Join-Path $shell $n
  Need (([Diagnostics.FileVersionInfo]::GetVersionInfo($p).ProductVersion)-ceq$version) 'SHELL_PRODUCT_VERSION_MISMATCH'
  Need (([Diagnostics.FileVersionInfo]::GetVersionInfo($p).FileVersion)-ceq($version+'.0')) 'SHELL_FILE_VERSION_MISMATCH'
}
function Replace-Exact([string]$s,[string]$old,[string]$new){
  Need (([regex]::Matches($s,[regex]::Escape($old))).Count-eq1) ('LIFECYCLE_SOURCE_ANCHOR_DRIFT: '+$old.Substring(0,[Math]::Min(90,$old.Length)))
  return $s.Replace($old,$new)
}
$predicate=@'
function Test-FirstRecoveryInstall($plan,[string]$shell,[string]$install,[string]$data){
  try{
    if([string]$plan.mode-ne'install'){return $false}
    $shell=[IO.Path]::GetFullPath($shell).TrimEnd('\');$install=[IO.Path]::GetFullPath($install).TrimEnd('\');$data=[IO.Path]::GetFullPath($data).TrimEnd('\')
    if(-not$shell.Equals($install,[StringComparison]::OrdinalIgnoreCase)-or-not$data.Equals((Join-Path ([Environment]::GetFolderPath('CommonApplicationData')) 'SOKNA'),[StringComparison]::OrdinalIgnoreCase)){return $false}
    $expected=@('runtime','print-agent','maintenance','maintenance-update-engine','maintenance-recovery-console')
    $rows=@($plan.components)
    if($rows.Count-ne5-or@($rows|Where-Object{[string]$_.component_id-notin$expected-or([string]$_.action).ToUpperInvariant()-ne'INSTALL'}).Count-ne0-or@($rows.component_id|Select-Object -Unique).Count-ne5){return $false}
    foreach($base in @($shell,$data)){
      for($dir=[IO.DirectoryInfo]::new($base);$null-ne$dir;$dir=$dir.Parent){
        if((Test-Path -LiteralPath $dir.FullName -ErrorAction Stop)-and((Get-Item -LiteralPath $dir.FullName -Force -ErrorAction Stop).Attributes-band[IO.FileAttributes]::ReparsePoint)){return $false}
      }
    }
    foreach($rel in @('Runtime','PrintAgent','Maintenance')){if(Test-Path -LiteralPath (Join-Path $install $rel) -ErrorAction Stop){return $false}}
    foreach($rel in @('setup\windows-services-state.json','setup\maintenance-only-component-receipt-v1.json','setup\previous-windows-services-version.txt','runtime\runtime-config.json','Maintenance')){if(Test-Path -LiteralPath (Join-Path $data $rel) -ErrorAction Stop){return $false}}
    foreach($name in @('SoknaRuntime','SoknaPrintWorker','SoknaMaintenanceSupervisor','SoknaPrintAgent6')){
      if(Test-Path -LiteralPath ('HKLM:\SYSTEM\CurrentControlSet\Services\'+$name) -ErrorAction Stop){return $false}
    }
    return $true
  }catch{return $false}
}
'@
$wrapper=Join-Path $shell 'setup-windows-components-v4.ps1'
$coreScript=Join-Path $shell 'setup-windows-components-core-v5.ps1'
$w=[IO.File]::ReadAllText($wrapper).Replace("`r`n","`n")
$k=[IO.File]::ReadAllText($coreScript).Replace("`r`n","`n")
$w=Replace-Exact $w 'Set-StrictMode -Version Latest' ("Set-StrictMode -Version Latest"+"`n"+$predicate)
$k=Replace-Exact $k 'Set-StrictMode -Version Latest' ("Set-StrictMode -Version Latest"+"`n"+$predicate)
$old=@'
    if($id-eq'maintenance-recovery-console'-and$action-ne'KEEP'){
      throw ('PRIVILEGED_PREFLIGHT_RECOVERY_LIFECYCLE_REQUIRED: '+$action)
    }
'@
$new=@'
    if($id-eq'maintenance-recovery-console'-and$action-ne'KEEP'){
      if($action-ne'INSTALL'-or-not(Test-FirstRecoveryInstall $plan $ShellRoot ([string]$plan.install_root) ([string]$plan.data_root))){
        throw ('PRIVILEGED_PREFLIGHT_RECOVERY_LIFECYCLE_REQUIRED: '+$action)
      }
      Add-Event 'recovery_initial_provision_preflight' 'completed' @{fresh_install=$true;existing_recovery_mutation=$false}
    }
'@
$w=Replace-Exact $w $old.Replace("`r`n","`n") $new.Replace("`r`n","`n")
$w=Replace-Exact $w 'recovery_console_mutation=$false' 'existing_recovery_console_mutation=$false;initial_recovery_provision=(@($rows|Where-Object{[string]$_.component_id-eq''maintenance-recovery-console''-and([string]$_.action).ToUpperInvariant()-eq''INSTALL''}).Count-eq1)' 
# Keep the separate installed Recovery lifecycle; only all-absent clean INSTALL
# plans can provision a new Recovery directory. Privileged resolved rows must agree.
$old=@'
if($recoveryMutation){throw 'Recovery Console mutation requires a dedicated recovery lifecycle; refusing to mutate Maintenance App.'}
'@
$new=@'
$firstRecoveryProvision=$false
if($recoveryMutation){
  if($recoveryMutation.Action-ne'INSTALL'-or@($script:Resolved).Count-ne5-or@($script:Resolved|Where-Object{$_.Action-ne'INSTALL'-or-not[string]::IsNullOrWhiteSpace($_.InstalledHash)}).Count-ne0-or-not(Test-FirstRecoveryInstall $plan $ShellRoot $InstallRoot $DataRoot)){
    throw 'Recovery Console mutation requires a dedicated recovery lifecycle; refusing to mutate Maintenance App.'
  }
  $firstRecoveryProvision=$true
}
'@
$k=Replace-Exact $k $old.Trim() $new.Trim()
$old=@'
 foreach($r in @($script:Resolved|Where-Object{$_.Primary})){
'@
# The qualified core implements the foreach on one physical line.
$new=@'
 if($firstRecoveryProvision){
   $CurrentComponent='maintenance-recovery-console';$CurrentPhase='Initial independent Recovery provision'
   if(-not(Test-FirstRecoveryInstall $plan $ShellRoot $InstallRoot $DataRoot)){throw 'RECOVERY_INITIAL_HOST_STATE_CHANGED'}
   $rec=@($script:Resolved|Where-Object Id -eq 'maintenance-recovery-console')[0]
   $src=Join-Path $ShellRoot '_payload\maintenance\recovery'
   $expected=Join-Path $src 'SoknaMaintenanceRecoveryConsole.exe'
   $dest=Join-Path $maintRecovery 'SoknaMaintenanceRecoveryConsole.exe'
   if(-not[IO.Path]::GetFullPath($rec.TargetPath).Equals($expected,[StringComparison]::OrdinalIgnoreCase)-or-not[IO.Path]::GetFullPath($rec.InstalledPath).Equals($dest,[StringComparison]::OrdinalIgnoreCase)){throw 'RECOVERY_INITIAL_PATH_MISMATCH'}
   if((Sha $expected)-ne$rec.TargetHash-or(VersionOf $expected)-ne$rec.TargetVersion){throw 'RECOVERY_INITIAL_PAYLOAD_IDENTITY'}
   $proof=Get-Content -LiteralPath (Join-Path $ShellRoot 'payload-manifest.json') -Raw|ConvertFrom-Json
   $manifestRows=@($proof.files|Where-Object{[string]$_.path -like '_payload/maintenance/recovery/*'})
   $actual=@(Get-ChildItem -LiteralPath $src -Recurse -Force)
   if(((Get-Item -LiteralPath $src -Force).Attributes-band[IO.FileAttributes]::ReparsePoint)-or@($actual|Where-Object{$_.Attributes-band[IO.FileAttributes]::ReparsePoint}).Count-ne0-or@($actual|Where-Object{-not$_.PSIsContainer}).Count-ne$manifestRows.Count){throw 'RECOVERY_INITIAL_PAYLOAD_TREE'}
   foreach($file in $manifestRows){
     $rel=[string]$file.path
     if($rel-notmatch '^_payload/maintenance/recovery/[^/]+$'){throw 'RECOVERY_INITIAL_UNEXPECTED_PAYLOAD_PATH'}
     $path=Join-Path $ShellRoot $rel
     if((Sha $path)-ne[string]$file.sha256-or(Get-Item -LiteralPath $path).Length-ne[long]$file.size){throw 'RECOVERY_INITIAL_PAYLOAD_TREE_HASH'}
   }
   New-Item -ItemType Directory -Path $maintRoot -ErrorAction Stop|Out-Null
   $stage=Join-Path $maintRoot ('Recovery.__initial.'+[guid]::NewGuid().ToString('N'))
   try{
     Copy-Item -LiteralPath $src -Destination $stage -Recurse -ErrorAction Stop
     if((Owned-TreeHash $stage)-ne(Owned-TreeHash $src)-or(Sha (Join-Path $stage 'SoknaMaintenanceRecoveryConsole.exe'))-ne$rec.TargetHash){throw 'RECOVERY_INITIAL_STAGING_HASH'}
     SaveSnap 'recovery-initial' $maintRecovery ''
     # Directory.Move never replaces a destination. A concurrent arrival is a
     # failure, not a request to delete or repair an existing Recovery tree.
     [IO.Directory]::Move($stage,$maintRecovery)
     $Applied.Add('recovery-initial')
     if((Sha $dest)-ne$rec.TargetHash){throw 'RECOVERY_INITIAL_READBACK_HASH'}
     Event 'recovery_initial_provision_completed' 'completed' @{action='INSTALL';after_sha256=(Sha $dest);existing_recovery_mutation=$false}
   }finally{if(Test-Path -LiteralPath $stage){Remove-Item -LiteralPath $stage -Recurse -Force}}
 }
 foreach($r in @($script:Resolved|Where-Object{$_.Primary})){
'@
$k=Replace-Exact $k $old.TrimEnd() $new.TrimEnd()
$utf8=New-Object Text.UTF8Encoding($true)
[IO.File]::WriteAllText($wrapper,$w,$utf8)
[IO.File]::WriteAllText($coreScript,$k,$utf8)
foreach($file in @($wrapper,$coreScript)){
  $tokens=$null;$errors=$null
  [void][System.Management.Automation.Language.Parser]::ParseFile($file,[ref]$tokens,[ref]$errors)
  Need (@($errors).Count-eq0) ('LIFECYCLE_PARSE_FAILED: '+$file)
}
# No change to the five component binaries or Host; all are checked again.
$pins=@{'runtime'='514772f637aaee832c4f1e03ce3ecbf5dabad7c0e041863ed4d5da9f95ad28ca';'print-agent'='48b9e78c1d4786843625d9cb1e80e2377b76d7a2c2ae92b3db48809d959bb08e';'maintenance'='5d19ef53ff8d75cb1af66f75b496ba40dd83dadcd59871b5e95da9eff6281bad';'maintenance-update-engine'='2ca47985c0f493299cea68bad89b2b4e5ba8bd30f31d0ca1b926145baa8bd660';'maintenance-recovery-console'='6d3f6af078b8b7c484d03b32c5376891216c06f9ec038b12939ae26691508f69'}
foreach($row in $m.components){Need ((Get-ExactSha (Join-Path $shell $row.primary_path))-ceq$pins[$row.component_id] -and $row.primary_sha256-ceq$pins[$row.component_id]) 'UNCHANGED_COMPONENT_DRIFT'}
$m.source_git_sha=$env:GITHUB_SHA
$changed=@()
foreach($row in $m.files){
  $p=Join-Path $shell $row.path
  $h=Get-ExactSha $p
  if($h-cne$before[$row.path]){$changed+=@($row.path)}
  $row.sha256=$h;$row.size=(Get-Item $p).Length
}
$expected=@('SoknaSetupUi.exe','setup-windows-components-v4.ps1','setup-windows-components-core-v5.ps1')
Need ($changed.Count-eq3 -and @($changed|Where-Object{$_-notin$expected}).Count-eq0) 'UNRELATED_SHELL_PAYLOAD_CHANGED'
$m|ConvertTo-Json -Depth 20|Set-Content (Join-Path $shell 'payload-manifest.json') -Encoding UTF8
# Call the existing full Windows Services builder, never republish a component.
Set-Content (Join-Path $RepoRoot 'packaging/windows/WINDOWS_SERVICES_VERSION.txt') $version -Encoding UTF8
& (Join-Path $RepoRoot 'packaging/windows/scripts/build-installer-v4.ps1') -ShellPayloadRoot $shell -RepoRoot $RepoRoot
Need ($LASTEXITCODE-eq0) 'EXISTING_BUILDER_FAILED'
$out=Join-Path $RepoRoot 'packaging/windows/installer/out-v4'
$exe=Join-Path $out "SOKNA-Windows-Services-Setup-$version.exe"
Need (Test-Path $exe -PathType Leaf) 'CLEAN_SERVICES_SETUP_MISSING'
New-Item -ItemType Directory -Force $OutputRoot|Out-Null
Copy-Item $exe $OutputRoot
Copy-Item (Join-Path $out 'INSTALLER_BUILD.json') $OutputRoot
Copy-Item (Join-Path $shell 'payload-manifest.json') $OutputRoot
Copy-Item (Join-Path $shell 'windows-services-component-manifest-v2.json') $OutputRoot
@{status='BUILT_QA_ONLY';source_prior_installer_sha256=(Get-ExactSha $PriorExe);source_prior_index_sha256=(Get-ExactSha $PriorIndex);output_installer_sha256=(Get-ExactSha $exe);changed_payload_files=$changed;unchanged_payload_files=$before.Count-$changed.Count;unchanged_component_sha256=$pins;initial_recovery_provision_contract=$true;shell_pe_identity_verified=$true;ui_product_version=$version;host_product_version=$version;prior_rejected_candidate_sha256='8c1c5d80cd920510c4cbe3cb99d8f328f831274d83fc282b339910cd15c554f0';component_activation_tested=$false;production_authorized=$false}|ConvertTo-Json -Depth 10|Set-Content (Join-Path $OutputRoot 'CLEAN-SHELL-BUILD-QA.json') -Encoding UTF8
