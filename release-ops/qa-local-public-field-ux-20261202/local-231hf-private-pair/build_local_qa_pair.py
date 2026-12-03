#!/usr/bin/env python3
"""Produce a private, non-installable Local QA pair using the existing v2.1 layout.
All inputs are exact pins. Never publish or authorize install. No new release engine.
"""
import argparse, copy, hashlib, io, json, pathlib, zipfile, re
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda v:(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
PARENT='97afd01e545c12ca072f2ffe6aae6ab9924c40cf3716070694e67f3f8e2fdc2c'
LOCAL_PINS='2788851b3d8b6035b8e86084dfe4ff0fff9a92efd35a6f14cbe30ae5c62750d0'
PUBLIC_PINS='d42161d0e2267c95680720e94aa5d0bfc349d000ab479b1668fcef254b81cc98'
PREVIEW='87351c9cd5322fd69558ddee3290e2b096eac5b0d564dbd2104d3074d5fb0c2f'
VERSION='3.0.0-g6.2-workspace.231hf-cumulative-qa-20261204'
RID='sokna-qa-only-'+VERSION
META={'VERSION.txt','resources/release-identity-v1.json','resources/build-provenance.json','resources/SHARED_STAFF_UI_MANIFEST.json'}
FUNCTIONAL={'src/Domain/PublicEdge/PublicEdgePublisherService.php','public/assets/system-diagnostics.js','public/assets/subscribers-workspace.js'}
def readzip(buf):
    with zipfile.ZipFile(io.BytesIO(buf)) as z:
        names=z.namelist();assert len(names)==len(set(names)) and z.testzip() is None
        assert all(not n.startswith('/') and '\\' not in n and '..' not in P(n).parts for n in names)
        return {n:z.read(n) for n in names if not n.endswith('/')}
def zipbytes(files):
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(files.items()):
            i=zipfile.ZipInfo(n,(2026,12,4,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,b)
    raw=out.getvalue();assert readzip(raw)==files;return raw
def tree(files,withsize=False):
    return H(''.join(n+'\0'+(str(len(b))+'\0' if withsize else '')+H(b)+'\n' for n,b in sorted(files.items())).encode())
def loadroot(root,pinfile,digest,count):
    assert H(pinfile.read_bytes())==digest
    pins=json.loads(pinfile.read_bytes())['files'];assert len(pins)==count
    assert not (root/'config.php').exists() and not (root/'install.lock').exists()
    files={p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file() and not p.is_symlink()}
    assert {n:H(b) for n,b in files.items()}==pins,'source byte drift'
    return files

def build(a):
    local=loadroot(a.local,a.local_pins,LOCAL_PINS,629);pub=loadroot(a.public,a.public_pins,PUBLIC_PINS,267)
    assert H(a.parent.read_bytes())==PARENT
    outer=readzip(a.parent.read_bytes());old=readzip(outer['artifacts/local/web.zip']);m=json.loads(outer['release-set.json'])
    assert tree(old)==m['targets']['local']['managed_tree_sha256']
    assert set(local)==set(old) and {n for n in old if old[n]!=local[n]}==FUNCTIONAL
    mig=lambda d:{n:b for n,b in d.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
    assert len(mig(local))==94 and mig(local)==mig(old) and len(mig(pub))==13
    assert H(a.preview.read_bytes())==PREVIEW
    shared=json.loads(a.preview.read_bytes());assert len(shared['files'])==25 and len(shared['host_exceptions'])==12
    for row in shared['files']:
        assert H(local[row['local_path']])==H(pub[row['public_path']])==row['sha256']
    for row in shared['host_exceptions']:
        assert H(local[row['local_path']])==row['local_sha256'] and H(pub[row['public_path']])==row['public_sha256']
    assert H(''.join(r['local_path']+'\0'+r['sha256']+'\n' for r in sorted(shared['files'],key=lambda x:x['local_path'])).encode())==shared['artifact_sha256']
    shared['local_version']=VERSION
    sharedbytes=(json.dumps(shared,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    before=dict(local);local['resources/SHARED_STAFF_UI_MANIFEST.json']=sharedbytes;local['VERSION.txt']=(VERSION+'\n').encode()
    meta=json.loads(local['resources/release-identity-v1.json']);ex=set(meta['source']['digest_excludes']);assert ex=={'resources/release-identity-v1.json','resources/build-provenance.json'}
    assert meta['baseline']['source_versions']==[b['local']['version'] for b in m['supported_baselines']]
    meta.update(version=VERSION,release_set_id=RID)
    meta['source'].update(canonical_tree_sha256=tree({n:b for n,b in local.items() if n not in ex},True),source_ref='Exact cumulative QA source SHA256:'+LOCAL_PINS)
    local['resources/release-identity-v1.json']=J(meta)
    prov=json.loads(local['resources/build-provenance.json']);prov.update(version=VERSION,release_set_id=RID,classification='QUARANTINED_EXACT_CANDIDATE',qualification_scope='New cumulative 231hf source-only package pair; exact native acceptance NOT RUN',parent_package_sha256=PARENT,consolidated_source_sha256=LOCAL_PINS,operator_warning='NOT INSTALL; fresh native and field acceptance NOT RUN',production_host_install_verified=False,target_host_install_verified=False,installed_host_accepted=False,full_business_acceptance=False,public_unchanged=True)
    local['resources/build-provenance.json']=J(prov)
    assert {n for n in local if local[n]!=before[n]}==META
    assert sorted(local)==sorted(json.loads(local['resources/local-managed-files-v1.json'])['files'])
    assert mig(local)==mig(old)
    web=zipbytes(local)
    m.update(release_set_id=RID,sequence=202612040001,created_at='2026-12-04T00:00:00Z',for_install=False,production_pass=False,status='QA_ONLY_NOT_INSTALL',signature=None)
    m['targets']['local'].update(version=VERSION,release_id=RID,managed_tree_sha256=tree(local))
    m['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web))
    # No inherited historical qualification is promoted to the fresh exact target.
    for k in ('business_backup_consistency_real_mariadb','canary','real_mariadb','real_windows','recovery_console_web_down','real_public_host','clean_machine_remote_restore','remote_vault_real_host'):
        m['qualification'][k]=False
    m['qa_notes'].update(operator_install_allowed=False,cafe_production_approved=False,field_install_verified=False,current_web_sha256=H(web),parent_package_sha256=PARENT,source_sha256=LOCAL_PINS,qualification_scope='Source-byte checks only; 231hf native/field acceptance NOT RUN',installation='PRIVATE QA ONLY; NOT INSTALL',scope='QA_ONLY_NOT_INSTALL')
    assert len(m['supported_baselines'])==2
    assert m['pre_update_backup_policy']==json.loads(outer['release-set.json'])['pre_update_backup_policy']
    update=zipbytes({'artifacts/local/web.zip':web,'release-set.json':J(m)})
    a.out.mkdir(exist_ok=False)
    cn='LOCAL-231HF-CLEAN-WEB-QA-NOT-INSTALL.zip';un='LOCAL-231HF-HB-GF-UPDATE-QA-NOT-INSTALL.zip'
    (a.out/cn).write_bytes(web);(a.out/un).write_bytes(update)
    assert readzip(update)['artifacts/local/web.zip']==(a.out/cn).read_bytes()
    receipt={'status':'QA_PAIR_SOURCE_AND_BYTE_PARITY_PASS_NOT_INSTALL','production_authorized':False,'operator_install_allowed':False,'native_acceptance':'NOT_RUN','factory_workflow_executed':False,'version':VERSION,'source_parent_sha256':PARENT,'local_source_pins_sha256':LOCAL_PINS,'public_source_pins_sha256':PUBLIC_PINS,'managed_files':len(local),'migrations':len(mig(local)),'target_tree_sha256':tree(local),'canonical_source_tree_sha256':meta['source']['canonical_tree_sha256'],'shared_manifest_sha256':H(sharedbytes),'shared_manifest_ledger_sha256':shared['artifact_sha256'],'functional_changes':sorted(FUNCTIONAL),'metadata_changes':sorted(META),'all_remaining_parent_files_unchanged':True,'exact_clean_equals_update_inner_web':True,'supported_baselines':m['supported_baselines'],'packages':{cn:H(web),un:H(update)},'target':m['targets']['local'],'qualification':'PRIVATE_STATIC_QA_ONLY'}
    (a.out/'receipt.json').write_bytes(J(receipt));print(json.dumps(receipt,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();
    for k in ('parent','local','public','local-pins','public-pins','preview','out'):p.add_argument('--'+k,type=P,required=True)
    build(p.parse_args())
