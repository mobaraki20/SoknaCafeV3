"""Read-only plan validation cases; no product execution."""
import argparse,copy,json,pathlib
from check_native_qa_plan import check
from jsonschema.exceptions import ValidationError

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('plan','schema','local_catalog','public_catalog','local_receipt','bridge','successor'):p.add_argument(n,type=pathlib.Path)
    p.add_argument('--public-receipt',type=pathlib.Path)
    a=p.parse_args();plan=json.loads(a.plan.read_bytes());schema=json.loads(a.schema.read_bytes());raws=[getattr(a,n).read_bytes() for n in ('local_catalog','public_catalog','local_receipt','bridge','successor')]
    if a.public_receipt:raws.append(a.public_receipt.read_bytes())
    result=check(plan,schema,*raws);results=[{'case':'valid_current_plan','result':'PASS'}]
    def reject(name,mutate=None,raw_index=None):
        d=copy.deepcopy(plan);rr=raws.copy()
        if mutate:mutate(d)
        if raw_index is not None:rr[raw_index]+=b'\n'
        try:check(d,schema,*rr)
        except (ValidationError,ValueError):results.append({'case':name,'result':'PASS_REJECTED'})
        else:raise AssertionError(name+' accepted')
    reject('production_flag',lambda d:d.update(production_authorized=True))
    reject('arbitrary_command',lambda d:d['local'].update(command='unregistered'))
    reject('new_repository',lambda d:d.update(repository='different/repository'))
    reject('unknown_profile',lambda d:d['local'].update(clean_profile='unregistered'))
    reject('invented_pass',lambda d:d['local'].update(status='PASS'))
    reject('wrong_clean_sha',lambda d:d['local']['candidate'].update(clean_sha256='0'*64))
    reject('wrong_update_sha',lambda d:d['local']['candidate'].update(update_sha256='0'*64))
    reject('wrong_tree_sha',lambda d:d['local']['candidate'].update(target_tree_sha256='0'*64))
    reject('wrong_migration_count',lambda d:d['local'].update(migration_count=93))
    reject('missing_recovery_case',lambda d:d['local']['update_cases'].pop())
    reject('wrong_recovery_case',lambda d:d['local']['update_cases'][2].update(fault='DATABASE_FORWARD_INTENT'))
    def swap(d):d['local']['origins'][0]['id'],d['local']['origins'][1]['id']='GF','HB'
    reject('swapped_origin_labels',swap)
    reject('missing_public_route',lambda d:d['public']['routes'].pop())
    reject('historical_public_promoted',lambda d:d['public'].update(candidate=copy.deepcopy(d['local']['candidate'])))
    reject('wrong_foundation_origin',lambda d:d['public'].update(foundation_origin='35jt'))
    reject('unreviewed_factory_tools',lambda d:d['factory'].update(tools_commit='0'*40))
    reject('local_catalog_drift',raw_index=0);reject('public_catalog_drift',raw_index=1);reject('receipt_drift',raw_index=2);reject('historical_bridge_drift',raw_index=3);reject('historical_successor_drift',raw_index=4)
    if a.public_receipt:
        reject('public_receipt_drift',raw_index=5)
        reject('wrong_public_sha',lambda d:d['public']['candidate'].update(update_sha256='0'*64))
        reject('wrong_public_tree',lambda d:d['public']['candidate'].update(target_tree_sha256='0'*64))
        reject('missing_public_candidate',lambda d:d['public'].update(candidate=None))
    print(json.dumps({'status':'PASS_PLAN_DATA_TESTS_ONLY','checks':len(results),'cases':results,'valid_plan':result},indent=2,sort_keys=True))
if __name__=='__main__':main()
