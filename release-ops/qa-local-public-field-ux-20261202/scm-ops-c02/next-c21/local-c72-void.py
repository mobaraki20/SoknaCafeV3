import os,json,pathlib,zipfile,hashlib,subprocess,time,urllib.request
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
r=P(os.environ['RUNNER_TEMP']);here=P(__file__).resolve().parent
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
z=list((r/'exact-hn5').rglob('LOCAL-231HN5-CLEAN-WEB-QA-NOT-INSTALL.zip'));assert len(z)==1
raw=z[0].read_bytes();assert H(raw)=='612c8de0a9f928b1e759019035090773bf33fa21c6c1668086889e32db644475'
root=r/'c70-f06-root';web=root/'Web';web.mkdir(parents=True)
with zipfile.ZipFile(z[0]) as q:
 assert q.testzip() is None and all('..' not in P(n).parts and not P(n).is_absolute() for n in q.namelist());q.extractall(web)
f06=json.loads((here/'local-c70-f06-delta.json').read_text());f07=json.loads((here/'local-field-account-delta.json').read_text())
for delta in (f06,f07):
 assert delta['base_sha256']==H(raw)
 for n,h in delta['files'].items():assert (H((web/n).read_bytes()) if (web/n).is_file() else None)==h['before'],n
for name,delta in [('f06',f06),('f07',f07)]:
 patch=r/(name+'.patch');patch.write_text(delta['patch'])
 subprocess.run(['git','apply','--check',str(patch)],cwd=web,check=True)
 subprocess.run(['git','apply',str(patch)],cwd=web,check=True)
 if name=='f06':
  for n,h in delta['files'].items():assert H((web/n).read_bytes())==h['after'],n
assert b'data-account-consumption-rows' in (web/'public/staff-consumption/index.php').read_bytes()
assert b'daily_quantity_limit' in (web/'public/staff-consumption/index.php').read_bytes()
for n in set(f06['files'])|set(f07['files']):
 if n.endswith('.php'):subprocess.run(['php','-l',str(web/n)],check=True)
 if n.endswith('.js'):subprocess.run(['node','--check',str(web/n)],check=True)
# Product layout correction: give the financial ledger a full row, and keep
# pager and table together inside one semantic card.
index=web/'public/staff-consumption/index.php';css=web/'public/assets/product-ui.css'
src=index.read_text();old='<div class="sc-actions" data-account-pager aria-live="polite"></div><main class="sc-table-wrap">'
assert src.count(old)==1
src=src.replace(old,'<section class="sc-staff-account-ledger sc-data-panel"><div class="sc-section-head"><h3>گردش مالی</h3></div><div class="sc-actions" data-account-pager aria-live="polite"></div><div class="sc-table-wrap">')
old='data-account-history></tbody></table></main>'
assert src.count(old)==1
src=src.replace(old,'data-account-history></tbody></table></div></section>');index.write_text(src)
style=css.read_text()
old='body[data-page="staff-consumption"] .sc-staff-account-layout{display:grid;grid-template-columns:minmax(0,1fr) minmax(18rem,22rem);gap:12px;align-items:start;min-inline-size:0}'
assert style.count(old)==1
style=style.replace(old,'body[data-page="staff-consumption"] .sc-staff-account-layout{display:grid;grid-template-columns:minmax(0,1fr);gap:12px;align-items:start;min-inline-size:0}')
old='body[data-page="staff-consumption"] .sc-staff-account-actions{display:grid;gap:8px;position:sticky;inset-block-start:84px;align-content:start}'
assert style.count(old)==1
style=style.replace(old,'body[data-page="staff-consumption"] .sc-staff-account-actions{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;position:relative;align-content:start;min-inline-size:0}')
style+='\n/* C71 financial ledger is a full-width panel; contain only table overflow. */\nbody[data-page="staff-consumption"] .sc-staff-account-ledger,body[data-page="staff-consumption"] [data-account-consumption-panel]{min-inline-size:0;max-inline-size:100%}\nbody[data-page="staff-consumption"] .sc-staff-account-ledger .sc-table-wrap,body[data-page="staff-consumption"] [data-account-consumption-panel] .sc-table-wrap{min-inline-size:0;max-inline-size:100%;overflow-x:auto;overscroll-behavior-inline:contain}\n@media(max-width:620px){body[data-page="staff-consumption"] .sc-staff-account-actions{grid-template-columns:minmax(0,1fr)}}\n'
css.write_text(style)

delta=json.loads((here/'local-c72-cancel-delta.json').read_text())
for n,h in delta['files'].items():assert H((web/n).read_bytes())==h['before'],n
p=r/'c72-void.patch';p.write_text(delta['patch'])
subprocess.run(['git','apply','--check',str(p)],cwd=web,check=True)
subprocess.run(['git','apply',str(p)],cwd=web,check=True)
for n,h in delta['files'].items():
 assert H((web/n).read_bytes())==h['after'],n
 subprocess.run(['php','-l',str(web/n)],check=True)
js=web/'public/assets/staff-consumption-workspace.js'
assert H(js.read_bytes())=='6dd9efb549ead383a60600808883cb1830cc45ba164ad5bb2ceb78f234d95b46'
src=js.read_text()
old="const tr=document.createElement('tr');tr.append(td(r.public_code,'سند'),td(r.consumer_name_snapshot"
assert src.count(old)==1
src=src.replace(old,"const tr=document.createElement('tr');tr.dataset.consumptionId=r.id;const doc=td(r.public_code,'سند');if(r.status==='reversed'){doc.append(badge('باطل‌شده','danger'))}else if(r.status==='posted'&&access('staff_consumption_proxy')&&access('staff_account_manage')&&access('staff_consumption_reports')){const v=button('ابطال مصرف انجام‌نشده',()=>cancelUnconsumed(r),'danger');v.dataset.consumptionVoid='1';doc.append(v)}tr.append(doc,td(r.consumer_name_snapshot")
anchor='function renderHistory('
assert src.count(anchor)==1
src=src.replace(anchor,"async function cancelUnconsumed(r){if(!await SoknaUI.confirm('ابطال سند مصرف','فقط اگر این مصرف انجام نشده و مواد قابل بازگشت هستند تأیید کنید. سندهای دارای وضعیت نامطمئن آماده‌سازی یا اسناد وابسته بعدی پذیرفته نمی‌شوند.',true))return;const reason=await SoknaUI.prompt('دلیل ابطال',{label:'دلیل ابطال مصرف',maxLength:200});if(!reason)return;try{const result=await post({action:'cancel_unconsumed',consumption_id:Number(r.id),personnel_id:Number(r.consumer_personnel_id),reason,request_id:'staff-void-web:'+r.id,confirm_not_consumed:true});if(result.status!=='reversed'||Number(result.consumption_id)!==Number(r.id))throw new Error('رسید ابطال معتبر نیست؛ سابقه را بررسی کنید.');await loadSnapshot(false);await loadHistory();if(account&&Number(account.personnel_id)===Number(r.consumer_personnel_id))await loadAccount();toast('سند مصرف ابطال شد.')}catch(e){actionError(e)}}\n"+anchor)
js.write_text(src);subprocess.run(['node','--check',str(js)],check=True)
out=r/'c72-local-receipt';out.mkdir()
(out/'combined-source-pins.json').write_text(json.dumps({n:H((web/n).read_bytes()) for n in set(f06['files'])|set(f07['files'])|set(delta['files'])|{'public/assets/product-ui.css'}},sort_keys=True,indent=2))
q=subprocess.run(['php',str(here/'local-c72-void-fixture.php'),str(root)],capture_output=True,timeout=240)
if q.returncode:print(q.stderr.decode(errors='replace')[-3500:]);raise RuntimeError('FIXTURE_FAILED')
facts=json.loads(q.stdout);assert facts['status']=='PASS_C72_LOCAL_VOID_DB'
receipt={'status':'FAIL','db_readback':facts,'checks':{},'production_authorized':False,'installer_created':False,'unconsumed_void_only':True}
def save(): (out/'receipt.json').write_text(json.dumps(receipt,indent=2))
def ck(v,n):
 receipt['checks'][n]=bool(v);save()
 if not v:raise RuntimeError(n)
save()
from playwright.sync_api import sync_playwright
proc=None
try:
 with (r/'c72-local-http.log').open('wb') as log:
  proc=subprocess.Popen(['php','-d','opcache.enable_cli=0','-S','127.0.0.1:18087','-t',str(web/'public')],stdout=log,stderr=log,cwd=web)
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
   page.locator('[data-login-form] button[type=submit]').click();page.wait_for_url(lambda u:'/login.php' not in u)
   page.goto(base+'/staff-consumption/')
   page.locator('[data-tab=history]').click()
   row=page.locator('[data-history] tr[data-consumption-id="'+str(facts['ui_id'])+'"]')
   row.locator('[data-consumption-void]').click()
   page.get_by_role('button',name='تأیید',exact=True).click()
   page.get_by_role('textbox',name='دلیل ابطال مصرف').fill('disposable browser correction')
   page.get_by_role('button',name='تأیید',exact=True).click()
   row.get_by_text('باطل‌شده',exact=True).wait_for()
   ck(row.locator('[data-consumption-void]').count()==0,'browser_void_reversed_history')
   page.screenshot(path=str(out/'void-history.png'),full_page=False)
   page.reload();page.locator('[data-tab=history]').click();page.locator('[data-history] tr[data-consumption-id="'+str(facts['ui_id'])+'"]').get_by_text('باطل‌شده',exact=True).wait_for()
   ck(not errors,'no_browser_page_errors')
   browser.close()
 q=subprocess.run(['php',str(here/'local-c72-void-readback.php'),str(root),str(facts['ui_id']),str(facts['person']),str(facts['stock'])],capture_output=True,timeout=90)
 if q.returncode:print(q.stderr.decode(errors='replace')[-2500:]);raise RuntimeError('BROWSER_DB_READBACK_FAILED')
 receipt['browser_db_readback']=json.loads(q.stdout);save()
 receipt['status']='PASS_C72_LOCAL_VOID_SOURCE_SCOPE';save()
finally:
 if proc:proc.terminate();proc.wait(timeout=10)
