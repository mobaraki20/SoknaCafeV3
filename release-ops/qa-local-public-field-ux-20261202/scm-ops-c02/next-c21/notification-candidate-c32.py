"""C32 exact HM successor, using the existing Local release-set v2.1 composer helpers."""
import pathlib, os, sys, json, subprocess
P=pathlib.Path;r=P(os.environ['RUNNER_TEMP']);here=P(__file__).parent
assert os.environ['GITHUB_ACTIONS']=='true' and os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
sys.path.insert(0,str(here.parent.parent/'public-35jv-private-pair'))
import build_public_qa_pair as b
H,J,T=b.H,b.J,b.TREE
raw=(r/'hm/LOCAL-231HM-NOTIFICATION-QA-NOT-INSTALL.zip').read_bytes()
assert H(raw)=='a5442f8bec5dc02ceadb44fd9cef9b9991346ebe853bcd7ecf6458293b22dfa9'
outer=b.readzip(raw);assert H(outer['artifacts/local/web.zip'])=='5e74bfca513fd06b98b1289e4a249b829157539fae656e286e94d627aa16ae63'
old=b.readzip(outer['artifacts/local/web.zip']);m=json.loads(outer['release-set.json']);origin=m['targets']['local'].copy()
assert T(old)==origin['managed_tree_sha256']=='5219fd62620be6f53406a426aa00c39e45e4e71a79dba8500f609caeb121dda5'
assert len(old)==637 and set(json.loads(old['resources/local-managed-files-v1.json'])['files'])==set(old)
path='src/Domain/Notifications/NotificationService.php';before='10fa0998cfb746bd75ddc19094d9410025fa1a3577d092c95a5708541ef544e2';after='4c422522b90a82fb4c9d8bc3a5f6736fa28912c7e5b553fe4ee1b20fb8b70353'
assert H(old[path])==before
patch=(here/'next-HM-C32.patch').read_bytes();assert H(patch)=='5dee2a00fa1a91f2bb0e2542869ecd22aeb0bb30f331ecdb8fe9039c4833ab8c'
work=r/'hn-source';(work/path).parent.mkdir(parents=True);(work/path).write_bytes(old[path])
subprocess.run(['patch','--batch','--fuzz=0','-p1','-d',str(work)],input=patch,check=True)
d=dict(old);d[path]=(work/path).read_bytes();assert H(d[path])==after
subprocess.run(['php','-l',str(work/path)],check=True)
# Exact product bootstrap omitted the shipped bridge parser. Load it in every real entrypoint.
boot='bootstrap.php';boot_before='740e7c03afcba3b15933bb0849199dd5fa731d177d51b1954614eb67791f1804';boot_after='fcadc63fd35efde5d7ad072a4132626759bd2df83d3cc20377dea00089c35b5f'
assert H(old[boot])==boot_before and H(old['src/Domain/Notifications/PushBridgeResult.php'])=='478e357884d5d843d4b17042a9f9866ddfe42c75097d91e1358a0e8962155940'
anchor=b"require_once __DIR__ . '/src/Domain/Notifications/NotificationService.php';"
assert old[boot].count(anchor)==1
d[boot]=old[boot].replace(anchor,b"require_once __DIR__ . '/src/Domain/Notifications/PushBridgeResult.php';\n"+anchor)
assert H(d[boot])==boot_after
(work/boot).write_bytes(d[boot]);subprocess.run(['php','-l',str(work/boot)],check=True)
sql=lambda x:{P(n).stem:H(v) for n,v in sorted(x.items()) if n.startswith('database/migrations/') and n.endswith('.sql')}
fp=lambda x:'migration-ledger-sha256-v1:'+H(''.join(n+'\0'+h+'\n' for n,h in sorted(sql(x).items())).encode())
assert sql(old)==sql(d) and len(sql(d))==97 and fp(d)==origin['schema_fingerprint']
version='3.0.0-g6.2-workspace.231hn2-scm-ops-c32-notification-fence-qa-20261214';rid='sokna-local-231hn2-scm-ops-c32-notification-fence-qa-20261214'
d['VERSION.txt']=(version+'\n').encode();shared=json.loads(d['resources/SHARED_STAFF_UI_MANIFEST.json']);shared['local_version']=version;d['resources/SHARED_STAFF_UI_MANIFEST.json']=J(shared)
delta=sorted(n for n in d if old[n]!=d[n]);assert set(delta)=={path,boot,'VERSION.txt','resources/SHARED_STAFF_UI_MANIFEST.json'}
m['supported_baselines']=[{'local':origin}];m.update(release_set_id=rid,sequence=m['sequence']+1,status='QA_ONLY_NOT_INSTALL',for_install=False,production_pass=False,signature=None)
m['targets']['local'].update(release_id=rid,version=version,managed_tree_sha256=T(d),managed_files=len(d));m['database']['local']['migration_dag']=[]
m['qualification']={k:(False if isinstance(v,bool) else 0 if isinstance(v,int) else 'C32_NATIVE_NOT_RUN') for k,v in m['qualification'].items()}
m['qa_notes']={'scope':'C32 HM successor notification claim fence; exact HM baseline only; native acceptance pending','operator_install_allowed':False,'distribution_authorized':False,'production_deployment_authorized':False,'field_install_verified':False}
stamp=(2026,12,14,0,0,0);web=b.pack(d,stamp);m['artifacts']['local-web'].update(sha256=H(web),size_bytes=len(web));z=b.pack({'release-set.json':J(m),'artifacts/local/web.zip':web},stamp)
out=r/'notification-fence-candidate';out.mkdir();name='LOCAL-231HN2-NOTIFICATION-FENCE-QA-NOT-INSTALL.zip';(out/name).write_bytes(z)
rec=dict(status='EXACT_HM_SUCCESSOR_PENDING_NATIVE',source_commit=os.environ['GITHUB_SHA'],origin=origin,target=m['targets']['local'],changed_paths=delta,product_changes=[{'path':path,'before_sha256':before,'after_sha256':after},{'path':boot,'before_sha256':boot_before,'after_sha256':boot_after}],source_archive_sha256=H(raw),patch_sha256=H(patch),package=name,sha256=H(z),web_sha256=H(web),historical_migrations_unchanged=True,purchase_bytes_unchanged=True,production_authorized=False,delivery_authorized=False,old_sender_quiescence='NOT_RUN',real_web_push='NOT_RUN')
(out/'source-receipt.json').write_bytes(J(rec));print(json.dumps(rec,ensure_ascii=False),flush=True)
# Run regressions against the exact built Web bytes, not a second source composition.
assert b.readzip(z)['artifacts/local/web.zip']==web
qa=r/'next-c21'/'HN';qa.mkdir()
for n,v in b.readzip(web).items():
 p=qa/n;assert p.is_relative_to(qa) and '..' not in P(n).parts;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
