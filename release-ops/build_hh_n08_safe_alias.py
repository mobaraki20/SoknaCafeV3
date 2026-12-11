#!/usr/bin/env python3
"""Build HH n08 with exact two-hash retirement migration compatibility. QA ONLY."""
import pathlib,hashlib,zipfile,io,json,sys
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
BASE_SHA='25bfd1ba2bb00bdbf0ebbdb3f6c9690ef8d2e368c1f778be779bb5f7c6a854cf'
ORIGINAL='ec98503ea9fe4f1fe439ee0cbc34973d54e611e8595217f248abe4f4d36c666c'
POLICY_SHA='0c0b3b7d274abdca97e6b5cc6c8c167690659390309f629c91cef5a43ba11fca'
WEB_SHA='22cccef53e3f73167a357da07dabfaefeb7d4574c2f81717009b25104290d47a'
V='3.0.0-g6.2-workspace.231hh-n08-retired-history-compat-20261211'
R='sokna-local-231hh-n08-retired-history-compat-qa-20261211'
PTH='src/Domain/Update/UpdateMigrationPolicy.php'
SQL=['database/migrations/0079_cafe_staff_initial_accounts.sql','database/migrations/0081_mohammad_buyer_inventory_expenses.sql']
def unzip(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        assert z.testzip() is None
        names=z.namelist()
        assert len(names)==len(set(names)) and all(n and not n.startswith('/') and '\\' not in n and '..' not in n.split('/') for n in names)
        return {n:z.read(n) for n in names}
def write(rows):
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as z:
        for n,b in sorted(rows.items()):
            i=zipfile.ZipInfo(n,(2026,12,11,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED
            i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,b)
    return out.getvalue()
def tree(files):
    return H(''.join(n+'\0'+H(files[n])+'\n' for n in sorted(files)).encode())
def read_nested(path,name):
    b=P(path).read_bytes()
    return unzip(b).get(name,b)
def build(hbpath,hhpath,outpath):
    hb=read_nested(hbpath,'LOCAL-231HB-CONTROLLED-CANDIDATE-QA-ONLY.zip')
    hh=read_nested(hhpath,'LOCAL-231HH-UNIVERSAL-UPDATE.zip')
    assert H(hb)==BASE_SHA and H(hh)==ORIGINAL
    b=unzip(hb);p=unzip(hh)
    assert set(b)==set(p)=={'release-set.json','artifacts/local/web.zip'}
    old=unzip(b['artifacts/local/web.zip']);new=unzip(p['artifacts/local/web.zip'])
    m=json.loads(p['release-set.json']);oldm=json.loads(b['release-set.json'])
    assert m['supported_baselines']==[{'local':oldm['targets']['local']}]
    assert m['requirements']['maintenance_supervisor_min']==m['requirements']['update_engine_min']=='0.3.31'
    assert H(p['artifacts/local/web.zip'])==WEB_SHA and H(new[PTH])==POLICY_SHA
    assert len(old)==628 and len(new)==629
    assert all(b'Historical account seed retired' in new[n] for n in SQL)
    aliases=[(n.rsplit('/',1)[-1][:-4],H(old[n]),H(new[n])) for n in SQL]
    source=new[PTH].decode()
    needle="            if(!hash_equals($incoming[$version],$hash))throw new LocalUpdateException('migration_history_changed','تاریخچه migrationهای این نصب با بسته جدید یکسان نیست؛ نصب مستقیم مجاز نیست.',409,['migration'=>$version]);"
    assert source.count(needle)==1
    rows=",\n".join("                '"+n+"'=>['installed'=>'"+a+"','incoming'=>'"+z+"']" for n,a,z in aliases)
    replacement="""            if(!hash_equals($incoming[$version],$hash)){
                // Exact historical HB->retired SQL aliases only. No arbitrary waiver.
                // Old account-seeding migrations must remain retired in this Web ZIP.
                $retiredHistoryAliases=[
"""+rows+"""
                ];
                $known=$retiredHistoryAliases[$version]??null;
                if(!is_array($known)||!hash_equals($known['installed'],$hash)||!hash_equals($known['incoming'],$incoming[$version])){
                    throw new LocalUpdateException('migration_history_changed','تاریخچه migrationهای این نصب با بسته جدید یکسان نیست؛ نصب مستقیم مجاز نیست.',409,['migration'=>$version]);
                }
            }"""
    new[PTH]=source.replace(needle,replacement).encode()
    new['VERSION.txt']=(V+'\n').encode()
    assert all(H(new[n])==z for (n,a,z),n in zip(aliases,SQL))
    web=write(new)
    m['release_set_id']=R;m['targets']['local']['release_id']=R
    m['targets']['local']['version']=V;m['targets']['local']['managed_tree_sha256']=tree(new)
    m['artifacts']['local-web']['sha256']=H(web);m['artifacts']['local-web']['size_bytes']=len(web)
    m['status']='QA_RETIREMENT_HASH_ALIAS_NOT_RELEASED'
    m['for_install']=False;m['production_pass']=False
    q=m['qa_notes'];q['operator_install_allowed']=False;q['distribution_authorized']=False
    q['production_deployment_authorized']=False;q['field_install_verified']=False
    q['source_approval_pending']=True;q['distribution_scope']='QA_ONLY_NOT_FOR_OPERATOR_RELEASE'
    q['current_web_sha256']=H(web)
    q['qualification_scope']='Exact old migration aliases tested, native full-panel release and DB restore pending'
    q.pop('source_sha256',None)
    for k in ['real_windows','real_mariadb','business_backup_consistency_real_mariadb']:
        m['qualification'][k]=False
    final=write({'release-set.json':(json.dumps(m,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode(),'artifacts/local/web.zip':web})
    P(outpath).parent.mkdir(parents=True,exist_ok=True)
    P(outpath).write_bytes(final)
    info={'status':'QA_ONLY_NOT_INSTALL','zip_sha256':H(final),'web_sha256':H(web),
          'source_checkpoint':'231hh-35jx-n06-correction-qa-20261207',
          'original_hh_sha256':ORIGINAL,'hb_sha256':BASE_SHA,
          'alias_pairs':aliases,'target_tree_sha256':tree(new),'migrations':94,'added_migrations':0,
          'maintenance_minimum':'0.3.31','maintenance_maximum':None,
          'source_approved':False,'operator_release':False,'production_authorized':False}
    P(str(outpath)+'.json').write_text(json.dumps(info,sort_keys=True,indent=2)+'\n')
    print(json.dumps(info,indent=2))
if __name__=='__main__': build(*sys.argv[1:])
