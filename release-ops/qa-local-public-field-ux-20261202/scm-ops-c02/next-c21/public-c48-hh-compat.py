"""C48: independently qualify the existing KC receiver against exact HH N08.
Only loopback disposable MariaDB/HTTP. No native Windows or installer invocation.
No release candidate mutation, no physical device/Push.
"""
import os,pathlib,hashlib,io,zipfile,json,subprocess,time,urllib.request,urllib.error,urllib.parse,datetime,uuid,http.cookiejar
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_ENVIRONMENT')=='github-hosted' and os.getenv('SOKNA_QA_DISPOSABLE')=='YES'
assert os.getenv('QA_DB_PASSWORD')=='synthetic-cp116-ci-only'
r=P(os.environ['RUNNER_TEMP']).resolve();here=P(__file__).resolve().parent
out=r/'c48-hh-kc-receipts';out.mkdir();os.umask(0o077)
receipt={'status':'FAIL','scope':'EXACT_HH_N08_KC_PUBLIC_RECEIVER_SIGNED_RELAY_COMPATIBILITY','source_commit':os.environ['GITHUB_SHA'],'checks':{},'native_windows':'NOT_RUN','real_device':False,'real_push':False,'distribution_authorized':False}
proc=None
def save(): (out/'compatibility.json').write_text(json.dumps(receipt,indent=2))
def ck(value,name):
 receipt['checks'][name]=bool(value);save()
 if not value:raise RuntimeError(name)
def exact(folder,name,sha):
 paths=list((r/folder).rglob(name));assert len(paths)==1
 raw=paths[0].read_bytes();ck(H(raw)==sha,'exact_'+folder+'_archive');return raw
def readzip(raw):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  ns=z.namelist();assert z.testzip() is None and len(ns)==len(set(ns)) and all(not P(n).is_absolute() and '..' not in P(n).parts and '\\' not in n for n in ns)
  return {n:z.read(n) for n in ns if not n.endswith('/')}
def write(data,root):
 for n,v in data.items():
  p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
def php(script,*args,stdin=None):
 return subprocess.run(['php','-d','error_reporting=-1','-d','display_errors=1',str(script),*map(str,args)],input=stdin,capture_output=True,timeout=100)
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):return None
jar=http.cookiejar.CookieJar()
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPCookieProcessor(jar))
def request(path,body=None,cookie=None,form=False):
 assert path.startswith('/') and not path.startswith('//')
 headers={'Accept':'application/json'}
 if body is not None:headers['Content-Type']='application/x-www-form-urlencoded' if form else 'application/json'
 if cookie:headers['Cookie']=cookie
 data=None if body is None else (urllib.parse.urlencode(body).encode() if form else json.dumps(body).encode())
 try:resp=opener.open(urllib.request.Request('http://127.0.0.1:18080'+path,data=data,headers=headers),timeout=45)
 except urllib.error.HTTPError as e:resp=e
 with resp:return resp.status,resp.read(),resp.headers
def api(path,body=None,cookie=None):
 st,raw,_=request(path,body,cookie);d=json.loads(raw)
 if st>=400:receipt['last_http_error']={'path':path.split('?')[0],'status':st,'code':str(d.get('error',''))[:100]};save()
 return st,d
def call(mode,stdin=None):
 q=php(here/'public-c48-hh-compat.php',mode,stdin=stdin)
 if q.returncode:
  import re
  m=re.search(rb'RuntimeException: ([A-Za-z0-9_]+)',q.stderr+q.stdout)
  receipt['local_failure']={'mode':mode,'exit':q.returncode,'check':m.group(1).decode() if m else 'unclassified'};save();raise RuntimeError('LOCAL_'+mode+'_FAILED')
 return json.loads(q.stdout)
try:
 h=exact('hh','LOCAL-231HH-N08-CONTROLLED-UNIVERSAL-INSTALLABLE.zip','c82eb662b05ec096b6151fdc4e116927aa20eb7a417df514ea57b080acd18e4b')
 k=exact('kc','PUBLIC-35KC-DEVICE-CLEAN-QA-NOT-INSTALL.zip','beb2a0de7377060d142b13e34836dbcb10e614f7e45a48ebf34426f0dc34941d')
 u=exact('direct','PUBLIC-35KC-DIRECT-JX-UPDATE-QA-NOT-INSTALL.zip','d6ba153dc7fdef6450b8e7d9aa344589cb4248df00f8258dfeec949809179a92')
 outer=readzip(h);m=json.loads(outer['release-set.json']);web=outer['artifacts/local/web.zip'];local=readzip(web);public=readzip(k);update=readzip(u);manifest=json.loads(update['manifest.json'])
 ck(H(web)==m['artifacts']['local-web']['sha256'] and m['targets']['local']['managed_tree_sha256']=='538140946bf88eef3cca9450941866890550013b05b18858545c77d98edc9af6','HH_exact_web_identity')
 managed={n[8:]:v for n,v in update.items() if n.startswith('payload/')}
 ck(len(managed)==264 and all(public.get(n)==v for n,v in managed.items()) and manifest['target_managed_tree_sha256']=='a9baf698c90f71f5db5cf9dce28f823d0914b53fc3e70798b9f0e26ed83a6291','KC_exact_direct_update_payload_equals_clean')
 lroot=r/'next-c21/HK';proot=r/'empty-public';storage=r/'private-public';storage.mkdir();write(local,lroot);write(public,proot)
 q=php(here/'next-db-setup.php',lroot,lroot,out);ck(q.returncode==0 and b'PASS baseline actual setup' in q.stdout,'fresh_exact_HH_setup')
 router=r/'c48-router.php';router.write_text("<?php\n$p=parse_url($_SERVER['REQUEST_URI'],PHP_URL_PATH);if(in_array($p,['/emergency.php','/recovery.php','/setup/api.php','/setup/index.php'],true))return false;require "+repr(str(proot/'index.php'))+";\n")
 with (r/'c48-public.log').open('wb') as f:proc=subprocess.Popen(['php','-S','127.0.0.1:18080','-t',str(proot),str(router)],stdout=f,stderr=f,cwd=proot)
 for _ in range(50):
  try:
   if request('/__sokna_route_probe__')[0]==204:break
  except OSError:pass
  time.sleep(.2)
 else:raise RuntimeError('PUBLIC_HTTP_NOT_READY')
 st,s=api('/setup/api.php?action=status');ck(st==200 and s['success'] and not s['setup']['installed'],'fresh_KC_setup')
 body=dict(csrf=s['csrf'],storage_dir=str(storage),db=dict(host='127.0.0.1',port='3306',name='sokna_clean_disposable_qa',user='root',password=os.environ['QA_DB_PASSWORD']),create_database=True,routing_probe_ok=True,owner_password='DisposableOwnerQA-123',emergency_password='DisposableEmergencyQA-123');body['db']['pass']=body['db'].pop('password')
 st,s=api('/setup/api.php?action=install',body);ck(st==200 and s['success'] and s['installed'] and not s['paired'],'actual_KC_fixture_installed')
 ident=call('pair',s['pairing_code'].encode());del s,body
 ck(ident['paired'],'actual_HH_pairing_client');ck(call('sync')['signed_sync'],'actual_HH_signed_auth_heartbeat_projection')
 st,raw,hdr=request('/staff/login',{'installation_id':ident['installation_id'],'username':'c21-fixture-admin','password':'synthetic-qa-admin-not-real'},form=True);ck(st==303 and 'sokna_staff=' in hdr.get('Set-Cookie',''),'actual_HH_staff_login_to_KC')
 cookie=hdr['Set-Cookie'].split(';',1)[0];expected={'expected_installation_id':ident['installation_id'],'expected_projection_id':ident['projection_id']}
 def model():
  st,d=api('/api/staff/read?'+urllib.parse.urlencode({'model':'notifications',**expected}),cookie=cookie)
  assert st==200 and isinstance(d.get('payload'),dict);return d['payload']
 ck(model()['push']['binding_ready'],'HH_projection_readable')
 def finish(kind,payload,label):
  now=datetime.datetime.now(datetime.timezone.utc);e=dict(request_id='push-'+str(uuid.uuid4()),kind=kind,created_at=now.isoformat(),expires_at=(now+datetime.timedelta(seconds=120)).isoformat(),payload=payload,**expected)
  st,d=api('/api/staff/realtime',e,cookie);ck(st==202 and d['state']=='queued',label+'_enqueued')
  st,d=api('/api/staff/realtime',e,cookie);ck(st==200 and d['deduplicated'] is True,label+'_duplicate_deduplicated')
  url='/api/staff/realtime/result?'+urllib.parse.urlencode({'request_id':e['request_id'],**expected})
  for _ in range(7):
   call('exchange');st,q=api(url,cookie=cookie)
   if st==200 and q.get('terminal'):
    ck(q['request_id']==e['request_id'] and q['state']=='committed',label+'_HH_commit')
    if q.get('visibility',{}).get('visible') is not True:call('periodic');st,q=api(url,cookie=cookie)
    if st==200 and q.get('state')=='committed' and q.get('visibility',{}).get('visible') is True:
     ck(True,label+'_actual_projection_visible');return
   time.sleep(.5)
  raise RuntimeError(label+'_projection_or_commit_not_visible')
 finish('notification.preferences.save',dict(in_app_enabled=True,push_enabled=True,push_operations_enabled=True,push_management_enabled=True),'preferences')
 endpoint='https://endpoint.invalid/c48-disposable';hh=H(endpoint.encode())
 finish('notification.push.subscribe',{'subscription':{'endpoint':endpoint,'keys':{'p256dh':'fixture-not-real','auth':'fixture-not-real'}}},'register')
 ck(call('subscription')['active']==1,'HH_active_subscription');ck(any(x['endpoint_hash']==hh for x in model()['push']['subscriptions']),'KC_registered_HH_projection')
 finish('notification.push.unsubscribe',{'endpoint':endpoint},'unsubscribe');ck(call('subscription')['active']==0 and not any(x['endpoint_hash']==hh for x in model()['push']['subscriptions']),'HH_unsubscribe_visible_in_KC')
 ck(all((lroot/n).read_bytes()==v for n,v in local.items()) and all((proot/n).read_bytes()==v for n,v in public.items()),'all_exact_product_files_unchanged')
 receipt.update(status='PASS_EXACT_HH_N08_KC_PUBLIC_RECEIVER_SIGNED_RELAY_COMPATIBILITY',hh_sha256=H(h),kc_clean_sha256=H(k),direct_update_sha256=H(u));receipt.pop('last_http_error',None);save();print(receipt['status'],len(receipt['checks']))
finally:
 save()
 if proc:
  proc.terminate()
  try:proc.wait(timeout=5)
  except subprocess.TimeoutExpired:proc.kill();proc.wait()
