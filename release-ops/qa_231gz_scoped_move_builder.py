"""Quarantined exact 231gz QA builder. No production authorization. Windows lab envelope only; do not install on field systems."""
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
BASE='d165b60a80f066782d98bc46eb07d4f523abc7a90f22d85246f0494dedd7d8e6'
GW='f704bb198e5aa8969377dcf6da0e7a298c463b0e7d55775c33dbe4b98272404b'
VERSION='3.0.0-g6.2-workspace.231gz-public-move-20261202'
RID='sokna-local-231gz-public-move-20261202'
def build(base,gw,out):
 raw=base.read_bytes();assert H(raw)==BASE and H(gw.read_bytes())==GW
 outer=read(raw);m=json.loads(outer['release-set.json']);old=read(outer['artifacts/local/web.zip']);d=old.copy();parent=copy.deepcopy(m['targets']['local'])
 assert TREE(old)==parent['managed_tree_sha256']=='1ae643f3d4d5d2c4a9e7a2cbda22ec8fed6309ed0fe706a60dd273235818f10d' and len(old)==628
 gm=json.loads(read(gw.read_bytes())['release-set.json']);gk=[x for x in gm['supported_baselines'] if x['local']['managed_tree_sha256']=='b8019526c9fcbbe65bc5cf564769e62ca9175b956dfaee8cade6097f60309b52'];assert len(gk)==1
 delta=json.loads(P(__file__).with_name('qa_231gz_delta.json').read_text(encoding='utf-8'));assert len(delta)==9
 pins={}
 for n,entry in delta.items():
  a,b,ops=entry['before'],entry['after'],entry['ops'];assert H(d[n])==a;s=d[n].decode('utf-8');last=len(s)
  for i,j,v in reversed(ops):
   assert 0<=i<=j<=last;s=s[:i]+v+s[j:];last=i
  d[n]=s.encode('utf-8');assert H(d[n])==b,n;pins[n]=[a,b]
 assert {n for n in d if d[n]!=old[n]}==set(pins)
 correction_id=H(J({'base_package':BASE,'changes':pins}));d['VERSION.txt']=(VERSION+'\n').encode();ident=json.loads(d['resources/release-identity-v1.json']);ex=set(ident['source']['digest_excludes']);assert CANON(old,ex)==ident['source']['canonical_tree_sha256'];ident.update(version=VERSION,release_set_id=RID);ident['baseline']['source_versions']=[gk[0]['local']['version'],parent['version']];ident['source'].update(canonical_tree_sha256=CANON(d,ex),source_ref='Exact parent package SHA256:'+BASE+'; scoped correction SHA256:'+correction_id);d['resources/release-identity-v1.json']=J(ident)
 prov=json.loads(d['resources/build-provenance.json']);prov.update(version=VERSION,release_set_id=RID,scope='Nine Local Public move files only; independent exact operator-envelope and two-Public transfer qualification pending',move_correction_sha256=correction_id,parent_package_sha256=BASE,public_unchanged=True);d['resources/build-provenance.json']=J(prov)
 assert set(d)==set(old) and {n for n in d if d[n]!=old[n]}==set(pins)|{'VERSION.txt','resources/release-identity-v1.json','resources/build-provenance.json'}
 sql=lambda x:{n:H(v) for n,v in x.items() if n.startswith('database/migrations/') and n.endswith('.sql')};assert len(sql(d))==94 and sql(old)==sql(d)
 web=pack(d);prior=copy.deepcopy(m);m.update(release_set_id=RID,sequence=202612020005,supported_baselines=[*gk,{'local':parent}]);m['targets']['local'].update(version=VERSION,release_id=RID,managed_tree_sha256=TREE(d));m['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web));m['qa_notes'].update(parent_package_sha256=BASE,current_web_sha256=H(web),move_correction_sha256=correction_id,installation='DISPOSABLE QA ONLY: independent exact native and two-Public end-to-end gates plus verified field preflight and backup required before distribution. Exact GK and GY baseline only.',qualification_scope='Historical Maintenance Core contract retained solely for native disposable admission. No field or transfer acceptance; not distributable.')
 assert all(m[k]==prior[k] for k in ('requirements','database','recovery','install_plan','pre_update_backup_policy','mutation_policy','compatibility','qualification','status','signature','for_install','production_pass'))
 pkg=pack({'artifacts/local/web.zip':web,'release-set.json':J(m)});out.mkdir(exist_ok=True,parents=True);(out/'LOCAL-231GZ-CONTROLLED-CANDIDATE-QA-ONLY.zip').write_bytes(pkg);(out/'local-web-source.zip').write_bytes(web)
 receipt={'status':'PENDING_EXACT_FINAL_GATE','delivery_authorized':False,'production_authorized':False,'parent_package_sha256':BASE,'move_correction_sha256':correction_id,'product_changes':pins,'metadata_changes':sorted(set(n for n in d if d[n]!=old[n])-set(pins)),'local':{'sha256':H(pkg),'web_sha256':H(web),'baselines':m['supported_baselines'],'target':m['targets']['local']},'migration_count':94,'sql_unchanged':True,'public_changed':False,'windows_changed':False,'two_public_e2e_pass':False};(out/'a2359-native-receipt.json').write_bytes(J(receipt));print(json.dumps(receipt,indent=2))
if __name__=='__main__':build(P(sys.argv[1]),P(sys.argv[2]),P(sys.argv[3]))
