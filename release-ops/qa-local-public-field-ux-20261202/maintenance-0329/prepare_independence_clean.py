#!/usr/bin/env python3
"""Use the existing browser setup harness for the two synthetic clean seeds."""
import json,os,pathlib,sys
P=pathlib.Path
side=sys.argv[1];assert side in ('A','B')
root=P(os.environ['RUNNER_TEMP']);f=root/'independence-fixtures'
r=json.loads((f/'fixture-identities.json').read_bytes())[side]
s=P('qa/factory/checkpoint78-standard-clean-web.ps1').read_text(encoding='utf-8')
def change(a,b):
    global s
    assert s.count(a)==1,'CLEAN_FIXTURE_ANCHOR:'+a[:50]
    s=s.replace(a,b)
change(" $pack=Join-Path $env:RUNNER_TEMP 'cp76/out/LOCAL-231GG-CLEAN-WEB-QA-DO-NOT-INSTALL.zip'"," $pack=Join-Path $env:RUNNER_TEMP 'independence-fixtures/fixture-"+side+"-clean.zip'")
s=s.replace('2c14b241a3cddf5f1d436144691555b11a97ccc31b4d08b2ea8f8d92f04e3aa6',r['web_sha256']).replace('3.0.0-g6.2-workspace.231gg-checkpoint76-qa',r['version'])
s=s.replace('-eq 93','-eq '+str(r['count'])).replace("-eq '93'","-eq '"+str(r['count'])+"'").replace('db_migrations=93','db_migrations='+str(r['count']))
anchor=" $receipt=@{status='PASS';"
assert s.count(anchor)==1
extra=r"""
 $seed=& $mysql --no-defaults --protocol=tcp --host=127.0.0.1 "--port=$dbPort" --user=root --skip-column-names --execute="SELECT setting_value FROM sokna_ci_clean_windows.settings WHERE setting_key='qa.independence.seed';"
 Need ($LASTEXITCODE-eq0 -and [string]$seed -eq 'fixture-SIDE') 'CLEAN_SEED_WRONG'
 $users=& $mysql --no-defaults --protocol=tcp --host=127.0.0.1 "--port=$dbPort" --user=root --skip-column-names --execute="SELECT COUNT(*) FROM sokna_ci_clean_windows.users WHERE username='ci-admin' AND role='admin'; SELECT COUNT(*) FROM sokna_ci_clean_windows.users;"
 Need ($LASTEXITCODE-eq0 -and @($users).Count-eq2 -and $users[0]-eq'1' -and $users[1]-eq'1') 'CLEAN_ADMIN_ONLY'
""".replace('SIDE',side)
s=s.replace(anchor,extra+anchor).replace('standard_zip_clean_install=$true','standard_zip_clean_install=$true;clean_seed_verified=$true;admin_only=$true;synthetic_fixture=$true')
(root/'independence-clean.ps1').write_text(s,encoding='utf-8')
