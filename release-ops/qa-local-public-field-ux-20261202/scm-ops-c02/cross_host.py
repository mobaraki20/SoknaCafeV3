import concurrent.futures,datetime,json,os,pathlib,subprocess,sys,threading,time,urllib.request,urllib.error
from playwright.sync_api import sync_playwright
W=pathlib.Path(sys.argv[1]); helper=pathlib.Path(__file__).with_name('cross_host.php')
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
ck(cookies[0]!=cookies[1],'distinct session tokens')
print(run('probe'),flush=True)
e=[envelope('ops-c03-http-a',Q['payload']),envelope('ops-c03-http-b',Q['payload'])]
bar=threading.Barrier(2)
def submit(i):
    bar.wait(timeout=5);return request(cookies[i],'/api/staff/realtime',e[i])
with concurrent.futures.ThreadPoolExecutor(2) as ex:results=list(ex.map(submit,range(2)))
print('HTTP admission milliseconds',[(x[0],x[2]) for x in results],flush=True)
ck(sorted(x[0] for x in results)==[202,409],'parallel HTTP one admitted and one blocked')
winner=next(i for i,x in enumerate(results) if x[0]==202)
ck(results[1-winner][1].get('error')=='print_request_in_progress','specific duplicate guard')
# Treat first successful HTTP response as unavailable to caller; same exact envelope must replay.
a=request(cookies[winner],'/api/staff/realtime',e[winner])
ck(a[0] in (200,202) and a[1].get('deduplicated') is True,'same-id retry after response unavailable')
for i in range(8):
    print(run('exchange'),flush=True)
    res=request(cookies[winner],'/api/staff/realtime/result?request_id='+e[winner]['request_id'])
    if res[1].get('terminal'):break
    time.sleep(.25)
ck(res[0]==200 and res[1].get('state')=='committed','signed HTTP Local dispatch and ACK committed')
ck(int(res[1].get('result',{}).get('job_id',0))>0,'Local real print job identity')
a=request(cookies[winner],'/api/staff/realtime',e[winner])
ck(a[0] in (200,202) and a[1].get('deduplicated') is True,'committed result retry')
ids=['ops-c03-local-a','ops-c03-local-b']
ps=[subprocess.Popen(['php',str(helper),str(W),'local-call',i],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for i in ids]
until=time.time()+12
while not all((W/('barrier-'+i)).exists() for i in ids):
    if time.time()>until:raise RuntimeError('local process barrier')
    time.sleep(.01)
(W/'barrier-go').touch()
rr=[]
for p in ps:
    o,e2=p.communicate(timeout=20)
    if p.returncode:raise RuntimeError(e2)
    rr.append(json.loads(o.splitlines()[-1]))
ck(sum(x['ok'] for x in rr)==1 and any(x.get('error')=='print_request_in_progress' for x in rr),'concurrent actual SettlementService caller, separate connections')
print(run('verify'),flush=True)
old=envelope('ops-c03-expired',Q['payload'],180);t=datetime.datetime.now(datetime.timezone.utc);old['created_at']=stamp(t-datetime.timedelta(seconds=180));old['expires_at']=stamp(t-datetime.timedelta(seconds=60));time.sleep(3.2)
x=request(cookies[0],'/api/staff/realtime',old);ck(x[0]==202,'expired request admitted under existing contract');x=request(cookies[0],'/api/staff/realtime/result?request_id='+old['request_id']);ck(x[0]==200 and x[1].get('state')=='expired','expired before claim via real HTTP');print(run('verify'),flush=True)
print('PASS cross-origin HTTP, signed relay, concurrency; no Windows spooler',flush=True)
