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
out=r/'c71-local-receipt';out.mkdir()
(out/'combined-source-pins.json').write_text(json.dumps({n:H((web/n).read_bytes()) for n in set(f06['files'])|set(f07['files'])|{'public/assets/product-ui.css'}},sort_keys=True,indent=2))
subprocess.run(['php','-l',str(index)],check=True)
q=subprocess.run(['php',str(here/'local-c71-fixture.php'),str(root)],capture_output=True,timeout=240)
if q.returncode:print(q.stderr.decode(errors='replace')[-2500:]);raise RuntimeError('FIXTURE_FAILED')
facts=json.loads(q.stdout);work=r/'c71-race';work.mkdir();(work/'facts.json').write_text(json.dumps(facts))
receipt={'status':'FAIL','checks':{},'production_authorized':False,'installer_created':False,'upgrade_migration_tested':False,'consumption_cancellation_tested':False}
def save(): (out/'receipt.json').write_text(json.dumps(receipt,indent=2))
def ck(v,n):
 receipt['checks'][n]=bool(v);save()
 if not v:raise RuntimeError(n)
browser_only=os.getenv('QA_C71_BROWSER_ONLY')=='YES'
if browser_only:
 receipt['prior_race_receipt']={'run':50304241627,'artifact':17230447292,'sha256':'f8e6edaa3d82b646f660790727f57da717a2d3adf8bf384c8aa762732df311b9','not_repeated':True};save()
else:
 ps=[subprocess.Popen(['php',str(here/'local-c71-race.php'),str(root),str(work),str(i)],stdout=subprocess.PIPE,stderr=subprocess.PIPE) for i in range(2)]
 try:
  end=time.monotonic()+30
  while not all((work/('ready-'+str(i))).exists() for i in range(2)):
   if any(p.poll() is not None for p in ps) or time.monotonic()>end:raise RuntimeError('RACE_WORKER_NOT_READY')
   time.sleep(.02)
  ck((work/'ready-0').read_text()!=(work/'ready-1').read_text(),'two_distinct_db_connections')
  (work/'release').touch()
  rows=[]
  for p in ps:
   a,e=p.communicate(timeout=90)
   if p.returncode:print(e.decode(errors='replace')[-2000:]);raise RuntimeError('RACE_WORKER_FAILED')
   rows.append(json.loads(a))
  receipt['parallel_results']=rows;save()
  ck(sorted(x['status'] for x in rows)==['posted','quote_changed'],'one_commit_one_stale_quote_rejected')
  ck(next(x for x in rows if x['status']=='posted')['payable']==0,'single_free_unit')
  ck(max(x['start'] for x in rows)<=min(x['finish'] for x in rows),'overlapping_real_requests')
 finally:
  for p in ps:
   if p.poll() is None:p.kill();p.wait()
 q=subprocess.run(['php',str(here/'local-c71-verify.php'),str(root),str(work)],capture_output=True,timeout=90)
 if q.returncode:print(q.stderr.decode(errors='replace')[-2500:]);raise RuntimeError('RACE_DB_READBACK_FAILED')
 receipt['db_readback']=json.loads(q.stdout);save()
from playwright.sync_api import sync_playwright
proc=None
try:
 with (r/'c71-local-http.log').open('wb') as log:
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
   page.locator('[data-tab=management]').click();page.locator('[data-benefit-tab=rule]').click()
   page.wait_for_function('()=>document.querySelector("[data-rule-list]").querySelectorAll("tr").length>=3')
   page.locator('[data-benefit-new=rule]').click();f=page.locator('[data-rule-form]')
   f.locator('[name=policy_id]').select_option(str(facts['policy']))
   f.locator('[name=scope_type]').select_option('item');f.locator('[name=scope_id]').select_option(str(facts['items']['FULL']))
   f.locator('[name=benefit_type]').select_option('percent');f.locator('[name=percent]').fill('25')
   f.locator('[name=priority]').fill('50');f.locator('[name=daily_quantity_limit]').fill('2')
   f.locator('[name=requires_rule_id]').select_option(str(facts['first']))
   f.locator('[type=submit]').click();f.wait_for(state='hidden')
   row=page.locator('[data-rule-list] tr').filter(has_text='C69 FULL');row.wait_for()
   ck(row.count()==1,'real_browser_rule_created')
   row.get_by_role('button',name='ویرایش').click()
   ck(f.locator('[name=daily_quantity_limit]').input_value()=='2' and f.locator('[name=requires_rule_id]').input_value()==str(facts['first']),'rule_fields_persisted')
   f.locator('[name=daily_quantity_limit]').fill('3');f.locator('[name=percent]').fill('35')
   f.locator('[type=submit]').click();f.wait_for(state='hidden')
   row.get_by_role('button',name='ویرایش').click()
   ck(f.locator('[name=daily_quantity_limit]').input_value()=='3' and f.locator('[name=percent]').input_value().replace('۳','3').replace('۵','5')=='35','actual_edit_readback')
   page.screenshot(path=str(out/'daily-rule-editor-desktop.png'),full_page=False);f.locator('[data-benefit-editor-cancel]').click()
   page.locator('[data-benefit-tab=profile]').click();page.locator('[data-benefit-new=profile]').click();pf=page.locator('[data-profile-form]')
   pf.locator('[name=personnel_id]').select_option(str(facts['browser']));pf.locator('[name=policy_id]').select_option(str(facts['policy']))
   pf.locator('[type=submit]').click();pf.wait_for(state='hidden')
   row=page.locator('[data-profile-list] tr').filter(has_text='C71 QA Browser');row.wait_for()
   ck(row.count()==1,'actual_profile_assignment')
   page.locator('[data-tab=accounts]').click()
   if page.locator('[data-account-picker]').is_visible():
    page.locator('[data-account-picker] [data-combobox-input]').fill('C69 QA Person A')
    page.locator('[data-account-picker] [data-combobox-option][data-value="'+str(facts['person'])+'"]').click()
   else:page.locator('[data-account-personnel]').select_option(str(facts['person']))
   page.locator('[data-account-load]').click()
   page.wait_for_function('n=>document.querySelector("[data-account-history]").children.length===n && document.querySelector("[data-account-consumption-rows]").children.length===3',arg=2 if browser_only else 3)
   for width,height in [(1366,920),(1024,768),(390,844)]:
    page.set_viewport_size({'width':width,'height':height})
    dims=page.evaluate("""()=>{const l=document.querySelector('.sc-staff-account-ledger'),parent=l.parentElement,t=l.querySelector('.sc-table-wrap'),a=document.querySelector('.sc-staff-account-actions'),r=l.getBoundingClientRect(),ar=a.getBoundingClientRect();return {viewport:innerWidth,documentWidth:document.documentElement.scrollWidth,parent:parent.clientWidth,ledger:l.clientWidth,table:t.clientWidth,tableScroll:t.scrollWidth,ledgerRight:r.right,ledgerLeft:r.left,actionsTop:ar.top,ledgerBottom:r.bottom}}""")
    receipt.setdefault('layout',[]).append(dims);save()
    ck(dims['ledger']>=dims['parent']-4 and dims['actionsTop']>=dims['ledgerBottom']-2,'ledger_full_width_'+str(width))
    ck(dims['documentWidth']<=width+2 and dims['ledgerLeft']>=-2 and dims['ledgerRight']<=width+2,'no_page_horizontal_clip_'+str(width))
    page.screenshot(path=str(out/('account-'+str(width)+'.png')),full_page=True)
   ck(not errors,'no_browser_page_errors')
   browser.close()
 receipt['status']='PASS_C71_LOCAL_BROWSER_LAYOUT_CONFIGURATION_ONLY' if browser_only else 'PASS_C71_LOCAL_BROWSER_RACE_CUTOFF_LEDGER_SCOPE';save()
finally:
 if proc:proc.terminate();proc.wait(timeout=10)
