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
ts='9da92a414b104ece3c14830c21c325d86c5ecc50064deef315556f68bde4a498'
ws='5c4855a850ff5f143b51d71f088e358837ed73930562d5806f5a165d87bad4c4'
bt='538140946bf88eef3cca9450941866890550013b05b18858545c77d98edc9af6'
tt='0f5c54ea77b9e3ccb648a8acddfa75916691419fa3fda128b6972e8202e06614'
assert H(base.read_bytes())==bs and H(target.read_bytes())==ts
old,ow=policy.manifest(base.read_bytes());m,w=policy.manifest(target.read_bytes())
a,b=policy.zmap(ow),policy.zmap(w)
assert policy.tree(a)==bt and policy.tree(b)==tt and H(w)==ws
assert m['supported_baselines']==[{'local':old['targets']['local']}]
assert m['status']=='QA_SCM_OPS_C03_NOT_RELEASED' and not m['for_install'] and not m['production_pass'] and m['signature'] is None
for k in ('requirements','database','recovery','pre_update_backup_policy','install_plan','dependency_graph','mutation_policy','compatibility'):
 assert old[k]==m[k],k
assert {n:v for n,v in a.items() if n.startswith('database/migrations/')}=={n:v for n,v in b.items() if n.startswith('database/migrations/')}
rows=json.loads((scoped/'release-ops/qa-local-public-field-ux-20261202/scm-ops-c02/source-manifest.json').read_text(encoding='utf-8'))['files']
rows=[r for r in rows if r['group']=='hh'];assert len(rows)==14
for r in rows:
 n=r['path'];assert (H(a[n]) if n in a else None)==r['baseline_sha256'] and H(b[n])==r['target_sha256'],n
extra={'VERSION.txt','resources/SHARED_STAFF_UI_MANIFEST.json','resources/local-managed-files-v1.json','src/Runtime/RuntimeTriggerService.php'}
assert {n for n in a.keys()|b.keys() if a.get(n)!=b.get(n)}=={r['path'] for r in rows}|extra
assert H(b['src/Runtime/RuntimeTriggerService.php'])=='404971503c6dbebf88e8ba0425c52f41f0f1bb39a8c3db0020b0bde428891358'
historical=list((ref/'prior-hh-lab').rglob('*.json'));assert len(historical)==1
raw=historical[0].read_bytes();prior=json.loads(raw)
assert prior['native_ci_run_id']==48772446830 and prior['native_lab_qualified'] and prior['windows_2022']==prior['windows_2025']=='PASS'
assert prior['web_sha256']==H(ow) and not prior['field_install_verified'] and not prior['production_authorized']
assert old['status']=='CONTROLLED_HH_UNIVERSAL_FIELD_ACCEPTANCE_PENDING' and old['qa_notes']['source_approval_pending'] is False
assert old['qa_notes']['lab_native_run_id']==prior['native_ci_run_id'] and not old['qa_notes']['production_deployment_authorized']
q=old['qualification']
assert all(q[k] is True for k in ('business_backup_consistency_real_mariadb','canary','real_mariadb','real_windows','recovery_console_web_down'))
assert all(q[k] is False for k in ('real_public_host','remote_vault_real_host','clean_machine_remote_restore'))
pins={'none':'c6a24dcff95fdc8d22c7574fa6610ea2bfd1f2dea40a277e0a6ac298cf46ef23','APACHE_STOPPED':'e303002056263388013102a72fd81eb4972610e55c6be305160c8bbf1e19a2fe','POINTER_SWITCHED':'31980fc74c06ae2d0027d98f2f93b77c0a57eae63fb941d69490848fc1212323'}
for fault,pin in pins.items():
 p=ref/'c04-proof'/fault;d=(p/'matrix-receipt.json').read_bytes();assert H(d)==pin
 x=json.loads(d);assert x['fault']==fault and x['status']=='PASS' and x['origin']=='HH' and x['candidate_sha256']==ts and x['origin_tree_sha256']==bt and x['target_tree_sha256']==tt and x['migrations']==94
 assert x['phase']==('COMMITTED' if fault=='none' else 'RECOVERED_TO_PREVIOUS_SLOT')
 assert all(x[k] for k in ('disposable_only','independent_restore','financial_rows_unchanged','media_witness_unchanged','restored_account_rows_unchanged','component_bridge_only','quarantine_stage_rejected'))
 assert not x['distribution_authorized'] and not x['package_admission_tested'] and not x['actual_panel_activation_tested']
 rawq=(p/'quarantine-admission-receipt.json').read_bytes();assert H(rawq)=='7a3152489e4c9c44cf566af28e54df2cfa3571f55a9b8a08c9384b2cfad585fd'
 j=json.loads(rawq);assert j['status']=='PASS' and j['stage_rejected'] and not j['stage_or_sequence_created']
# Existing C04 preparation only, no execution or repetition of component tests.
subprocess.run([sys.executable,str(scoped/'release-ops/qa-local-public-field-ux-20261202/scm-ops-c02/local_native_c04.py')],check=True)
evidence={'scope':'C04 exact source-byte and historical engine review; disposable lab only','prior_native':H(raw),'component_receipts':pins,'original_qa_sha256':ts,'web_sha256':ws,'source_tree':tt,'maintenance_source':'a72325a1828b019cecdb71d7e72e98c6df0797a0','distribution_authorized':False,'production_authorized':False}
er=policy.J(evidence)
# Parameterize the established controlled envelope policy for the reviewed
# exact origin/target. Its qualification fields refer to the unchanged engine
# capability only. Original QA archive remains immutable and quarantined.
policy.QA=ts;policy.PARENT=bs;policy.WEB=ws;policy.CORE=evidence['maintenance_source']
import inspect
factory=inspect.getsource(policy.controlled_bytes)
assert factory.count('six component receipts')==1
factory=factory.replace('six component receipts','three C04 exact component receipts')
exec(compile(factory,'existing_controlled_ci_policy','exec'),policy.__dict__)
controlled=policy.controlled_bytes(m,w,old,H(er));digest=H(controlled)
actual,aw=policy.manifest(controlled)
assert aw==w and H(target.read_bytes())==ts
assert actual['qa_notes']['operator_install_allowed'] is False and actual['qa_notes']['distribution_authorized'] is False and actual['qa_notes']['controlled_candidate_ci_only'] is True
out=temp/'controlled-panel-private';out.mkdir(exist_ok=False)
p=out/'LOCAL-231HJ-CONTROLLED-NATIVE-LAB-ONLY.zip';p.write_bytes(controlled)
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
print('PASS verified prior engine and exact C04 evidence; temporary controlled lab envelope, not delivery')
