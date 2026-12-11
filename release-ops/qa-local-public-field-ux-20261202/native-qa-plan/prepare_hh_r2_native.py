#!/usr/bin/env python3
"""Exact 231HH R2 Windows lab replay + existing panel runner adapter.

No production release or operator distribution is authorized. The temporary
positive-test envelope borrows a *historically tested* Local-only qualification
shape solely to execute the engine in a disposable Windows/MariaDB lab; it is
NOT evidence that the new HH release already earned those claims.
"""
import os, io, json, zipfile, pathlib, hashlib, copy, sys, subprocess
P = pathlib.Path
H = lambda b: hashlib.sha256(b).hexdigest()
J = lambda x: (json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n').encode()
HB = '25bfd1ba2bb00bdbf0ebbdb3f6c9690ef8d2e368c1f778be779bb5f7c6a854cf'
HH_OLD = 'dffb836bbedaab3b8004870cf6885d8fcb568d46616cdbbe962e4b124c7820a7'
HH_R2 = 'f666e8bebc90b6068a8743feba0a490f7e222e05cfa3a1dac3535a6656e12d64'
WEB = '22cccef53e3f73167a357da07dabfaefeb7d4574c2f81717009b25104290d47a'
BASE_TREE = '55a51530640f8805910efa22738dfaa8c8d16abc7ca8606c302e339878ec01a0'
TARGET_TREE = '6e75b7bb2b6ba2a466221deef688a5a316a928daeb8c2685f29192e2997c0b19'
VERSION = '3.0.0-g6.2-workspace.231hh-n06-correction-qa-20261207'
ROOT = P(os.environ['RUNNER_TEMP'])
OUT = ROOT / 'hh-r2-private'

def require(ok, code):
    if not ok: raise RuntimeError(code)

def zipbytes(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, b in sorted(files.items()):
            info = zipfile.ZipInfo(n, (2026,12,4,0,0,0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, b)
    return out.getvalue()

def read_outer(blob):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        names = z.namelist()
        require(len(names) == 2 and set(names) == {'release-set.json','artifacts/local/web.zip'} and z.testzip() is None,'INVALID_OUTER')
        return json.loads(z.read('release-set.json')), z.read('artifacts/local/web.zip')

def source(root, name, sha):
    files = list(root.rglob(name))
    require(len(files)==1,'EXACTLY_ONE_'+name)
    b=files[0].read_bytes()
    require(H(b)==sha,'PIN_MISMATCH_'+name)
    return b

def main():
    require(os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_OS')=='Windows','DISPOSABLE_WINDOWS_ONLY')
    require(not OUT.exists(),'EXISTING_LAB_OUTPUT')
    OUT.mkdir()
    hb = source(P('hb-artifact'), 'LOCAL-231HB-CONTROLLED-CANDIDATE-QA-ONLY.zip', HB)
    hh = source(P('hh-artifact'), 'LOCAL-231HH-UPDATE-QA-NOT-INSTALL.zip', HH_OLD)
    hb_manifest, hb_web = read_outer(hb)
    old, web = read_outer(hh)
    require(H(web)==WEB and len(web)==9534287,'EXACT_HH_WEB_INPUT')
    require(old['targets']['local']['managed_tree_sha256']==TARGET_TREE,'TARGET_TREE')
    require(old['supported_baselines'][0]['local']['managed_tree_sha256']==BASE_TREE and len(old['supported_baselines'])==1,'EXACT_HB_BASELINE')
    require(hb_manifest['targets']['local']['managed_tree_sha256']==BASE_TREE,'SOURCE_TARGET_MISMATCH')
    require(old['status']=='QA_ONLY_NOT_INSTALL' and not old['for_install'] and not old['production_pass'],'QUARANTINE_REQUIRED')
    require('component' not in old['artifacts']['local-web'] and 'kind' not in old['artifacts']['local-web'],'OLD_MISSING_ARTIFACT_FIELDS')
    r2 = copy.deepcopy(old)
    r2['artifacts']['local-web']['component']='local-web'
    r2['artifacts']['local-web']['kind']='web-tree-zip-v1'
    r2['sequence']=202612100001
    r2['created_at']='2026-12-10T00:00:00Z'
    r2_bytes=zipbytes({'release-set.json':J(r2),'artifacts/local/web.zip':web})
    require(H(r2_bytes)==HH_R2,'EXACT_R2_REPLAY_SHA_MISMATCH')
    (OUT/'LOCAL-231HH-R2-QA-NOT-INSTALL.zip').write_bytes(r2_bytes)
    # Keep the quarantined original immutable. The following is a CI *test
    # fixture only*: positive activation needs an install-intent envelope
    # and was already exercised using the same historically accepted engine
    # controls. Historical claims MUST NOT be promoted to a new release.
    c=copy.deepcopy(r2)
    q=hb_manifest['qualification']
    require(hb_manifest['for_install'] is True and hb_manifest['production_pass'] is True
            and all(q.get(k) is True for k in ('real_windows','real_mariadb','canary','recovery_console_web_down','business_backup_consistency_real_mariadb'))
            and q['failure_matrix_cases_required']>=80,'INCOMPATIBLE_HISTORICAL_TEST_ENGINE')
    c['for_install']=True; c['production_pass']=True
    c['qualification']=copy.deepcopy(q)
    c['status']='CONTROLLED_CAFE_OPERATOR_FIELD_ACCEPTANCE_PENDING'
    c['qa_notes'].update(scope='CONTROLLED_CAFE_OPERATOR_ONLY_FIELD_ACCEPTANCE_PENDING',
        operator_install_allowed=False,cafe_production_approved=False,field_install_verified=False,
        controlled_candidate_ci_only=True,distribution_authorized=False,
        original_quarantine_sha256=HH_R2, current_web_sha256=WEB,
        qualification_scope='DISPOSABLE LAB ONLY: historically accepted engine fixture; HH qualification remains pending',
        installation='DISPOSABLE WINDOWS CI ONLY; NOT FOR DISTRIBUTION')
    controlled=zipbytes({'release-set.json':J(c),'artifacts/local/web.zip':web})
    _,checkweb=read_outer(controlled)
    require(checkweb==web and c['signature'] is None and c['release_type']=='local_only','CONTROLLED_TEST_BYTE_IDENTITY')
    target=OUT/'LOCAL-231HH-CONTROLLED-NATIVE-LAB-ONLY.zip'
    target.write_bytes(controlled)
    receipt={'format':'hh-r2-native-lab-preparation-v1','quarantine_sha256':H(r2_bytes),
       'quarantine_status':r2['status'],'web_sha256':H(web),
       'controlled_test_sha256':H(controlled),'baseline_hb_sha256':H(hb),
       'historical_qualification_used_for_lab_only':True,
       'real_hh_release_qualified':False,'production_authorized':False,
       'distribution_authorized':False,'panel_activation_tested':False,
       'exact_web_bytes_preserved':True}
    (ROOT/'hh-r2-preparation.json').write_bytes(J(receipt))
    # Adapt the historical already-accepted exact panel harness, not the
    # production engine. Do not change any application or Maintenance source.
    ref=P('reference/qa/factory/prepare_checkpoint84_native.py')
    txt=ref.read_text('utf8')
    a=txt.index('origins={')
    b=txt.index('origin=os.environ["SOKNA_ORIGIN"]',a)
    txt=txt[:a] + "origins={'HB':("+repr(HB)+','+repr(BASE_TREE)+")}\n" + txt[b:]
    replacements={
        "assert target.name=='LOCAL-231GG-CONTROLLED-HOME-CANARY.zip'":
            "assert target.name=='LOCAL-231HH-CONTROLLED-NATIVE-LAB-ONLY.zip'",
        "assert {t for _,t in origins.values()}=={x['local']['managed_tree_sha256'] for x in m['supported_baselines']}":
            "assert {t for _,t in origins.values()}=={x['local']['managed_tree_sha256'] for x in m['supported_baselines']}",
        "assert H(web)=='2c14b241a3cddf5f1d436144691555b11a97ccc31b4d08b2ea8f8d92f04e3aa6'":
            "assert H(web)=='"+WEB+"'",
        "m['status']=='CONTROLLED_HOME_CANARY_FIELD_ACCEPTANCE_PENDING'":
            "m['status']=='CONTROLLED_CAFE_OPERATOR_FIELD_ACCEPTANCE_PENDING'",
        "m['qa_notes']['scope']=='CONTROLLED_HOME_CANARY_ONLY_NOT_CAFE_PRODUCTION_APPROVAL'":
            "m['qa_notes']['scope']=='CONTROLLED_CAFE_OPERATOR_ONLY_FIELD_ACCEPTANCE_PENDING'",
        "$wantLedger=if($forward){'93'}":
            "$wantLedger=if($forward){'94'}",
        "$env:SOKNA_ORIGIN -notin @('GE','GF')":
            "$env:SOKNA_ORIGIN -eq 'GF'",
        "scope='CONTROLLED_HOME_EXACT_OUTER_QA_ONLY'":
            "scope='HH_R2_DISPOSABLE_NATIVE_LAB_ONLY'",
    }
    for before,after in replacements.items():
        require(txt.count(before)==1, 'UNEXPECTED_HISTORICAL_HARNESS_'+before[:45])
        txt=txt.replace(before,after)
    # The historical runner prep inserts fixed Windows/MariaDB/Apache stack;
    # any source drift fails closed rather than silently patching the product.
    gen=P('reference/qa/factory/prepare_hh_r2_native_temp.py')
    gen.write_text(txt,'utf8')
    env=dict(os.environ,SOKNA_BASELINE_ZIP=str((P.cwd()/'hb-artifact').resolve()/'LOCAL-231HB-CONTROLLED-CANDIDATE-QA-ONLY.zip'),
      SOKNA_CURRENT_QA_ZIP=str(target.resolve()),
      SOKNA_ORIGIN='HB',SOKNA_FAULT='none',SOKNA_BASE_LEDGER='94')
    # Actual artifact can be nested; resolve the exact path.
    hbfiles=list(P('hb-artifact').rglob('LOCAL-231HB-CONTROLLED-CANDIDATE-QA-ONLY.zip'))
    require(len(hbfiles)==1,'HB_NESTED_INPUT')
    env['SOKNA_BASELINE_ZIP']=str(hbfiles[0].resolve())
    subprocess.run([sys.executable,str(gen)],cwd='reference',env=env,check=True)
    print(json.dumps(receipt,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
