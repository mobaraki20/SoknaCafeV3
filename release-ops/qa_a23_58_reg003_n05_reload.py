"""N05: exact frozen A23-58, uncertain submission and reload.
All network calls intercepted, synthetic responses, no real order or credentials."""
import json,hashlib,pathlib,mimetypes,zipfile,sys,subprocess,os
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
SOURCE='ff5a6d9607a3e729f0cdb923efd9478fe28f9e4c52272cad15774260fc22a7ef'
def main():
 src,out,c=P(sys.argv[1]),P(sys.argv[2]),sys.argv[3]
 assert os.environ.get('GITHUB_ACTIONS')=='true' and H(src.read_bytes())==SOURCE and c in ('local','public')
 out.mkdir(parents=True,exist_ok=False)
 prefix='public/' if c=='local' else ''
 with zipfile.ZipFile(src) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  tree={n.split('/',2)[2]:z.read(n) for n in z.namelist() if n.startswith(f'source/{c}/')}
 assert len(tree)==(627 if c=='local' else 259)
 root=out.parent/'exact-source'
 for n,v in tree.items():
  assert n and not P(n).is_absolute() and '..' not in P(n).parts and '\\' not in n
  p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
 html=subprocess.check_output(['php',str(P(__file__).with_name('qa_a23_55_reg003_guest_followup.php')),str(root),c],timeout=15,stderr=subprocess.STDOUT)
 results=[];assets={}
 receipt={'status':'INCOMPLETE','component':c,'source_sha256':SOURCE,'cases':results,'asset_hashes':assets,'scope':'actual renderer and browser storage, synthetic read/write transport only; no real backend, physical phone, or field host','production_authorized':False,'field_host_tested':False}
 def flush():(out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
 with sync_playwright() as pw:
  b=pw.chromium.launch(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
  for w in (320,390,430):
   for name in ('accepted-reload','unknown-response-reload'):
    ctx=b.new_context(viewport={'width':w,'height':800},locale='fa-IR',has_touch=True,is_mobile=True)
    page=ctx.new_page();page.set_default_timeout(7000)
    calls=[];errors=[];violations=[];terminal=[False];token=['']
    page.on('pageerror',lambda e:errors.append(str(e)))
    def route(r):
     u=urlparse(r.request.url)
     if u.hostname!='qa.invalid':return r.abort()
     if u.path=='/fixture':return r.fulfill(body=html,content_type='text/html; charset=utf-8')
     if u.path=='/qa/create':
      q=r.request.post_data_json;calls.append(('create',q))
      if not q.get('client_token') or not q.get('items') or token[0]:
       violations.append('unexpected duplicate or invalid create');return r.fulfill(status=400,json={'success':False})
      token[0]=q['client_token']
      if name=='unknown-response-reload':return r.fulfill(status=503,json={'success':False,'message':'synthetic unavailable'})
      return r.fulfill(json={'success':True,'terminal':False,'request_id':'qa-synthetic-request','client_token':token[0],'state':'processing'})
     if u.path=='/qa/orders':
      q=r.request.post_data_json;calls.append(('orders',q))
      if q.get('action')=='list':return r.fulfill(json={'success':True,'orders':[{'order_code':'QA-OLD','order_number':42,'status':'completed','items':[{'name':'چای','quantity':1,'unit_price':100000}],'total_amount':100000}]})
      if q.get('action')=='submission_status':
       if not token[0] or q.get('client_token')!=token[0] or q.get('request_id') not in ('','qa-synthetic-request'):
        violations.append('poll identity mismatch');return r.fulfill(status=400,json={'success':False})
       if terminal[0]:
        return r.fulfill(json={'success':True,'terminal':True,'business_terminal':True,'state':'committed','request_id':'qa-synthetic-request','client_token':token[0],'result':{'order_code':'QA-NEW','order_number':43,'client_token':token[0],'status':'pending_approval'},'visibility':{'state':'visible','visible':True}})
       return r.fulfill(json={'success':True,'terminal':False,'request_id':'qa-synthetic-request','client_token':token[0],'state':'processing'})
      violations.append('unexpected orders action');return r.fulfill(status=400,json={'success':False})
     k=u.path.lstrip('/')
     for key in (prefix+k,k):
      if key in tree and k.startswith('assets/'):
       assets[key]=H(tree[key]);return r.fulfill(body=tree[key],content_type=mimetypes.guess_type(k)[0] or 'application/octet-stream')
     return r.fulfill(status=404,body='')
    page.route('**/*',route)
    row={'case':name,'width':w}
    try:
     page.goto('http://qa.invalid/fixture',wait_until='domcontentloaded')
     page.locator('[data-sg-recent-orders]').wait_for(state='visible')
     page.locator('[data-sg-qty-inc="1"]').first.click()
     page.locator('[data-sg-open-cart]').click()
     page.locator('[data-sg-order-submit]').click()
     page.locator('[data-sg-success-modal]').wait_for(state='visible')
     key='sokna.guest.submission.qa-table'
     page.wait_for_function("(key)=>JSON.parse(localStorage.getItem(key)||'null')?.request_id==='qa-synthetic-request'",arg=key)
     before=page.evaluate("(key)=>JSON.parse(localStorage.getItem(key))",key)
     assert before['client_token']==token[0] and before['stage']=='accepted'
     assert not page.locator('[data-sg-toast]').is_visible()
     count=sum(1 for x,q in calls if x=='orders' and q.get('action')=='submission_status')
     page.reload(wait_until='domcontentloaded')
     page.wait_for_function("(key)=>JSON.parse(localStorage.getItem(key)||'null')?.request_id==='qa-synthetic-request'",arg=key)
     page.wait_for_function("document.querySelector('[data-sg-order-submit]')?.disabled===true")
     for _ in range(30):
      if sum(1 for x,q in calls if x=='orders' and q.get('action')=='submission_status')>count:break
      page.wait_for_timeout(100)
     assert sum(1 for x,q in calls if x=='orders' and q.get('action')=='submission_status')>count
     after=page.evaluate("(key)=>JSON.parse(localStorage.getItem(key))",key)
     assert after['client_token']==before['client_token'] and after['request_id']==before['request_id']
     assert sum(1 for x,q in calls if x=='create')==1
     terminal[0]=True
     page.locator('[data-sg-success-modal]').wait_for(state='visible')
     page.wait_for_function("document.querySelector('[data-sg-success-code]')?.textContent.includes('۴۳')")
     assert page.evaluate("(key)=>localStorage.getItem(key)===null",key)
     assert not page.locator('[data-sg-toast]').is_visible() and not errors and not violations,(errors,violations)
     assert sum(1 for x,q in calls if x=='create')==1
     row['checks']={'synthetic_create_count':1,'persisted_identity_across_reload':True,'poll_resumed':True,'terminal_success_modal':True,'pending_storage_cleared_on_terminal':True,'no_duplicate_toast':True}
     row['status']='PASS'
    except Exception as e:row['status']='FAIL';row['error']=str(e)[:2500];row['errors']=errors;row['violations']=violations;row['call_counts']={k:sum(1 for x,q in calls if x==k) for k in ('create','orders')}
    try:
     p=out/f'{name}-{w}.png';page.screenshot(path=str(p),timeout=5000,animations='disabled');row['screenshot']={'file':p.name,'sha256':H(p.read_bytes())}
    except Exception as e:row['status']='FAIL';row['screenshot_error']=str(e)[:500]
    results.append(row);flush();print(c,name,w,row['status'],row.get('error',''),flush=True);ctx.close()
  b.close()
 receipt['status']='PASS_N05_SYNTHETIC_RELOAD' if len(results)==6 and all(x['status']=='PASS' for x in results) else 'BLOCKED_N05_SYNTHETIC_RELOAD';flush();return 0 if receipt['status'].startswith('PASS') else 1
if __name__=='__main__':sys.exit(main())
