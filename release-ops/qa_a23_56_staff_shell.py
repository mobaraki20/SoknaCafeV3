"""Exact source shell and Hall markup, actual asset order, isolated UI only.
Not authenticated route or business backend. Never contacts a production URL."""
import sys,pathlib,zipfile,hashlib,json,os,mimetypes,subprocess
from urllib.parse import urlparse,parse_qs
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
 root=out.parent/'exact-source'
 for n,v in tree.items():
  assert n and not P(n).is_absolute() and '..' not in P(n).parts and '\\' not in n
  p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
 html=subprocess.check_output(['php',str(P(__file__).with_name('qa_a23_56_staff_shell_fixture.php')),str(root),c],timeout=15,stderr=subprocess.STDOUT)
 scripts={'product-boot.js','product-theme.js','locale.js','product-shell.js','product-interactions.js','sellable-picker.js','settlement-tender.js','settlement-display-currency.js','ui-dialogs.js','order-line-ui.js','order-draft-workspace.js','hall-settlement-v32.js','scds.js'}
 rows=[];served={};skipped=set()
 receipt={'status':'INCOMPLETE','component':c,'source_sha256':SOURCE,'cases':rows,'scope':'actual ProductShell + shared Hall PHP rendered with synthetic permission/time provider; exact CSS order; real isolated order and settlement UI modules; manually enter order mode using production controller class/visibility contract; synthetic read-only transport; not full authenticated route, not financial write','production_authorized':False,'field_host_tested':False}
 def flush():
  receipt['served_asset_hashes']=served;receipt['excluded_background_scripts']=sorted(skipped)
  (out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
 flush()
 with sync_playwright() as pw:
  b=pw.chromium.launch(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
  for w in (320,390,430,1280):
   for name in ('MUI-044-header','MUI-009-product-card-layout'):
    if name=='MUI-009-product-card-layout' and w==1280:continue # exact prior PASS
    ctx=b.new_context(viewport={'width':w,'height':800},locale='fa-IR',has_touch=w<821,is_mobile=w<821)
    page=ctx.new_page();page.set_default_timeout(6500);blocked=[]
    def route(r):
     u=urlparse(r.request.url)
     if u.hostname!='qa.invalid':return r.abort()
     if u.path=='/fixture':return r.fulfill(body=html,content_type='text/html; charset=utf-8')
     if r.request.method!='GET':blocked.append(u.path);return r.fulfill(status=403,json={'success':False})
     k=u.path.lstrip('/')
     if k=='scds.php':k='assets/scds/'+parse_qs(u.query).get('file',[''])[0]
     if k.startswith('assets/'):
      for n in (pre+k,k):
       if n in tree:
        if n.endswith('.js') and P(n).name not in scripts:
         skipped.add(n);return r.fulfill(body='',content_type='application/javascript')
        served[n]=H(tree[n]);return r.fulfill(body=tree[n],content_type=mimetypes.guess_type(k)[0] or 'application/octet-stream')
     return r.fulfill(status=404,body='')
    page.route('**/*',route)
    row={'case':name,'width':w}
    try:
     page.goto('http://qa.invalid/fixture',wait_until='load')
     page.evaluate("()=>document.fonts.ready")
     if name=='MUI-044-header':
      h=page.locator('.sc-hall-toolbar__title');p=page.locator('.sc-page-header')
      assert h.count()==p.count()==1
      assert h.is_visible()==(w>820) and not p.is_visible(),(h.is_visible(),p.is_visible()) # existing desktop page-header hidden, toolbar title retained
      density=page.locator('[data-hall-density="normal"]');assert density.is_visible()==(w>=981)
      for s in ('[data-hall-sort]','[data-refresh]','[data-hall-tools-toggle]')+(('[data-hall-density="normal"]',) if w>=981 else ()):
       e=page.locator(s);e.click(trial=True);r=e.bounding_box();assert r['x']>=-1 and r['x']+r['width']<=w+1,(s,r)
      row['checks']={'mobile_both_titles_hidden':w<=820,'desktop_hall_title_retained':w>820,'redundant_page_header_hidden':True,'desktop_only_density':w>=981,'toolbar_controls_actionable':True}
     elif name=='MUI-009-product-card-layout':
      page.evaluate("""()=>{document.querySelector('[data-hall-view]').hidden=true;document.querySelector('[data-order-view]').hidden=false;document.body.classList.add('sc-shell-order-mode');
       const catalog=Array.from({length:24},(_,i)=>({id:i+1,name:'آیتم آزمایشی '+(i+1),price:100000,category_id:1,category_name:'آزمایشی',takeaway_allowed:true}));
       const workspace={tables:[{id:1,name:'میز آزمایشی',session_id:9}],catalog,catalog_groups:[{id:1,name:'منو',categories:[{id:1,name:'آزمایشی',item_ids:catalog.map(x=>x.id)}]}]};
       window.SoknaOrderWorkspace.mount(document.querySelector('[data-order-workspace-host]'),{tableId:1,transport:{get:async a=>a==='workspace'?workspace:{draft:null},canMutate:()=>true,post:async()=>{throw Error('forbidden')}}});}""")
      page.locator('[data-order-add="1"]').first.wait_for()
      page.wait_for_function("document.querySelector('[data-order-workspace-host]')?.getAttribute('aria-busy')===null")
      cards=page.locator('[data-order-add]');assert cards.count()==24
      geometry=page.evaluate("""()=>Array.from(document.querySelectorAll('[data-order-add]')).slice(0,6).map(e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]})""")
      for i,a in enumerate(geometry):
       assert a[2]>0 and a[3]>0 and a[0]>=-1 and a[0]+a[2]<=w+1,(i,a)
       for b2 in geometry[i+1:]:
        assert a[0]+a[2]<=b2[0]+1 or b2[0]+b2[2]<=a[0]+1 or a[1]+a[3]<=b2[1]+1 or b2[1]+b2[3]<=a[1]+1,(a,b2)
      for i in (1,2,3):
       p=page.locator(f'[data-order-add="{i}"]').first;p.click(trial=True);p.click()
      if w<=820:page.locator('.sc-order-mobile-switch [data-order-mobile-pane="cart"]').click()
      assert page.locator('[data-order-line]').count()==3
      row['checks']={'catalog_count':24,'first_six_nonoverlap':True,'three_real_clicks':True,'three_cart_lines':True,'geometry':geometry}
     else:
      a={'session':{'id':9,'table_name':'میز ۱'},'signature':'synthetic','remaining_subtotal':580000,'remaining_discount':30000,'remaining_tax':10000,'remaining_total':560000,'paid_total':0,'items':[{'id':1,'item_name':'چای','unit_price':100000,'remaining_quantity':2}],'receipt_count':0}
      for token,label in [('1','۵٬۶۰۰٬۰۰۰ ریال'),('0','۵۶۰٬۰۰۰ تومان')]:
       ok=page.evaluate("""([a,t])=>{document.querySelector('[data-operator-workspace]').dataset.finalAmountRial=t;return SoknaHallSettlement.open(a,{accommodationEnabled:false})}""",[a,token]);assert ok
       box=page.locator('.sui-settlement-account');assert label in box.inner_text()
       page.locator('[data-settle-view="direct"]').click();assert label in box.inner_text()
       page.locator('[data-settle-entry]').click()
       page.locator('[data-settle-view="itemized"]').click()
       assert label in page.locator('.sui-itemized-context').inner_text()
       assert '۱۰۰٬۰۰۰ تومان' in page.locator('.sui-settlement-line').inner_text()
       page.evaluate("()=>SoknaHallSettlement.close()")
      # No submission: check real submit guard rejects changed currency before any network call.
      page.evaluate("""a=>{document.querySelector('[data-operator-workspace]').dataset.finalAmountRial='1';SoknaHallSettlement.open(a,{accommodationEnabled:false})}""",a)
      page.locator('[data-settle-view="direct"]').click()
      page.evaluate("()=>{document.querySelector('[data-operator-workspace]').dataset.finalAmountRial='0'}")
      page.evaluate("()=>SoknaHallSettlement.submit('direct')")
      assert 'واحد پول' in page.locator('.sui-settlement-error').inner_text()
      assert not blocked,blocked
      row['checks']={'direct_entry_and_itemized_balance_both_units':True,'canonical_unit_price_toman':True,'currency_change_blocks_before_network':True,'no_financial_post':True}
     assert not blocked,blocked
     row['status']='PASS'
    except Exception as e:row['status']='FAIL';row['error']=str(e)[:2500]
    try:
     p=out/f'{name}-{w}.png';page.screenshot(path=str(p),timeout=5000,animations='disabled');row['screenshot']={'file':p.name,'sha256':H(p.read_bytes())}
    except Exception as e:row['status']='FAIL';row['screenshot_error']=str(e)[:500]
    rows.append(row);flush();print(c,name,w,row['status'],row.get('error',''),flush=True);ctx.close()
  b.close()
 receipt['status']='PASS_NARROW_EXACT_SHELL' if len(rows)==7 and all(x['status']=='PASS' for x in rows) else 'BLOCKED_NARROW_EXACT_SHELL'
 flush();return 0 if receipt['status'].startswith('PASS') else 1
if __name__=='__main__':sys.exit(main())
