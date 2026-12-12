import pathlib,hashlib,os,subprocess,sys
p=pathlib.Path('release-ops/qa-local-public-field-ux-20261202/public-exact-ci/test_first_transition.py')
s=p.read_text()
a=s.index("    assert proof['scope']==('REGISTERED_GUARDED_ORIGIN_FIXTURE_ONLY'")
b=s.index("    with zipfile.ZipFile(update)",a)
replacement="    # C05 adapter: exact controlled metadata pair validated by existing factory, not a registered builder receipt.\n    assert registered and guarded and proof['scope']=='C07_CONTROLLED_EXACT_GUARDED_ORIGIN_FIXTURE_ONLY'\n    assert proof['synthetic_only'] is False\n    receipt=json.loads((r/'gate/release-decision.json').read_bytes())\n    assert receipt['factory_validated_same_zip'] and not receipt['production_authorized']\n    assert H((r/'gate/release-decision.json').read_bytes())==proof['gate_receipt_sha256']\n    archive=scope/'origin-clean-fixture.zip';assert H(archive.read_bytes())==proof['origin_zip_sha256']\n    update=target_dir/proof['target_file'];raw=update.read_bytes();assert H(raw)==proof['target_sha256']==os.environ['UPDATE_SHA']\n    assert H(raw) in receipt['candidate_zip_sha256']\n"
s=s[:a]+replacement+s[b:]
s=s.replace("'PASS_REGISTERED_GUARDED_ORIGIN_FIXTURE_ONLY' if registered","'PASS_C07_CONTROLLED_EXACT_GUARDED_ORIGIN_FIXTURE_ONLY' if registered")
# Additional negative acceptance: real origin backup storage unavailable.
if os.environ.get('QA_REFUSE_BACKUP')=='1':
    point="    if route=='routine':\n        u=good('v3/upload/start'"
    refusal="""    def backup_unavailable(activate):
        vault=storage/'maintenance-v4/public-db-recovery-v1'
        vault.parent.mkdir(parents=True,exist_ok=True)
        assert not vault.exists()
        vault.write_bytes(b'disposable unavailable backup storage witness')
        before_files={n:H((root/n).read_bytes()) for n in old_files}
        before_db=snapshot(DB,origin_profile['tables'])
        response=activate()
        after=state()
        assert (root/'VERSION.txt').read_text().strip()==proof['origin']['version']
        assert all(H((root/n).read_bytes())==h for n,h in before_files.items())
        assert not after.get('pending_verification') and not after.get('db_forward_fence')
        assert not (after.get('activation_journal') or {}).get('lab_db_backup_verified',False)
        db=snapshot(DB,origin_profile['tables'])
        assert all(db[n]==before_db[n] for n in db if n not in audit_tables)
        assert all(H((root/n).read_bytes())==h for n,h in keep.items())
        assert H(update.read_bytes())==H(raw)
        (r/'transition-receipt.json').write_text(json.dumps({**proof,'native_acceptance':'PASS_BACKUP_UNAVAILABLE_FAIL_CLOSED','route':route,'no_product_mutation':True,'business_tables_preserved':True,'pending_verification_created':False,'db_forward_boundary_crossed':False,'production_authorized':False},indent=2)+'\\n')
        print('PASS backup unavailable: no product mutation or forward boundary',route,flush=True)
        raise SystemExit(0)
"""
    assert s.count(point)==1
    s=s.replace(point,refusal+point)
    a="assert (root/'VERSION.txt').read_text().strip()==proof['origin']['version'];good('v3/activate')"
    assert s.count(a)==1
    s=s.replace(a,"assert (root/'VERSION.txt').read_text().strip()==proof['origin']['version'];backup_unavailable(lambda:signed('v3/activate'))")
    a="        emergency('activate',{'csrf':token(page),'confirmation':'activate'})"
    assert s.count(a)==1
    s=s.replace(a,"        backup_unavailable(lambda:emergency('activate',{'csrf':token(page),'confirmation':'activate'}))")
q=p.with_name('test_ka_c07_exact_tmp.py');q.write_text(s)
subprocess.run([sys.executable,str(q)],check=True,env={**os.environ,'SOKNA_DB_BACKUP_QA':'YES','QA_PROFILE':'registered-transition'})
