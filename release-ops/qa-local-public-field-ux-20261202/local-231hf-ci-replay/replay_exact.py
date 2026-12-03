#!/usr/bin/env python3
"""Exact QA replay from existing CI artifact; never export package or personal data."""
import argparse, hashlib, io, json, pathlib, re, subprocess, sys, tempfile
P=pathlib.Path
BASE=P(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'local-231hf-private-pair'))
from build_local_qa_pair import H,J,readzip,zipbytes,tree,VERSION,RID,META,FUNCTIONAL,PARENT,LOCAL_PINS,PREVIEW

def pinned_git_bytes(path, expected):
    # Git's immutable blob, not a platform-dependent CRLF worktree copy.
    root=P(subprocess.check_output(['git','rev-parse','--show-toplevel'],cwd=BASE,text=True).strip())
    rel=path.relative_to(root).as_posix()
    raw=subprocess.check_output(['git','show','HEAD:'+rel],cwd=root)
    assert H(raw)==expected, 'PINNED_GIT_BLOB_DRIFT:'+rel
    return raw

def patch_bytes(raw, diff):
    old=raw.decode('utf-8').splitlines(keepends=True)
    lines=diff.splitlines(keepends=True)
    assert lines[0].startswith('--- ') and lines[1].startswith('+++ ')
    pos=0; out=[]; i=2
    while i<len(lines):
        match=re.fullmatch(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\n]*\n',lines[i])
        assert match
        a,na,b,nb=map(lambda x:int(x) if x is not None else 1,match.groups()); i+=1
        start=a-1 if na else a
        assert start>=pos
        out.extend(old[pos:start]); pos=start
        consumed=produced=0
        while i<len(lines) and not lines[i].startswith('@@ '):
            c=lines[i][0]; s=lines[i][1:]; i+=1
            assert c in (' ','-','+')
            if c in (' ','-'):
                assert pos<len(old) and old[pos]==s
                pos+=1;consumed+=1
            if c in (' ','+'):
                out.append(s);produced+=1
        assert (consumed,produced)==(na,nb)
    return ''.join(out+old[pos:]).encode('utf-8')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('parent',type=P);ap.add_argument('out',type=P);a=ap.parse_args()
    r=json.loads((BASE/'local-231hf-private-pair/receipt.json').read_bytes())
    assert r['production_authorized'] is False
    assert H(a.parent.read_bytes())==PARENT
    outer=readzip(a.parent.read_bytes());old=readzip(outer['artifacts/local/web.zip']);m=json.loads(outer['release-set.json']);local=dict(old)
    assert len(old)==629 and tree(old)==m['targets']['local']['managed_tree_sha256']
    p=BASE/'db-backup-qa/backup-integration/local-resume/resume-delta.json'
    d=json.loads(p.read_bytes())
    for k,v in d['files'].items():
        if not k.startswith('local/'): continue
        n=k[6:]; assert n in FUNCTIONAL and H(local[n])==v['before']
        local[n]=patch_bytes(local[n],v['patch']); assert H(local[n])==v['after']
    sys.path.insert(0,str(BASE/'customer-invoice-reprint'))
    from apply_customer_reprint import apply
    with tempfile.TemporaryDirectory() as tmp:
        t=P(tmp);n='public/assets/subscribers-workspace.js';p=t/n;p.parent.mkdir(parents=True);p.write_bytes(local[n]);apply(t);local[n]=p.read_bytes()
    pin=BASE/'customer-invoice-reprint/local-source-pins.json'
    pin_raw=pinned_git_bytes(pin,LOCAL_PINS)
    assert {n:H(b) for n,b in local.items()}==json.loads(pin_raw)['files']
    assert {n for n in old if old[n]!=local[n]}==FUNCTIONAL
    preview=BASE/'customer-invoice-reprint/SHARED_STAFF_UI_MANIFEST.preview.json'
    shared=json.loads(pinned_git_bytes(preview,PREVIEW));shared['local_version']=VERSION
    sharedbytes=(json.dumps(shared,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode();assert H(sharedbytes)==r['shared_manifest_sha256']
    local['resources/SHARED_STAFF_UI_MANIFEST.json']=sharedbytes;local['VERSION.txt']=(VERSION+'\n').encode()
    meta=json.loads(local['resources/release-identity-v1.json']);ex=set(meta['source']['digest_excludes']);assert ex=={'resources/release-identity-v1.json','resources/build-provenance.json'}
    meta.update(version=VERSION,release_set_id=RID)
    meta['source'].update(canonical_tree_sha256=tree({n:b for n,b in local.items() if n not in ex},True),source_ref='Exact cumulative QA source SHA256:'+LOCAL_PINS)
    local['resources/release-identity-v1.json']=J(meta)
    prov=json.loads(local['resources/build-provenance.json']);prov.update(version=VERSION,release_set_id=RID,classification='QUARANTINED_EXACT_CANDIDATE',qualification_scope='New cumulative 231hf source-only package pair; exact native acceptance NOT RUN',parent_package_sha256=PARENT,consolidated_source_sha256=LOCAL_PINS,operator_warning='NOT INSTALL; fresh native and field acceptance NOT RUN',production_host_install_verified=False,target_host_install_verified=False,installed_host_accepted=False,full_business_acceptance=False,public_unchanged=True)
    local['resources/build-provenance.json']=J(prov)
    assert set(local)==set(old) and {n for n in old if old[n]!=local[n]}==FUNCTIONAL|META
    assert tree(local)==r['target_tree_sha256']
    assert sum(n.startswith('database/migrations/') and n.endswith('.sql') for n in local)==94
    web=zipbytes(local)
    m.update(release_set_id=RID,sequence=202612040001,created_at='2026-12-04T00:00:00Z',for_install=False,production_pass=False,status='QA_ONLY_NOT_INSTALL',signature=None)
    m['targets']['local'].update(version=VERSION,release_id=RID,managed_tree_sha256=tree(local))
    m['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web))
    for k in ('business_backup_consistency_real_mariadb','canary','real_mariadb','real_windows','recovery_console_web_down','real_public_host','clean_machine_remote_restore','remote_vault_real_host'):
        m['qualification'][k]=False
    m['qa_notes'].update(operator_install_allowed=False,cafe_production_approved=False,field_install_verified=False,current_web_sha256=H(web),parent_package_sha256=PARENT,source_sha256=LOCAL_PINS,qualification_scope='Source-byte checks only; 231hf native/field acceptance NOT RUN',installation='PRIVATE QA ONLY; NOT INSTALL',scope='QA_ONLY_NOT_INSTALL')
    update=zipbytes({'artifacts/local/web.zip':web,'release-set.json':J(m)})
    cn='LOCAL-231HF-CLEAN-WEB-QA-NOT-INSTALL.zip';un='LOCAL-231HF-HB-GF-UPDATE-QA-NOT-INSTALL.zip'
    assert H(web)==r['packages'][cn] and H(update)==r['packages'][un], 'EXACT_ZIP_DRIFT'
    a.out.mkdir(exist_ok=False);(a.out/cn).write_bytes(web);(a.out/un).write_bytes(update)
    print('PASS exact 231hf QA pair replay (hashes checked); no upload or install authorization')
if __name__=='__main__':main()
