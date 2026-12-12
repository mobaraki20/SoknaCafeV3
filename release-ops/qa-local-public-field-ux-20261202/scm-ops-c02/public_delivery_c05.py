"""Join immutable candidate SHA, existing factory and independently generated native receipts.
Output controlled owner delivery only, not a production or formal release."""
import hashlib,json,os,pathlib,shutil
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest();r=P(os.environ['RUNNER_TEMP'])
t=r/'exact-public';rec=json.loads((t/'source-receipt.json').read_bytes())
g=json.loads((r/'gate/release-decision.json').read_bytes())
assert rec['canonical_unchanged'] and rec['product_bytes_unchanged'] and not rec['delivery_authorized']
assert g['factory_validated_same_zip'] and not g['production_authorized'] and not g['operator_package_created'] and set(g['candidate_zip_sha256'])=={rec['clean_sha256'],rec['update_sha256']}
assert str(g['factory_gate_run_id'])==os.environ['GITHUB_RUN_ID']==str(g['producer_run_id'])
pins={}
for route in ('clean','routine','emergency','apache'):
 p=r/'native'/route/('clean-acceptance.json' if route in ('clean','apache') else 'transition-receipt.json');raw=p.read_bytes();x=json.loads(raw);pins[route]=H(raw)
 assert not x['production_authorized']
 if route=='clean':
  assert x['sha256']==rec['clean_sha256'] and x['managed_tree']==rec['target_tree'] and x['migrations']==13 and x['owner_initialized'] and x['pairing'] and x['replay_pair_rejected'] and x['exclusive_lease_admission'] and x['all_zip_files_unchanged']
 elif route=='apache':
  assert x['package_sha256']==rec['clean_sha256'] and x['managed_tree']==rec['target_tree'] and x['tls_fixture'] and not x['real_dns'] and not x['field_installation']
  assert {v['layout'] for v in x['results']}=={'root','subdomain','folder'} and all(v['installed'] and v['owner_initialized'] and v['config_protected'] and v['all_zip_members_unchanged'] and v['migrations']==13 for v in x['results'])
 else:
  assert x['native_acceptance']=='PASS_C05_CONTROLLED_EXACT_GUARDED_ORIGIN_FIXTURE_ONLY' and x['route']==route and x['target_sha256']==rec['update_sha256'] and x['target_tree_sha256']==rec['target_tree'] and x['origin']==rec['origin'] and x['tables_restored']==28
  assert all(x[k] for k in ('automatic_guarded_owner_backup_restore','business_tables_preserved','restart_before_commit','exact_update_committed','guarded_origin_backup_required'))
out=r/'delivery';out.mkdir()
for row in rec['packages']:
 p=t/row['file'];assert H(p.read_bytes())==row['sha256'];shutil.copyfile(p,out/p.name);assert H((out/p.name).read_bytes())==row['sha256']
receipt=dict(format='sokna-public-controlled-owner-delivery-v1',status='CONTROLLED_OWNER_DELIVERY_FIELD_ACCEPTANCE_PENDING',scope='owner-controlled exact JX origin and empty Clean path/database; not live or formal release',controlled_owner_delivery=True,owner_live_install_authorization_required=True,production_authorized=False,formal_public_release=False,field_host_verified=False,source_review='C03 exact eleven reviewed files and C04 independent review, C05 immutable code and canonical source',factory_run_id=int(os.environ['GITHUB_RUN_ID']),factory_decision_sha256=H((r/'gate/release-decision.json').read_bytes()),native_receipts=pins,prior_native_receipts=rec['prior_native_receipts'],packages=rec['packages'],origin=rec['origin'],target_tree=rec['target_tree'],canonical_tree=rec['canonical_tree'],version=rec['version'],requirements=['PHP >=8.3 for this controlled acceptance','exact target-host preflight and recent independently verified backup','Routine preferred, Emergency only if routine unavailable','Clean empty directory and new database only','no live installation until separate owner authorization'],unchanged_tested_final_zips=True)
(out/'JY-CONTROLLED-DELIVERY-RECEIPT.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
print('PASS controlled exact Public pair delivery, no field or production authorization',flush=True)
