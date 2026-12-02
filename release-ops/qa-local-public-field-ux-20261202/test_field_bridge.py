#!/usr/bin/env python3
"""Disposable CI only. Actual HTTP Setup, old owner transition, independent DB restore, successor admission."""
import hashlib,json,os,pathlib,subprocess,sys,time,tempfile,urllib.request,urllib.error,http.cookiejar,zipfile,shutil
from transition_lab import plan,scan,H
assert os.environ.get('GITHUB_ACTIONS')=='true'
r=pathlib.Path(os.environ['RUNNER_TEMP']).resolve();pair,oldzip=map(pathlib.Path,sys.argv[1:]);i=json.loads((pair/'receipt.json').read_text())['public'];old={n:zipfile.ZipFile(oldzip).read(n) for n in zipfile.ZipFile(oldzip).namelist()};base=pair/'PUBLIC-35JR-TRANSITION-BASE-QA-NOT-INSTALL.zip';new={n:zipfile.ZipFile(base).read(n) for n in zipfile.ZipFile(base).namelist()};changes=sorted(n for n,v in new.items() if old.get(n)!=v);zip_path=pair/i['update'];assert H(zip_path.read_bytes())==i['update_sha256'];proof=r/'proof';proof.mkdir(exist_ok=True)
PW='disposable-ux-r2';env={**os.environ,'MYSQL_PWD':PW};args=['-h','127.0.0.1','-P','3306','-uroot'];client=['mariadb',*args];dump=['mariadb-dump',*args,'--single-transaction','--skip-comments','--skip-dump-date','--order-by-primary','--skip-add-locks','--hex-blob'];tool=pathlib.Path(__file__).with_name('transition_lab.py')
def run(cmd,**kw):return subprocess.run(cmd,check=True,**kw)
def sql(query,db=None):return subprocess.check_output(client+([db] if db else [])+['--batch','--skip-column-names','-e',query],env=env)
def dbdump(db):return subprocess.check_output(dump+[db],env=env)
def ck(b,msg):
 if not b:raise RuntimeError(msg)
 print('PASS '+msg,flush=True)
def sha(p):return H(p.read_bytes()) if p.is_file() else None
def install(lab,archive,db,port,hostini):
 root=lab/'web';storage=lab/'private';root.mkdir();storage.mkdir();home=lab/'home';home.mkdir();(lab/'.disposable-qa-only').write_text('DISPOSABLE QA ONLY\n')
 with zipfile.ZipFile(archive) as z:z.extractall(root)
 for n,b in hostini.items():(root/n).write_bytes(b)
 url=f'http://127.0.0.1:{port}';op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
 def get(path):return op.open(url+path,timeout=10)
 with (proof/f'{db}-http.log').open('w') as log:
  proc=subprocess.Popen(['/usr/bin/php8.3','-S',f'127.0.0.1:{port}','-t',str(root),str(root/'index.php')],env={**os.environ,'HOME':str(home)},stdout=log,stderr=log)
  try:
   for _ in range(50):
    try:
     with get('/__sokna_route_probe__') as resp:assert resp.status==204 and resp.headers['X-Sokna-Route-Probe']=='ok'
     break
    except (OSError,urllib.error.URLError):time.sleep(.2)
   else:raise RuntimeError('HTTP route probe unavailable')
   with get('/setup/api.php?action=status') as resp:j=json.load(resp)
   assert j['success'] and not j['setup']['installed'];csrf=j['csrf']
   body={'csrf':csrf,'storage_dir':str(storage),'db':{'host':'127.0.0.1','port':'3306','name':db,'user':'root','pass':PW},'create_database':True,'routing_probe_ok':True,'owner_password':'DisposableOwnerQA-123','emergency_password':'DisposableEmergencyQA-123'}
   def post(b):
    req=urllib.request.Request(url+'/setup/api.php?action=install',data=json.dumps(b).encode(),headers={'Content-Type':'application/json'},method='POST')
    try:
     with op.open(req,timeout=30) as resp:return resp.status,json.load(resp)
    except urllib.error.HTTPError as e:return e.code,json.load(e)
   code,bad=post({**body,'csrf':'invalid'});ck(code==403 and not(root/'config.php').exists(),db+' invalid CSRF refused')
   code,j=post(body);ck(code==200 and j.get('installed') and j.get('success'),db+' actual HTTP Setup')
   with get('/health') as resp:h=json.load(resp)
   ck(h['ok'] and h['version']==(root/'VERSION.txt').read_text().strip() and h['applied_migrations']==13,db+' installed health')
  finally:proc.terminate();proc.wait(timeout=10)
 try: get('/health');raise RuntimeError('HTTP still running')
 except urllib.error.URLError:pass
 ck(proc.poll() is not None,db+' isolated HTTP writer stopped')
 return root,storage
php=pathlib.Path(__file__).with_name('verify_upgrade.php')
def upgrade(root,storage,route):run(['/usr/bin/php8.3',str(php),str(root),str(storage),str(zip_path),str(pair/'receipt.json'),route])
# Exact field-tool candidate: run from outside webroot against actual HTTP-installed old fixtures.
import tarfile
bridge=pathlib.Path(sys.argv[0]).with_name('public-universal-transition.php');assert bridge.is_file()
assert H((bridge.parent/'origin-35jo.zip').read_bytes())==H(oldzip.read_bytes())
assert H((bridge.parent/'foundation-35jr.zip').read_bytes())==H((pair/'PUBLIC-35JR-TRANSITION-BASE-QA-NOT-INSTALL.zip').read_bytes())
for j,mode in enumerate(('resume','rollback')):
 lab=pathlib.Path(tempfile.mkdtemp(prefix='sokna-transition-lab-',dir=r));db=f'sokna_r3old_{j}';ini={} if j==0 else {'php.ini':b'; QA old host B\nmemory_limit=192M\n','.user.ini':b'; QA B\nmax_execution_time=120\n'};root,storage=install(lab,oldzip,db,18110+j,ini)
 sql("INSERT INTO installations(installation_id,display_name) VALUES('qa','QA preserved'); INSERT INTO auth_projections(installation_id,projection_id,username,password_hash,capabilities_json) VALUES('qa','one','one','synthetic','[]');",db)
 before=dbdump(db);backup=lab/'db-backup.sql';backup.write_bytes(before);os.chmod(backup,0o600);restore=db+'_restored';sql(f'CREATE DATABASE {restore} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci');run(client+[restore],input=before,env=env);ck(dbdump(restore)==before,db+' independent restore matches full database dump');cfg={n:sha(root/n) for n in ('config.php','install.lock','php.ini','.user.ini')};private_before={str(p.relative_to(storage)):sha(p) for p in storage.rglob('*') if p.is_file() and p.name!='public-update-lifecycle.lock'}
 files=lab/'files-backup.tar';
 with tarfile.open(files,'w') as t:t.add(root,arcname='web');t.add(storage,arcname='private')
 os.chmod(files,0o600);work=lab/'work';work.mkdir(mode=0o700)
 def call(action,*extra,cut=0):
  z=subprocess.run(['/usr/bin/php8.3',str(bridge),action,str(root),str(work),*map(str,extra)],env={**os.environ,'SOKNA_TRANSITION_TEST_CUT':str(cut)},capture_output=True,text=True)
  if z.returncode not in (0,3,97):print(z.stderr,flush=True)
  return z
 def good(z,label):
  if z.returncode!=0:raise RuntimeError(label+' '+z.stderr+' '+z.stdout)
  print('PASS '+label+' '+z.stdout.strip(),flush=True)
 good(call('inspect'),db+' read-only exact preflight');ck(not(work/'transition-journal.json').exists(),db+' inspect no journal');ck(call('apply').returncode==3 and scan(root)=={n:H(b) for n,b in old.items()},db+' missing proof rejected');ck(call('prepare',db,backup,files,'--confirm-quiet-and-verified-backups').returncode==3,db+' same database rejected')
 sql("UPDATE installations SET display_name='wrong restore' WHERE installation_id='qa'",restore);ck(call('prepare',restore,backup,files,'--confirm-quiet-and-verified-backups').returncode==3,db+' mismatch restored data rejected');sql("UPDATE installations SET display_name='QA preserved' WHERE installation_id='qa'",restore)
 # Restore schema from exact dump again (including timestamps) if changes occurred.
 sql(f'DROP DATABASE {restore}');sql(f'CREATE DATABASE {restore} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci');run(client+[restore],input=before,env=env)
 good(call('prepare',restore,backup,files,'--confirm-quiet-and-verified-backups'),db+' host-local proof');backup.write_bytes(before+b'\n-- tamper');ck(call('apply').returncode==3 and scan(root)=={n:H(b) for n,b in old.items()},db+' changed backup rejected');backup.write_bytes(before)
 ck(call('apply',cut=len(changes)//2).returncode==97,db+' interrupted field tool');ck(dbdump(db)==before,db+' DB unchanged mid-transition');
 if j==1:(root/'php.ini').write_bytes(b'; host changed after interruption\nmemory_limit=256M\n');cfg['php.ini']=sha(root/'php.ini')
 good(call('apply'),db+' resumed exact field tool');ck(scan(root)=={n:H(b) for n,b in new.items()},db+' exact transitioned tree');ck(dbdump(db)==before,db+' full DB unchanged');ck(all(sha(storage/n)==h for n,h in private_before.items()),db+' existing private data unchanged');ck(cfg=={n:sha(root/n) for n in cfg},db+' config and host ini unchanged');good(call('apply'),db+' idempotent terminal apply')
 if mode=='rollback':
  ck(call('rollback',cut=3).returncode==97,db+' rollback interruption');good(call('rollback'),db+' rollback resumed');ck(scan(root)=={n:H(b) for n,b in old.items()},db+' exact original code restored');good(call('rollback'),db+' idempotent terminal rollback')
 else:upgrade(root,storage,'routine')
 ck(dbdump(db)==before,db+' final DB unchanged');ck(cfg=={n:sha(root/n) for n in cfg},db+' final host identity preserved');ck(H(backup.read_bytes())==H(before),db+' backup preserved')
print('PASS FIELD_CLI_BRIDGE_NATIVE_DISPOSABLE_ONLY',flush=True)
