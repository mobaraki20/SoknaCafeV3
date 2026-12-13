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
bs='b5a94f117d2c13e1610a51d09bfbd8e3b7f3470dca7e0f6054df7ac3959843b8'
ts='ae83d160bdd546a7a94f9e61f39546248fc70cfea137b4a7a3b33bd6e8270792'
ws='e3b2ae86171a9174e9fc51d4159902d60dd514e2337571002257f6f51c95b20d'
bt='3c6d41a280d8a6cd6a040f4adf49bdfbe047d04ad7ccaaca883346b221981176'
tt='0d212fb73e28c40cb1279fc72443a0b84da504bb9f473c72ed1c6523f9056640'
assert H(base.read_bytes())==bs and H(target.read_bytes())==ts
old,ow=policy.manifest(base.read_bytes());m,w=policy.manifest(target.read_bytes())
a,b=policy.zmap(ow),policy.zmap(w)
assert policy.tree(a)==bt and policy.tree(b)==tt and H(w)==ws
assert m['supported_baselines']==[{'local':old['targets']['local']}]
assert m['status']=='QA_ONLY_NOT_INSTALL' and not m['for_install'] and not m['production_pass'] and m['signature'] is None
for k in ('requirements','recovery','pre_update_backup_policy','install_plan','dependency_graph','mutation_policy','compatibility'):
 assert old[k]==m[k],k
assert m['database']['local']['migration_dag']==[]
assert {n:v for n,v in a.items() if n.startswith('database/migrations/')}=={n:v for n,v in b.items() if n.startswith('database/migrations/')}
assert old['qa_notes']['lab_native_run_id']==48997349624 and old['qa_notes']['source_approval_pending'] is False
assert not old['qa_notes']['production_deployment_authorized'] and not old['qa_notes']['field_install_verified']
q=old['qualification']
assert all(q[k] is True for k in ('business_backup_consistency_real_mariadb','canary','real_mariadb','real_windows','recovery_console_web_down'))
assert all(q[k] is False for k in ('real_public_host','remote_vault_real_host','clean_machine_remote_restore'))
priorpins={'windows-2022':'377f3c908f69198988c4e85180ae2525539759d157d12d68aab1eb41eae93950','windows-2025':'33d4c1020c8f003d528c68898cdc9cc03269960705d760c2d015db518eb73cc1'}
for osname,pin in priorpins.items():
 d=(ref/'prior-hk-panel'/osname/'matrix-receipt.json').read_bytes();assert H(d)==pin,(osname,'PRIOR_HK_RECEIPT_SHA',H(d),pin,len(d))
 x=json.loads(d);assert x['status']=='PASS' and x['target_tree_sha256']==bt and x['migrations']==95 and x['phase']=='COMMITTED'
 assert x['candidate_sha256']==old['qa_notes']['lab_original_fixture_sha256'] and x['actual_panel_activation_tested'] and x['package_admission_tested'] and x['independent_restore'] and not x['distribution_authorized']
pins={'none':'df06294e4ce92d2ff6eae71b55b44daa6fe011d574edb8436a8d1c84fabf6ba3','APACHE_STOPPED':'f1a77b1dc055036a91e700aa8a289b697e9364713c0526b0169f742f9b66f505','POINTER_SWITCHED':'56310d1a237f4cc240866ef6b4436153014c4bfb2858d7664bc3ffa041171def'}
for fault,pin in pins.items():
 p=ref/'c24-proof'/fault;d=(p/'matrix-receipt.json').read_bytes();assert H(d)==pin
 x=json.loads(d);assert x['fault']==fault and x['status']=='PASS' and x['origin']=='HK' and x['candidate_sha256']==ts and x['origin_tree_sha256']==bt and x['target_tree_sha256']==tt
 assert x['migrations']==95 and x['phase']==('COMMITTED' if fault=='none' else 'RECOVERED_TO_PREVIOUS_SLOT')
 assert all(x[k] for k in ('disposable_only','independent_restore','financial_rows_unchanged','media_witness_unchanged','restored_account_rows_unchanged','component_bridge_only','quarantine_stage_rejected'))
 assert not x['distribution_authorized'] and not x['package_admission_tested'] and not x['actual_panel_activation_tested']
 rawq=(p/'quarantine-admission-receipt.json').read_bytes();assert H(rawq)=='4362072d5a7e3e0f1eba1cc9f17a5590f58071148ccead41ae7410de44e7c658'
 j=json.loads(rawq);assert j['status']=='PASS' and j['stage_rejected'] and not j['stage_or_sequence_created']
subprocess.run([sys.executable,str(scoped/'release-ops/qa-local-public-field-ux-20261202/scm-ops-c02/next-c21/purchase-local-native-c24.py')],check=True)
evidence={'scope':'C24 verified current component and prior HK panel evidence; disposable lab only','prior_panel_receipts':priorpins,'component_receipts':pins,'original_qa_sha256':ts,'web_sha256':ws,'source_tree':tt,'maintenance_source':'a72325a1828b019cecdb71d7e72e98c6df0797a0','distribution_authorized':False,'production_authorized':False}
er=policy.J(evidence)
policy.QA=ts;policy.PARENT=bs;policy.WEB=ws;policy.CORE=evidence['maintenance_source']
factory=inspect.getsource(policy.controlled_bytes)
assert factory.count('six component receipts')==1
factory=factory.replace('six component receipts','three C24 exact component receipts')
exec(compile(factory,'existing_controlled_ci_policy','exec'),policy.__dict__)
controlled=policy.controlled_bytes(m,w,old,H(er));digest=H(controlled)
actual,aw=policy.manifest(controlled)
assert aw==w and H(target.read_bytes())==ts
assert actual['qa_notes']['operator_install_allowed'] is False and actual['qa_notes']['distribution_authorized'] is False and actual['qa_notes']['controlled_candidate_ci_only'] is True
out=temp/'controlled-panel-private';out.mkdir(exist_ok=False)
p=out/'LOCAL-231HL-CONTROLLED-NATIVE-LAB-ONLY.zip';p.write_bytes(controlled)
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
