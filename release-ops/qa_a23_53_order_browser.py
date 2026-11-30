import json,pathlib,sys,os,shutil
from playwright.sync_api import sync_playwright
root=pathlib.Path(sys.argv[1]);key='sokna:staff-command-ledger:v1:/:qa-synthetic';dk='sokna:staff-order-draft:v1:qa-synthetic:9';rid='qa-order-001'
base='http://127.0.0.1:18780';lan='https://127.0.0.1:18781'
assets=['assets/staff-app/sellable-picker.js','assets/order-line-ui.js','assets/staff-app/public-hall-transport.js','assets/staff-app/order-draft-workspace.js']
html='''<!doctype html><html lang="fa" dir="rtl"><body data-projection-id="qa-synthetic" data-lan-base-url="https://127.0.0.1:18781" data-lan-token="synthetic" data-lan-prevalidated="1" data-can-order="1" data-staff-ui-mode="public"><div id="order"></div><script>window.SoknaLocale={nowInstant:()=>new Date().toISOString(),integer:v=>new Intl.NumberFormat('fa-IR').format(Number(v||0)),money:v=>String(v)+' تومان',humanDigits:v=>String(v??'')};window.SoknaUI={toast(){}};window.__SOKNA_STAFF_TRANSPORT_TEST__={resultTimeoutMs:350,pollIntervalMs:30};window.done=[];</script>'''+''.join(f'<script src="/{a}"></script>' for a in assets)+'''<script>window.controller=SoknaOrderWorkspace.mount(document.querySelector('#order'),{tableId:9,transport:SoknaHallTransport.orderTransport,onFinalized:x=>{window.done.push(x)}})</script></body></html>'''
def fp(p):
 s=json.dumps({'kind':'table_draft.finalize_atomic','payload':p},ensure_ascii=False,sort_keys=True,separators=(',',':'));out=[]
 for seed in [2166136261,3339675911,2246822519,3266489917]:
  h=seed
  for n in range(0,len(s.encode('utf-16-le')),2):
   v=int.from_bytes(s.encode('utf-16-le')[n:n+2],'little');h=((h^v)*16777619)&0xffffffff
  out.append(f'{h:08x}')
 return ''.join(out)
item={'id':222,'name':'Synthetic tea','price':120000,'quantity':2,'note':'','fulfillment_mode':'dine_in','category_id':1,'category_name':'Synthetic','takeaway_allowed':True,'bundle_choice_item_id':0,'bundle_choice_name':''}
payload={'table_id':9,'expected_version':0,'expected_session_id':10,'note':'','items':[{'id':222,'quantity':2,'expected_price':120000,'note':'','fulfillment_mode':'dine_in','bundle_choice_item_id':0}]}
row={'request_id':rid,'kind':'table_draft.finalize_atomic','table_id':9,'session_id':10,'fingerprint':fp(payload),'route':'public','keep_until':1}
saved={'v':1,'owner':'qa-synthetic','table_id':9,'session_id':10,'server_draft_id':0,'server_draft_version':0,'updated_at':1,'expires_at':1,'note':'','items':[item],'selection_history':[]}
receipt={'ok':True,'state':'committed','request_id':rid,'result':{'success':True,'atomic':True,'order_id':123,'order_number':321,'session_id':10}}
expired={'ok':True,'state':'expired','error_code':'command_expired_before_claim','result':{}}
results=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ.get('QA_CHROME') or shutil.which('google-chrome') or shutil.which('chromium'),headless=True,args=['--no-sandbox'])
 for label,width,mode in [('matching_mobile',390,'matching'),('matching_desktop',1280,'matching'),('mismatch_cart_preserved',390,'mismatch'),('known_receipt_after_reload',390,'known'),('ambiguous_expiration_fenced',390,'expired')]:
  ctx=browser.new_context(viewport={'width':width,'height':900},ignore_https_errors=True)
  r=dict(row);d=json.loads(json.dumps(saved));state={'mode':'absent'};calls=[];errors=[]
  if mode=='mismatch':d['items'][0]['quantity']=3
  if mode=='known':r['confirmed_result']=receipt['result']
  ctx.add_init_script('''(()=>{if(location.origin!==%s)return; if(!sessionStorage.getItem('seeded')){localStorage.setItem(%s,%s);localStorage.setItem(%s,%s);sessionStorage.setItem('seeded','1');}})()'''%(json.dumps(base),json.dumps(key),json.dumps(json.dumps([r])),json.dumps(dk),json.dumps(json.dumps(d))))
  def handler(route):
   from urllib.parse import urlparse,parse_qs
   req=route.request;u=urlparse(req.url);q=parse_qs(u.query);act=q.get('action',[''])[0];model=q.get('model',[''])[0];islan=u.port==18781;calls.append((req.method,u.hostname,u.path,act,q.get('request_id',[''])[0]));headers={'Access-Control-Allow-Origin':base,'Access-Control-Allow-Headers':'*','Access-Control-Allow-Methods':'GET,POST,OPTIONS'}
   def js(obj,status=200):route.fulfill(status=status,content_type='application/json',headers=headers,body=json.dumps(obj))
   if req.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
   if u.path=='/staff/operator/':return route.fulfill(status=200,content_type='text/html',body=html)
   if u.path.lstrip('/') in assets:return route.fulfill(status=200,content_type='application/javascript',body=(root/u.path.lstrip('/')).read_bytes())
   if act=='health':return js({'ok':True,'mode':'local_lan','projection_id':'qa-synthetic','transport':{'realtime_kinds':['table_draft.finalize_atomic']}})
   if u.path.endswith('/watch'):return js({'ok':True,'cursor':'qa','changed':False,'connectivity':{'local_fresh':True},'watch':{'retry_after_ms':1500}})
   if u.path.endswith('/result') or act=='realtime_result':
    if islan and state['mode']=='commit':return js(receipt)
    if not islan and state['mode']=='expired':return js(expired)
    return js({'ok':False,'error':'not_found'},404)
   if act=='read' or u.path.endswith('/read'):
    p={'tables':[{'id':9,'name':'Synthetic table','session_id':11,'account_total':0,'order_round_count':1}], 'drafts':{},'catalog':[item],'catalog_groups':[{'id':1,'name':'Synthetic menu','categories':[{'id':1,'name':'Synthetic','item_ids':[222]}]}]} if model=='table_draft_context' else {'hall':{'tables':[],'final_amount_rial':False},'orders':[],'waiter_calls':[]}
    return js({'ok':True,'payload':p,'stale':False,'connectivity':{'local_fresh':True}})
   if req.method=='POST':return js({'ok':False,'error':'unexpected_post'},400)
   return route.fulfill(status=404,body='')
  ctx.route('**/*',handler);page=ctx.new_page();page.on('pageerror',lambda e: errors.append(str(e)));page.goto(base+'/staff/operator/');page.wait_for_selector('[data-order-pending]');page.wait_for_selector('[data-order-line]');page.wait_for_function("document.querySelector('#order').getAttribute('aria-busy')===null")
  assert page.locator('[data-order-finalize]').first.is_disabled(),label
  assert page.evaluate('(k)=>JSON.parse(localStorage.getItem(k)).items[0].quantity',dk)==d['items'][0]['quantity'],label
  if mode=='expired':
   state['mode']='expired';page.locator('[data-order-pending-refresh]').click();page.wait_for_timeout(500);assert page.locator('[data-order-finalize]').first.is_disabled();assert page.evaluate('(k)=>JSON.parse(localStorage.getItem(k)).length',key)==1
  else:
   state['mode']='commit';page.locator('[data-order-pending-refresh]').click()
   if mode in ('matching','known'):
    page.wait_for_function('window.done.length===1',timeout=4000);assert page.evaluate('(k)=>localStorage.getItem(k)',key) is None;assert page.evaluate('(k)=>localStorage.getItem(k)',dk) is None
   else:
    page.wait_for_function("(k)=>JSON.parse(localStorage.getItem(k)||'[]')[0]?.confirmed_result?.order_id===123",arg=key,timeout=4000);assert page.evaluate('window.done.length')==0;assert page.locator('[data-order-finalize]').first.is_disabled();assert page.evaluate('(k)=>JSON.parse(localStorage.getItem(k)).items[0].quantity',dk)==3
  assert not errors,(label,errors)
  assert not any(c[0]=='POST' for c in calls),label
  results.append({'case':label,'width':width,'zero_posts':True,'browser':'Chromium','mocked_network':True});print('PASS',label,flush=True);ctx.close()
 browser.close()
print(json.dumps({'status':'PASS_BROWSER_FIXTURE','cases':results,'backend':'mocked responses only','production_authorized':False},indent=2))
