"""A23-54 Public-only candidate: exact A23-53 parent + one proven server expiry fix.
Preserve separate protected owner scope; never produce a Local package or operator approval."""
import pathlib,zipfile,io,json,hashlib,copy,os,sys,stat,difflib
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda d:(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode()
C=lambda d:(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
TREE=lambda d:H(''.join(n+'\0'+H(v)+'\n' for n,v in sorted(d.items())).encode())
CANON=lambda d,ex:H(''.join(n+'\0'+str(len(v))+'\0'+H(v)+'\n' for n,v in sorted(d.items()) if n not in ex).encode())
PARENT='53dc34bc2940f2a1a3d28e23c3f79f6ee0709cbe8ed22e44c7aa2b1c04ce9a08'
SRC='5dd121c72b9a4efcabc4235d6dd752eab34f6780299fcf5b914ee1690d34bc4c'
PATH='public/src/Realtime/RealtimeService.php'
PIN={'before':'44c1ed7acadd9859e74c10e297d4073a1bd7571e85eba7d95cc3649199ef46d7','after':'5039e559a61d98f07a3b5dfaf7d666bbbf427de433b62c1e3ad2a680216d13f4'}
V='3.0.0-g3.6-workspace.35jf-a23-54-qa-20261130'
RID='sokna-public-35jf-a23-54-qa-20261130'
ART='SOKNA-A23-54-PUBLIC-FACTORY-QA-NOT-INSTALL'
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
 receipts=list(baseline_receipt.rglob('real-order-outcome.json'));assert len(receipts)==1
 q=json.loads(receipts[0].read_text())
 assert q['status']=='PASS_REAL_BACKEND_SCENARIOS' and q['worker_expiry_error_code']=='' and q['worker_expiry_contract_complete'] is False
 assert not q['production_authorized'] and q['relay']=='real signed Local-Public exchange'
 old=load(a/'SOKNA-A23-53-CUMULATIVE-SOURCE-QA-ONLY.zip',PARENT)
 om=json.loads(old['candidate-manifest.json']);n='source/'+PATH;b=old[n];assert H(b)==PIN['before'];s=b.decode()
 old1="\"UPDATE realtime_requests SET state='expired',lease_token_hash=NULL,lease_expires_at=NULL \" ."
 new1="\"UPDATE realtime_requests SET state='expired',error_code='command_expired_before_claim',lease_token_hash=NULL,lease_expires_at=NULL,updated_at=UTC_TIMESTAMP() \" ."
 old2="        $result=self::decodeObject($row['result_json'] ?? null)??[];if(($row['kind']??'')==='operations.query'"
 new2="""        // Older claim workers expired queued requests without recording the reason.
        // Only a never-claimed finalize intent can expose this historical proof.
        // A claimed or otherwise ambiguous terminal row must remain unqualified.
        if(($row['kind']??'')==='table_draft.finalize_atomic'&&($row['state']??'')==='expired'&&
            array_key_exists('claimed_at',$row)&&$row['claimed_at']===null&&
            (string)($row['error_code']??'')===''){
            $row['error_code']='command_expired_before_claim';
        }
        $result=self::decodeObject($row['result_json'] ?? null)??[];if(($row['kind']??'')==='operations.query'"""
 assert s.count(old1)==1 and s.count(old2)==1;s=s.replace(old1,new1).replace(old2,new2);after=s.encode();assert H(after)==PIN['after']
 new={k:v for k,v in old.items() if k.startswith('source/')};new[n]=after;assert len(new)==886 and sum(new[k]!=old[k] for k in new)==1
 changes=om['changed_or_added_relative_to_a21'].copy();assert PATH not in changes;changes[PATH]=PIN;assert len(changes)==37
 for p,d in changes.items():assert H(new['source/'+p])==d['after'],p
 patch=''.join(difflib.unified_diff(b.decode().splitlines(True),s.splitlines(True),fromfile='a/'+PATH,tofile='b/'+PATH)).encode()
 assert H(patch)=='7f48c1a0a7d854958d0322cd696670b0ed78d37038868ed62c1cceb10bfaf546'
 manifest={'stage':'A23-54','status':'QA_SOURCE_ONLY_NOT_INSTALLABLE','scope':'A23-53 cumulative plus one Public realtime expiry proof consistency fix; Local unchanged; exact backend retest and operator resolution pending','parent_archive_sha256':PARENT,'base_archive_sha256':om['base_archive_sha256'],'base_count':884,'candidate_count':886,'parent_delta':{PATH:PIN},'changed_or_added_relative_to_a21':changes,'incremental_patch_sha256':H(patch),'parent_metadata_sha256':H(old['candidate-manifest.json']),'parent_product_files_unchanged':885,'local_files':627,'public_files':259,'local_migrations':93,'public_migrations':13,'qa_evidence':{'prior_real_backend_run':46493111613,'prior_real_backend_artifact':15412357637,'worker_expiry_defect_reproduced':True,'exact_fixed_backend_pending':True},'integrated_new_package_qa':False,'factory_accepted':False,'production_authorized':False,'delivery_authorized':False}
 payload=new|{'candidate-manifest.json':J(manifest),'README-DO-NOT-INSTALL-FA.txt':'سورس A23-54 فقط برای QA؛ اصلاح تکمیلی انقضای درخواست ثبت سفارش Public. نصب و تحویل مجاز نیست. پذیرش بسته دقیق باقی است.\n'.encode()}
 raw=pack(payload);assert H(raw)==SRC,H(raw)
 (proof/'SOKNA-A23-54-CUMULATIVE-SOURCE-QA-ONLY.zip').write_bytes(raw)
 (proof/'A23-54-PUBLIC-WORKER-EXPIRY-QA.patch').write_bytes(patch)
 L={n[13:]:v for n,v in new.items() if n.startswith('source/local/')};U={n[14:]:v for n,v in new.items() if n.startswith('source/public/')}
 assert len(L)==627 and len(U)==259 and all(new[k]==old[k] for k in new if k.startswith('source/local/'))
 assert TREE(L)=='6ec5f5d1bdf360a641e2987776ecf37b72e6512dc54de4636cb3ae87a7ceded9'
 # Derive only Public bytes from the exact previous QA pair and independent owner pins.
 pc=load(a/'PUBLIC-35JE-CLEAN-QA-NOT-INSTALL.zip','bddbc91a55a9f18f84279d2ca87fe557d27cbf2abc6dacf23c074f162ecefa1f')
 pu=load(a/'PUBLIC-35JE-UPDATE-QA-NOT-INSTALL.zip','6238037c3800d2e663793624589349c7fd49d6f5ff37d790e3159d5328e274c0')
 owner=load(a/'PUBLIC-35JE-PROTECTED-OWNER-QA-NOT-INSTALL.zip','81b219c331530a839ef39ff9aa5c7bc83083bb55ee44cabc029af03fdfbcfb7a')
 prior=json.loads(owner['OWNER-CONTRACT.json']);m=json.loads(pu['manifest.json'])
 managed0={n[8:]:v for n,v in pu.items() if n.startswith('payload/')}
 protected=set(pc)-set(managed0);assert len(protected)==6 and set(prior['protected_after'])==protected
 assert TREE(managed0)==m['target_managed_tree_sha256'] and all(pc[n]==v for n,v in managed0.items())
 assert all(H(U[n])==H(pc[n])==prior['protected_after'][n] for n in protected)
 assert not prior['delivery_authorized'] and not prior['production_authorized']
 meta={'VERSION.txt','resources/build-provenance.json','resources/release-identity-v1.json','src/Update/emergency-owner-v1.json'}
 changed={'assets/staff-app/order-draft-workspace.js','assets/staff-app/public-hall-transport.js','src/Realtime/RealtimeService.php'}
 assert set(pc)==set(U) and {n for n in U if U[n]!=pc[n]}==changed|meta
 sql=lambda d:{n:H(v) for n,v in d.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
 assert len(sql(U))==13 and sql(U)==sql(pc)
 U['VERSION.txt']=(V+'\n').encode()
 k='src/Update/emergency-owner-v1.json';o=json.loads(pc[k]);assert o['sha256']==H(U['src/Update/EmergencyOwnerCandidate.php']);o['release_version']=V;U[k]=C(o)
 k='resources/release-identity-v1.json';i=json.loads(pc[k]);ex=set(i['source']['digest_excludes'])|protected
 i.update(version=V,release_set_id=RID,qualification={'tier':'QUARANTINED_EXACT_CANDIDATE','claim_rule':'No distribution or field installation authorized; exact independent package and owner transition acceptance required.'})
 baselines=copy.deepcopy(m['compatibility']['supported_baselines']);i['baseline']['source_versions']=[x['version'] for x in baselines]
 i['source'].update(managed_file_count=len(set(U)-protected),canonical_file_count=len(set(U)-ex),canonical_tree_sha256=CANON(U,ex),source_ref='SHA256:'+SRC+' A23-54 frozen candidate');U[k]=C(i)
 k='resources/build-provenance.json';p=json.loads(pc[k]);p.update(version=V,release_set_id=RID,consolidated_source_sha256=SRC,source='sha256:'+SRC,classification='QUARANTINED_EXACT_CANDIDATE',scope='A23-54 Public order outcome client and worker expiry; independent owner transition remains required',operator_warning='QA ONLY; DO NOT INSTALL',full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,db_migration_mariadb_qualification='EXACT_NEW_PACKAGE_RUNTIME_PENDING');U[k]=C(p)
 managed={n:v for n,v in U.items() if n not in protected};assert len(managed)==253
 assert all(H(U[n])==prior['protected_after'][n] for n in protected)
 for p,d in changes.items():
  if p.startswith('public/') and p[7:] not in meta:assert H(U[p[7:]])==d['after'],p
 m.update(version=V,target_managed_tree_sha256=TREE(managed),files=[{'path':n,'sha256':H(v),'size':len(v)} for n,v in sorted(managed.items())])
 m['compatibility']['supported_baselines']=baselines
 pr=m['provenance'];pr.update(build='A23-54 Public only QA candidate',source_archive_sha256=SRC,origin_package_sha256='6238037c3800d2e663793624589349c7fd49d6f5ff37d790e3159d5328e274c0',modified_files=sorted(set(pr['modified_files'])|{n for n in managed if managed[n]!=managed0[n]}),release_qualification='QUARANTINED_EXACT_CANDIDATE',qualification_qa_run='NOT_RUN_EXACT_NEW_BYTES',installation_authorized=False,offline_qualified=False,production_host_qualified=False,host_operator_note='DO NOT INSTALL. Separate owner transition required. Never place protected file in routine payload.')
 clean=pack(U);update=pack({'manifest.json':C(m)}|{'payload/'+n:v for n,v in managed.items()})
 assert read(update)=={'manifest.json':C(m)}|{'payload/'+n:v for n,v in managed.items()}
 assert all('payload/'+n not in read(update) for n in protected)
 files={'PUBLIC-35JF-CLEAN-QA-NOT-INSTALL.zip':clean,'PUBLIC-35JF-UPDATE-QA-NOT-INSTALL.zip':update}
 for n,b in files.items():(out/n).write_bytes(b)
 contract={'schema':'sokna-candidate-contract-v1','component':'public','producer':{'run_id':'same_run','artifact':ART},'source_authority':{'approved_checkpoint':'A23-54-QA-WORKING-ONLY','source_sha256':SRC},'packages':[{'file':n,'sha256':H(b),'kind':'public-clean' if 'CLEAN' in n else 'public-update','component':'public','version':V} for n,b in files.items()],'supporting_files':[],'protected_owner_scope':'SEPARATE_OWNER_NOT_PART_OF_NORMAL_COMPONENT_ARTIFACT','production_authorized':False,'delivery_authorized':False}
 (out/'candidate-contract.json').write_bytes(J(contract))
 receipt={'status':'PASS_SOURCE_AND_PUBLIC_PROJECTION_QA','checkpoint':'A23-54','source_sha256':SRC,'parent_sha256':PARENT,'local_raw_tree_unchanged':TREE(L),'public_managed_tree':TREE(managed),'source_files':886,'cumulative_paths_verified':37,'public_migrations':13,'protected_owner_pins':{n:H(U[n]) for n in sorted(protected)},'prior_owner_contract_source':'A23-49; evidence only, not current authorization','owner_transition_required':True,'owner_transition_qualified':False,'local_built':False,'windows_built':False,'packages':contract['packages'],'production_authorized':False,'delivery_authorized':False}
 (proof/'producer-receipt.json').write_bytes(J(receipt));print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
