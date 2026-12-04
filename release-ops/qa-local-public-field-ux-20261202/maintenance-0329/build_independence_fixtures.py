#!/usr/bin/env python3
"""Synthetic product fixtures; never installable outside disposable runner.
Reuse the existing exact Web builder/identity contract. No production seed,
catalog, image or account bytes are removed or modified."""
import copy, json, os, pathlib, sys
P=pathlib.Path
sys.path.insert(0,str(P(__file__).resolve().parent.parent/'local-231hf-ci-replay'))
from seed_free import H,J,readzip,zipbytes,tree,need
need(os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_OS')=='Windows' and os.environ.get('SOKNA_R186_CI_ONLY')=='YES','DISPOSABLE_ONLY')
original=P(sys.argv[1]);out=P(sys.argv[2]);historical=P(sys.argv[3])
raw=original.read_bytes()
need(H(raw)=='a310b2f8dfec073ef82b80af8b0133d9d8e96aaf35ace2600fc1498fe7d89f22','ORIGINAL_UPDATE_PIN')
outer=readzip(raw);m=json.loads(outer['release-set.json']);web=outer['artifacts/local/web.zip']
need(H(web)=='246ee20bc2e6e9ef9263056b10c87a89be70a34005432736323e9a37d7588b59','ORIGINAL_WEB_PIN')
origin=readzip(web);hist=historical.read_bytes()
need(H(hist)=='25bfd1ba2bb00bdbf0ebbdb3f6c9690ef8d2e368c1f778be779bb5f7c6a854cf','HISTORICAL_FIXTURE_PIN')
q=json.loads(readzip(hist)['release-set.json'])['qualification']
need(all(q[k] is True for k in ('real_windows','real_mariadb','business_backup_consistency_real_mariadb','canary','recovery_console_web_down')),'FIXTURE_INPUT_GATE_FIELDS')
out.mkdir()
rows={};previous=None
for side,count,seq in [('A',95,202612040101),('B',96,202612040102)]:
    f=dict(origin)
    f['database/migrations/0095_qa_independence_table.sql']=b'CREATE TABLE IF NOT EXISTS qa_independence (id INT PRIMARY KEY, value INT NOT NULL) ENGINE=InnoDB;\n'
    if side=='B':f['database/migrations/0096_qa_independence_column.sql']=b'ALTER TABLE qa_independence ADD COLUMN IF NOT EXISTS note VARCHAR(40) NULL;\n'
    seeder='src/Domain/Sellables/DefaultContentSeeder.php'
    anchor=b'$this->setSetting(self::MARKER_KEY, self::MARKER_VALUE);'
    need(f[seeder].count(anchor)==1,'SEED_ANCHOR')
    f[seeder]=f[seeder].replace(anchor,("$this->setSetting('qa.independence.seed', 'fixture-"+side+"');\n        ").encode()+anchor)
    version='3.0.0-g6.2-workspace.231hg-independence-'+side.lower()+'-qa-20261204'
    rid='sokna-fixture-'+version
    f['VERSION.txt']=(version+'\n').encode()
    ui=json.loads(f['resources/SHARED_STAFF_UI_MANIFEST.json']);ui['local_version']=version
    f['resources/SHARED_STAFF_UI_MANIFEST.json']=(json.dumps(ui,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    inv=json.loads(f['resources/local-managed-files-v1.json']);inv['files']=sorted(f)
    f['resources/local-managed-files-v1.json']=J(inv)
    ident=json.loads(f['resources/release-identity-v1.json'])
    bases=copy.deepcopy(m['supported_baselines'])+[{'local':m['targets']['local'],'public':None}]
    if previous:bases.append({'local':previous,'public':None})
    ident['baseline']['source_versions']=[x['local']['version'] for x in bases]
    ident.update(version=version,release_set_id=rid)
    canonical={n:b for n,b in f.items() if n not in set(ident['source']['digest_excludes'])}
    source_sha=tree(canonical,True)
    ident['source'].update(canonical_tree_sha256=source_sha,source_ref='Synthetic independence fixture '+source_sha)
    f['resources/release-identity-v1.json']=J(ident)
    provenance=json.loads(f['resources/build-provenance.json'])
    provenance.update(version=version,release_set_id=rid,classification='SYNTHETIC_DISPOSABLE_QA_ONLY',qualification_scope='Independence lab fixture; not a product release',parent_package_sha256=H(raw),consolidated_source_sha256=source_sha,operator_warning='NOT FOR INSTALL',staff_accounts_included=False)
    f['resources/build-provenance.json']=J(provenance)
    allowed={'VERSION.txt','resources/SHARED_STAFF_UI_MANIFEST.json','resources/local-managed-files-v1.json','resources/release-identity-v1.json','resources/build-provenance.json',seeder}
    need({n for n in origin if origin[n]!=f[n]}==allowed,'UNRELATED_PRODUCT_CHANGE')
    migrations={P(n).stem:H(b) for n,b in f.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
    need(len(migrations)==count,'FIXTURE_MIGRATION_COUNT')
    fp='migration-ledger-sha256-v1:'+H(''.join(n+'\0'+h+'\n' for n,h in sorted(migrations.items())).encode())
    webnew=zipbytes(f)
    mm=copy.deepcopy(m);mm.update(release_set_id=rid,sequence=seq,created_at='2026-12-04T08:00:00Z',supported_baselines=bases)
    target=mm['targets']['local'];target.update(release_id=rid,version=version,managed_files=len(f),managed_tree_sha256=tree(f),schema_fingerprint=fp,migration_head=max(migrations))
    mm['requirements'].update(maintenance_supervisor_min='0.3.29',update_engine_min='0.3.29')
    mm['database']['local']['migration_dag']+=sorted(set(migrations)-{P(n).stem for n in origin if n.startswith('database/migrations/') and n.endswith('.sql')})
    mm['artifacts']['local-web'].update(sha256=H(webnew),size_bytes=len(webnew))
    mm['qa_notes'].update(scope='SYNTHETIC_DISPOSABLE_INDEPENDENCE_FIXTURE',operator_install_allowed=False,cafe_production_approved=False,field_install_verified=False,distribution_authorized=False,installation='NOT FOR INSTALL',qualification_scope='Synthetic fixture; no real release qualification')
    need(mm['for_install'] is False and mm['production_pass'] is False,'QUARANTINE_REQUIRED')
    qa=zipbytes({'release-set.json':J(mm),'artifacts/local/web.zip':webnew})
    (out/('fixture-'+side+'-clean.zip')).write_bytes(webnew);(out/('fixture-'+side+'-update-QA.zip')).write_bytes(qa)
    # This envelope is solely a test INPUT to exercise the existing real gate.
    # Historical qualification values supply the fixture preconditions, not
    # claims about the new engine. It remains in RUNNER_TEMP, never uploaded.
    controlled=copy.deepcopy(mm)
    controlled.update(for_install=True,production_pass=True,status='CONTROLLED_CAFE_OPERATOR_FIELD_ACCEPTANCE_PENDING',qualification=q)
    controlled['qa_notes'].update(scope='CONTROLLED_CAFE_OPERATOR_ONLY_FIELD_ACCEPTANCE_PENDING',qualification_scope='SYNTHETIC GATE FIXTURE VALUES ONLY; NO RELEASE QUALIFICATION',controlled_candidate_ci_only=True,installation='DISPOSABLE CI ONLY; NO DISTRIBUTION')
    panel=zipbytes({'release-set.json':J(controlled),'artifacts/local/web.zip':webnew})
    (out/('fixture-'+side+'-panel-private.zip')).write_bytes(panel)
    (out/('fixture-'+side+'-identity.json')).write_bytes(J(target))
    rows[side]={'version':version,'count':count,'tree':target['managed_tree_sha256'],'fingerprint':fp,'web_sha256':H(webnew),'qa_update_sha256':H(qa),'panel_fixture_sha256':H(panel)}
    previous=copy.deepcopy(target)
(out/'fixture-identities.json').write_bytes(J(rows))
print('PASS two distinct synthetic product builds; non-account catalog unchanged; test-only panel inputs stay private')
