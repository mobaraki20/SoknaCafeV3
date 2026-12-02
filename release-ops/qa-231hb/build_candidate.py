import json, zipfile, io, pathlib, hashlib, sys, base64, zlib, copy
P=pathlib.Path; parent,delta,out=map(P,sys.argv[1:]);out.mkdir(exist_ok=True,parents=True)
H=lambda b:hashlib.sha256(b).hexdigest();J=lambda x:(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def read(b):
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()));return {n:z.read(n) for n in z.namelist()}
def pack(d):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w') as z:
  for n,v in sorted(d.items()):
   i=zipfile.ZipInfo(n,(2026,12,2,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v,compresslevel=9)
 assert read(b.getvalue())==d;return b.getvalue()
TREE=lambda d:H(''.join(n+'\0'+H(v)+'\n' for n,v in sorted(d.items())).encode())
CANON=lambda d,ex:H(''.join(n+'\0'+str(len(v))+'\0'+H(v)+'\n' for n,v in sorted(d.items()) if n not in ex).encode())
raw=parent.read_bytes();assert H(raw)=='5014b19e320ff6ec769b0b5b61b7b7a660883ffcfec1fb18c8abfd68c6088485'
a=read(raw);m=json.loads(a['release-set.json']);old=read(a['artifacts/local/web.zip']);d=old.copy();baseline=copy.deepcopy(m['targets']['local']);assert TREE(old)==baseline['managed_tree_sha256'] and len(old)==628
packed=zlib.decompress(base64.b64decode(delta.read_text()));assert H(packed)=='37e135a0d318db6fa0305f90f9b683524eb52975574bf95c3d4761a1b4341db1';changes=json.loads(packed);assert len(changes)==14
for n,c in changes.items():
 assert H(d[n])==c['before'],n;s=d[n].decode('utf-8');last=len(s)
 for i,j,v in reversed(c['ops']):assert 0<=i<=j<=last;s=s[:i]+v+s[j:];last=i
 d[n]=s.encode('utf-8');assert H(d[n])==c['after'],n
assert {n for n in d if d[n]!=old[n]}==set(changes)
for n in old:
 if n.startswith(('database/migrations/','src/Domain/Printing/','src/Domain/PublicEdge/','src/Domain/Finance/','src/Domain/Orders/')) or n in ['public/operator/api.php','public/finance/api.php','public/integrations/api.php','public/assets/connections-workspace.js','src/Core/Bootstrap.php']:
  assert d[n]==old[n],n
assert 'submitHallPrint' not in d['public/assets/staff-app/hall-workspace.js'].decode() and 'sc-hall-print-feedback' not in d['public/assets/product-ui.css'].decode()
V='3.0.0-g6.2-workspace.231hb-local-toast-preferences-qa-20261202';RID='sokna-local-231hb-local-toast-preferences-qa-20261202';d['VERSION.txt']=(V+'\n').encode()
ident=json.loads(d['resources/release-identity-v1.json']);ex=set(ident['source']['digest_excludes']);ident.update(version=V,release_set_id=RID);ident['baseline']['source_versions']=[baseline['version']];ident['source'].update(canonical_tree_sha256=CANON(d,ex),source_ref='Exact 231ha + scoped delta SHA256:'+H(packed));d['resources/release-identity-v1.json']=J(ident)
prov=json.loads(d['resources/build-provenance.json']);prov.update(version=V,release_set_id=RID,scope='Local routine toast preferences and generic UI feedback; no print infrastructure or Public changes',public_unchanged=True,consolidated_source_sha256=H(packed),parent_package_sha256=H(raw),operator_warning='QA ONLY; DO NOT INSTALL OR DISTRIBUTE WITHOUT EXTERNAL EXACT GATE RECEIPT',r231hb_native_status='PENDING',r231hb_functional_paths=sorted(changes));d['resources/build-provenance.json']=J(prov)
assert {n for n in d if d[n]!=old[n]}==set(changes)|{'VERSION.txt','resources/release-identity-v1.json','resources/build-provenance.json'}
web=pack(d);m.update(release_set_id=RID,sequence=202612020007,supported_baselines=[{'local':baseline}]);m['targets']['local'].update(version=V,release_id=RID,managed_tree_sha256=TREE(d));m['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web));m['qa_notes'].update(current_web_sha256=H(web),parent_package_sha256=H(raw),source_sha256=H(packed),installation='DISPOSABLE QA ONLY; exact candidate runtime and field preflight required; no operator distribution without separate verified receipt',qualification_scope='Exact 231ha preserved except scoped routine-toast and preferences paths; runtime qualification pending',operator_install_allowed=False)
# Preserve native admission envelope predicates for disposable exact Windows testing, as in 231ha; not a delivery authorization.
candidate=pack({'artifacts/local/web.zip':web,'release-set.json':J(m)});name='LOCAL-231HB-CONTROLLED-CANDIDATE-QA-ONLY.zip';(out/name).write_bytes(candidate)
receipt={'status':'PENDING_EXACT_FINAL_GATE','delivery_authorized':False,'production_authorized':False,'local':{'filename':name,'sha256':H(candidate),'web_sha256':H(web),'target':m['targets']['local'],'baselines':m['supported_baselines'],'functional_changes':sorted(changes),'metadata_changes':['VERSION.txt','resources/release-identity-v1.json','resources/build-provenance.json'],'migration_count':94,'changed_migrations':0,'printing_domain_unchanged':True,'public_transfer_unchanged':True,'agent_unchanged':True},'delta_sha256':H(packed),'parent_sha256':H(raw)}
(out/'a2359-native-receipt.json').write_bytes(J(receipt));print(json.dumps(receipt,indent=2))
assert H(candidate)=='25bfd1ba2bb00bdbf0ebbdb3f6c9690ef8d2e368c1f778be779bb5f7c6a854cf', 'EXACT_LOCAL_REMOTE_ZIP_DRIFT'
