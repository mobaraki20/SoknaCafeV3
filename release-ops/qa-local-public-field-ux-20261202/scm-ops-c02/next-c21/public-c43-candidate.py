"""Exact KB Public successor using the existing release-set composer; no Local changes."""
import os,pathlib,sys,json,subprocess,hashlib
P=pathlib.Path;r=P(os.environ['RUNNER_TEMP']);here=P(__file__).parent
assert os.environ['GITHUB_ACTIONS']=='true' and os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
sys.path.insert(0,str(here.parent.parent/'public-35jv-private-pair'))
import build_public_qa_pair as b
H,J,T=b.H,b.J,b.TREE
source=r/'kb';c=source/'PUBLIC-35KB-PURCHASE-CLEAN-QA-NOT-INSTALL.zip';u=source/'PUBLIC-35KB-PURCHASE-UPDATE-QA-NOT-INSTALL.zip'
cr,ur=c.read_bytes(),u.read_bytes();assert H(cr)=='1dff5bd7d58e07000c17cfc323f936d2da8d692aeed6744337ddde4254d9ab24' and H(ur)=='18ceb63cc30853ac0f725634c2c437b19b9bb615682cbf5c220d62fecd8d010c'
old=b.readzip(cr);uu=b.readzip(ur);m=json.loads(uu['manifest.json']);d=dict(old)
managed=b.managed(old);assert managed=={n[8:]:v for n,v in uu.items() if n.startswith('payload/')}
origin={'version':old['VERSION.txt'].decode().strip(),'managed_tree_sha256':T(managed)}
assert origin['managed_tree_sha256']==m['target_managed_tree_sha256']=='ec2928f9dc285802adbce530f40996bac1698e9bb96e7ac262b223c8018a37c9'
assert len(managed)==264 and m['version']==origin['version']
manifest=json.loads((here/'c43-source-pins.json').read_bytes());patch=here/'c43-public-device.patch'
assert H(patch.read_bytes())==manifest['patch_sha256']
expected=manifest['changed'];assert set(expected)=={'assets/staff-app/public-device.js','src/Http/PublicHttpKernel.php','src/Http/RealtimeHttpAdapter.php','src/Remote/RemoteStaffPageRenderer.php'}
w=r/'c43-source';w.mkdir()
for n,h in expected.items():
 assert H(old[n])==h['before'];p=w/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(old[n])
subprocess.run(['git','apply','--check',str(patch)],cwd=w,check=True);subprocess.run(['git','apply',str(patch)],cwd=w,check=True)
for n,h in expected.items():
 d[n]=(w/n).read_bytes();assert H(d[n])==h['after']
 if n.endswith('.php'):subprocess.run(['php','-l',str(w/n)],check=True)
 else:subprocess.run(['node','--check',str(w/n)],check=True)
version='3.0.0-g3.6-workspace.35kc-scm-ops-c43-device-qa-20261215';rid='sokna-public-35kc-scm-ops-c43-device-qa-20261215'
# Existing Routine unified and Emergency v1 verifiers both enforce 64 ASCII characters.
assert 1<=len(version)<=64 and all(c.isascii() and (c.isalnum() or c in '._+-') for c in version) and version[0].isalnum()
d['VERSION.txt']=(version+'\n').encode()
k='src/Update/emergency-owner-v1.json';o=json.loads(d[k]);assert o['sha256']==H(d['src/Update/EmergencyOwnerCandidate.php']);o['release_version']=version;d[k]=J(o)
k='resources/release-identity-v1.json';i=json.loads(d[k]);ex=set(i['source']['digest_excludes']);tier='CONTROLLED_OPERATOR_FIELD_ACCEPTANCE_PENDING';i.update(version=version,release_set_id=rid,qualification={'tier':tier,'claim_rule':'QA only; exact native gates and separate controlled delivery required.'});i['baseline']['source_versions']=[origin['version']];i['source'].update(source_ref=os.environ['GITHUB_SHA'],managed_file_count=len(b.managed(d)),canonical_file_count=len(set(b.managed(d))-ex),canonical_tree_sha256=b.CANON(b.managed(d),ex));d[k]=J(i)
k='resources/build-provenance.json';v=json.loads(d[k]);v.update(version=version,release_set_id=rid,source_commit=os.environ['GITHUB_SHA'],classification=tier,scope='C43 NOTIF-C43-01 only; exact KB origin; native acceptance pending',operator_warning='NOT INSTALL; exact native and controlled delivery receipt required.',installation_authorized=False,production_authorized=False,full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,target_host_install_verified=False,qualification_only=False,consolidated_source_sha256=i['source']['canonical_tree_sha256']);d[k]=J(v)
md=b.managed(d);protected={n:v for n,v in d.items() if b.stable(n)}
assert len(md)==264 and len(protected)==6 and b.CANON(md,ex)==i['source']['canonical_tree_sha256']
cid=json.loads(d.pop('tools/clean-install-identity-v1.json'));cid.update(version=version,managed_tree_sha256=T(md),files=b.rows(md),protected_files=b.rows(protected))
m.update(version=version,target_managed_tree_sha256=T(md),files=b.rows(md),compatibility={'supported_baselines':[origin]},qualification=tier)
m['provenance']={'build':'C43 NOTIF-C43-01 only; existing candidate factory','release_qualification':tier,'qualification_qa_run':'EXACT_FINAL_DELIVERY_RECEIPT_REQUIRED','installation_authorized':False,'production_host_qualified':False,'offline_qualified':False,'host_operator_note':v['operator_warning']}
stamp=(2026,12,15,0,0,0);clean=b.pack(d|{'tools/clean-install-identity-v1.json':J(cid)},stamp);update=b.pack({'manifest.json':J(m)}|{'payload/'+n:v for n,v in md.items()},stamp)
cl=b.readzip(clean);up=b.readzip(update);assert b.managed(cl)=={n[8:]:v for n,v in up.items() if n.startswith('payload/')}
changed=sorted(n for n in set(cl)|set(old) if cl.get(n)!=old.get(n));assert set(changed)==set(expected)|{'VERSION.txt','tools/clean-install-identity-v1.json','src/Update/emergency-owner-v1.json','resources/release-identity-v1.json','resources/build-provenance.json'}
assert all(old[n]==cl[n] for n in old if b.stable(n) or b.recovery(n) or n.startswith('database/migrations/'))
assert len([n for n in md if n.startswith('database/migrations/') and n.endswith('.sql')])==13
out=r/'c43-public';out.mkdir();pk=[]
for name,raw,kind in [('PUBLIC-35KC-DEVICE-CLEAN-QA-NOT-INSTALL.zip',clean,'public-clean'),('PUBLIC-35KC-DEVICE-UPDATE-QA-NOT-INSTALL.zip',update,'public-update')]:
 (out/name).write_bytes(raw);pk.append(dict(file=name,sha256=H(raw),kind=kind,component='public',version=version))
# Test the exact JS contained in both finished archives; service worker unchanged.
js=w/'assets/staff-app/public-device.js';assert js.read_bytes()==cl['assets/staff-app/public-device.js']==md['assets/staff-app/public-device.js']
q=subprocess.run(['node',str(here/'device-reconciliation-c43.cjs'),str(js)],capture_output=True,check=True);receipt=json.loads(q.stdout);assert len(receipt['results'])==38 and all(x['status']=='PASS' for x in receipt['results']) and receipt['source_sha256']==expected['assets/staff-app/public-device.js']['after'];(out/'device-reconciliation-receipt.json').write_bytes(q.stdout)
rec=dict(status='EXACT_DEVICE_RECONCILIATION_CANDIDATE_PENDING_NATIVE',component='public',version=version,source_commit=os.environ['GITHUB_SHA'],target_tree=T(md),origin=origin,changed_paths=changed,product_changes=expected,packages=pk,production_authorized=False,delivery_authorized=False,native_acceptance='NOT_RUN',migrations=13,service_worker_unchanged=True,local_unchanged=True,source_archive_sha256=H(cr),patch_sha256=H(patch.read_bytes()))
(out/'source-receipt.json').write_bytes(J(rec));contract={'schema':'sokna-candidate-contract-v1','producer':{'run_id':'same_run','artifact':'SCM-OPS-C43-KC-PUBLIC-EXACT-CANDIDATE'},'component':'public','source_authority':{'approved_checkpoint':'C43 owner-authorized NOTIF-C43-01 isolated fix on exact accepted KB; native acceptance pending','source_sha256':i['source']['canonical_tree_sha256']},'packages':pk,'supporting_files':[{'file':n,'sha256':H((out/n).read_bytes())} for n in ['source-receipt.json','device-reconciliation-receipt.json']],'production_authorized':False};(out/'candidate-contract.json').write_bytes(J(contract))
print('PASS exact Public candidate composition and affected client regressions',pk,flush=True)
