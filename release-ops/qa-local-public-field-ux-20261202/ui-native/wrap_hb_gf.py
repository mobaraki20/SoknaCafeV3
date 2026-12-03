#!/usr/bin/env python3
"""QA-only: extend the exact 231hd Local candidate to both currently documented origins."""
import hashlib,io,json,pathlib,zipfile,sys,copy
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest();J=lambda d:(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
hb,gf,hd,out=map(P,sys.argv[1:])
def readzip(p):
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}
def tree(d):return H(''.join(n+'\0'+H(b)+'\n' for n,b in sorted(d.items())).encode())
def writezip(p,d):
 with zipfile.ZipFile(p,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(d.items()):
   i=zipfile.ZipInfo(n,(2026,12,3,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,b)
 assert readzip(p)==d
def load(p,sha,t,number):
 assert H(p.read_bytes())==sha
 a=readzip(p);m=json.loads(a['release-set.json']);w=readzip(io.BytesIO(a['artifacts/local/web.zip']))
 assert H(a['artifacts/local/web.zip'])==m['artifacts']['local-web']['sha256']
 assert len(w)==number and tree(w)==m['targets']['local']['managed_tree_sha256']==t
 return m,w
a,h=load(hb,'25bfd1ba2bb00bdbf0ebbdb3f6c9690ef8d2e368c1f778be779bb5f7c6a854cf','55a51530640f8805910efa22738dfaa8c8d16abc7ca8606c302e339878ec01a0',628)
b,g=load(gf,'5cbff0e01129ae2c3bc2d4c3b5d55e5a42157f036923c95bbdeafbcf4424ecda','490820289c26865a82485fff0760203d0201052cae143a010a55b877082c3e36',624)
m,w=load(hd,'9ff786965787ea22aa5684125703a5ce98deae86666303758470fb77d721da33','ee53297700479ea2a58469169c3840bbc55b9aac197d1802396c99b9fcb591f1',629)
def migrations(d):return {n:v for n,v in d.items() if n.startswith('database/migrations/')}
assert migrations(h)==migrations(w)
assert set(migrations(g))<set(migrations(w)) and len(migrations(w))==94 and len(migrations(g))==93
assert all(migrations(w)[n]==v for n,v in migrations(g).items())
added=set(migrations(w))-set(migrations(g))
assert len(added)==1 and next(iter(added)).startswith('database/migrations/0094_')
assert set(g)<=set(w) and set(h)<=set(w)
orig=w.copy();base_h=copy.deepcopy(a['targets']['local']);base_g=copy.deepcopy(b['targets']['local'])
assert m['supported_baselines']==[{'local':base_h}]
# New identity because the admitted origin catalog changes. No functional source changes.
v='3.0.0-g6.2-workspace.231he-ui-only-hb-gf-qa';rid='sokna-qa-only-'+v
w['VERSION.txt']=(v+'\n').encode()
meta=json.loads(w['resources/release-identity-v1.json'])
meta.update(version=v,release_set_id=rid)
meta['baseline']['source_versions']=[base_h['version'],base_g['version']]
ex=set(meta['source']['digest_excludes']);assert ex=={'resources/release-identity-v1.json','resources/build-provenance.json'}
meta['source']['canonical_tree_sha256']=H(''.join(n+'\0'+str(len(z))+'\0'+H(z)+'\n' for n,z in sorted(w.items()) if n not in ex).encode())
w['resources/release-identity-v1.json']=J(meta)
p=json.loads(w['resources/build-provenance.json']);p.update(version=v,release_set_id=rid,qualification_scope='Exact 231hd functional bytes; HB and GF QA only',parent_package_sha256=H(hd.read_bytes()),additional_origin_archive_sha256=H(gf.read_bytes()))
w['resources/build-provenance.json']=J(p)
assert {n for n in w if w[n]!=orig[n]}==ex|{'VERSION.txt'}
assert sorted(w)==sorted(json.loads(w['resources/local-managed-files-v1.json'])['files'])
out.mkdir(exist_ok=False);webp=out/'web.zip';writezip(webp,w);web=webp.read_bytes()
m.update(release_set_id=rid,sequence=202612030003,supported_baselines=[{'local':base_h},{'local':base_g}])
m['targets']['local'].update(version=v,release_id=rid,managed_tree_sha256=tree(w))
m['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web))
m['qa_notes'].update(operator_install_allowed=False,current_web_sha256=H(web),parent_package_sha256=H(hd.read_bytes()),qualification_scope='QA: exact HB/GF allowlist; actual field acceptance not performed')
assert m['qa_notes']['cafe_production_approved'] is False and m['qa_notes']['field_install_verified'] is False
target=out/'LOCAL-231HE-HB-GF-UI-ONLY-QA-NOT-INSTALL.zip';writezip(target,{'artifacts/local/web.zip':web,'release-set.json':J(m)});webp.unlink()
r=dict(status='QA_ONLY_NOT_INSTALL',production_authorized=False,source_delta_sha256=m['qa_notes']['source_sha256'],local=dict(filename=target.name,sha256=H(target.read_bytes()),web_sha256=H(web),target=m['targets']['local'],baselines=m['supported_baselines']),functional_bytes_unchanged_from_231hd=True)
(out/'receipt.json').write_bytes(J(r));print(json.dumps(r,indent=2));print('PASS EXACT_HB_GF_CATALOG_AND_METADATA_ONLY_BUILD')
