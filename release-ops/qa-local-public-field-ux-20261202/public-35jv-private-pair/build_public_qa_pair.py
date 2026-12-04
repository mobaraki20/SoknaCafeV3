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
def pack(d,stamp=(2026,12,4,0,0,0)):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w') as z:
  for n,v in sorted(d.items()):
   i=zipfile.ZipInfo(n,stamp);i.create_system=3;i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v,compresslevel=9)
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

def controlled_handoff(source_raw,clean_raw,update_raw):
 # CC52 controlled candidate metadata procedure; retain exact 35jv QA bytes.
 # No operational permission and no new baseline qualification.
 import stat
 def strict(raw):
  with zipfile.ZipFile(io.BytesIO(raw)) as z:
   assert all(n and not n.startswith('/') and '\\' not in n and '..' not in n.split('/') and not n.endswith('/') for n in z.namelist())
   assert all(not stat.S_ISLNK(i.external_attr>>16) for i in z.infolist())
  return readzip(raw)
 source_sha='61aaf66b1cdcd28ef2d336c9f9a872fac93803d02e0fe5a9ed07b97c5bfced6d'
 target_version='3.0.0-g3.6-workspace.35jw-controlled-operator-20261205'
 tier='CONTROLLED_OPERATOR_FIELD_ACCEPTANCE_PENDING'
 checkpoint='231hg-35jv-recovered-joint-qa-20261205'
 assert (H(source_raw),H(clean_raw),H(update_raw))==(source_sha,'8c924c9a05126068c695cfff9dd4ea33e999cefc998a8b263b204073f8a4b4d9','ec09f988aedf44de03b190d539e7d7322ffda7c7fbcd2c1da654f4442d5597ab')
 source=strict(source_raw);old=strict(clean_raw);u=strict(update_raw);m=json.loads(u.pop('manifest.json'));d=dict(old)
 oldid=json.loads(d.pop('tools/clean-install-identity-v1.json'))
 assert len(source)==len(d)==267 and set(source)==set(d)
 old_managed=managed(d);protected={n:b for n,b in d.items() if stable(n)}
 assert len(old_managed)==261 and len(protected)==6 and set(d)==set(old_managed)|set(protected)
 assert {n[8:]:v for n,v in u.items()}==old_managed and all(n.startswith('payload/') for n in u)
 assert m['format']=='sokna-component-package-v1' and m['component']=='public-edge' and m['qualification']=='QA_ONLY_NOT_INSTALL'
 assert m['version']==oldid['version']==d['VERSION.txt'].decode().strip()==VERSION
 assert m['target_managed_tree_sha256']==oldid['managed_tree_sha256']==TREE(old_managed)
 assert m['files']==oldid['files']==rows(old_managed) and oldid['protected_files']==rows(protected)
 assert m['compatibility']['supported_baselines']==[{'managed_tree_sha256':'e330ad10fbcfc5642b44d12c43c6db5ec4080132ccbba854d8886020d567fadc','version':'3.0.0-g3.6-workspace.35jt-ui-only-qa'}]
 meta={'VERSION.txt','src/Update/emergency-owner-v1.json','resources/release-identity-v1.json','resources/build-provenance.json'}
 assert {n for n in d if d[n]!=source[n]}==meta|{'resources/SHARED_STAFF_UI_MANIFEST.json'}
 assert H(d['resources/SHARED_STAFF_UI_MANIFEST.json'])==SHARED
 sql={n:b for n,b in d.items() if n.startswith('database/migrations/') and n.endswith('.sql')};assert len(sql)==13
 assert all(source[n]==b for n,b in sql.items())
 rid='sokna-public-35jw-controlled-operator-20261205'
 d['VERSION.txt']=(target_version+'\n').encode()
 k='src/Update/emergency-owner-v1.json';o=json.loads(d[k]);assert o['release_version']==VERSION and o['sha256']==H(d['src/Update/EmergencyOwnerCandidate.php']);o['release_version']=target_version;d[k]=J(o)
 k='resources/release-identity-v1.json';i=json.loads(d[k]);ex=set(i['source']['digest_excludes']);assert CANON(old_managed,ex)==i['source']['canonical_tree_sha256']
 i.update(version=target_version,release_set_id=rid,qualification={'tier':tier,'claim_rule':'Pending exact final QA gates and separate operator delivery approval. No installation or production authorization.'})
 i['source']['canonical_tree_sha256']=CANON(managed(d),ex);d[k]=J(i)
 k='resources/build-provenance.json';p=json.loads(d[k]);p.update(version=target_version,release_set_id=rid,classification=tier,scope='Controlled Public candidate pending exact final archive gates; update exact proven origins only, clean empty path and DB only',operator_warning='NOT INSTALL until separate final delivery approval and exact host preflight; no automatic deployment.',full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,target_host_install_verified=False,qualification_only=False,qa_only_schema_compatibility=False);d[k]=J(p)
 assert {n for n in d if d[n]!=old[n]}==meta
 assert all(d[n]==b for n,b in protected.items()) and all(d[n]==b for n,b in sql.items())
 target=managed(d);tree=TREE(target);assert CANON(target,ex)==i['source']['canonical_tree_sha256']
 identity=dict(oldid,version=target_version,managed_tree_sha256=tree,files=rows(target),protected_files=rows(protected))
 m.update(version=target_version,target_managed_tree_sha256=tree,files=rows(target),qualification=tier)
 m['provenance']={'build':'CC52 metadata-only controlled candidate from exact 35jv factory pair','release_qualification':tier,'qualification_qa_run':'EXACT_FINAL_DELIVERY_RECEIPT_REQUIRED','installation_authorized':False,'production_host_qualified':False,'offline_qualified':False,'host_operator_note':'NOT INSTALL; separate delivery approval, exact host preflight and independent backup required.'}
 cl=pack(d|{'tools/clean-install-identity-v1.json':J(identity)},(2026,12,5,0,0,0))
 up=pack({'manifest.json':J(m)}|{'payload/'+n:b for n,b in target.items()},(2026,12,5,0,0,0))
 assert managed(strict(cl))=={n[8:]:b for n,b in strict(up).items() if n.startswith('payload/')}
 assert H(cl)=='5ef2a8395aae5a1529008a1bfd8edb502dcc8e7b6138d794b140a83d75a5fc3b'
 assert H(up)=='6680fd854b5e2686611d5f209b03b775fa4ca1d94238ab42d8fd686fff0683c9'
 receipt={'status':'PENDING_EXACT_FINAL_GATE_NOT_INSTALL','checkpoint':checkpoint,'source_sha256':source_sha,'target':target_version,'tree':tree,'canonical':i['source']['canonical_tree_sha256'],'protected':{n:H(b) for n,b in sorted(protected.items())},'update_sha256':H(up),'clean_sha256':H(cl),'files':len(d),'migrations':len(sql),'changed_files':sorted(meta),'generated_clean_identity_sha256':H(J(identity)),'source_to_candidate_metadata':{n:H(d[n]) for n in sorted(meta|{'resources/SHARED_STAFF_UI_MANIFEST.json'})},'baselines':m['compatibility']['supported_baselines'],'scope':'CONTROLLED_CANDIDATE_PREPARATION_ONLY','delivery_authorized':False,'production_authorized':False,'field_acceptance':False,'native_exact_target':'NOT_RUN','source_approved_for_release':False}
 return cl,up,receipt

if __name__=='__main__':
 import sys
 if len(sys.argv)==6 and sys.argv[1]=='--controlled-handoff':
  source,clean,update,out=map(P,sys.argv[2:])
  cl,up,r=controlled_handoff(source.read_bytes(),clean.read_bytes(),update.read_bytes())
  out.mkdir(exist_ok=False)
  (out/'PUBLIC-35JW-CONTROLLED-CANDIDATE-CLEAN-NOT-INSTALL.zip').write_bytes(cl)
  (out/'PUBLIC-35JW-CONTROLLED-CANDIDATE-UPDATE-NOT-INSTALL.zip').write_bytes(up)
  (out/'factory-build-receipt.json').write_bytes(J(r))
  print(json.dumps(r,indent=2))
 else:main()
