"""Exact 108 -> 109 Prerequisites LAN QA in a disposable Windows runner only.

No actual operator host, network category changes, firewall disabling, or
product update. Reuse the existing UI harness to establish the installed base.
"""
import hashlib, http.cookiejar, ipaddress, json, os, re, secrets, socket, subprocess
import sys, time, urllib.error, urllib.parse, urllib.request, zipfile
from pathlib import Path
from pywinauto.application import Application
from pywinauto.controls.win32_controls import EditWrapper

assert os.environ.get('GITHUB_ACTIONS') == 'true' and os.name == 'nt'
old_exe, new_exe, root, web_zip, evidence, harness = map(lambda x: Path(x).resolve(), sys.argv[1:7])
port = int(sys.argv[7])
assert port in (18080,18081)
assert root.drive.upper() != os.environ['SystemDrive'].upper() and root.name.startswith('Sokna-Infra-QA-')
assert not root.exists()
evidence.mkdir(parents=True, exist_ok=True)
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(web_zip) == '246ee20bc2e6e9ef9263056b10c87a89be70a34005432736323e9a37d7588b59'
proof=dict(status='NOT_RUN',scope='DISPOSABLE_108_TO_109_INFRASTRUCTURE_LAN_QA_ONLY',port=port,
           production_authorized=False,second_device_tested=False,external_source_packet_tested=False,
           network_profile_changed=False,checks={})
def ps(script):
    return subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command',"$ErrorActionPreference='Stop'; "+script],text=True).strip()
def root_edit(dlg):
    browse=dlg.child_window(title='انتخاب مسیر').wrapper_object()
    row=browse.rectangle()
    is_edit=lambda w: bool(re.match(r'^(?:WindowsForms10\.)?EDIT(?:\.|$)',w.class_name(),re.I))
    roots=[w for w in browse.parent().children() if is_edit(w) and not(w.style()&0x20) and row.top <= (w.rectangle().top+w.rectangle().bottom)//2 <= row.bottom]
    assert len(roots)==1
    edit=EditWrapper(roots[0].handle)
    edit.set_edit_text(str(root))
    assert Path(edit.text_block()).resolve()==root
    return edit
def opener():
    return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def request(client,url,body=None,form=False):
    data=None if body is None else (urllib.parse.urlencode(body).encode() if form else json.dumps(body).encode())
    req=urllib.request.Request(url,data=data,headers={'Content-Type':'application/x-www-form-urlencoded' if form else 'application/json'})
    try:
        with client.open(req,timeout=20 if body is None else 360) as r:
            return r.status,r.read(),r.geturl()
    except urllib.error.HTTPError as ex:
        return ex.code,ex.read(),ex.geturl()

# Exact already-reviewed UI harness, retain fresh-host and DB guard. Only select
# alternate installed port on the fresh fixture, and reuse its Repair/Recover.
src=harness.read_text(encoding='utf-8')
old="Get-Service -Name SoknaApache,SoknaMariaDB -ErrorAction SilentlyContinue"
new="Get-Service -ErrorAction Stop | Where-Object { $_.Name -in @('SoknaApache','SoknaMariaDB') }"
assert src.count(old)==1
src=src.replace(old,new)
old_ui="""  fields=dlg.descendants(class_name_re=r'WindowsForms10\\.EDIT\\..*')
  roots=[w for w in fields if ':\\\\' in w.window_text()]
  assert len(roots)==1,'cannot identify root edit'
  roots[0].set_edit_text(str(root))"""
new_ui="""  root_edit(dlg)
  fields=[EditWrapper(w.handle) for w in dlg.descendants() if re.match(r'^(?:WindowsForms10\\.)?EDIT(?:\\.|$)',w.class_name(),re.I)]
  if mode=='install':
   port_fields=[w for w in fields if w.text_block()=='18080']
   assert len(port_fields)==1,'PORT_CONTROL_NOT_UNIQUE'
   port_fields[0].set_edit_text(str(port))"""
assert src.count(old_ui)==1
src=src.replace(old_ui,new_ui)
boundary="d=run_mode('install','نصب جدید')"
assert src.count(boundary)==1
src=src[:src.index(boundary)]
saved_argv=sys.argv
sys.argv=[str(harness),str(old_exe),str(root),str(evidence)]
ns=dict(root_edit=root_edit,EditWrapper=EditWrapper,re=re,port=port)
try:
    exec(compile(src,str(harness),'exec'),ns)
finally:
    sys.argv=saved_argv

state=root/'Infrastructure'/'infrastructure-state.json'
lan_state=root/'Infrastructure'/'lan-access-v1.json'
conf=root/'Infrastructure'/'Apache'/'conf'/'httpd.conf'
origin=f'http://127.0.0.1:{port}'
rule_names=('SOKNA-LAN-v1-RemoteBlock','SOKNA-LAN-v1-LocalBlock','SOKNA-LAN-v1-ProfileBlock','SOKNA-LAN-v1-PrivateAllow')
def current_rules():
    return json.loads(ps("$n=@("+','.join("'"+n+"'" for n in rule_names)+"); @($n|ForEach-Object {Get-NetFirewallRule -PolicyStore ActiveStore -Name $_ -ErrorAction SilentlyContinue}|Select-Object Name,Group,Enabled,Direction,Action,Profile)|ConvertTo-Json -AsArray -Depth 3"))
def local_probe():
    code,_,end=request(opener(),origin+'/')
    assert code==200 and '/login.php' in end,('loopback_login',code,end)
def lan_probe(ip,admin):
    base=f'http://{ip}:{port}'
    client=opener()
    code,_,end=request(client,base+'/')
    assert code==200 and '/login.php' in end,('unauthenticated_lan_redirect',code,end)
    code,_,end=request(client,base+'/login.php',{'username':'ci-admin','password':admin},form=True)
    assert code==200 and '/login.php' not in end,('authenticated_lan',code,end)
    for path in ('/setup/api.php?action=status','/internal/windows-services/v1/pairing.php','/lan-staff/api.php'):
        code,_,_=request(opener(),base+path)
        assert code==403,('protected_route',path,code)
    assert all(x['Group']=='SOKNA Local LAN v1' for x in current_rules()) and len(current_rules())==4

def set_lan(on,network,expect_error=False):
    app=Application(backend='win32').start(str(new_exe),wait_for_idle=False)
    try:
        main=app.window(title='آماده‌سازی زیرساخت SOKNA');main.wait('exists ready',timeout=40)
        root_edit(main)
        main.child_window(title='مدیریت دسترسی شبکه داخلی').wrapper_object().post_message(0x00F5)
        dlg=app.window(title='دسترسی شبکه داخلی Local Web');dlg.wait('exists ready',timeout=25)
        checkbox=dlg.child_window(title='اجازه دسترسی از شبکه خصوصی انتخاب‌شده').wrapper_object()
        if bool(checkbox.get_check_state())!=on:
            checkbox.post_message(0x00F5)
            time.sleep(.5)
        assert bool(checkbox.get_check_state())==on
        if on:
            edits=[EditWrapper(w.handle) for w in dlg.descendants() if re.match(r'^(?:WindowsForms10\.)?EDIT(?:\.|$)',w.class_name(),re.I)]
            assert len(edits)==1
            edits[0].set_edit_text(network)
        dlg.child_window(title='اعمال تنظیم شبکه').wrapper_object().post_message(0x00F5)
        error=app.window(title='تغییر شبکه انجام نشد')
        deadline=time.monotonic()+210
        while time.monotonic()<deadline:
            if error.exists(timeout=.2):
                if not expect_error:
                    raise RuntimeError('LAN application rejected: '+str([x.window_text()[:250] for x in error.descendants() if x.class_name()=='Static']))
                return
            if not dlg.exists(timeout=.2):
                assert not expect_error,'invalid LAN policy accepted'
                return
            time.sleep(.5)
        raise TimeoutError('LAN dialog did not finish')
    finally:
        if app.is_process_running():app.kill()

created=False
try:
    assert not current_rules(),'existing owned rules on runner'
    data=ns['run_mode']('install','نصب جدید')
    created=True
    assert data['endpoints']['local_web']['port']==port
    ns['query']('CREATE DATABASE sokna_qa_preserve; CREATE TABLE sokna_qa_preserve.marker (value INT NOT NULL); INSERT INTO sokna_qa_preserve.marker VALUES (20261205)')
    web=root/'Web'
    with zipfile.ZipFile(web_zip) as z:
        assert z.testzip() is None
        for n in z.namelist(): assert (web/n).resolve().is_relative_to(web.resolve())
        z.extractall(web)
    session=opener()
    def api(action,body=None):
        code,raw,_=request(session,origin+'/setup/api.php?action='+action,body)
        assert code==200
        return json.loads(raw)
    status=api('status')
    assert status['success'] and status['preflight']['ok'] and status['setup']['state']=='new'
    admin=secrets.token_urlsafe(24)
    pwd=ns['password']
    body=dict(csrf=status['csrf'],data_dir=str(root/'Data'),db=dict(host='127.0.0.1',port='3306',name='sokna_ci_lan_109',user='root',password=pwd,**{'pass':pwd}),create_database=True,admin_user='ci-admin',admin_password=admin,cafe_name='DISPOSABLE LAN CI',table_count=5)
    installed=api('install_new',body)
    assert installed['success'] and installed['state']=='installed' and installed['health']['migrations_applied']==94
    local_probe()
    proof['checks']['exact_108_installed_231hg_loopback']=True
    original=sha(conf)
    set_lan(True,'0.0.0.0/0',expect_error=True)
    assert sha(conf)==original and not current_rules() and not lan_state.exists()
    local_probe()
    proof['checks']['invalid_public_range_rejected_no_changes']=True
    # Do NOT reclassify the runner's NIC or change its global firewall policy.
    interfaces=json.loads(ps("$p=@(Get-NetConnectionProfile|Where-Object NetworkCategory -eq Private); @(Get-NetIPAddress -AddressFamily IPv4|Where-Object {$_.InterfaceIndex -in $p.InterfaceIndex}|Select-Object IPAddress,PrefixLength)|ConvertTo-Json -AsArray"))
    choices=[]
    for row in interfaces:
        ip=ipaddress.IPv4Address(row['IPAddress'])
        if int(row['PrefixLength'])<=30 and any(ip in ipaddress.IPv4Network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
            choices.append((str(ip),str(ipaddress.IPv4Network(f'{ip}/30',strict=False))))
    if not choices:
        set_lan(True,'192.168.254.0/24',expect_error=True)
        local_probe()
        assert 'Listen 127.0.0.1:'+str(port) in conf.read_text(encoding='utf-8') and not current_rules()
        proof['checks']['no_private_profile_fail_closed']=True
        proof['status']='PARTIAL_NO_ELIGIBLE_PRIVATE_INTERFACE'
        raise RuntimeError('Positive LAN native check requires an eligible private interface; do not change runner policy.')
    ip,network=choices[0]
    set_lan(True,network)
    assert json.loads(lan_state.read_text())=={'Enabled':True,'Network':network}
    local_probe();lan_probe(ip,admin)
    proof['checks']['exact_native_lan_listener_and_login']=True
    proof['checks']['protected_paths_denied']=True
    proof['checks']['four_scoped_effective_rules']=True
    stable_config=sha(root/'config.php');stable_lock=sha(root/'install.lock')
    ps("Restart-Service SoknaApache -ErrorAction Stop")
    for _ in range(30):
        try: local_probe();break
        except (OSError,AssertionError):time.sleep(1)
    else: raise RuntimeError('restart loopback failed')
    lan_probe(ip,admin)
    proof['checks']['restart_preserved_lan']=True
    ns['exe']=new_exe
    data=ns['run_mode']('repair','تعمیر نصب موجود')
    assert data['endpoints']['local_web']['port']==port
    lan_probe(ip,admin);local_probe()
    assert ns['query']('SELECT value FROM sokna_qa_preserve.marker')=='20261205'
    proof['checks']['repair_preserved_lan_and_db']=True
    # Simulate lost service registration and owned firewall rules ONLY, as
    # already done by the established recovery fixture. No global firewall change.
    ps("Stop-Service SoknaApache,SoknaMariaDB -ErrorAction Stop; sc.exe delete SoknaApache | Out-Null; sc.exe delete SoknaMariaDB | Out-Null; Get-NetFirewallRule -PolicyStore PersistentStore -Group 'SOKNA Local LAN v1' | Remove-NetFirewallRule")
    for _ in range(30):
        if not ns['services']():break
        time.sleep(1)
    assert not ns['services']()
    data=ns['run_mode']('recover','بازیابی بعد از نصب مجدد ویندوز')
    assert data['endpoints']['local_web']['port']==port
    local_probe();lan_probe(ip,admin)
    assert ns['query']('SELECT value FROM sokna_qa_preserve.marker')=='20261205'
    assert sha(root/'config.php')==stable_config and sha(root/'install.lock')==stable_lock
    proof['checks']['recover_restored_lan_and_preserved_data']=True
    set_lan(False,network)
    assert json.loads(lan_state.read_text())=={'Enabled':False,'Network':''}
    assert not current_rules()
    local_probe()
    with socket.socket() as sock:
        sock.settimeout(4)
        assert sock.connect_ex((ip,port))!=0
    proof['checks']['disable_closes_lan_keeps_loopback']=True
    db_listeners=json.loads(ps("@(Get-NetTCPConnection -State Listen -LocalPort 3306|Select-Object LocalAddress)|ConvertTo-Json -AsArray"))
    assert db_listeners and all(ipaddress.ip_address(x['LocalAddress']).is_loopback for x in db_listeners)
    proof['checks']['mariadb_loopback_and_marker_preserved']=True
    proof['status']='PASS_NATIVE_SAME_HOST_LAN_INTERFACE_SCOPE'
finally:
    # Hosted runner only; remove only test-created Apache access and our owned
    # rules. Never adjust Windows firewall profiles or unrelated rules.
    if created:
        try:
            ps("Stop-Service SoknaApache -ErrorAction SilentlyContinue; Get-NetFirewallRule -PolicyStore PersistentStore -Group 'SOKNA Local LAN v1' -ErrorAction SilentlyContinue | Remove-NetFirewallRule")
        except Exception:
            proof['cleanup']='FAILED_OR_INCOMPLETE'
    (evidence/'lan-native-receipt.json').write_text(json.dumps(proof,indent=2),encoding='utf-8')
