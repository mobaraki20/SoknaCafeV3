import pathlib,hashlib,os,subprocess,sys
p=pathlib.Path('release-ops/qa-local-public-field-ux-20261202/public-exact-ci/test_first_transition.py')
s=p.read_text()
a=s.index("    assert proof['scope']==('REGISTERED_GUARDED_ORIGIN_FIXTURE_ONLY'")
b=s.index("    with zipfile.ZipFile(update)",a)
replacement="    # C05 adapter: exact controlled metadata pair validated by existing factory, not a registered builder receipt.\n    assert registered and guarded and proof['scope']=='C07_CONTROLLED_EXACT_GUARDED_ORIGIN_FIXTURE_ONLY'\n    assert proof['synthetic_only'] is False\n    receipt=json.loads((r/'gate/release-decision.json').read_bytes())\n    assert receipt['factory_validated_same_zip'] and not receipt['production_authorized']\n    assert H((r/'gate/release-decision.json').read_bytes())==proof['gate_receipt_sha256']\n    archive=scope/'origin-clean-fixture.zip';assert H(archive.read_bytes())==proof['origin_zip_sha256']\n    update=target_dir/proof['target_file'];raw=update.read_bytes();assert H(raw)==proof['target_sha256']==os.environ['UPDATE_SHA']\n    assert H(raw) in receipt['candidate_zip_sha256']\n"
s=s[:a]+replacement+s[b:]
s=s.replace("'PASS_REGISTERED_GUARDED_ORIGIN_FIXTURE_ONLY' if registered","'PASS_C07_CONTROLLED_EXACT_GUARDED_ORIGIN_FIXTURE_ONLY' if registered")
q=p.with_name('test_c07_exact_tmp.py');q.write_text(s)
subprocess.run([sys.executable,str(q)],check=True,env={**os.environ,'SOKNA_DB_BACKUP_QA':'YES','QA_PROFILE':'registered-transition'})
