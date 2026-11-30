#!/usr/bin/env python3
"""Source-bound follow-up of N02 scope, real N04 UI state and N05 synthetic submission.
No production service or database is contacted. Preserve separate logical and visual evidence.
"""
import json,hashlib,pathlib,mimetypes,zipfile,sys,subprocess,os
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
SOURCE="d516163f3092f8f2cca25befbf8a4e83f55eebc0def862a05311ada0bf92f5b5"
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
 fixture=P(__file__).with_name('qa_a23_55_reg003_guest_followup.php')
 html=subprocess.check_output(['php',str(fixture),str(root),c],timeout=15,stderr=subprocess.STDOUT)
 results=[]
 receipt={'status':'INCOMPLETE','component':c,'source_sha256':SOURCE,'cases':results,'scope':'synthetic renderer and mocked network, no real submission; N02 inline reset applies to Public only; N03 search layer only','field_host_tested':False,'production_authorized':False,'all_required_ui_issues_covered':False}
 def flush():
  (out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
 with sync_playwright() as pw:
  b=pw.chromium.launch(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
  for w in (320,390,430):
   ctx=b.new_context(viewport={'width':w,'height':800},locale='fa-IR',has_touch=True,is_mobile=True)
   page=ctx.new_page();page.set_default_timeout(5000);errors=[];page.on('pageerror',lambda e: errors.append(str(e)));calls=[]
   def route(r):
    u=urlparse(r.request.url)
    if u.hostname!='qa.invalid':return r.abort()
    if u.path=='/fixture': return r.fulfill(body=html,content_type='text/html; charset=utf-8')
    if u.path=='/qa/orders':
     q=r.request.post_data_json;calls.append((u.path,q.get('action')))
     assert q['action']=='list'
     return r.fulfill(json={'success':True,'orders':[{'order_code':'QA-OLD','order_number':42,'status':'completed','items':[{'name':'چای','quantity':1,'unit_price':100000}],'total_amount':100000}]})
    if u.path=='/qa/create':
     q=r.request.post_data_json;calls.append((u.path,'create'));return r.fulfill(json={'success':True,'terminal':False,'request_id':'qa-synthetic-request'})
    k=u.path.lstrip('/')
    for key in (prefix+k,k):
     if key in tree and k.startswith('assets/'):return r.fulfill(body=tree[key],content_type=mimetypes.guess_type(k)[0] or 'application/octet-stream')
    return r.fulfill(status=404,body='')
   page.route('**/*',route)
   def record(name,fn):
    r={'case':name,'width':w}
    try:r['checks']=fn();r['status']='PASS'
    except Exception as e:r['status']='FAIL';r['error']=str(e)[:2000]
    try:
     p=out/f'{name}-{w}.png';page.screenshot(path=str(p),timeout=5000,animations='disabled');r['screenshot']={'file':p.name,'sha256':H(p.read_bytes())}
    except Exception as e:r['status']='FAIL';r['screenshot_error']=str(e)[:500]
    results.append(r);flush();print(c,name,w,r['status'],r.get('error',''),flush=True)
   def n04():
    page.goto('http://qa.invalid/fixture',wait_until='domcontentloaded')
    bar=page.locator('[data-sg-recent-orders]');bar.wait_for(state='visible')
    assert 'مشاهده' in bar.inner_text()
    page.locator('[data-sg-search]').fill('بستنی')
    page.wait_for_function("document.querySelectorAll('.sg-search-result-card').length===4")
    page.evaluate("()=>{const vv=window.visualViewport;Object.defineProperty(vv,'height',{configurable:true,value:400});vv.dispatchEvent(new Event('resize'));}")
    page.wait_for_function("document.querySelector('[data-sg-app]').classList.contains('sg-keyboard-open')")
    assert not bar.is_visible(),'previous order bar remained visible'
    return {'recent_order_bar_initially_visible':True,'hidden_during_search':True,'keyboard_simulated':True}
   record('N04-real-recent-order-hidden',n04)
   def reset():
    page.locator('[data-sg-search]').fill('ناموجودآزمایشی')
    selector='.sg-search-empty-reset' if c=='public' else '[data-sg-search-back]'
    p=page.locator(selector);p.scroll_into_view_if_needed();assert p.is_visible()
    p.click();page.wait_for_function("!document.querySelector('[data-sg-app]').classList.contains('sg-search-active')")
    assert page.locator('[data-sg-search]').input_value()==''
    page.evaluate("()=>{delete window.visualViewport.height;window.visualViewport.dispatchEvent(new Event('resize'));}")
    page.locator('[data-sg-recent-orders]').wait_for(state='visible')
    return {'correct_component_control':selector,'clear':True,'recent_order_restored':True}
   record('N02-scoped-reset-and-N04-restored',reset)
   def back():
    page.locator('[data-sg-search]').fill('بستنی')
    page.wait_for_function("document.querySelectorAll('.sg-search-result-card').length===4")
    page.evaluate('()=>{history.back()}')
    page.wait_for_function("!document.querySelector('[data-sg-app]').classList.contains('sg-search-active')")
    assert page.url=='http://qa.invalid/fixture' and page.locator('[data-sg-search]').input_value()==''
    return {'search_layer_closed':True,'same_document':True}
   record('N03-search-history-back',back)
   def pending():
    page.reload(wait_until='domcontentloaded');page.locator('[data-sg-recent-orders]').wait_for(state='visible')
    page.locator('[data-sg-qty-inc="1"]').first.click()
    page.locator('[data-sg-open-cart]').click();page.locator('[data-sg-order-submit]').click()
    page.locator('[data-sg-success-modal]').wait_for(state='visible')
    assert not page.locator('[data-sg-toast]').is_visible()
    assert len([x for x in calls if x[0]=='/qa/create'])==1 and not errors,(calls,errors)
    return {'mocked_create_count':1,'pending_modal_visible':True,'no_duplicate_toast':True,'page_errors':errors}
   record('N05-pending-order-no-duplicate-toast',pending)
   ctx.close()
  # A separate visual check: hit testing rather than simply testing a toast DOM node.
  for w in (320,390,430,1280):
   ctx=b.new_context(viewport={'width':w,'height':800},locale='fa-IR');page=ctx.new_page();page.set_default_timeout(5000);page.route('**/*',lambda r:r.abort())
   def hit():
    styles=['assets/scds/tokens.css','assets/scds/components.css',prefix+'assets/product-ui.css']
    page.set_content('<html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'+''.join('<style>'+tree[k].decode()+'</style>' for k in styles)+'<main><button id="open" class="sc-button">آزمایش</button></main></html>',wait_until='domcontentloaded')
    page.add_script_tag(content=tree[prefix+'assets/ui-dialogs.js'].decode())
    page.evaluate("()=>{void SoknaUI.confirm('تأیید به‌روزرسانی','آیا عملیات آزمایشی ادامه پیدا کند؟',true)}")
    page.locator('dialog[open]').wait_for()
    page.evaluate("()=>{SoknaUI.toast('خطای آزمایشی',{tone:'danger',duration:0})}")
    page.wait_for_function("document.querySelector('dialog[open] .sc-toast')?.classList.contains('is-visible') || document.querySelector('dialog[open] .sc-toast')")
    page.wait_for_timeout(250)
    a=page.evaluate("""()=>[...document.querySelectorAll('dialog[open] [data-dialog-role]')].map(e=>{let b=e.getBoundingClientRect();let h=document.elementFromPoint(b.x+b.width/2,b.y+b.height/2);return {role:e.dataset.dialogRole,reachable:e===h||e.contains(h),hit:h?.className||'',bounds:[b.x,b.y,b.width,b.height]}})""")
    # Keep actual failed checks in the receipt, never silently count them as success.
    return {'actions':a,'all_action_centers_reachable':len(a)==2 and all(x['reachable'] for x in a)}
   record('N06-toast-action-hit-test',hit)
   r=results[-1]
   if r.get('checks',{}).get('all_action_centers_reachable') is not True:
    r['status']='FAIL';r['error']='Toast overlapped one or more dialog action centers';flush()
   ctx.close()
  b.close()
 receipt['status']='PASS_NARROW_FOLLOWUP' if all(x['status']=='PASS' for x in results) else 'BLOCKED_NARROW_FOLLOWUP'
 flush()
 return 0 if receipt['status'].startswith('PASS') else 1
if __name__=='__main__':sys.exit(main())
