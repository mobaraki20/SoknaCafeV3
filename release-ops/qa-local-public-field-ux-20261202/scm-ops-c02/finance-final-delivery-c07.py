"""C07 controlled issuance from already-tested exact package bytes.
Reuses existing C04 Local envelope and C05 Public immutable delivery pattern.
No live install, release publication, engine policy modification or requalification.
"""
import copy, hashlib, inspect, io, json, os, pathlib, re, subprocess, sys, zipfile
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda x:(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_ENVIRONMENT')=='github-hosted'
r=P(os.environ['RUNNER_TEMP'])/'c07-delivery'
policy_path=P('release-ops/qa-local-public-field-ux-20261202/native-qa-plan/controlled_panel_evidence.py')
assert subprocess.check_output(['git','hash-object',str(policy_path)],text=True).strip()=='efc2921aaa1b704294ed69dc525dd2a2f0fe7d7d'
sys.path.insert(0,str(policy_path.parent.resolve()))
import controlled_panel_evidence as policy
def pin(folder,name,digest):
    p=r/folder/name
    raw=p.read_bytes()
    assert H(raw)==digest,(folder,name,'SHA_MISMATCH')
    return raw
def rec(folder,name,digest):
    return json.loads(pin(folder,name,digest))
def delta(a,b):
    return [{'path':n,'old_sha256':H(a[n]) if n in a else None,'new_sha256':H(b[n]) if n in b else None} for n in sorted(set(a)|set(b)) if a.get(n)!=b.get(n)]
# Source approval is restricted to the exact independently reviewed C07 scope;
# prove actual predecessor and candidate bytes, without modifying old decisions.
Q='62dcfce9f79080acfb9fafe4906c211e42fbd38c1f86f477cacf3d89eb699c3b'
B='d61aa714801a16e2fe2f92a87b64fde8ff58c4efcd37a82708771dce0bb8da99'
W='5947b363f1973c51cfe81c8624ed71e5d2d356ceb9c52f7c341c0808eb3d3c55'
T='3c6d41a280d8a6cd6a040f4adf49bdfbe047d04ad7ccaaca883346b221981176'
BT='0f5c54ea77b9e3ccb648a8acddfa75916691419fa3fda128b6972e8202e06614'
L='d150ad9bf0e33000bc5c1183ef14e1428bd7be66dc728922cb0e06d9113aacec'
qraw=pin('hk','LOCAL-231HK-C07-UPDATE-QA-NOT-INSTALL.zip',Q)
braw=pin('hj','LOCAL-231HJ-CONTROLLED-HH-N08-UPDATE.zip',B)
m,w=policy.manifest(qraw);old,ow=policy.manifest(braw);a,b=policy.zmap(ow),policy.zmap(w)
src=rec('hk','source-receipt.json','af0325ef2f27020ca7d75e8680043b3b3d718f6ccd34ba504932cd761a50e346')
assert src['source_commit']=='8e4d01955bca16eee9aaa923ef05d6caa553d89d' and src['source_delta']==delta(a,b) and len(src['source_delta'])==28
assert H(w)==W==src['web_sha256'] and policy.tree(a)==BT and policy.tree(b)==T==src['target_tree']
assert m['status']=='QA_ONLY_NOT_INSTALL' and not m['for_install'] and not m['production_pass'] and m['signature'] is None
assert m['supported_baselines']==[{'local':old['targets']['local']}]
assert m['requirements']=={'maintenance_supervisor_min':'0.3.31','update_engine_min':'0.3.31'}
for k in ('requirements','recovery','pre_update_backup_policy','install_plan','dependency_graph','mutation_policy','compatibility'):
    assert old[k]==m[k],k
sql=lambda d:{n:v for n,v in d.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
assert len(sql(a))==94 and len(sql(b))==95 and all(sql(b)[n]==v for n,v in sql(a).items())
assert m['database']['local']['migration_dag']==[{'depends_on':['0094_item_sale_discount'],'id':'0095_accommodation_itemized_transfers','sha256':'4c1c02fdfc5aed06bc1f9b97fe1a6c9e14c31dc2328a88aa8b5b0b77990f8b05'}]
component={'none':'6192993dd8c35af502db15c683218e842ccf45b3c616679acebb6ce4e606b725','APACHE_STOPPED':'a02f6086463338642f9345b184499606956bc6b5ea084457c9b47e0881c0d13c','DATABASE_FORWARD_INTENT':'656d6cf1932b92699524ae1b797ccba7fd37f1ecd037cd731fb3ee760cfd1ab3','POINTER_SWITCHED':'6c8db13ab43da367e7e1ff8a24ff48d790788f74611d596c9faad22ec4ca8512'}
for fault,digest in component.items():
    x=rec('component/'+fault,'matrix-receipt.json',digest)
    assert x['status']=='PASS' and x['fault']==fault and x['origin']=='HJ' and x['candidate_sha256']==Q and x['target_tree_sha256']==T and x['origin_tree_sha256']==BT
    assert x['migrations']==(94 if fault=='APACHE_STOPPED' else 95) and x['phase']==('RECOVERED_TO_PREVIOUS_SLOT' if fault=='APACHE_STOPPED' else 'COMMITTED')
    assert all(x[k] for k in ('disposable_only','independent_restore','financial_rows_unchanged','media_witness_unchanged','restored_account_rows_unchanged','component_bridge_only','quarantine_stage_rejected')) and not x['distribution_authorized']
panel={'windows-2022':'377f3c908f69198988c4e85180ae2525539759d157d12d68aab1eb41eae93950','windows-2025':'33d4c1020c8f003d528c68898cdc9cc03269960705d760c2d015db518eb73cc1'}
for osname,digest in panel.items():
    x=rec('panel/'+osname,'matrix-receipt.json',digest)
    assert x['status']=='PASS' and x['phase']=='COMMITTED' and x['origin']=='HJ' and x['fault']=='none' and x['migrations']==95
    assert x['candidate_sha256']==L and x['target_tree_sha256']==T and x['origin_tree_sha256']==BT
    assert all(x[k] for k in ('disposable_only','independent_restore','financial_rows_unchanged','media_witness_unchanged','restored_account_rows_unchanged','actual_panel_activation_tested','package_admission_tested'))
    assert not x['component_bridge_only'] and not x['distribution_authorized']
    e=rec('panel/'+osname,'controlled-envelope-receipt.json','70fa442dfe3815de7410c7d93ff46b826691fa239408b8107670604b14a7ddf9')
    assert e['controlled_sha256']==L and e['original_qa_sha256']==Q and e['source_tree']==T and e['web_sha256']==W and e['component_receipts']==component and e['original_quarantine_unchanged'] and not e['production_authorized'] and not e['distribution_authorized']
# Verify both exact mixed UI receipts and actual dropped-ACK/replay record.
mixed={'local':'0e63900349d2bcecddefb5cb2f68621d8438bfb458e94a45433dae8c3ab80f6c','public-fallback':'58ba6a0580769d889849b38f0249c374cde28aa35ddbd70628fa81cb913970e3'}
for side,digest in mixed.items():
    x=rec('mixed/'+side,'mixed-ledger-receipt.json',digest)
    assert x['opening']==x['total']==499005 and x['remaining']==0 and x['receipt_count']==x['allocated_quantity']==5 and x['house_charge_count']==x['subscriber_count']==2
    assert x['session_closed'] and x['authenticated_final_receipt'] and not x['production_authorized']
    assert [v['destination'] for v in x['receipts']]==['accommodation','accommodation','direct','subscriber','subscriber']
    assert all(v['amount']==99801 for v in x['receipts']) and [v['remaining'] for v in x['receipts']]==[399204,299403,199602,99801,0]
    assert len({v['invoice_sha256'] for v in x['receipts']})==5
    log=(r/'mixed'/side/'lost-ack-proxy.log').read_text(encoding='utf-8')
    dropped=re.findall(r'COMMIT_ACK_DROPPED body_sha256=([0-9a-f]{64})',log)
    replay=re.findall(r'EXACT_REPLAY body_sha256=([0-9a-f]{64}) idempotent=True',log)
    assert len(dropped)==1 and replay==dropped
# Exact Public source, payload, guarded-origin and existing factory decision.
C='b5cd81529f59b4ef2e86408dadbc601a6c2b62f7ed739e82cc7912d3ded84d5a'
U='d44a87ad1a5fbcb1b7739b0226cb97a6ff8c8ed3b5d3b28d732c55652054344d'
PT='33d97f5bef4cbfbc87e17a3a26b8539a8624610d0f20f8ef1efd4b8ee5312192'
PBT='d70cd7ba2afba016211352403e479627f0ec8f1ec6ac1095b9cdef40884083fa'
craw=pin('ka','PUBLIC-35KA-C07-CONTROLLED-CLEAN-PENDING-RECEIPT.zip',C)
uraw=pin('ka','PUBLIC-35KA-C07-CONTROLLED-UPDATE-PENDING-RECEIPT.zip',U)
parent=policy.zmap(pin('jz','PUBLIC-35JZ-C07-CONTROLLED-CLEAN-PENDING-RECEIPT.zip','6e6d0b90d5d5d48b9a8d62987ed089f640abf4a8f608d267088404425890e8f9'))
jy=policy.zmap(pin('jy','PUBLIC-35JY-CONTROLLED-CLEAN.zip','220e0026d361e4116045e89407011b56343be76f9211629761deac3e0fd0b5be'))
pr=rec('ka','source-receipt.json','d537b288a6ab80544301550be0976037d4f53d95029a8093c95cbbea87fd4ccf')
cl,up=policy.zmap(craw),policy.zmap(uraw);pm=json.loads(up['manifest.json']);d={n[8:]:v for n,v in up.items() if n.startswith('payload/')}
assert pr['source_commit']=='c456ac5293839f8952c1f8987c02ee591f9fbe5d' and pr['source_delta']==delta(parent,cl) and pr['unchanged_local_tree']==T
assert len(d)==264 and policy.tree(d)==PT==pr['target_tree'] and all(cl[n]==v for n,v in d.items())
assert pr['origin']['managed_tree_sha256']==PBT and pm['compatibility']['supported_baselines']==[pr['origin']] and pm['qualification']=='CONTROLLED_OPERATOR_FIELD_ACCEPTANCE_PENDING'
assert pm['target_managed_tree_sha256']==PT and cl['VERSION.txt'].decode().strip()==pr['version']
assert {n:v for n,v in jy.items() if n.startswith('database/migrations/')}=={n:v for n,v in d.items() if n.startswith('database/migrations/')}
gatepin='3ad766e4c2e844b7178b3ca943c076d3bb114a4d3e5060e4396201be6370dd76'
g=rec('gate','release-decision.json',gatepin)
assert g['factory_validated_same_zip'] and g['factory_gate_run_id']=='48998052739' and g['producer_run_id']=='48997498118' and set(g['candidate_zip_sha256'])=={C,U}
assert not g['production_authorized'] and not g['operator_package_created'] and not g['source_approved']
native={'clean':'8acd1fa566c3e159878bcecd432439afd430eb630c1d8d503a44175a1e65b960','apache':'b8517d0614d1cbc530ca5b5e07c68dfb56641146d0ed104ebfa40272f06d98be','routine':'fabc9da42e0e54878852efb9569a6531f83f42ccf6df7e0a4c3f874a9958cfdc','emergency':'edd3933ab0991a1b76d33f9cb06a7e6b5c0cd9bf03ee0336a418ccf970159da4','routine-no-backup':'f24420a00fccfc1e25a6a6ea391716202a07fdcb13a2ec32bd72c5b2e457a4f3','emergency-no-backup':'a121c2dced92167dee7e00832583e664e6a7f75e026e4600312ad2aac414342a'}
for route,digest in native.items():
    x=rec('public/'+route,'clean-acceptance.json' if route in ('clean','apache') else 'transition-receipt.json',digest)
    assert not x['production_authorized']
    if route=='clean':
        assert x['sha256']==C and x['managed_tree']==PT and x['migrations']==13 and all(x[k] for k in ('owner_initialized','pairing','replay_pair_rejected','exclusive_lease_admission','all_zip_files_unchanged'))
    elif route=='apache':
        assert x['package_sha256']==C and x['managed_tree']==PT and x['tls_fixture'] and not x['real_dns'] and not x['field_installation']
        assert {v['layout'] for v in x['results']}=={'root','subdomain','folder'} and all(v['installed'] and v['owner_initialized'] and v['config_protected'] and v['all_zip_members_unchanged'] and v['migrations']==13 for v in x['results'])
    else:
        assert x['route']==route.removesuffix('-no-backup') and x['target_sha256']==U and x['target_tree_sha256']==PT and x['origin']==pr['origin'] and x['gate_receipt_sha256']==gatepin
        if route.endswith('-no-backup'):
            assert x['native_acceptance']=='PASS_BACKUP_UNAVAILABLE_FAIL_CLOSED' and x['no_product_mutation'] and x['business_tables_preserved'] and not x['pending_verification_created'] and not x['db_forward_boundary_crossed']
        else:
            assert x['native_acceptance']=='PASS_C07_CONTROLLED_EXACT_GUARDED_ORIGIN_FIXTURE_ONLY' and x['tables_restored']==28
            assert all(x[k] for k in ('automatic_guarded_owner_backup_restore','business_tables_preserved','restart_before_commit','exact_update_committed','guarded_origin_backup_required'))
# Reproduce EXACT already-admitted native lab envelope, using the existing
# C07 panel code and same evidence bytes; only controlled distribution provenance
# changes as in C04. Original quarantine remains untouched.
e0={k:v for k,v in e.items() if k not in ('controlled_sha256','original_quarantine_unchanged','actual_panel_activation_tested')}
policy.QA=Q;policy.PARENT=B;policy.WEB=W;policy.CORE=e['maintenance_source']
factory=inspect.getsource(policy.controlled_bytes)
assert factory.count('six component receipts')==1
exec(compile(factory.replace('six component receipts','four C07 exact component receipts'),'existing_controlled_ci_policy','exec'),policy.__dict__)
lab=policy.controlled_bytes(m,w,old,H(policy.J(e0)))
assert H(lab)==L,'EXACT_TESTED_LAB_OUTER_REPRODUCTION'
x,web=policy.manifest(lab);assert web==w
out=copy.deepcopy(x)
out['qa_notes'].update(controlled_candidate_ci_only=False,operator_install_allowed=True,distribution_authorized=True,
    distribution_scope='OWNER_CONTROLLED_EXACT_HJ_INSTALLATIONS_ONLY',source_approval_pending=False,
    source_approval_basis='C07 independently reviewed exact source delta; unchanged historical SQL, migration 95; native component and both panels; both exact mixed browser and ledger receipts; bounded controlled delivery only',
    field_install_verified=False,cafe_production_approved=False,production_deployment_authorized=False,
    installation='CONTROLLED OWNER ONLY; exact HJ baseline; KA reader first; Maintenance Supervisor and Update Engine >=0.3.31; verified backup and positive preflight. No live deployment authorization.',
    scope='ANY_QUALIFIED_EXACT_HJ_INSTALLATION',qualification_scope='Exact HK Web and engine-facing envelope passed disposable Windows 2022 and 2025 Stage/Activate/readback/restore; final delivery provenance only; field host not tested.',
    lab_native_run_id=48997349624,lab_original_fixture_sha256=L,mixed_ui_run_id=49029755390,owner_requested_controlled_operator_release_on='2026-12-13')
assert {k:v for k,v in out.items() if k!='qa_notes'}=={k:v for k,v in x.items() if k!='qa_notes'}
buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
    for n,v in sorted({'release-set.json':policy.J(out),'artifacts/local/web.zip':web}.items()):
        i=zipfile.ZipInfo(n,(2026,12,13,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,v)
raw=buf.getvalue();actual,aw=policy.manifest(raw)
assert actual==out and aw==w and H(qraw)==Q and not actual['qa_notes']['production_deployment_authorized']
target=r/'out';target.mkdir(exist_ok=False)
packages={'LOCAL-231HK-CONTROLLED-HJ-UPDATE.zip':raw,'PUBLIC-35KA-CONTROLLED-CLEAN.zip':craw,'PUBLIC-35KA-CONTROLLED-UPDATE.zip':uraw}
for name,content in packages.items():
    (target/name).write_bytes(content)
    assert H((target/name).read_bytes())==H(content)
receipt=dict(format='sokna-c07-controlled-owner-delivery-v1',status='CONTROLLED_OWNER_DELIVERY_FIELD_ACCEPTANCE_PENDING',controlled_owner_delivery=True,production_authorized=False,formal_public_release=False,field_host_verified=False,owner_live_install_authorization_required=True,
    source_review='EXACT_SCOPE_PASS',hk_source_commit=src['source_commit'],ka_source_commit=pr['source_commit'],hk_original_qa_sha256=Q,hk_tested_panel_envelope_sha256=L,hk_web_sha256=W,hk_tree=T,hk_origin=src['origin'],ka_tree=PT,ka_origin=pr['origin'],factory_run=48998052739,factory_decision_sha256=gatepin,native_component_run=48996216665,native_panel_run=48997349624,mixed_ui_run=49029755390,component_receipts=component,panel_receipts=panel,public_native_receipts=native,mixed_ledger_receipts=mixed,packages={k:H(v) for k,v in packages.items()},hk_engine_facing_fields_identical_to_tested_lab=True,ka_exact_tested_zips_unchanged=True,automatic_first_transition_backup_proven=False,guarded_origin_backup_required=True,
    order=['Public KA reader from exact JY','Local HK producer from exact HJ'],requirements=['Maintenance Supervisor/Engine >=0.3.31','PHP >=8.3 Public','verified independent backup and positive exact-host preflight','Public Routine preferred; Emergency only if Routine unavailable','Clean empty directory and new database only','no live installation until separate owner authorization'])
(target/'HK-KA-CONTROLLED-DELIVERY-RECEIPT.json').write_bytes(J(receipt))
(target/'SHA256SUMS.txt').write_text(''.join(H(v)+'  '+k+'\n' for k,v in sorted(packages.items()))+H(J(receipt))+'  HK-KA-CONTROLLED-DELIVERY-RECEIPT.json\n',encoding='utf-8')
print('PASS exact controlled owner delivery, no live deployment; ',receipt['packages'])
