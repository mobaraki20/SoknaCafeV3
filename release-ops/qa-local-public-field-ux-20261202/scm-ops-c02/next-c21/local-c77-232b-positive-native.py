"""Exact 232B disposable native lab admission/activation and fault recovery.
Reuse C76 physical fixture and C58 controlled CI policy; original QA remains immutable.
No owner/production/distribution authorization; fault rows are engine recovery only.
"""
import pathlib,os,hashlib,json,zipfile,io,subprocess,inspect
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_OS')=='Windows'
assert os.getenv('RUNNER_ENVIRONMENT')=='github-hosted' and os.getenv('SOKNA_R186_CI_ONLY')=='YES'
origin=os.environ['SOKNA_ORIGIN'];fault=os.environ['SOKNA_FAULT']
cases={('HH','none'),('HN5','none'),('232A','none'),('HH','APACHE_STOPPED'),('HH','DATABASE_FORWARD_INTENT')}
assert (origin,fault) in cases
# Preserve the accepted C76 physical fixture and checks, excluding its refusal-only tail.
fixture=P(__file__).with_name('local-c76-232b-supervisor-native.py')
s=fixture.read_text(encoding='utf-8').split('# Reuse the same native host, but discard all component bridge/activation')[0]
def one(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
s=one(s," and os.getenv('SOKNA_FAULT')=='none'",'')
s=one(s,"assert origin=='HH'","assert origin in ('HH','HN5','232A')")
s=one(s,"matrix=[{'origin':'HH','fault':f} for f in ('none',)]","matrix=[{'origin':origin,'fault':os.environ['SOKNA_FAULT']}]")
exec(compile(s,str(fixture),'exec'))
# Source intake and prior native refusal bind the exact unchanged candidate.
source=list((ref/'source-intake').rglob(sj['source_archive_file']));assert len(source)==1
source_raw=source[0].read_bytes();assert H(source_raw)==sj['source_sha256']
a=policy.zmap(source_raw);b=policy.zmap(w)
assert len(a)==len(b)==640 and set(a)==set(b)
assert {n for n in a if a[n]!=b[n]}==set(sj['metadata_changes'])-{'resources/local-managed-files-v1.json'}
assert policy.tree(b)==tt
prior=(ref/'c76-proof/quarantine-admission-receipt.json').read_bytes();assert H(prior)=='7484096c1141fb7eb5bce65d950b5cf281d2ff232f45c6a92e6a58b0fc0db2e0';q=json.loads(prior)
assert q['package_sha256']==ts and q['preflight_state']=='verified' and q['exact_physical_baseline_verified'] and q['stage_rejected'] and q['stage_reason']=='LEGACY_RELEASE_NOT_QUALIFIED_FOR_INSTALL' and not q['distribution_authorized']
# Use the existing historical engine qualification only, never assert new product or host qualification.
evidence={'scope':'C77 exact 232B source + C76 native negative admission + prior C49 panel/unchanged engine; disposable CI only','prior_native':H(raw),'prior_c49_panel':H(pr),'source_receipt':H(sr),'source_archive_sha256':H(source_raw),'prior_c76_refusal_sha256':H(prior),'original_qa_sha256':ts,'web_sha256':ws,'source_tree':tt,'maintenance_source':'a72325a1828b019cecdb71d7e72e98c6df0797a0','distribution_authorized':False,'production_authorized':False,'origin':origin,'fault':fault}
policy.QA=ts;policy.PARENT=hp;policy.WEB=ws;policy.CORE=evidence['maintenance_source']
factory=inspect.getsource(policy.controlled_bytes)
factory=one(factory,'six component receipts','prior exact engine and C49 panel evidence plus C76 negative admission; 232B native acceptance pending')
exec(compile(factory,'existing_controlled_ci_policy','exec'),policy.__dict__)
controlled=policy.controlled_bytes(m,w,old,H(policy.J(evidence)));digest=H(controlled)
actual,aw=policy.manifest(controlled)
assert aw==w and H(target.read_bytes())==ts and not actual['qa_notes']['operator_install_allowed'] and not actual['qa_notes']['distribution_authorized'] and actual['qa_notes']['controlled_candidate_ci_only']
assert actual['signature']==m['signature'] and actual['targets']==m['targets'] and actual['artifacts']==m['artifacts']
out=temp/'controlled-panel-private';out.mkdir(exist_ok=False)
(out/'LOCAL-232B-CONTROLLED-NATIVE-LAB-ONLY.zip').write_bytes(controlled)
# Restore the C58 canonical coordinator harness. Normal rows exercise the actual panel;
# fault rows use actual stage + lower-level engine crash/recover (not panel fault proof).
h=subprocess.check_output(['git','show','HEAD:qa/checkpoint61/BridgeHarness.cs'],cwd=ref)
assert hashlib.sha1(b'blob '+str(len(h)).encode()+b'\0'+h).hexdigest()=='2f9dcd13100f9516cf7b0ef87b40f828d5999763'
s=h.decode();anchor='var paths=new MaintenancePaths(Path.Combine(root,"Maintenance"));'
s=one(s,anchor,'if(!root.StartsWith(Path.GetFullPath(Environment.GetEnvironmentVariable("RUNNER_TEMP")!)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new InvalidOperationException("DISPOSABLE_ROOT_REQUIRED");\n'+anchor)
assert s.count('"0.3.27","0.3.27"')==2
s=s.replace('"0.3.27","0.3.27"','"0.3.31","0.3.31"')
(native/'qa/sokna-r186/R186Harness.cs').write_text(s,encoding='utf-8')
p0=temp/'native-matrix.ps1';s=p0.read_text()
s=one(s," Run $harness (@('qa-bridge-stage')+$args+@((Join-Path $lab 'exact-target-web')))"," Run $harness (@('prepare')+$args)")
s=one(s,"    Run $harness (@('activate')+$args)","    Run $harness (@('panel-activate')+$args)")
s=one(s,'python packaging/windows/release-gates/check_local_release_set.py $pack','python packaging/windows/release-gates/check_local_release_set.py $pack --require-installable')
assert ts in s;s=s.replace(ts,digest)
s=one(s,'package_admission_tested=$false;component_bridge_only=$true','package_admission_tested=$true;component_bridge_only=($fault-ne\'none\')')
s=one(s,'actual_panel_activation_tested=$false;quarantine_stage_rejected=$true','actual_panel_activation_tested=($fault-eq\'none\');quarantine_stage_rejected=$false')
p0.write_text(s,encoding='utf-8')
evidence.update(controlled_sha256=digest,original_quarantine_unchanged=True,actual_panel_activation_tested=False)
(temp/'controlled-envelope-receipt.json').write_bytes(policy.J(evidence))
print('C77 prepared exact controlled disposable lab; native activation/recovery not yet tested')
