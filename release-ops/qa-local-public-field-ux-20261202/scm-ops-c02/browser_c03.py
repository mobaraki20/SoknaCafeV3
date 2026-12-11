"""Real HTTP browser checks on isolated fixture. No product writes or order submission."""
import json, os, pathlib, sys, traceback
from playwright.sync_api import sync_playwright, expect
import time
def eventually(fn,label,seconds=8):
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        if fn():return
        time.sleep(.05)
    raise AssertionError(label)
W=pathlib.Path(sys.argv[1]).resolve(); F=json.loads((W/'cp144-fixture.json').read_text()); Q=json.loads((W/'gap-catalog.json').read_text()) if (W/'gap-catalog.json').exists() else None
LOCAL='http://127.0.0.1:18765'; PUBLIC='http://127.0.0.1:18766/public'; OUT=W/'screenshots';OUT.mkdir(exist_ok=True)
results=[]
def ck(x,n):
    if not x:raise AssertionError(n)
    print('PASS',n,flush=True)
def auth(p,base):
    p.goto(base+('/login.php' if base==LOCAL else '/staff/login'))
    h=p.locator('[data-login-selection]');h.wait_for(state='attached');key='qa-target' if base==LOCAL else 'user:'+str(next(u['id'] for u in F['users'] if u['name']=='qa-target'))
    if h.input_value()!=key:
        p.locator('.sc-login-flow-change').click();p.locator(f'[data-login-account][data-account-key="{key}"]').click();p.locator('.sc-login-stable-picker').wait_for(state='hidden')
    p.locator('input[name=password]').fill('synthetic-qa-admin-not-real')
    with p.expect_navigation():p.locator('form[data-login-form] button[type=submit]').click()
    ck('/login' not in p.url,'authenticated test admin '+base)
def no_overflow(p):ck(p.evaluate('document.documentElement.scrollWidth<=innerWidth+2'),'no horizontal overflow')
def catalog(p,w):
    p.goto(LOCAL+'/catalog/');p.locator('[data-catalog-workspace]').wait_for();p.locator('[data-items] tr').first.wait_for();
    if Q:
        p.locator('[data-item-search]').fill('QA A21 Single');p.locator('[data-items] tr').filter(has_text='QA A21 Single').wait_for();ck('QA A21 Medium' not in p.locator('[data-items]').inner_text(),'actual filter excludes other item');p.locator('[data-clear-item-filters]').click();ck(p.locator('[data-item-search]').input_value()=='','filter clear')
    for tab in ['items','categories','menus','tags','archive']:
        p.locator(f'[data-tab="{tab}"]').click();panel=p.locator(f'[data-panel="{tab}"]');panel.wait_for();no_overflow(p)
        help=panel.locator('.sc-catalog-section-help');help.locator('summary').click();ck(help.locator('p').is_visible(),tab+' help visible');help.locator('summary').click();p.screenshot(path=str(OUT/f'catalog-{tab}-{w}.png'),full_page=True)
def order(p,w,base=PUBLIC):
    if Q is None:raise RuntimeError('BLOCKED: signed order fixture unavailable')
    ids=Q['ids'];one_id,small,medium,large=ids;table=Q['table']
    if base==PUBLIC:
        r=p.request.get(PUBLIC+'/api/staff/read?model=table_draft_context');j=r.json();ck(r.status==200 and j.get('stale') is False,'fresh authenticated real order read')
        ck(set(ids).issubset({int(a['id']) for a in j['payload']['catalog']}),'signed catalog members');ck(any(int(a['id'])==table for a in j['payload']['tables']),'signed free table')
    def enter():
        p.goto(base+('/staff/operator/' if base==PUBLIC else '/operator/'));p.locator('[data-global-order]:visible,[data-staff-order]:visible,[data-mobile-new-order]:visible').first.click();p.locator(f'[data-pick-table="{table}"]').click();p.wait_for_function("!document.querySelector('[data-order-workspace-host]')?.hasAttribute('aria-busy')");g=p.locator(f'[data-order-group="{Q["menu"]}"]');g.wait_for();g.click();p.locator(f'[data-order-add="{one_id}"]').wait_for()
    def qty():return {int(k):int(v) for k,v in p.evaluate("id=>{let k=Object.keys(localStorage).find(k=>k.startsWith('sokna:staff-order-draft:')&&k.endsWith(':'+id));return Object.fromEntries((k?JSON.parse(localStorage.getItem(k)).items:[]).map(r=>[r.id,r.quantity]))}",table).items()}
    def counts(expected):ck(qty()==expected,'draft quantities '+str(expected))
    enter()
    bundle=p.locator(f'[data-order-bundle="{Q["bundle"]}"]')
    def choices():
        return p.evaluate("""id=>{let k=Object.keys(localStorage).find(k=>k.startsWith('sokna:staff-order-draft:')&&k.endsWith(':'+id));return (k?JSON.parse(localStorage.getItem(k)).items:[]).filter(r=>r.bundle_choice_item_id>0).map(r=>Number(r.bundle_choice_item_id))}""",table)
    for label,idx in [('A',0),('B',1)]:
        bundle.click()
        p.get_by_role('button',name='QA C03 Choice '+label,exact=False).last.click()
        eventually(lambda: sorted(choices())==sorted(Q['choices'][:idx+1]),'bundle choice not persisted '+label)
    ck(sorted(choices())==sorted(Q['choices']),'bundle distinct choices persisted')
    enter()
    eventually(lambda:sorted(choices())==sorted(Q['choices']),'bundle restored after re-entry')
    dec=p.locator(f'[data-order-decrease="{Q["bundle"]}"]')
    dec.click();eventually(lambda:choices()==[Q['choices'][0]],'bundle LIFO removes second choice')
    dec.click();eventually(lambda:choices()==[],'bundle decreases to zero');expect(dec).to_have_count(0)
    print('PASS bundle choices, reload, LIFO and zero',flush=True)
    no_overflow(p);p.screenshot(path=str(OUT/f'order-bundle-{w}.png'))
def guest(p,w):
    p.goto(PUBLIC+'/menu?menu='+Q['menu_key'])
    nav=p.locator('[data-sg-rail="category"]');nav.wait_for()
    p.locator('[data-sg-category-step="1"]').wait_for()
    ck(nav.evaluate("e=>getComputedStyle(e).direction")=='rtl','RTL category navigation') 
    ck(nav.evaluate("e=>e.scrollWidth>e.clientWidth+4"),'actual category overflow')
    n=p.locator('[data-sg-category-step="1"]');pr=p.locator('[data-sg-category-step="-1"]')
    n.click();p.wait_for_function("Math.abs(document.querySelector('[data-sg-rail=category]').scrollLeft)>20")
    expect(pr).to_have_attribute('aria-disabled','false'); print('PASS mouse next enables previous',flush=True)
    n.press('End');p.wait_for_function("document.querySelector('[data-sg-category-step=\"1\"]').getAttribute('aria-disabled')==='true'")
    pr.press('Home');p.wait_for_function("Math.abs(document.querySelector('[data-sg-rail=category]').scrollLeft)<3")
    expect(pr).to_have_attribute('aria-disabled','true');print('PASS keyboard home returns to start',flush=True)
    n.press('ArrowLeft');p.wait_for_function("Math.abs(document.querySelector('[data-sg-rail=category]').scrollLeft)>20")
    no_overflow(p);p.screenshot(path=str(OUT/f'guest-rtl-{w}.png'))
def health(p,w):
    p.goto(PUBLIC+'/staff/health/');p.locator('[data-public-health]').wait_for()
    expect(p.locator('[data-health-refresh]')).to_be_enabled(timeout=15000)
    expect(p.locator('[data-health-summary]')).not_to_have_text('در حال بررسی ارتباط…');ck(not p.locator('[data-health-load-error]').is_visible(),'actual health response loaded without error')
    for tab in ['health','relay','technical']:
        p.locator(f'[data-health-tab="{tab}"]').click()
        ck(p.locator(f'[data-health-panel="{tab}"]').is_visible(),'visible '+tab)
        ck(p.locator('[data-health-panel]:visible').count()==1,'one health panel')
        no_overflow(p);p.screenshot(path=str(OUT/f'health-{tab}-{w}.png'),full_page=True)
    expect(p.locator('[data-health-refresh]')).to_be_enabled(timeout=15000);expect(p.locator('[data-system-metric="version"]')).not_to_have_text('—');ck(not p.locator('[data-health-load-error]').is_visible(),'technical readback succeeded')
mode=sys.argv[2];groups=[('local-order',LOCAL,lambda p,w:order(p,w,LOCAL),390)] if mode=='local' else [('public-order',PUBLIC,order,390),('public-guest',None,guest,1280),('public-health',PUBLIC,health,390),('public-health',PUBLIC,health,1280)]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('SOKNA_CHROMIUM') or None,headless=True)
    for name,base,fn,w in groups:
        ctx=b.new_context(viewport={'width':w,'height':900},locale='fa-IR',service_workers='block',reduced_motion='reduce');p=ctx.new_page();p.set_default_timeout(16000)
        from urllib.parse import urlparse
        p.route('**/*',lambda route:route.continue_() if urlparse(route.request.url).hostname=='127.0.0.1' else route.abort())
        try:
            if base:auth(p,base)
            fn(p,w);status='PASS';error=''
        except Exception as e:
            status='FAIL';error=str(e);print(name,w,status,error,flush=True)
            try:p.screenshot(path=str(OUT/f'{name}-failure-{w}.png'),full_page=True)
            except Exception:pass
        finally:ctx.close()
        results.append({'group':name,'width':w,'status':status,'error':error})
    b.close()
(W/'browser-gap-results.json').write_text(json.dumps(results,indent=2));sys.exit(0 if all(x['status']=='PASS' for x in results) else 1)
