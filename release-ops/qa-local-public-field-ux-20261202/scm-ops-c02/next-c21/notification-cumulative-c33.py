"""C33: reuse accepted exact HN2 Web, qualify direct HL baseline; QA only."""
import pathlib,os,sys,json,hashlib
P=pathlib.Path;r=P(os.environ['RUNNER_TEMP']);here=P(__file__).parent
assert os.environ['GITHUB_ACTIONS']=='true' and os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
sys.path.insert(0,str(here.parent.parent/'public-35jv-private-pair'))
import build_public_qa_pair as b
H,J,T=b.H,b.J,b.TREE
def load(path,digest,webdigest):
    raw=path.read_bytes();assert H(raw)==digest
    outer=b.readzip(raw);web=outer['artifacts/local/web.zip'];assert H(web)==webdigest
    m=json.loads(outer['release-set.json']);d=b.readzip(web)
    assert T(d)==m['targets']['local']['managed_tree_sha256']
    assert set(d)==set(json.loads(d['resources/local-managed-files-v1.json'])['files'])
    assert not m['for_install'] and not m['production_pass']
    return m,web,d
hl,_,old=load(r/'hl/LOCAL-231HL-PURCHASE-QA-NOT-INSTALL.zip','ae83d160bdd546a7a94f9e61f39546248fc70cfea137b4a7a3b33bd6e8270792','e3b2ae86171a9174e9fc51d4159902d60dd514e2337571002257f6f51c95b20d')
hn,web,new=load(r/'hn2/LOCAL-231HN2-NOTIFICATION-FENCE-QA-NOT-INSTALL.zip','78af675c7f5fdbea6090af3b958497c9674041e46480c238cca043d375110a38','cc475f52e495dbe5275b7015f6c8d45139c939ddfad24e0bf0bdc69538496dfb')
origin=hl['targets']['local'];target=hn['targets']['local']
assert origin['managed_tree_sha256']=='0d212fb73e28c40cb1279fc72443a0b84da504bb9f473c72ed1c6523f9056640'
assert target['managed_tree_sha256']=='7ac94fe1b7320bdb56c6b08cf3e6329575f6f80118274c3c1276aa48a4526a53'
assert len(old)==635 and len(new)==637 and set(old)<=set(new)
changed=sorted(n for n in set(old)|set(new) if old.get(n)!=new.get(n))
assert set(changed)=={'VERSION.txt','bootstrap.php','database/migrations/0096_notification_endpoint_generation.sql','database/migrations/0097_notification_legacy_registration_generation.sql','resources/SHARED_STAFF_UI_MANIFEST.json','resources/local-managed-files-v1.json','src/Domain/LanStaff/LanStaffGatewayService.php','src/Domain/Notifications/NotificationService.php'}
sql=lambda d:{P(n).stem:H(v) for n,v in d.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
def fp(d):return 'migration-ledger-sha256-v1:'+H(''.join(n+'\0'+h+'\n' for n,h in sorted(sql(d).items())).encode())
a,c=sql(old),sql(new)
assert len(a)==95 and len(c)==97 and all(c[n]==v for n,v in a.items())
assert fp(old)==origin['schema_fingerprint'] and fp(new)==target['schema_fingerprint']
added=sorted(set(c)-set(a));assert added==['0096_notification_endpoint_generation','0097_notification_legacy_registration_generation']
assert hn['sequence']>hl['sequence'] and hn['requirements']==hl['requirements']
# No HM intermediate installation. Same HN2 target identity and exact Web bytes.
hn['supported_baselines']=[{'local':origin}]
hn['database']['local']['migration_dag']=[{'id':n,'sha256':c[n],'depends_on':[p]} for n,p in zip(added,[origin['migration_head'],added[0]])]
hn['qa_notes']['scope']='C33 cumulative direct HL to exact HN2 Web; native panel and real push pending'
assert hn['status']=='QA_ONLY_NOT_INSTALL' and not hn['for_install'] and not hn['production_pass'] and hn['signature'] is None
outer=b.pack({'release-set.json':J(hn),'artifacts/local/web.zip':web},(2026,12,14,0,0,0))
assert b.readzip(outer)['artifacts/local/web.zip']==web
out=r/'notification-c33-cumulative';out.mkdir()
name='LOCAL-231HN2-CUMULATIVE-HL-QA-NOT-INSTALL.zip';(out/name).write_bytes(outer)
receipt=dict(status='EXACT_DIRECT_HL_HN2_CUMULATIVE_QA',source_commit=os.environ['GITHUB_SHA'],origin=origin,target=target,package=name,sha256=H(outer),web_sha256=H(web),historical_migrations_unchanged=True,changed_paths=changed,migration_dag=hn['database']['local']['migration_dag'],native_panel='NOT_RUN',old_sender_quiescence='NOT_RUN',real_web_push='NOT_RUN',production_authorized=False,delivery_authorized=False)
(out/'source-receipt.json').write_bytes(J(receipt))
for data,dest in [(old,r/'next-c21/base/HK'),(new,r/'next-c21/HK')]:
    for n,v in data.items():
        p=dest/n;assert p.is_relative_to(dest) and '..' not in P(n).parts;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
print(json.dumps(receipt),flush=True)
