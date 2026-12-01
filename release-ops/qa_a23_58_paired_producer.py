"""A23-58 exact source projection: quarantined QA packages only, same-run factory.
Use unchanged qualified predecessor contracts, not predecessor acceptance. No operator stamp."""
import hashlib,io,json,os,pathlib,stat,sys,zipfile
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda d:(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
TREE=lambda d:H(''.join(n+'\0'+H(v)+'\n' for n,v in sorted(d.items())).encode())
CANON=lambda d,ex:H(''.join(n+'\0'+str(len(v))+'\0'+H(v)+'\n' for n,v in sorted(d.items()) if n not in ex).encode())
SOURCE='ff5a6d9607a3e729f0cdb923efd9478fe28f9e4c52272cad15774260fc22a7ef'
PARENT='e33e9242e94bc3baf90b222e4513cf07457d6466d946f2fa1279fec149ffeb09'
SPEC={
 'local':{'count':627,'sql':93,'tree':'39e6f427affb6bd027b9906eea7bfd85bcee90c474ee2803a7f369ca121058de','css':'public/assets/product-ui.css','before':'f3f87a98be2c51744fdca08e5c0efa6ab174b19f8e4214a5faff7392c5324874','after':'ce692c172f21bd37c522357f0aadad20846b1449f99f9fd3639a3124175a6114','old_clean':'LOCAL-231GS-CLEAN-WEB-QA-NOT-INSTALL.zip','old_update':'LOCAL-231GS-UPDATE-QA-NOT-INSTALL.zip','old_clean_sha':'22b65644768b6b29c4020317710468a8b24966f00791fe4864b4d0442d2d3468','old_update_sha':'5c57e39353c4bca8142d81e1256737e89388ca84b732093523f56c5cd3ed7264','old_source':PARENT,'code':'231gt','version':'3.0.0-g6.2-workspace.231gt-a23-58-qa-20261201','rid':'sokna-local-231gt-a23-58-qa-20261201'},
 'public':{'count':259,'sql':13,'tree':'641598cb4729bfdc096733176c6698f3fc58cc32ed03624cd299339f1b820140','css':'assets/product-ui.css','before':'43d426fa003f83c39cf9dd653cd0379960e7935d77fa199f74b54fda4cf0dd2e','after':'f73b7b0dee527636f943ceeca1328168c9476722eab2faae5abae88adf6d5e7b','old_clean':'PUBLIC-35JI-CLEAN-QA-NOT-INSTALL.zip','old_update':'PUBLIC-35JI-UPDATE-QA-NOT-INSTALL.zip','old_clean_sha':'db7aeba8033eba6fbd56f92d6adedcacfd6bdaf00c8e3089d895e56a605ccc99','old_update_sha':'cea70bb91cea1840ad00d512162fc92b5fb083b1c0ad5b97635319aca85c3313','old_source':'9424b2d5d12b9194602bf32602a3935209ff56a8d49b512730213a9f919151b4','code':'35jj','version':'3.0.0-g3.6-workspace.35jj-a23-58-qa-20261201','rid':'sokna-public-35jj-a23-58-qa-20261201'}}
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

def reproduce_source(parent,delta,out):
 # Reproduction of the independently verified local source integration.
 # The locally generated receipt is pinned by SHA, not claimed as a new browser run.
 assert __debug__ and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
 _,old=load(parent,PARENT)
 m=json.loads(old['candidate-manifest.json']);assert m['stage']=='A23-57' and not m['production_authorized'] and not m['delivery_authorized']
 patch=delta.read_bytes();assert H(patch)=='de8e6b5549660d5b6ed92b41b509c988b7255b7a1d138f70d56ddbd9f840d4e9'
 new={n:v for n,v in old.items() if n.startswith('source/')};assert len(new)==886
 changes=m['changed_or_added_relative_to_a21'].copy();assert len(changes)==40
 pins={c+'/'+s['css']:{'before':s['before'],'after':s['after']} for c,s in SPEC.items()}
 for n,pin in pins.items():
  key='source/'+n;assert H(new[key])==pin['before'] and changes[n]['after']==pin['before'];new[key]+=patch;assert H(new[key])==pin['after'];changes[n]=dict(changes[n],after=pin['after'])
 assert {n.removeprefix('source/') for n,v in new.items() if v!=old[n]}==set(pins)
 assert all(H(new['source/'+n])==p['after'] for n,p in changes.items())
 import difflib
 diff=''.join(''.join(difflib.unified_diff(old['source/'+n].decode().splitlines(True),new['source/'+n].decode().splitlines(True),fromfile='a/'+n,tofile='b/'+n)) for n in sorted(pins)).encode()
 assert H(diff)=='bfb7673d07deb368d8717227a013ceabe440afc559b5f39b724088a67a8e94c1'
 manifest=dict(m,stage='A23-58',scope='A23-57 print preview correction plus scoped desktop Hall toolbar CSS wrap; no SQL, JS, PHP or Windows changes from A23-57',parent_archive_sha256=PARENT,parent_delta=pins,changed_or_added_relative_to_a21=changes,incremental_patch_sha256=H(diff),parent_metadata_sha256=H(old['candidate-manifest.json']),parent_product_files_unchanged=884,qa_evidence={'desktop_layout_receipt_sha256':'b5a36503f51f7f7af37249d4054303adfd3c2520a36bab48ec5445af49410610','desktop_layout_cases':40,'mobile_geometry_unchanged_cases':24,'scope':'offline real PHP shell with synthetic permissions and zones; static CSS geometry and trial clicks; no actual authenticated route or field host','actual_field_tested':False},integrated_new_package_qa=False,factory_accepted=False,production_authorized=False,delivery_authorized=False)
 raw=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode();assert H(raw)=='3cab63ff8cf9fc8888fcbe50bcef58b2db2ca1141b79c9fac774e12f7b28d121'
 blob=pack(new|{'candidate-manifest.json':raw,'README-DO-NOT-INSTALL-FA.txt':'سورس A23-58 فقط برای QA؛ اصلاح محدود نوار سالن دسکتاپ در Local و Public. نصب و تحویل مجاز نیست.\n'.encode()});assert H(blob)==SOURCE
 r={'status':'PASS_EXACT_SOURCE_INTEGRATION_QA_ONLY','source_sha256':SOURCE,'parent_sha256':PARENT,'unchanged':884,'source_approved':False,'factory_accepted':False,'operator_package_created':False,'production_authorized':False,'delivery_authorized':False,'layout_evidence_origin':'previous local run; not rerun here'}
 for c,s in SPEC.items():
  prefix='source/'+c+'/';tree={n[len(prefix):]:v for n,v in new.items() if n.startswith(prefix)};assert len(tree)==s['count'] and TREE(tree)==s['tree'];assert len(sql(tree))==s['sql'] and sql(tree)==sql({n[len(prefix):]:v for n,v in old.items() if n.startswith(prefix)});r[c+'_tree']=TREE(tree)
 out.mkdir(parents=True,exist_ok=False);(out/'SOKNA-A23-58-CUMULATIVE-SOURCE-QA-ONLY.zip').write_bytes(blob);(out/'source-integration-receipt.json').write_bytes(J(r))

def main():
 assert __debug__ and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
 c=sys.argv[1];s=SPEC[c];srcdir,priordir,out=map(P,sys.argv[2:]);out.mkdir(parents=True,exist_ok=False)
 _,src=load(srcdir/'SOKNA-A23-58-CUMULATIVE-SOURCE-QA-ONLY.zip',SOURCE)
 sm=json.loads(src['candidate-manifest.json']);r=json.loads((srcdir/'source-integration-receipt.json').read_text())
 assert r['status']=='PASS_EXACT_SOURCE_INTEGRATION_QA_ONLY' and r['source_sha256']==SOURCE and r['parent_sha256']==PARENT and r['unchanged']==884
 assert all(r[k] is False for k in ('source_approved','factory_accepted','operator_package_created','production_authorized','delivery_authorized'))
 assert sm['stage']=='A23-58' and sm['parent_archive_sha256']==PARENT and not sm['production_authorized'] and not sm['delivery_authorized']
 assert len(sm['changed_or_added_relative_to_a21'])==40 and len(sm['parent_delta'])==2
 assert all(H(src['source/'+n])==p['after'] for n,p in sm['changed_or_added_relative_to_a21'].items())
 assert len([n for n in src if n.startswith('source/')])==886
 raw={n[len('source/'+c+'/'):]:v for n,v in src.items() if n.startswith('source/'+c+'/')}
 assert len(raw)==s['count'] and TREE(raw)==r[c+'_tree']==s['tree'] and len(sql(raw))==s['sql']
 assert sm['parent_delta'][c+'/'+s['css']]=={'before':s['before'],'after':s['after']}
 lc,old=load(priordir/s['old_clean'],s['old_clean_sha']);lu,outer=load(priordir/s['old_update'],s['old_update_sha'])
 contract=json.loads((priordir/'candidate-contract.json').read_text())
 assert not contract['production_authorized'] and not contract['delivery_authorized']
 assert contract['source_authority']['source_sha256']==s['old_source']
 assert {x['file']:x['sha256'] for x in contract['packages']}=={s['old_clean']:H(lc),s['old_update']:H(lu)}
 meta=COMMON|({'resources/local-managed-files-v1.json'} if c=='local' else {'src/Update/emergency-owner-v1.json'})
 assert set(raw)==set(old) and H(raw[s['css']])==s['after'] and H(old[s['css']])==s['before']
 assert {n for n in raw if raw[n]!=old[n]}-meta=={s['css']}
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
 ident['source'].update(canonical_tree_sha256=CANON(d,ex),canonical_file_count=len(set(d)-ex),managed_file_count=len(set(d)-protected),source_ref='SHA256:'+SOURCE+' A23-58 frozen QA source')
 d['resources/release-identity-v1.json']=J(ident)
 p=json.loads(old['resources/build-provenance.json'])
 p.update(version=s['version'],release_set_id=s['rid'],consolidated_source_sha256=SOURCE,source='sha256:'+SOURCE,classification='QUARANTINED_EXACT_CANDIDATE',scope='A23-58: scoped desktop Hall toolbar CSS correction, exact new package qualification pending',operator_warning='QA ONLY; DO NOT INSTALL OR DISTRIBUTE',full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,public_unchanged=False)
 d['resources/build-provenance.json']=J(p)
 assert set(d)==set(raw) and {n for n in d if d[n]!=raw[n]}<=meta and sql(d)==sql(old)
 assert {n for n in d if d[n]!=old[n]}-meta=={s['css']}
 assert CANON(d,ex)==ident['source']['canonical_tree_sha256']
 clean=pack(d); managed={n:v for n,v in d.items() if n not in protected}
 if c=='local':
  target=m['targets']['local'];target.update(version=s['version'],release_id=s['rid'],managed_tree_sha256=TREE(d),managed_files=len(d))
  m['artifacts']['local-web'].update(sha256=H(clean),size_bytes=len(clean))
  m.update(release_set_id=s['rid'],sequence=202612010003,status='QUARANTINED_RELEASE_CANDIDATE',for_install=False,production_pass=False,signature=None)
  m['qualification']={k:(False if isinstance(v,bool) else v) for k,v in m['qualification'].items()}
  m['qa_notes']={'scope':'A23-58 Local QA ONLY; new exact package pending','source_sha256':SOURCE,'maintenance_core_ref':'f38c20083068e540d593876a2c527c51e0157f92','operator_install_allowed':False,'candidate_gate':'NEW_EXACT_LOCAL_RUNTIME_AND_DELIVERY_RECEIPTS_REQUIRED'}
  update=pack({'artifacts/local/web.zip':clean,'release-set.json':J(m)})
  assert read(update)['artifacts/local/web.zip']==clean
 else:
  m.update(version=s['version'],target_managed_tree_sha256=TREE(managed),files=[{'path':n,'sha256':H(v),'size':len(v)} for n,v in sorted(managed.items())])
  m['provenance'].update(build='A23-58 Public QA candidate',source_archive_sha256=SOURCE,origin_package_sha256=H(lu),modified_files=sorted(set(m['provenance']['modified_files'])|{n for n in managed if managed[n]!=managed0[n]}),release_qualification='QUARANTINED_EXACT_CANDIDATE',qualification_qa_run='NOT_RUN_EXACT_NEW_BYTES',installation_authorized=False,production_host_qualified=False,offline_qualified=False,host_operator_note='QA ONLY; no installation or distribution; independent version-bound owner transition required.')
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
 expected={'local':['48ee97aee2d9fa53f109f3d35190b0c3d485bc4fba263a950bc8ff0d73043e12','ba1de867ed95f6a65c526e5271912ce2cd507297038c912f1b4419bf9b527009'],'public':['8cefb0ef87bfd4ee8b75fc57e586d57f3cd88777883edf45e96c9b16e040b31d','6e34cc352ffc6f427a6997dd7356fcb75ed32d0fd2bf050755801dc4e47a1dfe']}
 assert [p['sha256'] for p in packages]==expected[c], 'PACKAGE_BYTES_CHANGED_AFTER_CONTRACT_FIX'
 art='SOKNA-A23-58-'+c.upper()+'-FACTORY-QA-NOT-INSTALL'

 receipt={'status':'PASS_EXACT_A23_58_SOURCE_PROJECTION_QA_ONLY','component':c,'source_sha256':SOURCE,'parent_sha256':PARENT,'source_files':len(raw),'raw_tree_sha256':TREE(raw),'managed_tree_sha256':TREE(managed),'functional_changed_paths':[s['css']],'metadata_delta':sorted(n for n in d if d[n]!=raw[n]),'migration_count':len(sql(d)),'previous_sql_unchanged':True,'protected_pins':{n:H(d[n]) for n in sorted(protected)},'packages':packages,'source_approved':False,'operator_package_created':False,'production_authorized':False,'delivery_authorized':False,'exact_new_runtime_qualified':False,'windows_policy':'KEEP','version_registry_reserved':False}
 receipt_bytes=J(receipt)
 (out/'producer-receipt.json').write_bytes(receipt_bytes)
 (out/'candidate-contract.json').write_bytes(J({'schema':'sokna-candidate-contract-v1','component':c,'producer':{'run_id':'same_run','artifact':art},'source_authority':{'approved_checkpoint':'A23-58-QA-CANDIDATE-ONLY','source_sha256':SOURCE},'packages':packages,'supporting_files':[{'file':'producer-receipt.json','sha256':H(receipt_bytes)}],'production_authorized':False,'delivery_authorized':False}))
 print(json.dumps(receipt,indent=2))
if __name__=='__main__':
 if sys.argv[1]=='reproduce-source':reproduce_source(*map(P,sys.argv[2:]))
 else:main()
