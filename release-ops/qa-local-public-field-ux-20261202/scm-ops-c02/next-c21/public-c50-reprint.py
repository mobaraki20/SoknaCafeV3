"""C50: real authenticated browser preparation reprint over signed Local relay.
Only loopback disposable MariaDB/HTTP. No native Windows or installer invocation.
No release candidate mutation, no physical device/Push.
"""
import os,pathlib,hashlib,io,zipfile,json,subprocess,time,urllib.request,urllib.error,urllib.parse,datetime,uuid,http.cookiejar
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_ENVIRONMENT')=='github-hosted' and os.getenv('SOKNA_QA_DISPOSABLE')=='YES'
assert os.getenv('QA_DB_PASSWORD')=='synthetic-cp116-ci-only'
r=P(os.environ['RUNNER_TEMP']).resolve();here=P(__file__).resolve().parent
out=r/'c50-reprint-receipts';out.mkdir();os.umask(0o077)
receipt={'status':'FAIL','scope':'EXACT_C50_REPRINT_BROWSER_DB','source_commit':os.environ['GITHUB_SHA'],'checks':{},'native_windows':'NOT_RUN','real_device':False,'real_push':False,'distribution_authorized':False}
proc=None
public_php=os.getenv('QA_PUBLIC_PHP','php')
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
 return subprocess.run(['php','-d','error_reporting=-1','-d','display_errors=stderr',str(script),*map(str,args)],input=stdin,capture_output=True,timeout=100)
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
 q=php(here/'public-c50-reprint.php',mode,stdin=stdin)
 if q.returncode:
  import re
  m=re.search(rb'RuntimeException: ([A-Za-z0-9_]+)',q.stderr+q.stdout)
  receipt['local_failure']={'mode':mode,'exit':q.returncode,'check':m.group(1).decode() if m else 'unclassified'};save();raise RuntimeError('LOCAL_'+mode+'_FAILED')
 if q.stderr:
  import re
  receipt.setdefault('php_diagnostics',{})[mode]=[x.decode() for x in re.findall(rb'PHP (Deprecated|Warning|Notice|Fatal error|Parse error):',q.stderr)]
  save()
  if re.search(rb'PHP (Warning|Notice|Fatal error|Parse error):',q.stderr):raise RuntimeError('LOCAL_'+mode+'_PHP_DIAGNOSTIC')
 return json.loads(q.stdout)
try:
 origin=os.environ['QA_LOCAL_ORIGIN'];assert origin in ('HH','HN3')
 if os.getenv('QA_MIXED_PHP')=='YES':
  ck(subprocess.check_output(['php','-r','echo PHP_VERSION;'],text=True)=='8.2.36','local_php_lab_8236_not_field_8234')
  ck(subprocess.check_output([public_php,'-r','echo PHP_MAJOR_VERSION.".".PHP_MINOR_VERSION;'],text=True)=='8.3','public_php_83')
 if origin=='HH':
  h=exact('local','LOCAL-231HH-N08-CONTROLLED-UNIVERSAL-INSTALLABLE.zip','c82eb662b05ec096b6151fdc4e116927aa20eb7a417df514ea57b080acd18e4b');ledger=94
 else:
  h=exact('local','LOCAL-231HN3-DIRECT-HH-N08-QA-NOT-INSTALL.zip','a5dfd76a0f6e48a6caa5e04e4201b13cb8b26b8e182d7a539e29b578ea8fcaca');ledger=97
 rec=json.loads((r/'exact-public/source-receipt.json').read_bytes());gate=json.loads((r/'gate/release-decision.json').read_bytes())
 assert gate['factory_validated_same_zip'] and set(gate['candidate_zip_sha256'])=={rec['target_sha256'],rec['clean_sha256']}
 k=exact('exact-public',rec['clean_file'],rec['clean_sha256']);u=exact('exact-public',rec['target_file'],rec['target_sha256'])
 outer=readzip(h);m=json.loads(outer['release-set.json']);web=outer['artifacts/local/web.zip'];local=readzip(web);public=readzip(k);update=readzip(u);manifest=json.loads(update['manifest.json'])
 ck(H(web)==m['artifacts']['local-web']['sha256'] and m['targets']['local']['managed_tree_sha256']==('538140946bf88eef3cca9450941866890550013b05b18858545c77d98edc9af6' if origin=='HH' else 'c1c84398f29469f84f45f0a81f74965b687ae1953b4067b79da854b56728f00e'),'local_exact_web_identity')
 managed={n[8:]:v for n,v in update.items() if n.startswith('payload/')}
 ck(len(managed)==264 and all(public.get(n)==v for n,v in managed.items()) and manifest['target_managed_tree_sha256']==rec['target_tree_sha256'],'KD_exact_direct_update_payload_equals_clean')
 lroot=r/'next-c21/HK';proot=r/'empty-public';storage=r/'private-public';storage.mkdir();write(local,lroot);write(public,proot)
 q=php(here/'next-db-setup.php',lroot,lroot,out);ck(q.returncode==0 and b'PASS baseline actual setup' in q.stdout,'fresh_exact_HH_setup')
 router=r/'c48-router.php';router.write_text("<?php\n$p=parse_url($_SERVER['REQUEST_URI'],PHP_URL_PATH);if(in_array($p,['/emergency.php','/recovery.php','/setup/api.php','/setup/index.php'],true)||str_starts_with($p,'/assets/'))return false;require "+repr(str(proot/'index.php'))+";\n")
 with (r/'c48-public.log').open('wb') as f:proc=subprocess.Popen([public_php,'-S','127.0.0.1:18080','-t',str(proot),str(router)],stdout=f,stderr=f,cwd=proot,env={**os.environ,'PHP_CLI_SERVER_WORKERS':'4'})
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
 fixture=call('seed');before=call('state')
 from playwright.sync_api import sync_playwright
 with sync_playwright() as pw:
  browser=pw.chromium.launch(channel='chrome',headless=True)
  ctx=browser.new_context(service_workers='block',locale='fa-IR')
  ctx.add_cookies([{'name':cookie.split('=',1)[0],'value':cookie.split('=',1)[1],'url':'http://127.0.0.1:18080/'}])
  ctx.add_init_script("window.__SOKNA_STAFF_TRANSPORT_TEST__={workflowDeadlineMs:2200,resultTimeoutMs:1000,requestTimeoutMs:1200,pollIntervalMs:100};")
  page=ctx.new_page();posts=[];clock={'block':False,'count':0,'delay':0};lost={'enabled':False}
  def stale_html(route):
   response=route.fetch();html=response.text()
   import re
   if 'data-server-now=' in html:
    html=re.sub(r'data-server-now="[^"]+"','data-server-now="'+(datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(seconds=600)).isoformat()+'"',html)
   route.fulfill(response=response,body=html)
  def clock_route(route):
   clock['count']+=1
   if clock['block']:route.abort('failed')
   else:
    if clock['delay']:time.sleep(clock['delay'])
    route.continue_()
  def send_route(route):
   if route.request.method=='POST':
    posts.append(route.request.post_data_json)
    if lost['enabled']:
     response=route.fetch();assert response.status in (200,202);route.abort('failed');return
   route.continue_()
  ctx.route('**/staff/operator/',stale_html);ctx.route('**/api/staff/realtime/clock?*',clock_route);ctx.route('**/api/staff/realtime',send_route)
  page.goto('http://127.0.0.1:18080/staff/operator/')
  page.wait_for_function('()=>!!window.SoknaHallTransport?.mutate')
  page.wait_for_function('()=>window.SoknaHallTransport.canMutate()')
  ck(page.evaluate('()=>Date.now()-Date.parse(window.SoknaLocale.nowInstant())>500000'),'actual_stale_page')
  def invoke(p):
   page.evaluate("(p)=>{window.c50done=false;window.c50res=null;window.SoknaHallTransport.mutate(p).then(x=>window.c50res={ok:true,result:x},e=>window.c50res={ok:false,code:e.code,blocked:e.blocked_before_send}).finally(()=>window.c50done=true)}",p)
  def finish():
   page.wait_for_function('()=>window.c50done');return page.evaluate('()=>window.c50res')
  def wait_post(n):
   for _ in range(150):
    page.wait_for_timeout(50)
    if len(posts)>=n:return
   receipt['post_failure']={'result':page.evaluate('()=>window.c50res'),'clock_count':clock['count'],'ready':page.evaluate('()=>window.SoknaHallTransport.canMutate()')};save()
   raise RuntimeError('POST_NOT_OBSERVED')
  def verify_envelope(e):
   c=datetime.datetime.fromisoformat(e['created_at'].replace('Z','+00:00'));x=datetime.datetime.fromisoformat(e['expires_at'].replace('Z','+00:00'))
   assert abs((datetime.datetime.now(datetime.timezone.utc)-c).total_seconds())<20 and (x-c).total_seconds()==180
  rnd={'action':'order_reprint','order_id':fixture['orders'][0],'request_id':'prep-round-c50-original'}
  clock['block']=True;invoke(rnd);z=finish();ck(z.get('code')=='command_clock_unavailable' and z.get('blocked') and len(posts)==0,'clock_unavailable_no_post')
  ck(call('state')==before,'blocked_no_business_mutation')
  ck(page.evaluate("()=>!Object.keys(localStorage).some(k=>k.includes('staff-command-ledger')&&JSON.parse(localStorage[k]).length)"),'no_phantom_ledger')
  clock['block']=False;clock['delay']=.35;call('periodic');page.wait_for_function('()=>window.SoknaHallTransport.canMutate()');invoke(rnd);wait_post(1);verify_envelope(posts[0]);call('exchange');z=finish()
  ck(z.get('ok') and call('state')['jobs']==before['jobs']+1,'round_reprint_exactly_one_job')
  # True expiry on the genuine Public server must remain terminal with no job.
  old=datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(seconds=300)
  e=dict(request_id='prep-c50-expired-envelope',kind='hall.order_reprint',created_at=old.isoformat(),expires_at=(old+datetime.timedelta(seconds=180)).isoformat(),payload={'order_id':fixture['orders'][1],'request_id':'prep-expired-c50'},**expected)
  st,d=api('/api/staff/realtime',e,cookie)
  if st in (200,202):call('exchange');st,d=api('/api/staff/realtime/result?'+urllib.parse.urlencode({'request_id':e['request_id'],**expected}),cookie=cookie)
  ck((st>=400 or d.get('state')=='expired') and call('state')['jobs']==before['jobs']+1,'true_expiry_no_job')
  # Lost response and delayed Local claim: retain persisted identity across a
  # fresh operator click that supplies a different client request ID.
  allp={'action':'order_reprint','scope':'all','session_id':fixture['session'],'table_id':fixture['table'],'request_id':'prep-all-c50-original'}
  lost['enabled']=True;invoke(allp);wait_post(2);verify_envelope(posts[1]);z=finish();ck(not z.get('ok'),'lost_ack_pending')
  first=dict(posts[1]);clocks=clock['count'];lost['enabled']=False;clock['block']=True
  invoke({**allp,'request_id':'prep-all-c50-second-click'});wait_post(3)
  ck(posts[2]==first and clock['count']==clocks,'retry_preserves_envelope_and_original_payload')
  call('exchange');z=finish();ck(z.get('ok'),'retry_committed')
  after=call('state');ck(after['jobs']==before['jobs']+2 and after['all_jobs']==before['all_jobs']+1 and after['round_jobs']==before['round_jobs']+1,'all_rounds_one_job_and_no_duplicate')
  ck(after['finance']==before['finance'],'financial_rows_unchanged')
  ck(after['ledger']==ledger,'migration_ledger_unchanged')
  browser.close()
 ck(all((lroot/n).read_bytes()==v for n,v in local.items()) and all((proot/n).read_bytes()==v for n,v in public.items()),'all_exact_product_files_unchanged')
 receipt.update(status='PASS_C50_REAL_PREPARATION_REPRINT',origin=origin,local_web_sha256=H(web),kd_clean_sha256=H(k),direct_update_sha256=H(u),php_version=subprocess.check_output(['php','-r','echo PHP_VERSION;'],text=True),public_php_version=subprocess.check_output([public_php,'-r','echo PHP_VERSION;'],text=True),physical_print=False);receipt.pop('last_http_error',None);save();print(receipt['status'],len(receipt['checks']))

finally:
 save()
 if proc:
  proc.terminate()
  try:proc.wait(timeout=5)
  except subprocess.TimeoutExpired:proc.kill();proc.wait()
