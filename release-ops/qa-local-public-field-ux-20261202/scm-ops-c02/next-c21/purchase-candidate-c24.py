"""C24 purchase-only exact candidate. Existing factory format, no delivery.
Only the two independently accepted C21 report JS changes enter this candidate.
"""
import pathlib,os,sys,json,hashlib
P=pathlib.Path;r=P(os.environ['RUNNER_TEMP']);here=P(__file__).parent
assert os.environ['GITHUB_ACTIONS']=='true' and os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
sys.path.insert(0,str(here.parent.parent/'public-35jv-private-pair'))
import build_public_qa_pair as b
H,J,T=b.H,b.J,b.TREE
def pin(p,h):
 raw=p.read_bytes();assert H(raw)==h,p.name;return raw
lo_raw=pin(r/'hk/LOCAL-231HK-C07-UPDATE-QA-NOT-INSTALL.zip','62dcfce9f79080acfb9fafe4906c211e42fbd38c1f86f477cacf3d89eb699c3b')
pc_raw=pin(r/'ka/PUBLIC-35KA-C07-CONTROLLED-CLEAN-PENDING-RECEIPT.zip','b5cd81529f59b4ef2e86408dadbc601a6c2b62f7ed739e82cc7912d3ded84d5a')
pu_raw=pin(r/'ka/PUBLIC-35KA-C07-CONTROLLED-UPDATE-PENDING-RECEIPT.zip','d44a87ad1a5fbcb1b7739b0226cb97a6ff8c8ed3b5d3b28d732c55652054344d')
outer=b.readzip(lo_raw);old_l=b.readzip(outer['artifacts/local/web.zip']);old_p=b.readzip(pc_raw);old_u=b.readzip(pu_raw)
l=dict(old_l);p=dict(old_p)
lm=json.loads(outer['release-set.json']);pm=json.loads(old_u['manifest.json']);lo=lm['targets']['local'].copy()
assert T(old_l)==lo['managed_tree_sha256']
assert b.managed(old_p)=={n[8:]:v for n,v in old_u.items() if n.startswith('payload/')}
assert T(b.managed(old_p))==pm['target_managed_tree_sha256']
rows=json.loads((here/'next-source-manifest.json').read_text())
changes=[]
for host,d,path in [('HK',l,'public/assets/reports-workspace.js'),('KA',p,'assets/reports-workspace.js')]:
 row=next(x for x in rows if x['component']==host and x['path']==path)
 v=(r/'next-c21'/host/path).read_bytes()
 assert H(d[path])==row['before_sha256'] and H(v)==row['after_sha256']
 d[path]=v;changes.append(row)
assert len(changes)==2
lv='3.0.0-g6.2-workspace.231hl-scm-ops-c24-purchase-qa-20261213'
pv='3.0.0-g3.6-workspace.35kb-scm-ops-c24-purchase-qa-20261213'
lr='sokna-local-231hl-scm-ops-c24-purchase-qa-20261213'
pr='sokna-public-35kb-scm-ops-c24-purchase-qa-20261213'
l['VERSION.txt']=(lv+'\n').encode();p['VERSION.txt']=(pv+'\n').encode()
local_shared=json.loads(l['resources/SHARED_STAFF_UI_MANIFEST.json']);shared=json.loads(p['resources/SHARED_STAFF_UI_MANIFEST.json'])
# KA has a later accepted host-exception ledger for Public Hall. Preserve
# that exact ledger, not the older HK description. Check all actual bytes.
assert all(local_shared[k]==shared[k] for k in local_shared if k not in ('classification_note','host_exceptions'))
assert [row['local_path'] for row in local_shared['host_exceptions']]==[row['local_path'] for row in shared['host_exceptions']]
for a,z in zip(local_shared['host_exceptions'],shared['host_exceptions']):
 if a!=z:
  assert a['local_path']=='public/assets/staff-app/hall-workspace.js' and a['local_sha256']==z['local_sha256'] and a['local_size_bytes']==z['local_size_bytes']
  assert H(old_l[z['local_path']])==z['local_sha256'] and H(old_p[z['public_path']])==z['public_sha256']
for row in shared['files']:
 a,z=l[row['local_path']],p[row['public_path']]
 assert a==z and H(a)==row['sha256'] and len(a)==row['size']
for row in shared['host_exceptions']:
 a,z=l[row['local_path']],p[row['public_path']]
 if row['local_sha256']!=H(a) or row['public_sha256']!=H(z):
  assert row['local_path']=='public/assets/reports-workspace.js'
  row.update(local_sha256=H(a),public_sha256=H(z),local_size_bytes=len(a),public_size_bytes=len(z))
  row['reason']+=' C24 purchase ordering only; host capability contract retained.'
shared['local_version']=lv
l['resources/SHARED_STAFF_UI_MANIFEST.json']=p['resources/SHARED_STAFF_UI_MANIFEST.json']=J(shared)
assert set(l)==set(old_l)
assert set(json.loads(l['resources/local-managed-files-v1.json'])['files'])==set(l)
lm['supported_baselines']=[{'local':lo}]
lm.update(release_set_id=lr,sequence=lm['sequence']+1,status='QA_ONLY_NOT_INSTALL',for_install=False,production_pass=False,signature=None)
lm['targets']['local'].update(release_id=lr,version=lv,managed_tree_sha256=T(l),managed_files=len(l))
lm['database']['local']['migration_dag']=[]
lm['qualification']={k:(False if isinstance(v,bool) else 0 if isinstance(v,int) else 'C24_NATIVE_NOT_RUN') for k,v in lm['qualification'].items()}
lm['qa_notes']={'scope':'C24 purchase ordering only; exact HK origin; native acceptance pending','operator_install_allowed':False,'distribution_authorized':False,'production_deployment_authorized':False,'field_install_verified':False}
stamp=(2026,12,13,0,0,0)
web=b.pack(l,stamp);lm['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web))
lz=b.pack({'release-set.json':J(lm),'artifacts/local/web.zip':web},stamp)
origin={'version':old_p['VERSION.txt'].decode().strip(),'managed_tree_sha256':T(b.managed(old_p))}
k='src/Update/emergency-owner-v1.json';o=json.loads(p[k]);assert o['sha256']==H(p['src/Update/EmergencyOwnerCandidate.php']);o['release_version']=pv;p[k]=J(o)
k='resources/release-identity-v1.json';i=json.loads(p[k]);ex=set(i['source']['digest_excludes']);tier='CONTROLLED_OPERATOR_FIELD_ACCEPTANCE_PENDING'
i.update(version=pv,release_set_id=pr,qualification={'tier':tier,'claim_rule':'QA only; exact native gates and separate controlled delivery required.'})
i['baseline']['source_versions']=[origin['version']]
i['source'].update(source_ref=os.environ['GITHUB_SHA'],managed_file_count=len(b.managed(p)),canonical_file_count=len(set(b.managed(p))-ex),canonical_tree_sha256=b.CANON(b.managed(p),ex));p[k]=J(i)
k='resources/build-provenance.json';v=json.loads(p[k]);v.update(version=pv,release_set_id=pr,source_commit=os.environ['GITHUB_SHA'],classification=tier,scope='C24 purchase ordering only; exact KA origin; native acceptance pending',operator_warning='NOT INSTALL; exact native and controlled delivery receipt required.',installation_authorized=False,production_authorized=False,full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,target_host_install_verified=False,qualification_only=False,consolidated_source_sha256=i['source']['canonical_tree_sha256']);p[k]=J(v)
m=b.managed(p);protected={n:v for n,v in p.items() if b.stable(n)}
assert len(protected)==6 and b.CANON(m,ex)==i['source']['canonical_tree_sha256']
cid=json.loads(p.pop('tools/clean-install-identity-v1.json'));cid.update(version=pv,managed_tree_sha256=T(m),files=b.rows(m),protected_files=b.rows(protected))
pm.update(version=pv,target_managed_tree_sha256=T(m),files=b.rows(m),compatibility={'supported_baselines':[origin]},qualification=tier)
pm['provenance']={'build':'C24 purchase ordering only; existing candidate factory','release_qualification':tier,'qualification_qa_run':'EXACT_FINAL_DELIVERY_RECEIPT_REQUIRED','installation_authorized':False,'production_host_qualified':False,'offline_qualified':False,'host_operator_note':v['operator_warning']}
cz=b.pack(p|{'tools/clean-install-identity-v1.json':J(cid)},stamp);uz=b.pack({'manifest.json':J(pm)}|{'payload/'+n:v for n,v in m.items()},stamp)
assert b.managed(b.readzip(cz))=={n[8:]:v for n,v in b.readzip(uz).items() if n.startswith('payload/')}
delta=lambda old,new:sorted(n for n in set(old)|set(new) if old.get(n)!=new.get(n))
ld=delta(old_l,l);pd=delta(old_p,b.readzip(cz))
assert set(ld)=={'VERSION.txt','resources/SHARED_STAFF_UI_MANIFEST.json','public/assets/reports-workspace.js'}
assert set(pd)=={'VERSION.txt','resources/SHARED_STAFF_UI_MANIFEST.json','assets/reports-workspace.js','tools/clean-install-identity-v1.json','src/Update/emergency-owner-v1.json','resources/release-identity-v1.json','resources/build-provenance.json'}
assert all(old_p[n]==p[n] for n in old_p if b.stable(n) or b.recovery(n) or n.startswith('database/migrations/'))
assert len([n for n in l if n.startswith('database/migrations/') and n.endswith('.sql')])==95
for side,version,tree,canonical,base,paths,packages in [
 ('local',lv,T(l),T(l),lo,ld,[('LOCAL-231HL-PURCHASE-QA-NOT-INSTALL.zip',lz,'local-update')]),
 ('public',pv,T(m),i['source']['canonical_tree_sha256'],origin,pd,[('PUBLIC-35KB-PURCHASE-CLEAN-QA-NOT-INSTALL.zip',cz,'public-clean'),('PUBLIC-35KB-PURCHASE-UPDATE-QA-NOT-INSTALL.zip',uz,'public-update')])]:
 out=r/('purchase-'+side);out.mkdir()
 pk=[]
 for name,raw,kind in packages:
  (out/name).write_bytes(raw);pk.append(dict(file=name,sha256=H(raw),kind=kind,component=side,version=version))
 rec=dict(status='EXACT_PURCHASE_CANDIDATE_PENDING_NATIVE',component=side,version=version,source_commit=os.environ['GITHUB_SHA'],target_tree=tree,origin=base,changed_paths=paths,product_changes=changes,packages=pk,production_authorized=False,delivery_authorized=False,native_acceptance='NOT_RUN',notification_changes=False,migrations=95 if side=='local' else 13)
 (out/'source-receipt.json').write_bytes(J(rec))
 contract={'schema':'sokna-candidate-contract-v1','producer':{'run_id':'same_run','artifact':'SCM-OPS-C24-PURCHASE-'+side.upper()+'-EXACT-CANDIDATE'},'component':side,'source_authority':{'approved_checkpoint':'C24 isolated purchase scope; new native acceptance pending','source_sha256':canonical},'packages':pk,'supporting_files':[{'file':'source-receipt.json','sha256':H((out/'source-receipt.json').read_bytes())}],'production_authorized':False}
 (out/'candidate-contract.json').write_bytes(J(contract))
 print('PASS exact purchase-only candidate bytes and unchanged historical SQL',side,pk,flush=True)
