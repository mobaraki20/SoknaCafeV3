"""C77 exact Public 36C issuance: existing C05/C07 controlled owner delivery policy.
Consume original same-ZIP factory decision and independently obtained exact receipts.
No code rebuild, QA relabel without evidence, live host change, or formal release.
"""
import argparse,hashlib,json,pathlib,zipfile,io
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('root',type=P);ap.add_argument('source_review',type=P);ap.add_argument('--out',type=P);a=ap.parse_args();r=a.root
C='e4bf2734d2f7f6fd4910aae670753e42ce5a749d26fa8d4f8f48f3fa0bf1e2df';U='864f77defb6b56210996aa9303fbc1119881a6a7b3db0f88cf46b8d9bb69a821';T='8d23e3cf73ce533b66b48f56158a3f3d44b18a4dde64c0f396b62f0bcd296ead';G='7b69c6327632a12cbe77adcd120a64e83fe3e1fe6caba2439900863fab34128d';S='967310ad70458b8e16f95464e6076d23b9f4e21c8a928fe135583a8a4dfb8483';W='2953d756cfd8ad8c5c5536cb039f62f6a3d71b93ad08de464c0d8d2f818998d2'
def rec(folder,name,pin):
 b=(r/folder/name).read_bytes();assert H(b)==pin,(folder,name,'PIN');return json.loads(b)
assert H(a.source_review.read_bytes())==W
review=json.loads(a.source_review.read_bytes());p=review['public'];assert review['status']=='PASS_WORKSPACE_SOURCE_BINDING' and p['managed_tree']==T and p['files']==266 and p['changed_product_files']==12 and p['protected_files']==6 and p['migration_count']==13 and p['exact_jx_baseline'] and p['exact_36b_base'] and not p['production_authorized']
x=rec('candidate','source-receipt.json',S);g=rec('gate','release-decision.json',G)
assert x['source_commit']==p['source_commit']=='4103282a087afdf0813d253fc5c4f87de3ed3579' and x['clean_sha256']==C and x['target_sha256']==U and x['target_tree_sha256']==T and not x['delivery_authorized'] and not x['production_authorized']
assert g['factory_validated_same_zip'] and g['factory_gate_run_id']==g['producer_run_id']=='50326333842' and set(g['candidate_zip_sha256'])=={C,U} and not g['production_authorized'] and not g['operator_package_created'] and not g['source_approved']
c=(r/'candidate'/x['clean_file']).read_bytes();u=(r/'candidate'/x['target_file']).read_bytes();assert H(c)==C and H(u)==U
for b in (c,u):
 with zipfile.ZipFile(io.BytesIO(b)) as z:assert z.testzip() is None
pins={'apache-routine':'02703d004ae5ff114331c167c87dd491ce3ec09f1bca92e74dd4f4b2e5440f51','apache-emergency':'558792226c568c48faef9aa18f55304c09b533d1742ea3d044928ae907591f2f', 'ols-routine':'ef6a399c9bf5d447ef366d01ef6137f1cb563469292f50736dc48067c2abe414','ols-emergency':'87e96770238880f48d24efb6defc3ba59492144e7ef70f36c507ae85f4bf526b'}
for folder,pin in pins.items():
 y=rec(folder,'transition-receipt.json',pin)
 assert y['route']==folder.split('-')[1] and y['target_sha256']==U and y['target_tree_sha256']==T and y['origin']==x['origin'] and y['origin_zip_sha256']==x['origin_zip_sha256'] and y['gate_receipt_sha256']==G and y['original_factory_run']==y['original_producer_run']==50326333842
 assert y['native_acceptance']=='PASS_C07_CONTROLLED_EXACT_GUARDED_ORIGIN_FIXTURE_ONLY' and y['tables_restored']==28 and y['migrations']==13 and not y['production_authorized'] and not y['synthetic_only']
 assert all(y[k] for k in ('automatic_guarded_owner_backup_restore','business_tables_preserved','restart_before_commit','exact_update_committed','guarded_origin_backup_required','first_jx_update_automatic_transaction_backup_restored','first_jx_update_no_preexisting_product_backup'))
 assert y['origin_migrations']==y['target_migrations'] and not y['new_tables']
 if folder.startswith('ols-'):
  d=rec(folder,'c66-ols-independent-backup.json',{'ols-routine':'abc0ac28c0888debcc923cf2a59a214627276a442f9b742177e340cf7b32023a','ols-emergency':'b7c46a5e145f364337e5ca7a8c66c28e87dd8c6b4a9e2ad23d0993746e8b2f02'}[folder]);assert d['status']=='PASS_INDEPENDENT_QUIESCENT_SQL_RESTORE_BEFORE_STAGE' and d['tables_restored']==28 and d['fixture_only']
  e=rec(folder,'c66-ols-environment.json','4258d4e202f9357abafaad4bdf1243effaa3f037d3ceb8bbc8653571f506798f');assert e['server']=='OpenLiteSpeed' and e['fixture_only'] and not e['enterprise_cpanel']
q=rec('browser','compatibility.json','0dd8d95194e0d12f03cc0a7e1df75e77b0fb3ea667c4338f49698140eb721338');assert q['status']=='PASS_C75_EXACT_36C_PUBLIC_BROWSER_F02_F05_F08' and len(q['checks'])==108 and all(v is True for v in q['checks'].values()) and q['public_clean_sha256']==C and not q['public_overlay_applied'] and q['public_only_download_after_local_disconnect'] and not q['distribution_authorized'] and not q['production_authorized']
b=rec('clean','c77-clean-api.json','ef377a539e8590a5ce7cf26382d8a512bc70fee70b3cadf3c0452f89e1f390c2');assert b['sha256']==C and b['managed_tree']==T and b['migrations']==13 and not b['production_authorized'] and all(b[k] for k in ('owner_initialized','pairing','replay_pair_rejected','all_zip_files_unchanged','exclusive_lease_admission'))
d=rec('clean','c77-clean-apache.json','150de3cfac7887c50a1a85b1e4a4b358d741629ec266c4485f3449844c533f9d');assert d['package_sha256']==C and d['managed_tree']==T and d['tls_fixture'] and not d['real_dns'] and not d['production_authorized'] and not d['field_installation'] and not d['package_rebuilt'] and {v['layout'] for v in d['results']}=={'root','subdomain','folder'} and all(v['installed'] and v['owner_initialized'] and v['config_protected'] and v['all_zip_members_unchanged'] and v['migrations']==13 and v['pending_migrations']==0 and v['managed_tree']==T for v in d['results'])
print('PASS C77 exact Public source, existing factory and complete independent lab receipts')
if a.out is None:raise SystemExit(0)
# Existing C05/C07 policy: same tested ZIP bytes, separate controlled owner receipt;
# historical QA and factory decisions are immutable; no production authorization.
a.out.mkdir(exist_ok=False,parents=True)
packages={'PUBLIC-36C-CONTROLLED-JX-UPDATE.zip':u,'PUBLIC-36C-CONTROLLED-CLEAN.zip':c}
for name,raw in packages.items():
 (a.out/name).write_bytes(raw);assert H((a.out/name).read_bytes())==H(raw)
receipt=dict(format='sokna-public-controlled-owner-delivery-v1',status='CONTROLLED_OWNER_DELIVERY_FIELD_ACCEPTANCE_PENDING',scope='exact guarded JX and empty Clean directory/new DB; no live deployment',controlled_owner_delivery=True,owner_live_install_authorization_required=True,production_authorized=False,formal_public_release=False,field_host_verified=False,source_review='EXACT_SCOPE_PASS_C77_WORKSPACE',source_review_sha256=W,source_receipt_sha256=S,source_commit=x['source_commit'],factory_run_id=50326333842,factory_decision_sha256=G,historical_factory_decision_unchanged=True,source_approval_scope='controlled owner delivery only, not formal release or field acceptance',native_receipts=pins,native_runs=[50326881715,50365410950,50447725531],browser_run=50374321877,browser_receipt_sha256='0dd8d95194e0d12f03cc0a7e1df75e77b0fb3ea667c4338f49698140eb721338',clean_api_receipt_sha256='ef377a539e8590a5ce7cf26382d8a512bc70fee70b3cadf3c0452f89e1f390c2',clean_apache_receipt_sha256='150de3cfac7887c50a1a85b1e4a4b358d741629ec266c4485f3449844c533f9d',packages={k:H(v) for k,v in packages.items()},origin=x['origin'],target_tree=T,canonical_tree=p['canonical_tree'],version=x['target_version'],unchanged_tested_final_zips=True,requirements=['PHP >=8.3','exact guarded JX origin and positive preflight','verified independent backup before stage','Routine preferred; Emergency only if Routine unavailable','Clean empty directory and new database only','no live installation until separate owner authorization'])
(a.out/'36C-CONTROLLED-DELIVERY-RECEIPT.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
(a.out/'SHA256SUMS.txt').write_text(''.join(H(v)+'  '+k+'\n' for k,v in sorted(packages.items()))+H((a.out/'36C-CONTROLLED-DELIVERY-RECEIPT.json').read_bytes())+'  36C-CONTROLLED-DELIVERY-RECEIPT.json\n')
