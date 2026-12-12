"""Existing HH controlled owner delivery policy, scoped to exact reviewed HJ.
No operational host mutation or formal GitHub release. The original C03 QA ZIP
and all product bytes remain unchanged."""
import hashlib,io,inspect,json,pathlib,sys,zipfile
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
sys.path.insert(0,str(P('release-ops/qa-local-public-field-ux-20261202/native-qa-plan')))
import controlled_panel_evidence as policy
qa=P('qa/LOCAL-231HJ-SCM-OPS-C03-QA-NOT-INSTALL.zip')
baseline=P('baseline/LOCAL-231HH-N08-CONTROLLED-UNIVERSAL-INSTALLABLE.zip')
Q='9da92a414b104ece3c14830c21c325d86c5ecc50064deef315556f68bde4a498'
B='c82eb662b05ec096b6151fdc4e116927aa20eb7a417df514ea57b080acd18e4b'
W='5c4855a850ff5f143b51d71f088e358837ed73930562d5806f5a165d87bad4c4'
T='0f5c54ea77b9e3ccb648a8acddfa75916691419fa3fda128b6972e8202e06614'
BT='538140946bf88eef3cca9450941866890550013b05b18858545c77d98edc9af6'
L='92f31be76afe7cb4af9dbf4d8b6ac8ff51f940bc8b0a47eaacf80595624a0060'
assert H(qa.read_bytes())==Q and H(baseline.read_bytes())==B
m,w=policy.manifest(qa.read_bytes());old,ow=policy.manifest(baseline.read_bytes());a,b=policy.zmap(ow),policy.zmap(w)
assert H(w)==W and policy.tree(a)==BT and policy.tree(b)==T
assert m['status']=='QA_SCM_OPS_C03_NOT_RELEASED' and not m['for_install'] and not m['production_pass'] and m['signature'] is None
assert m['supported_baselines']==[{'local':old['targets']['local']}]
assert m['requirements']=={'maintenance_supervisor_min':'0.3.31','update_engine_min':'0.3.31'}
for k in ('requirements','database','recovery','pre_update_backup_policy','install_plan','dependency_graph','mutation_policy','compatibility'):
 assert old[k]==m[k],k
assert {n:v for n,v in a.items() if n.startswith('database/migrations/')}=={n:v for n,v in b.items() if n.startswith('database/migrations/')}
rows=json.loads(P('release-ops/qa-local-public-field-ux-20261202/scm-ops-c02/source-manifest.json').read_text(encoding='utf-8'))['files']
rows=[r for r in rows if r['group']=='hh'];assert len(rows)==14
for r in rows:
 n=r['path'];assert (H(a[n]) if n in a else None)==r['baseline_sha256'] and H(b[n])==r['target_sha256'],n
assert {n for n in a.keys()|b.keys() if a.get(n)!=b.get(n)}=={r['path'] for r in rows}|{'VERSION.txt','resources/SHARED_STAFF_UI_MANIFEST.json','resources/local-managed-files-v1.json','src/Runtime/RuntimeTriggerService.php'}
assert H(b['src/Runtime/RuntimeTriggerService.php'])=='404971503c6dbebf88e8ba0425c52f41f0f1bb39a8c3db0020b0bde428891358'
pins={'w22':'ff7494bfa8f8c4f2dcb8b9f83f7e0436f696985efb0a6350c75c266923f594ad','w25':'d6834b8c9dcf8fe9cf21eac6d336e15b1d23cbea16bc1abc85b2628ba5e0079f'}
for folder,pin in pins.items():
 p=P(folder);raw=(p/'matrix-receipt.json').read_bytes();assert H(raw)==pin
 x=json.loads(raw)
 assert x['status']=='PASS' and x['phase']=='COMMITTED' and x['origin']=='HH' and x['fault']=='none' and x['migrations']==94
 assert x['candidate_sha256']==L and x['target_tree_sha256']==T and x['origin_tree_sha256']==BT
 assert all(x[k] for k in ('disposable_only','independent_restore','financial_rows_unchanged','media_witness_unchanged','restored_account_rows_unchanged','actual_panel_activation_tested','package_admission_tested'))
 assert not x['component_bridge_only'] and not x['distribution_authorized']
 raw=(p/'controlled-envelope-receipt.json').read_bytes();assert H(raw)=='d228ae0f2dcb4c3f6c3f71ed9fae88b01f6e0c7197c907072bb138e331bbb36a'
 e=json.loads(raw)
 assert e['controlled_sha256']==L and e['original_qa_sha256']==Q and e['source_tree']==T and e['web_sha256']==W and e['original_quarantine_unchanged'] and not e['production_authorized'] and not e['distribution_authorized']
# Recover byte-identical tested envelope, using the existing controlled factory
# function and exactly the same provenance record as both positive jobs.
e0={k:v for k,v in e.items() if k not in ('controlled_sha256','original_quarantine_unchanged','actual_panel_activation_tested')}
policy.QA=Q;policy.PARENT=B;policy.WEB=W;policy.CORE=e['maintenance_source']
factory=inspect.getsource(policy.controlled_bytes)
assert factory.count('six component receipts')==1
exec(compile(factory.replace('six component receipts','three C04 exact component receipts'),'existing_controlled_ci_policy','exec'),policy.__dict__)
lab=policy.controlled_bytes(m,w,old,H(policy.J(e0)));assert H(lab)==L,'EXACT_TESTED_LAB_OUTER_REPRODUCTION'
x,web=policy.manifest(lab);assert web==w
# The owner requested controlled installable delivery in C04 after review.
# Inherit the actual tested engine-facing envelope. Only distribution
# provenance changes; there is no new Web build or new engine authorization.
import copy
out=copy.deepcopy(x)
out['qa_notes'].update(controlled_candidate_ci_only=False,operator_install_allowed=True,
 distribution_authorized=True,distribution_scope='OWNER_CONTROLLED_EXACT_HH_N08_INSTALLATIONS_ONLY',
 source_approval_pending=False,
 source_approval_basis='C03 independently reviewed scoped changes; C04 exact source-byte reconciliation 14 C02 files + C03 Runtime + release metadata, unchanged 94 migrations; real native component and both positive panel cases; bounded source delivery only',
 field_install_verified=False,cafe_production_approved=False,production_deployment_authorized=False,
 installation='CONTROLLED OWNER ONLY; exact HH N08 baseline, Maintenance Supervisor and Update Engine >=0.3.31, fresh verified backup and target preflight. No live deployment authorization.',
 scope='ANY_QUALIFIED_EXACT_HH_N08_INSTALLATION',
 qualification_scope='Exact HJ Web and engine-facing envelope passed disposable Windows 2022 and 2025 actual Preflight/Stage/Activate/Readback/restore; final delivery provenance only; field host not tested.',
 lab_native_run_id=48903168688,lab_original_fixture_sha256=L,
 owner_requested_controlled_operator_release_on='2026-12-12')
assert {k:v for k,v in out.items() if k!='qa_notes'}=={k:v for k,v in x.items() if k!='qa_notes'}
p=P('delivery');p.mkdir(exist_ok=False)
buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
 for n,v in sorted({'release-set.json':policy.J(out),'artifacts/local/web.zip':web}.items()):
  i=zipfile.ZipInfo(n,(2026,12,12,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,v)
raw=buf.getvalue();actual,aw=policy.manifest(raw)
assert actual==out and aw==w and H(qa.read_bytes())==Q
assert actual['qa_notes']['operator_install_allowed'] and not actual['qa_notes']['production_deployment_authorized'] and not actual['qa_notes']['field_install_verified']
f=p/'LOCAL-231HJ-CONTROLLED-HH-N08-UPDATE.zip';f.write_bytes(raw)
receipt={'format':'sokna-controlled-hj-owner-delivery-v1','sha256':H(raw),'web_sha256':W,'target_tree':T,'origin_tree':BT,'original_qa_sha256':Q,'lab_original_fixture_sha256':L,'native_lab_run_id':48903168688,'windows_2022':'PASS','windows_2025':'PASS','native_component_run':48900812272,'source_review':'EXACT_SCOPE_PASS','engine_facing_fields_identical_to_tested_lab':True,'scope':'exact HH N08, Maintenance >=0.3.31, verified backup and positive preflight','controlled_owner_install':True,'field_host_verified':False,'cafe_production_authorized':False,'formal_public_release':False}
(p/'HJ-CONTROLLED-RECEIPT.json').write_bytes(policy.J(receipt))
print('PASS controlled exact-source owner delivery; SHA',H(raw))
