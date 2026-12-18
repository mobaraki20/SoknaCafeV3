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
 q=php(here/'public-c72-f04-fixture.php',mode,stdin=stdin)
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
 origin='HN5';product='36C'
 web=exact('local','LOCAL-231HN5-CLEAN-WEB-QA-NOT-INSTALL.zip','612c8de0a9f928b1e759019035090773bf33fa21c6c1668086889e32db644475');local=readzip(web)
 if product=='JX':
  k=exact('jx','PUBLIC-35JX-CLEAN-QA-NOT-INSTALL.zip','080d62d0288afa345754bd891a0f356b437bf8839bd1c1949a2b7cebc5756cae')
 else:
  rec=json.loads((r/'exact-public/source-receipt.json').read_bytes());gate=json.loads((r/'gate/release-decision.json').read_bytes())
  assert gate['factory_validated_same_zip'] and not gate['production_authorized'] and set(gate['candidate_zip_sha256'])=={rec['target_sha256'],rec['clean_sha256']}
  k=exact('exact-public',rec['clean_file'],('e4bf2734d2f7f6fd4910aae670753e42ce5a749d26fa8d4f8f48f3fa0bf1e2df' if product=='36C' else '67f3ae388b2a1ce1a950d04b9388af198ce8490869fc70e4394074645a69873c' if product=='36B' else '05f65315f9fbb23ac57930dc6861d7afcb50d9eea7245b65b4999fcb6d11f063' if product=='36A' else 'e867414c079ae3c4a59785d19295f9addb2d54a8a3f126e6fa78a99e40030e8c'))
  u=exact('exact-public',rec['target_file'],('864f77defb6b56210996aa9303fbc1119881a6a7b3db0f88cf46b8d9bb69a821' if product=='36C' else '6fe8d723c1cdc52567b5baa70c306b8bc384ec168f2bd4b0dfa4ea7b3d15f56f' if product=='36B' else '8118b1a0686bc5f83ee332bfecfedd4667a4aac7f96628d4de1d90eee7bd8ec6' if product=='36A' else '7509c2a75a669d8aab59ae718aaf238cb2fe399b7a2531da26e8027e7fed1cc1'))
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

 def apply_overlay(root,raw,original,name):
  d=json.loads((here/name).read_text());ck(H(raw)==d['base_sha256'],name+'_base')
  for n,pins in d['files'].items():ck(H((root/n).read_bytes())==pins['before'],name+'_before_'+n)
  subprocess.run(['git','apply','--check','-'],cwd=root,input=d['patch'].encode(),check=True)
  subprocess.run(['git','apply','-'],cwd=root,input=d['patch'].encode(),check=True)
  for n,pins in d['files'].items():ck(H((root/n).read_bytes())==pins['after'],name+'_after_'+n)
  ck(all((root/n).read_bytes()==v for n,v in original.items() if n not in d['files']),name+'_unaffected_bytes')
  return d
 ld=apply_overlay(lroot,web,local,'local-c72-f04-delta.json')
 f=call('c72-f04');day=f['day'];net=f['summary']['net_sales'];receipt['local_financial_readback']=f;save()
 # Actual exact 36C installed from the frozen package. No source overlay on Public.
 pd=json.loads((here/'public-c72-cont-delta.json').read_text())
 ck(all(H((proot/name).read_bytes())==pins['after'] for name,pins in pd['files'].items()),'exact_36c_product_delta')
 def report(action,sections='',d=day,auth=cookie):
  return api('/staff/reports-adapter?'+urllib.parse.urlencode(dict(action=action,sections=sections,from_=d)).replace('from_=','from=')+'&to='+d,cookie=auth)
 # Verify signed reports before and after the genuine heartbeat ages.
 st,a=report('department_sales');ck(st==200,'department_fresh_admitted')
 allrows=a['department_sales'];ck(allrows['totals']['net_sales']==net,'all_reconcile')
 for kf,lf in [('gross','gross_sales'),('discount','discount_total'),('tax','net_tax_amount')]:ck(allrows['totals'][kf]==f['summary'][lf],'reconciled_'+kf)
 ck(allrows['totals']==f['department']['totals'],'local_department_same')
 st,b=report('department_sales','kitchen,hot_bar');ck(st==200 and b['department_sales']['totals']==f['selected']['totals'],'mixed_selected_once')
 ck(any(g['section']=='mixed' for g in b['department_sales']['groups']),'mixed_group_present')
 st,c=report('historical_category_sales');ck(st==200,'category_admitted');cats=c['historical_category_sales']
 ck(cats['totals']==allrows['totals'],'historical_category_same_money')
 ck({g['quality'] for g in cats['groups']}=={'unknown','migrated_current','exact_order'},'historical_quality_separate')
 ck(any(g['category_id']==f['category_id'] and 'Historical C72' in g['names'] and g['quality']=='exact_order' for g in cats['groups']),'historic_category_after_rename_move_delete')
 p=subprocess.run(['php','-r','$p=new PDO("mysql:host=127.0.0.1;port=3306;dbname=sokna_clean_disposable_qa","root",getenv("QA_DB_PASSWORD"));$p->exec("UPDATE installation_heartbeats SET last_seen_at=DATE_SUB(UTC_TIMESTAMP(),INTERVAL 10 MINUTE)");echo $p->query("SELECT COUNT(*) FROM installation_heartbeats WHERE last_seen_at < DATE_SUB(UTC_TIMESTAMP(),INTERVAL 5 MINUTE)")->fetchColumn();'],capture_output=True,check=True)
 ck(p.stdout.strip()==b'1','public_heartbeat_actually_stale')
 # Exact newly hardened archive and export admissions on an actual signed model.
 st,iv=api('/staff/reports-adapter?action=invoice_history',cookie=cookie);ck(st==200 and iv['invoice_history']['coverage']['historical_only'],'invoice_archive_stale_valid')
 invoice=iv['invoice_history']['rows'][0]
 st,detail=api('/staff/reports-adapter?action=invoice_detail&id='+str(invoice['id']),cookie=cookie);ck(st==200 and detail['invoice']['id']==invoice['id'],'invoice_detail_stale_valid')
 st,empty=api('/staff/reports-adapter?action=invoice_history&q=c72-no-matching-disposable-invoice',cookie=cookie);ck(st==200 and not empty['invoice_history']['rows'],'valid_empty_distinct_from_unavailable')
 st,summary=api('/staff/reports-adapter?from='+day+'&to='+day,cookie=cookie);ck(st==200 and summary['staff_meta']['stale'] and len(summary.get('projected_export_snapshot',''))==64,'offline_export_pin')
 pin=summary['projected_export_snapshot']
 for action in ['export_current','export_analytical_projection']:
  path='/staff/reports-adapter?'+urllib.parse.urlencode(dict(action=action,from_=day)).replace('from_=','from=')+'&to='+day+'&snapshot='+pin
  st,raw,headers=request(path,cookie=cookie)
  mime=headers.get_content_type()
  disposition=headers.get('Content-Disposition','')
  filename=f'sokna-public-projection-{day}-{day}.xlsx'
  ck(st==200 and raw[:4]==b'PK\x03\x04','actual_'+action)
  ck(mime=='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','mime_'+action)
  ck(f'filename="{filename}"' in disposition,'filename_'+action)
  from openpyxl import load_workbook
  book=load_workbook(io.BytesIO(raw),data_only=True)
  ck(book.sheetnames==['README','Overview','Daily','Destinations','Top_Items'],'workbook_sheets_'+action)
  notes={str(row[0]):row[1] for row in list(book['README'].values)[1:] if row and row[0] is not None}
  ck(notes.get('از')==day and notes.get('تا')==day and notes.get('شناسه snapshot')==pin,'workbook_range_snapshot_'+action)
  ck(notes.get('نوع خروجی')==('تحلیلی محدود Public' if action=='export_analytical_projection' else 'خلاصه همگام‌شده Public'),'workbook_scope_'+action)
  metrics={row[0]:row[1] for row in list(book['Overview'].values)[1:] if row and row[0] is not None}
  for metric,value in [('net_sales',net),('gross_sales',f['summary']['gross_sales']),('discount_total',f['summary']['discount_total']),('net_tax_amount',f['summary']['net_tax_amount'])]:
   ck(metrics.get(metric)==value,'workbook_'+metric+'_'+action)
  daily_rows=list(book['Daily'].values)[1:]
  ck(len(daily_rows)==1 and daily_rows[0][0]==day and daily_rows[0][2]==net,'workbook_daily_range_'+action)
  destination_rows=list(book['Destinations'].values)[1:]
  ck(bool(destination_rows) and sum(int(row[2] or 0) for row in destination_rows)==net,'workbook_destination_reconcile_'+action)
  ck(len(list(book['Top_Items'].values)[1:])<=20,'workbook_top_items_bound_'+action)
  for sheet in book.worksheets:
   ck(bool(sheet.auto_filter.ref) and sheet.freeze_panes=='A2','workbook_filter_freeze_'+sheet.title+'_'+action)
  book.close()
  st,_=api(path.replace(pin,'0'*64),cookie=cookie);ck(st==409,'wrong_snapshot_'+action)

 st,a=report('department_sales');ck(st==200 and a['department_sales']['totals']==allrows['totals'] and a['department_sales']['coverage']['historical_only'],'offline_same_departments')
 st,c=report('historical_category_sales');ck(st==200 and c['historical_category_sales']['groups']==cats['groups'] and c['historical_category_sales']['coverage']['historical_only'],'offline_same_categories')
 from datetime import date,timedelta
 outside=(date.fromisoformat(day)-timedelta(days=400)).isoformat()
 st,_=report('department_sales',d=outside);ck(st==409,'out_of_coverage_refused')
 anon=urllib.request.build_opener(NoRedirect(),urllib.request.ProxyHandler({}))
 try:q=anon.open('http://127.0.0.1:18080/staff/reports-adapter?action=department_sales&from='+day+'&to='+day)
 except urllib.error.HTTPError as ex:q=ex
 ck(q.status in (302,303,401,403),'unauthenticated_refused')
 import csv
 from playwright.sync_api import sync_playwright
 with sync_playwright() as pw:
  browser=pw.chromium.launch(channel='chrome',headless=True)
  ctx=browser.new_context(service_workers='block',locale='fa-IR',viewport={'width':1366,'height':920},accept_downloads=True)
  ctx.add_cookies([{'name':cookie.split('=',1)[0],'value':cookie.split('=',1)[1],'url':'http://127.0.0.1:18080/'}])
  page=ctx.new_page();errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
  page.goto('http://127.0.0.1:18080/staff/reports/');root=page.locator('[data-department-report]');root.locator('summary').click()
  def enter_visible_report_date(container,name,iso_day,check_name):
   field=container.locator('input[name="'+name+'"]')
   if field.get_attribute('data-jalali-enhanced')=='1' or not field.is_visible():
    jalali=page.evaluate('d=>{const p=Object.fromEntries(new Intl.DateTimeFormat("en-US-u-ca-persian",{year:"numeric",month:"2-digit",day:"2-digit",timeZone:"Asia/Tehran"}).formatToParts(new Date(d+"T12:00:00Z")).map(x=>[x.type,x.value]));return p.year+"/"+p.month+"/"+p.day}',iso_day)
    visible=container.locator('input[name="'+name+'"] + .sc-jalali-control input.sc-jalali-date')
    visible.wait_for(state='visible',timeout=10000)
    ck(visible.is_visible(),check_name+'_visible_control')
    visible.fill(jalali);visible.press('Tab')
   else:
    field.fill(iso_day)
   ck(field.input_value()==iso_day,check_name)
  for name in ['from','to']:
   enter_visible_report_date(root,name,day,'actual_date_'+name)
  root.locator('button[type=submit]').click();root.locator('[data-department-export]:enabled').wait_for()
  def csv_check(key):
   ui=root.locator('tbody tr').evaluate_all('(rs)=>rs.map(r=>Array.from(r.cells,c=>c.textContent))')
   with page.expect_download() as dl:root.locator('[data-department-export]').click()
   dest=out/(key+'.csv');dl.value.save_as(dest)
   rows=list(csv.reader(io.StringIO(dest.read_text(encoding='utf-8-sig'))))[6:]
   norm=lambda s:s.translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹','0123456789')).replace('٬','').replace('−','-').replace('\u200e','')
   ck(rows==[[r[0]]+[norm(x) for x in r[1:]] for r in ui],key+'_csv_equal_visible')
   ck('آفلاین' in root.locator('[data-department-status]').inner_text(),key+'_offline_label')
  csv_check('departments');page.screenshot(path=str(out/'departments.png'),full_page=False)
  root.locator('select[name=kind]').select_option('historical_category_sales');root.locator('button[type=submit]').click();root.locator('[data-department-export]:enabled').wait_for()
  csv_check('categories');page.screenshot(path=str(out/'categories.png'),full_page=False)

  # C75 F02: real stale/offline readback plus controlled rendering of all three status states.
  st,offline=api('/api/staff/connectivity',cookie=cookie)
  ck(st==200 and offline.get('ok') is True and offline.get('state')=='offline' and offline.get('connectivity',{}).get('local_fresh') is False,'F02_actual_local_offline_api')
  page.goto('http://127.0.0.1:18080/staff/health/')
  page.locator('[data-public-health]').wait_for()
  page.wait_for_function("() => document.querySelector('[data-health-summary]')?.classList.contains('is-offline')")
  offline_text=page.locator('[data-health-summary]').inner_text()
  ck('ارتباط با سامانهٔ کافه قطع است' in offline_text,'F02_actual_offline_red_status')
  page.screenshot(path=str(out/'health-offline-actual.png'),full_page=False)
  now=datetime.datetime.now(datetime.timezone.utc).isoformat()
  old=(datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(minutes=10)).isoformat()
  empty_relay={'queued':0,'claimed':0,'claimed_stale':0,'expired_due':0,'error':False,'detail_error':False,'queue_by_kind':[],'pending_samples':[],'pending_error':False,'recent_terminal':[],'terminal_error':False,'last_failure':None,'last_successful_at':now}
  health_states={
   'ok':{'ok':True,'state':'ok','connectivity':{'local_fresh':True,'last_seen_at':now,'runtime_status':'healthy','local_version':'232A'},'operation_route_available':True,'relay':empty_relay,'relay_stalled':False,'relay_round_trip_fresh':True,'health_reason':'healthy','heartbeat_age_seconds':2},
   'degraded':{'ok':True,'state':'degraded','connectivity':{'local_fresh':True,'last_seen_at':now,'runtime_status':'unverified','local_version':'232A'},'operation_route_available':True,'relay':empty_relay,'relay_stalled':False,'relay_round_trip_fresh':False,'health_reason':'runtime_unverified','heartbeat_age_seconds':2},
   'offline':{'ok':True,'state':'offline','connectivity':{'local_fresh':False,'last_seen_at':old,'runtime_status':'stale','local_version':'232A'},'operation_route_available':False,'relay':empty_relay,'relay_stalled':False,'relay_round_trip_fresh':False,'health_reason':'local_heartbeat_stale','heartbeat_age_seconds':600}
  }
  selected={'state':'ok'}
  def health_mock(route):
   route.fulfill(status=200,content_type='application/json',body=json.dumps(health_states[selected['state']],ensure_ascii=False))
  page.route('**/api/staff/connectivity',health_mock)
  for state,css in [('ok','is-ok'),('degraded','is-warning'),('offline','is-offline')]:
   selected['state']=state
   page.reload(wait_until='domcontentloaded')
   page.locator('[data-health-summary]').wait_for()
   page.wait_for_function("(cls)=>document.querySelector('[data-health-summary]')?.classList.contains(cls)",arg=css)
   ck(css in page.locator('[data-health-summary]').get_attribute('class'),f'F02_render_{state}')
  page.unroute('**/api/staff/connectivity',health_mock)
  page.goto('http://127.0.0.1:18080/staff/health/')
  page.locator('[data-health-tab="technical"]').click()
  tools_box=page.locator('[data-health-technical-tools]')
  tools_box.wait_for(state='visible')
  page.locator('[data-health-download]').wait_for(state='visible')
  page.locator('[data-health-probe-button]').wait_for(state='visible')
  nav=page.locator('.sc-public-health-nav')
  nav_box=nav.bounding_box()
  tabs_box=page.locator('.sc-public-health-nav>.sc-tabs').bounding_box()
  refresh_box=page.locator('.sc-public-health-nav>.sc-refresh-action').bounding_box()
  tools_rect=tools_box.bounding_box()
  ck(all(x is not None for x in [nav_box,tabs_box,refresh_box,tools_rect]),'F03_desktop_toolbar_boxes')
  ck(max(tabs_box['y'],refresh_box['y'],tools_rect['y'])-min(tabs_box['y'],refresh_box['y'],tools_rect['y'])<=6,'F03_desktop_same_toolbar_row')
  ck(tools_rect['x']>=nav_box['x']-1 and tools_rect['x']+tools_rect['width']<=nav_box['x']+nav_box['width']+1,'F03_desktop_actions_inside_toolbar')
  page.screenshot(path=str(out/'health-technical-desktop.png'),full_page=False)
  page.set_viewport_size({'width':390,'height':844})
  page.reload(wait_until='domcontentloaded')
  page.locator('[data-health-tab="technical"]').click()
  page.locator('[data-health-technical-tools]').wait_for(state='visible')
  mobile_nav=page.locator('.sc-public-health-nav').evaluate("(e)=>({x:e.getBoundingClientRect().x,width:e.getBoundingClientRect().width,scroll:e.scrollWidth,client:e.clientWidth})")
  mobile_tools=page.locator('[data-health-technical-tools]').bounding_box()
  ck(mobile_nav['x']>=0 and mobile_nav['x']+mobile_nav['width']<=391 and mobile_nav['scroll']<=mobile_nav['client']+2,'F03_mobile_no_horizontal_overflow')
  ck(mobile_tools is not None and mobile_tools['x']>=mobile_nav['x']-1 and mobile_tools['x']+mobile_tools['width']<=mobile_nav['x']+mobile_nav['width']+1,'F03_mobile_actions_inside_toolbar')
  ck(page.locator('[data-health-download]').is_visible() and page.locator('[data-health-probe-button]').is_visible(),'F03_mobile_actions_visible')
  page.screenshot(path=str(out/'health-technical-mobile.png'),full_page=False)
  # F05 actual invoice archive UI: bounded stale snapshot, list, and detail.
  page.set_viewport_size({'width':1366,'height':920})
  page.goto('http://127.0.0.1:18080/staff/reports/')
  invoice_tab=page.locator('#report-tab-invoices')
  ck(invoice_tab.count()==1,'F05_invoice_tab_available')
  invoice_tab.click()
  invoice_root=page.locator('[data-public-invoices]')
  invoice_rows=invoice_root.locator('[data-invoice-id]')
  invoice_rows.first.wait_for()
  scope_text=invoice_root.locator('[data-invoice-scope]').inner_text()
  ck('پوشش همگام‌شده' in scope_text and 'آخرین همگام‌سازی' in scope_text and 'تاریخی فقط‌خواندنی' in scope_text,'F05_ui_stale_scope_and_sync_time')
  invoice_rows.first.click()
  detail_box=invoice_root.locator('[data-invoice-detail]')
  detail_box.wait_for(state='visible')
  detail_box.locator('.sc-invoice-standard, .sc-alert--warning').first.wait_for(state='visible',timeout=25000)
  detail_text=detail_box.inner_text()
  detail_standard_count=detail_box.locator('.sc-invoice-standard').count()
  detail_warning_count=detail_box.locator('.sc-alert--warning').count()
  page.screenshot(path=str(out/'invoice-detail-debug.png'),full_page=False)
  print('F05_DETAIL_DEBUG',json.dumps({'text':detail_text,'standard_count':detail_standard_count,'warning_count':detail_warning_count},ensure_ascii=False))
  ck(detail_standard_count==1 and detail_warning_count==0,'F05_ui_invoice_detail_rendered')
  # F08 actual browser control: no Local web/relay process is running during this Public-only download.
  page.goto('http://127.0.0.1:18080/staff/reports/')
  main_form=page.locator('[data-report-form]')
  main_form.wait_for(state='visible')
  for name in ['from','to']:
   enter_visible_report_date(main_form,name,day,'F08_actual_date_'+name)
  main_form.locator('button[type="submit"]').click()
  page.wait_for_function("""() => {
   const a=document.querySelector('[data-export-analytical]');
   if(!a||a.getAttribute('aria-disabled')!=='false')return false;
   const u=new URL(a.href,window.location.href);
   return /^[0-9a-f]{64}$/i.test(u.searchParams.get('snapshot')||'');
  }""",timeout=30000)
  page.locator('.sc-report-export-disclosure>summary').click()
  analytical_link=page.locator('[data-export-analytical]')
  ck(analytical_link.is_visible() and analytical_link.get_attribute('aria-disabled')=='false','F08_analytical_ui_enabled')
  ui_href=analytical_link.get_attribute('href')
  ui_snapshot=urllib.parse.parse_qs(urllib.parse.urlparse(ui_href).query).get('snapshot',[''])[0]
  ck(ui_snapshot==pin and len(ui_snapshot)==64,'F08_ui_snapshot_matches_api')
  page.screenshot(path=str(out/'public-f08-analytical-ready.png'),full_page=False)
  expected_filename=f'sokna-public-projection-{day}-{day}.xlsx'
  with page.expect_response(lambda response:'export_analytical_projection' in response.url and response.status==200,timeout=20000) as ui_response:
   with page.expect_download(timeout=20000) as ui_download:
    analytical_link.click()
  ui_response=ui_response.value
  downloaded=ui_download.value
  ui_path=out/'public-36c-ui-analytical.xlsx'
  downloaded.save_as(ui_path)
  ui_bytes=ui_path.read_bytes()
  response_bytes=ui_response.body()
  ui_mime=ui_response.headers.get('content-type','').split(';',1)[0].strip().lower()
  ui_disposition=ui_response.headers.get('content-disposition','')
  ck(ui_response.status==200 and ui_mime=='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','F08_ui_download_mime')
  ck(expected_filename in ui_disposition and downloaded.suggested_filename==expected_filename,'F08_ui_download_filename')
  ck(ui_bytes==response_bytes,'F08_ui_download_bytes_match_response')
  ck(ui_bytes[:4]==b'PK\\x03\\x04','F08_ui_download_real_xlsx')
  ui_book=load_workbook(io.BytesIO(ui_bytes),data_only=True)
  ck(ui_book.sheetnames==['README','Overview','Daily','Destinations','Top_Items'],'F08_ui_workbook_sheets')
  ui_notes={str(row[0]):row[1] for row in list(ui_book['README'].values)[1:] if row and row[0] is not None}
  ck(ui_notes.get('از')==day and ui_notes.get('تا')==day and ui_notes.get('شناسه snapshot')==pin and ui_notes.get('نوع خروجی')=='تحلیلی محدود Public','F08_ui_workbook_scope_range_snapshot')
  ui_metrics={row[0]:row[1] for row in list(ui_book['Overview'].values)[1:] if row and row[0] is not None}
  ck(ui_metrics.get('net_sales')==net,'F08_ui_workbook_financial_reconcile')
  ui_book.close()
  screenshot_bytes=(out/'public-f08-analytical-ready.png').read_bytes()
  receipt['local_web_process']=False
  receipt['public_only_download_after_local_disconnect']=True
  receipt['public_xlsx_ui_download']={'filename':downloaded.suggested_filename,'mime':ui_mime,'size_bytes':len(ui_bytes),'sha256':H(ui_bytes),'snapshot':ui_snapshot,'from':day,'to':day,'screenshot_sha256':H(screenshot_bytes)}
  save()
  ck(not errors,'no_browser_page_error');browser.close()
 receipt.update(status='PASS_C75_EXACT_36C_PUBLIC_BROWSER_F02_F05_F08',package_created=True,public_clean_sha256=H(k),public_overlay_applied=False,production_authorized=False,local_web_process=False,source_overlays=[ld['files'],pd['files']])
 save();print(receipt['status'],len(receipt['checks']))
finally:
 save()
 if proc:
  os.killpg(proc.pid,signal.SIGTERM)
  try:proc.wait(timeout=5)
  except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
