"""New source functionality only. No package authorization or change to frozen 232A."""
import os,pathlib,zipfile,hashlib,subprocess,json
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
r=P(os.environ['RUNNER_TEMP']);here=P(__file__).parent
files=list((r/'exact-232a').rglob('LOCAL-232A-CLEAN-WEB-QA-NOT-INSTALL.zip'));assert len(files)==1
raw=files[0].read_bytes();sha=H(raw);assert sha=='7e4e71e9a76c5253b91d06c9ed4ad0e5581cf1e5b33f5f09233ada2b528178fe'
root=r/'c74-correction-root';web=root/'Web';web.mkdir(parents=True)
with zipfile.ZipFile(files[0]) as z:
 assert z.testzip() is None and all('..' not in P(n).parts and not P(n).is_absolute() for n in z.namelist());z.extractall(web)
d=json.loads((here/'local-c74-consumed-correction-delta.json').read_text())
assert d['base_sha256']==sha
for n,h in d['files'].items():assert (H((web/n).read_bytes()) if (web/n).is_file() else None)==h['before'],n
patch=r/'c74.patch';patch.write_text(d['patch'])
subprocess.run(['git','apply','--check',str(patch)],cwd=web,check=True)
subprocess.run(['git','apply',str(patch)],cwd=web,check=True)
for n,h in d['files'].items():
 assert H((web/n).read_bytes())==h['after'],n
 if n.endswith('.php'):subprocess.run(['php','-l',str(web/n)],check=True)
 if n.endswith('.js'):subprocess.run(['node','--check',str(web/n)],check=True)

import time,urllib.request
from playwright.sync_api import sync_playwright
out=r/'c74-correction-ui-receipts';out.mkdir()
q=subprocess.run(['php',str(here/'local-c74-correction-ui-fixture.php'),str(root)],capture_output=True,timeout=240)
if q.returncode:print(q.stderr.decode(errors='replace')[-2500:]);raise RuntimeError('FIXTURE_FAILED')
facts=json.loads((root/'ui-fixture.json').read_text())
receipt={'status':'FAIL','checks':{},'base_sha256':sha,'source_commit':os.environ['GITHUB_SHA'],'product_files':d['files'],'production_authorized':False,'source_overlay_only':True}
def save(): (out/'receipt.json').write_text(json.dumps(receipt,indent=2))
def ck(v,n):
 receipt['checks'][n]=bool(v);save()
 if not v:raise RuntimeError(n)
save()
proc=None
try:
 with (r/'c74-ui-http.log').open('wb') as log:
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
   ctx=browser.new_context(service_workers='block',locale='fa-IR',viewport={'width':1366,'height':920})
   page=ctx.new_page();errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
   base='http://127.0.0.1:18087'
   page.goto(base+'/login.php')
   page.locator('input[name=password]').fill('C69-disposable-owner-password')
   page.locator('[data-login-form] button[type=submit]').click();page.wait_for_url(lambda u:'/login.php' not in u)
   page.goto(base+'/staff-consumption/')
   page.locator('[data-tab=history]').click()
   row=page.locator('[data-history] tr[data-consumption-id="'+str(facts['id'])+'"]')
   row.locator('[data-consumption-correction]').click()
   page.get_by_role('button',name='ضایعات؛ مواد قبلاً مصرف شده‌اند',exact=True).click()
   page.get_by_role('textbox',name='مبلغ اصلاح‌شده (تومان)').fill('70000')
   page.get_by_role('button',name='تأیید',exact=True).click()
   page.get_by_role('textbox',name='دلیل روشن اصلاح').fill('disposable browser correction')
   page.get_by_role('button',name='تأیید',exact=True).click()
   page.get_by_role('button',name='تأیید',exact=True).click()
   row.get_by_text('ضایعات',exact=True).wait_for()
   ck(row.locator('[data-consumption-void]').count()==0,'browser_void_removed')
   row.get_by_role('button',name='سابقه اصلاح').click()
   page.get_by_text('سابقه اصلاح سند',exact=True).wait_for()
   ck(page.get_by_text('disposable browser correction',exact=False).count()>0,'browser_history_actual_reason')
   page.screenshot(path=str(out/'correction-history.png'),full_page=False)
   ck(not errors,'no_browser_page_errors')
   browser.close()
 q=subprocess.run(['php',str(here/'local-c74-correction-ui-readback.php'),str(root)],capture_output=True,timeout=90)
 if q.returncode:print(q.stderr.decode(errors='replace')[-2500:]);raise RuntimeError('DB_READBACK_FAILED')
 receipt['db_readback']=json.loads(q.stdout);assert receipt['db_readback']['status']=='PASS'
 receipt['status']='PASS_C74_SOURCE_CORRECTION_BROWSER_AND_CLOSED_PERIOD';save()
finally:
 if proc:proc.terminate();proc.wait(timeout=10)
