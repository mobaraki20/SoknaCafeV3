import os,json,pathlib,zipfile,hashlib,subprocess,time,urllib.request
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
r=P(os.environ['RUNNER_TEMP']);here=P(__file__).resolve().parent
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
import sys
sys.path.insert(0,str(here.parent.parent/'public-35jv-private-pair'))
sys.path.insert(0,str(P('release-ops').resolve()))
import build_public_qa_pair as b
from source_gate import inspect,source_tree
z=list((r/'exact-hn5').rglob('LOCAL-231HN5-CLEAN-WEB-QA-NOT-INSTALL.zip'));assert len(z)==1
raw=z[0].read_bytes();assert H(raw)=='612c8de0a9f928b1e759019035090773bf33fa21c6c1668086889e32db644475'
root=r/'c72-cumulative-source';web=root/'Web';web.mkdir(parents=True)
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

# Reuse C72 accepted source transform without re-running unrelated fixtures.
pins=json.loads("{\"database/migrations/0099_staff_daily_benefit_rules.sql\":\"078f1342c037070e5fb373b14fb59dbf3730bcb125ea463bdc03309fc7ccd936\",\"public/assets/product-ui.css\":\"eedb8a1be59872e31ed3ee850850d1602724758a29aa8b91fdefad46b7b9d0f7\",\"public/assets/staff-consumption-workspace.js\":\"64fa450d998d25de932488dd7f03d83f189d8e76cdd49ffd816ef82ff88fed98\",\"public/staff-consumption/api.php\":\"5d765b8eedc274c38576de01970127fd6fba6aab0c18620768746f1f8f01eda2\",\"public/staff-consumption/index.php\":\"7b0399d6f83406f0ad3bea55b0a74ecb9b95982ecab579a24c9cd53ebf055b75\",\"src/Core/Bootstrap.php\":\"a2933963179a00186ca9ff66adeb0ff7c296cd9f38153e3569af4fd3f6c94f2b\",\"src/Domain/Orders/OrderStaffActionService.php\":\"74fb46946edcc634e1e822ad6a19cfef0f160273be09e9451498852d51407646\",\"src/Domain/StaffConsumption/StaffAccountService.php\":\"b2e840eeeb12d49783e65d469eb56f4638a6ad62a7129cf1da63414ccd3edbe2\",\"src/Domain/StaffConsumption/StaffBenefitCalculationService.php\":\"6f00d13fd16e77d73f79c14a5357f1f455e5d0cf27ec49e9484cc831752291e0\",\"src/Domain/StaffConsumption/StaffBenefitCalculator.php\":\"29e7a223927bf3cdc949581abcc0c429c31a7b23473ccf9d7322166dbde5b01b\",\"src/Domain/StaffConsumption/StaffBenefitManagementService.php\":\"d0a17b86b3ab61111fd918a893e0151841633f4b60f8f7c3bb529ca98ee33717\",\"src/Domain/StaffConsumption/StaffBenefitRepository.php\":\"63936b285055e9ec7a2041227bccd13b4be8bc1c3da45f99dc6ec9c7eea6505d\",\"src/Domain/StaffConsumption/StaffConsumptionPostingService.php\":\"97dc13e66f8784909152036e4cdbba27e1c157f7b1c5e684c109b0d3ce6a61e2\",\"src/Domain/StaffConsumption/StaffConsumptionWorkspaceService.php\":\"1cd7b380123e6602c6510505bf18d7e11215effa9d1fa9096a2e10307e2b4c6a\"}")
assert all(H((web/n).read_bytes())==h for n,h in pins.items()),'C72_STAFF_COMPOSITION_DRIFT'
origin=inspect(z[0],'231hn5-c64-bound-recovery-source-20261218-factory-provenance','local',P('release-ops/source-register.json'))
assert origin['source_integrity']=='PASS' and not origin['errors'] and not origin['release_blockers'],origin
old=b.readzip(raw)
f04=json.loads((here/'local-c72-f04-delta.json').read_text())
assert f04['base_sha256']==H(raw)
for n,h in f04['files'].items():assert H((web/n).read_bytes())==h['before'],n
patch=r/'f04-composition.patch';patch.write_text(f04['patch'])
subprocess.run(['git','apply','--check',str(patch)],cwd=web,check=True)
subprocess.run(['git','apply',str(patch)],cwd=web,check=True)
for n,h in f04['files'].items():
 assert H((web/n).read_bytes())==h['after'],n
 subprocess.run(['php','-l',str(web/n)],check=True)
# F10: canonical version and asset content hashes stay intact. Historical
# labels including HH N08 and HN5 display the actual build, not only 3.0.0.
shell=web/'src/UI/ProductShell.php';src=shell.read_text()
a="""        if(preg_match('/^v?(\\d+\\.\\d+\\.\\d+)/',$version,$semver)===1){
            $display=(string)$semver[1];
            if(preg_match('/(?:^|[-+])workspace\\.([0-9]+[a-z]*)(?:[-+.]|$)/i',$version,$build)===1)$display.='.'.(string)$build[1];
            return $display;
        }"""
b10="""        if(preg_match('/(?:^|[-+])workspace\\.([0-9]+[a-z]+[0-9]*)(?:[-+.]|$)/i',$version,$build)===1)return strtoupper($build[1]);
        if(preg_match('/^v?(\\d+\\.\\d+\\.\\d+)(?:$|[-+])/',$version,$semver)===1)return (string)$semver[1];"""
assert src.count(a)==1;src=src.replace(a,b10)
# Preserve full canonical identity as a title (escaped by existing buildVersion).
a="data-shell-version aria-label=\"نسخه نصب‌شده '.$displayVersion.'\""
assert src.count(a)==1;src=src.replace(a,"data-shell-version title=\"'.$buildVersion.'\" aria-label=\"نسخه نصب‌شده '.$displayVersion.'\"")
shell.write_text(src);subprocess.run(['php','-l',str(shell)],check=True)
p=web/'public/assets/connections-workspace.js';s=p.read_text()
a="const shortVersion=v=>{const raw=String(v||'').trim(),sem=raw.match(/^v?(\\d+\\.\\d+\\.\\d+)/),build=raw.match(/(?:^|[-+])workspace\\.([0-9]+[a-z]*)(?:[-+.]|$)/i);return sem?sem[1]+(build?'.'+build[1]:''):raw||'—'};"
b10="const shortVersion=v=>{const raw=String(v||'').trim(),build=raw.match(/(?:^|[-+])workspace\\.([0-9]+[a-z]+[0-9]*)(?:[-+.]|$)/i),sem=raw.match(/^v?(\\d+\\.\\d+\\.\\d+)(?:$|[-+])/);return build?build[1].toUpperCase():sem?sem[1]:raw||'—'};"
assert s.count(a)==1;p.write_text(s.replace(a,b10));subprocess.run(['node','--check',str(p)],check=True)
p=web/'public/assets/system-diagnostics.js';s=p.read_text()
a="function shortVersion(v){const raw=String(v||'').trim(),m=raw.match(/^v?(\\d+\\.\\d+\\.\\d+)/);if(!m)return raw||'—';const b=raw.match(/(?:^|[-+])workspace\\.([0-9]+[a-z]*)(?:[-+.]|$)/i);return b?\x60\x24{m[1]}.\x24{b[1]}\x60:m[1]}"
b10="function shortVersion(v){const raw=String(v||'').trim(),b=raw.match(/(?:^|[-+])workspace\\.([0-9]+[a-z]+[0-9]*)(?:[-+.]|$)/i),m=raw.match(/^v?(\\d+\\.\\d+\\.\\d+)(?:$|[-+])/);return b?b[1].toUpperCase():m?m[1]:raw||'—'}"
assert s.count(a)==1;p.write_text(s.replace(a,b10));subprocess.run(['node','--check',str(p)],check=True)
# Prepare immutable source-only checkpoint, not a release or installable ZIP.
tree={p.relative_to(web).as_posix():p.read_bytes() for p in web.rglob('*') if p.is_file()}
inv='resources/local-managed-files-v1.json';o=json.loads(tree[inv]);o['files']=sorted(tree);tree[inv]=b.J(o)
changes=set(pins)|set(f04['files'])|{'src/UI/ProductShell.php','public/assets/connections-workspace.js','public/assets/system-diagnostics.js',inv}
assert {n for n in set(old)|set(tree) if old.get(n)!=tree.get(n)}==changes
sql=lambda d:{P(n).stem:H(v) for n,v in d.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
before,after=sql(old),sql(tree)
assert len(before)==98 and len(after)==99 and all(after[n]==h for n,h in before.items())
assert after['0099_staff_daily_benefit_rules']==pins['database/migrations/0099_staff_daily_benefit_rules.sql']
out=r/'c72-local-source';out.mkdir()
source=out/'LOCAL-C72-CUMULATIVE-SOURCE-QA-NOT-INSTALL.zip';source.write_bytes(b.pack(tree,(2026,12,18,0,0,0)))
receipt={'status':'PASS_EXACT_C72_CUMULATIVE_SOURCE_COMPOSITION','source_commit':os.environ['GITHUB_SHA'],'base_source_gate':origin,'source_zip_sha256':H(source.read_bytes()),'source_tree_sha256':source_tree({n:(H(v),len(v)) for n,v in tree.items()}),'file_count':len(tree),'migration_count':99,'original_version':tree['VERSION.txt'].decode().strip(),'source_product_changes':{n:{'before':H(old[n]) if n in old else None,'after':H(tree[n])} for n in sorted(changes)},'prior_98_migrations_unchanged':True,'production_authorized':False,'package_created':False}
(out/'source-receipt.json').write_bytes(b.J(receipt));print(receipt['status'],receipt['source_zip_sha256'])
