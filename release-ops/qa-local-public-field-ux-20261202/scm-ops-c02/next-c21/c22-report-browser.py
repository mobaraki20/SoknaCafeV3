import os,sys,pathlib,json,subprocess,time,socket
from playwright.sync_api import sync_playwright
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);seed=json.loads((out/'report-seed.json').read_text())
assert os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and root.name=='HK'
with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
origin=f'http://127.0.0.1:{port}';logs=out/'report-http.log'
with logs.open('w') as f:
 p=subprocess.Popen(['php','-S',f'127.0.0.1:{port}','-t',str(root/'public')],stdout=f,stderr=f)
 try:
  time.sleep(2);assert p.poll() is None
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path=os.environ['SOKNA_CHROMIUM'],args=['--no-sandbox','--disable-dev-shm-usage'])
   checks=[]
   def login(page,user):
    page.goto(origin+'/login.php')
    account=page.locator(f'[data-login-account][data-username="{user}"]')
    if account.count():
     page.locator('.sc-login-flow-change').click()
     account.click()
    else:page.locator('input[name=username]').fill(user)
    page.locator('input[name=password]').fill('synthetic-qa-admin-not-real')
    page.locator('[data-login-form] button[type=submit]').click()
    page.wait_for_url(lambda url:'/login.php' not in url,timeout=30000)
   def api(ctx,event):
    return ctx.request.get(origin+'/reports/api.php?action=purchase_price_event_history&event_id='+str(event))
   anon=browser.new_context()
   assert api(anon,seed['rows'][0]['id']).status==401
   anon.close();checks.append('anonymous_history_refused')
   for width in [390,1440]:
    ctx=browser.new_context(viewport={'width':width,'height':900})
    page=ctx.new_page();login(page,'c21-fixture-admin')
    page.goto(origin+'/reports/?from='+seed['day']+'&to='+seed['day']+'&purchase_price_event='+str(seed['rows'][1]['id'])+'#report-inventory')
    form=page.locator('[data-report-form]')
    # The actual Jalali widget hides the ISO input; the date comes from the
    # supported query range, so do not interact with its hidden source.
    assert form.locator('[name=from]').input_value()==seed['day']
    assert form.locator('[name=to]').input_value()==seed['day']
    form.locator('button[type=submit]').click()
    rows=page.locator('[data-purchase-price-rows] tr')
    page.wait_for_function("document.querySelectorAll('[data-purchase-price-rows] tr a').length===3",timeout=60000)
    assert rows.count()==3
    assert page.locator('[data-purchase-price-rows] tr.sc-command-target').count()==1
    def order():
     return [int(x.split('receipt_id=')[1].split('#')[0]) for x in page.locator('[data-purchase-price-rows] tr a').evaluate_all('(xs)=>xs.map(x=>x.href)')]
    page.locator('#report-tab-inventory').click()
    filt=page.locator('[data-purchase-price-filters]')
    filt.wait_for(state='visible',timeout=15000)
    for kind,idx in [('latest',[2,1,0]),('percent',[1,2,0]),('impact',[1,2,0])]:
     filt.locator('[name=sort]').select_option(kind)
     assert order()==[seed['rows'][i]['receipt'] for i in idx],(kind,order())
    filt.locator('[name=direction]').select_option('increase')
    assert order()==[seed['rows'][1]['receipt']]
    assert api(ctx,seed['rows'][1]['id']).status==200
    checks.append('actual_page_sql_sort_filter_history_'+str(width))
    ctx.close()
   ctx=browser.new_context();page=ctx.new_page();login(page,'c22-report-reader')
   assert api(ctx,seed['rows'][1]['id']).status==403
   data=ctx.request.get(origin+'/reports/api.php?from='+seed['day']+'&to='+seed['day']).json()
   assert data.get('success') and 'C22 Synthetic Supplier' not in json.dumps(data)
   checks.append('restricted_reader_history_and_cost_redaction')
   ctx.close();browser.close()
  (out/'report-live-receipt.json').write_text(json.dumps({'status':'PASS_LOCAL_ACTUAL_AUTHENTICATED_PURCHASE_REPORT','checks':checks,'sql_seed_rows':3,'public_fallback':'NOT_RUN','production_authorized':False},indent=2))
 finally:
  p.terminate();p.wait(timeout=10)
