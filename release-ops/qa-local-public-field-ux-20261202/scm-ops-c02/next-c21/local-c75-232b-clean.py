import os,pathlib,zipfile,hashlib,json,subprocess,io
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
r=P(os.environ['RUNNER_TEMP']).resolve()
artifact=r/'candidate'
contract=json.loads((artifact/'candidate-contract.json').read_text())
receipt=json.loads((artifact/'source-receipt.json').read_text())
assert contract['producer']['artifact']=='SCM-OPS-C75-LOCAL-232B-EXACT-CANDIDATE'
clean=[p for p in artifact.rglob('LOCAL-232B-CLEAN-WEB-QA-NOT-INSTALL.zip')]
update=[p for p in artifact.rglob('LOCAL-232B-CUMULATIVE-QA-NOT-INSTALL.zip')]
assert len(clean)==len(update)==1
clean_raw=clean[0].read_bytes();update_raw=update[0].read_bytes()
pkg=next(x for x in contract['packages'] if x['kind']=='local-clean')
upkg=next(x for x in contract['packages'] if x['kind']=='local-update')
assert H(clean_raw)==pkg['sha256']=='817a5e065663c5b3ea514d1bc4629efebdc6dcbcc67f388597b9c1523034b24b'
assert H(update_raw)==upkg['sha256']=='73cf2f8189662b243d3ca33457e28e67c8368d62cd5dbc82306c8a177670c20b'
with zipfile.ZipFile(io.BytesIO(clean_raw)) as z:
    assert z.testzip() is None and all('..' not in P(n).parts and not P(n).is_absolute() for n in z.namelist())
    version=z.read('VERSION.txt').decode().strip()
    assert version=='3.0.0-g6.2-workspace.232b'
    assert sum(n.startswith('database/migrations/') and n.endswith('.sql') for n in z.namelist())==100
root=r/'c75-232b-clean-root';web=root/'Web';web.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(io.BytesIO(clean_raw)) as z:z.extractall(web)
here=P(__file__).resolve().parent
q=subprocess.run(['php',str(here/'local-c74-correction-fixture.php'),str(root)],capture_output=True,timeout=300)
if q.returncode:
    print(q.stdout.decode(errors='replace')[-2500:]);print(q.stderr.decode(errors='replace')[-2500:])
    raise RuntimeError('C75_EXACT_CLEAN_PACKAGE_INSTALL_OR_CORRECTION_FAILED')
fixture=json.loads((root/'c74-correction.json').read_text())
assert fixture['status']=='PASS_C74_SOURCE_CONSUMED_CORRECTION_DB',fixture
out=r/'c75-clean-receipts';out.mkdir(exist_ok=True)
raw=(root/'c74-correction.json').read_bytes()
(out/'c74-fixture-receipt.json').write_bytes(raw)
result={'status':'PASS_C75_EXACT_232B_CLEAN_PACKAGE_BROWSERSETUP_AND_CONSUMED_CORRECTION','version':version,'clean_package_sha256':H(clean_raw),'update_package_sha256':H(update_raw),'source_sha256':receipt['source_sha256'],'clean_package_installed_via_BrowserSetupService':True,'migration_count':100,'correction_service_db_checks':fixture.get('checks',{}),'legacy_fixture_scope_label':fixture.get('source_overlay_only'),'production_authorized':False,'delivery_authorized':False}
(out/'receipt.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(result['status'])
