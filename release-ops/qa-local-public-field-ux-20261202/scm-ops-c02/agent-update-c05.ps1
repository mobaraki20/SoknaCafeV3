param([switch]$Rollback)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Need([bool]$b,[string]$message){if(!$b){throw $message}}
function Sha([string]$p){if(!(Test-Path -LiteralPath $p -PathType Leaf)){throw 'FILE_MISSING'};(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function NoReparse([string]$p){
  $i=Get-Item -LiteralPath $p -Force
  while($null-ne$i){
    Need (($i.Attributes-band[IO.FileAttributes]::ReparsePoint)-eq0) 'REPARSE_PATH_REFUSED'
    if($i -is [IO.FileInfo]){$i=$i.Directory}else{$i=$i.Parent}
  }
}
function SafeTree([string]$p){
  NoReparse $p
  foreach($i in Get-ChildItem -LiteralPath $p -Force -Recurse){Need (($i.Attributes-band[IO.FileAttributes]::ReparsePoint)-eq0) 'REPARSE_TREE_REFUSED'}
}
function VerifiedRows([string]$root,$rows){
  $seen=@{}
  foreach($r in $rows){
    $rel=[string]$r.path
    Need ($rel-match'^(component-manifest\.json|(Service|Worker)/[a-zA-Z0-9._/-]+) -and $rel-notmatch '(^|/)\.\.?(/|$)|//' -and !$seen.ContainsKey($rel)) 'BAD_COMPONENT_PATH'
    $seen[$rel]=1
    $f=Join-Path $root $rel
    NoReparse $f
    Need ((Sha $f)-ceq$r.sha256 -and (Get-Item -LiteralPath $f).Length-eq[long]$r.size) ('COMPONENT_HASH_MISMATCH '+$rel)
  }
  Need ($seen.ContainsKey('Service/Sokna.PrintAgent.Service.exe') -and $seen.ContainsKey('Worker/Sokna.PrintAgent.Worker.exe')) 'PAIR_REQUIRED'
}
function Svc(){Get-CimInstance Win32_Service -Filter "Name='SoknaPrintWorker'"}
function StopOwned(){
  $s=Svc;Need ($null-ne$s) 'SERVICE_MISSING'
  if($s.State-ne'Stopped'){Stop-Service -Name SoknaPrintWorker -ErrorAction Stop;(Get-Service SoknaPrintWorker).WaitForStatus('Stopped',[TimeSpan]::FromSeconds(60))}
  $deadline=[DateTime]::UtcNow.AddSeconds(25)
  do{
    $ps=@(Get-CimInstance Win32_Process|Where-Object{$_.ExecutablePath -and $_.ExecutablePath.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)})
    if(!$ps.Count){return}
    Start-Sleep -Milliseconds 250
  }while([DateTime]::UtcNow-lt$deadline)
  throw 'OWNED_PROCESSES_STILL_RUNNING; NO FORCED KILL'
}
function StartVerified([string]$version){
  Start-Service SoknaPrintWorker -ErrorAction Stop
  (Get-Service SoknaPrintWorker).WaitForStatus('Running',[TimeSpan]::FromSeconds(30))
  $deadline=[DateTime]::UtcNow.AddSeconds(45)
  do{
    $s=Svc
    Need ($s.PathName-ceq$servicePath -and $s.StartName-ceq$serviceAccount -and $s.StartMode-ceq$startMode) 'SERVICE_REGISTRATION_DRIFT'
    Need ($s.State-eq'Running') 'SERVICE_STOPPED_AFTER_START'
    if(Test-Path -LiteralPath $health -PathType Leaf){
      try{
        $h=Get-Content -LiteralPath $health -Raw|ConvertFrom-Json
        if($h.agent_version-eq$version -and (Get-Item $health).LastWriteTimeUtc-gt$started -and $h.state-ne'stopped'){return}
      }catch{}
    }
    Start-Sleep -Milliseconds 500
  }while([DateTime]::UtcNow-lt$deadline)
  throw 'AGENT_HEALTH_READBACK_TIMEOUT'
}
function Owned-TreeHash([string]$root){
  if(-not(Test-Path -LiteralPath $root -PathType Container)){return ''}
  $prefix=[IO.Path]::GetFullPath($root).TrimEnd('\')+'\'
  $rows=@(Get-ChildItem -LiteralPath $root -File -Recurse|Sort-Object FullName|ForEach-Object{
    $relative=$_.FullName.Substring($prefix.Length).Replace('\','/')
    $hash=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    ($relative+'='+$hash)
  })
  $sha=[Security.Cryptography.SHA256]::Create()
  try{return ([BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes(($rows -join [char]10))))).Replace('-','').ToLowerInvariant()}
  finally{$sha.Dispose()}
}
function Copy-PrintTreeInPlace([string]$src,[string]$dst){
  if(-not(Test-Path -LiteralPath $src -PathType Container)){throw 'PRINT_AGENT_PAYLOAD_MISSING'}
  New-Item -ItemType Directory -Path $dst -Force|Out-Null
  $probe=Join-Path $dst ('.sokna-write-probe-'+[guid]::NewGuid().ToString('N'))
  try{[IO.File]::WriteAllText($probe,'probe')}catch{throw ('PRINT_AGENT_DIRECTORY_ACCESS_DENIED: '+$_.Exception.Message)}
  finally{if(Test-Path -LiteralPath $probe){Remove-Item -LiteralPath $probe -Force}}
  $prefix=[IO.Path]::GetFullPath($src).TrimEnd('\')+'\'
  $items=@(Get-ChildItem -LiteralPath $src -File -Recurse)
  foreach($file in $items){
    $rel=$file.FullName.Substring($prefix.Length);$dest=Join-Path $dst $rel
    if(Test-Path -LiteralPath $dest -PathType Leaf){
      try{$f=[IO.File]::Open($dest,[IO.FileMode]::Open,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None);$f.Dispose()}
      catch{throw ('PRINT_AGENT_LOCK_OR_FILE_ACL: '+$rel+' / '+$_.Exception.Message)}
    }
  }
  foreach($file in $items){
    $rel=$file.FullName.Substring($prefix.Length);$dest=Join-Path $dst $rel
    New-Item -ItemType Directory -Path (Split-Path $dest -Parent) -Force|Out-Null
    Copy-Item -LiteralPath $file.FullName -Destination $dest -Force -ErrorAction Stop
    if((Sha $dest)-ne(Sha $file.FullName)){throw ('PRINT_AGENT_COPY_HASH_MISMATCH: '+$rel)}
  }
}
function Restore-PrintTree([string]$backup,[string]$dst,[bool]$existed,[string]$expected){
  if(-not$existed){
    if(Test-Path -LiteralPath $dst){Remove-Item -LiteralPath $dst -Recurse -Force}
    return
  }
  if((Owned-TreeHash $dst)-eq$expected){return}
  Copy-PrintTreeInPlace $backup $dst
  $prefix=[IO.Path]::GetFullPath($dst).TrimEnd('\')+'\'
  foreach($file in @(Get-ChildItem -LiteralPath $dst -File -Recurse)){
    $relative=$file.FullName.Substring($prefix.Length)
    if(-not(Test-Path -LiteralPath (Join-Path $backup $relative) -PathType Leaf)){Remove-Item -LiteralPath $file.FullName -Force}
  }
  if((Owned-TreeHash $dst)-ne$expected){throw 'PRINT_AGENT_ROLLBACK_EXACT_HASH_MISMATCH'}
}

$admin=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
Need ($admin.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) 'RUN_AS_ADMINISTRATOR'
$lock=[Threading.Mutex]::new($false,'Global\SoknaPrintAgentIndependentUpdate')
$held=$false
try{
  try{$held=$lock.WaitOne(0)}catch [Threading.AbandonedMutexException]{$held=$true}
  Need $held 'UPDATE_ALREADY_RUNNING'
  $s=Svc;Need ($null-ne$s) 'EXISTING_SOKNA_PRINT_WORKER_REQUIRED'
  $servicePath=[string]$s.PathName;$serviceAccount=[string]$s.StartName;$startMode=[string]$s.StartMode
  Need ($servicePath-match'^"([^"]+\\Sokna\.PrintAgent\.Service\.exe)"$' -or $servicePath-match'^([A-Za-z]:\\[^"]+\\Sokna\.PrintAgent\.Service\.exe)$') 'UNRECOGNIZED_SERVICE_PATH'
  $exe=[IO.Path]::GetFullPath($Matches[1]);$root=Split-Path (Split-Path $exe -Parent) -Parent
  Need ((Split-Path $root -Leaf)-ieq'PrintAgent' -and (Split-Path (Split-Path $exe -Parent) -Leaf)-ieq'Service') 'PRINT_ROOT_OWNERSHIP'
  Need ($serviceAccount-in@('LocalSystem','NT AUTHORITY\SYSTEM') -and $startMode-ne'Disabled') 'UNSUPPORTED_SERVICE_ACCOUNT_OR_STATE'
  SafeTree $root
  # AgentPaths resolves registry/default root. Fail closed if service environment overrides it.
  $svreg=Get-ItemProperty -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Services\SoknaPrintWorker'
  if($svreg.PSObject.Properties.Name-contains'Environment'){Need (!(@($svreg.Environment)-match'^SOKNA_PRINT_(WORKER|AGENT)_DATA_ROOT=')) 'SERVICE_ENV_DATA_ROOT_UNSUPPORTED'}
  foreach($n in @('SOKNA_PRINT_WORKER_DATA_ROOT','SOKNA_PRINT_AGENT_DATA_ROOT')){Need ([string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($n,'Machine'))) 'MACHINE_ENV_DATA_ROOT_UNSUPPORTED'}
  $data=$null
  foreach($key in @('HKLM:\SOFTWARE\Sokna\Local\PrintWorker','HKLM:\SOFTWARE\Sokna\PrintAgent')){
    if(Test-Path $key){$v=Get-ItemProperty $key;if($v.PSObject.Properties.Name-contains'DataRoot' -and ![string]::IsNullOrWhiteSpace([string]$v.DataRoot)){$data=[IO.Path]::GetFullPath([Environment]::ExpandEnvironmentVariables([string]$v.DataRoot));break}}
  }
  if(!$data){$data=Join-Path ([Environment]::GetFolderPath('CommonApplicationData')) 'SOKNA\print-worker'}
  NoReparse $data
  Need (!$data.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase) -and $data-ine$root) 'DATA_INSIDE_BINARY_ROOT'
  $health=Join-Path $data 'health.json'
  $origin=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'origin.json') -Raw|ConvertFrom-Json
  $manifest=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'component-manifest.json') -Raw|ConvertFrom-Json
  Need ($origin.version-eq'6.2.11' -and $origin.status-eq'EXACT_PUBLISHED_BASELINE' -and $manifest.version-eq'6.2.13' -and $manifest.format-eq'sokna-print-agent-component-v1') 'UNSUPPORTED_CONTRACT'
  $payload=Join-Path $PSScriptRoot 'payload';SafeTree $payload
  VerifiedRows $payload $manifest.files
  Need ((Sha (Join-Path $payload 'component-manifest.json'))-ceq(Sha (Join-Path $PSScriptRoot 'component-manifest.json'))) 'COMPONENT_MANIFEST_DRIFT'
  $actual=@(Get-ChildItem $payload -Recurse -File)
  Need ($actual.Count-eq(@($manifest.files).Count+1)) 'UNMANIFESTED_PAYLOAD'
  $backup=$root+'.scm-ops-6213-backup'
  $journal=$backup+'.json'
  if($Rollback){
    Need ((Test-Path $backup -PathType Container) -and (Test-Path $journal -PathType Leaf)) 'BACKUP_REQUIRED'
    NoReparse $journal;SafeTree $backup
    $j=Get-Content $journal -Raw|ConvertFrom-Json
    Need ($j.root-ceq$root -and $j.service_path-ceq$servicePath -and $j.status-in@('prepared','committed','recovery_required')) 'BACKUP_IDENTITY_MISMATCH'
    VerifiedRows $backup $origin.files
    Need ((Owned-TreeHash $backup)-ceq$j.before_hash) 'BACKUP_HASH_MISMATCH'
    StopOwned
    Restore-PrintTree $backup $root $true $j.before_hash
    VerifiedRows $root $origin.files
    if($j.was_running){$started=[DateTime]::UtcNow;StartVerified '6.2.11'}
    $j.status='rolled_back';$j|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $journal -Encoding UTF8
    Write-Host 'PASS controlled binary rollback; live queue/config not restored or overwritten'
    return
  }
  Need (!(Test-Path $backup) -and !(Test-Path $journal)) 'EXISTING_BACKUP_REQUIRES_REVIEW'
  VerifiedRows $root $origin.files
  # Never overwrite non-origin files. Unknown extra files are preserved if not touched.
  $oldPaths=@($origin.files|ForEach-Object{$_.path})
  foreach($r in $manifest.files){if($r.path-notin$oldPaths){Need (!(Test-Path (Join-Path $root $r.path))) 'UNKNOWN_TARGET_FILE'}}
  Need ($s.State-in@('Running','Stopped')) 'SERVICE_TRANSITION_BUSY'
  $wasRunning=$s.State-eq'Running'
  StopOwned
  $before=Owned-TreeHash $root
  try{
    Copy-Item -LiteralPath $root -Destination $backup -Recurse -ErrorAction Stop
    SafeTree $backup
    Need ((Owned-TreeHash $backup)-ceq$before) 'BACKUP_READBACK_FAILED'
    $j=[ordered]@{status='prepared';root=$root;service_path=$servicePath;before_hash=$before;was_running=$wasRunning;source_version='6.2.11';target_version='6.2.13';utc=[DateTime]::UtcNow.ToString('o')}
    $j|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $journal -Encoding UTF8
    Copy-PrintTreeInPlace $payload $root
    VerifiedRows $root $manifest.files
    Need ((Sha (Join-Path $root 'component-manifest.json'))-ceq(Sha (Join-Path $PSScriptRoot 'component-manifest.json'))) 'INSTALLED_MANIFEST_DRIFT'
    if($wasRunning){$started=[DateTime]::UtcNow;StartVerified '6.2.13'}
    $j.status='committed';$j|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $journal -Encoding UTF8
    Write-Host 'PASS independent Print Agent 6.2.13 binary update; no Local/Public/other services or data replacement'
  }catch{
    $originalError=$_.Exception.Message
    try{
      StopOwned
      if(Test-Path $journal -PathType Leaf){
        Need ((Owned-TreeHash $backup)-ceq$before) 'BACKUP_CORRUPTED'
        Restore-PrintTree $backup $root $true $before
        VerifiedRows $root $origin.files
        if($wasRunning){$started=[DateTime]::UtcNow;StartVerified '6.2.11'}
        $j.status='rolled_back';$j|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $journal -Encoding UTF8
      }else{
        Need ((Owned-TreeHash $root)-ceq$before) 'PREPARE_FAILED_ROOT_CHANGED'
        if($wasRunning){$started=[DateTime]::UtcNow;StartVerified '6.2.11'}
      }
    }catch{throw ('RECOVERY_REQUIRED; preserve backup and live queue; '+$_.Exception.Message)}
    throw ('UPDATE_FAILED_ROLLED_BACK; '+$originalError)
  }
}finally{if($held){$lock.ReleaseMutex()};$lock.Dispose()}
 -and $rel-notmatch '(^|/)\.\.?(/|$)|//' -and !$seen.ContainsKey($rel)) 'BAD_COMPONENT_PATH'
    $seen[$rel]=1
    $f=Join-Path $root $rel
    NoReparse $f
    Need ((Sha $f)-ceq$r.sha256 -and (Get-Item -LiteralPath $f).Length-eq[long]$r.size) ('COMPONENT_HASH_MISMATCH '+$rel)
  }
  Need ($seen.ContainsKey('Service/Sokna.PrintAgent.Service.exe') -and $seen.ContainsKey('Worker/Sokna.PrintAgent.Worker.exe')) 'PAIR_REQUIRED'
}
function Svc(){Get-CimInstance Win32_Service -Filter "Name='SoknaPrintWorker'"}
function StopOwned(){
  $s=Svc;Need ($null-ne$s) 'SERVICE_MISSING'
  if($s.State-ne'Stopped'){Stop-Service -Name SoknaPrintWorker -ErrorAction Stop;(Get-Service SoknaPrintWorker).WaitForStatus('Stopped',[TimeSpan]::FromSeconds(60))}
  $deadline=[DateTime]::UtcNow.AddSeconds(25)
  do{
    $ps=@(Get-CimInstance Win32_Process|Where-Object{$_.ExecutablePath -and $_.ExecutablePath.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)})
    if(!$ps.Count){return}
    Start-Sleep -Milliseconds 250
  }while([DateTime]::UtcNow-lt$deadline)
  throw 'OWNED_PROCESSES_STILL_RUNNING; NO FORCED KILL'
}
function StartVerified([string]$version){
  Start-Service SoknaPrintWorker -ErrorAction Stop
  (Get-Service SoknaPrintWorker).WaitForStatus('Running',[TimeSpan]::FromSeconds(30))
  $deadline=[DateTime]::UtcNow.AddSeconds(45)
  do{
    $s=Svc
    Need ($s.PathName-ceq$servicePath -and $s.StartName-ceq$serviceAccount -and $s.StartMode-ceq$startMode) 'SERVICE_REGISTRATION_DRIFT'
    Need ($s.State-eq'Running') 'SERVICE_STOPPED_AFTER_START'
    if(Test-Path -LiteralPath $health -PathType Leaf){
      try{
        $h=Get-Content -LiteralPath $health -Raw|ConvertFrom-Json
        if($h.agent_version-eq$version -and (Get-Item $health).LastWriteTimeUtc-gt$started -and $h.state-ne'stopped'){return}
      }catch{}
    }
    Start-Sleep -Milliseconds 500
  }while([DateTime]::UtcNow-lt$deadline)
  throw 'AGENT_HEALTH_READBACK_TIMEOUT'
}
function Owned-TreeHash([string]$root){
  if(-not(Test-Path -LiteralPath $root -PathType Container)){return ''}
  $prefix=[IO.Path]::GetFullPath($root).TrimEnd('\')+'\'
  $rows=@(Get-ChildItem -LiteralPath $root -File -Recurse|Sort-Object FullName|ForEach-Object{
    $relative=$_.FullName.Substring($prefix.Length).Replace('\','/')
    $hash=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    ($relative+'='+$hash)
  })
  $sha=[Security.Cryptography.SHA256]::Create()
  try{return ([BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes(($rows -join [char]10))))).Replace('-','').ToLowerInvariant()}
  finally{$sha.Dispose()}
}
function Copy-PrintTreeInPlace([string]$src,[string]$dst){
  if(-not(Test-Path -LiteralPath $src -PathType Container)){throw 'PRINT_AGENT_PAYLOAD_MISSING'}
  New-Item -ItemType Directory -Path $dst -Force|Out-Null
  $probe=Join-Path $dst ('.sokna-write-probe-'+[guid]::NewGuid().ToString('N'))
  try{[IO.File]::WriteAllText($probe,'probe')}catch{throw ('PRINT_AGENT_DIRECTORY_ACCESS_DENIED: '+$_.Exception.Message)}
  finally{if(Test-Path -LiteralPath $probe){Remove-Item -LiteralPath $probe -Force}}
  $prefix=[IO.Path]::GetFullPath($src).TrimEnd('\')+'\'
  $items=@(Get-ChildItem -LiteralPath $src -File -Recurse)
  foreach($file in $items){
    $rel=$file.FullName.Substring($prefix.Length);$dest=Join-Path $dst $rel
    if(Test-Path -LiteralPath $dest -PathType Leaf){
      try{$f=[IO.File]::Open($dest,[IO.FileMode]::Open,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None);$f.Dispose()}
      catch{throw ('PRINT_AGENT_LOCK_OR_FILE_ACL: '+$rel+' / '+$_.Exception.Message)}
    }
  }
  foreach($file in $items){
    $rel=$file.FullName.Substring($prefix.Length);$dest=Join-Path $dst $rel
    New-Item -ItemType Directory -Path (Split-Path $dest -Parent) -Force|Out-Null
    Copy-Item -LiteralPath $file.FullName -Destination $dest -Force -ErrorAction Stop
    if((Sha $dest)-ne(Sha $file.FullName)){throw ('PRINT_AGENT_COPY_HASH_MISMATCH: '+$rel)}
  }
}
function Restore-PrintTree([string]$backup,[string]$dst,[bool]$existed,[string]$expected){
  if(-not$existed){
    if(Test-Path -LiteralPath $dst){Remove-Item -LiteralPath $dst -Recurse -Force}
    return
  }
  if((Owned-TreeHash $dst)-eq$expected){return}
  Copy-PrintTreeInPlace $backup $dst
  $prefix=[IO.Path]::GetFullPath($dst).TrimEnd('\')+'\'
  foreach($file in @(Get-ChildItem -LiteralPath $dst -File -Recurse)){
    $relative=$file.FullName.Substring($prefix.Length)
    if(-not(Test-Path -LiteralPath (Join-Path $backup $relative) -PathType Leaf)){Remove-Item -LiteralPath $file.FullName -Force}
  }
  if((Owned-TreeHash $dst)-ne$expected){throw 'PRINT_AGENT_ROLLBACK_EXACT_HASH_MISMATCH'}
}

$admin=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
Need ($admin.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) 'RUN_AS_ADMINISTRATOR'
$lock=[Threading.Mutex]::new($false,'Global\SoknaPrintAgentIndependentUpdate')
$held=$false
try{
  try{$held=$lock.WaitOne(0)}catch [Threading.AbandonedMutexException]{$held=$true}
  Need $held 'UPDATE_ALREADY_RUNNING'
  $s=Svc;Need ($null-ne$s) 'EXISTING_SOKNA_PRINT_WORKER_REQUIRED'
  $servicePath=[string]$s.PathName;$serviceAccount=[string]$s.StartName;$startMode=[string]$s.StartMode
  Need ($servicePath-match'^"([^"]+\\Sokna\.PrintAgent\.Service\.exe)"$' -or $servicePath-match'^([A-Za-z]:\\[^"]+\\Sokna\.PrintAgent\.Service\.exe)$') 'UNRECOGNIZED_SERVICE_PATH'
  $exe=[IO.Path]::GetFullPath($Matches[1]);$root=Split-Path (Split-Path $exe -Parent) -Parent
  Need ((Split-Path $root -Leaf)-ieq'PrintAgent' -and (Split-Path (Split-Path $exe -Parent) -Leaf)-ieq'Service') 'PRINT_ROOT_OWNERSHIP'
  Need ($serviceAccount-in@('LocalSystem','NT AUTHORITY\SYSTEM') -and $startMode-ne'Disabled') 'UNSUPPORTED_SERVICE_ACCOUNT_OR_STATE'
  SafeTree $root
  # AgentPaths resolves registry/default root. Fail closed if service environment overrides it.
  $svreg=Get-ItemProperty -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Services\SoknaPrintWorker'
  if($svreg.PSObject.Properties.Name-contains'Environment'){Need (!(@($svreg.Environment)-match'^SOKNA_PRINT_(WORKER|AGENT)_DATA_ROOT=')) 'SERVICE_ENV_DATA_ROOT_UNSUPPORTED'}
  foreach($n in @('SOKNA_PRINT_WORKER_DATA_ROOT','SOKNA_PRINT_AGENT_DATA_ROOT')){Need ([string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($n,'Machine'))) 'MACHINE_ENV_DATA_ROOT_UNSUPPORTED'}
  $data=$null
  foreach($key in @('HKLM:\SOFTWARE\Sokna\Local\PrintWorker','HKLM:\SOFTWARE\Sokna\PrintAgent')){
    if(Test-Path $key){$v=Get-ItemProperty $key;if($v.PSObject.Properties.Name-contains'DataRoot' -and ![string]::IsNullOrWhiteSpace([string]$v.DataRoot)){$data=[IO.Path]::GetFullPath([Environment]::ExpandEnvironmentVariables([string]$v.DataRoot));break}}
  }
  if(!$data){$data=Join-Path ([Environment]::GetFolderPath('CommonApplicationData')) 'SOKNA\print-worker'}
  NoReparse $data
  Need (!$data.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase) -and $data-ine$root) 'DATA_INSIDE_BINARY_ROOT'
  $health=Join-Path $data 'health.json'
  $origin=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'origin.json') -Raw|ConvertFrom-Json
  $manifest=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'component-manifest.json') -Raw|ConvertFrom-Json
  Need ($origin.version-eq'6.2.11' -and $origin.status-eq'EXACT_PUBLISHED_BASELINE' -and $manifest.version-eq'6.2.13' -and $manifest.format-eq'sokna-print-agent-component-v1') 'UNSUPPORTED_CONTRACT'
  $payload=Join-Path $PSScriptRoot 'payload';SafeTree $payload
  VerifiedRows $payload $manifest.files
  $actual=@(Get-ChildItem $payload -Recurse -File)
  Need ($actual.Count-eq@($manifest.files).Count) 'UNMANIFESTED_PAYLOAD'
  $backup=$root+'.scm-ops-6213-backup'
  $journal=$backup+'.json'
  if($Rollback){
    Need ((Test-Path $backup -PathType Container) -and (Test-Path $journal -PathType Leaf)) 'BACKUP_REQUIRED'
    NoReparse $journal;SafeTree $backup
    $j=Get-Content $journal -Raw|ConvertFrom-Json
    Need ($j.root-ceq$root -and $j.service_path-ceq$servicePath -and $j.status-in@('prepared','committed','recovery_required')) 'BACKUP_IDENTITY_MISMATCH'
    VerifiedRows $backup $origin.files
    Need ((Owned-TreeHash $backup)-ceq$j.before_hash) 'BACKUP_HASH_MISMATCH'
    StopOwned
    Restore-PrintTree $backup $root $true $j.before_hash
    VerifiedRows $root $origin.files
    if($j.was_running){$started=[DateTime]::UtcNow;StartVerified '6.2.11'}
    $j.status='rolled_back';$j|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $journal -Encoding UTF8
    Write-Host 'PASS controlled binary rollback; live queue/config not restored or overwritten'
    return
  }
  Need (!(Test-Path $backup) -and !(Test-Path $journal)) 'EXISTING_BACKUP_REQUIRES_REVIEW'
  VerifiedRows $root $origin.files
  # Never overwrite non-origin files. Unknown extra files are preserved if not touched.
  $oldPaths=@($origin.files|ForEach-Object{$_.path})
  foreach($r in $manifest.files){if($r.path-notin$oldPaths){Need (!(Test-Path (Join-Path $root $r.path))) 'UNKNOWN_TARGET_FILE'}}
  Need ($s.State-in@('Running','Stopped')) 'SERVICE_TRANSITION_BUSY'
  $wasRunning=$s.State-eq'Running'
  StopOwned
  $before=Owned-TreeHash $root
  try{
    Copy-Item -LiteralPath $root -Destination $backup -Recurse -ErrorAction Stop
    SafeTree $backup
    Need ((Owned-TreeHash $backup)-ceq$before) 'BACKUP_READBACK_FAILED'
    $j=[ordered]@{status='prepared';root=$root;service_path=$servicePath;before_hash=$before;was_running=$wasRunning;source_version='6.2.11';target_version='6.2.13';utc=[DateTime]::UtcNow.ToString('o')}
    $j|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $journal -Encoding UTF8
    Copy-PrintTreeInPlace $payload $root
    VerifiedRows $root $manifest.files
    if($wasRunning){$started=[DateTime]::UtcNow;StartVerified '6.2.13'}
    $j.status='committed';$j|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $journal -Encoding UTF8
    Write-Host 'PASS independent Print Agent 6.2.13 binary update; no Local/Public/other services or data replacement'
  }catch{
    $originalError=$_.Exception.Message
    try{
      StopOwned
      if(Test-Path $journal -PathType Leaf){
        Need ((Owned-TreeHash $backup)-ceq$before) 'BACKUP_CORRUPTED'
        Restore-PrintTree $backup $root $true $before
        VerifiedRows $root $origin.files
        if($wasRunning){$started=[DateTime]::UtcNow;StartVerified '6.2.11'}
        $j.status='rolled_back';$j|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $journal -Encoding UTF8
      }else{
        Need ((Owned-TreeHash $root)-ceq$before) 'PREPARE_FAILED_ROOT_CHANGED'
        if($wasRunning){$started=[DateTime]::UtcNow;StartVerified '6.2.11'}
      }
    }catch{throw ('RECOVERY_REQUIRED; preserve backup and live queue; '+$_.Exception.Message)}
    throw ('UPDATE_FAILED_ROLLED_BACK; '+$originalError)
  }
}finally{if($held){$lock.ReleaseMutex()};$lock.Dispose()}
