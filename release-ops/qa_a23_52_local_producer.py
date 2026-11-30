"""Build Local QA from pinned A23-51, two tested files and the prior 231gp contract.
Never deliver or install. Public package and all Windows components unchanged."""
import pathlib,zipfile,io,json,hashlib,copy,os,sys,stat,subprocess,difflib
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda d:(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode()
C=lambda d:(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
TREE=lambda d:H(''.join(n+'\0'+H(v)+'\n' for n,v in sorted(d.items())).encode())
META={'resources/build-provenance.json','resources/release-identity-v1.json','VERSION.txt','resources/local-managed-files-v1.json'}
SRC=None
PARENT='1baae9cf9e39f2452d087b74c9c0707f9f3f96f10086ebcd6888525c03239d30'
V='3.0.0-g6.2-workspace.231gq-a23-52-qa-20261130'
RID='sokna-local-231gq-a23-52-qa-20261130'
ART='SOKNA-A23-52-LOCAL-FACTORY-QA-NOT-INSTALL'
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
    global SRC
    old=load(a/'SOKNA-A23-51-CUMULATIVE-SOURCE-QA-ONLY.zip',PARENT)
    oldm=json.loads(old['candidate-manifest.json'])
    def receipt(name):
        q=list((out.parent/'comparison').rglob(name))
        assert len(q)==1,(name,len(q))
        return json.loads(q[0].read_text())
    check=receipt('empty-close-fixed-service.json');ui=receipt('empty-close-browser.json');d=receipt('empty-close-delta.json')
    assert check['status']=='PASS_FIXED_SERVICE' and ui['status']=='PASS_REAL_BROWSER' and sorted(ui['widths'])==[390,1280]
    assert not check['production_authorized'] and not ui['production_authorized'] and not d['production_authorized']
    assert {'zero-adjusted','multi-zero','empty','cancelled','positive-zero-price','pending','unknown-status','raw-zero','late-served','mixed','prep-history','stock-pending','zero-browser','zero-browser-mobile'}<=set(check['cases'])
    pins={'local/src/Domain/Orders/TableChangeService.php':{'before':'62daeff38899be90bf09d3114905d5904bfb16e2e0e3cae3a7e0f792b6d89db1','after':'6427a913643a6b453f1f35125e62b496ef2c0fb596da09e724144eb5e3b8428d'},'local/src/Core/Bootstrap.php':{'before':'e70695533b02fcbd5dbd249e3243d7fc0af7a82a0384da1426a72bc866623b21','after':'5f8756184705348b435dc748138b71a0ea89bf5844bda89da61fbeb0dbc964df'}}
    assert d['changes']=={k.removeprefix('local/'):v for k,v in pins.items()}
    work=out.parent/'source-work';(work/'source/receipts').mkdir(parents=True,exist_ok=True)
    for n,v in old.items():
        if n.startswith('source/'):
            f=work/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(v)
    subprocess.run([sys.executable,str(P(__file__).with_name('qa_a23_52_empty_close_fix.py')),str(work/'source/local')],check=True)
    new={k:v for k,v in old.items() if k.startswith('source/')}
    patches=[]
    for p,d in sorted(pins.items()):
        n='source/'+p
        assert H(old[n])==d['before'];new[n]=(work/n).read_bytes();assert H(new[n])==d['after']
        patches.extend(difflib.unified_diff(old[n].decode().splitlines(True),new[n].decode().splitlines(True),fromfile='a/'+p,tofile='b/'+p))
    patch=''.join(patches).encode()
    assert len(new)==886
    changes=oldm['changed_or_added_relative_to_a21'].copy()
    assert not set(pins)&set(changes);changes.update(pins);assert len(changes)==34
    manifest={'stage':'A23-52','status':'QA_SOURCE_ONLY_NOT_INSTALLABLE','scope':'A23-51 cumulative source plus canonical zero-adjusted empty table closure; two Local files; Public unchanged','parent_archive_sha256':PARENT,'base_archive_sha256':oldm['base_archive_sha256'],'base_count':884,'candidate_count':886,'parent_delta':pins,'changed_or_added_relative_to_a21':changes,'incremental_patch_sha256':H(patch),'parent_metadata_sha256':H(old['candidate-manifest.json']),'parent_product_files_unchanged':884,'local_files':627,'public_files':259,'local_migrations':93,'public_migrations':13,'qa_evidence':{'reproduction_run':46481399261,'fix_run':46482550329,'fix_artifact':15409011803,'browser_widths':[390,1280],'prior_exact_print_run':46480363152},'integrated_new_package_qa':False,'factory_accepted':False,'production_authorized':False,'delivery_authorized':False}
    payload=new|{'candidate-manifest.json':J(manifest),'README-DO-NOT-INSTALL-FA.txt':'سورس تجمعی A23-52 فقط برای QA؛ اصلاح بستن حساب میز صفرشده و دو اصلاح قبلی چاپ. نصب و تحویل مجاز نیست.\n'.encode()}
    raw=pack(payload);assert pack(dict(reversed(list(payload.items()))))==raw
    SRC=H(raw)
    (proof/'SOKNA-A23-52-CUMULATIVE-SOURCE-QA-ONLY.zip').write_bytes(raw)
    (proof/'A23-52-LOCAL-EMPTY-TABLE-CLOSE-QA.patch').write_bytes(patch)
    L=split(new,'local');U=split(new,'public')
    assert len(L)==627 and len(U)==259 and U==split(old,'public')
    assert TREE(U)=='a6d143742943feb763cb9dc8cdac491366d32ac243173e3bf8e3f5e72aee2a28'
    for p,d in changes.items():assert H(new['source/'+p])==d['after'],p
    # Inherit the proven A23-49 Local-only contract, not its approval.
    prior=load(a/'LOCAL-231GP-UPDATE-QA-NOT-INSTALL.zip','495187a973ed81a6e4b576e0ba9ff440d27485926e09751001a55df5b070582a')
    clean=load(a/'LOCAL-231GP-CLEAN-WEB-QA-NOT-INSTALL.zip','414588f620056456f2ffb641d7fb43db03b079790b96c5474f34a42b01d75691')
    assert prior['artifacts/local/web.zip']==(a/'LOCAL-231GP-CLEAN-WEB-QA-NOT-INSTALL.zip').read_bytes()
    m=json.loads(prior['release-set.json']);assert TREE(clean)==m['targets']['local']['managed_tree_sha256']
    assert set(L)==set(clean) and {n for n in L if L[n]!=clean[n]}==META|{p.removeprefix('local/') for p in pins}
    assert len([n for n in L if n.startswith('database/migrations/') and n.endswith('.sql')])==93
    assert all(L[n]==clean[n] for n in L if n.startswith('database/migrations/'))
    # Same metadata projection as prior recipe; no new install/update engine.
    web=L.copy()
    web['VERSION.txt']=(V+'\n').encode()
    inv=json.loads(clean['resources/local-managed-files-v1.json']);assert set(inv['files'])==set(L);web['resources/local-managed-files-v1.json']=C(inv)
    ident=json.loads(clean['resources/release-identity-v1.json'])
    excludes=set(ident['source']['digest_excludes']);assert excludes=={'resources/release-identity-v1.json','resources/build-provenance.json'}
    ident.update(version=V,release_set_id=RID)
    ident['source'].update(canonical_tree_sha256=H(''.join(n+'\0'+str(len(v))+'\0'+H(v)+'\n' for n,v in sorted(web.items()) if n not in excludes).encode()),canonical_file_count=len(web)-len(excludes),managed_file_count=len(web),source_ref='SHA256:'+SRC+' A23-52 frozen candidate')
    web['resources/release-identity-v1.json']=C(ident)
    p=json.loads(clean['resources/build-provenance.json']);p.update(version=V,release_set_id=RID,consolidated_source_sha256=SRC,source='sha256:'+SRC,scope='A23-52 Local empty close and both print fixes; Public unchanged; field pending',public_unchanged=True,classification='QUARANTINED_EXACT_CANDIDATE',operator_warning='QA ONLY; DO NOT INSTALL',full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False)
    web['resources/build-provenance.json']=C(p)
    assert {n for n in web if web[n]!=L[n]}<=META
    for p,d in changes.items():
        if p.startswith('local/') and p.removeprefix('local/') not in META:assert H(web[p.removeprefix('local/')])==d['after'],p
    w=pack(web)
    # Keep only previously verified real origins. Do not claim 231gn was installed.
    baseline=copy.deepcopy(m['supported_baselines']);target=copy.deepcopy(m['targets']['local'])
    target.update(version=V,release_id=RID,managed_tree_sha256=TREE(web),managed_files=len(web))
    m['targets']['local']=target;m['artifacts']['local-web'].update(sha256=H(w),size_bytes=len(w))
    m.update(release_set_id=RID,sequence=202611300003,supported_baselines=baseline,status='QUARANTINED_RELEASE_CANDIDATE',for_install=False,production_pass=False,signature=None)
    m['qualification']={k:(False if isinstance(v,bool) else v) for k,v in m['qualification'].items()}
    m['qa_notes']={'scope':'A23-52 Local factory QA ONLY; empty close and print fixes; field pending','source_sha256':SRC,'maintenance_core_ref':'f38c20083068e540d593876a2c527c51e0157f92','operator_install_allowed':False,'candidate_gate':'NEW_EXACT_LOCAL_RUNTIME_AND_DELIVERY_RECEIPTS_REQUIRED'}
    up=pack({'release-set.json':C(m),'artifacts/local/web.zip':w});assert read(up)['artifacts/local/web.zip']==w
    files={'LOCAL-231GQ-CLEAN-WEB-QA-NOT-INSTALL.zip':w,'LOCAL-231GQ-UPDATE-QA-NOT-INSTALL.zip':up}
    for n,b in files.items():(out/n).write_bytes(b)
    contract={'schema':'sokna-candidate-contract-v1','component':'local','producer':{'run_id':'same_run','artifact':ART},'source_authority':{'approved_checkpoint':'A23-52-QA-WORKING-ONLY','source_sha256':SRC},'packages':[{'file':n,'sha256':H(b),'kind':'local-clean' if 'CLEAN' in n else 'local-update','component':'local','version':V} for n,b in files.items()],'production_authorized':False,'delivery_authorized':False}
    (out/'candidate-contract.json').write_bytes(J(contract))
    receipt={'status':'PASS_SOURCE_AND_LOCAL_PROJECTION_QA','checkpoint':'A23-52','source_sha256':H(raw),'parent_sha256':PARENT,'preserved_relative_a21_files':len(changes),'source_files':886,'unchanged_product_files':884,'local_tree':TREE(web),'local_migrations':93,'public_tree_unchanged':TREE(U),'public_built':False,'windows_built':False,'packages':contract['packages'],'empty_close_case':'TARGETED_QA_PASS_FIELD_PENDING','comparison_run':46482550329,'raw_local_tree_sha256':TREE(L),'patch_sha256':H(patch),'operator_authorized':False,'production_authorized':False}
    (proof/'producer-receipt.json').write_bytes(J(receipt));print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
