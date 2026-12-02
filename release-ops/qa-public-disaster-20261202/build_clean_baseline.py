import pathlib,zipfile,hashlib,json,io,sys
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest();J=lambda v:(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
parent=P(sys.argv[1]); priorupdate=P(sys.argv[2]);root=P(sys.argv[3]);root.mkdir(parents=True,exist_ok=True)
assert H(parent.read_bytes())=='a0b0ae16c4a79b71d5e05b3f597e4415ea15843276a7fce7e987d38679dad513'
assert H(priorupdate.read_bytes())=='1d96a538a3b59fbbb9812e2a3224468b23fd84500aca48771df901ecd77ba33e'
with zipfile.ZipFile(parent) as z:old={n:z.read(n) for n in z.namelist()}
with zipfile.ZipFile(priorupdate) as z:template=json.loads(z.read('manifest.json'));base={n[8:]:z.read(n) for n in z.namelist() if n.startswith('payload/')}
managed=set(base);protected=set(old)-managed;assert len(managed)==253 and len(protected)==6 and base=={n:old[n] for n in managed}
d=old.copy();changes=json.loads(P(__file__).with_name('clean-baseline-delta.json').read_text(encoding='utf-8'));assert len(changes)==2
for n,x in changes.items():
 assert H(d[n])==x['before'];s=d[n].decode('utf-8');last=len(s)
 for i,j,v in reversed(x['ops']):
  assert 0<=i<=j<=last;s=s[:i]+v+s[j:];last=i
 d[n]=s.encode('utf-8');assert H(d[n])==x['after']
def pack(path,files):
 with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,b in sorted(files.items()):
   x=zipfile.ZipInfo(n,(2026,12,2,0,0,0));x.create_system=3;x.external_attr=0o100644<<16;x.compress_type=zipfile.ZIP_DEFLATED;z.writestr(x,b,compresslevel=9)
 return H(path.read_bytes())
def release(files,V,RID,source_version,source_ref,scope):
 files=files.copy();files['VERSION.txt']=(V+'\n').encode();owner=json.loads(files['src/Update/emergency-owner-v1.json']);owner['release_version']=V;files['src/Update/emergency-owner-v1.json']=J(owner)
 i=json.loads(files['resources/release-identity-v1.json']);i.update(version=V,release_set_id=RID);i['baseline']['source_versions']=[source_version];i['source'].update(canonical_tree_sha256=H(''.join(n+'\0'+str(len(files[n]))+'\0'+H(files[n])+'\n' for n in sorted(managed) if n not in i['source']['digest_excludes']).encode()),source_ref=source_ref);files['resources/release-identity-v1.json']=J(i)
 v=json.loads(files['resources/build-provenance.json']);v.update(version=V,release_set_id=RID,scope=scope,source='sha256:'+H(parent.read_bytes()),consolidated_source_sha256=H(parent.read_bytes()));files['resources/build-provenance.json']=J(v);return files
def tree(files):return H(''.join(n+'\0'+H(files[n])+'\n' for n in sorted(managed)).encode())
def rows(files,names):return [{'path':n,'sha256':H(files[n]),'size':len(files[n])} for n in sorted(names)]
V='3.0.0-g3.6-workspace.35jp-clean-baseline-qa-20261202';RID='sokna-public-35jp-clean-baseline-qa-20261202';d=release(d,V,RID,old['VERSION.txt'].decode().strip(),'QA clean baseline candidate from exact 35jo parent','Fresh clean initial routine ledger; QA only; not approved for distribution')
assert all(d[n]==old[n] for n in protected|{n for n in d if n.startswith('database/migrations/')})
t=tree(d);d['tools/clean-install-identity-v1.json']=J({'format':'sokna-public-clean-install-identity-v1','component':'public-edge','version':V,'managed_tree_sha256':t,'files':rows(d,managed),'protected_files':rows(d,protected)})
sha=pack(root/'PUBLIC-35JP-CLEAN-BASELINE-QA-ONLY.zip',d)
assert sha=='31b09dca16be8bd6d2b47ddeaa1ad837f1d09e9074d6098700b35eaae1b20613'
# QA successor only. No functional changes or production distribution.
W='3.0.0-g3.6-workspace.35jq-ledger-test-qa-20261202';target=release(d,W,'sokna-public-35jq-ledger-test-qa-20261202',V,'QA successor of clean-baseline fixture','Disposable QA successor; no functional changes; not for distribution')
assert set(n for n in managed if target[n]!=d[n])=={'VERSION.txt','resources/release-identity-v1.json','resources/build-provenance.json','src/Update/emergency-owner-v1.json'}
targettree=tree(target);template.update(version=W,target_managed_tree_sha256=targettree,files=rows(target,managed));template['compatibility']['supported_baselines']=[{'version':V,'managed_tree_sha256':t}];template['provenance'].update(installation_authorized=False,production_host_qualified=False,build='Disposable QA successor only')
update=pack(root/'PUBLIC-35JQ-TEST-UPDATE-QA-ONLY.zip',{'manifest.json':J(template),**{'payload/'+n:target[n] for n in managed}})
(root/'candidate-receipt.json').write_bytes(J({'status':'QA_ONLY_NOT_INSTALLABLE','clean_sha256':sha,'clean_tree':t,'test_update_sha256':update,'test_target_tree':targettree,'version':V,'test_target':W,'protected_pins':{n:H(d[n]) for n in protected},'actual_host':False,'production_authorized':False}))
print('PASS exact clean candidate and disposable successor',sha,update)
