"""Reproducible CI test: separate HTTP workers, real DB, actual backup provider primitives.
Not a product route coverage result or release authorization.
"""
import concurrent.futures as cf
import json, os, pathlib, signal, subprocess, time, urllib.request, urllib.error
r=pathlib.Path(os.environ['RUNNER_TEMP'])
d=r/'drain-private'
script=pathlib.Path(__file__).with_name('test_http_drain.php').resolve()
php='/usr/bin/php8.3'
subprocess.run([php,str(script),'prepare'],check=True)
proof=r/'drain-proof';proof.mkdir()
url='http://127.0.0.1:18094'
def req(path,method='GET'):
    q=urllib.request.Request(url+path,data=b'' if method=='POST' else None,method=method)
    try:
        with urllib.request.urlopen(q,timeout=22) as resp:return resp.status,json.load(resp)
    except urllib.error.HTTPError as e:return e.code,json.load(e)
def wait_file(name):
    for _ in range(500):
        if (d/name).is_file():return
        time.sleep(.02)
    raise RuntimeError('barrier '+name)
def assert_ok(value):
    assert value[0]==200 and value[1].get('ok') is True,value
    return value[1]
def denied(path,method):
    v=req(path,method)
    assert v==(503,{'ok':False,'error':'write_gate_maintenance'}),v
with (proof/'server.log').open('w') as log:
    p=subprocess.Popen([php,'-S','127.0.0.1:18094',str(script)],env={**os.environ,'PHP_CLI_SERVER_WORKERS':'4'},stdout=log,stderr=log,start_new_session=True)
    try:
        for _ in range(100):
            try:
                assert_ok(req('/health'));break
            except OSError:time.sleep(.1)
        else:raise RuntimeError('loopback HTTP unavailable')
        assert_ok(req('/writer?label=before','POST'))
        with cf.ThreadPoolExecutor(max_workers=2) as pool:
            writer=pool.submit(req,'/writer?label=inflight','POST')
            try:
                wait_file('writer-ready')
                owner=pool.submit(req,'/owner','POST')
                wait_file('drain-started')
                denied('/independent-get?label=blocked-drain','GET')
                assert not (d/'backup-ready').exists() and not owner.done()
                assert assert_ok(req('/audit'))['actions']==['before']
                print('PASS new GET writer refused; uncommitted inflight invisible; owner waits',flush=True)
                (d/'writer-release').touch()
                wr=assert_ok(writer.result(timeout=10))
                wait_file('backup-ready')
                denied('/writer?label=blocked-exclusive','POST')
                assert assert_ok(req('/audit'))['actions']==['before','inflight']
                print('PASS exclusive owner captured committed writer; new POST refused',flush=True)
                (d/'owner-release').touch()
                result=assert_ok(owner.result(timeout=10))
                assert result['pid']!=wr['pid'],result
                assert result['tables']==28 and result['actions']==['before','inflight']
                denied('/independent-get?label=blocked-marker','GET')
                print('PASS independent PHP workers and durable marker continues closing admission',flush=True)
                assert_ok(req('/resume','POST'))
                assert_ok(req('/writer?label=after','POST'))
                assert_ok(req('/independent-get?label=after-get','GET'))
                assert assert_ok(req('/audit'))['actions']==['after','after-get','before','inflight']
                print('PASS owner resume without self-deadlock; GET and POST admitted afterwards',flush=True)
                (proof/'receipt.json').write_text(json.dumps({'scope':'QA_HTTP_FIXTURE_NOT_PRODUCT','production_authorized':False,'independent_workers':True,'tables':28,'backup_sha256':result['sha256'],'actual_product_write_routes_qualified':False,'source_gate_sha256':'cda91365400a7643b419d63ee8dd57f3d24207b1e16cea0d5d357a9905054bed'},indent=2)+'\n')
                print('PASS HTTP_DB_DRAIN_QA_ONLY',flush=True)
            finally:
                (d/'writer-release').touch();(d/'owner-release').touch()
    finally:
        os.killpg(p.pid,signal.SIGTERM)
        p.wait(timeout=10)
