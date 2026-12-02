#!/usr/bin/env python3
"""Disposable existing-35jo -> full R3 transition rehearsal with real DB and HTTP.
Never an operator tool; no production host access. No existing-state adoption."""
import argparse,fcntl,hashlib,http.cookiejar,json,os,pathlib,socket,stat,subprocess,sys,tempfile,time,urllib.request,urllib.error,zipfile
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda v:(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
BASE='a0b0ae16c4a79b71d5e05b3f597e4415ea15843276a7fce7e987d38679dad513'
TARGET='fab4b9a64de2405891ba059be525a9593d285ab02ead5f75a538f45ddfba5457'
SUCCESSOR='27bd52460be67d188e3f45fe1b494509ed79d520f9078a4530837acb9b293fa5'
RUNTIME={'config.php','install.lock','php.ini','.user.ini'}
POLICY='sokna-public-runtime-excluded-v1'
def ck(x,label):
 if not x:raise RuntimeError(label)
 print('PASS '+label,flush=True)
def readzip(p):
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}
def scan(root):
 d={}
 for parent,dirs,files in os.walk(root,followlinks=False):
  p=P(parent)
  for n in dirs+files:assert not (p/n).is_symlink()
  if p==root and 'storage' in dirs:dirs.remove('storage')
  for n in files:
   f=p/n;k=f.relative_to(root).as_posix()
   if k.lower() in RUNTIME:continue
   assert f.is_file() and f.stat().st_nlink==1;d[k]=H(f.read_bytes())
 return d
def atomic(p,b,mode=0o600):
 p.parent.mkdir(parents=True,exist_ok=True)
 s=p.stat() if p.exists() else None
 if s:assert not p.is_symlink() and s.st_nlink==1 and stat.S_ISREG(s.st_mode);mode=stat.S_IMODE(s.st_mode)
 fd,t=tempfile.mkstemp(prefix='.r3-transition-',dir=p.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fchmod(f.fileno(),mode);os.fsync(f.fileno());ts=os.fstat(f.fileno())
  if s:assert (ts.st_uid,ts.st_gid)==(s.st_uid,s.st_gid)
  os.replace(t,p);sync(p.parent);assert p.read_bytes()==b
 finally:
  if os.path.exists(t):os.unlink(t)
def sync(p):
 fd=os.open(p,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
def rm(p):
 if p.exists():p.unlink();sync(p.parent)
def php(root,code,*args):
 return subprocess.check_output(['/usr/bin/php8.3','-r',code,str(root),*map(str,args)],text=True)
def runtime(root):
 return {n:(H((root/n).read_bytes()),stat.S_IMODE((root/n).stat().st_mode)) if (root/n).is_file() else None for n in RUNTIME}
def ledger(info):
 return J(dict(format='sokna-public-routine-update-state-v2',schema_version=2,managed_tree_policy=POLICY,active_version=info['version'],active_managed_tree_sha256=info['managed_tree_sha256'],previous_version='',lkg_recovery_id='',staged=None,pending_verification=None,activation_journal=None,db_forward_fence=None,history=[dict(action='qualified_disposable_qa_transition',version=info['version'],result='success')]))
def trans(root,storage,old,new,oldzip,targetzip,mode,cut):
 assert os.environ.get('GITHUB_ACTIONS')=='true' and root.parent.name.startswith('r3-existing-qa-') and (root.parent/'.disposable-qa-only').read_text()=='DISPOSABLE QA ONLY\n'
 assert root.parent.parent.resolve()==P(os.environ['RUNNER_TEMP']).resolve()
 tx=root.parent/'transaction';tx.mkdir(exist_ok=True,mode=0o700);proof=json.loads((root.parent/'backup-proof.json').read_text());assert proof['restore_verified'] is True and proof['external_http_closed'] is True
 assert H((root.parent/'before.sql').read_bytes())==proof['backup_sha256']
 oldh={n:H(b) for n,b in old.items()};newh={n:H(b) for n,b in new.items()};changes=sorted(n for n,v in new.items() if old.get(n)!=v);assert set(old)<=set(new)
 info=json.loads(new['tools/clean-install-identity-v1.json']);state=storage/'routine-update-v2/state.json';j=tx/'journal.json'
 fp=H(J(dict(old=oldh,new=newh)))
 lock=storage/'public-update-lifecycle.lock';fd=os.open(lock,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 try:
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  if not j.exists():
   assert mode=='apply' and scan(root)==oldh
   for name in ('routine-update-v2','emergency/update'):
    p=storage/name;assert not p.is_symlink() and (not p.exists() or (p.is_dir() and not any(p.iterdir())))
   atomic(tx/'old-product.zip',oldzip.read_bytes());assert H((tx/'old-product.zip').read_bytes())==BASE
   atomic(j,J(dict(fingerprint=fp,phase='prepared',mode='apply')))
  saved=json.loads(j.read_text());assert saved['fingerprint']==fp and H((tx/'old-product.zip').read_bytes())==BASE
  if saved['mode']=='rollback':assert mode=='rollback'
  if saved['phase']=='rolled_back':assert mode=='rollback' and scan(root)==oldh and not state.exists();return
  actual=scan(root)
  assert set(actual)<=set(newh) and all(actual.get(n) in {oldh.get(n),newh.get(n)} for n in set(oldh)|set(newh))
  if state.exists():assert state.read_bytes()==ledger(info)
  atomic(j,J(dict(fingerprint=fp,phase='mutating',mode=mode)))
  count=0
  def checkpoint():
   nonlocal count
   count+=1
   if count==cut:os._exit(97)
  if mode=='rollback':
   rm(state);checkpoint()
   for n in reversed(changes):
    if n in old:atomic(root/n,old[n],0o644)
    else:rm(root/n)
    checkpoint()
   assert scan(root)==oldh;atomic(j,J(dict(fingerprint=fp,phase='rolled_back',mode='rollback')));return
  for n in changes:atomic(root/n,new[n],0o644);checkpoint()
  assert scan(root)==newh
  verified=php(root,r'require $argv[1]."/src/Emergency/PublicUpdateException.php";require $argv[1]."/src/Update/RoutinePublicUpdateService.php";$s=new Sokna\PublicEdge\Update\RoutinePublicUpdateService($argv[1],$argv[2],$argv[1]."/resources/update-trust-v1.json");echo $s->verifyFreshInstallBaseline();',storage)
  assert verified==info['managed_tree_sha256']
  atomic(state,ledger(info));checkpoint()
  readback=php(root,r'require $argv[1]."/src/Emergency/PublicUpdateException.php";require $argv[1]."/src/Update/RoutinePublicUpdateService.php";$s=new Sokna\PublicEdge\Update\RoutinePublicUpdateService($argv[1],$argv[2],$argv[1]."/resources/update-trust-v1.json");echo json_encode($s->snapshot());',storage)
  s=json.loads(readback);assert s['managed_tree_matches_expected'] is True and s['managed_tree_policy']==POLICY
  atomic(j,J(dict(fingerprint=fp,phase='committed',mode='apply')));checkpoint()
 finally:os.close(fd)
def main():
 assert os.environ.get('GITHUB_ACTIONS')=='true'
 parser=argparse.ArgumentParser();parser.add_argument('old',type=P);parser.add_argument('target',type=P);parser.add_argument('successor',type=P);parser.add_argument('--child',choices=['apply','rollback']);parser.add_argument('--lab',type=P);parser.add_argument('--cut',type=int,default=0);a=parser.parse_args()
 assert H(a.old.read_bytes())==BASE and H(a.target.read_bytes())==TARGET and H(a.successor.read_bytes())==SUCCESSOR
 old=readzip(a.old);new=readzip(a.target);assert not(set(new)&RUNTIME);assert {n:b for n,b in old.items() if n.startswith('database/migrations/')}=={n:b for n,b in new.items() if n.startswith('database/migrations/')}
 info=json.loads(new['tools/clean-install-identity-v1.json'])
 if a.child:trans(a.lab/'web',a.lab/'private',old,new,a.old,a.target,a.child,a.cut);return
 runner=P(os.environ['RUNNER_TEMP']);container=os.environ['DB_CONTAINER'];assert container and len(container)>10
 def mysql(sql,db=None):subprocess.run(['docker','exec','-i',container,'mariadb','-uroot','-pdisposable-ux-r2']+([db] if db else []),input=sql,check=True)
 def dump(db):return subprocess.check_output(['docker','exec',container,'mariadb-dump','-uroot','-pdisposable-ux-r2','--skip-comments','--skip-dump-date','--skip-extended-insert','--order-by-primary','--hex-blob',db])
 def child(lab,mode,cut=0):return subprocess.run([sys.executable,__file__,str(a.old),str(a.target),str(a.successor),'--lab',str(lab),'--child',mode,'--cut',str(cut)],check=False).returncode
 for i in range(2):
  lab=runner/f'r3-existing-qa-{i}';root=lab/'web';storage=lab/'private';home=lab/'home';root.mkdir(parents=True);storage.mkdir();home.mkdir();(lab/'.disposable-qa-only').write_text('DISPOSABLE QA ONLY\n')
  for n,b in old.items():p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  if i:
   (root/'php.ini').write_text('; synthetic host\nmemory_limit=384M\n');(root/'.user.ini').write_text('; synthetic host\nmax_execution_time=180\n')
  port=18180+i;url=f'http://127.0.0.1:{port}';db='sokna_r3_existing_'+str(i);restored=db+'_restore'
  def start():
   log=(lab/'http.log').open('a');proc=subprocess.Popen(['/usr/bin/php8.3','-S',f'127.0.0.1:{port}','-t',str(root),str(root/'index.php')],env={**os.environ,'HOME':str(home)},stdout=log,stderr=log);log.close()
   for _ in range(50):
    try:
     with urllib.request.urlopen(url+'/__sokna_route_probe__',timeout=1) as resp:assert resp.status==204
     return proc
    except (OSError,urllib.error.URLError):time.sleep(.2)
   proc.terminate();raise RuntimeError('HTTP not ready')
  def stop(proc):
   proc.terminate();proc.wait(timeout=10)
   with socket.socket() as s:assert s.connect_ex(('127.0.0.1',port))!=0
  proc=start()
  try:
   jar=http.cookiejar.CookieJar();opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
   with opener.open(url+'/setup/api.php?action=status',timeout=10) as resp:j=json.load(resp)
   assert j['success'] and not j['setup']['installed']
   body=dict(csrf=j['csrf'],storage_dir=str(storage),db=dict(host='127.0.0.1',port='3306',name=db,user='root',**{'pass':'disposable-ux-r2'}),create_database=True,routing_probe_ok=True,owner_password='DisposableOwnerQA-123',emergency_password='DisposableEmergencyQA-123')
   req=urllib.request.Request(url+'/setup/api.php?action=install',data=J(body),headers={'Content-Type':'application/json'},method='POST')
   with opener.open(req,timeout=30) as resp:assert json.load(resp)['installed']
   with opener.open(url+'/health',timeout=10) as resp:h=json.load(resp)
   ck(h['ok'] and h['version']==old['VERSION.txt'].decode().strip() and h['applied_migrations']==13,f'{i} exact old setup and health')
  finally:stop(proc)
  ck(scan(root)=={n:H(b) for n,b in old.items()},f'{i} old exact product')
  # Non-empty owner and synthetic installation records, never real customer data.
  mysql(b"INSERT INTO installations(installation_id,display_name) VALUES('qa-existing','Synthetic QA');",db)
  before=dump(db);(lab/'before.sql').write_bytes(before);mysql(('CREATE DATABASE '+restored+' CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;').encode());mysql(before,restored)
  ck(dump(restored)==before,f'{i} independent database restore exact')
  (lab/'backup-proof.json').write_bytes(J(dict(restore_verified=True,external_http_closed=True,backup_sha256=H(before))))
  host=runtime(root)
  ck(child(lab,'apply',cut=3)==97,f'{i} interrupted after file mutation')
  ck(child(lab,'apply')==0 and scan(root)=={n:H(b) for n,b in new.items()},f'{i} exact transition resume')
  ck(runtime(root)==host and dump(db)==before,f'{i} host and real DB unchanged')
  proc=start()
  try:
   with urllib.request.urlopen(url+'/health',timeout=10) as resp:h=json.load(resp)
   ck(h['ok'] and h['version']==info['version'] and h['applied_migrations']==13,f'{i} reopened full R3 HTTP health')
  finally:stop(proc)
  if i==0:
   ck(child(lab,'rollback',cut=2)==97 and child(lab,'rollback')==0,f'{i} interrupted rollback resumed')
   ck(scan(root)=={n:H(b) for n,b in old.items()} and runtime(root)==host and dump(db)==before,f'{i} exact old code and DB recovered')
   proc=start()
   try:
    with urllib.request.urlopen(url+'/health',timeout=10) as resp:h=json.load(resp)
    ck(h['ok'] and h['version']==old['VERSION.txt'].decode().strip(),f'{i} old HTTP reopened')
   finally:stop(proc)
  else:
   out=php(root,r'require $argv[1]."/bootstrap.php";$cfg=require $argv[1]."/config.php";$c=sokna_public_bootstrap($cfg);$s=$c->routinePublicUpdates();$m=$c->migrations();$stage=$s->stageUploadedDeltaZip($argv[2],"qa",true);$s->activateStaged("qa");$h=static fn()=>["ok"=>true,"database"=>"ready","emergency_ready"=>true,"pending_migrations"=>count($m->pendingVersions()),"version"=>trim(file_get_contents($argv[1]."/VERSION.txt"))];$s->commitActivation("qa",$h);$r=$s->rollback("qa");echo json_encode($r);',a.successor)
   r=json.loads(out);ck(r['current_version']==info['version'] and r['managed_tree_matches_expected'] is True and runtime(root)==host,f'{i} first universal successor and rollback')
 print('PASS FULL_R3_EXISTING_35JO_NATIVE_TRANSITION_QA_ONLY')
if __name__=='__main__':main()
