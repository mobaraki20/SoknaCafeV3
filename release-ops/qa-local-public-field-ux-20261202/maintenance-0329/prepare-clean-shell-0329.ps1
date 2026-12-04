param([Parameter(Mandatory)][string]$PriorExe,[Parameter(Mandatory)][string]$PriorIndex,[Parameter(Mandatory)][string]$FixedPairDir,[Parameter(Mandatory)][string]$RepoRoot,[Parameter(Mandatory)][string]$OutputRoot)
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
Need ((Get-ExactSha $PriorExe)-ceq'c044d95b8d248657ae18c72f939afb0f520e50ebc81987c401cbeb660089e0a9') 'PRIOR_SHELL_EXE_SHA'
Need ((Get-ExactSha $PriorIndex)-ceq'9fae9a7563eb9aa94826fe61b4e07a8c26f02b851fb9dabff673c2b90d05c29d') 'PRIOR_SHELL_INDEX_SHA'
$idx=Get-Content $PriorIndex -Raw|ConvertFrom-Json
Need ($idx.package_version-eq'1.1.28' -and $idx.windows_services.sha256-ceq(Get-ExactSha $PriorExe)) 'PRIOR_SHELL_INDEX'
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
Need ((Get-ExactSha $mp)-ceq$idx.shell_manifest_sha256 -and (Get-ExactSha $cp)-ceq$idx.component_manifest_sha256) 'PUBLISHED_SHELL_MANIFEST_DRIFT'
$m=Get-Content $mp -Raw|ConvertFrom-Json
$c=Get-Content $cp -Raw|ConvertFrom-Json
Need ($m.format-eq'sokna-windows-services-shell-v3' -and $m.package_version-eq'1.1.28' -and $c.package_version-eq'1.1.28') 'PUBLISHED_SHELL_CONTRACT'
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
$pair=Get-Content (Join-Path $FixedPairDir 'BUILD-QA.json') -Raw|ConvertFrom-Json
$pins=@{'SoknaMaintenanceSupervisor.exe'='5d19ef53ff8d75cb1af66f75b496ba40dd83dadcd59871b5e95da9eff6281bad';'SoknaMaintenanceUpdateEngine.exe'='2ca47985c0f493299cea68bad89b2b4e5ba8bd30f31d0ca1b926145baa8bd660'}
Need ($pair.version-eq'0.3.29' -and @($pair.files).Count-eq2 -and !$pair.production_authorized) 'FIXED_PAIR_RECEIPT'
foreach($f in $pair.files){
  $src=Join-Path $FixedPairDir $f.file
  Need ($pins[$f.file]-ceq$f.sha256 -and (Get-ExactSha $src)-ceq$f.sha256) 'FIXED_PAIR_DRIFT'
  $dst=Join-Path $shell ('_payload/maintenance/app/'+$f.file)
  Need (Test-Path $dst -PathType Leaf) 'EXISTING_COMPONENT_PATH_MISSING'
  Copy-Item $src $dst -Force
}
# Package version changes; the other component versions and bytes stay exact.
$version='1.1.29'
# The exact earlier candidate was blocked by the real Dashboard identity gate:
# diagnostic 47313787283 verified UI and Host ProductVersion 1.1.28 vs manifest 1.1.29.
# Keep the lifecycle guard; rebuild only the package-owned UI/Host with canonical builders.
foreach($n in @('SoknaSetupUi.exe','SoknaSetupHost.exe')){
  $p=Join-Path $shell $n
  Need (([Diagnostics.FileVersionInfo]::GetVersionInfo($p).ProductVersion)-ceq'1.1.28') 'PRIOR_SHELL_PE_IDENTITY_DRIFT'
}
Set-Content (Join-Path $RepoRoot 'packaging/windows/WINDOWS_SERVICES_VERSION.txt') $version -Encoding UTF8
& (Join-Path $RepoRoot 'packaging/windows/scripts/build-setup-ui.ps1') -RepoRoot $RepoRoot -OutputPath (Join-Path $shell 'SoknaSetupUi.exe')
& (Join-Path $RepoRoot 'packaging/windows/scripts/build-setup-host.ps1') -RepoRoot $RepoRoot -OutputPath (Join-Path $shell 'SoknaSetupHost.exe')
foreach($n in @('SoknaSetupUi.exe','SoknaSetupHost.exe')){
  $p=Join-Path $shell $n
  Need (([Diagnostics.FileVersionInfo]::GetVersionInfo($p).ProductVersion)-ceq$version) 'SHELL_PRODUCT_VERSION_MISMATCH'
  Need (([Diagnostics.FileVersionInfo]::GetVersionInfo($p).FileVersion)-ceq($version+'.0')) 'SHELL_FILE_VERSION_MISMATCH'
}
$c.package_version=$version
foreach($row in $c.components){
  if($row.component_id-in@('maintenance','maintenance-update-engine')){
    $row.version='0.3.29'
    foreach($d in @($row.dependencies)){if($d.component_id-eq'maintenance-update-engine'){$d.version='0.3.29'}}
  }
}
$c|ConvertTo-Json -Depth 20|Set-Content (Join-Path $shell 'windows-services-component-manifest-v2.json') -Encoding UTF8
Set-Content (Join-Path $shell 'WINDOWS_SERVICES_VERSION.txt') $version -Encoding UTF8
$m.package_version=$version;$m.source_git_sha=$env:GITHUB_SHA
foreach($row in $m.components){
  if($row.component_id-in@('maintenance','maintenance-update-engine')){
    $row.version='0.3.29';$row.primary_sha256=Get-ExactSha (Join-Path $shell $row.primary_path)
  }else{
    Need ((Get-ExactSha (Join-Path $shell $row.primary_path))-ceq$row.primary_sha256) 'UNCHANGED_COMPONENT_DRIFT'
  }
}
$changed=@()
foreach($row in $m.files){
  $p=Join-Path $shell $row.path
  $h=Get-ExactSha $p
  if($h-cne$before[$row.path]){$changed+=@($row.path)}
  $row.sha256=$h;$row.size=(Get-Item $p).Length
}
$expected=@('windows-services-component-manifest-v2.json','WINDOWS_SERVICES_VERSION.txt','_payload/maintenance/app/SoknaMaintenanceSupervisor.exe','_payload/maintenance/app/SoknaMaintenanceUpdateEngine.exe','SoknaSetupUi.exe','SoknaSetupHost.exe')
Need ($changed.Count-eq6 -and @($changed|Where-Object{$_-notin$expected}).Count-eq0) 'UNRELATED_SHELL_PAYLOAD_CHANGED'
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
@{status='BUILT_QA_ONLY';source_prior_installer_sha256=(Get-ExactSha $PriorExe);source_prior_index_sha256=(Get-ExactSha $PriorIndex);output_installer_sha256=(Get-ExactSha $exe);changed_payload_files=$changed;unchanged_payload_files=$before.Count-$changed.Count;fixed_pair=$pair.files;shell_pe_identity_verified=$true;ui_product_version=$version;host_product_version=$version;prior_rejected_candidate_sha256='de95849c5fa672de0ddfd1568e5d2690f0a8c8ae1929c5fb1ed8dff7f0afccfe';component_activation_tested=$false;production_authorized=$false}|ConvertTo-Json -Depth 10|Set-Content (Join-Path $OutputRoot 'CLEAN-SHELL-BUILD-QA.json') -Encoding UTF8
