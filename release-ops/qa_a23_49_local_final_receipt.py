"""Independent exact final laboratory gate. No ZIP is uploaded or install authorized."""
import os,pathlib,hashlib,json,zipfile
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_OS')=='Windows'
t=pathlib.Path(os.environ['RUNNER_TEMP']);d=t/'delivery';H=lambda b:hashlib.sha256(b).hexdigest();J=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
p=d/'LOCAL-231GN-FINAL-LAB-ONLY.zip';r=J(d/'a2349-final-lab-receipt.json');h=H(p.read_bytes())
assert h==r['local']['sha256'] and r['candidate_delivery_gate_pending'] and r['private_disposable_input'] and not r['delivery_authorized'] and not r['production_authorized']
with zipfile.ZipFile(p) as z:
 assert z.testzip() is None and set(z.namelist())=={'release-set.json','artifacts/local/web.zip'}
 m=json.loads(z.read('release-set.json'))
 assert H(z.read('artifacts/local/web.zip'))==r['local']['web_sha256']=='a41295cff4d9d65a80447dd3dff0a59c140cf468c99af694264e4d66efa55055'
 assert m['qa_notes']['candidate_gate']=='A23_49_EXACT_FINAL_LAB_RECEIPT_REQUIRED' and m['qa_notes']['operator_install_allowed'] is False and m['qa_notes']['field_install_verified'] is False
 assert m['targets']['local']==r['local']['target'] and m['supported_baselines']==r['local']['baselines']
cases=[]
for origin,fault,i in [('R307','none',0),('GK','none',1),('GL','none',2),('GL','APACHE_STOPPED',2),('GL','POINTER_SWITCHED',2)]:
 q=t/'final-proof'/f'SOKNA-A23-49-FINAL-LAB-{origin}-{fault}-RECEIPT'
 x=J(q/'matrix-receipt.json');b=J(q/'delivery/a2349-final-lab-receipt.json')
 assert b==r and x['candidate_sha256']==h and x['status']=='PASS' and x['origin']==origin and x['fault']==fault and x['origin_tree_sha256']==r['local']['baselines'][i]['local']['managed_tree_sha256'] and x['target_tree_sha256']==r['local']['target']['managed_tree_sha256'] and x['phase']==('COMMITTED' if fault=='none' else 'RECOVERED_TO_PREVIOUS_SLOT') and x['migrations']==93 and x['independent_restore'] and x['package_admission_tested'] and x['disposable_only'] and not x['actual_field_host'] and not x['distribution_authorized']
 assert fault!='none' or x['panel_activation_tested']
 cases.append({'origin':origin,'fault':fault,'phase':x['phase'],'receipt_sha256':H((q/'matrix-receipt.json').read_bytes())})
out={'status':'PASS_EXACT_LOCAL_FINAL_LAB_OUTER','run_id':os.environ['GITHUB_RUN_ID'],'local':r['local'],'cases':cases,'hall_runtime_run':46455644801,'prior_native_run':46435750971,'maintenance_source_web_run':46437206110,'qualification_scope':'Exact private final outer using historically qualified Maintenance core; 0.3.27 prior inner-web test only; no official installed binary, no operator delivery or production/field acceptance','local_final_lab_accepted':True,'local_operator_delivery_accepted':False,'combined_delivery_authorized':False,'production_host_accepted':False,'automatic_deployment_authorized':False,'original_frozen_unchanged':True,'installable_archive_uploaded':False}
(d/'A23-49-LOCAL-FINAL-LAB-GATE-RECEIPT.json').write_text(json.dumps(out,indent=2)+'\n')
print('PASS independently reconstructed exact final Local lab outer',h,'5/5; no delivery authorized')
