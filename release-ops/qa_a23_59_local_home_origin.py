"""Reuse exact factory artifacts for a new Local QA identity and a verified GF origin.
No product-code changes, no installable publication, no live host actions."""
import copy,json,os,pathlib,sys
from qa_a23_59_paired_producer import H,J,TREE,CANON,read,pack,sql
P=pathlib.Path
PREV_CLEAN='7997d37a6fb8349da0a12b5ab1ed1a4e319f25f2f0cce8e894e38a1320474e2a'
PREV_UPDATE='658d5ea29e3758e724fc0b0e8df8b4374de2af33e58128d59579adc7cc25d09a'
GF='5cbff0e01129ae2c3bc2d4c3b5d55e5a42157f036923c95bbdeafbcf4424ecda'
GF_TREE='490820289c26865a82485fff0760203d0201052cae143a010a55b877082c3e36'
SOURCE='c695712e97d9c0c38abf7531c49ea0e898bbe752be506a12d478c97f95b42f83'
VERSION='3.0.0-g6.2-workspace.231gw-a23-59-followup-qa-20261202'
RID='sokna-local-231gw-a23-59-followup-qa-20261202'
ART='SOKNA-A23-59-231GW-HOME-CAFE-LOCAL-FACTORY-QA-NOT-INSTALL'
def main():
 assert __debug__ and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
 prev,origin,out=map(P,sys.argv[1:])
 oc=(prev/'LOCAL-231GV-CLEAN-WEB-QA-NOT-INSTALL.zip').read_bytes()
 ou=(prev/'LOCAL-231GV-UPDATE-QA-NOT-INSTALL.zip').read_bytes()
 assert H(oc)==PREV_CLEAN and H(ou)==PREV_UPDATE
 contract=json.loads((prev/'candidate-contract.json').read_text())
 assert contract['source_authority']['source_sha256']==SOURCE and not contract['production_authorized'] and not contract['delivery_authorized']
 assert {x['sha256'] for x in contract['packages']}=={PREV_CLEAN,PREV_UPDATE}
 old=read(oc);outer=read(ou);assert outer['artifacts/local/web.zip']==oc
 m=json.loads(outer['release-set.json']);before=copy.deepcopy(m)
 assert not m['for_install'] and not m['production_pass'] and m['signature'] is None
 gf=(origin/'SOKNA-LOCAL-231GF-CONTROLLED-HOME-CANARY.zip').read_bytes();assert H(gf)==GF
 gh=json.loads((origin/'home-canary-receipt.json').read_text());assert gh['package_sha256']==GF and gh['scope']=='HOME_ONLY' and not gh['cafe_production_approved']
 go=read(gf);gm=json.loads(go['release-set.json']);gd=read(go['artifacts/local/web.zip']);g=gm['targets']['local']
 assert TREE(gd)==g['managed_tree_sha256']==GF_TREE and g['managed_files']==len(gd)==624
 assert g['version']=='3.0.0-g6.2-workspace.231gf-checkpoint46-qa' and g['migration_head']=='0093_bundle_distribution_provenance'
 assert g['schema_fingerprint']=='migration-ledger-sha256-v1:8e9a6b529c19fe238cec877c1214f3f1b23a2ddd37c5463a45eb9fe5385edf88'
 assert len(sql(gd))==93 and len(sql(old))==94 and all(sql(old).get(n)==v for n,v in sql(gd).items())
 assert set(sql(old))-set(sql(gd))=={'database/migrations/0094_item_sale_discount.sql'} and set(gd)<=set(old)
 assert g['migration_head'] in m['database']['local']['migration_dag']
 assert not any(b['local']['version']==g['version'] for b in m['supported_baselines'])
 m['supported_baselines'].append({'local':copy.deepcopy(g)})
 d=old.copy();d['VERSION.txt']=(VERSION+'\n').encode()
 ident=json.loads(old['resources/release-identity-v1.json']);ex=set(ident['source']['digest_excludes'])
 assert CANON(old,ex)==ident['source']['canonical_tree_sha256']
 ident.update(version=VERSION,release_set_id=RID)
 ident['source'].update(canonical_tree_sha256=CANON(d,ex),source_ref='SHA256:'+SOURCE+' A23-59 exact source; 231gw unique QA identity')
 d['resources/release-identity-v1.json']=J(ident)
 prov=json.loads(old['resources/build-provenance.json']);prov.update(version=VERSION,release_set_id=RID,scope='Same tested A23-59 product bytes; new QA identity and exact 231gf home origin admission; not installable')
 d['resources/build-provenance.json']=J(prov)
 assert CANON(d,ex)==ident['source']['canonical_tree_sha256']
 assert set(d)==set(old) and {n for n in d if d[n]!=old[n]}=={'VERSION.txt','resources/release-identity-v1.json','resources/build-provenance.json'} and sql(d)==sql(old)
 clean=pack(d);m['targets']['local'].update(version=VERSION,release_id=RID,managed_tree_sha256=TREE(d));m['artifacts']['local-web'].update(sha256=H(clean),size_bytes=len(clean))
 m.update(release_set_id=RID,sequence=202612020002)
 m['qa_notes'].update(scope='231gw exact QA candidate, home GF origin added, cafe GK preserved; native update qualification and field acceptance pending',prior_candidate_sha256=PREV_UPDATE,home_origin_sha256=GF)
 assert m['supported_baselines'][:-1]==before['supported_baselines'] and all(m[k]==before[k] for k in ('requirements','database','recovery','install_plan','pre_update_backup_policy','mutation_policy','compatibility','qualification','status','signature','for_install','production_pass'))
 update=pack({'artifacts/local/web.zip':clean,'release-set.json':J(m)})
 assert read(update)['artifacts/local/web.zip']==clean
 files={'LOCAL-231GW-CLEAN-WEB-QA-NOT-INSTALL.zip':clean,'LOCAL-231GW-UPDATE-QA-NOT-INSTALL.zip':update}
 out.mkdir(parents=True,exist_ok=False)
 for n,b in files.items():(out/n).write_bytes(b)
 packages=[{'file':n,'sha256':H(b),'kind':'local-'+('clean' if 'CLEAN' in n else 'update'),'component':'local','version':VERSION} for n,b in files.items()]
 receipt={'status':'PASS_EXACT_SOURCE_PROJECTION_QA_ONLY','component':'local','source_sha256':SOURCE,'parent_candidate_sha256':PREV_UPDATE,'source_files':len(d),'managed_tree_sha256':TREE(d),'functional_changed_paths':[],'metadata_delta':sorted(n for n in d if d[n]!=old[n]),'migration_count':94,'previous_sql_unchanged':True,'home_origin':g,'home_origin_sha256':GF,'home_origin_reference_verified':True,'actual_home_managed_tree_verified':False,'native_update_qualified':False,'packages':packages,'source_approved':False,'operator_package_created':False,'production_authorized':False,'delivery_authorized':False,'windows_policy':'KEEP','version_registry_reserved':False}
 b=J(receipt);(out/'producer-receipt.json').write_bytes(b)
 (out/'candidate-contract.json').write_bytes(J({'schema':'sokna-candidate-contract-v1','component':'local','producer':{'run_id':'same_run','artifact':ART},'source_authority':{'approved_checkpoint':'A23-59-231GW-EXACT-ORIGIN-QA-CANDIDATE-ONLY','source_sha256':SOURCE},'packages':packages,'supporting_files':[{'file':'producer-receipt.json','sha256':H(b)}],'production_authorized':False,'delivery_authorized':False}))
 print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
