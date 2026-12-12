import json,os,sys,pathlib,urllib.parse
from playwright.sync_api import sync_playwright
W=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2])
assert os.getenv('RUNNER_ENVIRONMENT')=='github-hosted' and (W/'.disposable-gate').is_file()
F=json.loads((out/'public-fixture-actors.json').read_text());seed=json.loads((out/'report-seed.json').read_text());proj=json.loads((out/'public-signed-report.json').read_text())
P='http://127.0.0.1:18766';checks=[]
def ck(v,n):
 assert v,n
 checks.append(n);print('PASS',n,flush=True)
def login(b,user,width):
 c=b.new_context(service_workers='block',viewport={'width':width,'height':900})
 p=c.new_page();p.route('**/*',lambda r:r.continue_() if r.request.url.startswith((P+'/', 'https://127.0.0.1:18767/')) else r.abort())
 p.goto(P+'/staff/login')
 h=p.locator('[data-login-selection]');h.wait_for(state='attached')
 key='user:'+str(next(u['id'] for u in F if u['username']==user))
 if h.input_value()!=key:
  p.locator('.sc-login-flow-change').click();p.locator(f'[data-login-account][data-account-key="{key}"]').click();p.locator('.sc-login-stable-picker').wait_for(state='hidden')
 p.locator('input[name=password]').fill('synthetic-qa-admin-not-real')
 with p.expect_navigation():p.locator('form[data-login-form] button[type=submit]').click()
 ck('/login' not in p.url,'actual_public_login_'+user+'_'+str(width))
 return c,p
def report(c,params={}):
 return c.request.get(P+'/staff/reports-adapter?'+urllib.parse.urlencode(params))
def row_order(p):
 return [int(urllib.parse.parse_qs(urllib.parse.urlparse(x).query)['receipt_id'][0]) for x in p.locator('[data-purchase-price-rows] tr a').evaluate_all('(xs)=>xs.map(x=>x.href)')]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['SOKNA_CHROMIUM'],headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 anon=b.new_context();ck(report(anon).status==401,'anonymous_report_refused');anon.close()
 for width in [390,1440]:
  c,p=login(b,'c21-fixture-admin',width)
  r=report(c,{'from':proj['range']['from'],'to':proj['range']['to']})
  ck(r.ok,'authorized_exact_projected_range_'+str(width))
  data=r.json()['report'];actual=data['inventory']['purchase_price_changes']['rows']
  ck({int(v['id']) for v in actual}=={v['id'] for v in seed['rows']},'signed_rows_equal_sql_'+str(width))
  url=P+'/staff/reports/?'+urllib.parse.urlencode({'from':proj['range']['from'],'to':proj['range']['to'],'purchase_price_event':seed['rows'][1]['id']})+'#report-inventory'
  p.goto(url)
  p.locator('#report-tab-inventory').click()
  filt=p.locator('[data-purchase-price-filters]');filt.wait_for(state='visible')
  p.wait_for_function("document.querySelectorAll('[data-purchase-price-rows] tr a').length===3",timeout=60000)
  ck(p.locator('[data-purchase-price-rows] tr.sc-command-target').count()==1,'actual_purchase_target_'+str(width))
  for kind,idx in [('latest',[2,1,0]),('percent',[1,2,0]),('impact',[1,2,0])]:
   filt.locator('[name=sort]').select_option(kind)
   ck(row_order(p)==[seed['rows'][i]['receipt'] for i in idx],kind+'_order_'+str(width))
  filt.locator('[name=direction]').select_option('increase')
  ck(row_order(p)==[seed['rows'][1]['receipt']],'direction_filter_'+str(width))
  ck(all(urllib.parse.urlparse(x).path=='/staff/operations/' for x in p.locator('[data-purchase-price-rows] tr a').evaluate_all('(xs)=>xs.map(x=>x.href)')),'public_receipt_destination_'+str(width))
  c.close()
 c,p=login(b,'c22-report-reader',390)
 r=report(c);ck(r.ok,'restricted_general_report_available')
 data=r.json()['report'];ck('inventory' not in data and 'margin' not in data,'sensitive_inventory_and_margin_removed')
 def keys(v):
  if isinstance(v,dict):
   return set(v)|set().union(*(keys(x) for x in v.values()))
  if isinstance(v,list):return set().union(*(keys(x) for x in v))
  return set()
 ck(not keys(data)&{'purchase_price_changes','normalized_unit_cost','raw_total_cost','weighted_average_before','impact_vs_last'},'purchase_fields_absent_recursively')
 ck('C22 Synthetic Supplier' not in json.dumps(data),'supplier_absent')
 rr=report(c,{'action':'purchase_price_event_history','event_id':seed['rows'][1]['id']})
 ck(rr.status in (403,422),'unsupported_history_not_disclosed')
 c.close();b.close()
(out/'public-purchase-receipt.json').write_text(json.dumps({'status':'PASS_ACTUAL_PUBLIC_PAIRED_PURCHASE_REPORT','checks':checks,'lan':'unavailable_no_listener','source_commit':os.environ['GITHUB_SHA'],'production_authorized':False,'public_history':'unsupported_fail_closed','installable_package':False},indent=2))
