"""C69 actual HN5 + previously reviewed F07 overlay. No installer or field claims."""
import os,pathlib,zipfile,hashlib,subprocess,json,time,urllib.request,urllib.parse
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_ENVIRONMENT')=='github-hosted' and os.getenv('SOKNA_QA_DISPOSABLE')=='YES'
r=P(os.environ['RUNNER_TEMP']);here=P(__file__).resolve().parent
out=r/'c69-staff-proof';out.mkdir()
root=r/'c69-staff';web=root/'Web';web.mkdir(parents=True)
receipt={'status':'FAIL','checks':{},'production_authorized':False,'installer_created':False,'f06_daily_rules_tested':False}
def save(): (out/'receipt.json').write_text(json.dumps(receipt,indent=2))
def ck(v,n):
 receipt['checks'][n]=bool(v);save()
 if not v:raise RuntimeError(n)
archive=list((r/'hn5').rglob('LOCAL-231HN5-CLEAN-WEB-QA-NOT-INSTALL.zip'));ck(len(archive)==1,'exact_input_count')
raw=archive[0].read_bytes();delta=json.loads((here/'local-field-account-delta.json').read_text())
ck(H(raw)==delta['base_sha256']=='612c8de0a9f928b1e759019035090773bf33fa21c6c1668086889e32db644475','exact_HN5_sha')
with zipfile.ZipFile(archive[0]) as z:
 ck(z.testzip() is None and all('..' not in P(n).parts and not P(n).is_absolute() for n in z.namelist()),'input_crc')
 z.extractall(web)
for n,row in delta['files'].items():ck(H((web/n).read_bytes())==row['before'],'before_'+n)
p=subprocess.run(['php',str(here/'local-c69-account-fixture.php'),str(root)],capture_output=True,timeout=240)
if p.returncode:
 (out/'fixture-error.txt').write_text(p.stderr.decode(errors='replace')[-2500:]);raise RuntimeError('FIXTURE_FAILED')
facts=json.loads(p.stdout);receipt['facts']=facts;save()
proc=None
try:
 from playwright.sync_api import sync_playwright
 with (r/'c69-staff-http.log').open('wb') as log:
  proc=subprocess.Popen(['php','-S','127.0.0.1:18087','-t',str(web/'public')],stdout=log,stderr=log,cwd=web)
  for _ in range(60):
   try:
    with urllib.request.urlopen('http://127.0.0.1:18087/login.php',timeout=2) as res:
     if res.status==200:break
   except OSError:pass
   time.sleep(.25)
  else:raise RuntimeError('HTTP_NOT_READY')
  with sync_playwright() as pw:
   browser=pw.chromium.launch(channel='chrome',headless=True)
   ctx=browser.new_context(service_workers='block',locale='fa-IR',viewport={'width':1366,'height':920},accept_downloads=True)
   page=ctx.new_page();errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
   base='http://127.0.0.1:18087'
   page.goto(base+'/login.php')
   page.locator('input[name=password]').fill('C69-disposable-owner-password')
   page.locator('[data-login-form] button[type=submit]').click()
   page.wait_for_url(lambda u:'/login.php' not in u)
   def account(pid,expect_panel=False,fresh=False):
    target=base+'/staff-consumption/'+('?c70-fresh='+str(time.time_ns()) if fresh else '')
    response=page.goto(target,wait_until='domcontentloaded')
    html=response.text()
    facts_dom={'http_status':response.status,'path':urllib.parse.urlsplit(page.url).path,'response_panel':'data-account-consumption-rows' in html,'report_tab_in_response':'data-tab="reports"' in html,'dom_panel':page.locator('[data-account-consumption-rows]').count(),'dom_report_tab':page.locator('[data-tab=reports]').count(),'page_errors':list(errors),'cache_control':response.headers.get('cache-control',''),'etag_present':'etag' in response.headers}
    receipt.setdefault('page_admission',[]).append(facts_dom);save()
    ck(response.status==200 and facts_dom['path']=='/staff-consumption/','http_account_page_'+str(len(receipt['page_admission'])))
    if expect_panel:
     ck(facts_dom['response_panel'] and facts_dom['report_tab_in_response'],'patched_http_template_and_report_permission_'+str(len(receipt['page_admission'])))
     ck(facts_dom['dom_panel']==1,'patched_dom_panel_exists_'+str(len(receipt['page_admission'])))
    page.locator('[data-tab=accounts]').click()
    page.wait_for_function('(p)=>Array.from(document.querySelector("[data-account-personnel]").options).some(o=>o.value===String(p))',arg=pid)
    # Use visible combobox in product UI.
    if page.locator('[data-account-picker]').is_visible():
     name='C69 QA Person A' if pid==facts['person'] else 'C69 QA Person B'
     page.locator('[data-account-picker] [data-combobox-input]').fill(name)
     page.locator('[data-account-picker] [data-combobox-option][data-value="'+str(pid)+'"]').click()
    else:page.locator('[data-account-personnel]').select_option(str(pid))
    page.locator('[data-account-load]').click()
    page.wait_for_function('()=>!document.querySelector("[data-account-detail]").hidden && document.querySelector("[data-account-history]").children.length>0')
   account(facts['person'])
   ck(page.locator('[data-account-consumption-panel]').count()==0,'original_account_no_consumption_panel')
   page.screenshot(path=str(out/'before-hn5-account.png'),full_page=True)
   patch=r/'local-f07.patch';patch.write_text(delta['patch'],encoding='utf-8')
   subprocess.run(['git','apply','--check',str(patch)],cwd=web,check=True)
   subprocess.run(['git','apply',str(patch)],cwd=web,check=True)
   for n,row in delta['files'].items():ck(H((web/n).read_bytes())==row['after'],'after_'+n)
   subprocess.run(['php','-l',str(web/'public/staff-consumption/index.php')],check=True)
   subprocess.run(['node','--check',str(web/'public/assets/staff-consumption-workspace.js')],check=True)
   # Observe the original same-URL reload before restarting the HTTP server.
   response=page.goto(base+'/staff-consumption/',wait_until='domcontentloaded')
   receipt['same_url_after_patch']={'http_status':response.status,'response_panel':'data-account-consumption-rows' in response.text(),'dom_panel':page.locator('[data-account-consumption-rows]').count(),'report_tab':page.locator('[data-tab=reports]').count(),'page_errors':list(errors)}
   save()
   # Qualify the exact changed PHP/JS in a fresh server process and browser document,
   # on the very same posted database. Do not mask a missing element.
   storage=ctx.storage_state()
   ctx.close()
   proc.terminate();proc.wait(timeout=10)
   proc=subprocess.Popen(['php','-d','opcache.enable_cli=0','-S','127.0.0.1:18087','-t',str(web/'public')],stdout=log,stderr=log,cwd=web)
   for _ in range(60):
    try:
     with urllib.request.urlopen(base+'/login.php',timeout=2) as res:
      if res.status==200:break
    except OSError:pass
    time.sleep(.25)
   else:raise RuntimeError('RESTARTED_HTTP_NOT_READY')
   ctx=browser.new_context(service_workers='block',locale='fa-IR',viewport={'width':1366,'height':920},accept_downloads=True,storage_state=storage)
   page=ctx.new_page();page.on('pageerror',lambda e: errors.append(str(e)))
   account(facts['person'],expect_panel=True,fresh=True)
   page.wait_for_function('()=>document.querySelector("[data-account-consumption-rows]").children.length===3')
   rows=page.locator('[data-account-consumption-rows]').inner_text()
   ck(all(x['code'] in rows for x in facts['posted'] if x['personnel_id']==facts['person']),'actual_browser_all_three_consumptions')
   ck(all(x['code'] not in rows for x in facts['posted'] if x['personnel_id']==facts['other']),'actual_browser_person_isolation')
   ck(page.locator('[data-account-history] tr').count()==2,'ledger_unchanged_two_charges')
   page.screenshot(path=str(out/'after-f07-account.png'),full_page=True)
   with page.expect_download(timeout=10000) as ev:page.locator('[data-account-consumption-export]').click()
   csv=out/'account-consumption.csv';ev.value.save_as(str(csv));rawcsv=csv.read_text(encoding='utf-8-sig')
   ck(all(x['code'] in rawcsv for x in facts['posted'] if x['personnel_id']==facts['person']),'csv_same_consumption_codes')
   account(facts['other'],expect_panel=True,fresh=True)
   page.wait_for_function('()=>document.querySelector("[data-account-consumption-rows]").children.length===1')
   rows=page.locator('[data-account-consumption-rows]').inner_text()
   ck(all((x['code'] in rows)==(x['personnel_id']==facts['other']) for x in facts['posted']),'second_person_separate')
   page.set_viewport_size({'width':390,'height':844})
   page.screenshot(path=str(out/'after-f07-account-mobile.png'),full_page=True)
   ck(page.locator('[data-account-consumption-panel]').is_visible(),'mobile_consumption_panel_visible')
   ck(not errors,'no_browser_page_errors')
   browser.close()
 receipt['status']='PASS_F07_EXACT_HN5_OVERLAY_BROWSER_DB';save()
finally:
 if proc:proc.terminate();proc.wait(timeout=10)
