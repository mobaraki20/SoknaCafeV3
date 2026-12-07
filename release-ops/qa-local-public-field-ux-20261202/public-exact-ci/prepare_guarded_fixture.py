#!/usr/bin/env python3
"""Use the exact current Public Clean as the guarded owner, with a temporary
metadata-only successor for native QA. No candidate promotion or distribution.
"""
import argparse,json,pathlib,sys
P=pathlib.Path;BASE=P(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'public-35jv-private-pair'))
import build_public_qa_pair as b
sys.path.insert(0,str(BASE/'native-qa-plan'))
from qa_candidate import parameters,zipmap,need

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('exact_pair',type=P);p.add_argument('out',type=P)
 p.add_argument('--clean-file');p.add_argument('--clean-sha256');p.add_argument('--update-file');p.add_argument('--update-sha256')
 p.add_argument('--factory-decision',type=P);p.add_argument('--producer-run-id');a=p.parse_args()
 args=(a.clean_file,a.clean_sha256,a.update_file,a.update_sha256,a.factory_decision,a.producer_run_id)
 explicit=any(args);need(not explicit or all(args),'EXPLICIT_GUARDED_INPUTS_REQUIRED_TOGETHER')
 if explicit:
  import re
  sys.path.insert(0,str(BASE.parent))
  from audit import audit
  for n in (a.clean_file,a.update_file):need(re.fullmatch(r'[A-Za-z0-9_.-]+\.zip',n),'GUARDED_EXACT_FILENAME')
  for pin in (a.clean_sha256,a.update_sha256):need(re.fullmatch(r'[a-f0-9]{64}',pin),'GUARDED_EXACT_SHA')
  need(re.fullmatch(r'[1-9][0-9]{0,18}',a.producer_run_id),'GUARDED_PRODUCER_RUN')
  q=json.loads(a.factory_decision.read_bytes())
  need(q['schema']=='sokna-unified-factory-candidate-final-v1' and q['track']=='registered-candidate'
       and q['factory_validated_same_zip'] is True and q['built_inside_factory'] is True
       and q['production_authorized'] is False and q['operator_package_created'] is False
       and str(q['producer_run_id'])==str(q['factory_gate_run_id'])==a.producer_run_id
       and set(q['candidate_zip_sha256'])=={a.clean_sha256,a.update_sha256},'GUARDED_ORIGINAL_FACTORY_SCOPE')
  cp=a.exact_pair/a.clean_file;up=a.exact_pair/a.update_file
  for path,kind,pin in ((cp,'public-clean',a.clean_sha256),(up,'public-update',a.update_sha256)):
   report=audit(path,expected_kind=kind,expected_sha=pin)
   need(report['static']=='PASS' and report['release_authorized'] is False,'GUARDED_ORIGINAL_PAIR_AUDIT')
  clean=zipmap(cp.read_bytes());m=json.loads(zipmap(up.read_bytes())['manifest.json']);i=json.loads(clean['tools/clean-install-identity-v1.json'])
  need(m['version']==i['version'] and m['target_managed_tree_sha256']==i['managed_tree_sha256'],'GUARDED_EXACT_PAIR_IDENTITY')
  v=dict(clean_file=a.clean_file,update_file=a.update_file,clean_sha256=a.clean_sha256,update_sha256=a.update_sha256,
         version=i['version'],target_tree_sha256=i['managed_tree_sha256'],
         migration_count=sum(n.startswith('database/migrations/') and n.endswith('.sql') for n in clean))
 else:
  raw=(BASE/'native-qa-plan/current-public-receipt.json').read_bytes();plan=json.loads((BASE/'native-qa-plan/current-native-qa-plan.json').read_bytes());v=parameters(plan,raw,'public')
 cr=(a.exact_pair/v['clean_file']).read_bytes();ur=(a.exact_pair/v['update_file']).read_bytes()
 need(b.H(cr)==v['clean_sha256'] and b.H(ur)==v['update_sha256'],'EXACT_INPUT_SHA')
 clean=zipmap(cr);managed=b.managed(clean);identity=json.loads(clean['tools/clean-install-identity-v1.json'])
 origin={'version':v['version'],'managed_tree_sha256':b.TREE(managed)}
 need(identity['managed_tree_sha256']==v['target_tree_sha256']==origin['managed_tree_sha256'] and identity['version']==origin['version'],'EXACT_ORIGIN_IDENTITY')
 need(managed=={n[8:]:x for n,x in zipmap(ur).items() if n.startswith('payload/')},'EXACT_PAIR_PARITY')
 # A synthetic version only, never registered or distributed as a product.
 target='0.0.0-workspace.99999999qa-fixture-only';rid='sokna-disposable-native-qa-successor'
 d=dict(managed);d['VERSION.txt']=(target+'\n').encode()
 n='src/Update/emergency-owner-v1.json';o=json.loads(d[n]);o['release_version']=target;need(o['sha256']==b.H(d['src/Update/EmergencyOwnerCandidate.php']),'OWNER_PIN');d[n]=b.J(o)
 n='resources/build-provenance.json';p=json.loads(d[n]);p.update(version=target,release_set_id=rid,classification='QUARANTINED_EXACT_CANDIDATE',scope='Disposable exact-source guarded-owner fixture only',production_host_install_verified=False,target_host_install_verified=False,installed_host_accepted=False,full_business_acceptance=False,operator_warning='NOT INSTALL; never distribute synthetic fixture');d[n]=b.J(p)
 n='resources/release-identity-v1.json';i=json.loads(d[n]);ex=set(i['source']['digest_excludes']);i.update(version=target,release_set_id=rid);i['baseline']['source_versions']=[origin['version']];i['source'].update(canonical_tree_sha256=b.CANON(d,ex),managed_file_count=len(d),canonical_file_count=len(set(d)-ex));d[n]=b.J(i)
 changed={n for n in d if d[n]!=managed[n]};need(changed=={'VERSION.txt','src/Update/emergency-owner-v1.json','resources/build-provenance.json','resources/release-identity-v1.json'},'FUNCTIONAL_DRIFT')
 need(all(d[n]==managed[n] for n in d if b.recovery(n) or n.startswith('database/migrations/')),'RECOVERY_OR_SQL_DRIFT')
 m=dict(format='sokna-component-package-v1',schema_version=1,component='public-edge',version=target,contracts=dict(local_public_contract=1,public_managed_tree_policy=b.POLICY),compatibility=dict(supported_baselines=[origin]),target_managed_tree_sha256=b.TREE(d),files=b.rows(d),qualification='QA_ONLY_NOT_INSTALL')
 out=b.pack({'manifest.json':b.J(m),**{'payload/'+n:x for n,x in d.items()}})
 a.out.mkdir(exist_ok=False);(a.out/'origin-clean-fixture.zip').write_bytes(cr);(a.out/'guarded-fixture-update.zip').write_bytes(out)
 proof=dict(scope='GUARDED_CURRENT_OWNER_FIXTURE_ONLY',production_authorized=False,origin=origin,origin_zip_sha256=b.H(cr),origin_managed_files=len(managed),protected_files=len(identity['protected_files']),migrations=v['migration_count'],target_version=target,target_sha256=b.H(out),target_tree_sha256=b.TREE(d),target_file='guarded-fixture-update.zip',metadata_only_changes=sorted(changed),automatic_first_transition_backup_proven=False,native_acceptance='NOT_RUN')
 if explicit:
  proof.update(explicit_guarded_origin=True,original_factory_decision_sha256=b.H(a.factory_decision.read_bytes()),original_producer_run_id=a.producer_run_id,original_update_sha256=a.update_sha256)
 (a.out/'origin-receipt.json').write_bytes(b.J(proof));print(json.dumps(proof,indent=2))
if __name__=='__main__':main()
