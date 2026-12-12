import pathlib,json,os,sys,csv,io
from playwright.sync_api import sync_playwright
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
 helper=pathlib.Path(__file__).with_name('department-sync-c06.php')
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
  ck(r.ok and 'department_sales_archive' not in r.text(),'ordinary report/support does not disclose archive')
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
 exp=panel.locator('[data-department-export]');p.wait_for_function("document.querySelector('[data-department-export]')?.disabled === false",timeout=10000)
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
 c.close();b.close()
