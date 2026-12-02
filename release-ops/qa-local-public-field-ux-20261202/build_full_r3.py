#!/usr/bin/env python3
"""Full R3 exact-source reconstruction and paired QA packages, not deployment."""
import base64,copy,hashlib,io,json,pathlib,sys,zipfile,zlib
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda v:(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
TREE=lambda d:H(''.join(n+'\0'+H(b)+'\n' for n,b in sorted(d.items())).encode())
CANON=lambda d,ex:H(''.join(n+'\0'+str(len(b))+'\0'+H(b)+'\n' for n,b in sorted(d.items()) if n not in ex).encode())
POLICY='sokna-public-runtime-excluded-v1'
def readzip(raw):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}
def pack(d):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w') as z:
  for n,v in sorted(d.items()):
   i=zipfile.ZipInfo(n,(2026,12,3,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v,compresslevel=9)
 assert readzip(b.getvalue())==d
 return b.getvalue()
def excluded(n):return n.lower() in ('config.php','install.lock','php.ini','.user.ini') or n.startswith('storage/') or n in ('README.md','manifest.json') or n.startswith(('Q3_P1_','tools/'))
def stable(n):return n in ('emergency.php','resources/update-trust-v1.json') or n.startswith('src/Emergency/')
def managed(d):return {n:b for n,b in d.items() if not excluded(n) and not stable(n)}
def rows(d):return [{'path':n,'sha256':H(b),'size':len(b)} for n,b in sorted(d.items())]
def write_tree(root,d):
 for n,b in d.items():
  p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
def stamp(d,v,rid,baseline,public=False):
 d=d.copy();d['VERSION.txt']=(v+'\n').encode()
 if public:
  o=json.loads(d['src/Update/emergency-owner-v1.json']);o.update(release_version=v,sha256=H(d['src/Update/EmergencyOwnerCandidate.php']));d['src/Update/emergency-owner-v1.json']=J(o)
 i=json.loads(d['resources/release-identity-v1.json']);p=json.loads(d['resources/build-provenance.json']);p.update(version=v,release_set_id=rid,scope='Full cumulative R3 QA only',consolidated_source_sha256=source_sha,operator_warning='QA ONLY; NOT INSTALL',public_unchanged=False);d['resources/build-provenance.json']=J(p)
 a=managed(d) if public else d;ex=set(i['source']['digest_excludes']);i.update(version=v,release_set_id=rid);i['baseline']['source_versions']=[baseline];i['source'].update(managed_file_count=len(a),canonical_file_count=len(set(a)-ex),canonical_tree_sha256=CANON(a,ex),source_ref='Exact cumulative R3 source SHA256:'+source_sha)
 if public:i['contracts']['public_managed_tree_policy']=POLICY
 d['resources/release-identity-v1.json']=J(i)
 return d
def public_clean(d):
 d=d.copy();a=managed(d);d['tools/clean-install-identity-v1.json']=J(dict(format='sokna-public-clean-install-identity-v1',component='public-edge',managed_tree_policy=POLICY,version=d['VERSION.txt'].decode().strip(),managed_tree_sha256=TREE(a),files=rows(a),protected_files=rows({n:b for n,b in d.items() if stable(n)})))
 return d
def public_update(base,target):
 a=managed(target);m=dict(format='sokna-component-package-v1',schema_version=1,component='public-edge',version=target['VERSION.txt'].decode().strip(),contracts=dict(local_public_contract=1,public_managed_tree_policy=POLICY),compatibility=dict(supported_baselines=[dict(version=base['VERSION.txt'].decode().strip(),managed_tree_sha256=TREE(managed(base)))]),target_managed_tree_sha256=TREE(a),files=rows(a))
 assert all(base[n]==target[n] for n in ('recovery.php','src/Recovery/StableRecoveryService.php'))
 return pack({'manifest.json':J(m),**{'payload/'+n:b for n,b in a.items()}})
local_zip,public_zip,delta_dir,out=map(P,sys.argv[1:]);assert not out.exists();out.mkdir(parents=True)
lb=local_zip.read_bytes();pb=public_zip.read_bytes()
assert H(lb)=='25bfd1ba2bb00bdbf0ebbdb3f6c9690ef8d2e368c1f778be779bb5f7c6a854cf'
assert H(pb)=='a0b0ae16c4a79b71d5e05b3f597e4415ea15843276a7fce7e987d38679dad513'
outer=readzip(lb);manifest=json.loads(outer['release-set.json']);old={'local':readzip(outer['artifacts/local/web.zip']),'public':readzip(pb)};d={s:v.copy() for s,v in old.items()}
changes={}
for n,h in [
 ('r2-local-compact-delta.b64','31fd27894786b32290083df83f6d941f69919367d24590659e937cf522526543'),
 ('r2-public-compact-delta.b64','3958387d960f110782eb308dde702288e75a6e238e01021cc6d2bf345efc075c'),
 ('r2-report-compact-delta.b64','3e6854927c762e6ee9b80341c598b98250942395781708ce6950208aca9ea69f'),
 ('r3-owner-delta.b64','d2a731f883b55d5296e109ca8b92b08255374583167fad72606f9042f7d51881')]:
 raw=zlib.decompress(base64.b64decode((delta_dir/n).read_text()));assert H(raw)==h,n
 x=json.loads(raw);assert not(set(changes)&set(x));changes.update(x)
assert len(changes)==38
for key,x in sorted(changes.items()):
 side,n=key.split('/',1);prior=d[side].get(n);assert (H(prior) if prior is not None else None)==x['before'],key
 if 'copy' in x:
  s,p=x['copy'].split('/',1);b=d[s][p]
 else:
  rs,rn=x.get('ref',key).split('/',1);s=(old[rs].get(rn) or b'').decode();end=len(s)
  for a,b,v in reversed(x['ops']):
   assert 0<=a<=b<=end,key;s=s[:a]+v+s[b:];end=a
  b=s.encode()
 assert H(b)==x['after'],key;d[side][n]=b
assert len(d['local'])==628 and len(d['public'])==260
assert TREE(d['local'])=='a570e64d8a6f44c5980d9ec5127b0092a3994fed684ad3f95d9d08870bb49553'
assert TREE(d['public'])=='e390bf7980d61c9cb8b0975217d38c97a35ecb784bb8cc62ca73c46e95912d29'
for side in d:
 assert {n for n in d[side] if d[side][n]!=old[side].get(n)}=={k.split('/',1)[1] for k in changes if k.startswith(side+'/')}
 for n,b in old[side].items():
  if n.startswith(('database/migrations/','src/Domain/Printing/','src/Domain/Finance/','src/Domain/Orders/')):assert d[side][n]==b,n
source=pack({s+'/'+n:b for s,t in d.items() for n,b in t.items()});source_sha=H(source);(out/'R3-FULL-SOURCE-QA.zip').write_bytes(source)
for side in d:write_tree(out/'source'/side,d[side])
print('PASS FULL EXACT R3 SOURCE',source_sha,flush=True)
# Local remains explicitly non-installable, not an operator delivery envelope.
lbase=copy.deepcopy(manifest['targets']['local']);lv='3.0.0-g6.2-workspace.231hc-field-ux-r3-qa-20261203';rid='sokna-local-231hc-field-ux-r3-qa-20261203';l=stamp(d['local'],lv,rid,lbase['version'])
web=pack(l);manifest.update(release_set_id=rid,sequence=202612030001,supported_baselines=[{'local':lbase}],for_install=False,production_pass=False,status='QA_NOT_INSTALL')
manifest['targets']['local'].update(version=lv,release_id=rid,managed_tree_sha256=TREE(l));manifest['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web));manifest['qa_notes'].update(operator_install_allowed=False,current_web_sha256=H(web),parent_package_sha256=H(lb),source_sha256=source_sha,qualification_scope='Full R3 exact candidate; no operational admission')
local=pack({'release-set.json':J(manifest),'artifacts/local/web.zip':web});(out/'LOCAL-R3-QA-NOT-INSTALL.zip').write_bytes(local)
# Transitional target is not an ordinary upgrade from 35jo. Its clean image
# is the qualified owner-transition target, not a request to reinstall.
pv='3.0.0-g3.6-workspace.35jt-field-ux-r3-qa-20261203';sv='3.0.0-g3.6-workspace.35ju-universal-successor-qa-20261203'
p=public_clean(stamp(d['public'],pv,'sokna-public-35jt-field-ux-r3-qa',old['public']['VERSION.txt'].decode().strip(),True))
s=public_clean(stamp(d['public'],sv,'sokna-public-35ju-universal-successor-qa',pv,True))
clean=pack(p);successor=public_update(p,s);succ_clean=pack(s)
for n,b in [('PUBLIC-R3-TRANSITION-TARGET-QA-NOT-INSTALL.zip',clean),('PUBLIC-R3-SUCCESSOR-QA-NOT-INSTALL.zip',successor),('PUBLIC-R3-SUCCESSOR-CLEAN-QA-NOT-INSTALL.zip',succ_clean)]: (out/n).write_bytes(b)
for variant,ini in [('A',{}),('B',{'php.ini':b'; QA B\nmemory_limit=128M\n','.user.ini':b'; QA B\nmax_execution_time=120\n'}),('C',{'php.ini':b'; QA C\nmemory_limit=512M\n','.user.ini':b'; QA C\nmax_execution_time=180\n'})]:write_tree(out/variant/'web',p|ini)
(out/'fixture.json').write_bytes(J(dict(base=pv,target=sv,base_tree=TREE(managed(p)),target_tree=TREE(managed(s)),package_sha=H(successor))))
(out/'full-receipt.json').write_bytes(J(dict(status='QA_NOT_INSTALL',source_sha256=source_sha,source_trees={k:TREE(v) for k,v in d.items()},functional_paths=sorted(changes),local_sha256=H(local),transition_target_sha256=H(clean),successor_sha256=H(successor),successor_clean_sha256=H(succ_clean),production_authorized=False)))
print('PASS FULL PAIRED QA BUILD',flush=True)
