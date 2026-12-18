import os,pathlib,zipfile,hashlib,json,subprocess,io
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
r=P(os.environ['RUNNER_TEMP']).resolve()
mode=os.environ['QA_C75_ORIGIN']
assert mode in ('HH','HN5','232A')
candidate=r/'candidate'
contract=json.loads((candidate/'candidate-contract.json').read_text())
clean=list(candidate.rglob('LOCAL-232B-CLEAN-WEB-QA-NOT-INSTALL.zip'))
update=list(candidate.rglob('LOCAL-232B-CUMULATIVE-QA-NOT-INSTALL.zip'))
assert len(clean)==len(update)==1
target_raw=clean[0].read_bytes();update_raw=update[0].read_bytes()
assert H(target_raw)=='817a5e065663c5b3ea514d1bc4629efebdc6dcbcc67f388597b9c1523034b24b'
assert H(update_raw)=='73cf2f8189662b243d3ca33457e28e67c8368d62cd5dbc82306c8a177670c20b'
def readzip(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None and all('..' not in P(n).parts and not P(n).is_absolute() for n in z.namelist())
        return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}
if mode=='HH':
    files=list((r/'hh').rglob('LOCAL-231HH-N08-CONTROLLED-UNIVERSAL-INSTALLABLE.zip'))
    assert len(files)==1
    outer_raw=files[0].read_bytes()
    assert H(outer_raw)=='c82eb662b05ec096b6151fdc4e116927aa20eb7a417df514ea57b080acd18e4b'
    outer=readzip(outer_raw);m=json.loads(outer['release-set.json'])
    origin_raw=outer['artifacts/local/web.zip']
    assert H(origin_raw)==m['artifacts']['local-web']['sha256']
    expected_count=94
elif mode=='HN5':
    files=list((r/'hn5').rglob('LOCAL-231HN5-CLEAN-WEB-QA-NOT-INSTALL.zip'))
    assert len(files)==1
    origin_raw=files[0].read_bytes()
    assert H(origin_raw)=='612c8de0a9f928b1e759019035090773bf33fa21c6c1668086889e32db644475'
    expected_count=98
else:
    files=list((r/'232a').rglob('LOCAL-232A-CLEAN-WEB-QA-NOT-INSTALL.zip'))
    assert len(files)==1
    origin_raw=files[0].read_bytes()
    assert H(origin_raw)=='7e4e71e9a76c5253b91d06c9ed4ad0e5581cf1e5b33f5f09233ada2b528178fe'
    expected_count=99
origin_files=readzip(origin_raw)
target_files=readzip(target_raw)
origin_version=origin_files['VERSION.txt'].decode().strip()
assert target_files['VERSION.txt'].decode().strip()=='3.0.0-g6.2-workspace.232b'
def migrations(files):
    return {n:H(v) for n,v in files.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
old_sql,new_sql=migrations(origin_files),migrations(target_files)
assert len(old_sql)==expected_count and len(new_sql)==100
assert all(new_sql[n]==h for n,h in old_sql.items()),'HISTORICAL_MIGRATION_CHANGED'
assert 'database/migrations/0100_staff_consumption_corrections.sql' in new_sql and max(new_sql)=='database/migrations/0100_staff_consumption_corrections.sql'
root=r/('c75-migration-'+mode);target=root/'Target';web=root/'Web'
target.mkdir(parents=True,exist_ok=True);web.mkdir(parents=True,exist_ok=True)
for n,v in target_files.items():
    f=target/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(v)
for n,v in origin_files.items():
    f=web/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(v)
here=P(__file__).resolve().parent
seed=subprocess.run(['php',str(here/'local-c71-migration-seed.php'),str(root),str(expected_count)],capture_output=True,timeout=300)
if seed.returncode:
    print(seed.stdout.decode(errors='replace')[-2500:]);print(seed.stderr.decode(errors='replace')[-2500:])
    raise RuntimeError('C75_ORIGIN_INSTALL_AND_SEED_FAILED_'+mode)
facts=root/'facts.json';facts.write_bytes(seed.stdout)
web.rename(root/'Origin')
target.rename(root/'Web')
target_run=subprocess.run(['php',str(here/'local-c75-migration-target.php'),str(root),str(expected_count),str(facts)],capture_output=True,timeout=300)
if target_run.returncode:
    print(target_run.stdout.decode(errors='replace')[-2500:]);print(target_run.stderr.decode(errors='replace')[-2500:])
    raise RuntimeError('C75_MIGRATION_0100_FAILED_'+mode)
result=json.loads(target_run.stdout)
assert result['status']=='PASS_C75_MIGRATION_0100_HISTORICAL_DATA_AND_CORRECTION'
out=r/'c75-migration-receipts';out.mkdir(exist_ok=True)
result.update(origin=mode,origin_version=origin_version,origin_web_sha256=H(origin_raw),origin_migration_count=expected_count,target_version='3.0.0-g6.2-workspace.232b',target_clean_sha256=H(target_raw),target_update_sha256=H(update_raw),all_historical_migration_bytes_unchanged=True,production_authorized=False,delivery_authorized=False)
(out/f'receipt-{mode}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(result['status'],mode)
