#!/usr/bin/env python3
"""Use the existing normal panel QA harness and fixed already-built engine.
HB -> A -> B uses one live DB and one engine executable. GF -> B direct."""
import json,os,pathlib,subprocess,sys
P=pathlib.Path
from hashlib import sha256
H=lambda b:sha256(b).hexdigest()
root=P(os.environ['RUNNER_TEMP']);fixtures=root/'independence-fixtures'
reference=P(sys.argv[1]).resolve();native=P(sys.argv[2]).resolve()
origin=os.environ['SOKNA_ORIGIN'];side='A' if origin=='HB' else 'B'
base=P(os.environ['SOKNA_BASELINE_ZIP']);pack=fixtures/f'fixture-{side}-panel-private.zip'
rows=json.loads((fixtures/'fixture-identities.json').read_bytes());r=rows[side]
assert H(pack.read_bytes())==r['panel_fixture_sha256']
expected={'HB':('25bfd1ba2bb00bdbf0ebbdb3f6c9690ef8d2e368c1f778be779bb5f7c6a854cf','55a51530640f8805910efa22738dfaa8c8d16abc7ca8606c302e339878ec01a0'),'GF':('5cbff0e01129ae2c3bc2d4c3b5d55e5a42157f036923c95bbdeafbcf4424ecda','490820289c26865a82485fff0760203d0201052cae143a010a55b877082c3e36')}
assert H(base.read_bytes())==expected[origin][0]
def change(s,a,b):
    if s.count(a)!=1:raise ValueError('HARNESS_ANCHOR_DRIFT:'+a[:70])
    return s.replace(a,b)
gen=reference/'qa/factory/prepare_independence_panel.py'
s=(reference/'qa/factory/prepare_checkpoint84_native.py').read_text(encoding='utf-8')
a=s.index('origins={');b=s.index('origin=os.environ["SOKNA_ORIGIN"]',a)
s=s[:a]+'origins='+repr(expected)+'\n'+s[b:]
for a,b in [
 ("assert target.name=='LOCAL-231GG-CONTROLLED-HOME-CANARY.zip'",'assert target.name=='+repr(pack.name)+' and H(target.read_bytes())=='+repr(r['panel_fixture_sha256'])),
 ("assert {t for _,t in origins.values()}=={x['local']['managed_tree_sha256'] for x in m['supported_baselines']}","assert {t for _,t in origins.values()} <= {x['local']['managed_tree_sha256'] for x in m['supported_baselines']}"),
 ("assert H(web)=='2c14b241a3cddf5f1d436144691555b11a97ccc31b4d08b2ea8f8d92f04e3aa6'",'assert H(web)=='+repr(r['web_sha256'])),
 ('CONTROLLED_HOME_CANARY_FIELD_ACCEPTANCE_PENDING','CONTROLLED_CAFE_OPERATOR_FIELD_ACCEPTANCE_PENDING'),
 ('CONTROLLED_HOME_CANARY_ONLY_NOT_CAFE_PRODUCTION_APPROVAL','CONTROLLED_CAFE_OPERATOR_ONLY_FIELD_ACCEPTANCE_PENDING'),
 ("$wantLedger=if($forward){'93'}","$wantLedger=if($forward){'"+str(r['count'])+"'}"),
 ("$env:SOKNA_ORIGIN -notin @('GE','GF')","$true"),
 ("CONTROLLED_HOME_EXACT_OUTER_QA_ONLY","SYNTHETIC_INDEPENDENCE_PANEL_FIXTURE_ONLY")]:
    s=change(s,a,b)
compile(s,str(gen),'exec');gen.write_text(s,encoding='utf-8')
h=(reference/'qa/checkpoint61/BridgeHarness.cs').read_text(encoding='utf-8')
h=change(h,'var paths=new MaintenancePaths(Path.Combine(root,"Maintenance"));','if(!root.StartsWith(Path.GetFullPath(Environment.GetEnvironmentVariable("RUNNER_TEMP")!)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new InvalidOperationException("DISPOSABLE_ROOT_REQUIRED");\nvar paths=new MaintenancePaths(Path.Combine(root,"Maintenance"));')
assert h.count('"0.3.27","0.3.27"')==2
h=h.replace('"0.3.27","0.3.27"','"0.3.29","0.3.29"')
hdir=native/'qa/sokna-r186'
hdir.mkdir(parents=True,exist_ok=True)
(hdir/'R186Harness.csproj').write_bytes((reference/'qa/sokna-r186/R186Harness.csproj').read_bytes())
(hdir/'R186Harness.cs').write_text(h,encoding='utf-8')
env=dict(os.environ,SOKNA_CURRENT_QA_ZIP=str(pack),SOKNA_MATRIX_TARGET_ZIP=str(pack))
subprocess.run([sys.executable,str(gen)],cwd=reference,env=env,check=True)
p=root/'native-matrix.ps1';s=p.read_text(encoding='utf-8')
# The immutable engine checkout predates the release-set gate. Run the exact
# existing gate from the reference checkout, rather than weakening it.
gate=reference/'packaging/windows/release-gates/check_local_release_set.py'
assert gate.is_file()
s=change(s,'python packaging/windows/release-gates/check_local_release_set.py $pack --require-installable', 'python (Join-Path $env:GITHUB_WORKSPACE \'packaging/windows/release-gates/check_local_release_set.py\') $pack --require-installable')
s=change(s," Run dotnet @('publish','windows/maintenance/src/Sokna.Maintenance.UpdateEngine/Sokna.Maintenance.UpdateEngine.csproj','-c','Release','-r','win-x64','--self-contained','false','-o',(Join-Path $build 'engine'))"," # Fixed existing engine artifact; NEVER publish a second engine here.")
s=change(s,"$engine=Join-Path $build 'engine/SoknaMaintenanceUpdateEngine.exe'","$engine=Join-Path $env:SOKNA_FIXED_BIN_DIR 'SoknaMaintenanceUpdateEngine.exe'")
a=" $backupSha=(Get-FileHash $backup -Algorithm SHA256).Hash.ToLowerInvariant()"
extra=r"""
 function AccountDigest([string]$schema){
   Need ($schema -in @('sokna_r186_exact','sokna_r3_independent_restore')) 'ACCOUNT_SCHEMA_NOT_FIXTURE'
   $query='SELECT * FROM users ORDER BY id; SELECT * FROM personnel ORDER BY id; SELECT * FROM remote_user_credentials ORDER BY user_id; SELECT * FROM user_capabilities ORDER BY user_id,capability; SELECT * FROM user_preparation_areas ORDER BY user_id,area_key;'
   $rows=& $mysql --no-defaults --protocol=tcp --host=127.0.0.1 "--port=$dbPort" --user=root --batch --skip-column-names --raw "--database=$schema" "--execute=$query"
   Need ($LASTEXITCODE-eq0) 'ACCOUNT_SNAPSHOT_FAILED'
   $sha=[Security.Cryptography.SHA256]::Create()
   try{return ([BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes([string]::Join([Environment]::NewLine,[string[]]$rows))))).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
 }
 $accountBefore=AccountDigest 'sokna_r186_exact'
 function Q([string]$sql){
   $value=& $mysql --no-defaults --protocol=tcp --host=127.0.0.1 "--port=$dbPort" --user=root --batch --skip-column-names --raw '--database=sokna_r186_exact' "--execute=$sql"
   Need ($LASTEXITCODE-eq0) 'FIXTURE_QUERY_FAILED'
   return [string]$value
 }
 [void](Q "INSERT INTO settings(setting_key,setting_value) VALUES('qa.independence.seed','operator-preserved') ON DUPLICATE KEY UPDATE setting_value=VALUES(setting_value)")
 $pair=Get-Content (Join-Path $env:SOKNA_FIXED_BIN_DIR 'BUILD-QA.json') -Raw|ConvertFrom-Json
 function CheckPair {
   foreach($file in $pair.files){
     Need ((Get-FileHash (Join-Path $env:SOKNA_FIXED_BIN_DIR $file.file) -Algorithm SHA256).Hash.ToLowerInvariant()-ceq$file.sha256) 'FIXED_BINARY_DRIFT'
   }
 }
 CheckPair
"""
s=change(s,a,a+extra)
a=" $receipt=@{status='PASS';"
assert s.count(a)==0 # original generated receipt literal begins with '@{status'
a=" @{status='PASS';origin="
extra=r"""
 Need ((AccountDigest 'sokna_r186_exact')-ceq$accountBefore) 'ACCOUNT_ROWS_CHANGED'
 Need ((AccountDigest 'sokna_r3_independent_restore')-ceq$accountBefore) 'RESTORED_ACCOUNT_ROWS_CHANGED'
 Need ((Q "SELECT setting_value FROM settings WHERE setting_key='qa.independence.seed'")-ceq'operator-preserved') 'CLEAN_SEED_RAN_DURING_UPDATE'
 CheckPair
 $steps=@($targetInfo.version)
 if($env:SOKNA_ORIGIN -eq 'HB'){
   [void](Q "INSERT INTO qa_independence(id,value) VALUES(1,731)")
   $fdir=Join-Path $env:RUNNER_TEMP 'independence-fixtures'
   $bpack=Join-Path $fdir 'fixture-B-panel-private.zip'
   $ids=Get-Content (Join-Path $fdir 'fixture-identities.json') -Raw|ConvertFrom-Json
   Need ((Get-FileHash $bpack -Algorithm SHA256).Hash.ToLowerInvariant()-ceq$ids.B.panel_fixture_sha256) 'SECOND_PACKAGE_SHA'
   $secondBaseline=Join-Path $fdir 'fixture-A-identity.json'
   $secondTarget=Join-Path $fdir 'fixture-B-identity.json'
   $args2=@($root,$secondBaseline,$secondTarget,$engine,'none',$bpack)
   Run $harness (@('prepare')+$args2)
   Run $harness (@('panel-activate')+$args2)
   $t2=Get-Content $secondTarget -Raw|ConvertFrom-Json
   $http=Invoke-WebRequest 'http://127.0.0.1:39841/login.php' -UseBasicParsing -TimeoutSec 15
   Need ($http.StatusCode-eq200 -and $http.Headers['X-Sokna-Build']-ceq$t2.version) 'SECOND_HTTP_READBACK'
   Need ((Q 'SELECT COUNT(*) FROM schema_migrations')-eq'96') 'SECOND_LEDGER_WRONG'
   Need ((Q 'SELECT value FROM qa_independence WHERE id=1')-eq'731') 'OPERATIONAL_MARKER_LOST'
   Need ((Q "SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='qa_independence' AND column_name='note'")-eq'1') 'SECOND_COLUMN_MISSING'
   Need ((Q "SELECT setting_value FROM settings WHERE setting_key='qa.independence.seed'")-ceq'operator-preserved') 'SECOND_SEED_RAN_DURING_UPDATE'
   Need ((AccountDigest 'sokna_r186_exact')-ceq$accountBefore) 'SECOND_ACCOUNT_ROWS_CHANGED'
   Need ((Get-FileHash (Join-Path $root 'config.php')).Hash-ceq$configHash -and (Get-FileHash (Join-Path $root 'install.lock')).Hash-ceq$lockHash) 'SECOND_PERSISTENT_IDENTITY_CHANGED'
   $steps+=@($t2.version)
   CheckPair
 }else{
   Need ((Q "SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='qa_independence' AND column_name='note'")-eq'1') 'CUMULATIVE_COLUMN_MISSING'
 }
 $fixedReceipt=@{status='PASS';origin=$env:SOKNA_ORIGIN;versions=$steps;fixed_binary_hashes=$pair.files;engine_executable_exercised=$true;supervisor_coordinator_exercised=$true;supervisor_exe_service_exercised=$false;independent_restore=$true;accounts_preserved=$true;operational_seed_preserved=$true;test_only_manifest=$true;production_authorized=$false}
 $fixedReceipt|ConvertTo-Json -Depth 9|Set-Content (Join-Path $env:RUNNER_TEMP 'independence-runtime-receipt.json') -Encoding utf8NoBOM
"""
s=change(s,a,extra+a)
p.write_text(s,encoding='utf-8')
print('Prepared existing panel coordinator and fixed engine runtime chain; no production gate change')
