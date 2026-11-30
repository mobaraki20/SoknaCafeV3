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

 # The isolated CSS delta is not part of A23-55, is not an installable archive,
 # and is exercised only by the hit-test page, not the exact-source order test.
 css_path=prefix+'assets/product-ui.css'
 expected={'local':'bf62c759d955c677f420ae20c9cc7335585e440f298282da72cae4f6cedfc7fa','public':'a1e79cd9edc3b36a987b8d730570896250a2ac72f50863664f93a579e0348c50'}
 assert H(tree[css_path])==expected[c]
 delta=P(__file__).with_name('qa_a23_55_dialog_toast_candidate.css').read_bytes()
 patched_css=tree[css_path]+delta
 results=[]
 receipt={'status':'INCOMPLETE','component':c,'source_sha256':SOURCE,'cases':results,'scope':'synthetic renderer and mocked network, no real submission; N02 inline reset applies to Public only; N03 search layer only','field_host_tested':False,'production_authorized':False,'all_required_ui_issues_covered':False,'candidate_delta':{'path':css_path,'before':expected[c],'after':H(patched_css),'delta_sha256':H(delta),'scope':'isolated shared native dialog only; not merged'}}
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
     if q.get('action')=='submission_status':
      if q.get('request_id')!='qa-synthetic-request':
       errors.append('submission_status request identity mismatch');return r.fulfill(status=400,json={'success':False})
      return r.fulfill(json={'success':True,'terminal':False,'request_id':'qa-synthetic-request','state':'processing'})
     if q.get('action')!='list':
      errors.append('unexpected orders action '+str(q.get('action')));return r.fulfill(status=400,json={'success':False})
     return r.fulfill(json={'success':True,'orders':[{'order_code':'QA-OLD','order_number':42,'status':'completed','items':[{'name':'چای','quantity':1,'unit_price':100000}],'total_amount':100000}]})
    if u.path=='/qa/create':
     q=r.request.post_data_json;calls.append((u.path,'create'));assert q.get('client_token') and q.get('items');return r.fulfill(json={'success':True,'terminal':False,'request_id':'qa-synthetic-request','client_token':q['client_token'],'state':'processing'})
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
   def pending():
    page.goto('http://qa.invalid/fixture',wait_until='domcontentloaded');page.locator('[data-sg-recent-orders]').wait_for(state='visible')
    page.locator('[data-sg-qty-inc="1"]').first.click()
    page.locator('[data-sg-open-cart]').click();page.locator('[data-sg-order-submit]').click()
    page.locator('[data-sg-success-modal]').wait_for(state='visible')
    page.wait_for_function("document.querySelector('[data-sg-success-code]')?.textContent==='در حال ارسال'")
    page.wait_for_timeout(650)
    assert page.locator('[data-sg-success-modal]').is_visible() and not page.locator('[data-sg-toast]').is_visible()
    assert any(x==('/qa/orders','submission_status') for x in calls),calls
    assert len([x for x in calls if x[0]=='/qa/create'])==1 and not errors,(calls,errors)
    return {'mocked_create_count':1,'pending_modal_visible':True,'no_duplicate_toast':True,'page_errors':errors}
   record('N05-pending-order-no-duplicate-toast',pending)
   ctx.close()
  # A separate visual check: hit testing rather than simply testing a toast DOM node.
  for w in (320,390,430,1280):
   ctx=b.new_context(viewport={'width':w,'height':800},locale='fa-IR');page=ctx.new_page();page.set_default_timeout(5000);page.route('**/*',lambda r:r.abort())
   def hit():
    styles=['assets/scds/tokens.css','assets/scds/components.css',prefix+'assets/product-ui.css']
    page.set_content('<html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'+''.join('<style>'+(patched_css if k==css_path else tree[k]).decode()+'</style>' for k in styles)+'<main><button id="open" class="sc-button">آزمایش</button></main></html>',wait_until='domcontentloaded')
    page.add_script_tag(content=tree[prefix+'assets/ui-dialogs.js'].decode())
    page.evaluate("()=>{void SoknaUI.confirm('تأیید به‌روزرسانی','آیا عملیات آزمایشی ادامه پیدا کند؟',true)}")
    page.locator('dialog[open]').wait_for()
    page.evaluate("()=>{SoknaUI.toast('خطای آزمایشی',{tone:'danger',duration:0})}")
    page.wait_for_function("document.querySelector('dialog[open] .sc-toast')?.classList.contains('is-visible') || document.querySelector('dialog[open] .sc-toast')")
    page.wait_for_timeout(250)
    a=page.evaluate("""()=>[...document.querySelectorAll('dialog[open] [data-dialog-role]')].map(e=>{let b=e.getBoundingClientRect();let h=document.elementFromPoint(b.x+b.width/2,b.y+b.height/2);return {role:e.dataset.dialogRole,reachable:e===h||e.contains(h),hit:h?.className||'',bounds:[b.x,b.y,b.width,b.height]}})""")
    assert len(a)==2 and all(x['reachable'] for x in a),a
    page.locator('dialog[open] [data-dialog-role="primary"]').click(trial=True)
    page.locator('dialog[open] [data-dialog-role="cancel"]').click(trial=True)
    page.locator('dialog[open] .sc-toast__close').click(trial=True)
    return {'actions':a,'all_action_centers_reachable':True,'real_actionability_trial':True}
   record('N06-candidate-toast-action-hit-test',hit)
   r=results[-1]
   ctx.close()
  b.close()
 receipt['status']='PASS_TARGETED_PENDING_AND_CSS_CANDIDATE' if all(x['status']=='PASS' for x in results) else 'BLOCKED_TARGETED_PENDING_OR_CSS_CANDIDATE'
 flush()
 return 0 if receipt['status'].startswith('PASS') else 1
if __name__=='__main__':sys.exit(main())
