"""A23-55 Public-only candidate: pinned exact source with real clock acceptance.
Preserve separate protected owner scope; never produce a Local package or operator approval."""
import pathlib,zipfile,io,json,hashlib,copy,os,sys,stat,difflib
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda d:(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode()
C=lambda d:(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
TREE=lambda d:H(''.join(n+'\0'+H(v)+'\n' for n,v in sorted(d.items())).encode())
CANON=lambda d,ex:H(''.join(n+'\0'+str(len(v))+'\0'+H(v)+'\n' for n,v in sorted(d.items()) if n not in ex).encode())
PARENT='5dd121c72b9a4efcabc4235d6dd752eab34f6780299fcf5b914ee1690d34bc4c'
SRC='d516163f3092f8f2cca25befbf8a4e83f55eebc0def862a05311ada0bf92f5b5'
V='3.0.0-g3.6-workspace.35jg-a23-55-qa-20261201'
RID='sokna-public-35jg-a23-55-qa-20261201'
ART='SOKNA-A23-55-PUBLIC-FACTORY-QA-NOT-INSTALL'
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
 raw=b.getvalue();assert read(raw)==d;return raw
def load(p,h):
 b=p.read_bytes();assert H(b)==h,(p,H(b),h);return read(b)
def main():
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
 a,out,proof,baseline_receipt=map(P,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True);proof.mkdir(parents=True,exist_ok=True)
 receipts=list(baseline_receipt.rglob('a23-55-real-clock.json'));assert len(receipts)==1
 q=json.loads(receipts[0].read_text())
 assert q['status']=='PASS_REAL_CLOCK_ORDER' and q['actual_backend'] and q['stale_page_seconds']==600 and q['post_count']==1 and q['actual_local_orders']==1 and q['clock_failure_no_post'] and not q['production_authorized']
 old=load(a/'SOKNA-A23-54-CUMULATIVE-SOURCE-QA-ONLY.zip',PARENT)
 raw=(a/'SOKNA-A23-55-CUMULATIVE-SOURCE-QA-ONLY.zip').read_bytes();assert H(raw)==SRC
 frozen=read(raw);om=json.loads(old['candidate-manifest.json']);manifest=json.loads(frozen['candidate-manifest.json'])
 new={k:v for k,v in frozen.items() if k.startswith('source/')}
 pins={'public/assets/staff-app/public-hall-transport.js':{'before':'e18c51fda5b39691be3fbd9ba73be96c7006140ddd508bebbe340465cd099eaf','after':'6492b09fc3d3b8b582cb784a4bdee73ea9ea14aefe4c1c2e76ab39ffb515d3f6'},'public/src/Http/PublicHttpKernel.php':{'before':'afd21c4ab267ebe72a7783cb507fef7df4abcb2bef016392ed2cc58f3607c15c','after':'f51f2cb6ec450b71a5e7ac88b7ca5638585d2dd6c3de3d0dac60b3beb62300cc'}}
 assert len(new)==886 and set(new)=={k for k in old if k.startswith('source/')}
 assert {k.removeprefix('source/'):{'before':H(old[k]),'after':H(v)} for k,v in new.items() if old[k]!=v}==pins
 assert manifest['parent_delta']==pins and manifest['parent_archive_sha256']==PARENT and not manifest['production_authorized']
 changes=manifest['changed_or_added_relative_to_a21'];assert len(changes)==37 and set(changes)==set(om['changed_or_added_relative_to_a21'])
 for p,d in changes.items():assert H(new['source/'+p])==d['after'] and d['before']==om['changed_or_added_relative_to_a21'][p]['before'],p
 patch=(a/'A23-55-PUBLIC-FINALIZATION-CLOCK-QA.patch').read_bytes()
 assert H(patch)==manifest['incremental_patch_sha256']=='85c0b623f9618c8efdb84eccf4ce23c47d61167a111f308a9edbd4c155fa008d'
 (proof/'SOKNA-A23-55-CUMULATIVE-SOURCE-QA-ONLY.zip').write_bytes(raw)
 (proof/'A23-55-PUBLIC-FINALIZATION-CLOCK-QA.patch').write_bytes(patch)
 L={n[13:]:v for n,v in new.items() if n.startswith('source/local/')};U={n[14:]:v for n,v in new.items() if n.startswith('source/public/')}
 assert len(L)==627 and len(U)==259 and all(new[k]==old[k] for k in new if k.startswith('source/local/'))
 assert TREE(L)=='6ec5f5d1bdf360a641e2987776ecf37b72e6512dc54de4636cb3ae87a7ceded9'
 # Derive only Public bytes from the exact previous QA pair and independent owner pins.
 pc=load(a/'PUBLIC-35JF-CLEAN-QA-NOT-INSTALL.zip','a1f77625c6cc65a6b54c8b793242e57551c232db8219a2f1ba0d542d987b2ada')
 pu=load(a/'PUBLIC-35JF-UPDATE-QA-NOT-INSTALL.zip','af2d0a9148725811b6619b25aa839bd0c1096095f773958a3e3b201b434c5cf6')
 owner=load(a/'PUBLIC-35JE-PROTECTED-OWNER-QA-NOT-INSTALL.zip','81b219c331530a839ef39ff9aa5c7bc83083bb55ee44cabc029af03fdfbcfb7a')
 prior=json.loads(owner['OWNER-CONTRACT.json']);m=json.loads(pu['manifest.json'])
 managed0={n[8:]:v for n,v in pu.items() if n.startswith('payload/')}
 protected=set(pc)-set(managed0);assert len(protected)==6 and set(prior['protected_after'])==protected
 assert TREE(managed0)==m['target_managed_tree_sha256'] and all(pc[n]==v for n,v in managed0.items())
 assert all(H(U[n])==H(pc[n])==prior['protected_after'][n] for n in protected)
 assert not prior['delivery_authorized'] and not prior['production_authorized']
 meta={'VERSION.txt','resources/build-provenance.json','resources/release-identity-v1.json','src/Update/emergency-owner-v1.json'}
 changed={'assets/staff-app/public-hall-transport.js','src/Http/PublicHttpKernel.php'}
 assert set(pc)==set(U) and {n for n in U if U[n]!=pc[n]}==changed|meta
 sql=lambda d:{n:H(v) for n,v in d.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
 assert len(sql(U))==13 and sql(U)==sql(pc)
 U['VERSION.txt']=(V+'\n').encode()
 k='src/Update/emergency-owner-v1.json';o=json.loads(pc[k]);assert o['sha256']==H(U['src/Update/EmergencyOwnerCandidate.php']);o['release_version']=V;U[k]=C(o)
 k='resources/release-identity-v1.json';i=json.loads(pc[k]);ex=set(i['source']['digest_excludes'])|protected
 i.update(version=V,release_set_id=RID,qualification={'tier':'QUARANTINED_EXACT_CANDIDATE','claim_rule':'No distribution or field installation authorized; exact independent package and owner transition acceptance required.'})
 baselines=copy.deepcopy(m['compatibility']['supported_baselines']);i['baseline']['source_versions']=[x['version'] for x in baselines]
 i['source'].update(managed_file_count=len(set(U)-protected),canonical_file_count=len(set(U)-ex),canonical_tree_sha256=CANON(U,ex),source_ref='SHA256:'+SRC+' A23-55 frozen candidate');U[k]=C(i)
 k='resources/build-provenance.json';p=json.loads(pc[k]);p.update(version=V,release_set_id=RID,consolidated_source_sha256=SRC,source='sha256:'+SRC,classification='QUARANTINED_EXACT_CANDIDATE',scope='A23-55 fresh finalization clock and prior recovery fixes; independent owner transition remains required',operator_warning='QA ONLY; DO NOT INSTALL',full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,db_migration_mariadb_qualification='EXACT_NEW_PACKAGE_RUNTIME_PENDING');U[k]=C(p)
 managed={n:v for n,v in U.items() if n not in protected};assert len(managed)==253
 assert all(H(U[n])==prior['protected_after'][n] for n in protected)
 for p,d in changes.items():
  if p.startswith('public/') and p[7:] not in meta:assert H(U[p[7:]])==d['after'],p
 m.update(version=V,target_managed_tree_sha256=TREE(managed),files=[{'path':n,'sha256':H(v),'size':len(v)} for n,v in sorted(managed.items())])
 m['compatibility']['supported_baselines']=baselines
 pr=m['provenance'];pr.update(build='A23-55 Public only QA candidate',source_archive_sha256=SRC,origin_package_sha256='af2d0a9148725811b6619b25aa839bd0c1096095f773958a3e3b201b434c5cf6',modified_files=sorted(set(pr['modified_files'])|{n for n in managed if managed[n]!=managed0[n]}),release_qualification='QUARANTINED_EXACT_CANDIDATE',qualification_qa_run='NOT_RUN_EXACT_NEW_BYTES',installation_authorized=False,offline_qualified=False,production_host_qualified=False,host_operator_note='DO NOT INSTALL. Separate owner transition required. Never place protected file in routine payload.')
 clean=pack(U);update=pack({'manifest.json':C(m)}|{'payload/'+n:v for n,v in managed.items()})
 assert read(update)=={'manifest.json':C(m)}|{'payload/'+n:v for n,v in managed.items()}
 assert all('payload/'+n not in read(update) for n in protected)
 files={'PUBLIC-35JG-CLEAN-QA-NOT-INSTALL.zip':clean,'PUBLIC-35JG-UPDATE-QA-NOT-INSTALL.zip':update}
 for n,b in files.items():(out/n).write_bytes(b)
 contract={'schema':'sokna-candidate-contract-v1','component':'public','producer':{'run_id':'same_run','artifact':ART},'source_authority':{'approved_checkpoint':'A23-55-QA-WORKING-ONLY','source_sha256':SRC},'packages':[{'file':n,'sha256':H(b),'kind':'public-clean' if 'CLEAN' in n else 'public-update','component':'public','version':V} for n,b in files.items()],'supporting_files':[],'protected_owner_scope':'SEPARATE_OWNER_NOT_PART_OF_NORMAL_COMPONENT_ARTIFACT','production_authorized':False,'delivery_authorized':False}
 (out/'candidate-contract.json').write_bytes(J(contract))
 receipt={'status':'PASS_SOURCE_AND_PUBLIC_PROJECTION_QA','checkpoint':'A23-55','source_sha256':SRC,'parent_sha256':PARENT,'local_raw_tree_unchanged':TREE(L),'public_managed_tree':TREE(managed),'source_files':886,'cumulative_paths_verified':37,'public_migrations':13,'protected_owner_pins':{n:H(U[n]) for n in sorted(protected)},'prior_owner_contract_source':'A23-49; evidence only, not current authorization','owner_transition_required':True,'clock_runtime_run':46509401703,'owner_transition_qualified':False,'local_built':False,'windows_built':False,'packages':contract['packages'],'production_authorized':False,'delivery_authorized':False}
 (proof/'producer-receipt.json').write_bytes(J(receipt));print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
