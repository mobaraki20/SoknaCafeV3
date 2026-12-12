import pathlib,json,os,sys,csv,io
from playwright.sync_api import sync_playwright,expect
W=pathlib.Path(sys.argv[1]);F=json.loads((W/'cp144-fixture.json').read_text());Q=json.loads((W/'department-reference.json').read_text())
assert os.getenv('SOKNA_QA_DISPOSABLE')=='YES' and (W/'.disposable-gate').is_file()
P='http://127.0.0.1:18766/public'
def ck(v,n):
 assert v,n
 print('PASS',n,flush=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('SOKNA_CHROMIUM') or None,headless=True)
 c=b.new_context(service_workers='block',viewport={'width':390,'height':844},accept_downloads=True);p=c.new_page()
 p.route('**/*',lambda r:r.continue_() if r.request.url.startswith('http://127.0.0.1:18766/') else r.abort())
 p.goto(P+'/staff/login')
 u=next(u for u in F['users'] if u['name']=='qa-target');key='user:'+str(u['id'])
 h=p.locator('[data-login-selection]');h.wait_for(state='attached')
 if h.input_value()!=key:
  p.locator('.sc-login-flow-change').click();p.locator(f'[data-login-account][data-account-key="{key}"]').click();p.locator('.sc-login-stable-picker').wait_for(state='hidden')
 p.locator('input[name=password]').fill(u['password'])
 with p.expect_navigation():p.locator('form[data-login-form] button[type=submit]').click()
 ck('/login' not in p.url,'actual Public login')
 url=P+'/staff/reports-adapter'
 def query(sections,frm=Q['from']):
  return c.request.get(url,params={'action':'department_sales','from':frm,'to':Q['to'],'sections':sections})
 r=query('')
 ck(r.status==409 and r.json().get('staff_meta',{}).get('freshness',{}).get('reason')=='replication_lag','unacked V1 archive stays stale')
 import subprocess
 helper=pathlib.Path(__file__).with_name('department-sync-c07.php')
 subprocess.run(['php',str(helper),str(W/'local')],check=True)
 r=query('')
 try: j=r.json()
 except Exception: j={}
 print('DEPARTMENT_HTTP',json.dumps({'status':r.status,'code':j.get('code',j.get('error')),'stale':j.get('staff_meta',{}).get('stale'),'freshness_reason':(j.get('staff_meta',{}).get('freshness') or {}).get('reason'),'diagnostic':j.get('diagnostic')}),flush=True)
 ck(r.ok,'signed archive all 366 days')
 ck(r.json()['department_sales']['totals']==Q['all'],'exact Local/Public total including positive tax')
 r=query('hot_bar,kitchen');ck(r.ok and r.json()['department_sales']['totals']==Q['selected'],'combined selection no duplicate mixed sale')
 raw=c.request.get(P+'/api/staff/read?model=reports')
 ck(raw.ok and 'department_sales_archive' not in raw.json().get('payload',{}),'raw staff report archive withheld')
 for params in ({},{'from':Q['to'],'to':Q['to']},{'action':'sales_support'}):
  r=c.request.get(url,params=params)
  ck((r.ok or (r.status==409 and r.json().get('code')=='report_archive_item_scope_unavailable')) and 'department_sales_archive' not in r.text(),'ordinary report/support does not disclose archive')
 legacy=c.request.get(url,params={'from':Q['from'],'to':Q['to']})
 ck(legacy.ok and legacy.json()['report']['summary']['net_sales']==Q['all']['net_sales'] and len(legacy.json()['report']['top_items'])==20,'lossless compact legacy archive preserves historical totals and top items')
 ck(query('invalid').status==409,'invalid selection refused')
 ck(query('','1900-01-01').status==409,'out-of-scope range refused')
 asset=c.request.get(P+'/assets/department-report-c05.js');ck(asset.ok and 'javascript' in asset.headers.get('content-type','') and 'data-department-report' in asset.text(),'department JS served by Public kernel')
 p.goto(P+'/staff/reports');panel=p.locator('[data-department-report]');panel.locator('summary').click()
 for name in ('from','to'):
  visible=panel.locator(f'[name={name}] + .sc-jalali-control .sc-jalali-date')
  visible.wait_for()
  val=p.evaluate("(d)=>window.SoknaJalali.gregorianToJalali(...d.split('-').map(Number)).join('/')",Q[name])
  visible.fill(val);visible.press('Tab')
  ck(panel.locator(f'[name={name}]').input_value()==Q[name],'Jalali visible date '+name)
 panel.locator('[value=hot_bar]').check();panel.locator('[value=kitchen]').check()
 panel.locator('button[type=submit]').click()
 exp=panel.locator('[data-department-export]');expect(exp).to_be_enabled(timeout=10000)
 ck(panel.locator('[data-department-rows] tr').count()>1,'filled department table')
 dims=panel.evaluate("""e=>({panel:e.clientWidth,form:e.querySelector('form').scrollWidth,wrap:e.querySelector('.sc-table-wrap').clientWidth,table:e.querySelector('table').scrollWidth,grid:getComputedStyle(e.querySelector('.sc-check-grid')).display})""")
 print('METRIC mobile_layout',json.dumps(dims),flush=True)
 ck(dims['form']<=dims['panel']+2 and dims['wrap']<=dims['panel']+2,'mobile form and filled table containment')
 p.screenshot(path=str(pathlib.Path(os.environ['RUNNER_TEMP'])/'proof'/'department-public-filled-mobile.png'))
 from concurrent.futures import ThreadPoolExecutor
 import urllib.request,urllib.parse,time
 cookie='; '.join(x['name']+'='+x['value'] for x in c.cookies())
 def concurrent_query(i):
  t=time.monotonic(); req=urllib.request.Request(url+'?'+urllib.parse.urlencode({'action':'department_sales','from':Q['from'],'to':Q['to'],'sections':'hot_bar,kitchen' if i%2 else ''}),headers={'Cookie':cookie})
  with urllib.request.urlopen(req,timeout=20) as res: data=json.load(res)
  assert data['department_sales']['totals']==(Q['selected'] if i%2 else Q['all'])
  return round((time.monotonic()-t)*1000,2)
 with ThreadPoolExecutor(max_workers=8) as pool: times=list(pool.map(concurrent_query,range(16)))
 ck(len(times)==16,'16 concurrent signed-projection report reads exact')
 print('METRIC concurrent_http_ms',json.dumps(times),flush=True)
 with p.expect_download() as dl:exp.click()
 content=pathlib.Path(dl.value.path()).read_text(encoding='utf-8-sig');rows=list(csv.reader(io.StringIO(content)))
 ck(rows[-1][-1]==str(Q['selected']['net_sales']),'real browser CSV exact net sales')
 panel.locator('[value=kitchen]').uncheck();ck(exp.is_disabled(),'selection change invalidates old export')
 p.screenshot(path=str(pathlib.Path(os.environ['RUNNER_TEMP'])/'proof'/'department-public-mobile.png'))
 c.close()
 # A real preparation-only session cannot see the archive through any report route.
 c=b.new_context(service_workers='block');p=c.new_page();p.goto(P+'/staff/login')
 u=next(u for u in F['users'] if u['name']=='qa-bar-a');key='user:'+str(u['id'])
 h=p.locator('[data-login-selection]');h.wait_for(state='attached')
 if h.input_value()!=key:
  p.locator('.sc-login-flow-change').click();p.locator(f'[data-login-account][data-account-key="{key}"]').click();p.locator('.sc-login-stable-picker').wait_for(state='hidden')
 p.locator('input[name=password]').fill(u['password'])
 with p.expect_navigation():p.locator('form[data-login-form] button[type=submit]').click()
 ck('/login' not in p.url,'actual restricted-role login')
 for path in ['/api/staff/read?model=reports','/staff/reports-adapter?action=department_sales','/staff/reports-adapter?action=report','/staff/reports-adapter?action=sales_support']:
  rr=c.request.get(P+path)
  ck(rr.status in (401,403) and 'department_sales_archive' not in rr.text(),'restricted role blocked '+path)
 c.close()
 # Force real oversized SQL groups, publish unavailable projection, and prove no partial report escapes.
 subprocess.run(['php',str(helper.with_name('department-overflow-c07.php')),str(W/'local')],check=True)
 subprocess.run(['php',str(helper),str(W/'local')],check=True)
 c=b.new_context(service_workers='block');p=c.new_page();p.goto(P+'/staff/login')
 u=next(u for u in F['users'] if u['name']=='qa-target');key='user:'+str(u['id'])
 h=p.locator('[data-login-selection]');h.wait_for(state='attached')
 if h.input_value()!=key:
  p.locator('.sc-login-flow-change').click();p.locator(f'[data-login-account][data-account-key="{key}"]').click();p.locator('.sc-login-stable-picker').wait_for(state='hidden')
 p.locator('input[name=password]').fill(u['password'])
 with p.expect_navigation():p.locator('form[data-login-form] button[type=submit]').click()
 rr=c.request.get(url,params={'action':'department_sales','from':Q['from'],'to':Q['to'],'sections':''})
 ck(rr.status==409 and rr.json().get('code')=='department_scope_unavailable' and 'department_sales' not in rr.json(),'oversized signed archive unavailable not partial')
 c.close();b.close()
