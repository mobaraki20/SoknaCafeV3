import sys,json,pathlib,os,threading,hashlib,time,statistics
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
# Real browser, actual extracted renderer functions, controlled synthetic API data.
# Full auth/SQL page loading and OS notification display are outside this fixture.
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  if self.path.split('?')[0] in ('/staff/sw.js','/cafe/staff/sw.js'):
   data=(root/'KA/assets/scds/staff-sw.js').read_bytes();self.send_response(200);self.send_header('Content-Type','application/javascript');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
  else:
   self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(b'<!doctype html><html><body>QA fixture</body></html>')
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start();origin=f'http://127.0.0.1:{server.server_port}'
rows=[];route=[]
html='''<div data-reports><form data-purchase-price-filters><select name=inventory_item_id></select><select name=category></select><select name=supplier></select><select name=direction><option value="">All</option><option value="increase">Increase</option><option value="decrease">Decrease</option></select><select name=sort><option value=date>Date</option><option value=percent>Percent</option><option value=impact>Impact</option></select></form><div data-purchase-price-summary></div><div data-purchase-price-item-stats></div><table><tbody data-purchase-price-rows></tbody></table></div>'''
def extract(p):
 s=p.read_text();lines=s.splitlines();pre='\n'.join(next(l for l in lines if l.startswith(a)) for a in ['const root=document.querySelector','const L=','const field=','const displayMoney=','const el=','function serviceMetric(']);return '(()=>{\n'+pre+'\n'+s[s.index('let purchasePriceData='):s.index('function renderInventory',s.index('let purchasePriceData='))]+"\nwindow.qaRender=renderPurchasePriceChanges;window.qaFilter=filteredPurchaseEvents;})();"
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ.get('SOKNA_CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
 for scope in ['/staff/','/cafe/staff/']:
  ctx=browser.new_context(service_workers='allow');page=ctx.new_page();page.goto(origin+scope)
  page.evaluate("async scope=>{await navigator.serviceWorker.register(scope+'sw.js',{scope});await navigator.serviceWorker.ready}",scope)
  worker=ctx.service_workers[0];cases=[('/finance/?tab=receipts&invoice_id=123','reports/?invoice_id=123#report-invoices'),('/finance/?invoice_id=123&tab=receipts','reports/?invoice_id=123#report-invoices'),('/finance/?tab=receipts&invoice_id=1&invoice_id=2',''),('/finance/?tab=receipts&invoice_id=%31',''),('//foreign.invalid/','')]
  for raw,want in cases:
   got=worker.evaluate('raw=>notificationTarget(raw)',raw);assert got==origin+scope+want,(raw,got,want)
   page.goto(got);assert page.url==got
   route.append(dict(scope=scope,input=raw,result=got[len(origin):]))
  ctx.close()
 for host,rel in [('HK','public/assets/reports-workspace.js'),('KA','assets/reports-workspace.js')]:
  for width in [390,1440]:
   ctx=browser.new_context(viewport={'width':width,'height':900});page=ctx.new_page();page.goto(origin+'/staff/reports/?purchase_price_event=17');page.set_content(html)
   # Candidate and baseline are tested in the same actual browser DOM, not VM.
   paths=[root/'base'/host/rel,root/host/rel]
   metrics=[];results=[]
   for path in paths:
    page.goto(origin+'/staff/reports/?purchase_price_event=17');page.set_content(html);page.add_script_tag(content=extract(path));assert page.evaluate("typeof window.qaRender==='function'"),'renderer injection failed';res=page.evaluate('''async () => {
      const data={summary:{},items:[{inventory_item_id:1,item_name:'ITEM1'},{inventory_item_id:2,item_name:'ITEM2'}],categories:[{category_key:'a',category_name:'A'}],suppliers:['SUP'],rows:Array.from({length:10000},(_,i)=>({id:i+1,inventory_item_id:1+i%2,item_name:'ROW'+(i+1),category_key:'a',supplier:'SUP',direction:i%2?'increase':'decrease',purchase_occurred_at:`2026-01-${String(i%28+1).padStart(2,'0')}`,normalized_unit_cost:100+i%7,base_unit:'count',delta_last_percent:i%7?String((i*97)%113-56):null,delta_average_percent:null,impact_vs_last:i%5?String((i*71)%1301):null,impact_vs_average:null,receipt_id:i+1,last_unit_cost:99,weighted_average_before:null,notification_level:'standard'}))};
      const form=document.querySelector('form'),sort=form.elements.sort;const answers={},times={};
      for(const type of ['date','percent','impact']){sort.value=type;const t=performance.now();qaRender(data,true);const dom=performance.now()-t;await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));times[type]={dom_ms:dom,frame_ms:performance.now()-t,rows:document.querySelectorAll('tbody tr').length};answers[type]=Array.from(document.querySelectorAll('tbody tr')).map(r=>r.cells[1].textContent);if(times[type].rows!==10000||!document.querySelector('.sc-command-target'))throw Error('missing rows/highlight');}
      form.elements.inventory_item_id.value='2';form.elements.direction.value='increase';qaRender(data,false);answers.filtered=Array.from(document.querySelectorAll('tbody tr')).map(r=>r.cells[1].textContent);if(answers.filtered.length!==5000)throw Error('filter count');
      form.elements.supplier.append(new Option('Missing','Missing'));form.elements.supplier.value='Missing';qaRender(data,false);if(document.querySelectorAll('tbody tr').length!==1||document.querySelector('tbody tr td').colSpan!==7)throw Error('empty filter');
      return {answers,times};
    }''');results.append(res['answers']);metrics.append(res['times'])
   assert results[0]==results[1],(host,width,'DOM rows differ')
   rows.append(dict(host=host,viewport=width,rows=10000,baseline=metrics[0],candidate=metrics[1],exact_dom_order=True,filter_count=5000,highlight=True))
   ctx.close()
 browser.close()
server.shutdown()
receipt=dict(scope='REAL_CHROMIUM_EXACT_RENDERER_DOM_AND_ACTUAL_REGISTERED_SW_ROUTE_FIXTURE',full_app_auth_and_backend=False,system_notification_click_and_display=False,route_checks=route,report_results=rows,production_authorized=False)
(out/'browser-receipt.json').write_text(json.dumps(receipt,indent=2));print('PASS browser fixture',len(route),'routes',len(rows),'report viewport cases')
