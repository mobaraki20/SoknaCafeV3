"""Exact A23-58 R142 remaining Public widths and mixed fulfillment/tax; real renderer, synthetic catalogue and quote.
No production endpoint or mutation. Retain each case and screenshot even on failure."""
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
 fixture=P(__file__).with_name('qa_a23_56_reg003_cart_fixture.php')
 html=subprocess.check_output(['php',str(fixture),str(root),c],timeout=15,stderr=subprocess.STDOUT)
 results=[]
 receipt={'status':'INCOMPLETE','component':c,'source_sha256':SOURCE,'cases':results,'scope':'exact guest renderer and browser assets; synthetic catalogue and financial quote; no real backend or real keyboard','field_host_tested':False,'production_authorized':False,'all_required_ui_issues_covered':False,'asset_hashes':{n:H(v) for n,v in tree.items() if n in [prefix+'assets/scds/guest.js',prefix+'assets/scds/guest.css',prefix+'assets/scds/guest-contract.css',prefix+'assets/product-ui.css']}}
 def flush(): (out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
 flush()
 with sync_playwright() as pw:
  b=pw.chromium.launch(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
  for w in (360,768,390):
   for name in (('N13-N14-quantity-layout',) if w!=390 else ('N10-N11-mixed-and-tax','N01-N02-keyboard-transition')):
    ctx=b.new_context(viewport={'width':w,'height':800},locale='fa-IR',has_touch=True,is_mobile=True)
    page=ctx.new_page();page.set_default_timeout(6000);errors=[];page.on('pageerror',lambda e: errors.append(str(e)));calls=[];quote={'discount':0,'tax':0}
    def route(r):
     u=urlparse(r.request.url)
     if u.hostname!='qa.invalid':return r.abort()
     if u.path=='/fixture': return r.fulfill(body=html,content_type='text/html; charset=utf-8')
     if u.path=='/qa/orders':
      q=r.request.post_data_json;calls.append(('orders',q.get('action')))
      return r.fulfill(json={'success':True,'orders':[]})
     if u.path=='/qa/quote':
      q=r.request.post_data_json;calls.append(('quote',q))
      subtotal=sum(int(i['quantity'])*100000 for i in q['items'])
      return r.fulfill(json={'success':True,'financial_preview':{'subtotal':subtotal,'discount':quote['discount'],'tax':quote['tax'],'total':subtotal-quote['discount']+quote['tax']}})
     if u.path=='/qa/create':
      calls.append(('FORBIDDEN_CREATE',None));return r.fulfill(status=400,json={'success':False})
     k=u.path.lstrip('/')
     for key in (prefix+k,k):
      if key in tree and k.startswith('assets/'):return r.fulfill(body=tree[key],content_type=mimetypes.guess_type(k)[0] or 'application/octet-stream')
     return r.fulfill(status=404,body='')
    page.route('**/*',route)
    def click(sel):page.locator(sel).first.click()
    def cart():
     click('[data-sg-qty-inc="1"]');click('[data-sg-open-cart]')
     page.locator('[data-sg-cart-drawer]').wait_for(state='visible')
     return page.locator('.sg-cart-line').first
    def detail():
     click('[data-sg-open-detail="1"]');page.locator('[data-sg-item-modal]').wait_for(state='visible')
    def amount(selector):
     s=page.locator(selector).inner_text()
     return int(''.join(x for x in s if x.isdecimal()) or 0)
    def run():
     page.goto('http://qa.invalid/fixture',wait_until='domcontentloaded')
     if name=='N10-N11-mixed-and-tax':
      click('[data-sg-qty-inc="1"]');click('[data-sg-qty-inc="1"]');click('[data-sg-qty-inc="2"]');click('[data-sg-open-cart]')
      page.locator('[data-sg-cart-drawer]').wait_for(state='visible')
      f=page.locator('.sg-cart-line[data-id="1"] details.sg-fulfillment');assert not f.evaluate('e=>e.open')
      f.locator('summary').click();f.locator('[data-sg-takeaway-delta="1"]').click()
      assert '۱ از ۲' in f.locator('summary').inner_text() and '۰ از ۱' in page.locator('.sg-cart-line[data-id="2"] details.sg-fulfillment summary').inner_text()
      def mixed():
       return any(t=='quote' and any(i['id']==1 and i['quantity']==1 and i['fulfillment_mode']=='takeaway' for i in q['items']) and any(i['id']==1 and i['quantity']==1 and i['fulfillment_mode']=='dine_in' for i in q['items']) for t,q in calls)
      for _ in range(25):
       if mixed():break
       page.wait_for_timeout(100)
      assert mixed(),calls
      rev=page.locator('[data-sg-fulfillment-review]');assert not rev.evaluate('e=>e.open')
      assert 'ترکیبی' in page.locator('[data-sg-fulfillment-summary]').inner_text()
      rev.locator('summary').click();rev.locator('[data-sg-fulfillment-all="takeaway"]').click()
      assert 'همه بیرون‌بر' in page.locator('[data-sg-fulfillment-summary]').inner_text()
      rev.locator('[data-sg-fulfillment-all="dinein"]').click();assert 'همین‌جا' in page.locator('[data-sg-fulfillment-summary]').inner_text()
      quote.update(tax=15000,discount=10000)
      click('[data-sg-cart-drawer] header [data-sg-close-layer]');click('[data-sg-open-cart]')
      page.wait_for_function("document.querySelector('[data-sg-quote-tax-row]')?.hidden===false && document.querySelector('[data-sg-quote-discount-row]')?.hidden===false")
      assert amount('[data-sg-quote-subtotal]')==300000 and amount('[data-sg-quote-tax]')==15000 and amount('[data-sg-quote-discount]')==10000 and amount('[data-sg-quote-total]')==305000
      assert page.locator('[data-sg-quote-subtotal-row]').is_visible()
      return {'mixed_split_payload':True,'compact_global_presets':True,'tax_and_discount':True,'total':305000,'mock_quote_only':True}
     if name=='N01-N02-keyboard-transition':
      page.locator('[data-sg-search]').fill('بستنی')
      page.wait_for_function("document.querySelectorAll('.sg-search-result-card').length===4")
      page.evaluate("()=>{Object.defineProperty(window.visualViewport,'height',{configurable:true,value:400});window.visualViewport.dispatchEvent(new Event('resize'));}")
      page.wait_for_function("document.querySelector('[data-sg-app]').classList.contains('sg-keyboard-open')")
      last=page.locator('.sg-search-result-card').last;last.scroll_into_view_if_needed();last.locator('[data-sg-qty-inc]').click(trial=True)
      page.locator('[data-sg-search]').fill('ناموجودآزمایشی');reset=page.locator('.sg-search-empty-reset');reset.scroll_into_view_if_needed();reset.click(trial=True)
      page.evaluate("()=>{Object.defineProperty(window.visualViewport,'height',{configurable:true,value:800});window.visualViewport.dispatchEvent(new Event('resize'));}")
      page.wait_for_function("!document.querySelector('[data-sg-app]').classList.contains('sg-keyboard-open')")
      reset.click();page.wait_for_function("!document.querySelector('[data-sg-app]').classList.contains('sg-search-active')")
      assert page.locator('[data-sg-search]').input_value()==''
      return {'four_results_last_actionable':True,'reset_actionable_reduced_viewport':True,'keyboard_close_recovered':True,'reset_cleared':True,'physical_keyboard_tested':False}
     if name=='N13-N14-quantity-layout':
      detail()
      d=page.evaluate("""()=>{const r=s=>document.querySelector(s).getBoundingClientRect();const a=r('[data-sg-detail-dec]'),b=r('[data-sg-detail-inc]'),f=r('.sg-item-detail-footer'),add=r('[data-sg-detail-add]'),q=r('[data-sg-detail-controls]');return {inc_left:b.x<a.x,dec:a.x,inc:b.x,footer:[f.left,f.right],qty:[q.left,q.right],add:[add.left,add.right],overlap:!(q.right<=add.left+1||add.right<=q.left+1||q.bottom<=add.top+1||add.bottom<=q.top+1),viewport:innerWidth}}""")
      assert d['qty'][0]>=d['footer'][0]-1 and d['qty'][1]<=d['footer'][1]+1 and d['add'][0]>=d['footer'][0]-1 and d['add'][1]<=d['footer'][1]+1 and not d['overlap'],d
      assert page.locator('[data-sg-detail-add]').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
      page.locator('[data-sg-detail-inc]').click(trial=True);page.locator('[data-sg-detail-add]').click(trial=True)
      click('[data-sg-detail-inc]');assert amount('[data-sg-detail-qty]')==2
      click('[data-sg-detail-add]');page.locator('[data-sg-item-modal]').wait_for(state='hidden')
      click('[data-sg-open-cart]')
      a=page.evaluate("""()=>{const r=s=>document.querySelector(s).getBoundingClientRect().x;return {inc_left:r('[data-sg-cart-delta="1"]')<r('[data-sg-cart-delta="-1"]')}}""")
      assert a['inc_left']==d['inc_left'],(a,d)
      return {'detail_footer_contained':True,'actionable':True,'same_physical_plus_direction':True,'detail_geometry':d,'cart_geometry':a}
     if name=='N03-detail-cart-back':
      detail();page.evaluate('history.back()');page.locator('[data-sg-item-modal]').wait_for(state='hidden')
      cart();page.evaluate('history.back()');page.locator('[data-sg-cart-drawer]').wait_for(state='hidden')
      assert page.url=='http://qa.invalid/fixture'
      return {'detail_back_closed':True,'cart_back_closed':True,'same_document':True,'nested_confirmation_and_android_not_tested':True}
     if name=='N25-add-from-search':
      page.locator('[data-sg-search]').fill('بستنی وانیلی')
      result=page.locator('.sg-search-result-card');result.wait_for()
      result.locator('[data-sg-qty-inc="1"]').click()
      assert amount('[data-sg-basket-count]')==1
      return {'one_result':result.count()==1,'one_item_added':True}
    row={'case':name,'width':w}
    try:
     row['checks']=run();assert not errors,errors;assert not any(x[0]=='FORBIDDEN_CREATE' for x in calls),calls
     row['status']='PASS'
    except Exception as e:row['status']='FAIL';row['error']=str(e)[:2000]
    try:
     p=out/f'{name}-{w}.png';page.screenshot(path=str(p),timeout=5000,animations='disabled');row['screenshot']={'file':p.name,'sha256':H(p.read_bytes())}
    except Exception as e:row['status']='FAIL';row['screenshot_error']=str(e)[:500]
    results.append(row);flush();print(c,name,w,row['status'],row.get('error',''),flush=True);ctx.close()
  b.close()
 receipt['status']='PASS_NARROW_EXACT_A2358_R142_SUPPLEMENT' if len(results)==4 and all(x['status']=='PASS' for x in results) else 'BLOCKED_NARROW_EXACT_A2358_R142_SUPPLEMENT'
 flush();return 0 if receipt['status'].startswith('PASS') else 1
if __name__=='__main__':sys.exit(main())
