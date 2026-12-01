"""Verify two specific accepted staff criteria, not full issue acceptance.
Real A23-56 JS/CSS in a synthetic operator workspace; injected in-memory transport."""
import sys,pathlib,zipfile,hashlib,json,os,mimetypes
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
SOURCE='9424b2d5d12b9194602bf32602a3935209ff56a8d49b512730213a9f919151b4'
def main():
 src,out,c=P(sys.argv[1]),P(sys.argv[2]),sys.argv[3]
 assert os.environ.get('GITHUB_ACTIONS')=='true' and H(src.read_bytes())==SOURCE and c in ('local','public')
 out.mkdir(parents=True,exist_ok=False)
 pre='public/' if c=='local' else ''
 with zipfile.ZipFile(src) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  tree={n.split('/',2)[2]:z.read(n) for n in z.namelist() if n.startswith(f'source/{c}/')}
 assert len(tree)==(627 if c=='local' else 259)
 css=['assets/scds/tokens.css','assets/scds/components.css']+(['assets/scds/remote-staff.css'] if c=='public' else [])+[pre+'assets/product-ui.css']
 scripts=[pre+'assets/staff-app/sellable-picker.js',pre+'assets/order-line-ui.js',pre+'assets/staff-app/order-draft-workspace.js']
 for n in css+scripts:assert n in tree,n
 items=[{'id':i,'name':f'آیتم آزمایشی {i}','price':100000,'category_id':1,'category_name':'آزمایشی','takeaway_allowed':True} for i in range(1,31)]
 fixture={'tables':[{'id':1,'name':'میز آزمایشی','session_id':9,'account_total':0}],'catalog':items,'catalog_groups':[{'id':1,'name':'منو','categories':[{'id':1,'name':'آزمایشی','item_ids':list(range(1,31))}]}]}
 html='<html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'+''.join('<style>'+tree[n].decode()+'</style>' for n in css)+'<body data-page="operator" data-staff-ui-mode="'+c+'" data-projection-id="qa-synthetic"><div class="sc-shell"><main class="sc-shell__main"><div class="sc-shell__content"><section class="sc-hall-workspace" data-operator-workspace data-staff-ui-mode="'+c+'"><section class="sc-order-route" data-order-view><div id="order" data-order-workspace-host></div></section></section></div></main></div>'+''.join('<script>'+tree[n].decode()+'</script>' for n in scripts)+'''<script>
 window.calls=[];window.finished=[];window.mode='success';
 const workspace=FIXTURE;
 const transport={get:async(a,p)=>{if(a==='workspace')return workspace;if(a==='draft')return {draft:{id:123,table_id:1,version:1,items:workspace.catalog.slice(0,window.seedCount).map(x=>({...x,quantity:1,unit_price:x.price,note:'',fulfillment_mode:'dine_in'}))}};throw Error('unexpected get '+a)},canMutate:()=>true,finalizeAtomic:async p=>{window.calls.push(structuredClone(p));if(window.mode==='failure')throw Error('ثبت آزمایشی ناموفق بود');return {success:true,order_number:123,order_id:123}},post:async()=>{throw Error('unexpected post')}};
 window.ctrl=SoknaOrderWorkspace.mount(document.querySelector('#order'),{tableId:1,transport,onFinalized:x=>window.finished.push(x)});
 </script></body></html>'''.replace('FIXTURE',json.dumps(fixture,ensure_ascii=False))
 rows=[]
 receipt={'status':'INCOMPLETE','component':c,'source_sha256':SOURCE,'asset_hashes':{n:H(tree[n]) for n in css+scripts},'cases':rows,'scope':'actual order workspace JS/CSS with source-shaped shell and valid synthetic server draft; keyboard dismissal by blur; injected transport; no actual backend, menu card geometry is a separate unresolved observation','production_authorized':False,'field_host_tested':False}
 def flush():(out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
 with sync_playwright() as pw:
  b=pw.chromium.launch(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
  for w in (320,390,430):
   for name in ('N19-08-unconfirmed-note-flush','MUI-041-failed-order-feedback'):
    if c=='local' and name.startswith('MUI'):continue # already passed in first run
    ctx=b.new_context(viewport={'width':w,'height':800},locale='fa-IR',has_touch=w<821,is_mobile=w<821)
    page=ctx.new_page();page.add_init_script('window.seedCount='+str(1 if name.startswith('N19') else 20));page.set_default_timeout(6500);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    def route(r):
     u=urlparse(r.request.url)
     if u.hostname!='qa.invalid':return r.abort()
     if u.path=='/fixture':return r.fulfill(body=html,content_type='text/html; charset=utf-8')
     k=u.path.lstrip('/')
     for n in (pre+k,k):
      if n in tree and k.startswith('assets/'):return r.fulfill(body=tree[n],content_type=mimetypes.guess_type(k)[0] or 'application/octet-stream')
     return r.fulfill(status=404,body='')
    page.route('**/*',route)
    row={'case':name,'width':w}
    try:
     page.goto('http://qa.invalid/fixture',wait_until='domcontentloaded')
     page.locator('[data-order-add="1"]').first.wait_for()
     page.wait_for_function("document.querySelector('#order')?.getAttribute('aria-busy')===null")
     def add(i):page.locator(f'[data-order-add="{i}"]').first.click()
     def cart():
      if w<821:page.locator('.sc-order-mobile-switch [data-order-mobile-pane="cart"]').click()
     def visible(sel):return page.locator(sel+':visible').first
     if name.startswith('N19'):
      cart()
      visible('[data-order-note-item]').click()
      note=visible('[data-order-note-input]');note.fill('بدون شکر لطفاً')
      assert note.input_value()=='بدون شکر لطفاً'
      # Dismiss keyboard focus without saving the note or pressing Enter.
      note.blur();page.wait_for_function("document.activeElement?.hasAttribute('data-order-note-input')===false")
      # No confirm button or Enter before submitting.
      visible('[data-order-finalize]').click()
      page.wait_for_function('window.finished.length===1')
      calls=page.evaluate('window.calls')
      assert len(calls)==1 and calls[0]['table_id']==1 and calls[0]['expected_session_id']==9
      assert len(calls[0]['items'])==1 and calls[0]['items'][0]['note']=='بدون شکر لطفاً' and calls[0]['items'][0]['quantity']==1,calls
      row['checks']={'one_mock_atomic_call':True,'unconfirmed_input_transmitted_exactly':True,'no_real_backend':True}
     else:
      cart()
      scroll=page.locator('[data-order-cart]')
      scroll.evaluate('e=>{e.scrollTop=e.scrollHeight}')
      page.evaluate("window.mode='failure'")
      button=visible('[data-order-finalize]');button.click()
      status=page.locator('[data-order-status]');status.wait_for(state='visible')
      page.wait_for_function("document.querySelector('[data-order-status]')?.dataset.tone==='danger'")
      calls=page.evaluate('window.calls')
      assert len(calls)==1 and len(calls[0]['items'])==20 and page.evaluate('window.finished.length')==0
      assert status.inner_text()=='ثبت آزمایشی ناموفق بود'
      r=status.bounding_box();a=button.bounding_box();assert r and a
      assert r['x']>=-1 and r['x']+r['width']<=w+1 and r['y']>=-1 and r['y']+r['height']<=801,(r,a)
      if w<821:
       assert abs((r['y']+r['height'])-a['y'])<=220,(r,a)
       button.click(trial=True)
      assert page.locator('[data-order-line]').count()==20
      row['checks']={'one_mock_failed_call':True,'no_completion':True,'cart_lines_preserved':20,'error_within_viewport':True,'mobile_near_action':w<821,'status_geometry':r,'action_geometry':a}
     assert not errors,errors
     row['status']='PASS'
    except Exception as e:row['status']='FAIL';row['error']=str(e)[:2000]
    try:
     p=out/f'{name}-{w}.png';page.screenshot(path=str(p),timeout=5000,animations='disabled');row['screenshot']={'file':p.name,'sha256':H(p.read_bytes())}
    except Exception as e:row['status']='FAIL';row['screenshot_error']=str(e)[:500]
    rows.append(row);flush();print(c,name,w,row['status'],row.get('error',''),flush=True);ctx.close()
  b.close()
 receipt['status']='PASS_NARROW_STAFF_CRITERIA' if len(rows)==(3 if c=='local' else 6) and all(x['status']=='PASS' for x in rows) else 'BLOCKED_NARROW_STAFF_CRITERIA'
 flush();return 0 if receipt['status'].startswith('PASS') else 1
if __name__=='__main__':sys.exit(main())
