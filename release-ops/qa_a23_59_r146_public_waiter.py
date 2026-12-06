"""R146 Public waiter supplement; exact source and Clean bytes, synthetic API, no real business writes."""
import hashlib, json, pathlib, zipfile, subprocess, sys, os, mimetypes
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
SOURCE='fc4ff35db3bf5660a1e009641807d5ebeac3700a9a41400a1768559a1fcb31ed'
CLEAN='bd32b98c2bfc63c79cd46b1374e4aca3fda212e74dbbba7b8a61e85750c309c7'
def main():
 src,clean,out=map(P,sys.argv[1:])
 context=os.environ.get('SOKNA_QA_FEATURED_CONTEXT')
 local=context=='231hg'
 component='local' if local else 'public'
 featured=context in ('35jw','231hg')
 source_sha='13d089067eff12902f0c880f3af0a4fed29493cb97edb764597d3adc3394ce61' if local else ('61aaf66b1cdcd28ef2d336c9f9a872fac93803d02e0fe5a9ed07b97c5bfced6d' if featured else SOURCE)
 clean_sha='246ee20bc2e6e9ef9263056b10c87a89be70a34005432736323e9a37d7588b59' if local else ('5ef2a8395aae5a1529008a1bfd8edb502dcc8e7b6138d794b140a83d75a5fc3b' if featured else CLEAN)
 assert os.environ.get('GITHUB_ACTIONS')=='true'
 assert H(src.read_bytes())==source_sha and H(clean.read_bytes())==clean_sha
 out.mkdir(parents=True,exist_ok=False)
 with zipfile.ZipFile(src) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  files={n:z.read(n) for n in z.namelist() if not n.endswith('/')} if featured else {n.split('/',2)[2]:z.read(n) for n in z.namelist() if n.startswith('source/public/')}
 assert len(files)==(627 if local else (267 if featured else 259))
 root=out.parent/('exact-'+component)
 for n,v in files.items():
  assert n and not P(n).is_absolute() and '..' not in P(n).parts and chr(92) not in n
  p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
 html=subprocess.check_output(['php',str(P(__file__).with_name('qa_a23_59_r146_waiter_fixture.php')),str(root),component],timeout=20)
 from bs4 import BeautifulSoup
 soup=BeautifulSoup(html,'html.parser')
 paths={urlparse(t.get('src') or t.get('href')).path for t in soup.select('script[src],link[rel=stylesheet]')}
 renderer='src/Domain/GuestLan/GuestLanPageRenderer.php' if local else 'src/Guest/GuestPageRenderer.php'
 def member(p):return ('public/' if local else '')+p.lstrip('/')
 with zipfile.ZipFile(clean) as z:
  pins={n:H(files[n]) for n in [renderer]+sorted(member(p) for p in paths)}
  for n,h in pins.items():assert H(z.read(n))==h,n
 receipt={'status':'INCOMPLETE','source_sha256':source_sha,'clean_sha256':clean_sha,'asset_hashes':pins,'cases':[],'scope':'actual Public renderer and browser assets; synthetic waiter API, real browser origin storage; no backend or field acceptance','production_authorized':False}
 def flush():(out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
 if featured: receipt['scope']=context+' exact current featured and discount layout and waiter error visibility only, actual assets, synthetic transport; no real backend, physical device, or complete REG003 acceptance'
 flush()
 with sync_playwright() as pw:
  b=pw.chromium.launch(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
  for w in (390,1280):
   ctx=b.new_context(viewport={'width':w,'height':820},locale='fa-IR')
   page=ctx.new_page();page.set_default_timeout(6500);calls=[];errors=[];state={'fail':True,'active':False}
   row={'width':w,'checks':{},'screenshots':[]};page.on('pageerror',lambda e:errors.append(str(e)))
   def route(rt):
    u=urlparse(rt.request.url);p=u.path
    if u.hostname!='qa.invalid':return rt.abort()
    if p=='/fixture':return rt.fulfill(body=html,content_type='text/html; charset=utf-8')
    if p in paths:return rt.fulfill(body=files[member(p)],content_type=mimetypes.guess_type(p)[0] or 'application/octet-stream')
    if p in ('/qa/waiter','/qa/orders','/qa/quote'):
     q=rt.request.post_data_json;calls.append({'path':p,'body':q});a=q.get('action');resp={'success':True};code=200
     if p=='/qa/waiter':
      if a=='create' and state['fail']:resp={'success':False,'code':'qa_rejected','message':'فراخوان آزمایشی رد شد.'};code=409
      elif a=='create':state['active']=True;resp.update(call_code='QA-CALL',status='new',owned=True)
      elif a=='status':resp.update(call_code='QA-CALL',status='new' if state['active'] else 'cancelled',owned=True)
      elif a=='cancel':state['active']=False;resp.update(status='cancelled')
      else:raise AssertionError(a)
     elif p=='/qa/orders':resp.update(orders=[])
     else:resp.update(financial_preview={'subtotal':0,'total':0})
     return rt.fulfill(status=code,json=resp)
    if p=='/qa/create':calls.append({'path':p,'forbidden':True})
    return rt.fulfill(status=404,body='')
   page.route('**/*',route)
   def shot(label):
    p=out/f'{component}-{w}-{label}.png';page.screenshot(path=str(p));row['screenshots'].append({'file':p.name,'sha256':H(p.read_bytes())})
   try:
    page.goto('http://qa.invalid/fixture',wait_until='domcontentloaded')
    assert page.evaluate("()=>{localStorage.setItem('qa_origin','ok');return localStorage.getItem('qa_origin')==='ok'}")
    waiter=page.locator('[data-sg-waiter]');modal=page.locator('[data-sg-waiter-confirm-modal]');ok=modal.locator('[data-sg-waiter-confirm]');no=modal.locator('[data-sg-close-layer]');toast=page.locator('[data-sg-toast]')
    if featured:
     cards=page.locator('[data-sg-featured-item]')
     assert cards.count()==4,'four_featured_cards'
     discounted=cards.locator('[data-sg-bundle-saving-card]')
     assert discounted.count()==1,'one_comparison_in_featured'
     current=cards.first.locator('.sg-bundle-current')
     expected=page.evaluate("new Intl.NumberFormat('fa-IR').format(100000)+' تومان'")
     assert current.inner_text()==expected,'actual_sale_price'
     assert discounted.inner_text()==page.evaluate("new Intl.NumberFormat('fa-IR').format(125000)"),'reference_price'
     geom=cards.evaluate_all("""cs=>cs.map(c=>{const r=c.getBoundingClientRect(),m=c.querySelector('.sg-featured-media').getBoundingClientRect();return {width:r.width,height:r.height,mediaWidth:m.width,mediaHeight:m.height}})""")
     assert all(x['width']>0 and x['height']>0 and abs(x['mediaWidth']-x['mediaHeight'])<=2 for x in geom),geom
     assert max(x['height'] for x in geom)-min(x['height'] for x in geom)<=2,geom
     assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),'page_horizontal_overflow'
     row['geometry']=geom;row['checks']['featured_price_and_layout']=True
     cards.first.scroll_into_view_if_needed();shot('featured')
     waiter.click();modal.wait_for();ok.click();toast.wait_for()
     assert 'فراخوان آزمایشی رد شد.' in toast.inner_text() and modal.is_visible()
     ok.click(trial=True);no.click(trial=True)
     box=toast.bounding_box();assert box and box['x']>=-1 and box['x']+box['width']<=w+1 and box['y']>=-1 and box['y']+box['height']<=821,box
     shot('feedback');row['checks']['current_layout_keeps_error_and_actions_visible']=True
     assert not errors,errors;assert not any(x['path']=='/qa/create' for x in calls)
     assert [x['body']['action'] for x in calls if x['path']=='/qa/waiter' and x['body']['action']!='status']==['create']
     row['status']='PASS'
    else:
     waiter.click();modal.wait_for();no.click();modal.wait_for(state='hidden');assert not any(x['path']=='/qa/waiter' for x in calls);row['checks']['decline_no_write']=True
     waiter.click();modal.wait_for();ok.click();toast.wait_for();assert 'فراخوان آزمایشی رد شد.' in toast.inner_text() and 'is-error' in toast.get_attribute('class');assert modal.is_visible();ok.click(trial=True);no.click(trial=True);shot('error');row['checks']['rejected_error_dialog_retained']=True
     state['fail']=False;ok.click();modal.wait_for(state='hidden');page.wait_for_function("document.querySelector('[data-sg-toast]').textContent.includes('گارسون مطلع شد')");assert 'is-error' not in toast.get_attribute('class');shot('success');row['checks']['success_feedback_dialog_closed']=True
     waiter.click();modal.wait_for();ok.click();modal.wait_for(state='hidden');page.wait_for_function("document.querySelector('[data-sg-toast]').textContent.includes('فراخوان لغو شد')");assert [x['body']['action'] for x in calls if x['path']=='/qa/waiter' and x['body']['action']!='status']==['create','create','cancel'];shot('cancel');row['checks']['cancel_feedback_exact_mutations']=True
     assert not errors,errors;assert not any(x['path']=='/qa/create' for x in calls);row['status']='PASS'
   except Exception as e:
    row['status']='FAIL';row['error']=str(e)[:2000]
    try:shot('failure')
    except Exception:pass
   row['calls']=calls;row['page_errors']=errors;receipt['cases'].append(row);flush();print(w,row['status'],row.get('error',''),flush=True);ctx.close()
  b.close()
 receipt['status']=('PASS_CURRENT_FEATURED_SCOPE' if featured else 'PASS_SCOPED_PUBLIC_WAITER') if len(receipt['cases'])==2 and all(r['status']=='PASS' for r in receipt['cases']) else 'BLOCKED_SCOPED_PUBLIC_WAITER'
 flush();return 0 if receipt['status'].startswith('PASS') else 1
if __name__=='__main__':sys.exit(main())
