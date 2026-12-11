import concurrent.futures,datetime,json,os,pathlib,subprocess,sys,threading,time,urllib.request,urllib.error
from playwright.sync_api import sync_playwright
W=pathlib.Path(sys.argv[1]); helper=pathlib.Path(__file__).with_name('compat_c04.php')
F=json.loads((W/'cp144-fixture.json').read_text());Q=json.loads((W/'ops-print-fixture.json').read_text())
base='http://127.0.0.1:18766/public'
def run(*a):return subprocess.check_output(['php',str(helper),str(W),*a],text=True).strip()
def ck(v,n):
    if not v:raise AssertionError(n)
    print('PASS',n,flush=True)
def stamp(dt):return dt.isoformat().replace('+00:00','Z')
def envelope(id,p,offset=180):
    t=datetime.datetime.now(datetime.timezone.utc)
    return dict(request_id=id,kind='settlement.account_preview_print',created_at=stamp(t),expires_at=stamp(t+datetime.timedelta(seconds=offset)),payload=p)
def request(cookie,path,body=None):
    data=json.dumps(body).encode() if body is not None else None
    r=urllib.request.Request(base+path,data=data,headers={'Cookie':cookie,'Content-Type':'application/json','Accept':'application/json'})
    started=time.perf_counter()
    try:
        with urllib.request.urlopen(r,timeout=12) as res:return res.status,json.load(res),round((time.perf_counter()-started)*1000,1)
    except urllib.error.HTTPError as e:return e.code,json.load(e),round((time.perf_counter()-started)*1000,1)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('SOKNA_CHROMIUM') or None,headless=True)
    cookies=[]
    for i in range(2):
        c=b.new_context(service_workers='block');p=c.new_page()
        p.route('**/*',lambda r:r.continue_() if r.request.url.startswith('http://127.0.0.1:18766/') else r.abort())
        p.goto(base+'/staff/login')
        h=p.locator('[data-login-selection]');h.wait_for(state='attached')
        key='user:'+str(next(u['id'] for u in F['users'] if u['name']=='qa-target'))
        if h.input_value()!=key:
            p.locator('.sc-login-flow-change').click();p.locator(f'[data-login-account][data-account-key="{key}"]').click();p.locator('.sc-login-stable-picker').wait_for(state='hidden')
        p.locator('input[name=password]').fill('synthetic-qa-admin-not-real')
        with p.expect_navigation():p.locator('form[data-login-form] button[type=submit]').click()
        ck('/login' not in p.url,'separate authenticated browser session')
        cookies.append('; '.join(x['name']+'='+x['value'] for x in c.cookies()))
        c.close()
    b.close()
ck(cookies[0]!=cookies[1],'distinct authenticated sessions')
combo=os.environ['COMBO']
# Every pair must exchange a real signed projection and retain working staff reads.
rr=request(cookies[0],'/api/staff/read?model=table_draft_context')
ck(rr[0]==200 and rr[1].get('stale') is False,'current real signed draft projection')
# Existing settlement review is nonmutating and must work on every combination.
e=envelope('c04-review',Q['payload']);e['kind']='settlement.review'
e['payload'].update({'mode':'full','destination':'direct'})
rr=request(cookies[0],'/api/staff/realtime',e)
ck(rr[0] in (200,202),'existing settlement review admitted')
def dispatch(e):
 for _ in range(12):
  run('exchange')
  rr=request(cookies[0],'/api/staff/realtime/result?request_id='+e['request_id'])
  if rr[1].get('terminal'):return rr
  time.sleep(.2)
 raise AssertionError('no terminal result')
rr=dispatch(e)
ck(rr[0]==200 and rr[1].get('state')=='committed','existing settlement review across versions')
e=envelope('c04-preview',Q['payload'])
rr=request(cookies[0],'/api/staff/realtime',e)
if combo=='hj-jx':
 ck(rr[0] in (400,403,409,422),'old Public refuses unsupported new kind')
 print('old Public error',rr[1].get('error'),flush=True)
elif combo=='hh-jy':
 # Old Local cannot dispatch new preview: ensure no false committed result.
 if rr[0] in (400,403,409,422):
  print('new Public compatibility refusal',rr[1].get('error'),flush=True)
 else:
  ck(rr[0] in (200,202),'new request queued for older Local')
  rr=dispatch(e)
  ck(rr[0]==200 and rr[1].get('state')!='committed' and rr[1].get('terminal'),'old Local cannot falsely commit new kind')
  print('old Local terminal',rr[1].get('state'),flush=True)
else:
 ck(rr[0] in (200,202),'new request accepted')
 rr=dispatch(e);ck(rr[0]==200 and rr[1].get('state')=='committed' and int(rr[1].get('result',{}).get('job_id',0))>0,'exact HJ/JY package payload manual preview committed')
print(run('verify-compat'),flush=True)
