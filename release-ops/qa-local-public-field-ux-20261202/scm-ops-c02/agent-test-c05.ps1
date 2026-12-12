param([Parameter(Mandatory)][string]$Package)
$ErrorActionPreference='Stop'
if($env:GITHUB_ACTIONS-ne'true' -or $env:RUNNER_OS-ne'Windows'){throw 'LAB_ONLY'}
$base=Join-Path $env:RUNNER_TEMP 'agent-c05'
if(Test-Path $base){throw 'EXISTING_LAB'}
if(Get-Service SoknaPrintWorker -ErrorAction SilentlyContinue){throw 'EXISTING_SERVICE'}
$root=Join-Path $base 'PrintAgent';$data=Join-Path $base 'data';$key='HKLM:\SOFTWARE\Sokna\Local\PrintWorker'
if(Test-Path $key){throw 'EXISTING_REGISTRY'}
New-Item -ItemType Directory -Force $root,$data|Out-Null
Copy-Item -Path 'origin/payload/*' -Destination $root -Recurse
New-Item $key -Force|Out-Null
New-ItemProperty $key -Name DataRoot -Value $data -PropertyType String|Out-Null
$exe=Join-Path $root 'Service/Sokna.PrintAgent.Service.exe'
$svc='SoknaPrintWorker'
function WaitHealth($v){
  $d=[DateTime]::UtcNow.AddSeconds(45)
  do{if(Test-Path (Join-Path $data 'health.json')){try{$h=Get-Content (Join-Path $data 'health.json') -Raw|ConvertFrom-Json;if($h.agent_version-eq$v -and $h.state-ne'stopped'){return}}catch{}};Start-Sleep -Milliseconds 500}while([DateTime]::UtcNow-lt$d)
  throw 'HEALTH_TIMEOUT'
}
function Verify($v){
  $actual=[Diagnostics.FileVersionInfo]::GetVersionInfo($exe).FileVersion
  if($actual-ne($v+'.0')){throw 'VERSION_READBACK'}
  if((Get-Service $svc).Status-ne'Running'){throw 'SERVICE_NOT_RUNNING'}
  WaitHealth $v
  if((Get-FileHash (Join-Path $data 'config.json')).Hash-ne$cfg){throw 'CONFIG_CHANGED'}
  if((Get-FileHash (Join-Path $data 'work/fence-test.dat')).Hash-ne$fence){throw 'WORK_CHANGED'}
  python -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); assert c.execute('PRAGMA quick_check').fetchone()==('ok',); assert c.execute('SELECT attempt_id,state,local_receipt_id FROM local_jobs WHERE attempt_id=991').fetchone()==(991,'Reserved','test-receipt'); assert c.execute('SELECT value FROM agent_meta WHERE key=?',('c05-proof',)).fetchone()==('keep',)" (Join-Path $data 'queue.db')
  if($LASTEXITCODE-ne0){throw 'QUEUE_CHANGED'}
}
try{
  New-Service -Name $svc -BinaryPathName ('"'+$exe+'"') -StartupType Manual|Out-Null
  # No secret; service cannot connect to a real endpoint or print.
  '{"server_base_url":"http://127.0.0.1:1","agent_name":"synthetic-lab","local_bridge_enabled":false}'|Set-Content (Join-Path $data 'config.json') -Encoding UTF8
  Start-Service $svc;WaitHealth '6.2.11'
  Stop-Service $svc;(Get-Service $svc).WaitForStatus('Stopped',[TimeSpan]::FromSeconds(30))
  python -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute('INSERT INTO agent_meta(key,value) VALUES(?,?)',('c05-proof','keep')); c.execute('INSERT INTO local_jobs(attempt_id,server_job_id,attempt_no,destination_key,queue_name,paper_width_mm,printable_width_mm,copies,layout_mode,payload_json,content_sha256,local_receipt_id,protected_lease_token,lease_expires_at,state,created_at,updated_at,server_scope) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(991,991,1,'synthetic','never-print',80,72,1,'text','{}','0'*64,'test-receipt','synthetic-unused','2099-01-01T00:00:00Z','Reserved','2026-01-01T00:00:00Z','2026-01-01T00:00:00Z','legacy-unbound')); c.commit()" (Join-Path $data 'queue.db')
  if($LASTEXITCODE-ne0){throw 'SEED_FAILED'}
  'synthetic-evidence'|Set-Content (Join-Path $data 'work/fence-test.dat')
  $cfg=(Get-FileHash (Join-Path $data 'config.json')).Hash
  $fence=(Get-FileHash (Join-Path $data 'work/fence-test.dat')).Hash
  Start-Service $svc;WaitHealth '6.2.11';Verify '6.2.11'
  function RootDigest {
    $rows=Get-ChildItem -LiteralPath $root -File -Recurse|Sort-Object FullName|ForEach-Object{ $_.FullName.Substring($root.Length)+'='+ (Get-FileHash -LiteralPath $_.FullName).Hash }
    return ($rows -join "`n")
  }
  $before=RootDigest
  $worker=Join-Path $root 'Worker/Sokna.PrintAgent.Worker.exe'
  # Genuine exclusive lock failure on a binary file must leave the original service usable.
  $fh=[IO.File]::Open($worker,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
  try{try{& (Join-Path $Package 'Update-PrintAgent.ps1');throw 'EXPECTED_LOCK_FAILURE'}catch{if($_.Exception.Message-notmatch'UPDATE_FAILED_ROLLED_BACK'){throw};Write-Host ('LOCK_REFUSAL '+$_.Exception.Message)}}finally{$fh.Dispose()}
  Verify '6.2.11'
  $backup=$root+'.scm-ops-6213-backup';$journal=$backup+'.json'
  if((RootDigest)-cne$before){throw 'LOCK_FAILURE_TREE_CHANGED'}
  $journalRollback=Test-Path -LiteralPath $journal -PathType Leaf
  if($journalRollback -and (Get-Content $journal -Raw|ConvertFrom-Json).status-ne'rolled_back'){throw 'ROLLBACK_NOT_PROVEN'}
  # The lab clears only its own preserved failed snapshot after exact tree verification.
  if(Test-Path -LiteralPath $backup){Remove-Item -LiteralPath $backup -Recurse -Force}
  if($journalRollback){Remove-Item -LiteralPath $journal -Force}
  & powershell.exe -NoProfile -File (Join-Path $Package 'Update-PrintAgent.ps1')
  if($LASTEXITCODE-ne0){throw 'WINDOWS_POWERSHELL_UPDATE_FAILED'}
  Verify '6.2.13'
  & powershell.exe -NoProfile -File (Join-Path $Package 'Update-PrintAgent.ps1') -Rollback
  if($LASTEXITCODE-ne0){throw 'WINDOWS_POWERSHELL_ROLLBACK_FAILED'}
  Verify '6.2.11'
  if((RootDigest)-cne$before){throw 'MANUAL_ROLLBACK_TREE_CHANGED'}
  @{result='PASS';origin='6.2.11';target='6.2.13';actual_windows_service=$true;actual_exclusive_lock_failure=$true;automatic_original_recovery=$true;automatic_journal_rollback=$journalRollback;manual_rollback=$true;queue_reserved_record_preserved=$true;config_preserved=$true;work_evidence_preserved=$true;physical_print_verified=$false;live_host_verified=$false}|ConvertTo-Json|Set-Content 'agent-update-receipt.json' -Encoding UTF8
}finally{
  Stop-Service $svc -ErrorAction SilentlyContinue
  sc.exe delete $svc|Out-Null
  Remove-Item $key -Recurse -Force -ErrorAction SilentlyContinue
}
