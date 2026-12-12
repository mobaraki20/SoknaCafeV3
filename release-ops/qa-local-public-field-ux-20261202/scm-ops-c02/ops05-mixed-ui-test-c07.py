import pathlib,json,os,sys,subprocess,time,datetime
from playwright.sync_api import sync_playwright
W=pathlib.Path(sys.argv[1]);F=json.loads((W/'cp144-fixture.json').read_text());Q=json.loads((W/'c05-finance.json').read_text())
assert os.getenv('SOKNA_QA_DISPOSABLE')=='YES' and (W/'.disposable-gate').is_file()
L='http://127.0.0.1:18765';P='http://127.0.0.1:18766'
def ck(v,n):
 assert v,n
 print('PASS',n,flush=True)
def login(b,url,public=False):
 c=b.new_context(service_workers='block',viewport={'width':390,'height':844});p=c.new_page()
 p.route('**/*',lambda r:r.continue_() if r.request.url.startswith((url+'/', 'https://127.0.0.1:18767/')) else r.abort())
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
def poll(page,expression,timeout=45000):
 end=time.monotonic()+timeout/1000
 while time.monotonic()<end:
  if page.evaluate(expression):return
  time.sleep(0.25)
 raise AssertionError('condition not met: '+expression)

mode=os.environ['QA_UI_CLIENT'];assert mode in ('local','public-fallback')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('SOKNA_CHROMIUM') or None,headless=True,args=['--ignore-certificate-errors-spki-list='+os.environ['QA_LAN_CERT_SPKI']])
 c,local=login(b,L)
 if mode=='public-fallback':cp,page=login(b,P,True)
 else:cp,page=c,local
 worker=subprocess.Popen(['php','historical-qa/qa/cp160/worker.php',str(W/'local')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 out=pathlib.Path(os.environ['RUNNER_TEMP'])/'proof'
 table=F['hall']['tax']['table']
 hall=P+'/staff/operator/' if mode=='public-fallback' else L+'/operator/'
 public_commands=[];lan_commands=[]
 def observed(req):
  if req.method!='POST':return
  try:payload=req.post_data_json or {}
  except Exception:return
  kind=payload.get('kind','') if isinstance(payload,dict) else ''
  if kind.startswith('settlement.accommodation_'):
   if req.url.startswith(P):public_commands.append(kind)
   if req.url.startswith('https://127.0.0.1:18767/'):lan_commands.append(kind)
 page.on('request',observed)
 def open_hall(reload=False):
  if reload:page.reload()
  else:page.goto(hall)
  page.locator('[data-table-id="'+str(table)+'"]').first.click(timeout=30000)
  btn=page.locator('[data-account-settle]')
  btn.wait_for(state='visible',timeout=30000)
  btn.click(timeout=30000)
 def print_off():
  for x in page.locator('[data-receipt-print]').all():
   if x.is_checked():x.uncheck()
 def balance():return account(c)['remaining_total']
 def finish(previous,final=False):
  page.locator('.sui-settlement-dialog').wait_for(state='hidden',timeout=45000)
  now=balance();ck(now<previous and (now==0 if final else now>0),'natural UI persisted balance '+str(previous)+' -> '+str(now))
  return now
 def choose_item():
  page.locator('[data-settle-view="itemized"]').click(timeout=30000)
  page.locator('[data-settle-plus="'+str(Q['line'])+'"]').click(timeout=30000)
 def house(reservation):
  choose_item()
  page.locator('[data-settle-house-partial]').click(timeout=30000)
  page.locator('[data-reservation-search]').fill(reservation)
  page.locator('[data-reservation-search-button]').click()
  page.locator('[data-reservation-index]').first.click(timeout=30000)
  print_off()
  page.locator('[data-settle-submit="accommodation"]').click(timeout=30000)
 try:
  start=balance();ck(start==499005,'five-unit mixed account exact opening balance')
  open_hall();house('QA-R1')
  page.locator('[data-settle-check-status]').wait_for(timeout=45000)
  poll(page,"()=>Number(JSON.parse(sessionStorage.getItem('sokna.hall.finance.pending.v1')||'{}').transfer_id)>0")
  ck(balance()==start,'lost ACK preserves balance and pending identity')
  stop=time.monotonic()+30
  while time.monotonic()<stop:
   if 'COMMIT_ACK_DROPPED' in (out/'lost-ack-proxy.log').read_text():break
   time.sleep(.2)
  else:raise AssertionError('no actual House commit before loss')
  open_hall(reload=True)
  page.locator('[data-settle-check-status]').click(timeout=45000)
  page.locator('[data-settle-house-resume]').click(timeout=45000)
  poll(page,"sessionStorage.getItem('sokna.hall.finance.pending.v1')===null")
  previous=finish(start)
  open_hall();house('QA-R2');previous=finish(previous)
  open_hall();choose_item()
  cash=page.locator('[data-tender-type="cash"]')
  if cash.get_attribute('aria-pressed')!='true':
   for selected in page.locator('[data-tender-type][aria-pressed="true"]').all():selected.click()
   cash.click()
  print_off();page.locator('[data-settle-submit="itemized"]').click(timeout=30000);previous=finish(previous)
  for n,sid in enumerate(Q['subs']):
   open_hall();choose_item()
   page.locator('[data-settle-partial-subscriber]').click(timeout=30000)
   page.locator('[data-subscriber-search]').fill('QA C05 subscriber '+str(n))
   page.locator('[data-subscriber-search-button]').click()
   page.locator('[data-subscriber-id="'+str(sid)+'"]').click(timeout=30000)
   print_off();page.locator('[data-settle-submit="subscriber"]').click(timeout=30000)
   previous=finish(previous,final=n==1)
  ck(previous==0,'natural mixed UI final balance zero')
  if mode=='public-fallback':
   ck({'settlement.accommodation_prepare','settlement.accommodation_charge','settlement.accommodation_recover'}.issubset(public_commands),'actual Public fallback mutation path with unavailable LAN')
  print(json.dumps(dict(scope='natural exact mixed browser UI',client=mode,remaining=previous,opening=start,public_commands=public_commands,lan_commands=lan_commands)),flush=True)
  page.screenshot(path=str(out/'mixed-final.png'))
 except Exception:
  page.screenshot(path=str(out/'mixed-failure.png'))
  print('UI_STATE',page.locator('body').inner_text()[-2500:],flush=True)
  raise
 finally:
  worker.terminate();worker.wait(timeout=10)
  if cp is not c:cp.close()
  c.close();b.close()
