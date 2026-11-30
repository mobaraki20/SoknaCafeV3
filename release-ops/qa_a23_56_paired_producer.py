"""A23-56 exact source projection: quarantined QA packages only, same-run factory.
Use unchanged qualified predecessor contracts, not predecessor acceptance. No operator stamp."""
import hashlib,io,json,os,pathlib,stat,sys,zipfile
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda d:(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
TREE=lambda d:H(''.join(n+'\0'+H(v)+'\n' for n,v in sorted(d.items())).encode())
CANON=lambda d,ex:H(''.join(n+'\0'+str(len(v))+'\0'+H(v)+'\n' for n,v in sorted(d.items()) if n not in ex).encode())
SOURCE='9424b2d5d12b9194602bf32602a3935209ff56a8d49b512730213a9f919151b4'
PARENT='d516163f3092f8f2cca25befbf8a4e83f55eebc0def862a05311ada0bf92f5b5'
SPEC={
 'local':{'count':627,'sql':93,'tree':'3f162016e5e5a4205e3813bbc6c922d4c11cce8d61120f817fa8a4b0f2d6fc1b','css':'public/assets/product-ui.css','before':'bf62c759d955c677f420ae20c9cc7335585e440f298282da72cae4f6cedfc7fa','after':'f3f87a98be2c51744fdca08e5c0efa6ab174b19f8e4214a5faff7392c5324874','old_clean':'LOCAL-231GQ-CLEAN-WEB-QA-NOT-INSTALL.zip','old_update':'LOCAL-231GQ-UPDATE-QA-NOT-INSTALL.zip','old_clean_sha':'6568e1d672283c177e90da3f6a4e8bd7dd55c3caeeea2117320feb45d0c18742','old_update_sha':'0841e47cb33be3d9a6b25d3127b38af8dea15476287032148e7eeb4acf094bd2','old_source':'dc256b982d969970b05eda5706f6a14c915332129afc01c49d71699b827f779f','code':'231gr','version':'3.0.0-g6.2-workspace.231gr-a23-56-qa-20261201','rid':'sokna-local-231gr-a23-56-qa-20261201'},
 'public':{'count':259,'sql':13,'tree':'419eb7a38ea571c4e1f4dd2dcfa68b1c5db67a17f1d7bd180a583f67212db839','css':'assets/product-ui.css','before':'a1e79cd9edc3b36a987b8d730570896250a2ac72f50863664f93a579e0348c50','after':'43d426fa003f83c39cf9dd653cd0379960e7935d77fa199f74b54fda4cf0dd2e','old_clean':'PUBLIC-35JG-CLEAN-QA-NOT-INSTALL.zip','old_update':'PUBLIC-35JG-UPDATE-QA-NOT-INSTALL.zip','old_clean_sha':'913ead142eab481061cff7f12c7544612ed86d0c5986ff98068a38d676c77970','old_update_sha':'6e5be3523f65f1071fc52be730589e1b2620145016b03f3426ce085a552d1097','old_source':PARENT,'code':'35ji','version':'3.0.0-g3.6-workspace.35ji-a23-56-qa-20261201','rid':'sokna-public-35ji-a23-56-qa-20261201'}}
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
def main():
 assert __debug__ and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
 c=sys.argv[1];s=SPEC[c];srcdir,priordir,out=map(P,sys.argv[2:]);out.mkdir(parents=True,exist_ok=False)
 _,src=load(srcdir/'SOKNA-A23-56-CUMULATIVE-SOURCE-QA-ONLY.zip',SOURCE)
 sm=json.loads(src['candidate-manifest.json']);r=json.loads((srcdir/'source-integration-receipt.json').read_text())
 assert r['status']=='PASS_EXACT_SOURCE_INTEGRATION_QA_ONLY' and r['source_sha256']==SOURCE and r['parent_sha256']==PARENT and r['unchanged']==884
 assert all(r[k] is False for k in ('source_approved','factory_accepted','operator_package_created','production_authorized','delivery_authorized'))
 assert sm['stage']=='A23-56' and sm['parent_archive_sha256']==PARENT and not sm['production_authorized'] and not sm['delivery_authorized']
 assert len(sm['changed_or_added_relative_to_a21'])==39 and len(sm['parent_delta'])==2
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
 ident['source'].update(canonical_tree_sha256=CANON(d,ex),canonical_file_count=len(set(d)-ex),managed_file_count=len(set(d)-protected),source_ref='SHA256:'+SOURCE+' A23-56 frozen QA source')
 d['resources/release-identity-v1.json']=J(ident)
 p=json.loads(old['resources/build-provenance.json'])
 p.update(version=s['version'],release_set_id=s['rid'],consolidated_source_sha256=SOURCE,source='sha256:'+SOURCE,classification='QUARANTINED_EXACT_CANDIDATE',scope='A23-56: exact two CSS changes cumulatively; one per component; exact new package qualification pending',operator_warning='QA ONLY; DO NOT INSTALL OR DISTRIBUTE',full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,public_unchanged=False)
 d['resources/build-provenance.json']=J(p)
 assert set(d)==set(raw) and {n for n in d if d[n]!=raw[n]}<=meta and sql(d)==sql(old)
 assert {n for n in d if d[n]!=old[n]}-meta=={s['css']}
 assert CANON(d,ex)==ident['source']['canonical_tree_sha256']
 clean=pack(d); managed={n:v for n,v in d.items() if n not in protected}
 if c=='local':
  target=m['targets']['local'];target.update(version=s['version'],release_id=s['rid'],managed_tree_sha256=TREE(d),managed_files=len(d))
  m['artifacts']['local-web'].update(sha256=H(clean),size_bytes=len(clean))
  m.update(release_set_id=s['rid'],sequence=202612010001,status='QUARANTINED_RELEASE_CANDIDATE',for_install=False,production_pass=False,signature=None)
  m['qualification']={k:(False if isinstance(v,bool) else v) for k,v in m['qualification'].items()}
  m['qa_notes']={'scope':'A23-56 Local QA ONLY; new exact package pending','source_sha256':SOURCE,'maintenance_core_ref':'f38c20083068e540d593876a2c527c51e0157f92','operator_install_allowed':False,'candidate_gate':'NEW_EXACT_LOCAL_RUNTIME_AND_DELIVERY_RECEIPTS_REQUIRED'}
  update=pack({'artifacts/local/web.zip':clean,'release-set.json':J(m)})
  assert read(update)['artifacts/local/web.zip']==clean
 else:
  m.update(version=s['version'],target_managed_tree_sha256=TREE(managed),files=[{'path':n,'sha256':H(v),'size':len(v)} for n,v in sorted(managed.items())])
  m['provenance'].update(build='A23-56 Public QA candidate',source_archive_sha256=SOURCE,origin_package_sha256=H(lu),modified_files=sorted(set(m['provenance']['modified_files'])|{n for n in managed if managed[n]!=managed0[n]}),release_qualification='QUARANTINED_EXACT_CANDIDATE',qualification_qa_run='NOT_RUN_EXACT_NEW_BYTES',installation_authorized=False,production_host_qualified=False,offline_qualified=False,host_operator_note='QA ONLY; no installation or distribution; independent version-bound owner transition required.')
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
 expected={'local':['39401bbfd6a470c27d45b181980061431ebff72e4d28baac22fc2e2b6888617c','3f2fa6baf618b5b21c3fc7fca42addbea3f9349763cb6c523f27b61a4b409577'],'public':['db7aeba8033eba6fbd56f92d6adedcacfd6bdaf00c8e3089d895e56a605ccc99','cea70bb91cea1840ad00d512162fc92b5fb083b1c0ad5b97635319aca85c3313']}
 assert [p['sha256'] for p in packages]==expected[c], 'PACKAGE_BYTES_CHANGED_AFTER_CONTRACT_FIX'
 art='SOKNA-A23-56-'+c.upper()+'-FACTORY-QA-NOT-INSTALL'

 receipt={'status':'PASS_EXACT_A23_56_SOURCE_PROJECTION_QA_ONLY','component':c,'source_sha256':SOURCE,'parent_sha256':PARENT,'source_files':len(raw),'raw_tree_sha256':TREE(raw),'managed_tree_sha256':TREE(managed),'functional_changed_paths':[s['css']],'metadata_delta':sorted(n for n in d if d[n]!=raw[n]),'migration_count':len(sql(d)),'previous_sql_unchanged':True,'protected_pins':{n:H(d[n]) for n in sorted(protected)},'packages':packages,'source_approved':False,'operator_package_created':False,'production_authorized':False,'delivery_authorized':False,'exact_new_runtime_qualified':False,'windows_policy':'KEEP','version_registry_reserved':False}
 receipt_bytes=J(receipt)
 (out/'producer-receipt.json').write_bytes(receipt_bytes)
 (out/'candidate-contract.json').write_bytes(J({'schema':'sokna-candidate-contract-v1','component':c,'producer':{'run_id':'same_run','artifact':art},'source_authority':{'approved_checkpoint':'A23-56-QA-WORKING-ONLY','source_sha256':SOURCE},'packages':packages,'supporting_files':[{'file':'producer-receipt.json','sha256':H(receipt_bytes)}],'production_authorized':False,'delivery_authorized':False}))
 print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
