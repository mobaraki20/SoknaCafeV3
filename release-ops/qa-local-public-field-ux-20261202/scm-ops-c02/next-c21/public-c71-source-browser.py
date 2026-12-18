"""C50: real authenticated browser preparation reprint over signed Local relay.
Only loopback disposable MariaDB/HTTP. No native Windows or installer invocation.
No release candidate mutation, no physical device/Push.
"""
import os,signal,pathlib,hashlib,io,zipfile,json,subprocess,time,urllib.request,urllib.error,urllib.parse,datetime,uuid,http.cookiejar
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_ENVIRONMENT')=='github-hosted' and os.getenv('SOKNA_QA_DISPOSABLE')=='YES'
assert os.getenv('QA_DB_PASSWORD')=='synthetic-cp116-ci-only'
r=P(os.environ['RUNNER_TEMP']).resolve();here=P(__file__).resolve().parent
out=r/'field-browser-receipts';out.mkdir();os.umask(0o077)
receipt={'status':'FAIL','scope':'EXACT_FIELD_PUBLIC_BROWSER_DB','source_commit':os.environ['GITHUB_SHA'],'checks':{},'native_windows':'NOT_RUN','real_device':False,'real_push':False,'distribution_authorized':False}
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
 q=php(here/'public-field-report-fixture.php',mode,stdin=stdin)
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
 product=os.environ['QA_PUBLIC_FIELD_VERSION'];assert product in ('JX','KF','36A','36B')
 outer=readzip(h);m=json.loads(outer['release-set.json']);web=outer['artifacts/local/web.zip'];local=readzip(web)
 ck(H(web)==m['artifacts']['local-web']['sha256'] and m['targets']['local']['managed_tree_sha256']=='538140946bf88eef3cca9450941866890550013b05b18858545c77d98edc9af6','local_exact_web_identity')
 if product=='JX':
  k=exact('jx','PUBLIC-35JX-CLEAN-QA-NOT-INSTALL.zip','080d62d0288afa345754bd891a0f356b437bf8839bd1c1949a2b7cebc5756cae')
 else:
  rec=json.loads((r/'exact-public/source-receipt.json').read_bytes());gate=json.loads((r/'gate/release-decision.json').read_bytes())
  assert gate['factory_validated_same_zip'] and not gate['production_authorized'] and set(gate['candidate_zip_sha256'])=={rec['target_sha256'],rec['clean_sha256']}
  k=exact('exact-public',rec['clean_file'],('67f3ae388b2a1ce1a950d04b9388af198ce8490869fc70e4394074645a69873c' if product=='36B' else '05f65315f9fbb23ac57930dc6861d7afcb50d9eea7245b65b4999fcb6d11f063' if product=='36A' else 'e867414c079ae3c4a59785d19295f9addb2d54a8a3f126e6fa78a99e40030e8c'))
  u=exact('exact-public',rec['target_file'],('6fe8d723c1cdc52567b5baa70c306b8bc384ec168f2bd4b0dfa4ea7b3d15f56f' if product=='36B' else '8118b1a0686bc5f83ee332bfecfedd4667a4aac7f96628d4de1d90eee7bd8ec6' if product=='36A' else '7509c2a75a669d8aab59ae718aaf238cb2fe399b7a2531da26e8027e7fed1cc1'))
 public=readzip(k)
 lroot=r/'next-c21/HK';proot=r/'empty-public';storage=r/'private-public';storage.mkdir();write(local,lroot);write(public,proot)
 q=php(here/'next-db-setup.php',lroot,lroot,out);ck(q.returncode==0 and b'PASS baseline actual setup' in q.stdout,'fresh_exact_HH_setup')
 router=r/'c48-router.php';router.write_text("<?php\n$p=parse_url($_SERVER['REQUEST_URI'],PHP_URL_PATH);if(in_array($p,['/emergency.php','/recovery.php','/setup/api.php','/setup/index.php'],true)||str_starts_with($p,'/assets/'))return false;require "+repr(str(proot/'index.php'))+";\n")
 with (r/'c48-public.log').open('wb') as f:proc=subprocess.Popen([public_php,'-S','127.0.0.1:18080','-t',str(proot),str(router)],stdout=f,stderr=f,cwd=proot,start_new_session=True,env={**os.environ,'PHP_CLI_SERVER_WORKERS':'4'})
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

 fixture=call('seed');f=call('field-report-seed',json.dumps(fixture).encode());day=f['day'];net=f['expected_net'];ck(net==100000,'real_finance_basis')
 # No Local web process was started. Age the genuine Public heartbeat to
 # reproduce the exact offline read contract while retaining signed projections.
 p=subprocess.run(['php','-r','$p=new PDO("mysql:host=127.0.0.1;port=3306;dbname=sokna_clean_disposable_qa","root",getenv("QA_DB_PASSWORD"));$p->exec("UPDATE installation_heartbeats SET last_seen_at=DATE_SUB(UTC_TIMESTAMP(),INTERVAL 10 MINUTE)");echo $p->query("SELECT COUNT(*) FROM installation_heartbeats WHERE last_seen_at < DATE_SUB(UTC_TIMESTAMP(),INTERVAL 5 MINUTE)")->fetchColumn();'],capture_output=True,check=True)
 ck(p.stdout.strip()==b'1','public_heartbeat_actually_stale')
 q=urllib.parse.urlencode({'from':day,'to':day})
 st,s=api('/staff/reports-adapter?'+q,cookie=cookie);ck(st==200 and int(s['report']['summary']['net_sales'])==net and s['staff_meta']['stale'] is True,'actual_public_offline_report_matches_local')
 # Setup and signed pairing use the exact previously accepted bytes.
 # This test is source-only: restart a disposable web process with the
 # pinned overlay; never alter setup integrity verification or release IDs.
 os.killpg(proc.pid,signal.SIGTERM);proc.wait(timeout=10);proc=None
 delta=json.loads((here/'public-c71-delta.json').read_text());ck(H(k)==delta['base_sha256'],'exact_overlay_base')
 for name,pins in delta['files'].items():ck(H((proot/name).read_bytes())==pins['before'],'before_'+name)
 subprocess.run(['git','apply','--check','-'],cwd=proot,input=delta['patch'].encode(),check=True)
 subprocess.run(['git','apply','-'],cwd=proot,input=delta['patch'].encode(),check=True)
 for name,pins in delta['files'].items():ck(H((proot/name).read_bytes())==pins['after'],'after_'+name)
 ck(all((proot/n).read_bytes()==v for n,v in public.items() if n not in delta['files']),'unchanged_exact_source_bytes')
 with (r/'c71-public-overlay.log').open('wb') as log:
  proc=subprocess.Popen([public_php,'-S','127.0.0.1:18080','-t',str(proot),str(router)],stdout=log,stderr=log,cwd=proot,start_new_session=True,env={**os.environ,'PHP_CLI_SERVER_WORKERS':'4'})
 for _ in range(50):
  try:
   if request('/__sokna_route_probe__')[0]==204:break
  except OSError:pass
  time.sleep(.2)
 else:raise RuntimeError('OVERLAY_HTTP_NOT_READY')
 from playwright.sync_api import sync_playwright
 from datetime import date,timedelta
 with sync_playwright() as pw:
  browser=pw.chromium.launch(channel='chrome',headless=True)
  ctx=browser.new_context(service_workers='block',locale='fa-IR',viewport={'width':1366,'height':920},accept_downloads=True)
  ctx.add_cookies([{'name':cookie.split('=',1)[0],'value':cookie.split('=',1)[1],'url':'http://127.0.0.1:18080/'}])
  page=ctx.new_page();errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
  page.goto('http://127.0.0.1:18080/staff/health/')
  page.wait_for_selector('.sc-public-health__operator-status.is-offline',timeout=20000)
  page.wait_for_function('()=>document.querySelector("[data-health-helper=runtime]")?.title.length>0')
  runtime=page.locator('[data-health-helper=runtime]');receipt['runtime_version']={'display':runtime.inner_text(),'canonical':runtime.get_attribute('title')};save()
  ck('231HH' in runtime.inner_text() and 'workspace.' in runtime.get_attribute('title') and 'workspace.' not in runtime.inner_text(),'historical_local_short_label_canonical_title')
  def tab(k):return page.locator('[data-health-tab="'+k+'"]')
  def styles(k):
   return tab(k).evaluate("(e)=>{const s=getComputedStyle(e);return {background:s.backgroundColor,color:s.color,border:s.borderTopColor,weight:s.fontWeight,outline:s.outlineStyle,decoration:s.textDecorationLine,selected:e.getAttribute('aria-selected'),focus:e.matches(':focus-visible')}}")
  def check_visual(key,stage):
   page.wait_for_function('(k)=>document.querySelector("[data-health-tab="+k+"]")?.getAttribute("aria-selected")==="true"',arg=key)
   state={k:styles(k) for k in ('health','relay','technical')};receipt.setdefault('computed',{})[stage]=state;save()
   active=state[key];others=[v for k,v in state.items() if k!=key]
   ck(active['background']!='rgba(0, 0, 0, 0)' and all(v['background']=='rgba(0, 0, 0, 0)' for v in others),'only_selected_filled_'+stage)
   ck(all(v['border']!=active['border'] for v in others) and active['selected']=='true' and all(v['selected']=='false' for v in others),'only_selected_border_'+stage)
   ck(page.locator('[data-health-panel="'+key+'"]').is_visible() and page.locator('[data-health-panel]:visible').count()==1,'panel_'+stage)
  tab('technical').click();page.mouse.move(10,10);check_visual('technical','desktop_pointer_out')
  page.screenshot(path=str(out/'health-technical-desktop-pointer-out.png'),full_page=True)
  tab('relay').hover();check_visual('technical','desktop_hover_inactive')
  ck(styles('relay')['decoration']=='underline','hover_distinct_underline')
  page.screenshot(path=str(out/'health-technical-desktop-hover-relay.png'),full_page=True)
  tab('technical').focus();page.keyboard.press('Home');check_visual('health','keyboard_home')
  ck(styles('health')['focus'] and styles('health')['outline']!='none','keyboard_focus_ring')
  page.keyboard.press('End');check_visual('technical','keyboard_end')
  page.mouse.move(10,10);page.set_viewport_size({'width':390,'height':844});check_visual('technical','mobile')
  page.screenshot(path=str(out/'health-technical-mobile.png'),full_page=True)
  page.set_viewport_size({'width':1366,'height':920})
  page.goto('http://127.0.0.1:18080/staff/reports/');page.wait_for_selector('[data-report-form]')
  page.wait_for_function('()=>!document.querySelector("[data-reports]").hasAttribute("aria-busy")')
  # Invalidate only the aggregate report range through the actual date control.
  other=(date.fromisoformat(day)+timedelta(days=400)).isoformat()
  selector='[data-report-form] input[name="to"]';page.wait_for_function('(s)=>document.querySelector(s)?.dataset.jalaliEnhanced==="1"',arg=selector)
  value=page.evaluate('d=>{const p=Object.fromEntries(new Intl.DateTimeFormat("en-US-u-ca-persian",{year:"numeric",month:"2-digit",day:"2-digit",timeZone:"Asia/Tehran"}).formatToParts(new Date(d+"T12:00:00Z")).map(x=>[x.type,x.value]));return p.year+"/"+p.month+"/"+p.day}',other)
  field=page.locator(selector+' + .sc-jalali-control input.sc-jalali-date');field.fill(value);field.press('Tab')
  ck(page.locator(selector).input_value()==other and not page.locator('[data-report-section="overview"]').is_visible(),'aggregate_range_invalidated')
  page.locator('[data-report-section-nav] a[href="#report-invoices"]').click()
  archive=page.locator('[data-public-invoices]');archive.wait_for(state='visible')
  ck(not page.locator('.sc-report-filter-toolbar').is_visible() and not page.locator('[data-remote-report-coverage]').is_visible(),'archive_independent_filter_and_coverage')
  page.wait_for_function('()=>document.querySelector("[data-invoice-list] [data-invoice-id]")!==null')
  ck('تاریخی' in page.locator('[data-invoice-scope]').inner_text(),'archive_historical_disclosure')
  row=page.locator('[data-invoice-id="'+str(f['settlement_id'])+'"]');row.click()
  page.wait_for_function('()=>document.querySelector("[data-invoice-detail]")?.textContent.includes("تاریخی")')
  ck(page.locator('[data-invoice-detail]').is_visible(),'actual_offline_archive_detail_when_aggregate_invalid')
  page.screenshot(path=str(out/'archive-independent-desktop.png'),full_page=True)
  page.locator('[data-report-section-nav] a[href="#report-overview"]').click()
  ck(page.locator('.sc-report-filter-toolbar').is_visible() and not archive.is_visible() and not page.locator('[data-report-section="overview"]').is_visible(),'return_to_invalid_aggregate_preserves_guard')
  receipt['browser_page_errors']=errors;ck(not errors,'no_browser_page_error');browser.close()
 ck(all(H((proot/n).read_bytes())==pins['after'] for n,pins in delta['files'].items()),'overlay_bytes_unchanged_after_test')
 receipt.update(status='PASS_C71_PUBLIC_SOURCE_VISUAL_ARCHIVE',public_clean_sha256=H(k),source_overlay=delta['files'],actual_signed_projection=True,local_web_process=False,field_installation=False,production_authorized=False,package_created=False)
 save();print(receipt['status'],len(receipt['checks']))
finally:
 save()
 if proc:
  os.killpg(proc.pid,signal.SIGTERM)
  try:proc.wait(timeout=5)
  except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
