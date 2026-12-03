#!/usr/bin/env python3
"""Wrap the exact tested web archive in the existing Maintenance contract, disposable QA only."""
import argparse,copy,hashlib,io,json,pathlib,zipfile
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest();J=lambda d:(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
p=argparse.ArgumentParser();p.add_argument('baseline',type=P);p.add_argument('web',type=P);p.add_argument('out',type=P);a=p.parse_args()
assert H(a.baseline.read_bytes())=='25bfd1ba2bb00bdbf0ebbdb3f6c9690ef8d2e368c1f778be779bb5f7c6a854cf'
web=a.web.read_bytes();assert H(web)=='419e9c04a63b33a80487d9bcb6e8292de682d8a66012f2b5ffe633be23f48276'
def rd(z):
 assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()));return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}
def tree(d):return H(''.join(n+'\0'+H(b)+'\n' for n,b in sorted(d.items())).encode())
with zipfile.ZipFile(a.baseline) as z:
 m=json.loads(z.read('release-set.json'));old=rd(zipfile.ZipFile(io.BytesIO(z.read('artifacts/local/web.zip'))))
new=rd(zipfile.ZipFile(io.BytesIO(web)));base=copy.deepcopy(m['targets']['local']);assert tree(old)==base['managed_tree_sha256']
assert {n:b for n,b in old.items() if n.startswith('database/migrations/')}=={n:b for n,b in new.items() if n.startswith('database/migrations/')}
assert len(new)==629 and sorted(new)==sorted(json.loads(new['resources/local-managed-files-v1.json'])['files'])
i=json.loads(new['resources/release-identity-v1.json']);v=new['VERSION.txt'].decode().strip();rid=i['release_set_id'];assert i['version']==v and i['baseline']['source_versions']==[base['version']]
assert i['source']['canonical_tree_sha256']==H(''.join(n+'\0'+str(len(b))+'\0'+H(b)+'\n' for n,b in sorted(new.items()) if n not in i['source']['digest_excludes']).encode())
m.update(release_set_id=rid,sequence=202612030002,supported_baselines=[{'local':base}]);m['targets']['local'].update(version=v,release_id=rid,managed_tree_sha256=tree(new),managed_files=len(new));m['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web));m['qa_notes'].update(operator_install_allowed=False,installation='DISPOSABLE QA ONLY; native Windows and field acceptance required',current_web_sha256=H(web),parent_package_sha256=H(a.baseline.read_bytes()),source_sha256='079dfd11946cb18e710452ec018fd865a7b52328e19bf849d5940a149d842bbd',qualification_scope='Exact 231hd web bytes; native Windows fixture only; no operator authorization')
# Preserve the existing native-candidate envelope predicates. They exercise the real
# admission engine only in isolated CI, not a new assertion of field acceptance.
assert m['status']=='CONTROLLED_CAFE_OPERATOR_FIELD_ACCEPTANCE_PENDING' and m['qa_notes']['cafe_production_approved'] is False and m['qa_notes']['field_install_verified'] is False
a.out.mkdir(exist_ok=False);target=a.out/'LOCAL-231HD-UI-ONLY-QA-NOT-INSTALL.zip'
with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED) as z:
 for n,b in [('artifacts/local/web.zip',web),('release-set.json',J(m))]:
  x=zipfile.ZipInfo(n,(2026,12,3,0,0,0));x.compress_type=zipfile.ZIP_DEFLATED;x.create_system=3;x.external_attr=0o100644<<16;z.writestr(x,b)
with zipfile.ZipFile(target) as z:assert z.testzip() is None and z.read('artifacts/local/web.zip')==web
r=dict(status='QA_ONLY_NOT_INSTALL',production_authorized=False,source_delta_sha256=m['qa_notes']['source_sha256'],local=dict(filename=target.name,sha256=H(target.read_bytes()),web_sha256=H(web),target=m['targets']['local'],baselines=m['supported_baselines']))
(a.out/'receipt.json').write_bytes(J(r));print(json.dumps(r,indent=2))
