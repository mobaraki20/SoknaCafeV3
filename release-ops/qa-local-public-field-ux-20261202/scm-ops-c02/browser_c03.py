"""Real HTTP browser checks on isolated fixture. No product writes or order submission."""
import json, os, pathlib, sys, traceback
from playwright.sync_api import sync_playwright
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
    enter();one=p.locator(f'[data-order-add="{one_id}"]');family=p.locator('.sc-order-card-wrap.is-family .sc-order-product').filter(has=p.locator(f'[data-order-add="{small}"]'));height=lambda l:l.bounding_box()['height'];before=[height(one),height(family)];p.screenshot(path=str(OUT/f'order-before-{w}.png'))
    one.click();p.locator(f'[data-order-add="{small}"]').click();p.locator(f'[data-order-add="{large}"]').click();p.locator(f'[data-order-add="{small}"]').click();one.click();counts({one_id:2,small:2,large:1});ck(all(a<=b+1 for a,b in zip([height(one),height(family)],before)),'stable card height');p.screenshot(path=str(OUT/f'order-selected-{w}.png'))
    if w<820:
        dec=p.locator(f'[data-order-decrease="{small},{medium},{large}"]');dec.click();counts({one_id:2,small:1,large:1});dec.click();counts({one_id:2,small:1});dec.click();counts({one_id:2});ck(dec.count()==0,'family decrement disappears');d=p.locator(f'[data-order-decrease="{one_id}"]');d.click();d.click();counts({});ck(d.count()==0,'single decrement disappears');one.click();p.locator(f'[data-order-add="{large}"]').click()
    expected=qty();enter();counts(expected);ck('is-selected' in one.get_attribute('class'),'restored selection');no_overflow(p);p.screenshot(path=str(OUT/f'order-restored-{w}.png'))
    if w<820:
        bundle=p.locator(f'[data-order-bundle="{Q["bundle"]}"]')
        bundle.click();p.get_by_role('button',name='QA C03 Choice A',exact=False).last.click()
        bundle.click();p.get_by_role('button',name='QA C03 Choice B',exact=False).last.click()
        def choices():
            return p.evaluate("""id=>{let k=Object.keys(localStorage).find(k=>k.startsWith('sokna:staff-order-draft:')&&k.endsWith(':'+id));return (k?JSON.parse(localStorage.getItem(k)).items:[]).filter(r=>r.bundle_choice_item_id>0).map(r=>r.bundle_choice_item_id)}""",table)
        ck(sorted(choices())==sorted(Q['choices']),'bundle two distinct choices in draft')
        dec=p.locator(f'[data-order-decrease="{Q["bundle"]}"]');dec.click();ck(choices()==[Q['choices'][0]],'bundle LIFO removes second choice');dec.click();ck(choices()==[],'bundle decreases to zero');ck(dec.count()==0,'bundle decrement disappears')
        p.screenshot(path=str(OUT/f'order-bundle-{w}.png'))
def guest(p,w):
    p.goto(PUBLIC+'/menu?menu='+Q['menu_key'])
    nav=p.locator('[data-sg-rail="category"]');nav.wait_for()
    p.locator('[data-sg-category-step="1"]').wait_for()
    ck(nav.evaluate("e=>getComputedStyle(e).direction")=='rtl','RTL category navigation') 
    ck(nav.evaluate("e=>e.scrollWidth>e.clientWidth+4"),'actual category overflow')
    n=p.locator('[data-sg-category-step="1"]');pr=p.locator('[data-sg-category-step="-1"]')
    n.click();p.wait_for_function("Math.abs(document.querySelector('[data-sg-rail=category]').scrollLeft)>20")
    ck(pr.get_attribute('aria-disabled')=='false','mouse next enables previous')
    n.press('End');p.wait_for_function("document.querySelector('[data-sg-category-step=\"1\"]').getAttribute('aria-disabled')==='true'")
    pr.press('Home');p.wait_for_function("Math.abs(document.querySelector('[data-sg-rail=category]').scrollLeft)<3")
    ck(pr.get_attribute('aria-disabled')=='true','keyboard home returns to start')
    n.press('ArrowLeft');p.wait_for_function("Math.abs(document.querySelector('[data-sg-rail=category]').scrollLeft)>20")
    no_overflow(p);p.screenshot(path=str(OUT/f'guest-rtl-{w}.png'))
def health(p,w):
    p.goto(PUBLIC+'/staff/health/');p.locator('[data-public-health]').wait_for()
    p.wait_for_function("!document.querySelector('[data-health-refresh]').disabled")
    ck(p.locator('[data-health-summary]').inner_text()!='در حال بررسی ارتباط…','actual health response rendered')
    for tab in ['health','relay','technical']:
        p.locator(f'[data-health-tab="{tab}"]').click()
        ck(p.locator(f'[data-health-panel="{tab}"]').is_visible(),'visible '+tab)
        ck(p.locator('[data-health-panel]:visible').count()==1,'one health panel')
        no_overflow(p);p.screenshot(path=str(OUT/f'health-{tab}-{w}.png'),full_page=True)
    ck(p.locator('[data-system-metric="version"]').inner_text()!='—','technical version readback')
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
