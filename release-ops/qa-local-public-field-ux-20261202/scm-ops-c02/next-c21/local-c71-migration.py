import os,json,pathlib,zipfile,hashlib,subprocess,io
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
r=P(os.environ['RUNNER_TEMP']);here=P(__file__).resolve().parent
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
z=list((r/'exact-hn5').rglob('LOCAL-231HN5-CLEAN-WEB-QA-NOT-INSTALL.zip'));assert len(z)==1
raw=z[0].read_bytes();assert H(raw)=='612c8de0a9f928b1e759019035090773bf33fa21c6c1668086889e32db644475'
root=r/'c71-migration-root';web=root/'Target';web.mkdir(parents=True)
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

out=r/'c71-migration-receipt';out.mkdir()
mode=os.environ['QA_C71_MIGRATION_ORIGIN'];assert mode in ('HH','HN5')
if mode=='HH':
 z=list((r/'hh').rglob('LOCAL-231HH-N08-CONTROLLED-UNIVERSAL-INSTALLABLE.zip'));assert len(z)==1
 outer=z[0].read_bytes();assert H(outer)=='c82eb662b05ec096b6151fdc4e116927aa20eb7a417df514ea57b080acd18e4b'
 with zipfile.ZipFile(io.BytesIO(outer)) as q:raw_origin=q.read('artifacts/local/web.zip');m=json.loads(q.read('release-set.json'));assert H(raw_origin)==m['artifacts']['local-web']['sha256']
 origin=94
else:raw_origin=raw;origin=98
with zipfile.ZipFile(io.BytesIO(raw_origin)) as q:
 assert q.testzip() is None and all('..' not in P(n).parts and not P(n).is_absolute() for n in q.namelist());q.extractall(root/'Web')
 old_sql={n:H(q.read(n)) for n in q.namelist() if n.startswith('database/migrations/') and n.endswith('.sql')}
new_sql={f.relative_to(web).as_posix():H(f.read_bytes()) for f in (web/'database/migrations').glob('*.sql')}
assert len(old_sql)==origin and len(new_sql)==99 and all(new_sql[n]==h for n,h in old_sql.items())
pins={n:H((web/n).read_bytes()) for n in set(f06['files'])|set(f07['files'])|{'public/assets/product-ui.css'}}
(out/'identity.json').write_text(json.dumps({'origin':mode,'origin_web_sha256':H(raw_origin),'target_base_web_sha256':H(raw),'historical_migration_file_hashes_preserved':True,'target_source_pins':pins},indent=2))
q=subprocess.run(['php',str(here/'local-c71-migration-seed.php'),str(root),str(origin)],capture_output=True,timeout=240)
if q.returncode:print(q.stderr.decode(errors='replace')[-2500:]);raise RuntimeError('OLD_FIXTURE_FAILED')
facts=r/'c71-private-history.json';facts.write_bytes(q.stdout)
# Switch only the disposable source tree. No assertion of installer or SCM acceptance.
(root/'Web').rename(root/'Origin');web.rename(root/'Web')
q=subprocess.run(['php',str(here/'local-c71-migration-target.php'),str(root),str(origin),str(facts)],capture_output=True,timeout=240)
if q.returncode:print(q.stderr.decode(errors='replace')[-2500:]);raise RuntimeError('DIRECT_MIGRATION_FAILED')
res=json.loads(q.stdout);assert res['status']=='PASS_DIRECT_MIGRATION_ENGINE_HISTORICAL_STAFF_DATA'
(out/'receipt.json').write_text(json.dumps(res,indent=2));facts.unlink();print(res['status'],mode)
