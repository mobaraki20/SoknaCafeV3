"""Compose exact financial Web inputs and use existing release factory format.
No install authorization, native acceptance or inherited qualification is claimed."""
import os,pathlib,runpy,hashlib,sys,json,zipfile,subprocess
P=pathlib.Path;here=P(__file__).parent;r=P(os.environ['RUNNER_TEMP'])
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SCM_OPS_C07_INTEGRATED')=='YES'
sys.path.insert(0,str(here.parent/'public-35jv-private-pair'))
import build_public_qa_pair as b
runpy.run_path(str(here/'finance-final-prepare-c07.py'))
H=b.H;J=b.J;tree=b.TREE
def files(root):return {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file()}
def pinned(path,digest):
 raw=path.read_bytes();assert H(raw)==digest;return raw
hj=pinned(r/'hj/LOCAL-231HJ-CONTROLLED-HH-N08-UPDATE.zip','d61aa714801a16e2fe2f92a87b64fde8ff58c4efcd37a82708771dce0bb8da99')
jy=pinned(r/'jy/PUBLIC-35JY-CONTROLLED-CLEAN.zip','220e0026d361e4116045e89407011b56343be76f9211629761deac3e0fd0b5be')
ju=pinned(r/'jy/PUBLIC-35JY-CONTROLLED-UPDATE.zip','72ee1a9c7c85f26895adbe85916c100aea1767ed6366b9f974d0b82969d57ad4')
ho=b.readzip(hj);old_l=b.readzip(ho['artifacts/local/web.zip']);old_p=b.readzip(jy);old_u=b.readzip(ju)
lm=json.loads(ho['release-set.json']);pm=json.loads(old_u['manifest.json'])
l=files(r/'ops/local');p=files(r/'ops/public')
assert tree(old_l)==lm['targets']['local']['managed_tree_sha256']
assert b.managed(old_p)=={n[8:]:v for n,v in old_u.items() if n.startswith('payload/')}
assert tree(b.managed(old_p))==pm['target_managed_tree_sha256']
assert set(old_l)<=set(l) and set(old_p)<=set(p)
for n in old_p:
 if b.stable(n) or b.recovery(n) or n.startswith('database/migrations/'):assert old_p[n]==p[n],n
sql=lambda d:{P(n).stem:H(v) for n,v in sorted(d.items()) if n.startswith('database/migrations/') and n.endswith('.sql')}
fp=lambda d:'migration-ledger-sha256-v1:'+H(''.join(n+'\0'+h+'\n' for n,h in sorted(sql(d).items())).encode())
assert fp(old_l)==lm['targets']['local']['schema_fingerprint']
assert len(sql(old_l))==94 and len(sql(l))==95 and all(sql(l)[k]==v for k,v in sql(old_l).items())
assert list(sql(l))[-1]=='0095_accommodation_itemized_transfers'
assert len(sql(p))==13 and sql(p)==sql(old_p)
lv='3.0.0-g6.2-workspace.231hk-scm-ops-c07-finance-20261212';pv='3.0.0-g3.6-workspace.35jz-scm-ops-c07-finance-20261212'
lr='sokna-local-231hk-scm-ops-c07-finance-20261212';pr='sokna-public-35jz-scm-ops-c07-finance-20261212'
l['VERSION.txt']=(lv+'\n').encode();p['VERSION.txt']=(pv+'\n').encode()
shared=json.loads(l['resources/SHARED_STAFF_UI_MANIFEST.json'])
assert shared==json.loads(p['resources/SHARED_STAFF_UI_MANIFEST.json'])
for row in shared['files']:
 a=l[row['local_path']];z=p[row['public_path']]
 assert a==z and H(a)==row['sha256'] and len(a)==row['size'],row
for row in shared['host_exceptions']:
 a=l[row['local_path']];z=p[row['public_path']]
 if row['local_sha256']!=H(a) or row['public_sha256']!=H(z):
  assert row['local_path']=='public/assets/hall-settlement-v32.js',row
  row.update(local_sha256=H(a),public_sha256=H(z),local_size_bytes=len(a),public_size_bytes=len(z))
  row['reason']+=' C07 itemized accommodation and exact recovery preserve host-specific transport.'
shared['local_version']=lv
assert shared['artifact_sha256']==H(''.join(row['local_path']+'\0'+row['sha256']+'\n' for row in sorted(shared['files'],key=lambda x:x['local_path'])).encode())
l['resources/SHARED_STAFF_UI_MANIFEST.json']=p['resources/SHARED_STAFF_UI_MANIFEST.json']=J(shared)
lmf=json.loads(l['resources/local-managed-files-v1.json']);lmf['files']=sorted(l);l['resources/local-managed-files-v1.json']=J(lmf)
assert set(lmf['files'])==set(l)
o=json.loads(p['src/Update/emergency-owner-v1.json']);assert o['sha256']==H(p['src/Update/EmergencyOwnerCandidate.php']);o['release_version']=pv;p['src/Update/emergency-owner-v1.json']=J(o)
origin={'version':old_p['VERSION.txt'].decode().strip(),'managed_tree_sha256':tree(b.managed(old_p))}
k='resources/release-identity-v1.json';i=json.loads(p[k]);ex=set(i['source']['digest_excludes']);i.update(version=pv,release_set_id=pr,qualification={'tier':'CONTROLLED_OPERATOR_FIELD_ACCEPTANCE_PENDING','claim_rule':'Exact native and final receipt required; no live installation authorization.'})
i['baseline']['source_versions']=[origin['version']]
i['source'].update(source_ref=os.environ['GITHUB_SHA'],managed_file_count=len(b.managed(p)),canonical_file_count=len(set(b.managed(p))-ex),canonical_tree_sha256=b.CANON(b.managed(p),ex))
p[k]=J(i)
k='resources/build-provenance.json';v=json.loads(p[k]);v.update(version=pv,release_set_id=pr,source_commit=os.environ['GITHUB_SHA'],classification='CONTROLLED_OPERATOR_FIELD_ACCEPTANCE_PENDING',scope='C07 exact paired financial source; native and delivery receipts pending',operator_warning='NOT INSTALL until exact native and controlled delivery receipt; separate live authorization.',installation_authorized=False,production_authorized=False,full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,target_host_install_verified=False,qualification_only=False,consolidated_source_sha256=b.CANON(b.managed(p),ex),public_unchanged=False);p[k]=J(v)
m=b.managed(p);protected={n:v for n,v in p.items() if b.stable(n)}
assert len(protected)==6 and i['source']['canonical_tree_sha256']==b.CANON(m,ex)
cid=json.loads(p.pop('tools/clean-install-identity-v1.json'));cid.update(version=pv,managed_tree_sha256=tree(m),files=b.rows(m),protected_files=b.rows(protected))
pm.update(version=pv,target_managed_tree_sha256=tree(m),files=b.rows(m),compatibility={'supported_baselines':[origin]},qualification='CONTROLLED_OPERATOR_FIELD_ACCEPTANCE_PENDING')
pm['provenance']={'build':'C07 exact financial source and existing CC52 controlled candidate gate','release_qualification':pm['qualification'],'qualification_qa_run':'EXACT_FINAL_DELIVERY_RECEIPT_REQUIRED','installation_authorized':False,'production_host_qualified':False,'offline_qualified':False,'host_operator_note':v['operator_warning']}
cn='PUBLIC-35JZ-C07-CONTROLLED-CLEAN-PENDING-RECEIPT.zip';un='PUBLIC-35JZ-C07-CONTROLLED-UPDATE-PENDING-RECEIPT.zip'
stamp=(2026,12,12,0,0,0)
cr=b.pack(p|{'tools/clean-install-identity-v1.json':J(cid)},stamp);ur=b.pack({'manifest.json':J(pm)}|{'payload/'+n:v for n,v in m.items()},stamp)
assert b.managed(b.readzip(cr))=={n[8:]:v for n,v in b.readzip(ur).items() if n.startswith('payload/')}
# Local candidate is quarantined until the existing native release gates run.
lo=lm['targets']['local'].copy();lm['supported_baselines']=[{'local':lo}]
lm.update(release_set_id=lr,sequence=lm['sequence']+1,status='QA_ONLY_NOT_INSTALL',for_install=False,production_pass=False,signature=None)
lm['targets']['local'].update(release_id=lr,version=lv,managed_tree_sha256=tree(l),managed_files=len(l),migration_head=list(sql(l))[-1],schema_fingerprint=fp(l))
lm['database']['local']['migration_dag']=[{'id':list(sql(l))[-1],'sha256':sql(l)[list(sql(l))[-1]],'depends_on':[lo['migration_head']]}]
lm['qualification']={k:(False if isinstance(v,bool) else 0 if isinstance(v,int) else 'C07_NATIVE_NOT_RUN') for k,v in lm['qualification'].items()}
lm['qa_notes']={'scope':'C07 exact financial source candidate; native qualification pending','operator_install_allowed':False,'distribution_authorized':False,'production_deployment_authorized':False,'field_install_verified':False}
web=b.pack(l,stamp);lm['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web))
lrzip=b.pack({'release-set.json':J(lm),'artifacts/local/web.zip':web},stamp)
def delta(old,new):
 return [{'path':n,'old_sha256':H(old[n]) if n in old else None,'new_sha256':H(new[n]) if n in new else None} for n in sorted(set(old)|set(new)) if old.get(n)!=new.get(n)]
for side,version,inputs,old,new,packages in [('local',lv,{'base_sha256':H(hj),'base_tree':tree(old_l)},old_l,l,[('LOCAL-231HK-C07-UPDATE-QA-NOT-INSTALL.zip',lrzip,'local-update')]),('public',pv,{'base_sha256':H(jy),'base_update_sha256':H(ju),'base_tree':origin['managed_tree_sha256']},old_p,b.readzip(cr),[(cn,cr,'public-clean'),(un,ur,'public-update')])]:
 out=r/('candidate-'+side);out.mkdir()
 rows=[]
 for name,raw,kind in packages:
  (out/name).write_bytes(raw);rows.append(dict(file=name,sha256=H(raw),kind=kind,component=side,version=version))
 rec=dict(status='EXACT_SOURCE_CANDIDATE_PENDING_NATIVE',component=side,version=version,inputs=inputs,source_commit=os.environ['GITHUB_SHA'],source_delta=delta(old,new),packages=rows,production_authorized=False,delivery_authorized=False,native_acceptance='NOT_RUN',target_tree=tree(l) if side=='local' else tree(m),migrations=95 if side=='local' else 13)
 if side=='public':rec.update(origin=origin,origin_zip_sha256=H(jy),canonical_tree=i['source']['canonical_tree_sha256'],clean_sha256=H(cr),update_sha256=H(ur))
 else:rec.update(origin=lo,web_sha256=H(web),schema_fingerprint=fp(l),migration_head=list(sql(l))[-1])
 (out/'source-receipt.json').write_bytes(J(rec))
 contract={'schema':'sokna-candidate-contract-v1','producer':{'run_id':'same_run','artifact':'SCM-OPS-C07-'+side.upper()+'-EXACT-CANDIDATE'},'component':side,'source_authority':{'approved_checkpoint':'C07 approved scope; candidate only, exact new native acceptance pending','source_sha256':tree(l) if side=='local' else i['source']['canonical_tree_sha256']},'packages':rows,'supporting_files':[{'file':'source-receipt.json','sha256':H((out/'source-receipt.json').read_bytes())}],'production_authorized':False}
 (out/'candidate-contract.json').write_bytes(J(contract))
 print('PASS exact candidate bytes, manifest, historical SQL, protected paths and source delta',side,[(x['file'],x['sha256']) for x in rows],flush=True)
