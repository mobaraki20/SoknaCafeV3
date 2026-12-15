param([Parameter(Mandatory)][string]$PriorExe,[Parameter(Mandatory)][string]$PriorIndex,[Parameter(Mandatory)][string]$PriorArtifactDir,[Parameter(Mandatory)][string]$OutputRoot)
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
Need ((Get-ExactSha $PriorExe)-ceq'68474463891078bb7c73130890279ab1be9bddaa492ec22e1a7d49f0ea1d9326') 'PRIOR_SHELL_EXE_SHA'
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

# Reuse only the exact previously qualified Runtime payload; do not build/install any component.
$row=@($m.components|Where-Object component_id -eq 'runtime')
Need ($row.Count-eq1 -and $row[0].primary_sha256-ceq'514772f637aaee832c4f1e03ce3ecbf5dabad7c0e041863ed4d5da9f95ad28ca') 'RUNTIME_PIN'
$rel=[string]$row[0].primary_path
Need ($rel-notmatch '(^/|\\|(^|/)\.\.(/|$)|:)') 'RUNTIME_PATH'
$src=Join-Path $original $rel
Need ((Get-ExactSha $src)-ceq$row[0].primary_sha256) 'RUNTIME_BYTES'
New-Item -ItemType Directory -Force $OutputRoot|Out-Null
Copy-Item $src (Join-Path $OutputRoot 'SoknaRuntimeService.exe')
CheckServicesAbsent
Write-Host 'PASS exact historical Runtime 1.0.7 bytes recovered; no component installation'
