import pathlib,subprocess,os,sys,hashlib,io,zipfile,shutil,time,json
P=pathlib.Path;r=P(os.environ['RUNNER_TEMP']);w=r/'ops';w.mkdir();proof=r/'proof';proof.mkdir(exist_ok=True)
assert os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
here=P(__file__).parent.resolve()
def unpack(f,sha,dest,local=False):
 raw=f.read_bytes();assert hashlib.sha256(raw).hexdigest()==sha;z=zipfile.ZipFile(io.BytesIO(raw))
 if local:z=zipfile.ZipFile(io.BytesIO(z.read('artifacts/local/web.zip')))
 assert z.testzip() is None;z.extractall(dest)
unpack(r/'hj/LOCAL-231HJ-CONTROLLED-HH-N08-UPDATE.zip','d61aa714801a16e2fe2f92a87b64fde8ff58c4efcd37a82708771dce0bb8da99',w/'local',True)
unpack(r/'hk/LOCAL-231HK-C07-UPDATE-QA-NOT-INSTALL.zip','62dcfce9f79080acfb9fafe4906c211e42fbd38c1f86f477cacf3d89eb699c3b',w/'local-next',True)
unpack(r/'jy/PUBLIC-35JY-CONTROLLED-CLEAN.zip','220e0026d361e4116045e89407011b56343be76f9211629761deac3e0fd0b5be',w/'public-old')
unpack(r/'jz/PUBLIC-35JZ-C07-CONTROLLED-CLEAN-PENDING-RECEIPT.zip','6e6d0b90d5d5d48b9a8d62987ed089f640abf4a8f608d267088404425890e8f9',w/'public')
env=dict(os.environ,TMPDIR=str(w),SOKNA_GATE_WORK=str(w))
def run(*a):subprocess.run(list(map(str,a)),check=True,env=env)
def local(*a):run('php',here/'finance-compat-c07.php',w/'local',*a)
def read(*a):run('php',here/'finance-compat-range-c07.php',w/'public',*a)
run('php','historical-qa/qa/cp148/preflight.php')
run('php','historical-qa/qa/cp160/fixture.php',w/'local');(w/'.disposable-gate').touch()
run('php',here/'ops05-lan-exact-config-c07.php',w)
router=w/'router.php';router.write_text('<?php $p=parse_url($_SERVER["REQUEST_URI"],PHP_URL_PATH);if(in_array($p,["/setup/api.php","/setup/index.php","/emergency.php","/recovery.php"],true))return false;require __DIR__."/public/index.php";')
proc=None;log=(proof/'server.log').open('w')
def start():
 global proc
 proc=subprocess.Popen(['php','-d','memory_limit=128M','-S','127.0.0.1:18766','-t',str(w/'public'),str(router)],stdout=log,stderr=log,env=env);time.sleep(1)
def stop():
 global proc
 if proc:proc.terminate();proc.wait(timeout=10);proc=None
try:
 start();run('python',here/'ops05-lan-exact-pair-c07.py',w)
 local('auth');local('publish','legacy','no');read('yes');print('PASS old Local HJ to new Public JZ before Local update',flush=True)
 # No downgrade of Local schema. Switch exact Web on the disposable origin
 # and use the real migration service. Native Windows lifecycle is separate.
 (w/'local').rename(w/'local-before');(w/'local-next').rename(w/'local');local('migrate')
 local('seed');run('php',here/'department-dense-c07.php',w/'local')
 local('publish','unavailable','yes');read('no') # fresh Local cache negotiates on first ACK, if no previous negotiation
 local('publish','packed','yes');read('yes')
 print('PASS new Local and new Public dense negotiated packed archive',flush=True)
 # Simulate Public binary rollback only; database schema is unchanged.
 stop();shutil.copy2(w/'public/config.php',w/'public-old/config.php');shutil.copy2(w/'public/install.lock',w/'public-old/install.lock')
 (w/'public').rename(w/'public-new');(w/'public-old').rename(w/'public');start()
 read('no');local('publish','packed','no');read('no')
 local('publish','unavailable','no');read('no');print('PASS exact old receiver rollback rejects packed range, later ACK disables format and explicit unavailable is not a partial report',flush=True)
 stop();(w/'public').rename(w/'public-old');(w/'public-new').rename(w/'public');start()
 local('publish','unavailable','yes');local('publish','packed','yes');read('yes')
 print('PASS re-upgraded Public accepts complete archive again',flush=True)
 (proof/'compat-receipt.json').write_text(json.dumps({'status':'PASS','scope':'exact old/new source on disposable real paired HTTP/MariaDB, Public binary rollback simulated; not Windows native rollback','old_local_new_public':True,'new_pair_dense':True,'old_receiver_fail_closed':True,'reupgrade':True,'php_memory_limit':'128M'}))
finally:stop();log.close()
