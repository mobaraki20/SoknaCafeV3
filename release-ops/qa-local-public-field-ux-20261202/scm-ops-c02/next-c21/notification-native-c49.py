"""Exact direct HH N08/HN3 negative package admission plus the existing
disposable Windows component bridge, never a positive panel admission."""
import os,pathlib,zipfile,hashlib,json,sys,subprocess
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_OS')=='Windows'
ref=P.cwd();native=ref/'native-src';scoped=ref/'scoped-fix'
base=P(os.environ['SOKNA_BASELINE_ZIP']);target=P(os.environ['SOKNA_CURRENT_QA_ZIP'])
bs='c82eb662b05ec096b6151fdc4e116927aa20eb7a417df514ea57b080acd18e4b'
ts='a5dfd76a0f6e48a6caa5e04e4201b13cb8b26b8e182d7a539e29b578ea8fcaca'
assert H(base.read_bytes())==bs and H(target.read_bytes())==ts
with zipfile.ZipFile(base) as z:
 assert z.testzip() is None
 old=json.loads(z.read('release-set.json'))['targets']['local']
with zipfile.ZipFile(target) as z:
 assert z.testzip() is None
 m=json.loads(z.read('release-set.json'));web=z.read('artifacts/local/web.zip')
assert m['status']=='QA_ONLY_NOT_INSTALL' and not m['for_install'] and not m['production_pass'] and m['signature'] is None
assert m['supported_baselines']==[{'local':old}]
assert old['schema_fingerprint']!=m['targets']['local']['schema_fingerprint']
assert old['managed_tree_sha256']=='538140946bf88eef3cca9450941866890550013b05b18858545c77d98edc9af6'
assert m['targets']['local']['managed_tree_sha256']=='c1c84398f29469f84f45f0a81f74965b687ae1953b4067b79da854b56728f00e'
assert m['targets']['local']['migration_head']=='0097_notification_legacy_registration_generation'
assert m['database']['local']['migration_dag']==[
 {'id':'0095_accommodation_itemized_transfers','depends_on':['0094_item_sale_discount'],'sha256':'4c1c02fdfc5aed06bc1f9b97fe1a6c9e14c31dc2328a88aa8b5b0b77990f8b05'},
 {'id':'0096_notification_endpoint_generation','depends_on':['0095_accommodation_itemized_transfers'],'sha256':'c099779d222f50f9a6f729302d8265a88da490e130116523875f13cb6c87bd4f'},
 {'id':'0097_notification_legacy_registration_generation','depends_on':['0096_notification_endpoint_generation'],'sha256':'a4f1881913173aefe72cdee2d18cb8515c89b6351016440555d6d32be71a973a'}]
assert H(web)=='b81af521fb8010fce3f3ff4c34a6946c375f02c9c5c401250bb15b4928827bfd'
assert H(web)==m['artifacts']['local-web']['sha256']
assert m['requirements']=={'maintenance_supervisor_min':'0.3.31','update_engine_min':'0.3.31'}
p=scoped/'release-ops/qa-local-public-field-ux-20261202/native-qa-plan/prepare_local_native_bridge.py'
sys.path.insert(0,str(p.parent))
# Use historical QA-only helper; adjust ONLY exact candidate's quarantine status
# in its verification predicates. The original manifest is never modified.
s=p.read_text()
assert s.count("QA_ONLY_NOT_INSTALL")>=3
# This origin really requires both append-only SQL migrations. Keep the historical
# forward-only branch. The expected mutation flag must be true after forward.
anchor = 'else "$env:SOKNA_ORIGIN -eq '+chr(39)+'GF'+chr(39)+'"'
assert s.count(anchor)==1
s=s.replace(anchor,'else "$true"')
ns={'__file__':str(p),'__name__':'c04_existing_bridge'}
exec(compile(s,str(p),'exec'),ns)
v={'update_file':target.name,'update_sha256':ts,'clean_sha256':H(web),'migration_count':97}
r={'target':m['targets']['local'],'supported_baselines':m['supported_baselines']}
origins={'HH':old};catalog={'HH':{'sha256':bs,'ledger':94}}
matrix=[{'origin':'HH','fault':x} for x in ('none','APACHE_STOPPED','DATABASE_FORWARD_INTENT')]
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
# Add an actual old-worker quiescence witness only to normal activation.
# The SQL blocker and HTTP trigger are disposable fixture operations; no product
# source, migration, admission predicate or Web payload is modified.
from c49_native_worker_witness import attach
s=attach(s,native)
p.write_text(s)
print('PASS C49 exact HH/HN3 append-only component and quarantine checks; no manifest flag changes')
