import pathlib,json,os,sys,subprocess,time,datetime
from playwright.sync_api import sync_playwright
W=pathlib.Path(sys.argv[1]);F=json.loads((W/'cp144-fixture.json').read_text());Q=json.loads((W/'c05-finance.json').read_text())
assert os.getenv('SOKNA_QA_DISPOSABLE')=='YES' and (W/'.disposable-gate').is_file()
L='http://127.0.0.1:18765';P='http://127.0.0.1:18766/public'
def ck(v,n):
 assert v,n
 print('PASS',n,flush=True)
def login(b,url,public=False):
 c=b.new_context(service_workers='block',viewport={'width':390,'height':844});p=c.new_page()
 p.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url.split('/public')[0]+'/') else r.abort())
 p.goto(url+('/staff/login' if public else '/login.php'))
 h=p.locator('[data-login-selection]');h.wait_for(state='attached')
 u=next(u for u in F['users'] if u['name']=='qa-target')
 key='user:'+str(u['id']) if public else u['name']
 if h.input_value()!=key:
  p.locator('.sc-login-flow-change').click();p.locator(f'[data-login-account][data-account-key="{key}"]').click();p.locator('.sc-login-stable-picker').wait_for(state='hidden')
 p.locator('input[name=password]').fill(u['password'])
 with p.expect_navigation():p.locator('form[data-login-form] button[type=submit]').click()
 ck('/login' not in p.url,'actual login '+('Public' if public else 'Local'))
 return c,p
def payload(a,dest,sub,rid,qty=1):
 return dict(session_id=Q['session'],expected_session_id=Q['session'],expected_remaining_total=a['remaining_total'],expected_signature=a['signature'],mode='itemized',destination=dest,subscriber_id=sub,selection=[dict(order_item_id=Q['line'],quantity=qty)],request_id=rid,print_receipt=False)
def account(c):
 r=c.request.get(L+'/finance/api.php?action=account&session_id='+str(Q['session']));assert r.ok,r.text();return r.json()['account']
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('SOKNA_CHROMIUM') or None,headless=True)
 c,p=login(b,L);cp,pp=login(b,P,True)
 # CP160's worker omitted the subscribers model. Project it through the real V2 publisher before search.
 subprocess.run(['php',str(pathlib.Path(__file__).with_name('subscriber-sync-c06.php')),str(W/'local')],check=True)
 lookup=cp.request.get(P+'/staff/subscribers-adapter?action=settlement_search&q=QA%20C05')
 data=lookup.json();print(json.dumps({'subscriber_search_http':lookup.status,'code':data.get('code'),'row_count':len(data.get('rows',[]))}),flush=True)
 ck(lookup.ok and any(int(x['id'])==int(Q['subs'][0]) for x in data.get('rows',[])),'actual signed subscriber projection available')
 # Real signed worker, same authority and fixture as C05; no intercepted financial replies.
 worker=subprocess.Popen(['php','historical-qa/qa/cp160/worker.php',str(W/'local')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  pp.goto(P+'/staff/operator/')
  pp.wait_for_function("() => typeof window.SoknaHallSettlement?.open === 'function'")
  a=account(c)
  ck(pp.evaluate("(a)=>window.SoknaHallSettlement.open(a,{printPreferences:{direct:false,itemized:false,subscriber:false}})",a),'actual Public hall modal open')
  pp.locator('[data-settle-view="itemized"]').click()
  pp.locator('[data-settle-plus="'+str(Q['line'])+'"]').click()
  pp.locator('[data-settle-partial-subscriber]').wait_for(timeout=30000)
  pp.locator('[data-settle-partial-subscriber]').click()
  pp.locator('[data-subscriber-search]').fill('QA C05')
  raw=cp.request.get(P+'/api/staff/read?model=subscribers')
  j=raw.json();rows=j.get('payload',{}).get('rows',[])
  print(json.dumps({'raw_subscriber_status':raw.status,'stale':j.get('stale'),'has_target':any(int(x.get('id',0))==int(Q['subs'][0]) for x in rows),'active_target':next((x.get('active') for x in rows if int(x.get('id',0))==int(Q['subs'][0])),None),'error_code':j.get('code')}),flush=True)
  def observe(response):
   if 'subscriber' in response.url:
    print('SUBSCRIBER_BROWSER_RESPONSE',response.status,response.url.split('?')[0],flush=True)
  pp.on('response',observe)
  pp.on('pageerror',lambda e: print('BROWSER_EXCEPTION',str(e)[:250],flush=True))
  pp.locator('[data-subscriber-search-button]').click()
  try: pp.locator('[data-subscriber-id="'+str(Q['subs'][0])+'"]').click(timeout=15000)
  except Exception:
   print('UI_LOOKUP_STATE',json.dumps({'results':pp.locator('[data-subscriber-result]').count(),'messages':pp.locator('.sui-settlement-dialog').inner_text()[:1000]},ensure_ascii=False),flush=True)
   pp.screenshot(path=str(pathlib.Path(os.environ['RUNNER_TEMP'])/'proof'/'public-subscriber-search-failure.png'))
   raise
  from playwright.sync_api import expect
  expect(pp.locator('[data-settle-submit="subscriber"]')).to_be_enabled()
  pp.screenshot(path=str(pathlib.Path(os.environ['RUNNER_TEMP'])/'proof'/'public-subscriber-before.png'))
  pp.locator('[data-settle-submit="subscriber"]').click()
  pp.locator('[data-settle-submit="subscriber"]').wait_for(state='detached',timeout=45000)
  after=account(c)
  ck(0<after['remaining_total']<a['remaining_total'],'Public browser submitted partial subscriber, Local balance changed and remains open')
  print(json.dumps(dict(session=Q['session'],remaining_before=a['remaining_total'],remaining_after=after['remaining_total'],scope='actual Public browser item selection/search/commit and Local authority; synthetic test records only')))
 finally:
  worker.terminate();worker.wait(timeout=10);cp.close();c.close();b.close()
