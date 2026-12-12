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
 b=pw.chromium.launch(headless=True)
 c,p=login(b,L);p.goto(L+'/operator/')
 a=account(c)
 p.evaluate("(a)=>window.SoknaHallSettlement.open(a,{accommodationEnabled:true,printPreferences:{direct:false,itemized:false,subscriber:false,accommodation:false}})",a)
 p.locator('[data-settle-view="itemized"]').click()
 p.locator('[data-settle-plus="'+str(Q['line'])+'"]').click()
 p.locator('[data-settle-house-partial]').click()
 p.locator('[data-reservation-search]').fill('QA-R1')
 p.locator('[data-reservation-search-button]').click()
 p.locator('[data-reservation-index]').first.click()
 ck(p.locator('[data-settle-submit="accommodation"]').is_enabled(),'actual mobile selected House partial destination')
 p.screenshot(path=str(pathlib.Path(os.environ['RUNNER_TEMP'])/'proof'/'local-house-partial.png'))
 p.locator('[data-settle-submit="accommodation"]').click()
 p.locator('[data-settle-check-status]').wait_for()
 ck(account(c)['remaining_total']==a['remaining_total'],'lost acknowledgement leaves local balance unchanged')
 hold=p.evaluate("JSON.parse(sessionStorage.getItem('sokna.hall.finance.pending.v1'))")
 ck(hold['partial'] and hold['transfer_id']>0 and hold['prepare_payload']['request_id'],'durable exact partial identity')
 p.reload()
 p.evaluate("(a)=>window.SoknaHallSettlement.open(a,{accommodationEnabled:true,printPreferences:{accommodation:false}})",a)
 p.locator('[data-settle-check-status]').click()
 p.locator('[data-settle-house-resume]').click()
 p.wait_for_function("sessionStorage.getItem('sokna.hall.finance.pending.v1')===null")
 z=account(c)
 ck(0<z['remaining_total']<a['remaining_total'],'real recovery reduces local balance, session remains open')
 print(json.dumps(dict(before=a['remaining_total'],after=z['remaining_total'],scope='actual Local browser, proxy drops actual House commit acknowledgement, explicit reload recovery')))
 c.close();b.close()
