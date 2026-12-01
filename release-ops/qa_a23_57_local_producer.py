#!/usr/bin/env python3
"""A23-57 reproducible Local-only quarantined package; never a release authorizer."""
import hashlib,io,json,pathlib,stat,sys,zipfile
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda x:(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
TREE=lambda d:H(''.join(n+'\0'+H(v)+'\n' for n,v in sorted(d.items())).encode())
CANON=lambda d,ex:H(''.join(n+'\0'+str(len(v))+'\0'+H(v)+'\n' for n,v in sorted(d.items()) if n not in ex).encode())
PARENT='9424b2d5d12b9194602bf32602a3935209ff56a8d49b512730213a9f919151b4';SOURCE='e33e9242e94bc3baf90b222e4513cf07457d6466d946f2fa1279fec149ffeb09'
BEFORE='ae3ee2cc9787b0a0a322faf359517918539877ff688698301a35f6fabbe85588';AFTER='9909584355f097a07526969e1bc627b905c4af526ed6cc28850c4d7098f5a970';PATH='src/Domain/Printing/PrintTemplatePackageService.php'
OLD_C='39401bbfd6a470c27d45b181980061431ebff72e4d28baac22fc2e2b6888617c';OLD_U='3f2fa6baf618b5b21c3fc7fca42addbea3f9349763cb6c523f27b61a4b409577'
VERSION='3.0.0-g6.2-workspace.231gs-a23-57-qa-20261201';RID='sokna-local-231gs-a23-57-qa-20261201';ART='SOKNA-A23-57-LOCAL-FACTORY-QA-NOT-INSTALL'
META={'VERSION.txt','resources/build-provenance.json','resources/release-identity-v1.json','resources/local-managed-files-v1.json'}
def read(raw):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  ns=z.namelist();assert len(ns)==len(set(ns)) and z.testzip() is None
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
 b=p.read_bytes();assert H(b)==h,(p,H(b),h);return read(b)
def sql(d):return {n:H(v) for n,v in d.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
def reproduce_source(parent,output):
 a=load(parent,PARENT);om=json.loads(a['candidate-manifest.json']);assert om['stage']=='A23-56' and not om['production_authorized'] and not om['delivery_authorized']
 d={n:v for n,v in a.items() if n.startswith('source/')};key='source/local/'+PATH;assert H(d[key])==BEFORE
 old="$fixture=$this->fixture((string)$base['document_kind']);"
 new="$fixture=json_decode($result['preview']['payload_json'],true,32,JSON_THROW_ON_ERROR);"
 s=d[key].decode();assert s.count(old)==1;d[key]=s.replace(old,new).encode();assert H(d[key])==AFTER
 changes=om['changed_or_added_relative_to_a21'].copy();assert len(changes)==39 and 'local/'+PATH not in changes;changes['local/'+PATH]={'before':BEFORE,'after':AFTER}
 assert all(H(d['source/'+n])==p['after'] for n,p in changes.items())
 m=dict(om,stage='A23-57',scope='Source-only isolated Local print draft preview title preservation; A23-56 remains working baseline pending integration acceptance; Public, SQL and Windows unchanged',parent_archive_sha256=PARENT,parent_delta={'local/'+PATH:{'before':BEFORE,'after':AFTER}},changed_or_added_relative_to_a21=changes,incremental_patch_sha256='f8a59339cfdbcd6581b0ae5cd9297f929b69e711ef153c07e3a8ac353541eee7',parent_metadata_sha256=H(a['candidate-manifest.json']),parent_product_files_unchanged=885,qa_evidence={'local_read_only_php_before_sha256':'51bb292b648ae9baefe4b898944696a37155fb92c21343435870e8289812aae8','local_read_only_php_after_sha256':'f2ef8e95ea634b2073ace81d027b9a199ddc8644d38035caa65234f351378c1b','candidate_cases_passed':11,'actual_print_agent_tested':False,'actual_field_tested':False},integrated_new_package_qa=False,factory_accepted=False,production_authorized=False,delivery_authorized=False)
 raw=(json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode();assert H(raw)=='6c58f372105c5d05c2ef7b1e38a0996aa3f24a7886eb93721ffeb48c0c8862be'
 data=pack(d|{'candidate-manifest.json':raw,'README-DO-NOT-INSTALL-FA.txt':'سورس آزمایشی A23-57 فقط برای QA؛ اصلاح نام مجموعه در داده پیش‌نمایش پیش‌نویس چاپ. نصب و تحویل مجاز نیست.\n'.encode()});assert H(data)==SOURCE
 output.parent.mkdir(parents=True,exist_ok=True);output.write_bytes(data)
def main():
 parent,source,prior,out=map(P,sys.argv[1:]);a=load(parent,PARENT);b=load(source,SOURCE)
 am=json.loads(a['candidate-manifest.json']);bm=json.loads(b['candidate-manifest.json']);assert am['stage']=='A23-56' and bm['stage']=='A23-57' and bm['parent_archive_sha256']==PARENT and not bm['production_authorized'] and not bm['delivery_authorized']
 aa={n:v for n,v in a.items() if n.startswith('source/')};bb={n:v for n,v in b.items() if n.startswith('source/')};assert aa.keys()==bb.keys() and len(bb)==886
 key='source/local/'+PATH;assert {n for n in bb if aa[n]!=bb[n]}=={key} and H(aa[key])==BEFORE and H(bb[key])==AFTER
 assert len(bm['changed_or_added_relative_to_a21'])==40 and all(H(b['source/'+n])==p['after'] for n,p in bm['changed_or_added_relative_to_a21'].items())
 raw={n[13:]:v for n,v in bb.items() if n.startswith('source/local/')};assert len(raw)==627
 lc=(prior/'LOCAL-231GR-CLEAN-WEB-QA-NOT-INSTALL.zip').read_bytes();lu=(prior/'LOCAL-231GR-UPDATE-QA-NOT-INSTALL.zip').read_bytes();assert H(lc)==OLD_C and H(lu)==OLD_U;old=read(lc);outer=read(lu)
 contract=json.loads((prior/'candidate-contract.json').read_text());assert contract['source_authority']['source_sha256']==PARENT and not contract['production_authorized'] and not contract['delivery_authorized'];assert {x['sha256'] for x in contract['packages']}=={OLD_C,OLD_U}
 assert set(old)==set(raw) and {n for n in raw if raw[n]!=old[n]}-META=={PATH} and H(old[PATH])==BEFORE and sql(raw)==sql(old) and len(sql(raw))==93
 assert set(outer)=={'release-set.json','artifacts/local/web.zip'} and outer['artifacts/local/web.zip']==lc
 m=json.loads(outer['release-set.json']);assert not m['for_install'] and not m['production_pass'] and m['signature'] is None
 assert m['requirements']=={'maintenance_supervisor_min':'0.3.22','update_engine_min':'0.3.22'} and m['targets']['local']['managed_tree_sha256']==TREE(old) and m['artifacts']['local-web']['sha256']==OLD_C
 d=raw.copy();d['VERSION.txt']=(VERSION+'\n').encode();inv=json.loads(old['resources/local-managed-files-v1.json']);assert set(inv['files'])==set(raw);d['resources/local-managed-files-v1.json']=J(inv)
 ident=json.loads(old['resources/release-identity-v1.json']);ex=set(ident['source']['digest_excludes']);assert CANON(old,ex)==ident['source']['canonical_tree_sha256']
 ident.update(version=VERSION,release_set_id=RID,qualification={'tier':'QUARANTINED_EXACT_CANDIDATE','claim_rule':'QA only; no installation or delivery authorized; exact new package and applicable runtime gates required.'});ident['source'].update(canonical_tree_sha256=CANON(d,ex),canonical_file_count=len(set(d)-ex),managed_file_count=len(d),source_ref='SHA256:'+SOURCE+' A23-57 frozen QA source');d['resources/release-identity-v1.json']=J(ident)
 prov=json.loads(old['resources/build-provenance.json']);prov.update(version=VERSION,release_set_id=RID,consolidated_source_sha256=SOURCE,source='sha256:'+SOURCE,classification='QUARANTINED_EXACT_CANDIDATE',scope='A23-57: one Local print draft preview payload correction; Public unchanged; exact new package qualification pending',operator_warning='QA ONLY; DO NOT INSTALL OR DISTRIBUTE',full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,public_unchanged=True);d['resources/build-provenance.json']=J(prov)
 assert set(d)==set(raw) and {n for n in d if d[n]!=raw[n]}<=META and {n for n in d if d[n]!=old[n]}-META=={PATH} and sql(d)==sql(old) and CANON(d,ex)==ident['source']['canonical_tree_sha256']
 clean=pack(d);m['targets']['local'].update(version=VERSION,release_id=RID,managed_tree_sha256=TREE(d),managed_files=len(d));m['artifacts']['local-web'].update(sha256=H(clean),size_bytes=len(clean));m.update(release_set_id=RID,sequence=202612010002,status='QUARANTINED_RELEASE_CANDIDATE',for_install=False,production_pass=False,signature=None);m['qa_notes']={'scope':'A23-57 Local QA ONLY; new exact package pending','source_sha256':SOURCE,'maintenance_core_ref':'f38c20083068e540d593876a2c527c51e0157f92','operator_install_allowed':False,'candidate_gate':'NEW_EXACT_LOCAL_RUNTIME_AND_DELIVERY_RECEIPTS_REQUIRED'}
 oldm=json.loads(outer['release-set.json']);assert all(m[k]==oldm[k] for k in ('supported_baselines','requirements','database','recovery','install_plan','pre_update_backup_policy','mutation_policy','compatibility','qualification'))
 update=pack({'artifacts/local/web.zip':clean,'release-set.json':J(m)});assert read(update)['artifacts/local/web.zip']==clean
 assert H(clean)=='22b65644768b6b29c4020317710468a8b24966f00791fe4864b4d0442d2d3468' and H(update)=='5c57e39353c4bca8142d81e1256737e89388ca84b732093523f56c5cd3ed7264'
 files={'LOCAL-231GS-CLEAN-WEB-QA-NOT-INSTALL.zip':clean,'LOCAL-231GS-UPDATE-QA-NOT-INSTALL.zip':update};packages=[{'file':n,'sha256':H(v),'kind':'local-'+('clean' if 'CLEAN' in n else 'update'),'component':'local','version':VERSION} for n,v in files.items()]
 receipt={'status':'PASS_EXACT_A23_57_LOCAL_PROJECTION_QA_ONLY','component':'local','source_sha256':SOURCE,'parent_sha256':PARENT,'source_files':627,'raw_tree_sha256':TREE(raw),'managed_tree_sha256':TREE(d),'functional_changed_paths':[PATH],'metadata_delta':sorted(n for n in d if d[n]!=raw[n]),'migration_count':93,'previous_sql_unchanged':True,'public_source_unchanged':True,'packages':packages,'source_approved':False,'operator_package_created':False,'production_authorized':False,'delivery_authorized':False,'exact_new_runtime_qualified':False,'windows_policy':'KEEP','version_registry_reserved':False}
 rb=J(receipt);files['producer-receipt.json']=rb;files['candidate-contract.json']=J({'schema':'sokna-candidate-contract-v1','component':'local','producer':{'run_id':'same_run','artifact':ART},'source_authority':{'approved_checkpoint':'A23-57-QA-CANDIDATE-ONLY','source_sha256':SOURCE},'packages':packages,'supporting_files':[{'file':'producer-receipt.json','sha256':H(rb)}],'production_authorized':False,'delivery_authorized':False})
 out.mkdir(parents=True,exist_ok=False)
 for n,v in files.items():(out/n).write_bytes(v)
 print(json.dumps(receipt,indent=2))
if __name__=='__main__':
 assert __debug__
 if sys.argv[1]=='reproduce-source':reproduce_source(P(sys.argv[2]),P(sys.argv[3]))
 else:main()
