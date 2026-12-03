#!/usr/bin/env python3
"""Read-only data consistency check. No CI dispatch, execution, or release approval.
Uses the existing source catalogs and build receipt; does not replace factory admission.
"""
import argparse, hashlib, io, json, pathlib, zipfile
from jsonschema import Draft202012Validator

H=lambda raw:hashlib.sha256(raw).hexdigest()

def check(plan, schema, local_catalog_raw, public_catalog_raw, local_receipt_raw, bridge_raw, successor_raw, public_receipt_raw=None):
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(plan)
    def need(ok,reason):
        if not ok: raise ValueError(reason)
    for side,raw in [('local',local_catalog_raw),('public',public_catalog_raw)]:
        c=json.loads(raw);p=plan[side]
        need(H(raw)==p['source_catalog_sha256'],side+': SOURCE_CATALOG_SHA_MISMATCH')
        need(c['side']==side and c['production_authorized'] is False,side+': WRONG_CATALOG_SCOPE')
        need(len(c['files'])==p['source_file_count'],side+': SOURCE_FILE_COUNT_MISMATCH')
        need(sum(n.startswith('database/migrations/') and n.endswith('.sql') for n in c['files'])==p['migration_count'],side+': MIGRATION_COUNT_MISMATCH')
    r=json.loads(local_receipt_raw);l=plan['local'];c=l['candidate']
    need(H(local_receipt_raw)==c['source_receipt_sha256'],'LOCAL_BUILD_RECEIPT_SHA_MISMATCH')
    need(r['production_authorized'] is False and r['operator_install_allowed'] is False,'LOCAL_WRONG_RECEIPT_SCOPE')
    need(r['local_source_pins_sha256']==l['source_catalog_sha256'] and r['public_source_pins_sha256']==plan['public']['source_catalog_sha256'],'BUILD_RECEIPT_SOURCE_MISMATCH')
    need(r['version']==c['version'] and r['target_tree_sha256']==c['target_tree_sha256'] and r['managed_files']==l['source_file_count'] and r['migrations']==l['migration_count'],'LOCAL_TARGET_IDENTITY_MISMATCH')
    packs=r['packages'];clean=[v for n,v in packs.items() if '-CLEAN-WEB-' in n];update=[v for n,v in packs.items() if '-UPDATE-' in n]
    need(clean==[c['clean_sha256']] and update==[c['update_sha256']] and r['exact_clean_equals_update_inner_web'] is True,'LOCAL_EXACT_PAIR_MISMATCH')
    need({x['id'] for x in l['origins']}=={'HB','GF'} and [x['identity'] for x in l['origins']]==[x['local'] for x in r['supported_baselines']] and all(('.231'+x['id'].lower()+'-') in x['identity']['version'] for x in l['origins']),'LOCAL_ORIGIN_IDENTITY_MISMATCH')
    expected={('HB','none'),('HB','APACHE_STOPPED'),('HB','POINTER_SWITCHED'),('GF','none'),('GF','APACHE_STOPPED'),('GF','DATABASE_FORWARD_INTENT')}
    need({(x['origin'],x['fault']) for x in l['update_cases']}==expected,'LOCAL_REQUIRED_CASE_MISMATCH')
    need(set(plan['public']['routes'])=={'routine','emergency'},'PUBLIC_REQUIRED_ROUTE_MISMATCH')
    need(H(bridge_raw)==plan['public']['historical_bridge_sha256'] and H(successor_raw)==plan['public']['historical_successor_sha256'],'HISTORICAL_FOUNDATION_SHA_MISMATCH')
    with zipfile.ZipFile(io.BytesIO(bridge_raw)) as z: bridge=json.loads(z.read('manifest.json'))
    with zipfile.ZipFile(io.BytesIO(successor_raw)) as z: successor=json.loads(z.read('manifest.json'))
    origins=bridge['compatibility']['supported_baselines']
    need(len(origins)==1 and ('.'+plan['public']['foundation_origin']+'-') in origins[0]['version'],'HISTORICAL_FOUNDATION_ORIGIN_MISMATCH')
    need(successor['compatibility']['supported_baselines']==[{'version':bridge['version'],'managed_tree_sha256':bridge['target_managed_tree_sha256']}],'HISTORICAL_FOUNDATION_CHAIN_MISMATCH')
    need(plan['factory']['tools_commit']=='72736365c9cd857bb8e6d0a40b89ec5433bf30a0','FACTORY_TOOLS_NOT_REVIEWED')
    pc=plan['public']['candidate']; pub=plan['public']
    if pc is None:
        need(public_receipt_raw is None,'PUBLIC_RECEIPT_WITHOUT_CANDIDATE')
        public_status='NOT_BUILT'
    else:
        need(public_receipt_raw is not None,'PUBLIC_BUILD_RECEIPT_REQUIRED')
        need(H(public_receipt_raw)==pc['source_receipt_sha256'],'PUBLIC_BUILD_RECEIPT_SHA_MISMATCH')
        pr=json.loads(public_receipt_raw)
        need(pr['production_authorized'] is False and pr['native_acceptance']=='NOT_RUN','PUBLIC_WRONG_RECEIPT_SCOPE')
        need(pr['source_pins_sha256']==pub['source_catalog_sha256'],'PUBLIC_SOURCE_MISMATCH')
        need(pr['foundation_archive_sha256']==pub['historical_bridge_sha256'],'PUBLIC_FOUNDATION_MISMATCH')
        need(pr['version']==pc['version'] and pr['target_tree_sha256']==pc['target_tree_sha256'] and pr['migrations']==pub['migration_count'],'PUBLIC_TARGET_IDENTITY_MISMATCH')
        need(pr['managed_files']+pr['protected_files']==pub['source_file_count'],'PUBLIC_FILE_COUNT_MISMATCH')
        need(pr['supported_baselines']==[{'version':bridge['version'],'managed_tree_sha256':bridge['target_managed_tree_sha256']}],'PUBLIC_ORIGIN_IDENTITY_MISMATCH')
        clean=[v for n,v in pr['packages'].items() if '-CLEAN-' in n];update=[v for n,v in pr['packages'].items() if '-UPDATE-' in n]
        need(clean==[pc['clean_sha256']] and update==[pc['update_sha256']] and pr['exact_clean_update_managed_parity'] is True,'PUBLIC_EXACT_PAIR_MISMATCH')
        need(pc['clean_sha256'] not in (pub['historical_bridge_sha256'],pub['historical_successor_sha256']) and pc['update_sha256'] not in (pub['historical_bridge_sha256'],pub['historical_successor_sha256']),'HISTORICAL_PUBLIC_PROMOTED')
        public_status='QA_CANDIDATE_PINNED_NOT_NATIVE_QUALIFIED'
    return {'status':'PASS_PLAN_DATA_CONSISTENCY_ONLY','local_candidate_identity_checked':True,'public_candidate':public_status,'local_case_count':6,'public_route_count':2,'native_tests_executed':False,'factory_workflow_executed':False,'production_authorized':False}

def main():
    a=argparse.ArgumentParser(description=__doc__)
    for n in ('plan','schema','local_catalog','public_catalog','local_receipt','bridge','successor'): a.add_argument(n,type=pathlib.Path)
    a.add_argument('--public-receipt',type=pathlib.Path)
    x=a.parse_args()
    result=check(json.loads(x.plan.read_bytes()),json.loads(x.schema.read_bytes()),x.local_catalog.read_bytes(),x.public_catalog.read_bytes(),x.local_receipt.read_bytes(),x.bridge.read_bytes(),x.successor.read_bytes(),x.public_receipt.read_bytes() if x.public_receipt else None)
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':main()
