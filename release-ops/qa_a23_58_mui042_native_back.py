"""MUI-042 original native browser Back criterion; exact frozen source and read-only synthetic transport."""
import sys,pathlib,zipfile,hashlib,json,os,mimetypes,subprocess,re
from urllib.parse import urlparse,parse_qs
from playwright.sync_api import sync_playwright
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
SOURCE='ff5a6d9607a3e729f0cdb923efd9478fe28f9e4c52272cad15774260fc22a7ef'
FIXTURE=r"""
window.qaCalls=[];
const tables=[1,2].map(id=>({id,table_number:id,table_name:'میز آزمایشی '+id,name:'میز آزمایشی '+id,session_id:90+id,session_status:'open',occupancy_kind:'open',pending_order_count:0,has_draft:false,confirmed_total:id*100000,total_amount:id*100000}));
function acc(id){return {table:tables[id-1],lines:[{id:id,item_id:id,item_name:'قلم میز '+id,name:'قلم میز '+id,quantity:1,unit_price:id*100000,total_amount:id*100000}],order_rounds:[],pending_orders:[]}}
function fin(id){return {session:{id:90+id,table_name:'میز آزمایشی '+id},signature:'synthetic-'+id,remaining_subtotal:id*100000,remaining_discount:0,remaining_tax:0,remaining_total:id*100000,paid_total:0,items:[{id,item_name:'قلم میز '+id,unit_price:id*100000,remaining_quantity:1}],receipt_count:0}}
window.SoknaHallTransport={canMutate:()=>true,request:async(url,opt={})=>{const u=new URL(url,location.href),a=u.searchParams.get('action');qaCalls.push([a,u.pathname,opt.method||'GET']);if((opt.method||'GET')!=='GET')throw Error('write forbidden');if(a==='snapshot')return {tables,final_amount_rial:false,default_tender:'cash',remote_stale:false};if(a==='account'&&u.searchParams.has('table_id'))return acc(+u.searchParams.get('table_id'));if(a==='account'&&u.searchParams.has('session_id'))return {account:fin(+u.searchParams.get('session_id')-90)};throw Error('unexpected fixture read')},mutate:async()=>{qaCalls.push(['WRITE']);throw Error('forbidden')},financeMutate:async()=>{qaCalls.push(['WRITE']);throw Error('forbidden')}};
"""
def main():
 src,out,c=P(sys.argv[1]),P(sys.argv[2]),sys.argv[3]
 assert os.environ.get('GITHUB_ACTIONS')=='true' and H(src.read_bytes())==SOURCE and c in ('local','public')
 out.mkdir(parents=True,exist_ok=False)
 pre='public/' if c=='local' else ''
 with zipfile.ZipFile(src) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  tree={n.split('/',2)[2]:z.read(n) for n in z.namelist() if n.startswith(f'source/{c}/')}
 assert len(tree)==(627 if c=='local' else 259)
 # Isolated candidate: exact two-line replacement in the served asset, no source or package mutation.
 target=pre+'assets/staff-app/hall-workspace.js'
 pins={'local':('a0bb27c8218b66164679a22023b494428c9436ae7b40a42b44654a5f26cd5e45','4114a1658a9c8d2ac1de4fb02892b2f428d15c0e124c59424086b895dac40f36'),'public':('318d4c2874980d871766cb5d9199bd021b761db15d39ca14ff085217d0bdb330','eec47dc3e8dd85a80b1c49fc228d1a41473ddecbae2219ceedcfa56872095287')}
 before,after=pins[c]
 assert H(tree[target])==before
 orig="      const stillOpen=Boolean(root.querySelector('[data-settlement-mount] .sui-settlement-overlay'));\n      markMobileStep('account',{replace:!stillOpen});"
 fixed="      // Native Back consumed the account entry while closing settlement.\n      // Restore that entry so the next Back returns to the Hall, not the previous page.\n      markMobileStep('account');"
 text=tree[target].decode();assert text.count(orig)==1
 tree[target]=text.replace(orig,fixed).encode();assert H(tree[target])==after
 root=out.parent/'exact-source'
 for n,v in tree.items():
  assert n and not P(n).is_absolute() and '..' not in P(n).parts and '\\' not in n
  p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
 html=subprocess.check_output(['php',str(P(__file__).with_name('qa_a23_56_staff_shell_fixture.php')),str(root),c],timeout=15,stderr=subprocess.STDOUT).decode()
 html=re.sub(r'<script\b[^>]*>[\s\S]*?</script\s*>','',html,flags=re.I)
 js=['locale.js','ui-dialogs.js','order-line-ui.js','settlement-tender.js','settlement-display-currency.js','hall-settlement-v32.js','staff-app/hall-workspace.js']
 html=html.replace('</body>','<script>'+FIXTURE+'</script>'+''.join('<script src="/assets/'+n+'"></script>' for n in js)+'</body>')
 assert 'qaCalls' in html
 results=[];assets={}
 receipt={'status':'INCOMPLETE','component':c,'source_sha256':SOURCE,'cases':results,'asset_hashes':assets,'candidate_asset':target,'baseline_asset_sha256':before,'candidate_asset_sha256':after,'scope':'isolated exact one-location Hall JS correction; actual PHP shell and active assets; real Chromium history and storage; synthetic read-only account; no field or financial write','production_authorized':False}
 def flush():(out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
 with sync_playwright() as pw:
  b=pw.chromium.launch(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
  for w in (320,390,430):
   ctx=b.new_context(viewport={'width':w,'height':800},locale='fa-IR',has_touch=True,is_mobile=True)
   page=ctx.new_page();page.set_default_timeout(4500);errors=[]
   page.on('pageerror',lambda e:errors.append(str(e)))
   def route(r):
    u=urlparse(r.request.url)
    if u.hostname!='qa.invalid':return r.abort()
    if u.path=='/start':return r.fulfill(body='<a href="/fixture">Open synthetic Hall</a>',content_type='text/html')
    if u.path=='/fixture':return r.fulfill(body=html,content_type='text/html; charset=utf-8')
    k=u.path.lstrip('/')
    if k=='scds.php':k='assets/scds/'+parse_qs(u.query).get('file',[''])[0]
    for n in (pre+k,k):
     if n in tree and k.startswith('assets/'):
      assets[n]=H(tree[n]);return r.fulfill(body=tree[n],content_type=mimetypes.guess_type(k)[0] or 'application/octet-stream')
    return r.fulfill(status=404,body='')
   page.route('**/*',route);row={'width':w,'status':'FAIL','checks':{}}
   try:
    page.goto('http://qa.invalid/start');page.get_by_role('link').click()
    page.wait_for_function("typeof window.SoknaSharedHall?.refresh==='function'")
    page.evaluate('()=>SoknaSharedHall.refresh()')
    page.locator('[data-table-id="1"]').first.click();settle=page.locator('[data-account-settle]');settle.wait_for()
    settle.click();dialog=page.locator('.sui-settlement-dialog');dialog.wait_for()
    assert page.locator('[data-hall-view]').evaluate("e=>e.hasAttribute('inert')")
    page.locator('[data-settle-view="itemized"]').click();page.locator('[data-settle-plus="1"]').click(trial=True)
    page.locator('[data-settle-entry]').click()
    assert page.locator('[data-settle-view="direct"]').is_visible()
    row['checks']['overlay_actionable_and_inert']=True
    row['history_before']=page.evaluate('()=>({length:history.length,state:history.state,url:location.href})')
    page.go_back(wait_until='domcontentloaded',timeout=5000)
    page.wait_for_function("!document.querySelector('.sui-settlement-dialog')&&document.querySelector('[data-operator-workspace]')?.classList.contains('is-mobile-account-open')")
    settle.click(trial=True)
    row['checks']['first_native_back_retains_account']=True
    row['history_after_first']=page.evaluate('()=>({length:history.length,state:history.state,url:location.href})')
    page.go_back(wait_until='domcontentloaded',timeout=5000)
    row['url_after_second']=page.url
    assert urlparse(page.url).path=='/fixture','second native Back left Hall route'
    page.wait_for_function("document.querySelector('[data-operator-workspace]')&&!document.querySelector('[data-operator-workspace]').classList.contains('is-mobile-account-open')")
    assert page.evaluate("qaCalls.every(x=>x[0]!=='WRITE'&&x[2]==='GET')") and not errors
    row['checks']['second_native_back_returns_hall']=True
    page.go_back(wait_until='domcontentloaded',timeout=5000)
    assert urlparse(page.url).path=='/start','third Back did not return to prior page'
    row['checks']['third_native_back_returns_previous_page']=True;row['status']='PASS'
   except Exception as e:row['error']=str(e)[:2000];row['page_errors']=errors;row['last_url']=page.url
   p=out/f'{c}-{w}.png'
   try:page.screenshot(path=str(p));row['screenshot_sha256']=H(p.read_bytes())
   except Exception as e:row['screenshot_error']=str(e)[:400]
   results.append(row);flush();print(c,w,row['status'],row.get('error',''),flush=True);ctx.close()
  b.close()
 receipt['status']='PASS_MUI042_NATIVE_BACK' if len(results)==3 and all(x['status']=='PASS' for x in results) else 'BLOCKED_MUI042_NATIVE_BACK';flush();return 0 if receipt['status'].startswith('PASS') else 1
if __name__=='__main__':sys.exit(main())
