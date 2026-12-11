import csv,io,json,os,pathlib,sys
from playwright.sync_api import sync_playwright
W=pathlib.Path(sys.argv[1]);proof=pathlib.Path(os.environ['RUNNER_TEMP'])/'proof'
expect=json.loads((proof/'finance-db.log').read_text().strip().splitlines()[-1])
base='http://127.0.0.1:18765'
url=base+'/reports/department.php?from='+expect['day']+'&to='+expect['day']+'&sections%5B%5D=kitchen&sections%5B%5D=hot_bar'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('SOKNA_CHROMIUM') or None,headless=True)
 c=b.new_context(service_workers='block',viewport={'width':390,'height':844});p=c.new_page()
 p.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') else r.abort())
 p.goto(base+'/login.php')
 # Actual Local login selection; support the established simple form and stable picker.
 h=p.locator('[data-login-selection]')
 if h.count():
  h.wait_for(state='attached')
  opts=p.locator('[data-account-key]')
  if h.input_value()!='user:1':
   if p.locator('.sc-login-flow-change').count():p.locator('.sc-login-flow-change').click()
   p.locator('[data-account-key]').filter(has_text='qa-target').first.click()
 else:
  p.locator('input[name=username]').fill('qa-target')
 p.locator('input[name=password]').fill('synthetic-qa-admin-not-real')
 with p.expect_navigation():p.locator('form button[type=submit]').last.click()
 assert '/login' not in p.url
 p.goto(base+'/reports/');assert p.get_by_role('link',name='فروش به تفکیک بخش').count()==1
 p.goto(url);table=p.locator('[data-department-report]');table.wait_for()
 assert int(table.locator('[data-section=mixed] [data-field=net_sales]').get_attribute('data-value'))==expect['mixed_net']
 assert int(table.locator('[data-section=total] [data-field=net_sales]').get_attribute('data-value'))==expect['combined_net']
 p.screenshot(path=str(proof/'department-mobile.png'),full_page=True)
 response=c.request.get(url+'&export=csv');assert response.status==200 and 'text/csv' in response.headers['content-type']
 rows=list(csv.reader(io.StringIO(response.body().decode('utf-8-sig'))));assert int(rows[-1][-1])==expect['combined_net']
 assert sum('ترکیبی مرتبط' in x[0] for x in rows)==1
 print('PASS authenticated local report UI and CSV selected total')
 anon=b.new_context();r=anon.request.get(url+'&export=csv',max_redirects=0);assert r.status in (302,303,401,403);anon.close()
 print('PASS anonymous export refused')
 c.close();b.close()
