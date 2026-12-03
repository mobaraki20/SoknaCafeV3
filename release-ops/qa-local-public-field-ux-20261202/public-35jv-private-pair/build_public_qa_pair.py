#!/usr/bin/env python3
"""Private QA source pair. Reuse existing R3 packaging conventions, no installation."""
import argparse,hashlib,io,json,pathlib,zipfile
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda d:(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
TREE=lambda d:H(''.join(n+'\0'+H(b)+'\n' for n,b in sorted(d.items())).encode())
CANON=lambda d,ex:H(''.join(n+'\0'+str(len(b))+'\0'+H(b)+'\n' for n,b in sorted(d.items()) if n not in ex).encode())
POLICY='sokna-public-runtime-excluded-v1'
VERSION='3.0.0-g3.6-workspace.35jv-cumulative-qa-20261204'
PINS='d42161d0e2267c95680720e94aa5d0bfc349d000ab479b1668fcef254b81cc98'
PRE='b6be37e7adcd917da65e51fea6a13a5cd872733fcddd8df32fc59f7f310431a6'
BRIDGE='686a12b5ca97f0d6e6aa8de6973e3f541695b0b237efbed0216e6e8cbb4e1c5b'
SHARED='c6d694ab3510ff7a843b64471ed08698cc793116db566543dbaab298a11028ef'
LOCAL='386b5d05e94c7515e04bea47c80a65463ed475507179bbd7d3b3697367384b86'

def readzip(raw):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}
def pack(d):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w') as z:
  for n,v in sorted(d.items()):
   i=zipfile.ZipInfo(n,(2026,12,4,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v,compresslevel=9)
 assert readzip(b.getvalue())==d
 return b.getvalue()
def excluded(n):return n.lower() in ('config.php','install.lock','php.ini','.user.ini') or n.startswith('storage/') or n in ('README.md','manifest.json') or n.startswith(('Q3_P1_','tools/'))
def stable(n):return n in ('emergency.php','resources/update-trust-v1.json') or n.startswith('src/Emergency/')
def recovery(n):return n=='recovery.php' or n.startswith('src/Recovery/')
def managed(d):return {n:b for n,b in d.items() if not excluded(n) and not stable(n)}
def rows(d):return [{'path':n,'sha256':H(b),'size':len(b)} for n,b in sorted(d.items())]
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=P);p.add_argument('pins',type=P);p.add_argument('clean_artifact',type=P);p.add_argument('bridge',type=P);p.add_argument('local_clean',type=P);p.add_argument('out',type=P);p.add_argument('--shared-manifest',action='store_true',help='Use only the exact pinned shared metadata, not Local package bytes');a=p.parse_args()
 assert H(a.pins.read_bytes())==PINS
 source={f.relative_to(a.source).as_posix():f.read_bytes() for f in a.source.rglob('*') if f.is_file()}
 assert len(source)==267 and {n:H(b) for n,b in source.items()}==json.loads(a.pins.read_bytes())['files']
 parentraw=a.clean_artifact.read_bytes();oldraw=parentraw if H(parentraw)==PRE else readzip(parentraw)['PUBLIC-35JU-PREINTEGRATION-CLEAN-QA-NOT-INSTALL.zip'];assert H(oldraw)==PRE
 old=readzip(oldraw);oldid=json.loads(old['tools/clean-install-identity-v1.json']);assert TREE(managed(old))==oldid['managed_tree_sha256']=='609fd2df3a1ba3578b5fd89a6a78c2d30a363def648980e7d5c7789272ef1f0b'
 assert set(old)-set(source)=={'tools/clean-install-identity-v1.json'}
 assert all(source[n]==b for n,b in old.items() if stable(n) or recovery(n))
 braw=a.bridge.read_bytes();assert H(braw)==BRIDGE;bridge=readzip(braw);bm=json.loads(bridge['manifest.json']);base={n[8:]:b for n,b in bridge.items() if n.startswith('payload/')}
 assert len(base)==254 and TREE(base)==bm['target_managed_tree_sha256']=='e330ad10fbcfc5642b44d12c43c6db5ec4080132ccbba854d8886020d567fadc'
 assert all(H(base[r['path']])==r['sha256'] and len(base[r['path']])==r['size'] for r in bm['files'])
 assert all(base[n]==source[n] for n in base if recovery(n))
 assert set(base)<=set(source)
 sql={n:b for n,b in source.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
 assert len(sql)==13 and sql=={n:b for n,b in base.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
 profile=json.loads(source['resources/public-db-backup-profile-v1.json']);assert profile['sql_sha256']=={P(n).stem:H(b) for n,b in sql.items()} and len(profile['tables'])==28
 localraw=a.local_clean.read_bytes()
 if a.shared_manifest:shared=localraw
 else:
  assert H(localraw)==LOCAL;shared=readzip(localraw)['resources/SHARED_STAFF_UI_MANIFEST.json']
 assert H(shared)==SHARED
 d=source.copy();rid='sokna-qa-only-'+VERSION;d['VERSION.txt']=(VERSION+'\n').encode();d['resources/SHARED_STAFF_UI_MANIFEST.json']=shared
 o=json.loads(d['src/Update/emergency-owner-v1.json']);o.update(release_version=VERSION,sha256=H(d['src/Update/EmergencyOwnerCandidate.php']));d['src/Update/emergency-owner-v1.json']=J(o)
 i=json.loads(d['resources/release-identity-v1.json']);v=json.loads(d['resources/build-provenance.json']);v.update(version=VERSION,release_set_id=rid,classification='QUARANTINED_EXACT_CANDIDATE',scope='Cumulative source QA only; integrated native acceptance NOT RUN',consolidated_source_sha256=PINS,operator_warning='NOT INSTALL; no field or native acceptance',production_host_install_verified=False,target_host_install_verified=False,installed_host_accepted=False,full_business_acceptance=False,public_unchanged=False);d['resources/build-provenance.json']=J(v)
 ex=set(i['source']['digest_excludes']);m=managed(d);i.update(version=VERSION,release_set_id=rid);i['baseline']['source_versions']=[bm['version']];i['source'].update(managed_file_count=len(m),canonical_file_count=len(set(m)-ex),canonical_tree_sha256=CANON(m,ex),source_ref='Exact cumulative QA source SHA256:'+PINS);i['contracts']['public_managed_tree_policy']=POLICY;d['resources/release-identity-v1.json']=J(i)
 changed={n for n in d if d[n]!=source[n]};assert changed=={'VERSION.txt','resources/SHARED_STAFF_UI_MANIFEST.json','resources/build-provenance.json','resources/release-identity-v1.json','src/Update/emergency-owner-v1.json'}
 m=managed(d);protected={n:b for n,b in d.items() if stable(n)};assert len(m)==261 and len(protected)==6 and len(d)==267;assert not any(excluded(n) for n in d)
 assert all(d[n]==source[n] for n in d if stable(n) or recovery(n) or n in sql)
 identity=dict(format='sokna-public-clean-install-identity-v1',component='public-edge',managed_tree_policy=POLICY,version=VERSION,managed_tree_sha256=TREE(m),files=rows(m),protected_files=rows(protected))
 clean=pack(d|{'tools/clean-install-identity-v1.json':J(identity)})
 manifest=dict(format='sokna-component-package-v1',schema_version=1,component='public-edge',version=VERSION,contracts=dict(local_public_contract=1,public_managed_tree_policy=POLICY),compatibility=dict(supported_baselines=[dict(version=bm['version'],managed_tree_sha256=TREE(base))]),target_managed_tree_sha256=TREE(m),files=rows(m),qualification='QA_ONLY_NOT_INSTALL')
 update=pack({'manifest.json':J(manifest),**{'payload/'+n:b for n,b in m.items()}})
 assert managed(readzip(clean))=={n[8:]:b for n,b in readzip(update).items() if n.startswith('payload/')}
 cn='PUBLIC-35JV-CLEAN-QA-NOT-INSTALL.zip';un='PUBLIC-35JV-UPDATE-QA-NOT-INSTALL.zip';a.out.mkdir(exist_ok=False);(a.out/cn).write_bytes(clean);(a.out/un).write_bytes(update)
 receipt=dict(status='QA_PAIR_SOURCE_AND_BYTE_PARITY_PASS_NOT_INSTALL',production_authorized=False,native_acceptance='NOT_RUN',factory_workflow_executed=False,source_pins_sha256=PINS,preintegration_clean_sha256=PRE,foundation_archive_sha256=BRIDGE,shared_manifest_sha256=SHARED,version=VERSION,managed_files=len(m),protected_files=len(protected),recovery_owner_paths=sorted(n for n in d if recovery(n)),migrations=len(sql),metadata_changes=sorted(changed),unchanged_source_files=len(d)-len(changed),target_tree_sha256=TREE(m),canonical_tree_sha256=i['source']['canonical_tree_sha256'],supported_baselines=manifest['compatibility']['supported_baselines'],baseline_qualification='Historical QA origin only; new target and first transition NOT RUN',exact_clean_update_managed_parity=True,packages={cn:H(clean),un:H(update)})
 (a.out/'receipt.json').write_bytes(J(receipt));print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
