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
if __name__=='__main__':main()
