import pathlib,hashlib,sys,subprocess,tempfile,json,zipfile,io,os
from importlib.machinery import SourceFileLoader
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda d:(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
builder=SourceFileLoader('reviewed_builder',str(P('historical-builder/release-ops/build_hh_lineage_safe.py'))).load_module()
src=P('hh/LOCAL-231HH-N08-CONTROLLED-UNIVERSAL-INSTALLABLE.zip')
patch=P('release-ops/qa-local-public-field-ux-20261202/sokna_public_environment_preflight_candidate.py')
proof=P('evidence/sender-receipt.json')
assert H(src.read_bytes())=='c82eb662b05ec096b6151fdc4e116927aa20eb7a417df514ea57b080acd18e4b'
assert H(patch.read_bytes())=='193c3681965253320717faacd0700e12bc3132bdac9f2342d12e5896fa361cd6'
assert H(proof.read_bytes())=='c32850896b30ea063904bfda95f59c6fbb276e51ea5ae9e292fb16dc85a401d1'
r=json.loads(proof.read_bytes())
assert r['status']=='PASS_ENVIRONMENT_PREFLIGHT_CANDIDATE_SENDER_ONLY' and r['modified_source_candidate'] and not r['production_authorized'] and len(r['steps'])==3
assert r['candidate_script_sha256']==H(patch.read_bytes()) and r['baseline_hh_outer_sha256']==H(src.read_bytes())
assert all(x['local_sender_stage_activate_commit'] and x['independent_pretransition_db_restore'] and x['protected_files_unchanged'] and x['business_and_ledger_rows_unchanged'] for x in r['steps'])
old=builder.unpack(src.read_bytes())
assert set(old)=={'release-set.json','artifacts/local/web.zip'}
m=json.loads(old['release-set.json'])
base=m['targets']['local'].copy()
web=old['artifacts/local/web.zip']
assert H(web)==r['baseline_hh_web_sha256']==m['artifacts']['local-web']['sha256']
rows=builder.unpack(web)
assert len(rows)==629 and builder.digest(rows)==base['managed_tree_sha256']
assert 'migration-ledger-sha256-v1:'+builder.digest(rows,True)==base['schema_fingerprint']
pins={'bootstrap.php':'e8b3f55d4c42075a03d8efa63da7d48b9fd8902945a0f283975b77f2c8c1bc9e',
      'src/Domain/PublicEdge/PublicEdgeSyncClient.php':'82e68ded34c11179464db82c0933175d23e6f2f2c28aab5b5577fcaae0bb5de0',
      'src/Domain/PublicEdge/PublicEdgePublisherService.php':'84e83e05b4d9248af3a6d2351c3391e09f67e0aaa7df1ce7303752c0a8922735',
      'src/Domain/PublicEdge/PublicUpdateEnvironmentPreflight.php':'c02755420690c402b6217cc83ede715324ab232e7137a7f61166e9801d4e0d95'}
with tempfile.TemporaryDirectory() as d:
    root=P(d)
    for n,b in rows.items():
        p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    subprocess.run([sys.executable,str(patch.resolve()),str(root)],check=True)
    target={p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file()}
    assert set(target)-set(rows)=={'src/Domain/PublicEdge/PublicUpdateEnvironmentPreflight.php'} and not set(rows)-set(target)
    assert {n for n in target if target[n]!=rows.get(n)}==set(pins)
    assert all(H(target[n])==v for n,v in pins.items())
    assert {n:b for n,b in target.items() if n.startswith('database/migrations/')}=={n:b for n,b in rows.items() if n.startswith('database/migrations/')}
    for n in pins:subprocess.run(['php','-l',str(root/n)],check=True)
version='3.0.0-g6.2-workspace.231hi-public-environment-preflight-qa-20261211'
release='sokna-local-231hi-public-environment-preflight-qa-20261211'
target['VERSION.txt']=(version+'\n').encode()
# Derive managed inventory from the actual complete target, including the new gate.
inventory_path='resources/local-managed-files-v1.json'
inventory=json.loads(target[inventory_path])
assert inventory['format']=='sokna-local-managed-files-v1' and inventory['schema_version']==1
assert len(inventory['files'])==len(rows) and sorted(inventory['files'])==sorted(rows)
inventory['files']=sorted(target)
target[inventory_path]=J(inventory)
assert sorted(json.loads(target[inventory_path])['files'])==sorted(target)
assert builder.digest(target,True)==builder.digest(rows,True)
newweb=builder.write(target)
m.update({'release_set_id':release,'sequence':m['sequence']+1,'status':'QA_PUBLIC_ENVIRONMENT_PREFLIGHT_NOT_RELEASED','for_install':False,'production_pass':False,'supported_baselines':[{'local':base}]})
m['targets']['local']={**base,'version':version,'release_id':release,'managed_files':len(target),'managed_tree_sha256':builder.digest(target)}
m['artifacts']['local-web'].update({'sha256':H(newweb),'size_bytes':len(newweb)})
assert m['database']['local']['migration_dag']==[]
m['qualification']={k:(False if isinstance(v,bool) else v) for k,v in m['qualification'].items()}
m['qa_notes']={'source_approval_pending':True,'controlled_candidate_ci_only':True,'operator_install_allowed':False,'distribution_authorized':False,'production_deployment_authorized':False,'cafe_production_approved':False,'field_install_verified':False,'current_web_sha256':H(newweb),'scope':'EXACT_HH_N08_TO_HI_QA_ONLY','historical_source_preflight_run':48804992320,'historical_source_preflight_receipt_sha256':H(proof.read_bytes()),'qualification_scope':'Source compatibility and real HTTPS sender continuity already passed; exact new Local package native HH-origin admission, activation and independent restore still required.','owner_legacy_public_backup':'ASSUMED_FOR_PLANNING_NOT_INDEPENDENTLY_VERIFIED'}
out=P('candidate');out.mkdir(exist_ok=True)
name='LOCAL-231HI-PUBLIC-ENVIRONMENT-PREFLIGHT-QA-NOT-INSTALL.zip'
data=builder.write({'release-set.json':J(m),'artifacts/local/web.zip':newweb})
(out/name).write_bytes(data)
receipt={'status':'QA_ONLY_NOT_INSTALL','zip_sha256':H(data),'web_sha256':H(newweb),'baseline':base,'target':m['targets']['local'],'migration_count':94,'migration_bytes_unchanged':True,'accepted_source_files':pins,'environment_run_id':48804992320,'environment_receipt_sha256':H(proof.read_bytes()),'public_chain_sha256':[x['package_sha256'] for x in r['steps']],'owner_backup_assumed_not_verified':True,'native_new_package_tested':False,'production_authorized':False}
(out/'source-receipt.json').write_bytes(J(receipt))
contract={'schema':'sokna-candidate-contract-v1','producer':{'run_id':'same_run','artifact':'SOKNA-231HI-EXACT-LOCAL-UPDATE-QA-NOT-INSTALL'},'component':'local','source_authority':{'approved_checkpoint':'HH-N08 plus exact lab-reviewed preflight source only; package approval pending','source_sha256':builder.digest(target)},'packages':[{'file':name,'sha256':H(data),'kind':'local-update','component':'local','version':version}],'supporting_files':[{'file':'source-receipt.json','sha256':H((out/'source-receipt.json').read_bytes())}],'production_authorized':False}
(out/'candidate-contract.json').write_bytes(J(contract))
print('PASS exact HH origin; accepted four file hashes; 94 unchanged migrations; exact HI QA candidate',H(data))
