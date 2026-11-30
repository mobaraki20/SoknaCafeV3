"""Build only Local QA from the exact A23-50 source, via the A23-49 recipe.
Never deliver or install. Public package and all Windows components unchanged."""
import pathlib,zipfile,io,json,hashlib,copy,os,sys,stat,subprocess,difflib
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda d:(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode()
C=lambda d:(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
TREE=lambda d:H(''.join(n+'\0'+H(v)+'\n' for n,v in sorted(d.items())).encode())
META={'resources/build-provenance.json','resources/release-identity-v1.json','VERSION.txt','resources/local-managed-files-v1.json'}
SRC='a16e1238d8bd8308a28b65b5c4ad2c1d8c20cddb156b786a25c3cd3e4bad85af'
PARENT='51a3251d8bdc715f1806e36da7cf6ccc1c66a82f40d14dd29f07c1a25a122b2b'
PATH='local/src/Domain/Printing/PrintService.php'
OLD='76e1966b86c6273653279638c11165ce6a6f401b945708d7ef44d622db66f8d5'
NEW='dcaaa8640c6adc8ccdcbbbcfd00b75f05be1bc349c09acdefa25e1663d00ce34'
V='3.0.0-g6.2-workspace.231go-a23-50-qa-20261130'
RID='sokna-local-231go-a23-50-qa-20261130'
ART='SOKNA-A23-50-LOCAL-FACTORY-QA-NOT-INSTALL'
def read(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        ns=z.namelist()
        assert len(ns)==len(set(ns)) and z.testzip() is None
        assert all(not P(n).is_absolute() and '..' not in P(n).parts and '\\' not in n and ':' not in n and not n.endswith('/') for n in ns)
        assert all(not stat.S_ISLNK(i.external_attr>>16) for i in z.infolist())
        return {n:z.read(n) for n in ns}
def pack(d):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
        for n,v in sorted(d.items()):
            i=zipfile.ZipInfo(n,(2026,11,30,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v,compresslevel=9)
    b=b.getvalue();assert read(b)==d;return b
def load(p,h):
    b=p.read_bytes();assert H(b)==h,(p,H(b),h);return read(b)
def split(d,c):return {n[len('source/'+c+'/'):]:v for n,v in d.items() if n.startswith('source/'+c+'/')}
def main():
    assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
    a,out,proof=map(P,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True);proof.mkdir(parents=True,exist_ok=True)
    old=load(a/'SOKNA-A23-49-CUMULATIVE-SOURCE-QA-ONLY.zip',PARENT)
    oldm=json.loads(old['candidate-manifest.json']);assert H(old['candidate-manifest.json'])=='f1b90be1e8f70ae394042067e0a3fa03146e5372f71b647ffa9359c3adf3efcb'
    work=out.parent/'source-work'
    for n,v in old.items():
        if n.startswith('source/'):
            f=work/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(v)
    subprocess.run([sys.executable,str(P(__file__).with_name('qa_print_heartbeat_fix.py')),str(work/'source/local')],check=True)
    n='source/'+PATH;new={k:v for k,v in old.items() if k.startswith('source/')};new[n]=(work/n).read_bytes()
    assert H(old[n])==OLD and H(new[n])==NEW and len(new)==886
    delta={PATH:{'before':OLD,'after':NEW}}
    patch=''.join(difflib.unified_diff(old[n].decode().splitlines(True),new[n].decode().splitlines(True),fromfile='a/'+PATH,tofile='b/'+PATH)).encode()
    assert H(patch)=='d3fa52633e81774faa8bd90b086e01c1e4dced06f51f6310312713a6b762938e'
    changes=oldm['changed_or_added'];assert PATH not in changes;changes.update(delta)
    manifest={'stage':'A23-50','status':'QA_SOURCE_ONLY_NOT_INSTALLABLE','scope':'A23-49 cumulative source plus one Local PrintService heartbeat timestamp fix; Public unchanged; no release version assigned','parent_archive_sha256':PARENT,'base_archive_sha256':oldm['base_archive_sha256'],'base_count':884,'candidate_count':886,'parent_delta':delta,'changed_or_added_relative_to_a21':changes,'incremental_patch_sha256':H(patch),'parent_metadata_sha256':H(old['candidate-manifest.json']),'parent_product_files_unchanged':885,'local_files':627,'public_files':259,'local_migrations':93,'public_migrations':13,'qa_evidence':{'reproduction_run':46466641543,'fix_run':46467136113,'fix_artifact':15401346814,'fix_commit':'ad6f6155ea9680c03b770abaeda96062ce9ff43b','valid_timestamp_cases':10,'invalid_timestamp_cases':5},'integrated_new_package_qa':False,'factory_accepted':False,'production_authorized':False,'delivery_authorized':False}
    raw=pack(new|{'candidate-manifest.json':J(manifest),'README-DO-NOT-INSTALL-FA.txt':'سورس تجمعی A23-50 فقط برای QA؛ یک تغییر Local برای تبدیل زمان Heartbeat. نسخه انتشار جدید نیست. نصب و تحویل مجاز نیست.\n'.encode()})
    assert H(raw)==SRC,H(raw)
    (proof/'SOKNA-A23-50-CUMULATIVE-SOURCE-QA-ONLY.zip').write_bytes(raw)
    (proof/'A23-50-LOCAL-PRINT-HEARTBEAT-QA.patch').write_bytes(patch)
    L=split(new,'local');U=split(new,'public')
    assert len(L)==627 and len(U)==259 and U==split(old,'public')
    assert TREE(L)=='42289689a6dd559455cb4502cc65ddde8a1326a067bdb02e3e1b2295070ced80'
    assert TREE(U)=='a6d143742943feb763cb9dc8cdac491366d32ac243173e3bf8e3f5e72aee2a28'
    for p,d in changes.items():assert H(new['source/'+p])==d['after'],p
    # Inherit the proven A23-49 Local-only contract, not its approval.
    prior=load(a/'LOCAL-231GN-UPDATE-QA-NOT-INSTALL.zip','3858583ff2502a420acfd77e530564081df0aac109184d1023074a187fb38ceb')
    clean=load(a/'LOCAL-231GN-CLEAN-WEB-QA-NOT-INSTALL.zip','a41295cff4d9d65a80447dd3dff0a59c140cf468c99af694264e4d66efa55055')
    assert prior['artifacts/local/web.zip']==(a/'LOCAL-231GN-CLEAN-WEB-QA-NOT-INSTALL.zip').read_bytes()
    m=json.loads(prior['release-set.json']);assert TREE(clean)==m['targets']['local']['managed_tree_sha256']
    assert set(L)==set(clean) and {n for n in L if L[n]!=clean[n]}==META|{PATH.removeprefix('local/')}
    assert len([n for n in L if n.startswith('database/migrations/') and n.endswith('.sql')])==93
    assert all(L[n]==clean[n] for n in L if n.startswith('database/migrations/'))
    # Same metadata projection as prior recipe; no new install/update engine.
    web=L.copy()
    web['VERSION.txt']=(V+'\n').encode()
    inv=json.loads(clean['resources/local-managed-files-v1.json']);assert set(inv['files'])==set(L);web['resources/local-managed-files-v1.json']=C(inv)
    ident=json.loads(clean['resources/release-identity-v1.json'])
    excludes=set(ident['source']['digest_excludes']);assert excludes=={'resources/release-identity-v1.json','resources/build-provenance.json'}
    ident.update(version=V,release_set_id=RID)
    ident['source'].update(canonical_tree_sha256=H(''.join(n+'\0'+str(len(v))+'\0'+H(v)+'\n' for n,v in sorted(web.items()) if n not in excludes).encode()),canonical_file_count=len(web)-len(excludes),managed_file_count=len(web),source_ref='SHA256:'+SRC+' A23-50 frozen candidate')
    web['resources/release-identity-v1.json']=C(ident)
    p=json.loads(clean['resources/build-provenance.json']);p.update(version=V,release_set_id=RID,consolidated_source_sha256=SRC,source='sha256:'+SRC,scope='A23-50 Local heartbeat only; Public unchanged; manual receipt field case remains open',public_unchanged=True,classification='QUARANTINED_EXACT_CANDIDATE',operator_warning='QA ONLY; DO NOT INSTALL',full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False)
    web['resources/build-provenance.json']=C(p)
    assert {n for n in web if web[n]!=L[n]}<=META
    for p,d in changes.items():
        if p.startswith('local/') and p.removeprefix('local/') not in META:assert H(web[p.removeprefix('local/')])==d['after'],p
    w=pack(web)
    # Keep only previously verified real origins. Do not claim 231gn was installed.
    baseline=copy.deepcopy(m['supported_baselines']);target=copy.deepcopy(m['targets']['local'])
    target.update(version=V,release_id=RID,managed_tree_sha256=TREE(web),managed_files=len(web))
    m['targets']['local']=target;m['artifacts']['local-web'].update(sha256=H(w),size_bytes=len(w))
    m.update(release_set_id=RID,sequence=202611300001,supported_baselines=baseline,status='QUARANTINED_RELEASE_CANDIDATE',for_install=False,production_pass=False,signature=None)
    m['qualification']={k:(False if isinstance(v,bool) else v) for k,v in m['qualification'].items()}
    m['qa_notes']={'scope':'A23-50 Local factory QA ONLY; manual customer receipt case OPEN','source_sha256':SRC,'maintenance_core_ref':'f38c20083068e540d593876a2c527c51e0157f92','operator_install_allowed':False,'candidate_gate':'NEW_EXACT_LOCAL_RUNTIME_AND_DELIVERY_RECEIPTS_REQUIRED'}
    up=pack({'release-set.json':C(m),'artifacts/local/web.zip':w});assert read(up)['artifacts/local/web.zip']==w
    files={'LOCAL-231GO-CLEAN-WEB-QA-NOT-INSTALL.zip':w,'LOCAL-231GO-UPDATE-QA-NOT-INSTALL.zip':up}
    for n,b in files.items():(out/n).write_bytes(b)
    contract={'schema':'sokna-candidate-contract-v1','component':'local','producer':{'run_id':'same_run','artifact':ART},'source_authority':{'approved_checkpoint':'A23-50-QA-WORKING-ONLY','source_sha256':SRC},'packages':[{'file':n,'sha256':H(b),'kind':'local-clean' if 'CLEAN' in n else 'local-update','component':'local','version':V} for n,b in files.items()],'production_authorized':False,'delivery_authorized':False}
    (out/'candidate-contract.json').write_bytes(J(contract))
    receipt={'status':'PASS_SOURCE_AND_LOCAL_PROJECTION_QA','checkpoint':'A23-50','source_sha256':H(raw),'parent_sha256':PARENT,'preserved_relative_a21_files':len(changes),'source_files':886,'unchanged_product_files':885,'local_tree':TREE(web),'local_migrations':93,'public_tree_unchanged':TREE(U),'public_built':False,'windows_built':False,'packages':contract['packages'],'manual_receipt_case':'OPEN','operator_authorized':False,'production_authorized':False}
    (proof/'producer-receipt.json').write_bytes(J(receipt));print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
