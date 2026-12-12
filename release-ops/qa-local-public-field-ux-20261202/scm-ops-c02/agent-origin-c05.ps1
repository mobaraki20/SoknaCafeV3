param([Parameter(Mandatory)][string]$PriorExe,[Parameter(Mandatory)][string]$PriorIndex,[Parameter(Mandatory)][string]$OutputRoot)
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
Need ((Get-ExactSha $PriorExe)-ceq'1e4aa93fd5a53036fa91085f74bceebf24fdb68a8f82b0d406256a47d3ead5f4') 'PRIOR_SHELL_EXE_SHA'
Need ((Get-ExactSha $PriorIndex)-ceq'b8283a248772fb4b037cf1ef484e5886e3ddc3cd9613d28919a4d9a33f83161e') 'PRIOR_SHELL_INDEX_SHA'
$idx=Get-Content $PriorIndex -Raw|ConvertFrom-Json
Need ($idx.package_version-eq'1.1.27' -and $idx.windows_services.sha256-ceq(Get-ExactSha $PriorExe)) 'PRIOR_SHELL_INDEX'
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
Need ($m.format-eq'sokna-windows-services-shell-v3' -and $m.package_version-eq'1.1.27' -and $c.package_version-eq'1.1.27') 'PUBLISHED_SHELL_CONTRACT'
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

# Export only the exact published print payload, not the other Windows components.
$prefix='_payload/print-worker/'
$rows=@($m.files|Where-Object{$_.path.StartsWith($prefix)})
Need ($rows.Count-gt1) 'PRINT_PAYLOAD_MISSING'
New-Item -ItemType Directory -Force $OutputRoot|Out-Null
$payload=Join-Path $OutputRoot 'payload'
New-Item -ItemType Directory -Force $payload|Out-Null
$files=@()
foreach($row in $rows){
  $rel=$row.path.Substring($prefix.Length)
  $dst=Join-Path $payload $rel
  New-Item -ItemType Directory -Force (Split-Path $dst -Parent)|Out-Null
  Copy-Item (Join-Path $shell $row.path) $dst
  Need ((Get-ExactSha $dst)-ceq$row.sha256) 'PRINT_COPY_DRIFT'
  $files+=@{path=$rel;sha256=$row.sha256;size=$row.size}
}
foreach($n in @('Service/Sokna.PrintAgent.Service.exe','Worker/Sokna.PrintAgent.Worker.exe')){
  $f=Join-Path $payload $n
  Need (Test-Path $f -PathType Leaf) 'PRINT_EXE_MISSING'
  Need (([Diagnostics.FileVersionInfo]::GetVersionInfo($f)).FileVersion-eq'6.2.11.0') 'PRINT_EXE_VERSION'
}
@{status='EXACT_PUBLISHED_BASELINE';source='c5c8076cd7eebd95297787d1c9945d95a780556f';installer_sha256=(Get-ExactSha $PriorExe);index_sha256=(Get-ExactSha $PriorIndex);version='6.2.11';files=$files;field_host_verified=$false}|ConvertTo-Json -Depth 10|Set-Content (Join-Path $OutputRoot 'origin.json') -Encoding UTF8
