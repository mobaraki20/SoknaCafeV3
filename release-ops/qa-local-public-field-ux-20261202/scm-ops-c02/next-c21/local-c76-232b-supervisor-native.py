"""C76 exact 232B real Supervisor rejection on the accepted C72 disposable Windows fixture.
No lower-level component stage, activation, synthetic qualification or distribution.
The exact package and production guards remain unchanged."""
import os,pathlib,zipfile,hashlib,json,sys,subprocess
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_OS')=='Windows'
assert os.getenv('SOKNA_R186_CI_ONLY')=='YES' and os.getenv('SOKNA_FAULT')=='none'
ref=P.cwd();native=ref/'native-src';scoped=ref/'scoped-fix';temp=P(os.environ['RUNNER_TEMP']).resolve()
sys.path.insert(0,str(scoped/'release-ops/qa-local-public-field-ux-20261202/native-qa-plan'))
import controlled_panel_evidence as policy
base=P(os.environ['SOKNA_BASELINE_ZIP']);target=P(os.environ['SOKNA_CURRENT_QA_ZIP'])
hh=list((ref/'baseline').rglob('LOCAL-231HH-N08-CONTROLLED-UNIVERSAL-INSTALLABLE.zip'));hn=list((ref/'baseline-hn3').rglob('LOCAL-231HN3-DIRECT-HH-N08-QA-NOT-INSTALL.zip'))
assert len(hh)==len(hn)==1
hp='c82eb662b05ec096b6151fdc4e116927aa20eb7a417df514ea57b080acd18e4b'
np='a5dfd76a0f6e48a6caa5e04e4201b13cb8b26b8e182d7a539e29b578ea8fcaca'
ts='73cf2f8189662b243d3ca33457e28e67c8368d62cd5dbc82306c8a177670c20b'
ws='817a5e065663c5b3ea514d1bc4629efebdc6dcbcc67f388597b9c1523034b24b'
tt='e8898b985645a66f470c9432614bd6c428cde9ce1b2bbba4dc650b84ae5629eb'
assert H(hh[0].read_bytes())==hp and H(hn[0].read_bytes())==np and H(target.read_bytes())==ts
old,ow=policy.manifest(hh[0].read_bytes());hn3,nw=policy.manifest(hn[0].read_bytes());m,w=policy.manifest(target.read_bytes())
assert H(w)==ws and policy.tree(policy.zmap(w))==tt
origins=dict(zip(('HH','HN3','HN4','HN5','232A'),[x['local'] for x in m['supported_baselines']]))
assert origins['HH']==old['targets']['local'] and origins['HN3']==hn3['targets']['local']
assert origins['HN4']['managed_tree_sha256']=='f1ae4ad75b52ed7e82bc8e82d1f0b90a0f8dab5cce83ae0b01267f5a2bd21bfa'
assert origins['HN5']['managed_tree_sha256']=='c7fcbac5fe0172330ae1025328d99336e65b155014c302f9a550727f01165638'
catalog={'HH':{'sha256':hp,'ledger':94},'HN3':{'sha256':np,'ledger':97},'HN4':{'sha256':'00a695fe15895682c0e8fb58d7394db0885d51245af0e34c2af472a4e5948591','ledger':98},'HN5':{'sha256':'d5a940641f9ecd1b665fea6c7f67142ababc02da0629591e6154666c0b0a6631','ledger':98}}
catalog['232A']={'sha256':'dafc7425b3f4d8652876591b72793d83c69829cd86d8ed75108c7c83587ad6bd','ledger':99}
assert origins['232A']['managed_tree_sha256']=='767174d0b228caa5e8807818c72296fb2c12544e9d1029e605dd4787cfb4cc56'
origin=os.environ['SOKNA_ORIGIN'];assert origin=='HH'
assert H(base.read_bytes())==catalog[origin]['sha256']
assert m['supported_baselines']==[{'local':origins[k]} for k in ('HH','HN3','HN4','HN5','232A')]
assert m['status']=='QA_ONLY_NOT_INSTALL' and not m['for_install'] and not m['production_pass'] and m['signature'] is None
for k in ('requirements','recovery','pre_update_backup_policy','install_plan','dependency_graph','mutation_policy','compatibility'):
 assert old[k]==m[k],k
sql=lambda d:{n:v for n,v in policy.zmap(d).items() if n.startswith('database/migrations/') and n.endswith('.sql')}
assert len(sql(ow))==94 and len(sql(nw))==97 and len(sql(w))==100 and all(sql(w)[n]==v for n,v in sql(nw).items())
assert m['database']['local']['migration_dag'][-1]=={'id':'0100_staff_consumption_corrections','depends_on':['0099_staff_daily_benefit_rules'],'sha256':'949991138f1d43209bd4e6b3e609e040b2639731ff26005d45040c07b58a8317'}
prior=list((ref/'prior-hh-lab').rglob('*.json'));assert len(prior)==1
raw=prior[0].read_bytes();assert H(raw)=='7b833c5de5bc85e5662c1b7e57fb733da31987f1d332554b450aae4093b5b720'
historical=json.loads(raw);assert historical['native_lab_qualified'] and historical['windows_2022']==historical['windows_2025']=='PASS'
pr=(ref/'c49-proof/matrix-receipt.json').read_bytes();assert H(pr)=='7492e962e97614a239fd908f4daba576b6f4f383d303779db18525ca647242f7'
prj=json.loads(pr);assert prj['status']=='PASS' and prj['actual_panel_activation_tested'] and prj['package_admission_tested'] and prj['target_tree_sha256']==origins['HN3']['managed_tree_sha256'] and not prj['distribution_authorized']
sr=(target.parent/'source-receipt.json').read_bytes();assert H(sr)=='99e5f816d6c05e739fe62d02b832f09a9d1346072af9011cd380c5c6c2b037aa'
sj=json.loads(sr);assert sj['source_sha256']=='0d34e8994f43c1de5ffccadffc1c618223af2269516917a0fa7f33e2eac0cf28' and not sj['delivery_authorized'] and sj['update_sha256']==ts and sj['clean_web_sha256']==ws
p=scoped/'release-ops/qa-local-public-field-ux-20261202/native-qa-plan/prepare_local_native_bridge.py'
s=p.read_text()
anchor = 'else "$env:SOKNA_ORIGIN -eq '+chr(39)+'GF'+chr(39)+'"'
assert s.count(anchor)==1
s=s.replace(anchor,'else "$true"')
ns={'__file__':str(p),'__name__':'c58_existing_bridge'}
exec(compile(s,str(p),'exec'),ns)
v={'update_file':target.name,'update_sha256':ts,'clean_sha256':ws,'migration_count':100}
r={'target':m['targets']['local'],'supported_baselines':m['supported_baselines']}
matrix=[{'origin':'HH','fault':f} for f in ('none',)]
ns['prepare'](ref,native,({},r,v,origins,catalog,matrix))
ns['seed_free_account_assertions']()
# The bridge used 0.3.27 historically. Align its synthetic identity to actual
# pinned 0.3.31 R1 source and binary inputs, never the product verifier.
h=native/'qa/sokna-r186/R186Harness.cs';q=h.read_text();assert q.count('"0.3.27","0.3.27"')==3
h.write_text(q.replace('"0.3.27","0.3.27"','"0.3.31","0.3.31"'))
# Reuse same historical fixture; add actual financial data and media before backup.
b=ref/'qa/checkpoint59/bootstrap.php'
assert b.is_file() and b.resolve().is_relative_to(ref.resolve())
q=b.read_text()
q+=r'''
$cfg=require $root.'/config.php';
$core=sokna_local_bootstrap($cfg);
$actor=$pdo->query("SELECT id,role FROM users WHERE username='ci.admin'")->fetch(PDO::FETCH_ASSOC);
$clock=$core->businessClock()->assignment();
$table=(int)$pdo->query('SELECT id FROM cafe_tables ORDER BY id LIMIT 1')->fetchColumn();
$pdo->prepare("INSERT INTO table_sessions(public_token,table_id,status,live_table_guard,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES(?,?,'active',?,?,?,?,?)")->execute(['qa-c04-session',$table,$table,$clock['business_date'],$clock['shift_key'],$clock['shift_label'],$clock['cutoff']]);
$sid=(int)$pdo->lastInsertId();
$pdo->exec("INSERT INTO categories(category_key,name) VALUES('qa-c04-cat','QA C04 category')");
$cat=(int)$pdo->lastInsertId();
$pdo->prepare("INSERT INTO items(item_code,category_id,name,price) VALUES('QA-C04-ITEM',?,'QA C04 item',100000)")->execute([$cat]);$item=(int)$pdo->lastInsertId();
$pdo->prepare("INSERT INTO orders(public_code,client_token,table_id,session_id,order_source,status,total_amount,business_order_number,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES('qa-c04-order','qa-c04-token',?,?,'staff','accounted',200000,70001,?,?,?,?)")->execute([$table,$sid,$clock['business_date'],$clock['shift_key'],$clock['shift_label'],$clock['cutoff']]);$oid=(int)$pdo->lastInsertId();
$pdo->prepare("INSERT INTO order_items(order_id,item_id,item_name,unit_price,quantity,ordered_quantity,preparation_station,line_total) VALUES(?,?,'QA C04 item',100000,2,2,'hot_bar',200000)")->execute([$oid,$item]);$line=(int)$pdo->lastInsertId();
$core->tax()->setEnabled(false,$actor);
$a=$core->settlements()->account($sid);
$args=['session_id'=>$sid,'expected_session_id'=>$sid,'expected_remaining_total'=>$a['remaining_total'],'expected_signature'=>$a['signature'],'mode'=>'itemized','destination'=>'direct','selection'=>[['order_item_id'=>$line,'quantity'=>1]],'request_id'=>'qa-c04-settle','print_receipt'=>false];
$r=$core->settlements()->review($args,$actor);$args['tenders']=[['type'=>'cash','amount'=>$r['total']]];$r=$core->settlements()->settle($args,$actor);
if((int)($r['settlement_id']??0)<1)throw new RuntimeException('C04_REAL_FINANCE_FIXTURE');
file_put_contents($root.'/Data/guest-media/qa-c04-proof.txt','disposable synthetic media witness');
echo "PASS C04 actual partial financial settlement fixture\n";
$core->notifications()->savePreferences(['in_app_enabled'=>1,'push_enabled'=>0],$actor);
if($core->notifications()->queueForUser((int)$actor['id'],'qa.c35.legacy_sender','C35 legacy worker witness','Disposable QA only','/staff/',[],100,3600)!==1)throw new RuntimeException('C35_LEGACY_EVENT_SEED');

'''
q+=r'''
$destination=$pdo->query("SELECT destination_key FROM print_destinations ORDER BY destination_key LIMIT 1")->fetchColumn();
if(!$destination)throw new RuntimeException('C58_PRINT_DESTINATION_MISSING');
$pdo->prepare("INSERT INTO print_jobs(public_token,idempotency_key,job_type,destination_key,status,payload_json,content_sha256,entity_type) VALUES(?,?,?,?,?,?,?,?)")->execute([str_repeat('8',32),'qa-c58-normal-preserve','test',$destination,'pending','{}',hash('sha256','{}'),'test']);
'''
b.write_text(q)
# Extend the existing preservation checks to real finance rows and data bytes.
p=P(os.environ['RUNNER_TEMP'])/'native-matrix.ps1';s=p.read_text()
s=s.replace("SELECT * FROM user_preparation_areas ORDER BY user_id,area_key;","SELECT * FROM user_preparation_areas ORDER BY user_id,area_key; SELECT * FROM table_sessions ORDER BY id; SELECT * FROM orders ORDER BY id; SELECT * FROM order_items ORDER BY id; SELECT * FROM settlement_records ORDER BY id; SELECT * FROM settlement_record_lines ORDER BY id; SELECT * FROM settlement_tender_allocations ORDER BY id; SELECT * FROM subscriber_ledger ORDER BY id;")
anchor=" $accountBefore=AccountDigest 'sokna_r186_exact'"
assert s.count(anchor)==1
s=s.replace(anchor,anchor+"\n $mediaPin=(Get-FileHash (Join-Path $root 'Data/guest-media/qa-c04-proof.txt')).Hash")
anchor=" Need ((AccountDigest 'sokna_r3_independent_restore')-ceq$accountBefore) 'RESTORED_ACCOUNT_ROWS_CHANGED'"
assert s.count(anchor)==1
s=s.replace(anchor,anchor+"\n Need ((Get-FileHash (Join-Path $root 'Data/guest-media/qa-c04-proof.txt')).Hash-ceq$mediaPin) 'MEDIA_CHANGED'")
s=s.replace("component_bridge_only=$true;account_rows_unchanged=$true;","component_bridge_only=$true;financial_rows_unchanged=$true;media_witness_unchanged=$true;account_rows_unchanged=$true;")
# Fixed source fixture build remains historical; source bytes are exact published
# R1, but do not claim installed production binaries from the component path.
# Change only the disposable historical dependency assertion to the separately
# pinned replacement. The original source and package manifests remain unchanged.
assert s.count('44961a929dff16b767b3adbcea55760a942a00239b2891dc55806be34029e1fc')==1
s=s.replace('44961a929dff16b767b3adbcea55760a942a00239b2891dc55806be34029e1fc','12940ba85884332b3cbf6c0e3b03dd74819087df6bc42032b4105b7d847c61a2')
# Use the exact already qualified target vendor profile, not the historical PHP 8.2 fixture.
for oldpin,newpin in [
 ('6df2a5f59f10f08022bede47a26d61c3c16756c54d86aad58503dc8a9d3c25ad','792fe1553895ee98f9bc3c9d50c539910f7d0066676a6523207ca91429d4d475'),
 ('4d92fb5f16c0ec8d5a9fc1efdb33a377eaa712d6bce97451e151465c3041ccac','a5ce9558d2af6fd960185719a2b0659a2dd9dc91ef0ef772d22b7ce241a72c3c')]:
 assert s.count(oldpin)==1,oldpin
 s=s.replace(oldpin,newpin)

anchor=" Need ((AccountDigest 'sokna_r3_independent_restore')-ceq$accountBefore) 'RESTORED_ACCOUNT_ROWS_CHANGED'"
assert s.count(anchor)==1
s=s.replace(anchor,anchor+r"""
 $printSql="SELECT COUNT(*) FROM sokna_r186_exact.print_jobs WHERE idempotency_key='qa-c58-normal-preserve' AND status='pending'"; if($forward){$printSql+=' AND recovery_archived_at IS NULL'}
 $print=& $mysql --no-defaults --protocol=tcp --host=127.0.0.1 "--port=$dbPort" --user=root --skip-column-names "--execute=$printSql"
 Need ($LASTEXITCODE-eq0 -and [string]$print-eq'1') 'NORMAL_UPGRADE_ARCHIVED_PENDING_PRINT'
""")
s=s.replace("financial_rows_unchanged=$true;media_witness_unchanged=$true;","financial_rows_unchanged=$true;media_witness_unchanged=$true;normal_print_queue_unchanged=$true;")
p.write_text(s)


assert H(target.read_bytes())==ts
# Reuse the same native host, but discard all component bridge/activation
# commands. Only canonical Supervisor preflight and Stage can be called.
h=native/'qa/sokna-r186/R186Harness.cs'
q=h.read_text()
q=q[:q.index('switch(command)')]+r'''
if(command!="qa-admission")throw new InvalidOperationException("C76_ADMISSION_ONLY");
var archive=args[6];
var actualSha=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(archive))).ToLowerInvariant();
if(actualSha!="73cf2f8189662b243d3ca33457e28e67c8368d62cd5dbc82306c8a177670c20b")throw new InvalidDataException("C76_EXACT_QA_SHA");
Directory.CreateDirectory(paths.InboxRoot);
if(File.Exists(paths.InstalledReleaseIdentityPath))throw new InvalidDataException("C76_EXPECT_FRESH_NATIVE_FIXTURE");
AtomicFile.WriteJson(paths.InstalledReleaseIdentityPath,new InstalledReleaseIdentity(baseline,null,"0.3.31","0.3.31",null,null));
new SecretStore(paths).EnsureKeys();
var identitySha=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(paths.InstalledReleaseIdentityPath)));
var inbox=Path.Combine(paths.InboxRoot,actualSha+".zip");File.Copy(archive,inbox);
var preflight=new SupervisorLocalPackagePreflightCoordinator(paths,operations,journal,state).Verify(actualSha+".zip","user:1","c76-preflight-"+suffix);
File.WriteAllText(Path.Combine(Environment.GetEnvironmentVariable("RUNNER_TEMP")!,"c76-preflight.json"),JsonSerializer.Serialize(preflight.Operation,AtomicFile.JsonOptions));
if(preflight.Operation.State!="verified" || preflight.Receipt is null || preflight.Receipt.Verification.PackageSha256!=actualSha || preflight.Receipt.Verification.ExactBaselineVerified!=true || !preflight.Receipt.Verification.ArtifactIntegrityVerified || preflight.Receipt.Verification.PanelActivationReady || preflight.Receipt.Verification.StagePerformed || preflight.Receipt.Verification.ActivationPerformed || preflight.Receipt.Verification.DatabaseMutationPerformed)throw new InvalidDataException("C76_REAL_SUPERVISOR_PREFLIGHT_NOT_VERIFIED");
string rejection="";
try{_ = new SupervisorLocalReleaseStageCoordinator(paths,operations,journal,state).Stage(preflight.Operation.OperationId,"user:1","c76-stage-"+suffix);}
catch(InvalidDataException ex){if(ex.Message is "LEGACY_RELEASE_NOT_QUALIFIED_FOR_INSTALL" or "RELEASE_SET_NOT_INSTALLABLE_STAGE_FORBIDDEN")rejection=ex.Message;else throw;}
if(rejection=="" || Directory.Exists(paths.StagingRoot) || File.Exists(paths.ReleaseSequenceStatePath) || Directory.Exists(target) || identitySha!=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(paths.InstalledReleaseIdentityPath))))throw new InvalidDataException("C76_STAGE_OR_IDENTITY_MUTATION");
File.WriteAllText(Path.Combine(Environment.GetEnvironmentVariable("RUNNER_TEMP")!,"quarantine-admission-receipt.json"),JsonSerializer.Serialize(new{status="PASS",package_sha256=actualSha,origin=baseline.Version,preflight_state=preflight.Operation.State,exact_physical_baseline_verified=true,stage_rejected=true,stage_reason=rejection,stage_or_sequence_created=false,actual_panel_activation_tested=false,distribution_authorized=false},AtomicFile.JsonOptions));
'''
h.write_text(q,encoding='utf8')
p=temp/'native-matrix.ps1';s=p.read_text()
a=s.index(" Expand-Archive (Join-Path $expanded 'artifacts/local/web.zip')")
b=s.index(" $after=Invoke-WebRequest",a)
s=s[:a]+r'''
 Run $harness (@('qa-admission')+$args)
 $wantVersion=$oldVersion
 $wantLedger=$env:SOKNA_BASE_LEDGER
 $forward=$false
'''+s[b:]
s=s.replace('phase=$routine.phase;','phase="SUPERVISOR_STAGE_REJECTED";')
s=s.replace('package_admission_tested=$false;component_bridge_only=$true','package_admission_tested=$true;component_bridge_only=$false')
assert 'qa-bridge-stage' not in s and "Run $harness (@('activate')" not in s
p.write_text(s,encoding='utf8')
print('C76 native Supervisor-only admission prepared; no activation or package mutation')

