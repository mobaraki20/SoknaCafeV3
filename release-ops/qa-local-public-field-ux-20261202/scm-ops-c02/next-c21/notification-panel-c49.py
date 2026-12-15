"""Join exact source and current native evidence, then reuse the existing
controlled CI-only envelope policy. Never publish the envelope or change the
original quarantine artifact or the product's admission logic."""
import os,pathlib,zipfile,hashlib,json,sys,subprocess
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_OS')=='Windows'
assert os.getenv('SOKNA_R186_CI_ONLY')=='YES' and os.getenv('SOKNA_FAULT')=='none'
ref=P.cwd();native=ref/'native-src';scoped=ref/'scoped-fix';temp=P(os.environ['RUNNER_TEMP']).resolve()
sys.path.insert(0,str(scoped/'release-ops/qa-local-public-field-ux-20261202/native-qa-plan'))
import controlled_panel_evidence as policy
base=P(os.environ['SOKNA_BASELINE_ZIP']);target=P(os.environ['SOKNA_CURRENT_QA_ZIP'])
bs='c82eb662b05ec096b6151fdc4e116927aa20eb7a417df514ea57b080acd18e4b'
ts='a5dfd76a0f6e48a6caa5e04e4201b13cb8b26b8e182d7a539e29b578ea8fcaca'
ws='b81af521fb8010fce3f3ff4c34a6946c375f02c9c5c401250bb15b4928827bfd'
bt='538140946bf88eef3cca9450941866890550013b05b18858545c77d98edc9af6'
tt='c1c84398f29469f84f45f0a81f74965b687ae1953b4067b79da854b56728f00e'
assert H(base.read_bytes())==bs and H(target.read_bytes())==ts
old,ow=policy.manifest(base.read_bytes());m,w=policy.manifest(target.read_bytes())
a,b=policy.zmap(ow),policy.zmap(w)
assert policy.tree(a)==bt and policy.tree(b)==tt and H(w)==ws
assert m['supported_baselines']==[{'local':old['targets']['local']}]
assert m['status']=='QA_ONLY_NOT_INSTALL' and not m['for_install'] and not m['production_pass'] and m['signature'] is None
for k in ('requirements','recovery','pre_update_backup_policy','install_plan','dependency_graph','mutation_policy','compatibility'):
 assert old[k]==m[k],k
sql=lambda d:{n:v for n,v in d.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
assert len(sql(a))==94 and len(sql(b))==97 and all(sql(b)[n]==v for n,v in sql(a).items())
assert m['database']['local']['migration_dag']==[
 {'id':'0095_accommodation_itemized_transfers','depends_on':['0094_item_sale_discount'],'sha256':'4c1c02fdfc5aed06bc1f9b97fe1a6c9e14c31dc2328a88aa8b5b0b77990f8b05'},
 {'id':'0096_notification_endpoint_generation','depends_on':['0095_accommodation_itemized_transfers'],'sha256':'c099779d222f50f9a6f729302d8265a88da490e130116523875f13cb6c87bd4f'},
 {'id':'0097_notification_legacy_registration_generation','depends_on':['0096_notification_endpoint_generation'],'sha256':'a4f1881913173aefe72cdee2d18cb8515c89b6351016440555d6d32be71a973a'}]
historical=list((ref/'prior-hh-lab').rglob('*.json'));assert len(historical)==1
raw=historical[0].read_bytes();prior=json.loads(raw)
assert prior['native_ci_run_id']==48772446830 and prior['native_lab_qualified'] and prior['windows_2022']==prior['windows_2025']=='PASS'
assert prior['web_sha256']==H(ow) and not prior['field_install_verified'] and not prior['production_authorized']
assert old['status']=='CONTROLLED_HH_UNIVERSAL_FIELD_ACCEPTANCE_PENDING' and old['qa_notes']['source_approval_pending'] is False
assert old['qa_notes']['lab_native_run_id']==prior['native_ci_run_id'] and not old['qa_notes']['production_deployment_authorized']
q=old['qualification']
assert all(q[k] is True for k in ('business_backup_consistency_real_mariadb','canary','real_mariadb','real_windows','recovery_console_web_down'))
assert all(q[k] is False for k in ('real_public_host','remote_vault_real_host','clean_machine_remote_restore'))
pins={'none':'9286373e2a2536ee85b0229cbee1eab9edfa740007d330c137d15cb53bfe6d10','APACHE_STOPPED':'e688b0828ceab104d48d6b42db3f056ca2fa8557d027ecba51791201a7d38a5f','DATABASE_FORWARD_INTENT':'8a4fbd9fd611a8b573a219ed527c29de086d3afdb934c58870717189672b71aa'}
for fault,pin in pins.items():
 p=ref/'c49-proof'/fault;d=(p/'matrix-receipt.json').read_bytes();assert H(d)==pin
 x=json.loads(d);assert x['fault']==fault and x['status']=='PASS' and x['origin']=='HH' and x['candidate_sha256']==ts and x['origin_tree_sha256']==bt and x['target_tree_sha256']==tt and x['migrations']==(94 if fault=='APACHE_STOPPED' else 97)
 assert x['phase']==('RECOVERED_TO_PREVIOUS_SLOT' if fault=='APACHE_STOPPED' else 'COMMITTED')
 assert all(x[k] for k in ('disposable_only','independent_restore','financial_rows_unchanged','media_witness_unchanged','restored_account_rows_unchanged','component_bridge_only','quarantine_stage_rejected'))
 assert not x['distribution_authorized'] and not x['package_admission_tested'] and not x['actual_panel_activation_tested']
 rawq=(p/'quarantine-admission-receipt.json').read_bytes();assert H(rawq)=='1567b353420216953dbe8050369de5043a370b30a204393d30c755c117ca74b8'
 j=json.loads(rawq);assert j['status']=='PASS' and j['stage_rejected'] and not j['stage_or_sequence_created']
# Preserve accepted normal sender/recovery evidence. Prepare the historical
# independent positive-panel fixture, not a second component execution.
qraw=(ref/'c49-proof/none/c35-quiescence-receipt.json').read_bytes()
draw=(ref/'c49-proof/none/c35-delivery-receipt.json').read_bytes()
assert H(qraw)=='0566712cd2832aee7cd6470c157f4c30363712f9b3fd896445e9ff44127cea89'
assert H(draw)=='e82f99eddc50562874c7740aee0ac74599bc738db452c863bcea1f3960dc2cad'
q2=json.loads(qraw);d2=json.loads(draw)
assert q2['old_sender_active_at_stop_intent'] and q2['old_apache_exit_before_forward'] and q2['old_runtime_lock_released'] and d2['status']=='PASS_ONE_IN_APP_DELIVERY_ACROSS_CUTOVER'
prep=scoped/'release-ops/qa-local-public-field-ux-20261202/scm-ops-c02/next-c21/notification-native-c49.py'
src=prep.read_text()
anchor='from c49_native_worker_witness import attach\ns=attach(s,native)'
assert src.count(anchor)==1
# This preparation is used solely for the separate real panel test. The
# component worker witness has passed; do not repeat or alter its evidence.
exec(compile(src.replace(anchor,'# already-qualified separate component witness'),str(prep),'exec'),{'__file__':str(prep),'__name__':'__main__'})
evidence={'scope':'C49 exact source-byte and historical engine review; disposable lab only','prior_native':H(raw),'component_receipts':pins,'sender_quiescence_sha256':H(qraw),'sender_delivery_sha256':H(draw),'original_qa_sha256':ts,'web_sha256':ws,'source_tree':tt,'maintenance_source':'a72325a1828b019cecdb71d7e72e98c6df0797a0','distribution_authorized':False,'production_authorized':False}
er=policy.J(evidence)
# Parameterize the established controlled envelope policy for the reviewed
# exact origin/target. Its qualification fields refer to the unchanged engine
# capability only. Original QA archive remains immutable and quarantined.
policy.QA=ts;policy.PARENT=bs;policy.WEB=ws;policy.CORE=evidence['maintenance_source']
import inspect
factory=inspect.getsource(policy.controlled_bytes)
assert factory.count('six component receipts')==1
factory=factory.replace('six component receipts','three C49 exact component receipts')
exec(compile(factory,'existing_controlled_ci_policy','exec'),policy.__dict__)
controlled=policy.controlled_bytes(m,w,old,H(er));digest=H(controlled)
actual,aw=policy.manifest(controlled)
assert aw==w and H(target.read_bytes())==ts
assert actual['qa_notes']['operator_install_allowed'] is False and actual['qa_notes']['distribution_authorized'] is False and actual['qa_notes']['controlled_candidate_ci_only'] is True
out=temp/'controlled-panel-private';out.mkdir(exist_ok=False)
p=out/'LOCAL-231HN3-CONTROLLED-NATIVE-LAB-ONLY.zip';p.write_bytes(controlled)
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
print('PASS verified prior engine and exact C49 evidence; temporary controlled lab envelope, not delivery')
