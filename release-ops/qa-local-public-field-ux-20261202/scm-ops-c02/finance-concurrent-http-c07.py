import pathlib,json,os,sys,csv,io
from playwright.sync_api import sync_playwright,expect
W=pathlib.Path(sys.argv[1]);F=json.loads((W/'cp144-fixture.json').read_text());Q=json.loads((W/'department-reference.json').read_text())
assert os.getenv('SOKNA_QA_DISPOSABLE')=='YES' and (W/'.disposable-gate').is_file()
P='http://127.0.0.1:18766'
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
 from concurrent.futures import ThreadPoolExecutor
 import urllib.request,urllib.parse,urllib.error,time,subprocess,threading
 cookie='; '.join(x['name']+'='+x['value'] for x in c.cookies())
 ev=threading.Event()
 metrics=[]
 def reader(i):
  ev.wait(timeout=10)
  t=time.monotonic(); req=urllib.request.Request(url+'?'+urllib.parse.urlencode({'action':'department_sales','from':Q['from'],'to':Q['to'],'sections':'hot_bar,kitchen' if i%2 else ''}),headers={'Cookie':cookie})
  try:
   with urllib.request.urlopen(req,timeout=20) as res: data=json.load(res);status=res.status
  except urllib.error.HTTPError as e:
   status=e.code;data=json.load(e)
  ms=round((time.monotonic()-t)*1000,2)
  if status==200:assert data['department_sales']['totals']==(Q['selected'] if i%2 else Q['all']),'incomplete/changed report'
  else:assert status==409 and 'department_sales' not in data,(status,data.get('code'))
  return dict(status=status,ms=ms)
 def publisher():
  ev.wait(timeout=10)
  t=time.monotonic()
  h=pathlib.Path(__file__).with_name('finance-compat-c07.php')
  r=subprocess.run(['php','-d','memory_limit=128M',str(h),str(W/'local'),'publish','packed','yes'],check=True,capture_output=True,text=True)
  return dict(seconds=round(time.monotonic()-t,3),log=r.stdout)
 with ThreadPoolExecutor(max_workers=9) as pool:
  pub=pool.submit(publisher)
  readers=[pool.submit(reader,i) for i in range(32)]
  ev.set()
  measures=[x.result() for x in readers];result=pub.result()
 ck(len(measures)==32 and any(x['status']==200 for x in measures),'concurrent build and authenticated readers: complete or explicit unavailable')
 r=query('');ck(r.ok and r.json()['department_sales']['totals']==Q['all'],'exact full report after concurrent publish')
 print('METRIC concurrent_publish_read',json.dumps({'publish':result,'reads':measures}),flush=True)
 pathlib.Path(os.environ['RUNNER_TEMP'],'proof','concurrent-receipt.json').write_text(json.dumps({'status':'PASS','scope':'one actual Local V2 report projection construction and 32 authenticated concurrent Public report requests on exact HK/JZ; bounded fixture no field SLA','publish':result,'reads':measures}))
 c.close();b.close()
