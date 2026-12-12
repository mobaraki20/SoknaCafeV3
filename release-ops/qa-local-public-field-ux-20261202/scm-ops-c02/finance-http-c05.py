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
 c,p=login(b,L);p.goto(L+'/operator/')
 root=p.locator('[data-operator-workspace]');csrf=root.get_attribute('data-csrf');assert csrf
 def post(action,data):
  return c.request.post(L+'/finance/api.php',data=dict(data,action=action,csrf_token=csrf))
 a=account(c);x=payload(a,'subscriber',Q['subs'][0],'c05-local-first')
 anon=b.new_context();ck(anon.request.post(L+'/finance/api.php',data=dict(x,action='settle')).status==401,'anonymous mutation rejected');anon.close()
 ck(c.request.post(L+'/finance/api.php',data=dict(x,action='settle')).status==419,'CSRF still mandatory')
 rev=post('review',x);ck(rev.ok,'HTTP review')
 total=rev.json()['review']['total']
 first=post('settle',x);ck(first.ok,'HTTP itemized subscriber first')
 f=first.json()['result'];ck(not f['closes_session'],'remaining session stays open')
 retry=post('settle',x);ck(retry.ok and retry.json()['result']['settlement_id']==f['settlement_id'],'exact lost ACK retry')
 stale=post('settle',dict(x,request_id='c05-stale',subscriber_id=Q['subs'][1]));ck(stale.status==409,'stale selection rejected')
 a=account(c);ck(a['remaining_total']==Q['account']['remaining_total']-total,'Local balance conserved')
 cp,pp=login(b,P,True)
 data=payload(a,'subscriber',Q['subs'][1],'c05-public-second')
 t=datetime.datetime.now(datetime.timezone.utc)
 e=dict(request_id=data['request_id'],kind='settlement.commit',created_at=t.isoformat().replace('+00:00','Z'),expires_at=(t+datetime.timedelta(seconds=180)).isoformat().replace('+00:00','Z'),payload=data)
 rr=cp.request.post(P+'/api/staff/realtime',data=e);ck(rr.status in (200,202),'Public authenticated command admitted')
 helper=pathlib.Path(__file__).with_name('compat_c04.php')
 for _ in range(12):
  subprocess.run(['php',str(helper),str(W),'exchange'],check=True,capture_output=True)
  res=cp.request.get(P+'/api/staff/realtime/result?request_id='+e['request_id']);j=res.json()
  if j.get('terminal'):break
  time.sleep(.2)
 ck(j.get('state')=='committed','signed Public second subscriber committed')
 a=account(c);ck(a['remaining_total']>0,'shared order remains open')
 d=payload(a,'direct',0,'c05-direct');rv=post('review',d);ck(rv.ok,'direct remainder review')
 d['tenders']=[dict(type='cash',amount=rv.json()['review']['total'])]
 z=post('settle',d);ck(z.ok and not z.json()['result']['closes_session'],'partial direct after two subscriber transfers')
 a=account(c);ck(a['remaining_total']>0,'last unit still unpaid')
 p.evaluate("(a)=>window.SoknaHallSettlement.open(a,{printPreferences:{direct:false,itemized:false,subscriber:false}})",a)
 p.locator('[data-settle-view="itemized"]').click()
 p.locator('[data-settle-plus="'+str(Q['line'])+'"]').click()
 p.locator('[data-settle-partial-subscriber]').wait_for()
 p.locator('[data-settle-partial-subscriber]').click()
 p.locator('[data-subscriber-search]').fill('QA C05')
 p.locator('[data-subscriber-search-button]').click()
 p.locator('[data-subscriber-id="'+str(Q['subs'][0])+'"]').click()
 ck(p.locator('[data-settle-submit="subscriber"]').is_enabled(),'actual mobile UI selected portion and customer')
 p.screenshot(path=str(pathlib.Path(os.environ['RUNNER_TEMP'])/'proof'/'partial-subscriber-mobile.png'))
 print(json.dumps(dict(session=Q['session'],remaining=a['remaining_total'],first_settlement=f['settlement_id'],scope='actual Local HTTP and signed Public relay plus Local mobile selector; no accommodation')))
 cp.close();c.close();b.close()
