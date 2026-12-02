"""Scoped Local UI regression correction; candidate, not operational approval."""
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
BASE='f704bb198e5aa8969377dcf6da0e7a298c463b0e7d55775c33dbe4b98272404b'
VERSION='3.0.0-g6.2-workspace.231gx-header-regression-fix-20261202'
RID='sokna-local-231gx-header-regression-fix-20261202'
PINS={'src/UI/ProductShell.php':('d29adc5c8fa81612c13666c291ef610619e230459fe58494e03028a18491ecd4','f0be43b781340577b8e76fcea321edf33e17b6f075fca3c45cd0a73855eb7930'),'public/assets/product-ui.css':('ce692c172f21bd37c522357f0aadad20846b1449f99f9fd3639a3124175a6114','03e925ac2ad439c94cb1c07b8e9bd58d036ede3f39c3d03987114c526f52c1f9')}
def build(base,out):
 raw=base.read_bytes();assert H(raw)==BASE
 outer=read(raw);m=json.loads(outer['release-set.json']);old=read(outer['artifacts/local/web.zip']);d=old.copy();parent=copy.deepcopy(m['targets']['local'])
 assert TREE(old)==parent['managed_tree_sha256']=='d71dbad69b354937f4b19bb933475de4508cfc1f436df6f0e4c2ea5e6e6be24e'
 assert len(old)==628 and m['for_install'] and m['production_pass'] and m['qualification']['failure_matrix_cases_required']==308
 for n,(a,b) in PINS.items():
  assert H(d[n])==a;s=d[n].decode()
  if n.endswith('.php'):
   x='\'<details class="sc-page-help" data-page-help><summary aria-label="راهنمای این صفحه" title="راهنمای این صفحه">\'.self::icon(\'info\').\'</summary><p>\'.$safeSubtitle.\'</p></details>\''
   y="'<p>'.$safeSubtitle.'</p>'";assert s.count(x)==1;s=s.replace(x,y)
  else:
   for a1,b1 in [('/* Post-release: page description is available on demand, not a permanent extra row. */','/* Post-release: account chooser is content-sized, with a bounded scrolling list. */'),("/* Keep page help beside the title; don't clip the opened help panel on mobile. */",'/* A18: catalog-specific density and on-demand explanations; retain all controls. */')]:
    assert s.count(a1)==s.count(b1)==1;i=s.index(a1);j=s.index(b1,i);s=s[:i]+s[j:]
  d[n]=s.encode();assert H(d[n])==b,n
 assert {n for n in d if d[n]!=old[n]}==set(PINS)
 correction_id=H(J({'base_package':BASE,'changes':PINS}));d['VERSION.txt']=(VERSION+'\n').encode();ident=json.loads(d['resources/release-identity-v1.json']);ex=set(ident['source']['digest_excludes']);assert CANON(old,ex)==ident['source']['canonical_tree_sha256'];ident.update(version=VERSION,release_set_id=RID);ident['baseline']['source_versions']=[parent['version']];ident['source'].update(canonical_tree_sha256=CANON(d,ex),source_ref='Exact parent package SHA256:'+BASE+'; scoped correction SHA256:'+correction_id);d['resources/release-identity-v1.json']=J(ident)
 prov=json.loads(d['resources/build-provenance.json']);prov.update(version=VERSION,release_set_id=RID,scope='Two Local UI files only; independent exact operator-envelope qualification pending',header_correction_sha256=correction_id,parent_package_sha256=BASE,public_unchanged=True);d['resources/build-provenance.json']=J(prov)
 assert set(d)==set(old) and {n for n in d if d[n]!=old[n]}==set(PINS)|{'VERSION.txt','resources/release-identity-v1.json','resources/build-provenance.json'}
 sql=lambda x:{n:H(v) for n,v in x.items() if n.startswith('database/migrations/') and n.endswith('.sql')};assert len(sql(d))==94 and sql(old)==sql(d)
 web=pack(d);prior=copy.deepcopy(m);m.update(release_set_id=RID,sequence=202612020003,supported_baselines=[{'local':parent}]);m['targets']['local'].update(version=VERSION,release_id=RID,managed_tree_sha256=TREE(d));m['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web));m['qa_notes'].update(parent_package_sha256=BASE,current_web_sha256=H(web),header_correction_sha256=correction_id,installation='Independent exact delivery receipt and successful actual host preflight and verified backup required. Only exact 231gw baseline.',qualification_scope='Prior identical Maintenance Core historical qualification only; exact current native tests and independent delivery receipt required. No field acceptance or production deployment claim.')
 assert all(m[k]==prior[k] for k in ('requirements','database','recovery','install_plan','pre_update_backup_policy','mutation_policy','compatibility','qualification','status','signature','for_install','production_pass'))
 pkg=pack({'artifacts/local/web.zip':web,'release-set.json':J(m)});out.mkdir(exist_ok=True,parents=True);(out/'LOCAL-231GX-CONTROLLED-CANDIDATE-QA-ONLY.zip').write_bytes(pkg)
 receipt={'status':'PENDING_EXACT_FINAL_GATE','delivery_authorized':False,'production_authorized':False,'parent_package_sha256':BASE,'header_correction_sha256':correction_id,'product_changes':PINS,'metadata_changes':sorted(set(n for n in d if d[n]!=old[n])-set(PINS)),'local':{'sha256':H(pkg),'web_sha256':H(web),'baselines':m['supported_baselines'],'target':m['targets']['local']},'migration_count':94,'sql_unchanged':True,'public_changed':False,'windows_changed':False};(out/'a2359-native-receipt.json').write_bytes(J(receipt));print(json.dumps(receipt,indent=2))
if __name__=='__main__':build(P(sys.argv[1]),P(sys.argv[2]))
