"""Exact notification-only candidate from the accepted HL Web identity.
Existing Local release-set v2.1 packaging; no release or install authorization.
"""
import pathlib,os,sys,json,hashlib,subprocess
P=pathlib.Path;r=P(os.environ['RUNNER_TEMP']);here=P(__file__).parent
assert os.environ['GITHUB_ACTIONS']=='true' and os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
sys.path.insert(0,str(here.parent.parent/'public-35jv-private-pair'))
import build_public_qa_pair as b
H,J,T=b.H,b.J,b.TREE
src=r/'hl/LOCAL-231HL-PURCHASE-QA-NOT-INSTALL.zip';raw=src.read_bytes()
assert H(raw)=='ae83d160bdd546a7a94f9e61f39546248fc70cfea137b4a7a3b33bd6e8270792'
outer=b.readzip(raw);old=b.readzip(outer['artifacts/local/web.zip']);m=json.loads(outer['release-set.json']);origin=m['targets']['local'].copy()
assert T(old)==origin['managed_tree_sha256']=='0d212fb73e28c40cb1279fc72443a0b84da504bb9f473c72ed1c6523f9056640'
assert len(old)==635 and set(json.loads(old['resources/local-managed-files-v1.json'])['files'])==set(old)
rows=[x for x in json.loads((here/'next-source-manifest.json').read_text()) if x['component']=='HK' and x['path']!='public/assets/reports-workspace.js']
assert len(rows)==3
work=r/'hm-source';work.mkdir()
patch=(here/'next-HK.patch').read_text()
chunks=['--- a/'+v for v in patch.split('--- a/')[1:]]
selected=[]
for row in rows:
 path=row['path'];before=row['before_sha256'];assert (H(old[path]) if path in old else None)==before
 if path in old:
  (work/path).parent.mkdir(parents=True,exist_ok=True);(work/path).write_bytes(old[path])
 # The append-only migration is a /dev/null addition, not an ordinary diff.
 match=[v for v in chunks if v.startswith('--- a/'+path+'\n')]
 if not match:
  start=patch.find('--- /dev/null\n+++ b/'+path+'\n');assert start>=0
  end=patch.find('\n--- ',start+1);match=[patch[start:] if end<0 else patch[start:end+1]]
 assert len(match)==1
 selected.append(match[0].split('\n--- /dev/null\n',1)[0].rstrip('\n')+'\n')
subprocess.run(['patch','--batch','--fuzz=0','-p1','-d',str(work)],input=''.join(selected).encode(),check=True)
d=dict(old);changes=[]
for row in rows:
 path=row['path'];v=(work/path).read_bytes();assert H(v)==row['after_sha256'];d[path]=v;changes.append(row)
 if path.endswith('.php'):subprocess.run(['php','-l',str(work/path)],check=True)
k='database/migrations/0097_notification_legacy_registration_generation.sql'
v=(here/P(k).name).read_bytes();assert H(v)=='a4f1881913173aefe72cdee2d18cb8515c89b6351016440555d6d32be71a973a' and k not in old
d[k]=v;changes.append({'path':k,'before_sha256':None,'after_sha256':H(v)})
sql=lambda x:{P(n).stem:H(v) for n,v in sorted(x.items()) if n.startswith('database/migrations/') and n.endswith('.sql')}
fp=lambda x:'migration-ledger-sha256-v1:'+H(''.join(n+'\0'+h+'\n' for n,h in sorted(sql(x).items())).encode())
assert fp(old)==origin['schema_fingerprint'] and len(sql(old))==95 and len(sql(d))==97 and all(sql(d)[n]==v for n,v in sql(old).items())
added=list(sorted(set(sql(d))-set(sql(old))))
assert added==['0096_notification_endpoint_generation','0097_notification_legacy_registration_generation']
version='3.0.0-g6.2-workspace.231hm-scm-ops-c27-notification-qa-20261213';rid='sokna-local-231hm-scm-ops-c27-notification-qa-20261213'
d['VERSION.txt']=(version+'\n').encode()
shared=json.loads(d['resources/SHARED_STAFF_UI_MANIFEST.json']);shared['local_version']=version
d['resources/SHARED_STAFF_UI_MANIFEST.json']=J(shared)
catalog=json.loads(d['resources/local-managed-files-v1.json']);catalog['files']=sorted(d)
d['resources/local-managed-files-v1.json']=J(catalog)
delta=sorted(n for n in set(old)|set(d) if old.get(n)!=d.get(n))
assert set(delta)=={x['path'] for x in changes}|{'VERSION.txt','resources/SHARED_STAFF_UI_MANIFEST.json','resources/local-managed-files-v1.json'}
assert d['public/assets/reports-workspace.js']==old['public/assets/reports-workspace.js']
m['supported_baselines']=[{'local':origin}]
m.update(release_set_id=rid,sequence=m['sequence']+1,status='QA_ONLY_NOT_INSTALL',for_install=False,production_pass=False,signature=None)
m['targets']['local'].update(release_id=rid,version=version,managed_tree_sha256=T(d),managed_files=len(d),migration_head=added[-1],schema_fingerprint=fp(d))
m['database']['local']['migration_dag']=[{'id':n,'sha256':sql(d)[n],'depends_on':[p]} for n,p in zip(added,[origin['migration_head'],added[0]])]
m['qualification']={k:(False if isinstance(v,bool) else 0 if isinstance(v,int) else 'C27_NATIVE_NOT_RUN') for k,v in m['qualification'].items()}
m['qa_notes']={'scope':'C27 Local notification-only QA; exact HL origin; native acceptance pending','operator_install_allowed':False,'distribution_authorized':False,'production_deployment_authorized':False,'field_install_verified':False}
stamp=(2026,12,13,0,0,0);web=b.pack(d,stamp);m['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web))
z=b.pack({'release-set.json':J(m),'artifacts/local/web.zip':web},stamp)
out=r/'notification-candidate';out.mkdir();name='LOCAL-231HM-NOTIFICATION-QA-NOT-INSTALL.zip';(out/name).write_bytes(z)
rec=dict(status='EXACT_NOTIFICATION_CANDIDATE_PENDING_NATIVE',source_commit=os.environ['GITHUB_SHA'],origin=origin,target=m['targets']['local'],changed_paths=delta,product_changes=changes,source_archive_sha256=H(raw),package=name,sha256=H(z),web_sha256=H(web),historical_migrations_unchanged=True,purchase_bytes_unchanged=True,production_authorized=False,delivery_authorized=False,old_sender_quiescence='NOT_RUN',real_push='NOT_RUN')
(out/'source-receipt.json').write_bytes(J(rec))
print(json.dumps(rec,ensure_ascii=False),flush=True)
