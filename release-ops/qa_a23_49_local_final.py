import pathlib,os,zipfile,io,json,hashlib,copy
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_OS')=='Windows','DISPOSABLE_ONLY'
T=pathlib.Path(os.environ['RUNNER_TEMP']);H=lambda b:hashlib.sha256(b).hexdigest();J=lambda x:(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode()
a=T/'delivery/LOCAL-A21-UPDATE-CANDIDATE-QA-ONLY.zip';f=T/'frozen/LOCAL-231GN-UPDATE-QA-NOT-INSTALL.zip'
assert H(a.read_bytes())=='a0763360131c6e948bd3bff2acdac41afa657a8a1eef336b3ed9de9537092202'
assert H(f.read_bytes())=='3858583ff2502a420acfd77e530564081df0aac109184d1023074a187fb38ceb'
p=json.loads((T/'historical-proof/A21-DELIVERY-RECEIPT.json').read_text(encoding='utf-8-sig'));assert p['status']=='PASS_EXACT_PACKAGES_CONTROLLED_OPERATOR_GATE' and p['local']['sha256']==H(a.read_bytes()) and p['local']['core_ref']=='f38c20083068e540d593876a2c527c51e0157f92'
with zipfile.ZipFile(a) as z: old=json.loads(z.read('release-set.json'));ow=z.read('artifacts/local/web.zip')
with zipfile.ZipFile(f) as z: m=json.loads(z.read('release-set.json'));web=z.read('artifacts/local/web.zip')
assert not m['for_install'] and not m['production_pass'] and m['qa_notes']['maintenance_core_ref']==p['local']['core_ref']==old['qa_notes']['maintenance_core_ref']
assert old['qa_notes']['qualification_scope'].startswith('Historical identical Maintenance Core qualification only')
assert old['for_install'] and old['production_pass'] and old['qualification']['failure_matrix_cases_required']==308
assert H(web)=='a41295cff4d9d65a80447dd3dff0a59c140cf468c99af694264e4d66efa55055'
with zipfile.ZipFile(io.BytesIO(ow)) as z1,zipfile.ZipFile(io.BytesIO(web)) as z2:
    x={n:H(z1.read(n)) for n in z1.namelist() if n.startswith('database/migrations/') and n.endswith('.sql')}
    y={n:H(z2.read(n)) for n in z2.namelist() if n.startswith('database/migrations/') and n.endswith('.sql')}
    assert x==y and len(x)==93
assert all(m[k]==old[k] for k in ['requirements','pre_update_backup_policy','database','recovery','install_plan'])
assert len(m['supported_baselines'])==3 and m['supported_baselines'][:2]==old['supported_baselines'] and m['supported_baselines'][2]['local']==old['targets']['local']
# A21 component qualification plus all five independent A23-34 receipts.
proofs=T/'positive-proof'
for origin,fault in [('R307','none'),('GK','none'),('GL','none'),('GL','APACHE_STOPPED'),('GL','POINTER_SWITCHED')]:
    d=proofs/f'SOKNA-A23-49-NATIVE-{origin}-{fault}-RECEIPT'
    x=json.loads((d/'matrix-receipt.json').read_text(encoding='utf-8-sig'));b=json.loads((d/'delivery/a2349-native-receipt.json').read_text(encoding='utf-8-sig'))
    assert b['local']['sha256']=='a13300b011eb42d068373227949be7b868a7b0e8967ab048825fde41604c6eb6' and b['local']['web_sha256']==H(web) and not b['delivery_authorized']
    assert x['status']=='PASS' and x['origin']==origin and x['fault']==fault and x['candidate_sha256']==b['local']['sha256'] and x['phase']==('COMMITTED' if fault=='none' else 'RECOVERED_TO_PREVIOUS_SLOT') and x['independent_restore'] and x['package_admission_tested'] and x['migrations']==93 and not x['actual_field_host']
    assert fault!='none' or x['panel_activation_tested']
# Require the completed, pinned, authenticated real hall receipt, not a workflow title.
def one(root,name):
 paths=list(root.rglob(name))
 assert len(paths)==1,(str(root),name,len(paths))
 return paths[0]
hall=json.loads(one(T/'hall-proof','a2349-hall-receipt.json').read_text(encoding='utf-8-sig'))
assert hall['status']=='PASS' and hall['clean_archive_exact'] is True and hall['real_mariadb'] is True and hall['real_authenticated_http'] is True and hall['real_signed_projection'] is True and hall['production_authorized'] is False
assert hall['financial_before']==hall['financial_after']
assert len(hall['rows'])==12 and {(r['label'],r['phase']) for r in hall['rows']}=={(l,s) for l in ('local-390','local-1280','public-390','public-1280') for s in ('off','on','back')}
assert all(r['actual']==r['expected'] and r['settlement'] for r in hall['rows'])
assert all(r['otherRows']==next(x['otherRows'] for x in hall['rows'] if x['label']==r['label'] and x['phase']=='off') for r in hall['rows'])
m32=json.loads(one(T/'maint-proof','matrix-receipt.json').read_text(encoding='utf-8-sig'))
m32s=json.loads(one(T/'maint-proof','a2349-0327-source-scope.json').read_text(encoding='utf-8-sig'))
assert m32['status']=='PASS' and m32['candidate_sha256']=='a13300b011eb42d068373227949be7b868a7b0e8967ab048825fde41604c6eb6' and m32['origin']=='R307' and m32['migrations']==93 and m32['independent_restore'] and m32['panel_activation_tested'] and not m32['actual_field_host']
assert m32s['source_ref']=='d4bf92845de03dbf781510deb34d313fe7b09724' and m32s['exact_source_bytes'] and m32s['frozen_target_sha256']==H(f.read_bytes()) and not m32s['published_exe_binary_tested']
# Standard component-scoped controlled release contract. Full production and field acceptance not claimed.
# Only a successful independent receipt for the exact final outer allows future controlled delivery.
m.update(status='CONTROLLED_CAFE_OPERATOR_FIELD_ACCEPTANCE_PENDING',for_install=True,production_pass=True,qualification=copy.deepcopy(old['qualification']))
m['qa_notes']={'scope':'CONTROLLED_CAFE_OPERATOR_ONLY_FIELD_ACCEPTANCE_PENDING','cafe_production_approved':False,'field_install_verified':False,'operator_install_allowed':False,'installation':'DISPOSABLE QA ONLY. No operator delivery or installation authorized; this outer is confined to CI.','qualification_scope':'Historical identical Maintenance Core qualification only plus A23-49 exact web and private native qualification; final exact outer independent gate required. Not general production qualification.','maintenance_core_ref':p['local']['core_ref'],'source_sha256':'51a3251d8bdc715f1806e36da7cf6ccc1c66a82f40d14dd29f07c1a25a122b2b','current_web_sha256':H(web),'historical_qualification_run':46122947853,'native_web_qualification_run':46435750971,'candidate_gate':'A23_49_EXACT_FINAL_LAB_RECEIPT_REQUIRED','hall_runtime_run':46455644801,'maintenance_source_runtime_run':46437206110}
out=T/'delivery/SOKNA-LOCAL-231GN-FINAL-LAB-ONLY.zip'
with zipfile.ZipFile(out,'w') as z:
    for n,b in [('artifacts/local/web.zip',web),('release-set.json',J(m))]:
        i=zipfile.ZipInfo(n,(2026,11,28,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b,compresslevel=9)
with zipfile.ZipFile(out) as z:assert z.testzip() is None and z.read('artifacts/local/web.zip')==web and json.loads(z.read('release-set.json'))==m
receipt={'status':'PENDING_EXACT_FINAL_GATE','delivery_authorized':False,'source_frozen_sha256':H(f.read_bytes()),'local':{'sha256':H(out.read_bytes()),'web_sha256':H(web),'baselines':m['supported_baselines'],'target':m['targets']['local']},'historical_core_receipt_run':46122947853,'production_authorized':False,'private_disposable_input':True,'candidate_delivery_gate_pending':True,'hall_runtime_run':46455644801,'maintenance_source_runtime_run':46437206110,'native_web_qualification_run':46435750971}
(T/'delivery/a2349-final-lab-receipt.json').write_bytes(J(receipt))
print('PASS prior exact receipts and authenticated hall; disposable final outer SHA',receipt['local']['sha256'])
