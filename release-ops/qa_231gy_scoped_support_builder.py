"""Scoped Local support and update display correction; candidate, not operational approval."""
import copy,hashlib,io,json,pathlib,zipfile,sys
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest();J=lambda x:(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode()
def read(b):
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  return {n:z.read(n) for n in z.namelist()}
def pack(d):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w') as z:
  for n,v in sorted(d.items()):
   i=zipfile.ZipInfo(n,(2026,12,2,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v,compresslevel=9)
 assert read(b.getvalue())==d;return b.getvalue()
TREE=lambda d:H(''.join(n+'\0'+H(v)+'\n' for n,v in sorted(d.items())).encode())
CANON=lambda d,ex:H(''.join(n+'\0'+str(len(v))+'\0'+H(v)+'\n' for n,v in sorted(d.items()) if n not in ex).encode())
BASE='26aeb85115dfbb65f925872bc80cfa8407d4ed1b92c80437523fffbee0a961ff'
VERSION='3.0.0-g6.2-workspace.231gy-maintenance-evidence-fast-versions-20261202'
RID='sokna-local-231gy-maintenance-evidence-fast-versions-20261202'
PINS={"public/assets/system-diagnostics.js":["18236794cab173bc8125cab6e2c2319391dc152a1c497e81cf63859a6fbb946d","3fdc2b49c3c5303ae860651d81ad09856e51f5a287e41ac2e980c832d3bc6885"],"public/system/api.php":["ceaf4b0c84eac6c0c354494d081a870f09c50def612678e5e548ea5a14ae88e4","122a9d9dd935fc00f2cd4d8ea58b020a7dc903c97bb0596fec7a9d7eb407d1fd"],"src/Domain/System/MaintenanceSupervisorClient.php":["e2876279a541f6d79b738ad39ad0b6d76eec61ca3bc866bed7889e192b4be2be","432307eaaccfb177b9c7a0b9606d6175acc5ba44067b033823c70bd66bcbf087"],"src/Domain/System/MaintenanceSupportEvidence.php":["cdf148e59b1533558bf68da63098b4f3848b9eeb08976a8dbd4ff76f86f58a95","a9cea0beb92f2c2362aac047b94ec07269dfbfe8c58ed73799efb815d55913c5"],"src/Domain/System/SupportBundleWriter.php":["0d7d3c82778eef21dee2dbcbf44dcb659cc828f01de5f0313bb6b7bbe6da0eef","c5d400cabb06abcea04f2a7bc2d0d465151b2f37d139b8427b32f52b3f9322f2"],"src/Domain/System/SystemDiagnosticsService.php":["b7b657d28fb11c5f873ef9e4f03e1a0883e3c80558319f5f89bc0cf1af925026","5e9730b6e9570e064e1ea9f263d87116dc8556e7761d147bedad15b1900b5814"]}
def build(base,out):
 raw=base.read_bytes();assert H(raw)==BASE
 outer=read(raw);m=json.loads(outer['release-set.json']);old=read(outer['artifacts/local/web.zip']);d=old.copy();parent=copy.deepcopy(m['targets']['local'])
 assert TREE(old)==parent['managed_tree_sha256']=='27e4b55ad1a5ef39200aa828bbf1621655f9d563b26e9785c1a726baf9e678cc'
 assert len(old)==628 and m['for_install'] and m['production_pass'] and m['qualification']['failure_matrix_cases_required']==308
 delta=json.loads(P(__file__).with_name('qa_231gy_exact_support_delta.json').read_text(encoding='utf-8'));assert set(delta)==set(PINS)
 for n,(a,b) in PINS.items():
  assert H(d[n])==a;s=d[n].decode('utf-8')
  last=len(s)
  for i,j,v in reversed(delta[n]):
   assert 0<=i<=j<=last
   s=s[:i]+v+s[j:];last=i
  d[n]=s.encode('utf-8');assert H(d[n])==b,n
 assert {n for n in d if d[n]!=old[n]}==set(PINS)
 correction_id=H(J({'base_package':BASE,'changes':PINS}));d['VERSION.txt']=(VERSION+'\n').encode();ident=json.loads(d['resources/release-identity-v1.json']);ex=set(ident['source']['digest_excludes']);assert CANON(old,ex)==ident['source']['canonical_tree_sha256'];ident.update(version=VERSION,release_set_id=RID);ident['baseline']['source_versions']=[parent['version']];ident['source'].update(canonical_tree_sha256=CANON(d,ex),source_ref='Exact parent package SHA256:'+BASE+'; scoped correction SHA256:'+correction_id);d['resources/release-identity-v1.json']=J(ident)
 prov=json.loads(d['resources/build-provenance.json']);prov.update(version=VERSION,release_set_id=RID,scope='Six Local support and update display files only; independent exact operator-envelope qualification pending',support_correction_sha256=correction_id,parent_package_sha256=BASE,public_unchanged=True);d['resources/build-provenance.json']=J(prov)
 assert set(d)==set(old) and {n for n in d if d[n]!=old[n]}==set(PINS)|{'VERSION.txt','resources/release-identity-v1.json','resources/build-provenance.json'}
 sql=lambda x:{n:H(v) for n,v in x.items() if n.startswith('database/migrations/') and n.endswith('.sql')};assert len(sql(d))==94 and sql(old)==sql(d)
 web=pack(d);prior=copy.deepcopy(m);m.update(release_set_id=RID,sequence=202612020004,supported_baselines=[{'local':parent}]);m['targets']['local'].update(version=VERSION,release_id=RID,managed_tree_sha256=TREE(d));m['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web));m['qa_notes'].update(parent_package_sha256=BASE,current_web_sha256=H(web),support_correction_sha256=correction_id,installation='Independent exact delivery receipt and successful actual host preflight and verified backup required. Only exact 231gx baseline.',qualification_scope='Prior identical Maintenance Core historical qualification only; exact current native tests and independent delivery receipt required. No field acceptance or production deployment claim.')
 assert all(m[k]==prior[k] for k in ('requirements','database','recovery','install_plan','pre_update_backup_policy','mutation_policy','compatibility','qualification','status','signature','for_install','production_pass'))
 pkg=pack({'artifacts/local/web.zip':web,'release-set.json':J(m)});out.mkdir(exist_ok=True,parents=True);(out/'LOCAL-231GY-CONTROLLED-CANDIDATE-QA-ONLY.zip').write_bytes(pkg)
 receipt={'status':'PENDING_EXACT_FINAL_GATE','delivery_authorized':False,'production_authorized':False,'parent_package_sha256':BASE,'support_correction_sha256':correction_id,'product_changes':PINS,'metadata_changes':sorted(set(n for n in d if d[n]!=old[n])-set(PINS)),'local':{'sha256':H(pkg),'web_sha256':H(web),'baselines':m['supported_baselines'],'target':m['targets']['local']},'migration_count':94,'sql_unchanged':True,'public_changed':False,'windows_changed':False};(out/'a2359-native-receipt.json').write_bytes(J(receipt));print(json.dumps(receipt,indent=2))
if __name__=='__main__':build(P(sys.argv[1]),P(sys.argv[2]))
