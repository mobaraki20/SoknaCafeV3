#!/usr/bin/env python3
"""Owner-authorized account-seed removal from the exact 231hf replay. QA only.
Preserve every other payload byte and every historical migration identity.
Do not distribute the historical input or log user identities.
"""
import argparse, hashlib, io, json, pathlib, re, zipfile
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda x:(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
OLD_UPDATE='64cc46dab1d6fc309e3e5a0912f7e48b1134f4b57818bcbd50c5d020ae191a2d'
OLD_WEB='386b5d05e94c7515e04bea47c80a65463ed475507179bbd7d3b3697367384b86'
VERSION='3.0.0-g6.2-workspace.231hg-user-seed-free-qa-20261204'
RID='sokna-qa-only-'+VERSION
MIGRATIONS={'database/migrations/0079_cafe_staff_initial_accounts.sql','database/migrations/0081_mohammad_buyer_inventory_expenses.sql'}
META={'VERSION.txt','resources/release-identity-v1.json','resources/build-provenance.json','resources/SHARED_STAFF_UI_MANIFEST.json'}
CLEAN='LOCAL-231HG-CLEAN-WEB-QA-NOT-INSTALL.zip'
UPDATE='LOCAL-231HG-HB-GF-UPDATE-QA-NOT-INSTALL.zip'
ARTIFACT='SOKNA-231HG-USER-SEED-FREE-EXACT-LOCAL-QA-NOT-INSTALL'

def need(ok,code):
    if not ok: raise ValueError(code)

def readzip(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist();need(len(names)==len(set(names)) and z.testzip() is None,'ZIP_INTEGRITY')
        need(all(not n.startswith('/') and '\\' not in n and '..' not in P(n).parts for n in names),'ZIP_PATH')
        return {n:z.read(n) for n in names if not n.endswith('/')}

def zipbytes(files):
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(files.items()):
            i=zipfile.ZipInfo(n,(2026,12,4,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,b)
    raw=out.getvalue();need(readzip(raw)==files,'ZIP_ROUNDTRIP');return raw

def tree(files,withsize=False):
    return H(''.join(n+'\0'+(str(len(b))+'\0' if withsize else '')+H(b)+'\n' for n,b in sorted(files.items())).encode())

def account_tokens(files):
    # The exact two input migrations are SHA-bound by OLD_WEB. Extract only in memory.
    raw=[files[n].decode('utf-8') for n in sorted(MIGRATIONS)]
    ids={v for v,k in re.findall(r"'([^']*)'\s+AS\s+(username|display_name)",raw[0],re.I)}
    match=re.search(r"(?is)INSERT\s+INTO\s+users\([^)]*\)\s+SELECT\s+'([^']*)'\s*,\s*'([^']*)'\s*,\s*'([^']*)'",raw[1])
    need(len(ids)==12 and match is not None,'ACCOUNT_IDENTITY_INVENTORY_DRIFT')
    ids.update((match[1],match[3]))
    need(len(ids)==14 and all(len(v)>=4 for v in ids),'ACCOUNT_IDENTITY_COUNT')
    hashes=set(re.findall(r'\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}', '\n'.join(raw)))
    need(len(hashes)==13,'CREDENTIAL_HASH_INVENTORY_DRIFT')
    return [v.encode('utf-8') for v in sorted(ids|hashes)]

def build(old_path,out,source_dir):
    oldraw=old_path.read_bytes();need(H(oldraw)==OLD_UPDATE,'OLD_UPDATE_SHA')
    oldouter=readzip(oldraw);need(set(oldouter)=={'release-set.json','artifacts/local/web.zip'},'OUTER_LAYOUT')
    m=json.loads(oldouter['release-set.json']);web=oldouter['artifacts/local/web.zip'];need(H(web)==OLD_WEB,'OLD_WEB_SHA')
    old=readzip(web);need(len(old)==629 and tree(old)==m['targets']['local']['managed_tree_sha256'],'OLD_TREE')
    need(m['for_install'] is False and m['production_pass'] is False and m['signature'] is None,'QUARANTINE_REQUIRED')
    tokens=account_tokens(old);new=dict(old)
    noop=b'-- Historical account seed retired by owner; preserve this migration identity.\n-- No account, personnel, credential, permission or business data mutation.\nSELECT 1;\n'
    for n in MIGRATIONS:
        actual=(source_dir/n).read_bytes();need(actual==noop,'REVIEWED_SEED_REPLACEMENT_DRIFT');new[n]=actual
    need({n for n in old if old[n]!=new[n]}==MIGRATIONS,'ACCOUNT_ONLY_SCOPE')
    new['VERSION.txt']=(VERSION+'\n').encode()
    shared=json.loads(new['resources/SHARED_STAFF_UI_MANIFEST.json']);shared['local_version']=VERSION
    new['resources/SHARED_STAFF_UI_MANIFEST.json']=(json.dumps(shared,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    identity=json.loads(new['resources/release-identity-v1.json']);ex=set(identity['source']['digest_excludes'])
    need(ex=={'resources/release-identity-v1.json','resources/build-provenance.json'},'SOURCE_DIGEST_SCOPE')
    canonical={n:b for n,b in new.items() if n not in ex}
    pins=J({'format':'sokna-exact-sanitized-source-pins-v1','files':{n:H(b) for n,b in sorted(canonical.items())},'parent_web_sha256':OLD_WEB,'scope':'ONLY_PREDEFINED_USER_ACCOUNT_SEEDS_REMOVED','canonical_tree_sha256':tree(canonical,True)})
    pin=H(pins)
    identity.update(version=VERSION,release_set_id=RID)
    identity['source'].update(canonical_tree_sha256=tree(canonical,True),source_ref='Exact cumulative QA source SHA256:'+pin)
    new['resources/release-identity-v1.json']=J(identity)
    prov=json.loads(new['resources/build-provenance.json'])
    prov.update(version=VERSION,release_set_id=RID,classification='QUARANTINED_EXACT_CANDIDATE',qualification_scope='Owner-approved account seed removal only; new native and field acceptance NOT RUN',parent_package_sha256=OLD_UPDATE,consolidated_source_sha256=pin,operator_warning='NOT INSTALL; fresh exact package admission and field acceptance NOT RUN',staff_accounts_included=False,staff_data_private_cafe_only=False,production_host_install_verified=False,target_host_install_verified=False,installed_host_accepted=False,full_business_acceptance=False,public_unchanged=True)
    new['resources/build-provenance.json']=J(prov)
    need(set(new)==set(old) and {n for n in old if old[n]!=new[n]}==MIGRATIONS|META,'FINAL_CHANGE_SCOPE')
    mig=lambda x:{n for n in x if n.startswith('database/migrations/') and n.endswith('.sql')}
    need(mig(new)==mig(old) and len(mig(new))==94,'MIGRATION_ID_DRIFT')
    need(sorted(new)==sorted(json.loads(new['resources/local-managed-files-v1.json'])['files']),'MANAGED_INVENTORY_DRIFT')
    need(not any(token in b for b in new.values() for token in tokens),'ACCOUNT_TOKEN_REMAINS')
    need(not any(re.search(rb'\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}|\$argon2(?:id|i)\$',b) for b in new.values()),'EMBEDDED_CREDENTIAL_HASH')
    need(not any(n in new for n in ('config.php','install.lock','public/config.php')),'MUTABLE_STATE')
    webnew=zipbytes(new)
    m.update(release_set_id=RID,sequence=202612040002,created_at='2026-12-04T06:00:00Z')
    m['targets']['local'].update(version=VERSION,release_id=RID,managed_tree_sha256=tree(new))
    m['artifacts']['local-web'].update(sha256=H(webnew),size_bytes=len(webnew))
    m['qa_notes'].update(operator_install_allowed=False,cafe_production_approved=False,field_install_verified=False,current_web_sha256=H(webnew),parent_package_sha256=OLD_UPDATE,source_sha256=pin,qualification_scope='Account-seed removal only; exact native and field acceptance NOT RUN',installation='QA ONLY; NOT INSTALL',scope='QA_ONLY_NOT_INSTALL')
    need(not any(token in J(m) for token in tokens),'OUTER_ACCOUNT_TOKEN_REMAINS')
    update=zipbytes({'artifacts/local/web.zip':webnew,'release-set.json':J(m)})
    need(readzip(update)['artifacts/local/web.zip']==webnew,'PAIR_MISMATCH')
    receipt={'status':'PASS_SOURCE_SCOPE_AND_PAIR_ONLY','version':VERSION,'production_authorized':False,'operator_install_allowed':False,'native_acceptance':'NOT_RUN','migration_ids_unchanged':True,'migrations':94,'account_identity_literals_removed':14,'credential_hashes_removed':13,'account_seed_migrations':sorted(MIGRATIONS),'metadata_changes':sorted(META),'all_other_files_byte_identical':True,'unchanged_files':len(old)-len(MIGRATIONS|META),'images_unchanged':True,'target_tree_sha256':tree(new),'source_pins_sha256':pin,'old_web_sha256':OLD_WEB,'old_update_sha256':OLD_UPDATE,'packages':{CLEAN:H(webnew),UPDATE:H(update)},'exact_clean_equals_update_inner_web':True}
    contract={'schema':'sokna-candidate-contract-v1','component':'local','producer':{'run_id':'same_run','artifact':ARTIFACT},'source_authority':{'approved_checkpoint':'231hg-owner-approved-account-seed-removal-QA-only','source_sha256':pin},'packages':[{'file':n,'sha256':H(b),'component':'local','kind':k,'version':VERSION} for n,b,k in ((CLEAN,webnew,'local-clean'),(UPDATE,update,'local-update'))],'supporting_files':[{'file':'source-pins.json','sha256':pin},{'file':'source-scope-receipt.json','sha256':H(J(receipt))}],'production_authorized':False}
    out.mkdir(exist_ok=False)
    for n,b in ((CLEAN,webnew),(UPDATE,update),('source-pins.json',pins),('source-scope-receipt.json',J(receipt)),('candidate-contract.json',J(contract))):(out/n).write_bytes(b)
    print(json.dumps(receipt,sort_keys=True))

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('old_update',type=P);a.add_argument('out',type=P);a.add_argument('--source-dir',type=P,default=P(__file__).resolve().parent/'seed-free');a=a.parse_args();build(a.old_update,a.out,a.source_dir)
