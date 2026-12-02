"""A23-59 followup: adapt the existing exact-source paired producer to one additive Local migration.
QA only. No installation, signing, production authorization or field acceptance."""
import base64,json,os,sys,zlib,pathlib
from qa_a23_59_paired_producer import H,J,TREE,CANON,PROTECTED,COMMON,read,pack,sql
P=pathlib.Path
BASE='78d78a372e835a01b0208d71a422cad5081b08afdde1817f43945a2f0b23f07f'
PAYLOAD='062ccaf058de24d0a9fed0ee0840e149ff7afbfc65e3a907442adcdd7cb9a2e9'
SOURCE_TREE='b90b265a543a749008dcd0ddd494e65c4788ecff02650533ade0d1a664d47946'
INPUT_ZIP='273d578dedffa6e00015d6252ef890c1872f3f84feb9daf7627e94d0863e3845'
NEW_SQL='database/migrations/0094_item_sale_discount.sql'
SPECS={
 'local':{'clean':'LOCAL-231GU-CLEAN-WEB-QA-NOT-INSTALL.zip','update':'LOCAL-231GU-UPDATE-QA-NOT-INSTALL.zip','clean_sha':'b8b7bef7a8bf72f837d6a001d11f4140cafb557ab60d501af656984b3b617f87','update_sha':'cb513bca4c01fbc7aa58d3c2760730c4f75ba3afde748aaf43c40f9f886f723c','source':'fc4ff35db3bf5660a1e009641807d5ebeac3700a9a41400a1768559a1fcb31ed','code':'231gv','version':'3.0.0-g6.2-workspace.231gv-a23-59-followup-qa-20261202'},
 'public':{'clean':'PUBLIC-35JL-CLEAN-QA-NOT-INSTALL.zip','update':'PUBLIC-35JL-UPDATE-QA-NOT-INSTALL.zip','clean_sha':'d5a90faac5c7f279f4fc13e823a8bad8ca595d6bfc3398e209e76334766f19b7','update_sha':'ea18125f376ff53a4c3ca40076dda359d13c92da3229f41b005b6324755abced','source':BASE,'code':'35jn','version':'3.0.0-g3.6-workspace.35jn-a23-59-followup-qa-20261202'}}
def ledger(d):
 return 'migration-ledger-sha256-v1:'+H(''.join(P(n).stem+'\0'+h+'\n' for n,h in sorted(sql(d).items())).encode())
def freeze(parent,delta_path,out):
 raw=parent.read_bytes();assert H(raw)==BASE
 old=read(raw);prior={n:v for n,v in old.items() if n.startswith('source/')};assert len(prior)==886
 payload=''.join(delta_path.read_text().split());assert H(payload.encode())==PAYLOAD
 delta=json.loads(zlib.decompress(base64.b64decode(payload,validate=True)));assert delta['parent_sha256']==BASE and delta['source_archive_sha256']==INPUT_ZIP and delta['source_tree_sha256']==SOURCE_TREE
 src=prior.copy()
 for n,change in delta['delta'].items():
  assert n.startswith('source/') and not P(n).is_absolute() and '..' not in P(n).parts
  assert (H(src[n]) if n in src else None)==change['before'];lines=src.get(n,b'').splitlines(keepends=True)
  for i,j,b in reversed(change['splices']):
   assert 0<=i<=j<=len(lines);lines[i:j]=base64.b64decode(b,validate=True).splitlines(keepends=True)
  src[n]=b''.join(lines);assert H(src[n])==change['after']
 assert len(src)==887 and len(delta['delta'])==18 and set(src)-set(prior)=={'source/local/'+NEW_SQL} and not set(prior)-set(src) and TREE(src)==SOURCE_TREE
 assert {n for n in src if src[n]!=prior.get(n)}==set(delta['delta'])
 m=delta['manifest'];assert all(m[k] is False for k in ('factory_accepted','integrated_new_package_qa','production_authorized','delivery_authorized'))
 assert len(m['changed_or_added_relative_to_a21'])==60 and all(H(src['source/'+n])==v['after'] for n,v in m['changed_or_added_relative_to_a21'].items())
 manifest=(json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode();frozen=pack(src|{'candidate-manifest.json':manifest,'README-DO-NOT-INSTALL-FA.txt':'فقط سورس آزمایشگاهی؛ نصب یا انتشار عملیاتی مجاز نیست.\n'.encode()})
 out.mkdir(parents=True,exist_ok=False);(out/'SOKNA-A23-59-FOLLOWUP-EXACT-SOURCE-QA-ONLY.zip').write_bytes(frozen)
 (out/'source-receipt.json').write_bytes(J({'source_sha256':H(frozen),'input_candidate_archive_sha256':INPUT_ZIP,'source_tree_sha256':SOURCE_TREE,'parent_sha256':BASE,'source_files':887,'exact_source_tree_verified':True,'exact_input_zip_bytes_claimed':False,'production_authorized':False,'delivery_authorized':False}))
 return src,H(frozen),delta

def project(c,src,source_sha,delta,prevdir,out):
 s=SPECS[c];old_clean=(prevdir/s['clean']).read_bytes();old_update=(prevdir/s['update']).read_bytes();assert H(old_clean)==s['clean_sha'] and H(old_update)==s['update_sha']
 contract=json.loads((prevdir/'candidate-contract.json').read_text());assert contract['component']==c and contract['source_authority']['source_sha256']==s['source'] and not contract['production_authorized'] and not contract['delivery_authorized']
 assert {x['file']:x['sha256'] for x in contract['packages']}=={s['clean']:H(old_clean),s['update']:H(old_update)}
 old=read(old_clean);outer=read(old_update);prefix='source/'+c+'/';raw={n[len(prefix):]:v for n,v in src.items() if n.startswith(prefix)};pins={n[len(prefix):]:v for n,v in delta['delta'].items() if n.startswith(prefix)}
 meta=COMMON|({'resources/local-managed-files-v1.json'} if c=='local' else {'src/Update/emergency-owner-v1.json'})
 assert set(old)<=set(raw) and set(raw)-set(old)==({NEW_SQL} if c=='local' else set());assert {n for n in raw if raw[n]!=old.get(n)}-meta==set(pins)
 assert all(H(raw[n])==v['after'] and (H(old[n]) if n in old else None)==v['before'] for n,v in pins.items());assert all(sql(raw).get(n)==v for n,v in sql(old).items());assert len(sql(raw))==(94 if c=='local' else 13)
 assert len(raw)==(628 if c=='local' else 259)
 protected=set();d=raw.copy();rid='sokna-'+c+'-'+s['code']+'-a23-59-followup-qa-20261202';version=s['version'];d['VERSION.txt']=(version+'\n').encode()
 if c=='local':
  assert set(outer)=={'release-set.json','artifacts/local/web.zip'} and outer['artifacts/local/web.zip']==old_clean
  m=json.loads(outer['release-set.json']);assert not m['for_install'] and not m['production_pass'] and m['signature'] is None
  assert m['requirements']=={'maintenance_supervisor_min':'0.3.22','update_engine_min':'0.3.22'} and m['targets']['local']['managed_tree_sha256']==TREE(old) and m['artifacts']['local-web']['sha256']==H(old_clean)
  inv=json.loads(old['resources/local-managed-files-v1.json']);assert set(inv['files'])==set(old);inv['files']=sorted(raw);d['resources/local-managed-files-v1.json']=J(inv)
  assert m['targets']['local']['schema_fingerprint']==ledger(old) and m['targets']['local']['migration_head']==P(max(sql(old))).stem
  assert P(NEW_SQL).stem not in m['database']['local']['migration_dag'];m['database']['local']['migration_dag'].append(P(NEW_SQL).stem)
 else:
  m=json.loads(outer['manifest.json']);managed0={n[8:]:v for n,v in outer.items() if n.startswith('payload/')};protected=set(old)-set(managed0)
  assert set(outer)=={'manifest.json'}|{'payload/'+n for n in managed0};assert protected==set(PROTECTED) and all(old[n]==v for n,v in managed0.items())
  assert all(H(old[n])==H(raw[n])==v for n,v in PROTECTED.items()) and m['target_managed_tree_sha256']==TREE(managed0) and not m['provenance']['installation_authorized']
  k='src/Update/emergency-owner-v1.json';o=json.loads(old[k]);assert o['release_version']==m['version'] and o['sha256']==H(raw['src/Update/EmergencyOwnerCandidate.php']);o['release_version']=version;d[k]=J(o)
 ident=json.loads(old['resources/release-identity-v1.json']);ex=set(ident['source']['digest_excludes'])|protected;assert CANON(old,ex)==ident['source']['canonical_tree_sha256']
 ident.update(version=version,release_set_id=rid,qualification={'tier':'QUARANTINED_EXACT_CANDIDATE','claim_rule':'QA only; no installation or delivery authorized; exact new package and applicable runtime gates required.'});ident['source'].update(canonical_tree_sha256=CANON(d,ex),canonical_file_count=len(set(d)-ex),managed_file_count=len(set(d)-protected),source_ref='SHA256:'+source_sha+' A23-59 followup exact source tree')
 d['resources/release-identity-v1.json']=J(ident)
 prov=json.loads(old['resources/build-provenance.json']);prov.update(version=version,release_set_id=rid,consolidated_source_sha256=source_sha,source='sha256:'+source_sha,classification='QUARANTINED_EXACT_CANDIDATE',scope='A23-59 followup QR/bundle/item discounts and EDU-F003/F004; exact package qualification pending',operator_warning='QA ONLY; DO NOT INSTALL OR DISTRIBUTE',full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,public_unchanged=False);d['resources/build-provenance.json']=J(prov)
 assert set(d)==set(raw) and {n for n in d if d[n]!=raw[n]}<=meta and sql(d)==sql(raw) and CANON(d,ex)==ident['source']['canonical_tree_sha256']
 assert {n for n in d if d[n]!=old.get(n)}-meta==set(pins)
 clean=pack(d);managed={n:v for n,v in d.items() if n not in protected}
 if c=='local':
  m['targets']['local'].update(version=version,release_id=rid,managed_tree_sha256=TREE(d),managed_files=len(d),migration_head=P(NEW_SQL).stem,schema_fingerprint=ledger(d));m['artifacts']['local-web'].update(sha256=H(clean),size_bytes=len(clean));m.update(release_set_id=rid,sequence=202612020001,status='QUARANTINED_RELEASE_CANDIDATE',for_install=False,production_pass=False,signature=None)
  m['qualification']={k:(False if isinstance(v,bool) else v) for k,v in m['qualification'].items()};m['qa_notes']={'scope':'A23-59 followup Local QA ONLY; new exact package pending','source_sha256':source_sha,'maintenance_core_ref':'f38c20083068e540d593876a2c527c51e0157f92','operator_install_allowed':False,'candidate_gate':'NEW_EXACT_LOCAL_RUNTIME_AND_DELIVERY_RECEIPTS_REQUIRED'}
  update=pack({'artifacts/local/web.zip':clean,'release-set.json':J(m)});assert read(update)['artifacts/local/web.zip']==clean
  oldm=json.loads(outer['release-set.json']);assert all(m[k]==oldm[k] for k in ('supported_baselines','requirements','recovery','install_plan','pre_update_backup_policy','mutation_policy','compatibility'));assert m['database']['local']['migration_dag'][:-1]==oldm['database']['local']['migration_dag']
 else:
  m.update(version=version,target_managed_tree_sha256=TREE(managed),files=[{'path':n,'sha256':H(v),'size':len(v)} for n,v in sorted(managed.items())]);m['provenance'].update(build='A23-59 followup Public QA candidate',source_archive_sha256=source_sha,origin_package_sha256=H(old_update),modified_files=sorted(set(m['provenance']['modified_files'])|{n for n in managed if managed[n]!=managed0[n]}),release_qualification='QUARANTINED_EXACT_CANDIDATE',qualification_qa_run='NOT_RUN_EXACT_NEW_BYTES',installation_authorized=False,production_host_qualified=False,offline_qualified=False,host_operator_note='QA ONLY; no installation or distribution; independent version-bound owner transition required.')
  update=pack({'manifest.json':J(m)}|{'payload/'+n:v for n,v in managed.items()});assert all('payload/'+n not in read(update) for n in protected) and all(H(d[n])==PROTECTED[n] for n in protected);oldm=json.loads(outer['manifest.json']);assert m['compatibility']==oldm['compatibility'] and m['contracts']==oldm['contracts']
 stem=c.upper()+'-'+s['code'].upper();files={stem+('-CLEAN-WEB' if c=='local' else '-CLEAN')+'-QA-NOT-INSTALL.zip':clean,stem+'-UPDATE-QA-NOT-INSTALL.zip':update};out.mkdir(parents=True,exist_ok=False)
 for n,b in files.items():(out/n).write_bytes(b)
 packages=[{'file':n,'sha256':H(b),'kind':c+('-clean' if 'CLEAN' in n else '-update'),'component':c,'version':version} for n,b in files.items()]
 art='SOKNA-A23-59-FOLLOWUP-'+c.upper()+'-FACTORY-QA-NOT-INSTALL'
 receipt={'status':'PASS_EXACT_SOURCE_PROJECTION_QA_ONLY','component':c,'source_sha256':source_sha,'input_candidate_archive_sha256':INPUT_ZIP,'source_tree_sha256':SOURCE_TREE,'parent_sha256':BASE,'source_files':len(raw),'raw_tree_sha256':TREE(raw),'managed_tree_sha256':TREE(managed),'functional_changed_paths':sorted(pins),'metadata_delta':sorted(n for n in d if d[n]!=raw[n]),'migration_count':len(sql(d)),'previous_sql_unchanged':True,'protected_pins':{n:H(d[n]) for n in sorted(protected)},'packages':packages,'source_approved':False,'operator_package_created':False,'production_authorized':False,'delivery_authorized':False,'exact_new_runtime_qualified':False,'windows_policy':'KEEP','version_registry_reserved':False}
 rb=J(receipt);(out/'producer-receipt.json').write_bytes(rb);(out/'candidate-contract.json').write_bytes(J({'schema':'sokna-candidate-contract-v1','component':c,'producer':{'run_id':'same_run','artifact':art},'source_authority':{'approved_checkpoint':'A23-59-FOLLOWUP-QA-CANDIDATE-ONLY','source_sha256':source_sha},'packages':packages,'supporting_files':[{'file':'producer-receipt.json','sha256':H(rb)}],'production_authorized':False,'delivery_authorized':False}));print(json.dumps(receipt,indent=2))

def main():
 assert __debug__ and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
 parent,delta,local,public,out=map(P,sys.argv[1:]);src,source_sha,d=freeze(parent,delta,out/'source');project('local',src,source_sha,d,local,out/'local');project('public',src,source_sha,d,public,out/'public')
if __name__=='__main__':main()
