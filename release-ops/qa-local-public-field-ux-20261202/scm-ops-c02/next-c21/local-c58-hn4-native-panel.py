"""C58 exact HN4 normal panel admission in disposable Windows only.
Reuse qualified engine, original C49 fixture and exact historical evidence.
No production or distribution authorization, no changes to product predicates."""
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
ts='00a695fe15895682c0e8fb58d7394db0885d51245af0e34c2af472a4e5948591'
ws='acba62b4b326fb59e95a03df87ea442efd0e154072a857d8489241897b0a0d74'
tt='f1ae4ad75b52ed7e82bc8e82d1f0b90a0f8dab5cce83ae0b01267f5a2bd21bfa'
assert H(hh[0].read_bytes())==hp and H(hn[0].read_bytes())==np and H(target.read_bytes())==ts
old,ow=policy.manifest(hh[0].read_bytes());hn3,nw=policy.manifest(hn[0].read_bytes());m,w=policy.manifest(target.read_bytes())
assert H(w)==ws and policy.tree(policy.zmap(w))==tt
origins={'HH':old['targets']['local'],'HN3':hn3['targets']['local']}
catalog={'HH':{'sha256':hp,'ledger':94},'HN3':{'sha256':np,'ledger':97}}
origin=os.environ['SOKNA_ORIGIN'];assert origin in origins
assert H(base.read_bytes())==catalog[origin]['sha256']
assert m['supported_baselines']==[{'local':origins[k]} for k in ('HH','HN3')]
assert m['status']=='QA_ONLY_NOT_INSTALL' and not m['for_install'] and not m['production_pass'] and m['signature'] is None
for k in ('requirements','recovery','pre_update_backup_policy','install_plan','dependency_graph','mutation_policy','compatibility'):
 assert old[k]==m[k],k
sql=lambda d:{n:v for n,v in policy.zmap(d).items() if n.startswith('database/migrations/') and n.endswith('.sql')}
assert len(sql(ow))==94 and len(sql(nw))==97 and len(sql(w))==98 and all(sql(w)[n]==v for n,v in sql(nw).items())
assert m['database']['local']['migration_dag'][-1]=={'id':'0098_disaster_print_archive','depends_on':['0097_notification_legacy_registration_generation'],'sha256':'ae772ee8e47dc4681374ed12dad6da408d68074a7b067692226add757d58ba40'}
prior=list((ref/'prior-hh-lab').rglob('*.json'));assert len(prior)==1
raw=prior[0].read_bytes();assert H(raw)=='7b833c5de5bc85e5662c1b7e57fb733da31987f1d332554b450aae4093b5b720'
historical=json.loads(raw);assert historical['native_lab_qualified'] and historical['windows_2022']==historical['windows_2025']=='PASS'
pr=(ref/'c49-proof/matrix-receipt.json').read_bytes();assert H(pr)=='7492e962e97614a239fd908f4daba576b6f4f383d303779db18525ca647242f7'
prj=json.loads(pr);assert prj['status']=='PASS' and prj['actual_panel_activation_tested'] and prj['package_admission_tested'] and prj['target_tree_sha256']==origins['HN3']['managed_tree_sha256'] and not prj['distribution_authorized']
sr=(target.parent/'source-receipt.json').read_bytes();assert H(sr)=='4f8b8f30f33a9d8c95b7555ab37c3d4f7232260c396c7f526ccc24e71997734d'
sj=json.loads(sr);assert sj['source_sha256']=='8a0d673a233090ff5d900f7820683d1430a9d941447e0467c533aef4350a0da5' and sj['accepted_c57_run']==50024371731 and sj['update_sha256']==ts and sj['clean_web_sha256']==ws
p=scoped/'release-ops/qa-local-public-field-ux-20261202/native-qa-plan/prepare_local_native_bridge.py'
s=p.read_text()
anchor = 'else "$env:SOKNA_ORIGIN -eq '+chr(39)+'GF'+chr(39)+'"'
assert s.count(anchor)==1
s=s.replace(anchor,'else "$true"')
ns={'__file__':str(p),'__name__':'c58_existing_bridge'}
exec(compile(s,str(p),'exec'),ns)
v={'update_file':target.name,'update_sha256':ts,'clean_sha256':ws,'migration_count':98}
r={'target':m['targets']['local'],'supported_baselines':m['supported_baselines']}
matrix=[{'origin':k,'fault':'none'} for k in origins]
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
 $print=& $mysql --no-defaults --protocol=tcp --host=127.0.0.1 "--port=$dbPort" --user=root --skip-column-names --execute="SELECT COUNT(*) FROM sokna_r186_exact.print_jobs WHERE idempotency_key='qa-c58-normal-preserve' AND status='pending' AND recovery_archived_at IS NULL;"
 Need ($LASTEXITCODE-eq0 -and [string]$print-eq'1') 'NORMAL_UPGRADE_ARCHIVED_PENDING_PRINT'
""")
s=s.replace("financial_rows_unchanged=$true;media_witness_unchanged=$true;","financial_rows_unchanged=$true;media_witness_unchanged=$true;normal_print_queue_unchanged=$true;")
p.write_text(s)

# Only the established disposable envelope policy. Qualification is inherited
# for unchanged engine capabilities, never for new HN4 acceptance or distribution.
evidence={'scope':'C58 exact HN4 source plus C49 prior engine/panel evidence; disposable lab only','prior_native':H(raw),'prior_c49_panel':H(pr),'source_receipt':H(sr),'original_qa_sha256':ts,'web_sha256':ws,'source_tree':tt,'maintenance_source':'a72325a1828b019cecdb71d7e72e98c6df0797a0','distribution_authorized':False,'production_authorized':False}
er=policy.J(evidence)
policy.QA=ts;policy.PARENT=hp;policy.WEB=ws;policy.CORE=evidence['maintenance_source']
import inspect
factory=inspect.getsource(policy.controlled_bytes)
assert factory.count('six component receipts')==1
factory=factory.replace('six component receipts','prior exact engine and C49 panel evidence; HN4 native acceptance pending')
exec(compile(factory,'existing_controlled_ci_policy','exec'),policy.__dict__)
controlled=policy.controlled_bytes(m,w,old,H(er));digest=H(controlled)
actual,aw=policy.manifest(controlled)
assert aw==w and H(target.read_bytes())==ts and not actual['qa_notes']['operator_install_allowed'] and not actual['qa_notes']['distribution_authorized'] and actual['qa_notes']['controlled_candidate_ci_only']
out=temp/'controlled-panel-private';out.mkdir(exist_ok=False)
(out/'LOCAL-231HN4-CONTROLLED-NATIVE-LAB-ONLY.zip').write_bytes(controlled)
# Restore the previously accepted positive panel coordinator harness, pinned
# by its original Git blob. The C04 financial/restore assertions remain intact.
h=subprocess.check_output(['git','show','HEAD:qa/checkpoint61/BridgeHarness.cs'],cwd=ref)
assert hashlib.sha1(b'blob '+str(len(h)).encode()+b'\0'+h).hexdigest()=='2f9dcd13100f9516cf7b0ef87b40f828d5999763'
s=h.decode();anchor='var paths=new MaintenancePaths(Path.Combine(root,"Maintenance"));'
assert s.count(anchor)==1
s=s.replace(anchor,'if(!root.StartsWith(Path.GetFullPath(Environment.GetEnvironmentVariable("RUNNER_TEMP")!)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new InvalidOperationException("DISPOSABLE_ROOT_REQUIRED");\n'+anchor)
assert s.count('"0.3.27","0.3.27"')==2
s=s.replace('"0.3.27","0.3.27"','"0.3.31","0.3.31"')
(native/'qa/sokna-r186/R186Harness.cs').write_text(s,encoding='utf-8')
p0=temp/'native-matrix.ps1';s=p0.read_text()
def replace_exact(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace_exact(" Run $harness (@('qa-bridge-stage')+$args+@((Join-Path $lab 'exact-target-web')))"," Run $harness (@('prepare')+$args)")
replace_exact("    Run $harness (@('activate')+$args)","    Run $harness (@('panel-activate')+$args)")
replace_exact('python packaging/windows/release-gates/check_local_release_set.py $pack','python packaging/windows/release-gates/check_local_release_set.py $pack --require-installable')
assert ts in s;s=s.replace(ts,digest)
replace_exact('package_admission_tested=$false;component_bridge_only=$true','package_admission_tested=$true;component_bridge_only=$false')
replace_exact('actual_panel_activation_tested=$false;quarantine_stage_rejected=$true','actual_panel_activation_tested=$true;quarantine_stage_rejected=$false')
p0.write_text(s,encoding='utf-8')
evidence.update(controlled_sha256=digest,original_quarantine_unchanged=True,actual_panel_activation_tested=False)
(temp/'controlled-envelope-receipt.json').write_bytes(policy.J(evidence))
print('C58 prepared actual panel lab envelope; activation not yet tested')
