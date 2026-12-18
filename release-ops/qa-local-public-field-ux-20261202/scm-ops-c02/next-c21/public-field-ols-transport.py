"""C66: OpenLiteSpeed transport for the existing disposable exact Public transition.
No product patch, no change to vendor image or package, no live deployment.
"""
import json,os,pathlib,subprocess
P=pathlib.Path
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
r=P(os.environ['RUNNER_TEMP']).resolve()
image='litespeedtech/openlitespeed@sha256:6f50ba204e66f1c746dd183f3022340ca912124c414669755db7f4701167f268'
name='sokna-c66-ols-fixture'
meta=r/'c66-ols-environment.json'
def run(*a,**kw):
    return subprocess.run(list(a),check=True,**kw)
def start(root,storage,log):
    root=root.resolve();storage=storage.resolve()
    assert root==r/'transition-web' and storage==r/'transition-private'
    session=r/'c66-ols-sessions';session.mkdir(mode=0o700,exist_ok=True)
    envdir=r/'c66-ols-conf';envdir.mkdir(mode=0o700,exist_ok=True)
    # Model the hosting account's writable private home, outside docroot.
    # Persist across daemon/container restarts, without mounting the runner home.
    ownerhome=r/'c67-ols-owner-home';ownerhome.mkdir(mode=0o700,exist_ok=True)
    assert os.getuid()>0
    conf=f"""serverName sokna-disposable
user QAUSER
group QAGROUP
priority 0
autoRestart 1
enableChroot 0
chrootPath /
inMemBufSize 60M
swappingDir /tmp/lshttpd/swap
disableWebAdmin 1
mime conf/mime.properties
indexFiles index.php, index.html
errorlog logs/error.log {{
  logLevel DEBUG
  debugLevel 0
  enableStderrLog 1
  rollingSize 10M
}}
# Required server-level access log (OLS config test returned exit 2 without it).
accesslog logs/access.log {{
  rollingSize 10M
  keepDays 1
  compressArchive 0
}}
tuning {{
  maxConnections 64
  maxSSLConnections 0
  connTimeout 90
  maxReqBodySize 24M
  maxDynRespSize 24M
}}
# OLS 1.8.4 configSecurity registers EA_CGID only when a security node
# exists. The exact startup log proved cgidSuEXEC failure; initialize the
# normal vendor CGI resource limits, not a bypass of suEXEC.
accessDenyDir {{
  dir /
  dir /etc/*
  dir /dev/*
  dir conf/*
  dir admin/conf/*
}}
CGIRLimit {{
  maxCGIInstances 20
  minUID 11
  minGID 10
  priority 0
  CPUSoftLimit 10
  CPUHardLimit 50
  memSoftLimit 2047M
  memHardLimit 2047M
  procSoftLimit 400
  procHardLimit 450
}}
extProcessor lsphp {{
  type lsapi
  address uds://tmp/lshttpd/sokna-c66-lsphp.sock
  maxConns 8
  env HOME={ownerhome}
  env PHP_LSAPI_CHILDREN=8
  env LSAPI_AVOID_FORK=200M
  initTimeout 60
  retryTimeout 0
  persistConn 1
  respBuffer 0
  autoStart 1
  path /usr/local/lsws/lsphp83/bin/lsphp
  backlog 32
  instances 1
  priority 0
  memSoftLimit 0
  memHardLimit 0
  procSoftLimit 1400
  procHardLimit 1500
}}
scriptHandler {{
  add lsapi:lsphp php
}}
virtualHost Fixture {{
  vhRoot {root}/
  allowSymbolLink 0
  enableScript 1
  restrained 1
  setUIDMode 0
  chrootMode 0
  configFile /usr/local/lsws/conf/sokna-c66-vh.conf
}}
listener Fixture {{
  address 127.0.0.1:18080
  secure 0
  map Fixture *
}}
"""
    vh=f"""docRoot {root}/
index {{
  useServer 0
  indexFiles index.php, index.html
  autoIndex 0
}}
context / {{
  location {root}/
  allowBrowse 1
  rewrite {{
    RewriteFile .htaccess
  }}
}}
rewrite {{
  enable 1
  autoLoadHtaccess 1
  logLevel 0
}}
phpIniOverride {{
  php_admin_value upload_max_filesize 16M
  php_admin_value post_max_size 24M
  php_admin_value session.save_path {session}
  php_admin_flag display_errors Off
  php_admin_flag opcache.enable Off
}}
"""
    (envdir/'httpd.conf').write_text(conf)
    (envdir/'vh.conf').write_text(vh)
    # Align file ownership to the runner for exact archive and DB restore witnesses.
    # Only the disposable container is mutated; no host accounts or services.
    boot="""set -euo pipefail
uid="$1"; gid="$2"
group="$(getent group "$gid" | cut -d: -f1 || true)"
if [ -z "$group" ]; then group=soknaqa; groupadd -g "$gid" "$group"; fi
user="$(getent passwd "$uid" | cut -d: -f1 || true)"
if [ -z "$user" ]; then user=soknaqa; useradd -M -u "$uid" -g "$gid" -s /usr/sbin/nologin "$user"; fi
sed -e "s/QAUSER/$user/g" -e "s/QAGROUP/$group/g" /qa-conf/httpd.conf >/usr/local/lsws/conf/httpd_config.conf
cp /qa-conf/vh.conf /usr/local/lsws/conf/sokna-c66-vh.conf
mkdir -p /tmp/lshttpd/swap
chown "$uid:$gid" /tmp/lshttpd/swap
chmod 0700 /tmp/lshttpd/swap
printf 'C67_CONFIG_TEST_BEGIN\n'
set +e
/usr/local/lsws/bin/openlitespeed -t
test_rc=$?
set -e
printf 'C67_CONFIG_TEST_EXIT=%s\n' "$test_rc"
if [ "$test_rc" -ne 0 ]; then exit "$test_rc"; fi
printf 'C67_SERVICE_START_BEGIN\n'
set +e
/usr/local/lsws/bin/lswsctrl start
start_rc=$?
set -e
printf 'C67_SERVICE_START_EXIT=%s\n' "$start_rc"
if [ "$start_rc" -ne 0 ]; then exit "$start_rc"; fi
/usr/local/lsws/bin/lswsctrl status || true
trap '/usr/local/lsws/bin/lswsctrl stop || true; exit 0' TERM INT
# Keep the disposable container attached; report only initial server status.
if [ ! -f /usr/local/lsws/logs/lshttpd.pid ]; then /usr/local/lsws/bin/lswsctrl status || true; fi
while :; do sleep 1; done
"""
    # Pull once before startup and resolve the immutable content identity for this run.
    if not meta.exists():
        run('docker','pull',image,stdout=log,stderr=log)
        inspect=json.loads(subprocess.check_output(['docker','image','inspect',image]))[0]
        iid=inspect['Id'];assert iid.startswith('sha256:')
        version=subprocess.check_output(['docker','run','--rm','--network','none','--entrypoint','/usr/local/lsws/bin/openlitespeed',iid,'-v'],stderr=subprocess.STDOUT,text=True).strip()
        php=subprocess.check_output(['docker','run','--rm','--network','none','--entrypoint','/usr/local/lsws/lsphp83/bin/php',iid,'-r','echo PHP_VERSION;'],text=True).strip()
        assert '1.8.4' in version and php.startswith('8.3.')
        meta.write_text(json.dumps({'server':'OpenLiteSpeed','server_version':version,'php':php,'image_id':iid,'repo_digests':inspect.get('RepoDigests',[]),'enterprise_cpanel':False,'fixture_only':True,'listener':'127.0.0.1:18080'},indent=2))
    iid=json.loads(meta.read_text())['image_id']
    return subprocess.Popen(['docker','run','--name',name,'--network','host','--entrypoint','/bin/bash','-v',f'{root}:{root}:rw','-v',f'{storage}:{storage}:rw','-v',f'{session}:{session}:rw','-v',f'{ownerhome}:{ownerhome}:rw','-v',f'{envdir}:/qa-conf:ro',iid,'-c',boot,'--',str(os.getuid()),str(os.getgid())],stdout=log,stderr=log)
def diagnostics(proc,probe_status):
    # Before setup only. Collect the precise failure boundary rather than
    # conflating route readiness, LSAPI, config and daemon startup.
    import urllib.request,urllib.error
    result={'fixture_only':True,'probe_http_statuses':probe_status,'docker_client_exit':proc.poll()}
    def capture(args,key):
        q=subprocess.run(args,capture_output=True,text=True,timeout=15)
        result[key]={'exit':q.returncode,'output':(q.stdout+q.stderr)[-10000:]}
    capture(['docker','inspect','--format','{{json .State}}',name],'container_state')
    capture(['docker','logs','--tail','100',name],'container_startup_log')
    capture(['docker','exec',name,'/bin/sh','-c','/usr/local/lsws/bin/lswsctrl status; printf "\\nLISTENER\\n"; awk \'$2 ~ /:46A0$/ && $4 == "0A" {print $2,$4}\' /proc/net/tcp; printf "\\nPHP_LSAPI\\n"; ls -l /usr/local/lsws/lsphp83/bin/lsphp /tmp/lshttpd; printf "\\nOLS_ERROR\\n"; tail -n 60 /usr/local/lsws/logs/error.log; printf "\\nOLS_STDERR\\n"; tail -n 60 /usr/local/lsws/logs/stderr.log; printf "\\nWORKERS\\n"; ps -eo uid,gid,pid,comm | grep -E "litespeed|lshttpd|lsphp" || true'],'runtime_status')
    probes={}
    for path in ['/index.php','/__sokna_route_probe__','/setup/api.php?action=status']:
        try:
            q=urllib.request.Request('http://127.0.0.1:18080'+path)
            try:res=urllib.request.urlopen(q,timeout=4)
            except urllib.error.HTTPError as e:res=e
            with res:
                data=res.read(32768)
                # No response body or cookies in the receipt.
                probes[path]={'status':res.status,'server':res.headers.get('Server'),'route_probe':res.headers.get('X-Sokna-Route-Probe'),'content_type':res.headers.get('Content-Type'),'body_sha256':__import__('hashlib').sha256(data).hexdigest()}
        except OSError as e:probes[path]={'error_type':type(e).__name__}
    result['independent_http_probes']=probes
    return result
def stop(proc):
    subprocess.run(['docker','stop','-t','10',name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    if proc is not None and proc.poll() is None:proc.wait(timeout=20)
    subprocess.run(['docker','rm',name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
