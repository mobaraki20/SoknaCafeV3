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
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('SOKNA_CHROMIUM') or None,headless=True,args=['--ignore-certificate-errors-spki-list='+os.environ['QA_LAN_CERT_SPKI']])
 c,p=login(b,L);cp,pp=login(b,P,True)
 worker=subprocess.Popen(['php','historical-qa/qa/cp160/worker.php',str(W/'local')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  seen=[];fallback=[];lan_sent=[]
  def request_observed(r):
   if r.method=='POST' and r.url.startswith('https://127.0.0.1:18767/lan-staff/api.php?action=realtime'):
    k=(r.post_data_json or {}).get('kind','')
    if k.startswith('settlement.accommodation_'):lan_sent.append(k)
  pp.on('request',request_observed)
  pp.on('console',lambda m:print('SAFE_TRACE',m.text,flush=True) if m.text.startswith('C07_TRACE ') else None)
  pp.add_init_script("document.addEventListener('sokna:house-transport-trace',e=>console.log('C07_TRACE '+JSON.stringify(e.detail)))")
  def response(r):
   if r.request.method=='POST' and r.url.startswith('https://127.0.0.1:18767/lan-staff/api.php?action=realtime'):
    k=(r.request.post_data_json or {}).get('kind','')
    if k.startswith('settlement.accommodation_'):seen.append((k,r.status,r.headers.get('x-sokna-access-mode')))
   elif r.request.method=='POST' and r.url.startswith(P):
    try:
     k=(r.request.post_data_json or {}).get('kind','')
     if k.startswith('settlement.accommodation_'):fallback.append(k)
    except Exception:pass
  pp.on('response',response)
  pp.goto(P+'/staff/operator/')
  ck(pp.locator('body').get_attribute('data-lan-base-url')=='https://127.0.0.1:18767','paired signed auth projected LAN endpoint')
  # Wait for the product's own authenticated LAN health request, not forced UI state.
  poll(pp,"()=>performance.getEntriesByType('resource').some(x=>x.name.includes('127.0.0.1:18767/lan-staff/api.php?action=health'))")
  poll(pp,"() => typeof window.SoknaHallSettlement?.open === 'function'")
  a=account(c)
  table=F['hall']['tax']['table']
  pp.locator('[data-table-id="'+str(table)+'"]').first.click(timeout=30000)
  pp.locator('[data-account-settle]').click(timeout=30000)
  pp.locator('[data-settle-view="itemized"]').first.wait_for(state='visible',timeout=30000)
  ck(pp.locator('[data-settle-view="itemized"]').first.is_visible(),'natural Public hall to settlement, no capability injection')
  pp.locator('[data-settle-view="itemized"]').first.click()
  pp.locator('[data-settle-plus="'+str(Q['line'])+'"]').click()
  pp.locator('[data-settle-house-partial]').click(timeout=30000)
  pp.locator('[data-reservation-search]').fill('QA-R1')
  pp.locator('[data-reservation-search-button]').click()
  pp.locator('[data-reservation-index]').first.click(timeout=30000)
  ck(pp.locator('[data-settle-submit="accommodation"]').is_enabled(),'actual Public mobile House partial selection')
  pp.screenshot(path=str(pathlib.Path(os.environ['RUNNER_TEMP'])/'proof'/'lan-house-partial.png'))
  # Use the product's print option if present, not a financial response stub.
  for chk in pp.locator('input[type="checkbox"][data-settle-print]').all():
   if chk.is_checked():chk.uncheck()
  pp.locator('[data-settle-submit="accommodation"]').click()
  pp.locator('[data-settle-check-status]').wait_for(timeout=45000)
  poll(pp,"()=>Number(JSON.parse(sessionStorage.getItem('sokna.hall.finance.pending.v1')||'{}').transfer_id)>0",timeout=45000)
  ck(account(c)['remaining_total']==a['remaining_total'],'public lost acknowledgement leaves Local balance unchanged')
  # The LAN browser can time out before the original House request finishes.
  # Wait for the real, deliberately discarded acknowledgement and terminal Local
  # receipt before a human recovery action. Do not retry an in-flight charge.
  stop=time.monotonic()+30
  proxylog=pathlib.Path(os.environ['RUNNER_TEMP'])/'proof'/'lost-ack-proxy.log'
  while time.monotonic()<stop:
   if 'COMMIT_ACK_DROPPED' in proxylog.read_text():break
   time.sleep(.2)
  else:raise AssertionError('House did not commit and drop acknowledgement')
  pp.reload()
  poll(pp,"() => typeof window.SoknaHallSettlement?.open === 'function'")
  pp.locator('[data-table-id="'+str(table)+'"]').first.click(timeout=30000)
  pp.locator('[data-account-settle]').click(timeout=30000)
  pp.locator('[data-settle-check-status]').click()
  pp.locator('[data-settle-house-resume]').wait_for(state='visible',timeout=45000)
  pp.locator('[data-settle-house-resume]').click(timeout=45000)
  poll(pp,"sessionStorage.getItem('sokna.hall.finance.pending.v1')===null",timeout=45000)
  after=account(c);ck(0<after['remaining_total']<a['remaining_total'],'Public browser signed exact recovery commits Local partial receipt')
  print('LAN_RESPONSES',json.dumps(seen),'PUBLIC_FALLBACK',json.dumps(fallback),'LAN_SENT',json.dumps(lan_sent),flush=True)
  ck({'settlement.accommodation_prepare','settlement.accommodation_charge','settlement.accommodation_recover'}.issubset(set(lan_sent)) and {'settlement.accommodation_prepare','settlement.accommodation_recover'}.issubset({k for k,s,m in seen if m=='lan-direct'}),'actual TLS LAN prepare, charge and recovery; lost charge response may time out')
  ck('settlement.accommodation_recover' not in fallback,'no Public recovery fallback')
  print(json.dumps(dict(before=a['remaining_total'],after=after['remaining_total'],scope='actual paired TLS LAN browser, signed auth, House loss and replay, natural hall',lan_operations=seen)))
 except Exception:
  pp.screenshot(path=str(pathlib.Path(os.environ['RUNNER_TEMP'])/'proof'/'natural-lan-failure.png'))
  print('LAN_RESPONSES',json.dumps(seen),'PUBLIC_FALLBACK',json.dumps(fallback),'LAN_SENT',json.dumps(lan_sent),flush=True)
  print('UI_STATE',pp.locator('body').inner_text()[-2500:],flush=True)
  raise
 finally:
  worker.terminate();worker.wait(timeout=10);cp.close();c.close();b.close()
