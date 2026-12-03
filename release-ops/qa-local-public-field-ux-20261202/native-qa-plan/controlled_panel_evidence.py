#!/usr/bin/env python3
"""Reuse verified historical engine qualification for controlled CI panel QA only.
This is the existing controlled-envelope policy, not production release approval.
The original quarantine ZIP is immutable. No product, Maintenance gate or trust policy changes.
"""
import argparse, hashlib, io, json, os, pathlib, zipfile
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda x:(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
PARENT='97afd01e545c12ca072f2ffe6aae6ab9924c40cf3716070694e67f3f8e2fdc2c'
QA='64cc46dab1d6fc309e3e5a0912f7e48b1134f4b57818bcbd50c5d020ae191a2d'
WEB='386b5d05e94c7515e04bea47c80a65463ed475507179bbd7d3b3697367384b86'
GF='5cbff0e01129ae2c3bc2d4c3b5d55e5a42157f036923c95bbdeafbcf4424ecda'
HB='25bfd1ba2bb00bdbf0ebbdb3f6c9690ef8d2e368c1f778be779bb5f7c6a854cf'
CORE='d4bf92845de03dbf781510deb34d313fe7b09724'
TARGET='902a0ad77b7b1287767cad491b813fda8b9c48d28228af1269cfe4725856255b'
OLD_TREE='e4aac3bd0bae5f3116ea8f09b65b3deac817f2b2d9e3969e711f20c51406f520'
ORIGINS={'HB':'55a51530640f8805910efa22738dfaa8c8d16abc7ca8606c302e339878ec01a0','GF':'490820289c26865a82485fff0760203d0201052cae143a010a55b877082c3e36'}
META={'VERSION.txt','resources/release-identity-v1.json','resources/build-provenance.json','resources/SHARED_STAFF_UI_MANIFEST.json'}
CHANGED={'public/assets/subscribers-workspace.js','public/assets/system-diagnostics.js','src/Domain/PublicEdge/PublicEdgePublisherService.php'}
CASES={('HB','none'):('COMMITTED',94),('HB','APACHE_STOPPED'):('RECOVERED_TO_PREVIOUS_SLOT',94),('HB','POINTER_SWITCHED'):('RECOVERED_TO_PREVIOUS_SLOT',94),('GF','none'):('COMMITTED',94),('GF','APACHE_STOPPED'):('RECOVERED_TO_PREVIOUS_SLOT',93),('GF','DATABASE_FORWARD_INTENT'):('COMMITTED',94)}
def need(ok,why):
    if not ok: raise ValueError(why)
def zmap(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        need(len(z.namelist())==len(set(z.namelist())) and z.testzip() is None,'ZIP_INTEGRITY')
        return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}
def tree(d):return H(''.join(n+'\0'+H(b)+'\n' for n,b in sorted(d.items())).encode())
def manifest(raw):
    z=zmap(raw);need(set(z)=={'release-set.json','artifacts/local/web.zip'},'OUTER_LAYOUT');return json.loads(z['release-set.json']),z['artifacts/local/web.zip']
def recorded(row):
    raw=row['utf8'].encode();need(H(raw)==row['sha256'],'RECEIPT_SHA');return json.loads(raw.decode('utf-8-sig'))
def verify(parent,qa,evidence,origin=None,base=None):
    need(H(parent)==PARENT and H(qa)==QA,'FROZEN_OUTER_SHA')
    old,ow=manifest(parent);m,w=manifest(qa);a,b=zmap(ow),zmap(w)
    need(H(w)==WEB and tree(a)==OLD_TREE and tree(b)==TARGET and len(a)==len(b)==629,'WEB_IDENTITY')
    need(set(a)==set(b) and {n for n in a if a[n]!=b[n]}==META|CHANGED,'FUNCTIONAL_SCOPE')
    need(sum(n.startswith('database/migrations/') and n.endswith('.sql') for n in b)==94,'MIGRATION_SCOPE')
    for k in ('requirements','database','recovery','pre_update_backup_policy','install_plan','dependency_graph','supported_baselines','mutation_policy','compatibility'):
        need(old[k]==m[k],'CONTRACT_DRIFT:'+k)
    need(m['for_install'] is False and m['production_pass'] is False and m['signature'] is None and m['status']=='QA_ONLY_NOT_INSTALL','QUARANTINE_REQUIRED')
    need(old['status']=='CONTROLLED_CAFE_OPERATOR_FIELD_ACCEPTANCE_PENDING' and old['for_install'] is True and old['production_pass'] is True and old['qa_notes']['operator_install_allowed'] is False and old['qa_notes']['field_install_verified'] is False,'HISTORICAL_CONTROLLED_SCOPE')
    need(evidence['scope']=='HISTORICAL_ENGINE_ONLY_AND_EXACT_CURRENT_COMPONENT_PROOF' and evidence['distribution_authorized'] is False and evidence['maintenance_source']==CORE,'EVIDENCE_SCOPE')
    q=old['qualification'];need(q==evidence['historical_qualification'],'HISTORICAL_QUALIFICATION_DRIFT')
    required=('business_backup_consistency_real_mariadb','canary','real_mariadb','real_windows','recovery_console_web_down')
    need(all(q[k] is True for k in required) and q['failure_matrix_cases_required']>=80 and bool(q['failure_matrix_id']),'INHERITED_ENGINE_QUALIFICATION')
    need(all(q[k] is False for k in ('real_public_host','remote_vault_real_host','clean_machine_remote_restore')),'NO_PUBLIC_OR_FIELD_QUALIFICATION')
    home=recorded(evidence['historical_home_receipt']);need(home['status']=='CONTROLLED_HOME_CANARY_READY' and home['package_sha256']==GF and home['scope']=='HOME_ONLY' and home['cafe_production_approved'] is False and len(home['native_panel_cases'])==8,'HISTORICAL_HOME_PROOF')
    need(all(x['status']=='PASS' and x['candidate_sha256']==GF and x['panel_activation_tested'] is True and x['package_admission_tested'] is True and x['independent_restore'] is True and x['distribution_authorized'] is False for x in home['native_panel_cases']),'HISTORICAL_HOME_PANEL_ROWS')
    restore=recorded(evidence['historical_restore_receipt']);need(restore['result']=='PASS' and all(restore[k] is True for k in ('consistent_single_transaction_dump','tampered_backup_rejected','independent_restore_verified','source_unchanged_by_restore')) and restore['real_production_backup_qualified'] is False,'HISTORICAL_RESTORE')
    cycles=recorded(evidence['historical_windows_receipt']);need(len(cycles)==12 and all(x['status']=='PASS' for x in cycles),'HISTORICAL_WINDOWS_CYCLES')
    for side in ORIGINS:
        r=recorded(evidence['predecessor_panels'][side]['matrix']);s=recorded(evidence['predecessor_panels'][side]['source'])
        need(r['status']=='PASS' and r['candidate_sha256']==PARENT and r['target_tree_sha256']==OLD_TREE and r['origin']==side and r['origin_tree_sha256']==ORIGINS[side] and r['fault']=='none' and r['phase']=='COMMITTED' and r['migrations']==94 and all(r[k] is True for k in ('package_admission_tested','panel_activation_tested','independent_restore','disposable_only')) and r['actual_field_host'] is False and r['distribution_authorized'] is False,'PREDECESSOR_PANEL')
        need(s['source_ref']==CORE and s['exact_source_bytes'] is True and s['source_files']==89 and s['actual_host'] is False,'PREDECESSOR_CORE')
    seen=set()
    for row in evidence['current_bridge']:
        r=recorded(row['matrix']);a0=recorded(row['admission']);s=recorded(row['source']);key=(r['origin'],r['fault']);need(key in CASES and key not in seen,'CURRENT_CASE');seen.add(key)
        phase,ledger=CASES[key];need(r['status']=='PASS' and r['candidate_sha256']==QA and r['target_tree_sha256']==TARGET and r['origin_tree_sha256']==ORIGINS[key[0]] and r['phase']==phase and r['migrations']==ledger and r['independent_restore'] is True and r['component_bridge_only'] is True and r['distribution_authorized'] is False and r['actual_panel_activation_tested'] is False,'CURRENT_BRIDGE_PROOF')
        need(a0['status']=='PASS' and a0['package_sha256']==QA and a0['stage_rejected'] is True and a0['stage_or_sequence_created'] is False and a0['distribution_authorized'] is False,'CURRENT_QUARANTINE_PROOF')
        need(s['source_ref']==CORE and s['source_files']==89 and s['exact_source_bytes'] is True and s['actual_host'] is False,'CURRENT_ENGINE_PROOF')
    need(seen==set(CASES),'CURRENT_MATRIX_INCOMPLETE')
    if origin:
        need(origin in ORIGINS and H(base)=={'HB':HB,'GF':GF}[origin],'BASE_SHA')
        bm,bw=manifest(base);need(bm['targets']['local']['managed_tree_sha256']==ORIGINS[origin] and bm['qualification']==q and bm['requirements']==m['requirements'],'BASE_HISTORICAL_ENGINE_CONTRACT')
        need(any(row['local']==bm['targets']['local'] for row in m['supported_baselines']),'BASE_EXACT_IDENTITY')
    return m,w,old

def controlled_bytes(m,w,old,evidence_sha):
    # Preserve the already-qualified historical engine envelope semantics used
    # by the existing checkpoint84 controlled QA recipe. This is not a change
    # to the quarantined archive, and cannot authorize distribution or a host.
    import copy
    c=copy.deepcopy(m)
    for k in ('for_install','production_pass','qualification','status'):
        c[k]=copy.deepcopy(old[k])
    c['qa_notes'].update(scope='CONTROLLED_CAFE_OPERATOR_ONLY_FIELD_ACCEPTANCE_PENDING',
        operator_install_allowed=False,cafe_production_approved=False,field_install_verified=False,
        controlled_candidate_ci_only=True,distribution_authorized=False,
        qualification_scope='Historical unchanged Maintenance engine qualification, exact current Web and six component receipts. Controlled disposable normal panel QA only. No new field or production approval.',
        original_quarantine_sha256=QA,prior_controlled_panel_sha256=PARENT,
        current_web_sha256=WEB,maintenance_core_ref=CORE,evidence_sha256=evidence_sha,
        installation='DISPOSABLE CI ONLY; NO DISTRIBUTION; NO HOST INSTALLATION AUTHORIZATION')
    need(c['signature'] is None and c['targets']==m['targets'] and c['artifacts']==m['artifacts'] and c['supported_baselines']==m['supported_baselines'],'CONTROLLED_IDENTITY_DRIFT')
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted({'release-set.json':J(c),'artifacts/local/web.zip':w}.items()):
            info=zipfile.ZipInfo(n,(2026,12,4,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.create_system=3;info.external_attr=0o100644<<16;z.writestr(info,b)
    raw=out.getvalue();actual,web=manifest(raw);need(web==w and actual==c,'CONTROLLED_ROUNDTRIP')
    return raw

CONTROLLED_FILE='LOCAL-231HF-CONTROLLED-PANEL-CANDIDATE-QA-ONLY.zip'

def prepare_ci(parent,qa,evidence_path,base,origin,reference,native,expected):
    import re,subprocess,sys
    from prepare_local_native_bridge import immutable,change,load
    need(os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_OS')=='Windows' and os.environ.get('SOKNA_R186_CI_ONLY')=='YES','DISPOSABLE_CI_ONLY')
    need(os.environ.get('SOKNA_FAULT')=='none','ONLY_REMAINING_NORMAL_PANEL_CASES')
    loaded=load();plan,receipt,params,origins,catalog,matrix=loaded
    need(origin in origins and os.environ.get('SOKNA_ORIGIN')==origin and os.environ.get('SOKNA_BASE_LEDGER')==str(catalog[origin]['ledger']),'ORIGIN_CASE')
    evraw=evidence_path.read_bytes();m,w,old=verify(parent.read_bytes(),qa.read_bytes(),json.loads(evraw),origin,base.read_bytes())
    raw=controlled_bytes(m,w,old,H(evraw));digest=H(raw);need(digest==expected,'CONTROLLED_OUTER_SHA_DRIFT')
    root=P(os.environ['RUNNER_TEMP']).resolve();out=root/'controlled-panel-private';need(not out.exists(),'CONTROLLED_TEMP_ALREADY_EXISTS');out.mkdir()
    target=out/CONTROLLED_FILE;target.write_bytes(raw)
    s=immutable(reference,'qa/factory/prepare_checkpoint84_native.py','960dad0c96182d833a52f88d3f6b1934f4aca4d1')
    a=s.index('origins={');b=s.index('origin=os.environ["SOKNA_ORIGIN"]',a)
    s=s[:a]+'origins='+repr({k:(catalog[k]['sha256'],origins[k]['managed_tree_sha256']) for k in origins})+'\n'+s[b:]
    for before,after in [
        ("assert target.name=='LOCAL-231GG-CONTROLLED-HOME-CANARY.zip'",'assert target.name=='+repr(CONTROLLED_FILE)+' and H(target.read_bytes())=='+repr(digest)),
        ("assert H(web)=='2c14b241a3cddf5f1d436144691555b11a97ccc31b4d08b2ea8f8d92f04e3aa6'",'assert H(web)=='+repr(WEB)),
        ('CONTROLLED_HOME_CANARY_FIELD_ACCEPTANCE_PENDING','CONTROLLED_CAFE_OPERATOR_FIELD_ACCEPTANCE_PENDING'),
        ('CONTROLLED_HOME_CANARY_ONLY_NOT_CAFE_PRODUCTION_APPROVAL','CONTROLLED_CAFE_OPERATOR_ONLY_FIELD_ACCEPTANCE_PENDING'),
        ('CONTROLLED_HOME_EXACT_OUTER_QA_ONLY','CONTROLLED_CURRENT_EXACT_OUTER_CI_ONLY'),
        ("$wantLedger=if($forward){'93'}","$wantLedger=if($forward){'"+str(params['migration_count'])+"'}"),
        ("$env:SOKNA_ORIGIN -notin @('GE','GF')","$env:SOKNA_ORIGIN -eq 'GF'")]:
        s=change(s,before,after)
    compile(s,'generated_controlled_panel.py','exec')
    gen=reference/'qa/factory/prepare_current_controlled.py';gen.write_text(s,encoding='utf-8')
    harness=immutable(reference,'qa/checkpoint61/BridgeHarness.cs','2f9dcd13100f9516cf7b0ef87b40f828d5999763')
    # Only normal panel mode; no component-stage command invoked by this runner.
    harness=change(harness,'var paths=new MaintenancePaths(Path.Combine(root,"Maintenance"));','if(!root.StartsWith(Path.GetFullPath(Environment.GetEnvironmentVariable("RUNNER_TEMP")!)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new InvalidOperationException("DISPOSABLE_ROOT_REQUIRED");\nvar paths=new MaintenancePaths(Path.Combine(root,"Maintenance"));')
    (native/'qa/sokna-r186/R186Harness.cs').write_text(harness,encoding='utf-8')
    env=dict(os.environ,SOKNA_CURRENT_QA_ZIP=str(target),SOKNA_MATRIX_TARGET_ZIP=str(target))
    subprocess.run([sys.executable,str(gen)],cwd=reference,env=env,check=True)
    r={'status':'CONTROLLED_QA_OUTER_PREPARED_PENDING_ACTUAL_PANEL','quarantine_sha256':QA,'web_sha256':WEB,'controlled_sha256':digest,'evidence_sha256':H(evraw),'maintenance_source':CORE,'origin':origin,'original_quarantine_unchanged':H(qa.read_bytes())==QA,'historical_engine_evidence_reused':True,'actual_panel_activation_tested':False,'production_authorized':False,'distribution_authorized':False,'field_install_verified':False}
    (root/'controlled-envelope-receipt.json').write_bytes(J(r))
    print('PASS controlled outer prepared from reviewed historical engine evidence; no distribution',digest)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('parent',type=P);ap.add_argument('qa',type=P);ap.add_argument('evidence',type=P);ap.add_argument('--base',type=P);ap.add_argument('--origin',choices=['HB','GF']);ap.add_argument('--receipt',type=P);ap.add_argument('--preview-controlled-sha',action='store_true');ap.add_argument('--ci-prepare',action='store_true');ap.add_argument('--reference-root',type=P);ap.add_argument('--native-root',type=P);ap.add_argument('--expected-controlled-sha');a=ap.parse_args()
    need(bool(a.base)==bool(a.origin),'ORIGIN_ARGS');
    if a.ci_prepare:
        need(a.base and a.reference_root and a.native_root and a.expected_controlled_sha,'CI_ARGS')
        return prepare_ci(a.parent,a.qa,a.evidence,a.base,a.origin,a.reference_root.resolve(),a.native_root.resolve(),a.expected_controlled_sha)
    m,w,old=verify(a.parent.read_bytes(),a.qa.read_bytes(),json.loads(a.evidence.read_bytes()),a.origin,a.base.read_bytes() if a.base else None)
    result={'status':'PASS_EVIDENCE_REUSE_REVIEW_ONLY','current_web_sha256':H(w),'quarantine_sha256':QA,'predecessor_sha256':PARENT,'maintenance_source':CORE,'unchanged_contract':True,'unchanged_sql':94,'historical_engine_evidence_reused':True,'current_bridge_cases':6,'remaining_normal_panel_cases':['HB','GF'],'distribution_authorized':False,'production_authorized':False,'field_install_verified':False,'new_controlled_outer_created':False,'note':'Historical engine qualification only. No current production qualification or release authorization inferred.'}
    if a.preview_controlled_sha:
        result['expected_controlled_sha256']=H(controlled_bytes(m,w,old,H(a.evidence.read_bytes())))
        result['controlled_sha_preview_only']=True
    if a.receipt:a.receipt.write_bytes(J(result))
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
