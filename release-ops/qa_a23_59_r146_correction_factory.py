"""A23-59 R146 correction: exact reproducible Public-only QA projection.
Reuse the existing A23-59 factory helpers and preserve all previous Local package bytes.
No host access, installation, production or operator authorization."""
import json,os,sys,pathlib
from qa_a23_59_paired_producer import H,J,TREE,CANON,PROTECTED,COMMON,read,pack,load,sql
P=pathlib.Path
PARENT='fc4ff35db3bf5660a1e009641807d5ebeac3700a9a41400a1768559a1fcb31ed'
SOURCE='78d78a372e835a01b0208d71a422cad5081b08afdde1817f43945a2f0b23f07f'
EVIDENCE='7bb5fbf7e2d6394e9e09891a1d011fee5de7869db23c745463b775639f916c8a'
STAGE='A23-59-R146-CORRECTION-CANDIDATE'
VERSION='3.0.0-g3.6-workspace.35jl-a23-59-r146-qa-20261201'
RID='sokna-public-35jl-a23-59-r146-qa-20261201'
ART='SOKNA-A23-59-R146-PUBLIC-FACTORY-QA-NOT-INSTALL'
OLD_CLEAN='PUBLIC-35JK-CLEAN-QA-NOT-INSTALL.zip'
OLD_UPDATE='PUBLIC-35JK-UPDATE-QA-NOT-INSTALL.zip'
OLD_CLEAN_SHA='bd32b98c2bfc63c79cd46b1374e4aca3fda212e74dbbba7b8a61e85750c309c7'
OLD_UPDATE_SHA='9e63253c3940f5a40be59285adc955bc81e86dd8740d975bd04ebc5c07a06ba1'
def main():
 assert __debug__ and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
 parent,prior,out,srcout=map(P,sys.argv[1:])
 record=json.loads(P(__file__).with_name('a23-59-r146-correction-source-candidate.json').read_text())
 assert record['parent_sha256']==PARENT and record['source_sha256']==SOURCE and record['test_receipt_sha256']==EVIDENCE
 assert all(record[k] is False for k in ('factory_accepted','source_approved','operator_package_created','production_authorized','delivery_authorized'))
 _,old=load(parent,PARENT)
 m=json.loads(old['candidate-manifest.json']);assert m['stage']=='A23-59'
 new={n:v for n,v in old.items() if n.startswith('source/')};assert len(new)==886
 changes=m['changed_or_added_relative_to_a21'].copy();assert len(changes)==42
 delta={}
 for n,d in record['delta'].items():
  key='source/'+n;assert H(new[key])==d['before'];t=new[key]
  for before,after in d['replacements']:
   assert t.count(before.encode())==1;t=t.replace(before.encode(),after.encode())
  assert H(t)==d['after'];new[key]=t
  if n in changes:assert changes[n]['after']==d['before'];changes[n]=dict(changes[n],after=d['after'])
  else:changes[n]={'before':d['before'],'after':d['after']}
  delta[n]={'before':d['before'],'after':d['after'],'criterion':'R148-N06/R146'}
 assert len(changes)==43 and all(H(new['source/'+n])==p['after'] for n,p in changes.items())
 assert {n.removeprefix('source/') for n,v in new.items() if old[n]!=v}==set(delta)
 manifest=dict(m,stage=STAGE,status='QA_SOURCE_ONLY_NOT_INSTALLABLE',scope='Only three incorrect positional arguments of existing Public Toast API fixed. No other changes; Local unchanged.',parent_archive_sha256=PARENT,parent_delta=delta,changed_or_added_relative_to_a21=changes,parent_metadata_sha256=H(old['candidate-manifest.json']),parent_product_files_unchanged=884,qa_evidence={'prior_a2359_evidence_preserved_in_parent':True,'r146_exact_before_after_receipt_sha256':EVIDENCE,'candidate_cases':10,'baseline_cases':10,'baseline_contract_failures':8},integrated_new_package_qa=False,factory_accepted=False,production_authorized=False,delivery_authorized=False)
 rawmanifest=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
 assert H(rawmanifest)=='aab24e66963f332a98673256786cb5992d441ef9efe7fdb5fa268b8b9cd51fd3'
 blob=pack(new|{'candidate-manifest.json':rawmanifest,'README-DO-NOT-INSTALL-FA.txt':'سورس اصلاح محدود R146، فقط QA، نصاب نیست. Local بدون تغییر؛ مجوز انتشار صادر نشده است.\n'.encode()})
 assert H(blob)==SOURCE,H(blob)
 srcout.mkdir(parents=True,exist_ok=False);(srcout/record['archive']).write_bytes(blob)
 local={n.removeprefix('source/local/'):v for n,v in new.items() if n.startswith('source/local/')}
 raw={n.removeprefix('source/public/'):v for n,v in new.items() if n.startswith('source/public/')}
 assert len(local)==627 and all(old['source/local/'+n]==v for n,v in local.items())
 assert len(raw)==259 and TREE(raw)=='b9edb9edca2037cf3f78c60be3f499e694a46b5ac1745a1b2519e2890e991b37'
 lc,prev=load(prior/OLD_CLEAN,OLD_CLEAN_SHA);lu,outer=load(prior/OLD_UPDATE,OLD_UPDATE_SHA)
 contract=json.loads((prior/'candidate-contract.json').read_text())
 assert contract['source_authority']['source_sha256']==PARENT and not contract['production_authorized'] and not contract['delivery_authorized']
 assert {x['file']:x['sha256'] for x in contract['packages']}=={OLD_CLEAN:H(lc),OLD_UPDATE:H(lu)}
 m=json.loads(outer['manifest.json']);oldm=json.loads(outer['manifest.json'])
 managed0={n[8:]:v for n,v in outer.items() if n.startswith('payload/')}
 protected=set(prev)-set(managed0)
 assert len(managed0)==253 and protected==set(PROTECTED) and all(prev[n]==v for n,v in managed0.items())
 assert set(outer)=={'manifest.json'}|{'payload/'+n for n in managed0}
 assert m['target_managed_tree_sha256']==TREE(managed0) and m['provenance']['installation_authorized'] is False
 assert all(H(prev[n])==H(raw[n])==p for n,p in PROTECTED.items())
 meta=COMMON|{'src/Update/emergency-owner-v1.json'}
 pins={n.split('/',1)[1] for n in delta}
 assert set(raw)==set(prev) and {n for n in raw if raw[n]!=prev[n]}-meta==pins
 assert sql(raw)==sql(prev) and len(sql(raw))==13 and len(sql(local))==93
 d=raw.copy();d['VERSION.txt']=(VERSION+'\n').encode()
 k='src/Update/emergency-owner-v1.json';o=json.loads(prev[k]);assert o['release_version']==m['version'] and o['sha256']==H(raw['src/Update/EmergencyOwnerCandidate.php']);o['release_version']=VERSION;d[k]=J(o)
 ident=json.loads(prev['resources/release-identity-v1.json']);ex=set(ident['source']['digest_excludes'])|protected
 assert CANON(prev,ex)==ident['source']['canonical_tree_sha256']
 ident.update(version=VERSION,release_set_id=RID,qualification={'tier':'QUARANTINED_EXACT_CANDIDATE','claim_rule':'QA only; no installation or delivery authorized; exact new package and applicable runtime gates required.'})
 ident['source'].update(canonical_tree_sha256=CANON(d,ex),canonical_file_count=len(set(d)-ex),managed_file_count=len(set(d)-protected),source_ref='SHA256:'+SOURCE+' A23-59 R146 correction frozen QA source')
 d['resources/release-identity-v1.json']=J(ident)
 p=json.loads(prev['resources/build-provenance.json'])
 p.update(version=VERSION,release_set_id=RID,consolidated_source_sha256=SOURCE,source='sha256:'+SOURCE,classification='QUARANTINED_EXACT_CANDIDATE',scope='A23-59 R146 correction: three direct Toast argument fixes; exact new Public package qualification pending',operator_warning='QA ONLY; DO NOT INSTALL OR DISTRIBUTE',full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,public_unchanged=False)
 d['resources/build-provenance.json']=J(p)
 assert set(d)==set(raw) and {n for n in d if d[n]!=raw[n]}<=meta and sql(d)==sql(prev)
 assert {n for n in d if d[n]!=prev[n]}-meta==pins
 assert CANON(d,ex)==ident['source']['canonical_tree_sha256']
 clean=pack(d);managed={n:v for n,v in d.items() if n not in protected}
 m.update(version=VERSION,target_managed_tree_sha256=TREE(managed),files=[{'path':n,'sha256':H(v),'size':len(v)} for n,v in sorted(managed.items())])
 m['provenance'].update(build='A23-59 R146 Public QA candidate',source_archive_sha256=SOURCE,origin_package_sha256=H(lu),modified_files=sorted(set(m['provenance']['modified_files'])|{n for n in managed if managed[n]!=managed0[n]}),release_qualification='QUARANTINED_EXACT_CANDIDATE',qualification_qa_run='NOT_RUN_EXACT_NEW_BYTES',installation_authorized=False,production_host_qualified=False,offline_qualified=False,host_operator_note='QA ONLY; no installation or distribution; independent version-bound owner transition required.')
 update=pack({'manifest.json':J(m)}|{'payload/'+n:v for n,v in managed.items()})
 assert all('payload/'+n not in read(update) for n in protected)
 assert all(H(d[n])==PROTECTED[n] for n in protected)
 assert m['compatibility']==oldm['compatibility'] and m['contracts']==oldm['contracts']
 out.mkdir(parents=True,exist_ok=False)
 files={'PUBLIC-35JL-CLEAN-QA-NOT-INSTALL.zip':clean,'PUBLIC-35JL-UPDATE-QA-NOT-INSTALL.zip':update}
 for n,b in files.items():(out/n).write_bytes(b)
 packages=[{'file':n,'sha256':H(b),'kind':'public-'+('clean' if 'CLEAN' in n else 'update'),'component':'public','version':VERSION} for n,b in files.items()]
 receipt={'status':'PASS_EXACT_R146_PUBLIC_SOURCE_PROJECTION_QA_ONLY','component':'public','source_sha256':SOURCE,'parent_sha256':PARENT,'source_files':len(raw),'raw_tree_sha256':TREE(raw),'managed_tree_sha256':TREE(managed),'functional_changed_paths':sorted(pins),'metadata_delta':sorted(n for n in d if d[n]!=raw[n]),'migration_count':len(sql(d)),'previous_sql_unchanged':True,'protected_pins':{n:H(d[n]) for n in sorted(protected)},'packages':packages,'source_approved':False,'operator_package_created':False,'production_authorized':False,'delivery_authorized':False,'exact_new_runtime_qualified':False,'windows_policy':'KEEP','version_registry_reserved':False,'local_source_unchanged':True,'local_source_tree_sha256':TREE(local),'local_rebuild':False}
 receipt_bytes=J(receipt);(out/'producer-receipt.json').write_bytes(receipt_bytes)
 (out/'candidate-contract.json').write_bytes(J({'schema':'sokna-candidate-contract-v1','component':'public','producer':{'run_id':'same_run','artifact':ART},'source_authority':{'approved_checkpoint':'A23-59-R146-CORRECTION-QA-CANDIDATE-ONLY','source_sha256':SOURCE},'packages':packages,'supporting_files':[{'file':'producer-receipt.json','sha256':H(receipt_bytes)}],'production_authorized':False,'delivery_authorized':False}))
 print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
