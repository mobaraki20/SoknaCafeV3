"""C03 exact candidate producer. Reuse reviewed builder primitives and central gate.
No promotion, no operational installation; only exact HH/JX origin compatibility."""
import json,hashlib,pathlib,subprocess,sys
from importlib.machinery import SourceFileLoader
P=pathlib.Path; r=P(sys.argv[1]); H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda d:(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
b=SourceFileLoader('reviewed_hh','historical-builder/release-ops/build_hh_lineage_safe.py').load_module()
u=SourceFileLoader('reviewed_public','release-ops/qa-local-public-field-ux-20261202/public-35jv-private-pair/build_public_qa_pair.py').load_module()
def read_dir(d):return {f.relative_to(d).as_posix():f.read_bytes() for f in d.rglob('*') if f.is_file()}
l=read_dir(r/'ops/local');p=read_dir(r/'ops/public')
assert b.digest(l)=='4a2032c79b9d84629d0d032efccb77142ab776efd298bb23033634d13ee90b7b'
assert u.TREE(p)=='2490b171bb950d6cc2569b6e99f786cc6819b4eda84e751a2d3094e1541fbc98'
l0=b.unpack(b.unpack((r/'hh/LOCAL-231HH-N08-CONTROLLED-UNIVERSAL-INSTALLABLE.zip').read_bytes())['artifacts/local/web.zip'])
old=b.unpack((r/'hh/LOCAL-231HH-N08-CONTROLLED-UNIVERSAL-INSTALLABLE.zip').read_bytes())
lm=json.loads(old['release-set.json']);base=lm['targets']['local'].copy()
assert b.digest(l0)==base['managed_tree_sha256']
assert b.digest(l,True)==b.digest(l0,True) and len(l)==630
po=u.readzip((r/'jx/PUBLIC-35JX-UPDATE-QA-NOT-INSTALL.zip').read_bytes());pm=json.loads(po['manifest.json'])
p0={n[8:]:v for n,v in po.items() if n.startswith('payload/')}
assert u.TREE(p0)==pm['target_managed_tree_sha256']
protected={n:v for n,v in p.items() if u.stable(n)}
assert len(protected)==6 and len(u.managed(p))==261
assert {n:v for n,v in p.items() if n.startswith('database/migrations/')}=={n:v for n,v in p0.items() if n.startswith('database/migrations/')}
assert all(p[n]==p0[n] for n in p0 if u.recovery(n))
lv='3.0.0-g6.2-workspace.231hj-scm-ops-c03-qa-20261212'
pv='3.0.0-g3.6-workspace.35jy-scm-ops-c03-qa-20261212'
lr='sokna-local-231hj-scm-ops-c03-qa-20261212';pr='sokna-public-35jy-scm-ops-c03-qa-20261212'
# Preserve all shared-file and exception ownership. Only rehash actual exception bytes.
sm='resources/SHARED_STAFF_UI_MANIFEST.json';s=json.loads(l[sm]);ps=json.loads(p[sm]);assert {k:v for k,v in s.items() if k!='local_version'}=={k:v for k,v in ps.items() if k!='local_version'}
def local_path(n):return n if n in l else 'public/'+n
assert H(''.join(x['local_path']+'\0'+x['sha256']+'\n' for x in sorted(s['files'],key=lambda x:x['local_path'])).encode())==s['artifact_sha256']
for x in s['files']:
 a=l[local_path(x['local_path'])];c=p[x['public_path']]
 assert a==c and H(a)==x['sha256'] and len(a)==x['size']
for x in s['host_exceptions']:
 a=l[local_path(x['local_path'])];c=p[x['public_path']]
 x.update(local_sha256=H(a),local_size_bytes=len(a),public_sha256=H(c),public_size_bytes=len(c))
s['local_version']=lv;l[sm]=p[sm]=J(s)
l['VERSION.txt']=(lv+'\n').encode();inv='resources/local-managed-files-v1.json';li=json.loads(l[inv]);assert sorted(li['files'])==sorted(l0);li['files']=sorted(l);l[inv]=J(li)
web=b.write(l)
lm.update(release_set_id=lr,sequence=202612120001,status='QA_SCM_OPS_C03_NOT_RELEASED',for_install=False,production_pass=False,supported_baselines=[{'local':base}])
lm['targets']['local']={**base,'version':lv,'release_id':lr,'managed_files':len(l),'managed_tree_sha256':b.digest(l)}
lm['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web))
assert lm['database']['local']['migration_dag']==[]
lm['qualification']={k:(False if isinstance(v,bool) else v) for k,v in lm['qualification'].items()}
lm['qa_notes']={'source_approval_pending':True,'controlled_candidate_ci_only':True,'operator_install_allowed':False,'distribution_authorized':False,'production_deployment_authorized':False,'cafe_production_approved':False,'field_install_verified':False,'current_web_sha256':H(web),'scope':'EXACT_HH_N08_TO_HJ_QA_ONLY','qualification_scope':'Source HTTP/browser/Runtime receipts; new package native admission and independent restore not run.'}
lzip=b.write({'release-set.json':J(lm),'artifacts/local/web.zip':web})
# Public metadata conventions from the reviewed pair builder. No compatibility broadening.
p['VERSION.txt']=(pv+'\n').encode()
k='src/Update/emergency-owner-v1.json';o=json.loads(p[k]);assert o['sha256']==H(p['src/Update/EmergencyOwnerCandidate.php']);o['release_version']=pv;p[k]=J(o)
k='resources/build-provenance.json';v=json.loads(p[k]);v.update(version=pv,release_set_id=pr,consolidated_source_sha256='2490b171bb950d6cc2569b6e99f786cc6819b4eda84e751a2d3094e1541fbc98',classification='QUARANTINED_EXACT_CANDIDATE',scope='SCM OPS C03 source QA; new package native/field acceptance not run',operator_warning='NOT INSTALL',production_authorized=False,installation_authorized=False,installed_host_accepted=False,production_host_install_verified=False,target_host_install_verified=False,full_business_acceptance=False,source_commit='67660ad45bfc643a303dc343c2fb8b0b9fc8a5f8');p[k]=J(v)
k='resources/release-identity-v1.json';i=json.loads(p[k]);ex=set(i['source']['digest_excludes']);i.update(version=pv,release_set_id=pr);i['baseline']['source_versions']=[pm['version']];i['source'].update(canonical_tree_sha256=u.CANON(u.managed(p),ex),source_ref='Exact SCM-OPS C03 source SHA256:2490b171bb950d6cc2569b6e99f786cc6819b4eda84e751a2d3094e1541fbc98');p[k]=J(i)
m=u.managed(p);assert len(m)==261 and protected=={n:v for n,v in p.items() if u.stable(n)}
assert u.CANON(m,ex)==i['source']['canonical_tree_sha256']
basep={'version':pm['version'],'managed_tree_sha256':pm['target_managed_tree_sha256']}
pm.update(version=pv,compatibility={'supported_baselines':[basep]},target_managed_tree_sha256=u.TREE(m),files=u.rows(m),qualification='QA_ONLY_NOT_INSTALL')
pi={'format':'sokna-public-clean-install-identity-v1','component':'public-edge','managed_tree_policy':u.POLICY,'version':pv,'managed_tree_sha256':u.TREE(m),'files':u.rows(m),'protected_files':u.rows(protected)}
pz=u.pack({'manifest.json':J(pm),**{'payload/'+n:v for n,v in m.items()}},(2026,12,12,0,0,0));pc=u.pack(p|{'tools/clean-install-identity-v1.json':J(pi)},(2026,12,12,0,0,0))
assert u.managed(u.readzip(pc))=={n[8:]:v for n,v in u.readzip(pz).items() if n.startswith('payload/')}
for side,files,version,source,origin in [('local',[('LOCAL-231HJ-SCM-OPS-C03-QA-NOT-INSTALL.zip',lzip,'local-update')],lv,b.digest(l),base),('public',[('PUBLIC-35JY-SCM-OPS-C03-UPDATE-QA-NOT-INSTALL.zip',pz,'public-update'),('PUBLIC-35JY-SCM-OPS-C03-CLEAN-QA-NOT-INSTALL.zip',pc,'public-clean')],pv,u.TREE(m),basep)]:
 out=r/'candidates'/side;out.mkdir(parents=True)
 packages=[]
 for name,raw,kind in files:
  (out/name).write_bytes(raw);packages.append(dict(file=name,sha256=H(raw),kind=kind,component=side,version=version))
 rec={'status':'QA_ONLY_NOT_INSTALL','component':side,'origin':origin,'source_tree':source,'packages':packages,'source_acceptance_runs':[48894647977,48895696138,48895990212],'new_package_native_acceptance':'NOT_RUN','production_authorized':False}
 (out/'source-receipt.json').write_bytes(J(rec))
 contract={'schema':'sokna-candidate-contract-v1','producer':{'run_id':'same_run','artifact':'SOKNA-SCM-OPS-C03-'+side.upper()+'-QA-NOT-INSTALL'},'component':side,'source_authority':{'approved_checkpoint':'C02 exact source pins and C03 scoped lab proof; source delivery approval pending','source_sha256':source},'packages':packages,'supporting_files':[{'file':'source-receipt.json','sha256':H((out/'source-receipt.json').read_bytes())}],'production_authorized':False}
 (out/'candidate-contract.json').write_bytes(J(contract));print(json.dumps(rec))
