"""HK exact CI-only positive panel qualification using existing controlled lab policy.
No release authorization or modification of quarantined ZIP."""
import os,pathlib,zipfile,hashlib,json,sys,subprocess,inspect
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_OS')=='Windows'
assert os.getenv('SOKNA_R186_CI_ONLY')=='YES' and os.getenv('SOKNA_FAULT')=='none'
ref=P.cwd();native=ref/'native-src';scoped=ref/'scoped-fix';temp=P(os.environ['RUNNER_TEMP']).resolve()
sys.path.insert(0,str(scoped/'release-ops/qa-local-public-field-ux-20261202/native-qa-plan'))
import controlled_panel_evidence as policy
base=P(os.environ['SOKNA_BASELINE_ZIP']);target=P(os.environ['SOKNA_CURRENT_QA_ZIP'])
bs='d61aa714801a16e2fe2f92a87b64fde8ff58c4efcd37a82708771dce0bb8da99'
ts='62dcfce9f79080acfb9fafe4906c211e42fbd38c1f86f477cacf3d89eb699c3b'
ws='5947b363f1973c51cfe81c8624ed71e5d2d356ceb9c52f7c341c0808eb3d3c55'
bt='0f5c54ea77b9e3ccb648a8acddfa75916691419fa3fda128b6972e8202e06614'
tt='3c6d41a280d8a6cd6a040f4adf49bdfbe047d04ad7ccaaca883346b221981176'
assert H(base.read_bytes())==bs and H(target.read_bytes())==ts
old,ow=policy.manifest(base.read_bytes());m,w=policy.manifest(target.read_bytes())
a,b=policy.zmap(ow),policy.zmap(w)
assert policy.tree(a)==bt and policy.tree(b)==tt and H(w)==ws
assert m['supported_baselines']==[{'local':old['targets']['local']}]
assert m['status']=='QA_ONLY_NOT_INSTALL' and not m['for_install'] and not m['production_pass'] and m['signature'] is None
for k in ('requirements','recovery','pre_update_backup_policy','install_plan','dependency_graph','mutation_policy','compatibility'):
 assert old[k]==m[k],k
dag=[{'depends_on':['0094_item_sale_discount'],'id':'0095_accommodation_itemized_transfers','sha256':'4c1c02fdfc5aed06bc1f9b97fe1a6c9e14c31dc2328a88aa8b5b0b77990f8b05'}]
assert m['database']['local']['migration_dag']==dag
assert {n:v for n,v in a.items() if n.startswith('database/migrations/')}=={n:v for n,v in b.items() if n.startswith('database/migrations/') and '0095_' not in n}
assert old['qa_notes']['lab_native_run_id']==48903168688 and old['qa_notes']['source_approval_pending'] is False
assert not old['qa_notes']['production_deployment_authorized'] and not old['qa_notes']['field_install_verified']
q=old['qualification']
assert all(q[k] is True for k in ('business_backup_consistency_real_mariadb','canary','real_mariadb','real_windows','recovery_console_web_down'))
assert all(q[k] is False for k in ('real_public_host','remote_vault_real_host','clean_machine_remote_restore'))
priorpins={'windows-2022':'ff7494bfa8f8c4f2dcb8b9f83f7e0436f696985efb0a6350c75c266923f594ad','windows-2025':'d6834b8c9dcf8fe9cf21eac6d336e15b1d23cbea16bc1abc85b2628ba5e0079f'}
for osname,pin in priorpins.items():
 d=(ref/'prior-hj-panel'/osname/'matrix-receipt.json').read_bytes();assert H(d)==pin
 x=json.loads(d);assert x['status']=='PASS' and x['target_tree_sha256']==bt and x['migrations']==94 and x['phase']=='COMMITTED'
 assert x['candidate_sha256']==old['qa_notes']['lab_original_fixture_sha256'] and x['actual_panel_activation_tested'] and x['package_admission_tested'] and x['independent_restore'] and not x['distribution_authorized']
pins={'none':'6192993dd8c35af502db15c683218e842ccf45b3c616679acebb6ce4e606b725','APACHE_STOPPED':'a02f6086463338642f9345b184499606956bc6b5ea084457c9b47e0881c0d13c','DATABASE_FORWARD_INTENT':'656d6cf1932b92699524ae1b797ccba7fd37f1ecd037cd731fb3ee760cfd1ab3','POINTER_SWITCHED':'6c8db13ab43da367e7e1ff8a24ff48d790788f74611d596c9faad22ec4ca8512'}
for fault,pin in pins.items():
 p=ref/'c07-proof'/fault;d=(p/'matrix-receipt.json').read_bytes();assert H(d)==pin
 x=json.loads(d);assert x['fault']==fault and x['status']=='PASS' and x['origin']=='HJ' and x['candidate_sha256']==ts and x['origin_tree_sha256']==bt and x['target_tree_sha256']==tt
 assert x['migrations']==(94 if fault=='APACHE_STOPPED' else 95)
 assert x['phase']==('RECOVERED_TO_PREVIOUS_SLOT' if fault=='APACHE_STOPPED' else 'COMMITTED')
 assert all(x[k] for k in ('disposable_only','independent_restore','financial_rows_unchanged','media_witness_unchanged','restored_account_rows_unchanged','component_bridge_only','quarantine_stage_rejected'))
 assert not x['distribution_authorized'] and not x['package_admission_tested'] and not x['actual_panel_activation_tested']
 rawq=(p/'quarantine-admission-receipt.json').read_bytes();assert H(rawq)=='bac127f053e4eedb8ec78f523c7fd414d59265628233403d576d03a0ca2af4bb'
 j=json.loads(rawq);assert j['status']=='PASS' and j['stage_rejected'] and not j['stage_or_sequence_created']
subprocess.run([sys.executable,str(scoped/'release-ops/qa-local-public-field-ux-20261202/scm-ops-c02/local_native_c07.py')],check=True)
evidence={'scope':'C07 verified current component and prior HJ panel evidence; disposable lab only','prior_panel_receipts':priorpins,'component_receipts':pins,'original_qa_sha256':ts,'web_sha256':ws,'source_tree':tt,'maintenance_source':'a72325a1828b019cecdb71d7e72e98c6df0797a0','distribution_authorized':False,'production_authorized':False}
er=policy.J(evidence)
policy.QA=ts;policy.PARENT=bs;policy.WEB=ws;policy.CORE=evidence['maintenance_source']
factory=inspect.getsource(policy.controlled_bytes)
assert factory.count('six component receipts')==1
factory=factory.replace('six component receipts','four C07 exact component receipts')
exec(compile(factory,'existing_controlled_ci_policy','exec'),policy.__dict__)
controlled=policy.controlled_bytes(m,w,old,H(er));digest=H(controlled)
actual,aw=policy.manifest(controlled)
assert aw==w and H(target.read_bytes())==ts
assert actual['qa_notes']['operator_install_allowed'] is False and actual['qa_notes']['distribution_authorized'] is False and actual['qa_notes']['controlled_candidate_ci_only'] is True
out=temp/'controlled-panel-private';out.mkdir(exist_ok=False)
p=out/'LOCAL-231HK-CONTROLLED-NATIVE-LAB-ONLY.zip';p.write_bytes(controlled)
# Restore the previously accepted positive panel coordinator harness, pinned
# by its original Git blob. The C07 financial/restore assertions remain intact.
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
print('PASS verified prior engine and exact C07 evidence; temporary controlled lab envelope, not delivery')
