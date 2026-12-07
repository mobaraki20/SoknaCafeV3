#!/usr/bin/env python3
"""Prepare disposable historical origin, preserving all exact product/protected bytes.
This produces a test fixture, not a deployment or an install authorization.
"""
import argparse, json, pathlib, sys
P=pathlib.Path
BASE=P(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'public-35jv-private-pair'))
import build_public_qa_pair as b
sys.path.insert(0,str(BASE/'native-qa-plan'))
from qa_candidate import parameters,zipmap,need


def profile(files):
 """Validate the actual product backup contract against exact SQL bytes."""
 import re
 d=json.loads(files['resources/public-db-backup-profile-v1.json'])
 need(d['format']=='sokna-public-db-backup-profile-v1','BACKUP_PROFILE_FORMAT')
 sql={P(n).stem:b.H(v) for n,v in files.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
 need(sql and d['sql_sha256']==sql,'BACKUP_PROFILE_SQL_DRIFT')
 tables=d['tables']
 need(isinstance(tables,list) and len(tables)==len(set(tables)) and
      all(re.fullmatch(r'[a-z_][a-z0-9_]*',t) for t in tables) and
      'schema_migrations' in tables and 'guest_publish_revisions' in tables,'BACKUP_PROFILE_TABLES')
 return dict(tables=sorted(tables),migrations=dict(sorted(sql.items())))

def preservation_contract(old,new):
 from db_gate import DESTRUCTIVE,remove_sql_comments
 origin=profile(old);target=profile(new)
 need(set(origin['tables'])<=set(target['tables']),'TARGET_TABLE_REMOVAL')
 a=origin['migrations'];z=target['migrations']
 need(list(z)[:len(a)]==list(a) and all(z[k]==v for k,v in a.items()),'PREVIOUS_SQL_NOT_IMMUTABLE_PREFIX')
 for n,raw in new.items():
  if n.startswith('database/migrations/') and n.endswith('.sql') and P(n).stem not in a:
   need(not DESTRUCTIVE.search(remove_sql_comments(raw.decode('utf-8'))),'NEW_DESTRUCTIVE_SQL')
 return origin,target

def registered_input(target,sha,receipt_path,receipt_sha,catalog,catalog_sha,build,build_sha,allow_synthetic=False):
 """Existing registered-candidate receipt + exact original target/origin inputs.
 No target reconstruction, no source promotion, no Native qualification.
 """
 import re
 ops=BASE.parent;sys.path.insert(0,str(ops))
 from audit import audit
 from check_native_qa_plan import review_update_input
 def pinned(p,pin):
  need(p.is_file() and not p.is_symlink() and re.fullmatch(r'[a-f0-9]{64}',pin or ''),'REGISTERED_INPUT_PIN')
  raw=p.read_bytes();need(b.H(raw)==pin,'REGISTERED_INPUT_SHA');return raw
 raw=pinned(target,sha);rr=pinned(receipt_path,receipt_sha)
 review=review_update_input(target,sha,'public-update',rr,receipt_sha)
 gate=json.loads(rr);receipt_raw=pinned(build,build_sha);br=json.loads(receipt_raw)
 need(build_sha in gate['supporting_file_sha256'],'BUILD_RECEIPT_NOT_IN_ORIGINAL_FACTORY_GATE')
 need(br['status']=='REGISTERED_SOURCE_UPDATE_QA_ONLY' and br['production_authorized'] is False
      and br['delivery_authorized'] is False and br['native_acceptance']=='NOT_RUN'
      and br['update_file']==target.name and br['update_sha256']==sha and br['origin_catalog_sha256']==catalog_sha
      and br['same_package_for_routes']==['routine','emergency'],'BUILD_RECEIPT_TARGET_OR_SCOPE')
 cat=json.loads(pinned(catalog,catalog_sha))
 need(cat['production_authorized'] is False and (cat['synthetic_only'] is False or allow_synthetic),'REGISTERED_ORIGIN_CATALOG_SCOPE')
 entries=cat['entries'];need(isinstance(entries,list) and 0<len(entries)<=32,'REGISTERED_ORIGINS')
 tm=json.loads(zipmap(raw)['manifest.json']);d={n[8:]:v for n,v in zipmap(raw).items() if n.startswith('payload/')}
 identities=review['package_input']['declared_update_contract']['declared_baseline_identities']
 need([x['identity'] for x in entries]==identities==[x['identity'] for x in br['origins']],'REGISTERED_ORIGIN_SET')
 need(br['target']==tm['version'] and br['tree']==b.TREE(d)==tm['target_managed_tree_sha256'],'REGISTERED_TARGET_TREE')
 target_profile=profile(d)
 need(br['migrations']==len(target_profile['migrations']),'REGISTERED_TARGET_SQL_COUNT')
 origins=[]
 for index,row in enumerate(entries):
  name=row['file'];need(isinstance(name,str) and re.fullmatch(r'[A-Za-z0-9_.-]+\.zip',name),'REGISTERED_ORIGIN_FILENAME')
  p=catalog.parent/name;origin_raw=pinned(p,row['sha256'])
  need(row['sha256']==row['source_archive_sha256']==br['origins'][index]['source_archive_sha256'],'REGISTERED_ORIGIN_PROVENANCE')
  checked=audit(p,expected_kind='public-clean',expected_sha=row['sha256'])
  need(checked['static']=='PASS' and checked['release_authorized'] is False,'REGISTERED_ORIGIN_AUDIT')
  old=zipmap(origin_raw);managed=b.managed(old);identity=dict(version=checked['version'],managed_tree_sha256=b.TREE(managed))
  need(identity==row['identity'],'REGISTERED_ORIGIN_IDENTITY')
  protected={n:v for n,v in old.items() if b.stable(n)}
  need({n:b.H(v) for n,v in sorted(protected.items())}==br['protected_files'],'REGISTERED_PROTECTED_DRIFT')
  need({n:v for n,v in old.items() if b.recovery(n)}=={n:v for n,v in d.items() if b.recovery(n)},'REGISTERED_RECOVERY_DRIFT')
  op,tp=preservation_contract(old,d)
  need(tp==target_profile and len(op['migrations'])==br['origins'][index]['baseline_migration_count'],'REGISTERED_MIGRATION_LINEAGE')
  origins.append(dict(index=index,file=name,origin=identity,origin_zip_sha256=row['sha256'],
      origin_managed_files=len(managed),protected_files=len(protected),migrations=len(op['migrations']),
      origin_profile=op,target_profile=tp,target_migrations=len(tp['migrations'])))
 return dict(scope='REGISTERED_GUARDED_ORIGIN_FIXTURE_ONLY',production_authorized=False,native_acceptance='NOT_RUN',
       target_file=target.name,target_sha256=sha,target_version=tm['version'],target_tree_sha256=b.TREE(d),
       gate_receipt_sha256=receipt_sha,build_receipt_sha256=build_sha,origin_catalog_sha256=catalog_sha,
       synthetic_only=cat['synthetic_only'],origins=origins,origin_capability_independently_authenticated=False,
       runner_contract_sha256=native_contract_digest())


def native_contract_digest():
 ops=BASE.parent;root=ops.parent
 files=[P(__file__).resolve(),BASE/'public-exact-ci/test_first_transition.py',
        BASE/'db-backup-qa/backup-integration/restore_actual_fixture.php',
        BASE/'native-qa-plan/check_native_qa_plan.py',BASE/'native-qa-plan/qa_candidate.py',
        BASE/'public-35jv-private-pair/build_public_qa_pair.py',ops/'audit.py',ops/'db_gate.py',
        root/'.github/workflows/sokna-public-backup-integrated-http-qa.yml']
 return b.H(''.join(f.relative_to(root).as_posix()+'\0'+b.H(f.read_bytes())+'\n' for f in sorted(files)).encode())

def registered_cases(plan,prior=()):
 """Select every manifest origin and both routes. Reuse only independently
 retrieved, exact same target/fixture/runner-scope proofs; no claim about a new host."""
 import re
 cases=[];reused=[]
 for row in plan['origins']:
  for route in ('routine','emergency'):
   case=dict(origin_index=row['index'],route=route)
   matches=[]
   for item in prior:
    q=item['receipt']
    if (q.get('scope')=='REGISTERED_GUARDED_ORIGIN_FIXTURE_ONLY'
        and q.get('native_acceptance')=='PASS_REGISTERED_GUARDED_ORIGIN_FIXTURE_ONLY'
        and q.get('production_authorized') is False and q.get('synthetic_only') is False
        and q.get('target_sha256')==plan['target_sha256'] and q.get('target_tree_sha256')==plan['target_tree_sha256']
        and q.get('target_version')==plan['target_version'] and q.get('origin')==row['origin']
        and q.get('origin_zip_sha256')==row['origin_zip_sha256'] and q.get('route')==route
        and q.get('runner_contract_sha256')==plan['runner_contract_sha256']
        and q.get('origin_profile')==row['origin_profile'] and q.get('target_profile')==row['target_profile']
        and q.get('exact_update_committed') is True and q.get('restart_before_commit') is True
        and q.get('automatic_guarded_owner_backup_restore') is True and q.get('guarded_origin_backup_required') is True
        and q.get('business_tables_preserved') is True and q.get('tables_restored')==len(row['origin_profile']['tables'])
        and re.fullmatch(r'[a-f0-9]{64}',q.get('backup_sha256','')) and isinstance(q.get('runtime_environment'),dict)
        and q['runtime_environment'].get('scope')=='DISPOSABLE_UBUNTU_PHP83_MARIADB114'
        and item.get('original_actions_artifact_verified') is True):
     matches.append(item)
   if matches:
    need(len(matches)==1,'DUPLICATE_PRIOR_ROUTE_RECEIPTS')
    item=matches[0]
    reused.append({**case,'status':'REUSED_EXACT_PRIOR_LAB_SCOPE_ONLY','artifact_id':item['artifact_id'],
         'run_id':item['run_id'],'artifact_sha256':item['artifact_sha256'],'receipt_sha256':item['receipt_sha256'],
         'runtime_environment':item['receipt']['runtime_environment']})
   else:cases.append(case)
 return dict(required_cases=cases,reused_cases=reused,production_authorized=False,
             native_acceptance='NOT_RUN_BY_PLANNER',scope='PRIOR_LAB_NOT_CURRENT_HOST')

def original_prior_receipts(run):
 """Read-only official Actions API. No dispatch, rerun or mutation. Only a
 successful prior run of this very workflow may provide reusable receipts."""
 import re,subprocess
 from db_gate import checked_entries
 need(re.fullmatch(r'[1-9][0-9]{0,18}',str(run)),'PRIOR_RUN_ID')
 repo='mobaraki20/SoknaCafeV3'
 def api(path):
  return subprocess.check_output(['gh','api','repos/'+repo+'/'+path],timeout=45)
 data=json.loads(api('actions/runs/'+str(run)))
 need(data['id']==int(run) and data['conclusion']=='success' and data['status']=='completed'
      and ((data['path'].split('@')[0]=='.github/workflows/sokna-public-backup-integrated-http-qa.yml' and data['event']=='workflow_dispatch')
           or (data['path'].split('@')[0]=='.github/workflows/sokna-public-clean-preintegration-qa.yml' and data['event']=='push'))
      and data['head_repository']['full_name'].lower()==repo.lower()
      and data['head_branch']=='qa/local-public-field-ux-20261202','PRIOR_RUN_SCOPE')
 listing=json.loads(api('actions/runs/'+str(run)+'/artifacts?per_page=100'))
 need(listing['total_count']<=100,'PRIOR_ARTIFACT_PAGINATION_REQUIRED')
 out=[]
 for a in listing['artifacts']:
  if not re.fullmatch(r'SOKNA-PUBLIC-registered-transition-[0-9]+-(routine|emergency)-RECEIPT-ONLY',a['name']):continue
  need(a['expired'] is False,'PRIOR_ARTIFACT_EXPIRED_USE_DURABLE_REVIEW')
  raw=api('actions/artifacts/'+str(a['id'])+'/zip');members=checked_entries(raw,'prior-transition-receipt')
  need(set(members)=={'transition-receipt.json'},'PRIOR_RECEIPT_LAYOUT')
  receipt=members['transition-receipt.json']
  out.append(dict(run_id=str(run),artifact_id=str(a['id']),artifact_sha256=b.H(raw),receipt_sha256=b.H(receipt),
     original_actions_artifact_verified=True,receipt=json.loads(receipt)))
 return out

def registered_main(argv):
 import shutil
 p=argparse.ArgumentParser(description='Exact registered Public transition input, no reconstruction')
 p.add_argument('target',type=P);p.add_argument('sha');p.add_argument('receipt',type=P);p.add_argument('receipt_sha')
 p.add_argument('catalog',type=P);p.add_argument('catalog_sha');p.add_argument('build',type=P);p.add_argument('build_sha')
 p.add_argument('--plan',type=P);p.add_argument('--origin-index',type=int);p.add_argument('--out',type=P);p.add_argument('--prior-run-id')
 a=p.parse_args(argv)
 v=registered_input(a.target,a.sha,a.receipt,a.receipt_sha,a.catalog,a.catalog_sha,a.build,a.build_sha)
 if a.plan:
  need(a.origin_index is None and a.out is None,'REGISTERED_PLAN_ONLY')
  prior=original_prior_receipts(a.prior_run_id) if a.prior_run_id else []
  v['case_selection']=registered_cases(v,prior)
  a.plan.write_bytes(b.J(v))
 else:
  need(not a.prior_run_id and a.out is not None and a.origin_index is not None and 0<=a.origin_index<len(v['origins']),'REGISTERED_ORIGIN_SELECTION')
  row=v['origins'][a.origin_index];proof={k:x for k,x in v.items() if k!='origins'}|row
  a.out.mkdir(exist_ok=False)
  dest=a.out/'origin-clean-fixture.zip';shutil.copyfile(a.catalog.parent/row['file'],dest)
  need(b.H(dest.read_bytes())==row['origin_zip_sha256'],'REGISTERED_ORIGIN_COPY_DRIFT')
  (a.out/'origin-receipt.json').write_bytes(b.J(proof))
 print(json.dumps(v,indent=2))


def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('parent',type=P);p.add_argument('bridge',type=P);p.add_argument('exact_pair',type=P);p.add_argument('out',type=P);p.add_argument('--controlled',action='store_true');a=p.parse_args()
 raw=(BASE/'native-qa-plan/current-public-receipt.json').read_bytes();plan=json.loads((BASE/'native-qa-plan/current-native-qa-plan.json').read_bytes())
 prm=parameters(plan,raw,'public');r=json.loads(raw)
 if a.controlled:
  # Select the actual new factory artifact, not a modified 35jv receipt.
  q=json.loads((a.exact_pair/'factory-build-receipt.json').read_bytes())
  need(q['status']=='PENDING_EXACT_FINAL_GATE_NOT_INSTALL' and q['production_authorized'] is False and q['delivery_authorized'] is False and q['source_approved_for_release'] is False,'CONTROLLED_TARGET_SCOPE')
  need(q['checkpoint']=='231hg-35jv-recovered-joint-qa-20261205' and q['source_sha256']=='61aaf66b1cdcd28ef2d336c9f9a872fac93803d02e0fe5a9ed07b97c5bfced6d','CONTROLLED_SOURCE_PIN')
  need(q['clean_sha256']=='5ef2a8395aae5a1529008a1bfd8edb502dcc8e7b6138d794b140a83d75a5fc3b' and q['update_sha256']=='6680fd854b5e2686611d5f209b03b775fa4ca1d94238ab42d8fd686fff0683c9','CONTROLLED_PACKAGE_PINS')
  need(q['target']=='3.0.0-g3.6-workspace.35jw-controlled-operator-20261205' and q['tree']=='f751412868236e0ac34af8585811cfb12034c383646f2aeaacb21654492f5426','CONTROLLED_TARGET_IDENTITY')
  need(q['baselines']==r['supported_baselines'] and q['migrations']==prm['migration_count']==13,'CONTROLLED_ORIGIN_AND_MIGRATIONS')
  prm=dict(prm,clean_file='PUBLIC-35JW-CONTROLLED-CANDIDATE-CLEAN-NOT-INSTALL.zip',update_file='PUBLIC-35JW-CONTROLLED-CANDIDATE-UPDATE-NOT-INSTALL.zip',clean_sha256=q['clean_sha256'],update_sha256=q['update_sha256'],version=q['target'],target_tree_sha256=q['tree'])
 oldraw=a.parent.read_bytes();br=a.bridge.read_bytes()
 need(b.H(oldraw)==r['preintegration_clean_sha256'],'PARENT_SHA');need(b.H(br)==r['foundation_archive_sha256'],'BRIDGE_SHA')
 old=zipmap(oldraw);bridge=zipmap(br);bm=json.loads(bridge['manifest.json']);product={n[8:]:v for n,v in bridge.items() if n.startswith('payload/')}
 need(set(bridge)=={'manifest.json'}|{'payload/'+n for n in product},'BRIDGE_LAYOUT')
 origin={'version':bm['version'],'managed_tree_sha256':b.TREE(product)}
 need(bm['target_managed_tree_sha256']==origin['managed_tree_sha256'],'ORIGIN_TREE')
 need(all(b.managed({n:v})=={n:v} for n,v in product.items()),'ORIGIN_OWNERSHIP')
 need(b.rows(product)==bm['files'],'ORIGIN_FILES')
 target=(a.exact_pair/prm['update_file']).read_bytes();clean=(a.exact_pair/prm['clean_file']).read_bytes()
 need(b.H(target)==prm['update_sha256'] and b.H(clean)==prm['clean_sha256'],'TARGET_SHA')
 target_clean=zipmap(clean);tm=json.loads(zipmap(target)['manifest.json']);need(tm['compatibility']['supported_baselines']==[origin]==r['supported_baselines'],'ORIGIN_ALLOWLIST')
 stable={n:v for n,v in old.items() if b.stable(n)}
 need(len(stable)==r['protected_files'],'PROTECTED_COUNT');need(all(target_clean.get(n)==v for n,v in stable.items()),'PROTECTED_DRIFT')
 migration=lambda d:{n:v for n,v in d.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
 need(migration(product)==migration(target_clean) and len(migration(product))==prm['migration_count'],'SQL_DRIFT')
 need(all(target_clean.get(n)==v for n,v in product.items() if b.recovery(n)),'RECOVERY_DRIFT')
 d=stable|product
 need(not any(b.excluded(n) for n in d),'PRIVATE_STATE')
 d['tools/clean-install-identity-v1.json']=b.J(dict(format='sokna-public-clean-install-identity-v1',component='public-edge',managed_tree_policy=b.POLICY,version=origin['version'],managed_tree_sha256=origin['managed_tree_sha256'],files=b.rows(product),protected_files=b.rows(stable)))
 a.out.mkdir(exist_ok=False);origin_zip=a.out/'origin-clean-fixture.zip';origin_zip.write_bytes(b.pack(d))
 proof=dict(scope='EXACT_ORIGIN_FIXTURE_ONLY',production_authorized=False,origin=origin,origin_zip_sha256=b.H(origin_zip.read_bytes()),origin_managed_files=len(product),protected_files=len(stable),migrations=prm['migration_count'],target_version=prm['version'],target_sha256=prm['update_sha256'],target_tree_sha256=prm['target_tree_sha256'],automatic_first_transition_backup_proven=False,native_acceptance='NOT_RUN')
 (a.out/'origin-receipt.json').write_bytes(b.J(proof));print(json.dumps(proof,indent=2))
if __name__=='__main__':
 if sys.argv[1:2]==['--registered']:registered_main(sys.argv[2:])
 else:main()
