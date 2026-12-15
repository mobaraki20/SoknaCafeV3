"""C45 historical HH to short HN3 database compatibility only, no admission or activation."""
import os,pathlib,zipfile,io,json,hashlib,subprocess,re
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
r=P(os.environ['RUNNER_TEMP']).resolve();here=P(__file__).resolve().parent
assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_ENVIRONMENT')=='github-hosted' and os.getenv('SOKNA_QA_DISPOSABLE')=='YES' and os.getenv('QA_DB_PASSWORD')=='synthetic-cp116-ci-only'
out=r/'c45-origin-receipts';out.mkdir()
receipt={'status':'FAIL','scope':'DIRECT_HH_N08_SHORT_HN3_DATABASE_SOURCE_MIGRATION_ONLY','checks':{},'native_activation':'NOT_RUN','package_admission':'NOT_RUN','direct_install_authorized':False,'production_authorized':False}
def save(): (out/'direct-origin-receipt.json').write_text(json.dumps(receipt,indent=2))
def ck(v,n):
 receipt['checks'][n]=bool(v);save()
 if not v:raise RuntimeError(n)
def unzip(raw):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  assert all(not P(n).is_absolute() and '..' not in P(n).parts and '\\' not in n for n in z.namelist())
  return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}
def exact(folder,name,sha):
 files=list((r/folder).rglob(name));assert len(files)==1
 raw=files[0].read_bytes();assert H(raw)==sha
 d=unzip(raw);m=json.loads(d['release-set.json']);web=d['artifacts/local/web.zip']
 assert H(web)==m['artifacts']['local-web']['sha256']
 return m,unzip(web)
def write(d,root):
 for n,v in d.items():
  p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
def snapshot(root):
 return {p.relative_to(root).as_posix():H(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
def sqlmap(d):
 return {P(n).stem:H(v) for n,v in d.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
def php(*args):
 return subprocess.run(['php','-d','error_reporting=-1','-d','display_errors=1','-d','log_errors=1',*map(str,args)],capture_output=True,timeout=240)
try:
 hhsha='c82eb662b05ec096b6151fdc4e116927aa20eb7a417df514ea57b080acd18e4b';hnsha='67214a7f8042640a04f557ded2618e70763b3380998fa9adba94d8d95db2083c'
 hh,old=exact('hh','LOCAL-231HH-N08-CONTROLLED-UNIVERSAL-INSTALLABLE.zip',hhsha)
 hn,new=exact('hn3-short','LOCAL-231HN3-C44-SHORT-IDENTITY-QA-NOT-INSTALL.zip',hnsha)
 ck(hh['targets']['local']['managed_tree_sha256']=='538140946bf88eef3cca9450941866890550013b05b18858545c77d98edc9af6' and hn['targets']['local']['managed_tree_sha256']=='c1c84398f29469f84f45f0a81f74965b687ae1953b4067b79da854b56728f00e','exact_HH_and_short_HN3')
 ck(hn['status']=='QA_ONLY_NOT_INSTALL' and not hn['for_install'] and not hn['production_pass'] and hn['signature'] is None and hh['targets']['local'] not in [x.get('local') for x in hn['supported_baselines']],'quarantine_and_unsupported_HH_baseline_preserved')
 a,b=sqlmap(old),sqlmap(new);extra=sorted(set(b)-set(a))
 ck(len(a)==94 and len(b)==97 and all(b.get(n)==v for n,v in a.items()) and extra==['0095_accommodation_itemized_transfers','0096_notification_endpoint_generation','0097_notification_legacy_registration_generation'],'94_historical_SQL_exact_plus_three')
 for m,c in [(hh,a),(hn,b)]:
  assert m['targets']['local']['schema_fingerprint']=='migration-ledger-sha256-v1:'+H(''.join(n+'\0'+v+'\n' for n,v in sorted(c.items())).encode())
 w=r/'next-c21';source=w/'base/HK';target=w/'HK'
 write(old,source);write(new,target);oldpin=snapshot(source);newpin=snapshot(target)
 q=php(here/'next-db-setup.php',target,source,out)
 ck(q.returncode==0 and b'PASS baseline actual setup' in q.stdout,'actual_HH_standard_setup')
 installed=snapshot(source)
 ck(set(installed)-set(oldpin)=={'.sokna-installation.json'} and all(installed.get(n)==v for n,v in oldpin.items()),'setup_only_adds_binding')
 cfg=source.parent/'config.php';cfgsha=H(cfg.read_bytes());(target.parent/'config.php').write_bytes(cfg.read_bytes())
 q=php(here/'c45-direct-origin-migrations.php',target,cfg)
 if q.returncode!=0 or q.stderr.strip():
  m=re.search(rb'RuntimeException: ([A-Za-z0-9_]+)',q.stdout+q.stderr)
  receipt['failure_class']=m.group(1).decode() if m else 'MIGRATION_OR_FIXTURE_FAILED'
  receipt['exit']=q.returncode;save();raise RuntimeError('DIRECT_ORIGIN_TEST_FAILED')
 v=json.loads(q.stdout);receipt['db_receipt']=v;save();ck(v['status']=='PASS_DIRECT_SOURCE_MIGRATION' and v['historical_count']==94 and v['target_count']==97 and all(v['checks'].values()),'actual_direct_source_migration_and_data_preservation')
 ck(snapshot(source)==installed and snapshot(target)==newpin and H(cfg.read_bytes())==cfgsha and H((target.parent/'config.php').read_bytes())==cfgsha,'source_target_and_config_bytes_unchanged')
 receipt.update(status='PASS_DIRECT_HH_N08_SHORT_HN3_SOURCE_MIGRATION_SCOPE',hh_sha256=hhsha,hn3_sha256=hnsha,db_receipt=v,source_commit=os.environ['GITHUB_SHA']);save();print(receipt['status'],flush=True)
finally:save()
