"""C46: exact short HN3 Web; HH N08 direct-origin envelope for STATIC QA only.
Do not infer Native/registered-source qualification or permit package installation."""
import os,pathlib,sys,json,zipfile,copy
P=pathlib.Path;r=P(os.environ['RUNNER_TEMP']).resolve();here=P(__file__).resolve().parent
assert os.environ['GITHUB_ACTIONS']=='true' and os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
sys.path.insert(0,str(here.parent.parent/'public-35jv-private-pair'))
sys.path.insert(0,str(P('release-ops').resolve()))
import build_public_qa_pair as b
from audit import audit
H,J,T=b.H,b.J,b.TREE
def exact(folder,name,sha):
 paths=list((r/folder).rglob(name));assert len(paths)==1
 raw=paths[0].read_bytes();assert H(raw)==sha and zipfile.ZipFile(paths[0]).testzip() is None
 outer=b.readzip(raw);m=json.loads(outer['release-set.json']);web=outer['artifacts/local/web.zip']
 assert set(outer)=={'release-set.json','artifacts/local/web.zip'} and H(web)==m['artifacts']['local-web']['sha256']
 d=b.readzip(web);assert T(d)==m['targets']['local']['managed_tree_sha256']
 return m,web,d
hhsha='c82eb662b05ec096b6151fdc4e116927aa20eb7a417df514ea57b080acd18e4b';hnsha='67214a7f8042640a04f557ded2618e70763b3380998fa9adba94d8d95db2083c'
hh,_,old=exact('hh','LOCAL-231HH-N08-CONTROLLED-UNIVERSAL-INSTALLABLE.zip',hhsha)
hn,web,d=exact('hn3-short','LOCAL-231HN3-C44-SHORT-IDENTITY-QA-NOT-INSTALL.zip',hnsha)
assert H(web)=='b81af521fb8010fce3f3ff4c34a6946c375f02c9c5c401250bb15b4928827bfd' and len(d)==637
assert hn['status']=='QA_ONLY_NOT_INSTALL' and not hn['for_install'] and not hn['production_pass'] and hn['signature'] is None
assert hn['requirements']=={'maintenance_supervisor_min':'0.3.31','update_engine_min':'0.3.31'}
origin=hh['targets']['local'];target=hn['targets']['local']
assert origin['managed_tree_sha256']=='538140946bf88eef3cca9450941866890550013b05b18858545c77d98edc9af6' and target['managed_tree_sha256']=='c1c84398f29469f84f45f0a81f74965b687ae1953b4067b79da854b56728f00e'
assert target['version']==d['VERSION.txt'].decode().strip() and len(target['version'])<=64
proofraw=(r/'c45-proof/direct-origin-receipt.json').read_bytes();assert H(proofraw)=='062093665b4ee8865500a3ea119adf286c26458f0e71cc33501c786da44e7381'
p=json.loads(proofraw);assert p['status']=='PASS_DIRECT_HH_N08_SHORT_HN3_SOURCE_MIGRATION_SCOPE' and p['hh_sha256']==hhsha and p['hn3_sha256']==hnsha and not p['direct_install_authorized'] and p['native_activation']=='NOT_RUN'
assert p['source_commit']=='69111623b8f6e642861f4b3cbaa2d61e56fc09d6' and all(p['checks'].values()) and all(p['db_receipt']['checks'].values()) and len(p['checks'])+len(p['db_receipt']['checks'])==28
sql=lambda x:{P(n).stem:H(v) for n,v in x.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
a,z=sql(old),sql(d);extra=sorted(set(z)-set(a));assert len(a)==94 and len(z)==97 and all(z[k]==v for k,v in a.items())
assert extra==['0095_accommodation_itemized_transfers','0096_notification_endpoint_generation','0097_notification_legacy_registration_generation']
for ident,cat in [(origin,a),(target,z)]:
 assert ident['schema_fingerprint']=='migration-ledger-sha256-v1:'+H(''.join(n+'\0'+v+'\n' for n,v in sorted(cat.items())).encode())
# Carry the original policies and target exactly. Only the exact origin and
# migration DAG change. No sequence increase or install/qualification flag changes.
m=copy.deepcopy(hn);dag=[dict(id=n,depends_on=[pred],sha256=z[n]) for pred,n in zip([origin['migration_head']]+extra,extra)]
assert dag[1:]==hn['database']['local']['migration_dag']
m['supported_baselines']=[{'local':origin}]
m['database']['local']['migration_dag']=dag
m['qa_notes']['scope']='C46 HH N08 exact direct-origin envelope; C45 DB migration scope only; all native acceptance pending'
assert {k for k in m if m[k]!=hn[k]}=={'supported_baselines','database','qa_notes'}
assert m['qualification']==hn['qualification'] and m['pre_update_backup_policy']==hn['pre_update_backup_policy'] and m['recovery']==hn['recovery']
raw=b.pack({'release-set.json':J(m),'artifacts/local/web.zip':web},(2026,12,15,0,0,0))
out=r/'hn3-hh-direct';out.mkdir();name='LOCAL-231HN3-DIRECT-HH-N08-QA-NOT-INSTALL.zip';q=out/name;q.write_bytes(raw)
assert b.readzip(raw)['artifacts/local/web.zip']==web
checked=audit(q,expected_kind='local-update',expected_sha=H(raw));assert checked['static']=='PASS' and checked['release_authorized'] is False,checked
rec=dict(status='EXACT_HH_N08_DIRECT_SHORT_HN3_STATIC_QA_ONLY',source_commit=os.environ['GITHUB_SHA'],origin=origin,target=target,original_hn3_sha256=hnsha,hh_sha256=hhsha,sha256=H(raw),web_sha256=H(web),all_637_web_files_unchanged=True,all_97_migrations_unchanged=True,migration_dag=dag,c45_migration_receipt_sha256=H(proofraw),production_authorized=False,delivery_authorized=False,native_panel='NOT_RUN',registered_source_qualification='NOT_CLAIMED')
(out/'source-receipt.json').write_bytes(J(rec));(out/'c45-direct-origin-receipt.json').write_bytes(proofraw)
contract=dict(schema='sokna-candidate-contract-v1',producer=dict(run_id='same_run',artifact='SCM-OPS-C46-HN3-DIRECT-HH-STATIC-QA'),component='local',source_authority=dict(approved_checkpoint='C44 exact short HN3 plus C45 accepted direct HH migration scope; static only, no Native qualification',source_sha256=T(d)),packages=[dict(file=name,sha256=H(raw),kind='local-update',component='local',version=target['version'])],supporting_files=[dict(file=n,sha256=H((out/n).read_bytes())) for n in ('source-receipt.json','c45-direct-origin-receipt.json')],production_authorized=False)
(out/'candidate-contract.json').write_bytes(J(contract));print('PASS exact direct HH envelope static only',H(raw))
