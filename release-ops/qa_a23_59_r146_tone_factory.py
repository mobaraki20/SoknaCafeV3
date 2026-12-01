"""A23-59 R146 tone correction, QA only. Exact predecessor source and packages.
No Windows, host, production, or operator action."""
import os,sys,pathlib,json
from qa_a23_59_paired_producer import H,J,TREE,CANON,PROTECTED,COMMON,read,pack,load,sql
P=pathlib.Path
R=json.loads(P(__file__).with_name('a23-59-r146-tone-candidate.json').read_text())
SOURCE=R['source_sha256'];PARENT=R['parent_sha256']
S={
'local':dict(code='231gv',version='3.0.0-g6.2-workspace.231gv-a23-59-r146-tone-qa-20261201',rid='sokna-local-231gv-a23-59-r146-tone-qa-20261201',files=627,sql=93,old_clean='LOCAL-231GU-CLEAN-WEB-QA-NOT-INSTALL.zip',old_update='LOCAL-231GU-UPDATE-QA-NOT-INSTALL.zip',clean_sha='b8b7bef7a8bf72f837d6a001d11f4140cafb557ab60d501af656984b3b617f87',update_sha='cb513bca4c01fbc7aa58d3c2760730c4f75ba3afde748aaf43c40f9f886f723c',old_source='fc4ff35db3bf5660a1e009641807d5ebeac3700a9a41400a1768559a1fcb31ed'),
'public':dict(code='35jm',version='3.0.0-g3.6-workspace.35jm-a23-59-r146-tone-qa-20261201',rid='sokna-public-35jm-a23-59-r146-tone-qa-20261201',files=259,sql=13,old_clean='PUBLIC-35JL-CLEAN-QA-NOT-INSTALL.zip',old_update='PUBLIC-35JL-UPDATE-QA-NOT-INSTALL.zip',clean_sha='d5a90faac5c7f279f4fc13e823a8bad8ca595d6bfc3398e209e76334766f19b7',update_sha='ea18125f376ff53a4c3ca40076dda359d13c92da3229f41b005b6324755abced',old_source=PARENT)}
def main():
 assert __debug__ and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
 c=sys.argv[1];s=S[c];parent,prior,out,srcout=map(P,sys.argv[2:])
 assert all(R[k] is False for k in ('source_approved','factory_accepted','operator_package_created','production_authorized','delivery_authorized'))
 _,old=load(parent,PARENT)
 m=json.loads(old['candidate-manifest.json']);assert m['stage']=='A23-59-R146-CORRECTION-CANDIDATE'
 new={n:v for n,v in old.items() if n.startswith('source/')};assert len(new)==886
 changes=m['changed_or_added_relative_to_a21'].copy();assert len(changes)==43
 delta=R['delta']
 for n,p in delta.items():
  k='source/'+n;raw=new[k];assert H(raw)==p['before'] and raw.count(b"{tone:'error'}")==p['count']
  fixed=raw.replace(b"{tone:'error'}",b"{tone:'danger'}")
  assert fixed.replace(b"{tone:'danger'}",b"{tone:'error'}")==raw and H(fixed)==p['after']
  assert n not in changes;changes[n]={'before':p['before'],'after':p['after']};new[k]=fixed
 assert len(changes)==45 and all(H(new['source/'+n])==p['after'] for n,p in changes.items())
 assert {n.removeprefix('source/') for n,v in new.items() if old[n]!=v}==set(delta)
 manifest=dict(m,stage='A23-59-R146-TONE-CORRECTION-CANDIDATE',scope='Only five invalid settlement toast tone values changed from error to danger. Financial guards and all other product bytes preserved.',parent_archive_sha256=PARENT,parent_delta=delta,changed_or_added_relative_to_a21=changes,parent_metadata_sha256=H(old['candidate-manifest.json']),parent_product_files_unchanged=884,qa_evidence={'prior_evidence_preserved_in_parent':True,'exact_tone_guard_browser_receipt_sha256':R['test_receipt_sha256'],'baseline_failures':10,'candidate_passes':10},integrated_new_package_qa=False,factory_accepted=False,production_authorized=False,delivery_authorized=False)
 rawmanifest=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode();assert H(rawmanifest)==R['manifest_sha256']
 blob=pack(new|{'candidate-manifest.json':rawmanifest,'README-DO-NOT-INSTALL-FA.txt':'اصلاح محدود نوع اعلان تسویه؛ صرفاً QA، نصاب نیست.\n'.encode()});assert H(blob)==SOURCE,H(blob)
 srcout.mkdir(parents=True,exist_ok=False);(srcout/R['source_archive']).write_bytes(blob)
 prefix='source/'+c+'/';raw={n[len(prefix):]:v for n,v in new.items() if n.startswith(prefix)}
 assert len(raw)==s['files'] and TREE(raw)==R['trees'][c] and len(sql(raw))==s['sql']
 lc,prev=load(prior/s['old_clean'],s['clean_sha']);lu,outer=load(prior/s['old_update'],s['update_sha'])
 contract=json.loads((prior/'candidate-contract.json').read_text());assert contract['source_authority']['source_sha256']==s['old_source'] and not contract['production_authorized'] and not contract['delivery_authorized']
 assert {x['file']:x['sha256'] for x in contract['packages']}=={s['old_clean']:H(lc),s['old_update']:H(lu)}
 meta=COMMON|({'resources/local-managed-files-v1.json'} if c=='local' else {'src/Update/emergency-owner-v1.json'})
 pins={n.split('/',1)[1] for n in delta if n.startswith(c+'/')};assert len(pins)==1
 assert set(raw)==set(prev) and {n for n in raw if raw[n]!=prev[n]}-meta==pins and sql(raw)==sql(prev)
 assert all(H(prev[n])==delta[c+'/'+n]['before'] and H(raw[n])==delta[c+'/'+n]['after'] for n in pins)
 d=raw.copy();d['VERSION.txt']=(s['version']+'\n').encode()
 ident=json.loads(prev['resources/release-identity-v1.json']);ex=set(ident['source']['digest_excludes']);protected=set()
 if c=='local':
  assert set(outer)=={'release-set.json','artifacts/local/web.zip'} and outer['artifacts/local/web.zip']==lc
  m=json.loads(outer['release-set.json']);assert not m['for_install'] and not m['production_pass'] and m['signature'] is None
  assert m['requirements']=={'maintenance_supervisor_min':'0.3.22','update_engine_min':'0.3.22'} and m['targets']['local']['managed_tree_sha256']==TREE(prev)
  assert m['artifacts']['local-web']['sha256']==H(lc)
  inv=json.loads(prev['resources/local-managed-files-v1.json']);assert set(inv['files'])==set(raw)
  d['resources/local-managed-files-v1.json']=J(inv)
 else:
  m=json.loads(outer['manifest.json']);managed0={n[8:]:v for n,v in outer.items() if n.startswith('payload/')};assert set(outer)=={'manifest.json'}|{'payload/'+n for n in managed0}
  protected=set(prev)-set(managed0);assert len(managed0)==253 and protected==set(PROTECTED) and all(prev[n]==v for n,v in managed0.items())
  assert all(H(prev[n])==H(raw[n])==p for n,p in PROTECTED.items())
  assert m['target_managed_tree_sha256']==TREE(managed0) and m['provenance']['installation_authorized'] is False
  k='src/Update/emergency-owner-v1.json';o=json.loads(prev[k]);assert o['release_version']==m['version'] and o['sha256']==H(raw['src/Update/EmergencyOwnerCandidate.php']);o['release_version']=s['version'];d[k]=J(o)
 ex|=protected;assert CANON(prev,ex)==ident['source']['canonical_tree_sha256']
 ident.update(version=s['version'],release_set_id=s['rid'],qualification={'tier':'QUARANTINED_EXACT_CANDIDATE','claim_rule':'QA only; no installation or delivery authorized; exact new package and applicable runtime gates required.'})
 ident['source'].update(canonical_tree_sha256=CANON(d,ex),canonical_file_count=len(set(d)-ex),managed_file_count=len(set(d)-protected),source_ref='SHA256:'+SOURCE+' A23-59 R146 tone correction frozen QA source');d['resources/release-identity-v1.json']=J(ident)
 p=json.loads(prev['resources/build-provenance.json']);p.update(version=s['version'],release_set_id=s['rid'],consolidated_source_sha256=SOURCE,source='sha256:'+SOURCE,classification='QUARANTINED_EXACT_CANDIDATE',scope='A23-59 R146 tone correction only; exact runtime qualification pending',operator_warning='QA ONLY; DO NOT INSTALL OR DISTRIBUTE',full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,public_unchanged=False);d['resources/build-provenance.json']=J(p)
 assert set(d)==set(raw) and {n for n in d if d[n]!=raw[n]}<=meta and sql(d)==sql(prev)
 assert {n for n in d if d[n]!=prev[n]}-meta==pins and CANON(d,ex)==ident['source']['canonical_tree_sha256']
 clean=pack(d);managed={n:v for n,v in d.items() if n not in protected}
 if c=='local':
  target=m['targets']['local'];target.update(version=s['version'],release_id=s['rid'],managed_tree_sha256=TREE(d),managed_files=len(d))
  m['artifacts']['local-web'].update(sha256=H(clean),size_bytes=len(clean))
  m.update(release_set_id=s['rid'],sequence=202612010005,status='QUARANTINED_RELEASE_CANDIDATE',for_install=False,production_pass=False,signature=None)
  m['qualification']={k:(False if isinstance(v,bool) else v) for k,v in m['qualification'].items()}
  m['qa_notes']={'scope':'A23-59 R146 tone correction Local QA ONLY','source_sha256':SOURCE,'maintenance_core_ref':'f38c20083068e540d593876a2c527c51e0157f92','operator_install_allowed':False,'candidate_gate':'NEW_EXACT_LOCAL_RUNTIME_AND_DELIVERY_RECEIPTS_REQUIRED'}
  update=pack({'artifacts/local/web.zip':clean,'release-set.json':J(m)});assert read(update)['artifacts/local/web.zip']==clean
 else:
  m.update(version=s['version'],target_managed_tree_sha256=TREE(managed),files=[{'path':n,'sha256':H(v),'size':len(v)} for n,v in sorted(managed.items())])
  m['provenance'].update(build='A23-59 R146 tone correction Public QA candidate',source_archive_sha256=SOURCE,origin_package_sha256=H(lu),modified_files=sorted(set(m['provenance']['modified_files'])|{n for n in managed if managed[n]!=managed0[n]}),release_qualification='QUARANTINED_EXACT_CANDIDATE',qualification_qa_run='NOT_RUN_EXACT_NEW_BYTES',installation_authorized=False,production_host_qualified=False,offline_qualified=False,host_operator_note='QA ONLY; no installation or distribution; independent version-bound owner transition required.')
  update=pack({'manifest.json':J(m)}|{'payload/'+n:v for n,v in managed.items()});assert all('payload/'+n not in read(update) for n in protected) and all(H(d[n])==PROTECTED[n] for n in protected)
 oldm=json.loads(outer['release-set.json' if c=='local' else 'manifest.json'])
 if c=='local':assert all(m[k]==oldm[k] for k in ('supported_baselines','requirements','database','recovery','install_plan','pre_update_backup_policy','mutation_policy','compatibility'))
 else:assert m['compatibility']==oldm['compatibility'] and m['contracts']==oldm['contracts']
 stem=c.upper()+'-'+s['code'].upper();files={stem+('-CLEAN-WEB' if c=='local' else '-CLEAN')+'-QA-NOT-INSTALL.zip':clean,stem+'-UPDATE-QA-NOT-INSTALL.zip':update}
 out.mkdir(parents=True,exist_ok=False)
 for n,b in files.items():(out/n).write_bytes(b)
 packages=[{'file':n,'sha256':H(b),'kind':c+('-clean' if 'CLEAN' in n else '-update'),'component':c,'version':s['version']} for n,b in files.items()]
 art='SOKNA-A23-59-R146-TONE-'+c.upper()+'-FACTORY-QA-NOT-INSTALL'
 receipt={'status':'PASS_EXACT_R146_TONE_SOURCE_PROJECTION_QA_ONLY','component':c,'source_sha256':SOURCE,'parent_sha256':PARENT,'source_files':len(raw),'raw_tree_sha256':TREE(raw),'managed_tree_sha256':TREE(managed),'functional_changed_paths':sorted(pins),'metadata_delta':sorted(n for n in d if d[n]!=raw[n]),'migration_count':len(sql(d)),'previous_sql_unchanged':True,'protected_pins':{n:H(d[n]) for n in sorted(protected)},'packages':packages,'source_approved':False,'operator_package_created':False,'production_authorized':False,'delivery_authorized':False,'exact_new_runtime_qualified':False,'windows_policy':'KEEP','version_registry_reserved':False}
 receipt_bytes=J(receipt);(out/'producer-receipt.json').write_bytes(receipt_bytes)
 (out/'candidate-contract.json').write_bytes(J({'schema':'sokna-candidate-contract-v1','component':c,'producer':{'run_id':'same_run','artifact':art},'source_authority':{'approved_checkpoint':'A23-59-R146-TONE-QA-CANDIDATE-ONLY','source_sha256':SOURCE},'packages':packages,'supporting_files':[{'file':'producer-receipt.json','sha256':H(receipt_bytes)}],'production_authorized':False,'delivery_authorized':False}))
 print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
