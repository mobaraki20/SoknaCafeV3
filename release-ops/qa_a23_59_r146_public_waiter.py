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
 assert os.environ.get('GITHUB_ACTIONS')=='true'
 assert H(src.read_bytes())==SOURCE and H(clean.read_bytes())==CLEAN
 out.mkdir(parents=True,exist_ok=False)
 with zipfile.ZipFile(src) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  files={n.split('/',2)[2]:z.read(n) for n in z.namelist() if n.startswith('source/public/')}
 assert len(files)==259
 root=out.parent/'exact-public'
 for n,v in files.items():
  assert n and not P(n).is_absolute() and '..' not in P(n).parts and chr(92) not in n
  p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
 html=subprocess.check_output(['php',str(P(__file__).with_name('qa_a23_59_r146_waiter_fixture.php')),str(root),'public'],timeout=20)
 from bs4 import BeautifulSoup
 soup=BeautifulSoup(html,'html.parser')
 paths={urlparse(t.get('src') or t.get('href')).path for t in soup.select('script[src],link[rel=stylesheet]')}
 renderer='src/Guest/GuestPageRenderer.php'
 with zipfile.ZipFile(clean) as z:
  pins={n:H(files[n]) for n in [renderer]+sorted(p.lstrip('/') for p in paths)}
  for n,h in pins.items():assert H(z.read(n))==h,n
 receipt={'status':'INCOMPLETE','source_sha256':SOURCE,'clean_sha256':CLEAN,'asset_hashes':pins,'cases':[],'scope':'actual Public renderer and browser assets; synthetic waiter API, real browser origin storage; no backend or field acceptance','production_authorized':False}
 def flush():(out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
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
    if p in paths:return rt.fulfill(body=files[p.lstrip('/')],content_type=mimetypes.guess_type(p)[0] or 'application/octet-stream')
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
    p=out/f'public-{w}-{label}.png';page.screenshot(path=str(p));row['screenshots'].append({'file':p.name,'sha256':H(p.read_bytes())})
   try:
    page.goto('http://qa.invalid/fixture',wait_until='domcontentloaded')
    assert page.evaluate("()=>{localStorage.setItem('qa_origin','ok');return localStorage.getItem('qa_origin')==='ok'}")
    waiter=page.locator('[data-sg-waiter]');modal=page.locator('[data-sg-waiter-confirm-modal]');ok=modal.locator('[data-sg-waiter-confirm]');no=modal.locator('[data-sg-close-layer]');toast=page.locator('[data-sg-toast]')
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
 receipt['status']='PASS_SCOPED_PUBLIC_WAITER' if len(receipt['cases'])==2 and all(r['status']=='PASS' for r in receipt['cases']) else 'BLOCKED_SCOPED_PUBLIC_WAITER'
 flush();return 0 if receipt['status'].startswith('PASS') else 1
if __name__=='__main__':sys.exit(main())
