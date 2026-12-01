"""A23-59 exact source projection: quarantined QA packages only, same-run factory.
Use unchanged qualified predecessor contracts, not predecessor acceptance. No operator stamp."""
import hashlib,io,json,os,pathlib,stat,sys,zipfile
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda d:(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
TREE=lambda d:H(''.join(n+'\0'+H(v)+'\n' for n,v in sorted(d.items())).encode())
CANON=lambda d,ex:H(''.join(n+'\0'+str(len(v))+'\0'+H(v)+'\n' for n,v in sorted(d.items()) if n not in ex).encode())
SOURCE='fc4ff35db3bf5660a1e009641807d5ebeac3700a9a41400a1768559a1fcb31ed'
PARENT='ff5a6d9607a3e729f0cdb923efd9478fe28f9e4c52272cad15774260fc22a7ef'
SPEC={
  "local": {
    "count": 627,
    "sql": 93,
    "tree": "70aae208fae3bf56f6f986e6a98ce79ab6c38a9a33e684a2dd0420d7ca104882",
    "old_clean": "LOCAL-231GT-CLEAN-WEB-QA-NOT-INSTALL.zip",
    "old_update": "LOCAL-231GT-UPDATE-QA-NOT-INSTALL.zip",
    "old_clean_sha": "48ee97aee2d9fa53f109f3d35190b0c3d485bc4fba263a950bc8ff0d73043e12",
    "old_update_sha": "ba1de867ed95f6a65c526e5271912ce2cd507297038c912f1b4419bf9b527009",
    "old_source": "ff5a6d9607a3e729f0cdb923efd9478fe28f9e4c52272cad15774260fc22a7ef",
    "code": "231gu",
    "version": "3.0.0-g6.2-workspace.231gu-a23-59-qa-20261201",
    "rid": "sokna-local-231gu-a23-59-qa-20261201"
  },
  "public": {
    "count": 259,
    "sql": 13,
    "tree": "f47c2226fdc36f826f8924589bbf5862ba7547baad5a6623c21061b4d7a53b37",
    "old_clean": "PUBLIC-35JJ-CLEAN-QA-NOT-INSTALL.zip",
    "old_update": "PUBLIC-35JJ-UPDATE-QA-NOT-INSTALL.zip",
    "old_clean_sha": "8cefb0ef87bfd4ee8b75fc57e586d57f3cd88777883edf45e96c9b16e040b31d",
    "old_update_sha": "6e34cc352ffc6f427a6997dd7356fcb75ed32d0fd2bf050755801dc4e47a1dfe",
    "old_source": "ff5a6d9607a3e729f0cdb923efd9478fe28f9e4c52272cad15774260fc22a7ef",
    "code": "35jk",
    "version": "3.0.0-g3.6-workspace.35jk-a23-59-qa-20261201",
    "rid": "sokna-public-35jk-a23-59-qa-20261201"
  }
}
DELTA={
  "local/public/assets/staff-app/hall-workspace.js": {
    "before": "a0bb27c8218b66164679a22023b494428c9436ae7b40a42b44654a5f26cd5e45",
    "after": "4114a1658a9c8d2ac1de4fb02892b2f428d15c0e124c59424086b895dac40f36",
    "criterion": "MUI-042"
  },
  "public/assets/staff-app/hall-workspace.js": {
    "before": "318d4c2874980d871766cb5d9199bd021b761db15d39ca14ff085217d0bdb330",
    "after": "eec47dc3e8dd85a80b1c49fc228d1a41473ddecbae2219ceedcfa56872095287",
    "criterion": "MUI-042"
  },
  "local/resources/shared-staff-ui/hall-workspace.php": {
    "before": "ac1cbe4e8a487bba2eed14de0cae75b9ee937f473855668017da7fb587e976f2",
    "after": "c56253c4d841b5a93f837c187ac2a09a802cf2bba67f32153519fe87ae1c5626",
    "criterion": "MUI-047"
  },
  "public/resources/shared-staff-ui/hall-workspace.php": {
    "before": "ac1cbe4e8a487bba2eed14de0cae75b9ee937f473855668017da7fb587e976f2",
    "after": "c56253c4d841b5a93f837c187ac2a09a802cf2bba67f32153519fe87ae1c5626",
    "criterion": "MUI-047"
  }
}
EVIDENCE={
  "local_back": {
    "run": 46632624352,
    "receipt_sha256": "ebd70c6a7bb732e8c6390b93ad066e14feab5512d7bc3c27192b660ba13a9117",
    "artifact_sha256": "2e8a9785b08d673dd74d6cd5f59586dbec8ae270cde4c122c5c8c190fb537fef",
    "cases": 3,
    "candidate_asset": "public/assets/staff-app/hall-workspace.js",
    "candidate_asset_sha256": "4114a1658a9c8d2ac1de4fb02892b2f428d15c0e124c59424086b895dac40f36"
  },
  "public_back": {
    "run": 46632624352,
    "receipt_sha256": "644d3cd02d2037641e81cfd3de9beaed8b40acadd8167d2167ca69d792ca53bb",
    "artifact_sha256": "142ec5455899527aebfb02307bae8d6435e32c2898d8768d9c8a346a3cdb5741",
    "cases": 3,
    "candidate_asset": "assets/staff-app/hall-workspace.js",
    "candidate_asset_sha256": "eec47dc3e8dd85a80b1c49fc228d1a41473ddecbae2219ceedcfa56872095287"
  },
  "copy": {
    "receipt_sha256": "1e3ce4b9a0abce799c7de65af75ad00c820d731d4f05434d04e52c538027bd3a",
    "cases": 6
  }
}
PROTECTED={'emergency.php':'b41a7deae19becca160586401a0c4bc33150c43f811d838c5973249bbeb2c6ce','src/Emergency/EmergencyAccessService.php':'65f5c6fc92f17a5baba3965a69c7f8f2cdabfc5f0d2467240889cc48c8d5a9bb','src/Emergency/PairingSecretStore.php':'f80ae57516b365780d9830310b2921a690f7f243c97863372934272fad4f5482','src/Emergency/PublicTakeoverService.php':'948ac3beb554f5309950164eca5390342ad21681f9aa68631d7b31f0debcab45','src/Emergency/PublicUpdateException.php':'220d3808bcd2685beb27a9d520671b97f959256dc1cbbb10616383086952c306','src/Emergency/PublicUpdateService.php':'352f1d68c9c5627946afdd22382d5f5c8fe272524112b9642d96afe281e7d773'}
COMMON={'VERSION.txt','resources/build-provenance.json','resources/release-identity-v1.json'}
def read(raw):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  ns=z.namelist()
  assert len(ns)==len(set(ns)) and z.testzip() is None
  assert all(n and not P(n).is_absolute() and '..' not in P(n).parts and '\\' not in n and ':' not in n and not n.endswith('/') for n in ns)
  assert all(not stat.S_ISLNK(i.external_attr>>16) for i in z.infolist())
  return {n:z.read(n) for n in ns}
def pack(d):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w') as z:
  for n,v in sorted(d.items()):
   i=zipfile.ZipInfo(n,(2026,12,1,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v,compresslevel=9)
 raw=b.getvalue();assert read(raw)==d;return raw
def load(p,h):
 raw=p.read_bytes();assert H(raw)==h,(p,H(raw),h);return raw,read(raw)
def sql(d):return {n:H(v) for n,v in d.items() if n.startswith('database/migrations/') and n.endswith('.sql')}

def reproduce_source(parent,out):
 # Reproduce previously verified A23-59 source bytes, not a new browser acceptance claim.
 assert __debug__ and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
 _,old=load(parent,PARENT)
 m=json.loads(old['candidate-manifest.json']);assert m['stage']=='A23-58' and not m['production_authorized'] and not m['delivery_authorized']
 new={n:v for n,v in old.items() if n.startswith('source/')};assert len(new)==886
 changes=m['changed_or_added_relative_to_a21'].copy();assert len(changes)==40
 old_js="      const stillOpen=Boolean(root.querySelector('[data-settlement-mount] .sui-settlement-overlay'));\n      markMobileStep('account',{replace:!stillOpen});"
 new_js="      // Native Back consumed the account entry while closing settlement.\n      // Restore that entry so the next Back returns to the Hall, not the previous page.\n      markMobileStep('account');"
 for n,v in DELTA.items():
  key='source/'+n;assert H(new[key])==v['before']
  a,b=(old_js,new_js) if v['criterion']=='MUI-042' else ('ذخیره در Local','ذخیره در سیستم اصلی کافه')
  assert new[key].count(a.encode())==1
  new[key]=new[key].replace(a.encode(),b.encode());assert H(new[key])==v['after']
  if n in changes:
   assert changes[n]['after']==v['before'];changes[n]=dict(changes[n],after=v['after'])
  else:changes[n]={'before':v['before'],'after':v['after']}
 assert len(changes)==42 and all(H(new['source/'+n])==v['after'] for n,v in changes.items())
 assert {n.removeprefix('source/') for n,v in new.items() if v!=old[n]}==set(DELTA)
 manifest=dict(m,stage='A23-59',status='QA_SOURCE_ONLY_NOT_INSTALLABLE',scope='Batch integration of approved MUI-042 native Back fix and MUI-047 text fix; no other changes',parent_archive_sha256=PARENT,parent_delta=DELTA,changed_or_added_relative_to_a21=changes,parent_metadata_sha256=H(old['candidate-manifest.json']),parent_product_files_unchanged=882,qa_evidence=EVIDENCE,integrated_new_package_qa=False,factory_accepted=False,production_authorized=False,delivery_authorized=False)
 manifest.pop('incremental_patch_sha256',None)
 raw=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode();assert H(raw)=='c061f36047357b2426e8639176357c78055890ed827de3fef8d7210cb593eff2',H(raw)
 blob=pack(new|{'candidate-manifest.json':raw,'README-DO-NOT-INSTALL-FA.txt':'سورس تجمعی A23-59 فقط برای QA. ادغام دو اصلاح پذیرفته‌شده؛ نصاب نیست.\n'.encode()});assert H(blob)==SOURCE,H(blob)
 r={'status':'PASS_EXACT_SOURCE_INTEGRATION_QA_ONLY','source_sha256':SOURCE,'parent_sha256':PARENT,'unchanged':882,'source_approved':False,'factory_accepted':False,'operator_package_created':False,'production_authorized':False,'delivery_authorized':False}
 for c,s in SPEC.items():
  prefix='source/'+c+'/';tree={n[len(prefix):]:v for n,v in new.items() if n.startswith(prefix)};assert len(tree)==s['count'] and TREE(tree)==s['tree'];assert len(sql(tree))==s['sql'] and sql(tree)==sql({n[len(prefix):]:v for n,v in old.items() if n.startswith(prefix)});r[c+'_tree']=TREE(tree)
 out.mkdir(parents=True,exist_ok=False);(out/'SOKNA-A23-59-BATCH-SOURCE-QA-ONLY.zip').write_bytes(blob);(out/'source-integration-receipt.json').write_bytes(J(r))

def main():
 assert __debug__ and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
 c=sys.argv[1];s=SPEC[c];srcdir,priordir,out=map(P,sys.argv[2:]);out.mkdir(parents=True,exist_ok=False)
 _,src=load(srcdir/'SOKNA-A23-59-BATCH-SOURCE-QA-ONLY.zip',SOURCE)
 sm=json.loads(src['candidate-manifest.json']);r=json.loads((srcdir/'source-integration-receipt.json').read_text())
 assert r['status']=='PASS_EXACT_SOURCE_INTEGRATION_QA_ONLY' and r['source_sha256']==SOURCE and r['parent_sha256']==PARENT and r['unchanged']==882
 assert all(r[k] is False for k in ('source_approved','factory_accepted','operator_package_created','production_authorized','delivery_authorized'))
 assert sm['stage']=='A23-59' and sm['parent_archive_sha256']==PARENT and not sm['production_authorized'] and not sm['delivery_authorized']
 assert len(sm['changed_or_added_relative_to_a21'])==42 and len(sm['parent_delta'])==4
 assert all(H(src['source/'+n])==p['after'] for n,p in sm['changed_or_added_relative_to_a21'].items())
 assert len([n for n in src if n.startswith('source/')])==886
 raw={n[len('source/'+c+'/'):]:v for n,v in src.items() if n.startswith('source/'+c+'/')}
 assert len(raw)==s['count'] and TREE(raw)==r[c+'_tree']==s['tree'] and len(sql(raw))==s['sql']
 pins={n.split('/',1)[1]:v for n,v in DELTA.items() if n.startswith(c+'/')};assert len(pins)==2 and sm['parent_delta']==DELTA
 lc,old=load(priordir/s['old_clean'],s['old_clean_sha']);lu,outer=load(priordir/s['old_update'],s['old_update_sha'])
 contract=json.loads((priordir/'candidate-contract.json').read_text())
 assert not contract['production_authorized'] and not contract['delivery_authorized']
 assert contract['source_authority']['source_sha256']==s['old_source']
 assert {x['file']:x['sha256'] for x in contract['packages']}=={s['old_clean']:H(lc),s['old_update']:H(lu)}
 meta=COMMON|({'resources/local-managed-files-v1.json'} if c=='local' else {'src/Update/emergency-owner-v1.json'})
 assert set(raw)==set(old) and all(H(raw[n])==v['after'] and H(old[n])==v['before'] for n,v in pins.items())
 assert {n for n in raw if raw[n]!=old[n]}-meta==set(pins)
 assert sql(raw)==sql(old)
 d=raw.copy();d['VERSION.txt']=(s['version']+'\n').encode()
 ident=json.loads(old['resources/release-identity-v1.json']);ex=set(ident['source']['digest_excludes'])
 protected=set()
 if c=='local':
  assert set(outer)=={'release-set.json','artifacts/local/web.zip'} and outer['artifacts/local/web.zip']==lc
  m=json.loads(outer['release-set.json'])
  assert not m['for_install'] and not m['production_pass'] and m['signature'] is None
  assert m['requirements']=={'maintenance_supervisor_min':'0.3.22','update_engine_min':'0.3.22'} and m['targets']['local']['managed_tree_sha256']==TREE(old)
  assert m['artifacts']['local-web']['sha256']==H(lc)
  inv=json.loads(old['resources/local-managed-files-v1.json']);assert set(inv['files'])==set(raw)
  d['resources/local-managed-files-v1.json']=J(inv)
 else:
  m=json.loads(outer['manifest.json']);managed0={n[8:]:v for n,v in outer.items() if n.startswith('payload/')}
  assert set(outer)=={'manifest.json'}|{'payload/'+n for n in managed0}
  protected=set(old)-set(managed0)
  assert len(managed0)==253 and protected==set(PROTECTED) and all(old[n]==v for n,v in managed0.items())
  assert all(H(old[n])==H(raw[n])==p for n,p in PROTECTED.items())
  assert m['target_managed_tree_sha256']==TREE(managed0) and m['provenance']['installation_authorized'] is False
  k='src/Update/emergency-owner-v1.json';o=json.loads(old[k]);assert o['release_version']==m['version'] and o['sha256']==H(raw['src/Update/EmergencyOwnerCandidate.php']);o['release_version']=s['version'];d[k]=J(o)
 ex|=protected
 assert CANON(old,ex)==ident['source']['canonical_tree_sha256']
 ident.update(version=s['version'],release_set_id=s['rid'],qualification={'tier':'QUARANTINED_EXACT_CANDIDATE','claim_rule':'QA only; no installation or delivery authorized; exact new package and applicable runtime gates required.'})
 ident['source'].update(canonical_tree_sha256=CANON(d,ex),canonical_file_count=len(set(d)-ex),managed_file_count=len(set(d)-protected),source_ref='SHA256:'+SOURCE+' A23-59 frozen QA source')
 d['resources/release-identity-v1.json']=J(ident)
 p=json.loads(old['resources/build-provenance.json'])
 p.update(version=s['version'],release_set_id=s['rid'],consolidated_source_sha256=SOURCE,source='sha256:'+SOURCE,classification='QUARANTINED_EXACT_CANDIDATE',scope='A23-59: approved Back and acceptance-copy fixes, exact new package qualification pending',operator_warning='QA ONLY; DO NOT INSTALL OR DISTRIBUTE',full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,public_unchanged=False)
 d['resources/build-provenance.json']=J(p)
 assert set(d)==set(raw) and {n for n in d if d[n]!=raw[n]}<=meta and sql(d)==sql(old)
 assert {n for n in d if d[n]!=old[n]}-meta==set(pins)
 assert CANON(d,ex)==ident['source']['canonical_tree_sha256']
 clean=pack(d); managed={n:v for n,v in d.items() if n not in protected}
 if c=='local':
  target=m['targets']['local'];target.update(version=s['version'],release_id=s['rid'],managed_tree_sha256=TREE(d),managed_files=len(d))
  m['artifacts']['local-web'].update(sha256=H(clean),size_bytes=len(clean))
  m.update(release_set_id=s['rid'],sequence=202612010004,status='QUARANTINED_RELEASE_CANDIDATE',for_install=False,production_pass=False,signature=None)
  m['qualification']={k:(False if isinstance(v,bool) else v) for k,v in m['qualification'].items()}
  m['qa_notes']={'scope':'A23-59 Local QA ONLY; new exact package pending','source_sha256':SOURCE,'maintenance_core_ref':'f38c20083068e540d593876a2c527c51e0157f92','operator_install_allowed':False,'candidate_gate':'NEW_EXACT_LOCAL_RUNTIME_AND_DELIVERY_RECEIPTS_REQUIRED'}
  update=pack({'artifacts/local/web.zip':clean,'release-set.json':J(m)})
  assert read(update)['artifacts/local/web.zip']==clean
 else:
  m.update(version=s['version'],target_managed_tree_sha256=TREE(managed),files=[{'path':n,'sha256':H(v),'size':len(v)} for n,v in sorted(managed.items())])
  m['provenance'].update(build='A23-59 Public QA candidate',source_archive_sha256=SOURCE,origin_package_sha256=H(lu),modified_files=sorted(set(m['provenance']['modified_files'])|{n for n in managed if managed[n]!=managed0[n]}),release_qualification='QUARANTINED_EXACT_CANDIDATE',qualification_qa_run='NOT_RUN_EXACT_NEW_BYTES',installation_authorized=False,production_host_qualified=False,offline_qualified=False,host_operator_note='QA ONLY; no installation or distribution; independent version-bound owner transition required.')
  update=pack({'manifest.json':J(m)}|{'payload/'+n:v for n,v in managed.items()})
  assert all('payload/'+n not in read(update) for n in protected)
  assert all(H(d[n])==PROTECTED[n] for n in protected)
 oldm=json.loads(outer['release-set.json' if c=='local' else 'manifest.json'])
 if c=='local':
  assert all(m[k]==oldm[k] for k in ('supported_baselines','requirements','database','recovery','install_plan','pre_update_backup_policy','mutation_policy','compatibility'))
 else:assert m['compatibility']==oldm['compatibility'] and m['contracts']==oldm['contracts']
 stem=c.upper()+'-'+s['code'].upper()
 files={stem+('-CLEAN-WEB' if c=='local' else '-CLEAN')+'-QA-NOT-INSTALL.zip':clean,stem+'-UPDATE-QA-NOT-INSTALL.zip':update}
 for n,b in files.items():(out/n).write_bytes(b)
 packages=[{'file':n,'sha256':H(b),'kind':c+('-clean' if 'CLEAN' in n else '-update'),'component':c,'version':s['version']} for n,b in files.items()]

 art='SOKNA-A23-59-'+c.upper()+'-FACTORY-QA-NOT-INSTALL'

 receipt={'status':'PASS_EXACT_A23_59_SOURCE_PROJECTION_QA_ONLY','component':c,'source_sha256':SOURCE,'parent_sha256':PARENT,'source_files':len(raw),'raw_tree_sha256':TREE(raw),'managed_tree_sha256':TREE(managed),'functional_changed_paths':sorted(pins),'metadata_delta':sorted(n for n in d if d[n]!=raw[n]),'migration_count':len(sql(d)),'previous_sql_unchanged':True,'protected_pins':{n:H(d[n]) for n in sorted(protected)},'packages':packages,'source_approved':False,'operator_package_created':False,'production_authorized':False,'delivery_authorized':False,'exact_new_runtime_qualified':False,'windows_policy':'KEEP','version_registry_reserved':False}
 receipt_bytes=J(receipt)
 (out/'producer-receipt.json').write_bytes(receipt_bytes)
 (out/'candidate-contract.json').write_bytes(J({'schema':'sokna-candidate-contract-v1','component':c,'producer':{'run_id':'same_run','artifact':art},'source_authority':{'approved_checkpoint':'A23-59-QA-CANDIDATE-ONLY','source_sha256':SOURCE},'packages':packages,'supporting_files':[{'file':'producer-receipt.json','sha256':H(receipt_bytes)}],'production_authorized':False,'delivery_authorized':False}))
 print(json.dumps(receipt,indent=2))
if __name__=='__main__':
 if sys.argv[1]=='reproduce-source':reproduce_source(*map(P,sys.argv[2:]))
 else:main()
