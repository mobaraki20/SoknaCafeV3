#!/usr/bin/env python3
"""One read-only QA input reader for Workspace and existing native runners.
No deployment, no free-form commands, no package construction or authorization.
"""
import argparse, hashlib, io, json, pathlib, re, zipfile
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
def need(condition, reason):
    if not condition: raise ValueError(reason)
def sha(s): return isinstance(s,str) and re.fullmatch(r'[0-9a-f]{64}',s) is not None
def name(s): return isinstance(s,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,199}\.zip',s) is not None
def version(s): return isinstance(s,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,179}',s) is not None

def parameters(plan, receipt_raw, side):
    need(side in ('local','public'),'UNKNOWN_COMPONENT')
    need(plan['schema']=='sokna-native-qa-plan-v1' and plan['repository']=='mobaraki20/SoknaCafeV3' and plan['production_authorized'] is False,'PLAN_SCOPE')
    p=plan[side]; c=p['candidate'];need(isinstance(c,dict),'CANDIDATE_REQUIRED')
    need(set(c)=={'version','source_receipt_sha256','target_tree_sha256','clean_sha256','update_sha256'},'CANDIDATE_FIELDS')
    need(all(sha(c[k]) for k in c if k!='version') and version(c['version']),'CANDIDATE_IDENTITY')
    need(H(receipt_raw)==c['source_receipt_sha256'],'RECEIPT_SHA')
    r=json.loads(receipt_raw)
    need(r['production_authorized'] is False and r['native_acceptance']=='NOT_RUN','RECEIPT_SCOPE')
    need(r['version']==c['version'] and r['target_tree_sha256']==c['target_tree_sha256'] and r['migrations']==p['migration_count'],'RECEIPT_IDENTITY')
    need(type(p['migration_count']) is int and 1<=p['migration_count']<=10000,'MIGRATION_COUNT')
    need(r['local_source_pins_sha256' if side=='local' else 'source_pins_sha256']==p['source_catalog_sha256'],'SOURCE_CATALOG')
    packs=r['packages'];need(len(packs)==2 and all(name(n) and sha(h) for n,h in packs.items()),'PACKAGES')
    clean=[n for n,h in packs.items() if h==c['clean_sha256'] and '-CLEAN-' in n]
    update=[n for n,h in packs.items() if h==c['update_sha256'] and '-UPDATE-' in n]
    need(len(clean)==len(update)==1 and clean[0]!=update[0],'PAIR_IDENTITY')
    need(all(n.startswith(side.upper()+'-') for n in packs),'PAIR_COMPONENT')
    if side=='local':
        need(p['clean_profile']=='local-clean-windows' and p['update_profile']=='local-update-windows','LOCAL_PROFILE')
        need(r['operator_install_allowed'] is False and r['exact_clean_equals_update_inner_web'] is True,'LOCAL_SCOPE')
    else:
        need(p['update_profile']=='public-integrated-backup' and p['foundation_profile']=='public-foundation' and set(p['routes'])=={'routine','emergency'},'PUBLIC_PROFILE')
        need(r['exact_clean_update_managed_parity'] is True,'PUBLIC_PARITY')
    return dict(component=side,version=c['version'],clean_file=clean[0],update_file=update[0],clean_sha256=c['clean_sha256'],update_sha256=c['update_sha256'],migration_count=p['migration_count'],target_tree_sha256=c['target_tree_sha256'],source_catalog_sha256=p['source_catalog_sha256'],production_authorized=False)

def replay_parameters(data, receipt_raw):
    need(set(data)=={'artifact','file','run_id','sha256'},'REPLAY_FIELDS')
    need(type(data['run_id']) is int and 0<data['run_id']<10**19,'REPLAY_RUN')
    need(isinstance(data['artifact'],str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,199}',data['artifact']) is not None,'REPLAY_ARTIFACT')
    need(name(data['file']) and sha(data['sha256']) and data['sha256']==json.loads(receipt_raw)['source_parent_sha256'],'REPLAY_PARENT')
    return dict(parent_run_id=data['run_id'],parent_artifact=data['artifact'],parent_file=data['file'])

def zipmap(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist();need(len(infos)<=10000 and sum(i.file_size for i in infos)<=3*1024**3,'ZIP_LIMIT')
        names=[i.filename for i in infos];need(len(names)==len(set(names)),'ZIP_DUPLICATE')
        for i in infos:
            n=i.filename;need(not n.startswith('/') and '\\' not in n and not re.match(r'^[A-Za-z]:',n) and all(x not in ('','.','..') for x in n.rstrip('/').split('/')) and (i.external_attr>>16)&0o170000!=0o120000,'ZIP_PATH')
        need(z.testzip() is None,'ZIP_CRC')
        return {i.filename:z.read(i) for i in infos if not i.is_dir()}

def tree(files):return H(''.join(n+'\0'+H(b)+'\n' for n,b in sorted(files.items())).encode())
def verify_workspace(plan,receipt_raw,side,catalog_raw,folder):
    p=parameters(plan,receipt_raw,side);r=json.loads(receipt_raw);catalog=json.loads(catalog_raw)
    need(H(catalog_raw)==p['source_catalog_sha256'] and catalog['side']==side and catalog['production_authorized'] is False,'CATALOG_SCOPE')
    cr=(folder/p['clean_file']).read_bytes();ur=(folder/p['update_file']).read_bytes()
    need(H(cr)==p['clean_sha256'] and H(ur)==p['update_sha256'],'PACKAGE_SHA')
    clean=zipmap(cr);outer=zipmap(ur)
    if side=='local':
        need(set(outer)=={'release-set.json','artifacts/local/web.zip'} and outer['artifacts/local/web.zip']==cr,'LOCAL_EXACT_PARITY')
        m=json.loads(outer['release-set.json']);t=m['targets']['local'];managed=clean
        need(m['for_install'] is False and m['production_pass'] is False and t['version']==p['version'] and t['managed_tree_sha256']==p['target_tree_sha256'],'LOCAL_TARGET')
        need(m['supported_baselines']==r['supported_baselines'],'LOCAL_ORIGIN')
        source_files=clean
        allowed_meta={'VERSION.txt','resources/release-identity-v1.json','resources/build-provenance.json','resources/SHARED_STAFF_UI_MANIFEST.json'}
    else:
        m=json.loads(outer['manifest.json']);managed={n[8:]:b for n,b in outer.items() if n.startswith('payload/')}
        need(set(outer)=={'manifest.json'}|{'payload/'+n for n in managed},'PUBLIC_LAYOUT')
        i=json.loads(clean['tools/clean-install-identity-v1.json']);source_files={n:b for n,b in clean.items() if n!='tools/clean-install-identity-v1.json'}
        need(m['version']==i['version']==p['version'] and m['target_managed_tree_sha256']==i['managed_tree_sha256']==p['target_tree_sha256'],'PUBLIC_TARGET')
        need(m['compatibility']['supported_baselines']==r['supported_baselines'],'PUBLIC_ORIGIN')
        need(all(clean.get(n)==b for n,b in managed.items()),'PUBLIC_EXACT_PARITY')
        rows=lambda d:{n:(H(b),len(b)) for n,b in d.items()}
        declared=lambda a:{x['path']:(x['sha256'],x['size']) for x in a}
        protected={n:b for n,b in source_files.items() if n not in managed}
        need(rows(managed)==declared(m['files'])==declared(i['files']) and rows(protected)==declared(i['protected_files']),'PUBLIC_MANIFEST')
        need(len(protected)==r['protected_files'],'PUBLIC_PROTECTED_COUNT')
        allowed_meta={'VERSION.txt','resources/release-identity-v1.json','resources/build-provenance.json','resources/SHARED_STAFF_UI_MANIFEST.json','src/Update/emergency-owner-v1.json'}
    need(set(source_files)==set(catalog['files']) and len(source_files)==plan[side]['source_file_count'],'SOURCE_INVENTORY')
    need({n for n,b in source_files.items() if H(b)!=catalog['files'][n]}==set(r['metadata_changes'])==allowed_meta,'SOURCE_BYTE_DRIFT')
    need(tree(managed)==p['target_tree_sha256'] and len(managed)==r['managed_files'],'MANAGED_TREE')
    need(sum(n.startswith('database/migrations/') and n.endswith('.sql') for n in managed)==p['migration_count'],'MIGRATION_LEDGER')
    need(clean['VERSION.txt'].decode().strip()==p['version'],'VERSION')
    need(H(clean['resources/SHARED_STAFF_UI_MANIFEST.json'])==r['shared_manifest_sha256'],'SHARED_UI')
    return {**p,'status':'PASS_WORKSPACE_EXACT_PAIR_ONLY','managed_files':len(managed),'source_files':len(source_files),'source_bytes_preserved_except_metadata':True,'shared_manifest_sha256':r['shared_manifest_sha256'],'native_acceptance':'NOT_INFERRED','factory_workflow_executed':False}

def review_local_dossier(raw, dossier_sha, maintenance_version, engine_sha, supervisor_sha, case_plan_raw=None, case_plan_sha=None):
    """Classify archived Local component evidence; never select or start CI jobs.

    Trust only an independently pinned dossier. The previous runner plan and all
    installation/qualification gates remain unchanged.
    """
    need(all(sha(x) for x in (dossier_sha, engine_sha, supervisor_sha)) and version(maintenance_version), 'REVIEW_IDENTITY')
    need(H(raw)==dossier_sha, 'REVIEW_DOSSIER_SHA')
    files=zipmap(raw); manifest=json.loads(files['DELIVERY-MANIFEST.json'])
    need(manifest['format']=='sokna-QA-delivery-inventory-v1' and manifest['component']=='local-update'
         and all(manifest[k] is False for k in ('operator_package_created','production_authorized','actual_panel_activation_tested')), 'REVIEW_DOSSIER_SCOPE')
    declared=manifest['files']
    need(set(files)==set(declared)|{'DELIVERY-MANIFEST.json'} and all(H(files[n])==v['sha256'] and len(files[n])==v['bytes'] for n,v in declared.items()), 'REVIEW_DOSSIER_MEMBERS')
    candidate=[n for n in declared if n.startswith('candidate/')]
    need(len(candidate)==1 and H(files[candidate[0]])==manifest['candidate_sha256'], 'REVIEW_CANDIDATE')
    outer=zipmap(files[candidate[0]]); m=json.loads(outer['release-set.json'])
    need(m['status']=='QA_ONLY_NOT_INSTALL' and m['for_install'] is False and m['production_pass'] is False and m['signature'] is None
         and H(outer['artifacts/local/web.zip'])==manifest['web_sha256'], 'REVIEW_QUARANTINE')
    target=m['targets']['local']; origins={x['local']['managed_tree_sha256']:x['local'] for x in m['supported_baselines']}
    need(len(origins)==len(m['supported_baselines']), 'REVIEW_BASELINE_DUPLICATE')
    web=zipmap(outer['artifacts/local/web.zip'])
    migration_ids=sorted(P(n).stem for n in web if n.startswith('database/migrations/') and n.endswith('.sql'))
    need(migration_ids and migration_ids[-1]==target['migration_head'],'REVIEW_TARGET_LEDGER')
    target_count=len(migration_ids)
    need((case_plan_raw is None)==(case_plan_sha is None),'REVIEW_CASE_PLAN_PIN_REQUIRED')
    requested=None
    if case_plan_raw is not None:
        need(sha(case_plan_sha) and H(case_plan_raw)==case_plan_sha,'REVIEW_CASE_PLAN_SHA')
        plan=json.loads(case_plan_raw);l=plan['local'];candidate=l['candidate']
        need(plan['schema']=='sokna-native-qa-plan-v1' and plan['production_authorized'] is False
             and plan['execution_scope']=='DISPOSABLE_QA_ONLY' and plan['repository']=='mobaraki20/SoknaCafeV3','REVIEW_PLAN_SCOPE')
        need(candidate['update_sha256']==manifest['candidate_sha256'] and candidate['clean_sha256']==manifest['web_sha256']
             and candidate['target_tree_sha256']==target['managed_tree_sha256'] and candidate['version']==target['version']
             and l['migration_count']==target_count,'REVIEW_PLAN_TARGET')
        ids={x['id']:x['identity'] for x in l['origins']}
        need(len(ids)==len(l['origins'])==len(origins) and list(ids.values())==[x['local'] for x in m['supported_baselines']],'REVIEW_PLAN_ORIGINS')
        requested={}
        for row in l['update_cases']:
            ident=ids[row['origin']];fault=row['fault']
            need(fault in ('none','APACHE_STOPPED','POINTER_SWITCHED','DATABASE_FORWARD_INTENT'),'REVIEW_CASE_UNSUPPORTED')
            key=(ident['managed_tree_sha256'],fault);need(key not in requested,'REVIEW_CASE_DUPLICATE')
            requested[key]=dict(origin=ident,fault=fault)
        need(all((k,'none') in requested for k in origins),'REVIEW_ALL_ORIGINS_NORMAL_REQUIRED')
    rows=[]; seen=set()
    for e in json.loads(files['review/evidence-index.json']):
        # Legacy scope names remain readable, but version and identity are read
        # from the actual receipts rather than used as a selection key.
        if e['scope']!='exact_component_bridge' and not re.fullmatch(r'exact_[0-9]+_(?:bridge|historical_fault)',e['scope']): continue
        need(e['path'] in declared and e['sha256']==declared[e['path']]['sha256'] and type(e['run_id']) is int and e['run_id']>0
             and type(e['artifact_id']) is int and e['artifact_id']>0, 'REVIEW_EVIDENCE_IDENTITY')
        proof=zipmap(files[e['path']]); r=json.loads(proof['matrix-receipt.json']); s=json.loads(proof['maintenance-source-receipt.json']); q=json.loads(proof['quarantine-admission-receipt.json'])
        origin=origins.get(r['origin_tree_sha256']); key=(r['origin_tree_sha256'],r['fault'],s['maintenance_version'],s.get('fixed_engine_sha256'),s.get('fixed_supervisor_sha256'))
        need(key not in seen and origin is not None, 'REVIEW_ORIGIN_OR_DUPLICATE')
        seen.add(key)
        need(r['fault'] in ('none','APACHE_STOPPED','POINTER_SWITCHED','DATABASE_FORWARD_INTENT'), 'REVIEW_UNREGISTERED_CASE')
        forward=r['fault']!='APACHE_STOPPED'
        # The exact prior rollback receipt is preserved; numeric migration IDs
        # need not equal counts for future catalogs. Do not infer a future
        # origin ledger count from its migration_head string.
        need(r['phase']==('COMMITTED' if forward else 'RECOVERED_TO_PREVIOUS_SLOT')
             and type(r['migrations']) is int and 0<r['migrations']<=target_count
             and (not forward or r['migrations']==target_count), 'REVIEW_PHASE_OR_LEDGER')
        need(re.fullmatch(r'\d+\.\d+\.\d+',s['maintenance_version']), 'REVIEW_SCOPE_VERSION')
        need(r['status']=='PASS' and r['candidate_sha256']==q['package_sha256']==manifest['candidate_sha256']
             and r['target_tree_sha256']==target['managed_tree_sha256'] and q['origin']==origin['version']
             and q['status']=='PASS' and all(r[k] is True for k in ('disposable_only','independent_restore','component_bridge_only','account_rows_unchanged','restored_account_rows_unchanged','quarantine_stage_rejected'))
             and all(r[k] is False for k in ('archive_origin_only','distribution_authorized','actual_panel_activation_tested','package_admission_tested'))
             and q['preflight_only'] is True and q['stage_rejected'] is True and q['stage_or_sequence_created'] is False
             and q['actual_panel_activation_tested'] is False and q['distribution_authorized'] is False
             and s['exact_source_bytes'] is True and s['actual_host'] is False and s['distribution_authorized'] is False
             and sha(r['backup_sha256']), 'REVIEW_EVIDENCE_SCOPE')
        exact=(s['maintenance_version']==maintenance_version and s.get('fixed_engine_sha256')==engine_sha
               and s.get('fixed_supervisor_sha256')==supervisor_sha and s.get('fixed_pair_input_verified') is True
               and s['published_exe_binary_tested'] is True)
        rows.append(dict(origin=r['origin'],origin_identity=origin, fault=r['fault'], maintenance_version=s['maintenance_version'],
                         engine_sha256=s.get('fixed_engine_sha256'),supervisor_sha256=s.get('fixed_supervisor_sha256'),
                         phase=r['phase'], migrations=r['migrations'], run_id=e['run_id'], artifact_id=e['artifact_id'],
                         evidence_sha256=e['sha256'], disposition='REUSE_EXACT_COMPONENT_ONLY' if exact else 'HISTORICAL_ONLY',
                         rollback_ledger_count_independently_rechecked=False if not forward else None,
                         positive_panel_proven=False))
    need(bool(rows), 'REVIEW_NO_COMPONENT_EVIDENCE')
    if requested is None:
        # Prior exact case scope is known; only the cases in a separately
        # approved plan can define a new required test matrix.
        cases=None
    else:
        cases=[]
        for key,row in requested.items():
            matches=[r for r in rows if (r['origin_identity']['managed_tree_sha256'],r['fault'])==key and r['disposition']=='REUSE_EXACT_COMPONENT_ONLY']
            # Pre-DB recovery count requires independent origin ledger proof
            # before a case can be removed from a new matrix.
            reuse=len(matches)==1 and row['fault']!='APACHE_STOPPED'
            cases.append({**row,'disposition':'REUSE_EXACT_COMPONENT_ONLY' if reuse else 'REQUIRED_ORIGIN_LEDGER_OR_NATIVE_EVIDENCE',
                          'prior_artifact_id':matches[0]['artifact_id'] if len(matches)==1 else None})
    return dict(status='READ_ONLY_EVIDENCE_REVIEW', dossier_sha256=dossier_sha, candidate_sha256=manifest['candidate_sha256'],
                target_identity=target,declared_baseline_identities=list(origins.values()),target_migrations=target_count,
                case_plan_sha256=case_plan_sha,case_dispositions=cases,
                requested_maintenance_version=maintenance_version, receipts=rows,
                exact_reuse_count=sum(x['disposition']=='REUSE_EXACT_COMPONENT_ONLY' for x in rows),
                native_tests_executed=False, factory_workflow_executed=False, package_admission_tested=False,
                actual_panel_activation_tested=False, production_authorized=False)


def review_dossier_main(argv):
    a=argparse.ArgumentParser(description='Read archived Local bridge evidence only; no runner output.')
    a.add_argument('dossier',type=P);a.add_argument('dossier_sha256');a.add_argument('maintenance_version');a.add_argument('engine_sha256');a.add_argument('supervisor_sha256')
    a.add_argument('--case-plan',type=P);a.add_argument('--case-plan-sha256')
    x=a.parse_args(argv)
    print(json.dumps(review_local_dossier(x.dossier.read_bytes(),x.dossier_sha256,x.maintenance_version,x.engine_sha256,x.supervisor_sha256,x.case_plan.read_bytes() if x.case_plan else None,x.case_plan_sha256),ensure_ascii=False,indent=2,sort_keys=True))


def main():
    import sys
    if sys.argv[1:2]==['review-dossier']:return review_dossier_main(sys.argv[2:])
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('component',choices=['local','public']);a.add_argument('plan',type=P);a.add_argument('receipt',type=P);a.add_argument('--catalog',type=P);a.add_argument('--packages',type=P);a.add_argument('--github-output',type=P);a.add_argument('--replay-source',type=P)
    args=a.parse_args();plan=json.loads(args.plan.read_bytes());raw=args.receipt.read_bytes()
    need(bool(args.catalog)==bool(args.packages),'CATALOG_AND_PACKAGES_REQUIRED_TOGETHER')
    result=verify_workspace(plan,raw,args.component,args.catalog.read_bytes(),args.packages) if args.catalog else parameters(plan,raw,args.component)
    if args.replay_source:
        need(args.component=='local','REPLAY_LOCAL_ONLY')
        result.update(replay_parameters(json.loads(args.replay_source.read_bytes()),raw))
    if args.github_output:
        # Only the fixed, validated fields can become workflow inputs.
        keys=('version','clean_file','update_file','clean_sha256','update_sha256','migration_count')+ (('parent_run_id','parent_artifact','parent_file') if args.replay_source else ())
        with args.github_output.open('a',encoding='utf-8',newline='\n') as f:
            for k in keys:f.write(f'{k}={result[k]}\n')
    print(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True))
if __name__=='__main__':main()
