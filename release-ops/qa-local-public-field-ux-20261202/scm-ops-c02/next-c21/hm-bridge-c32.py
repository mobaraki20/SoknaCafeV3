"""Disposable localhost HTTPS bridge: exact barriers, synthetic results only. Never sends Web Push."""
import http.server,ssl,json,pathlib,os,sys,threading,time
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
root=pathlib.Path(sys.argv[1]).resolve();assert root.is_relative_to(pathlib.Path(os.environ['RUNNER_TEMP']).resolve());root.mkdir(exist_ok=True)
lock=threading.Lock();counts={}
class Handler(http.server.BaseHTTPRequestHandler):
 def do_POST(self):
  try:
   assert self.path=='/synthetic-bridge' and int(self.headers['Content-Length'])<=65536
   body=json.loads(self.rfile.read(int(self.headers['Content-Length'])));case=body['notification']['title'];assert case.startswith('c32-') and case.replace('-','').isalnum()
   subs=body['subscriptions'];assert subs and all(s['endpoint_url'].startswith('https://endpoint.invalid/') for s in subs)
   with lock: counts[case]=counts.get(case,0)+1;num=counts[case]
   tag=f'{case}-{num}';(root/(tag+'.request')).write_text(json.dumps({'endpoints':[s['endpoint_hash'] for s in subs],'ttl':body['ttl_seconds']}))
   until=time.monotonic()+2.85;release=root/(tag+'.release')
   while not release.exists() and time.monotonic()<until:time.sleep(.01)
   if not release.exists():raise RuntimeError('barrier timeout '+tag)
   action=release.read_text().strip();status=503 if action=='http503' else 200
   code={'gone':410,'accept':201,'retry':429,'http503':503}[action]
   response=json.dumps({'results':[{'endpoint_hash':s['endpoint_hash'],'status_code':code} for s in subs]}).encode()
   self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(response)));self.end_headers();self.wfile.write(response)
   (root/(tag+'.response')).write_text(action)
  except Exception as e:
   (root/'bridge.error').write_text(repr(e));raise
 def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(sys.argv[2],sys.argv[3]);srv.socket=ctx.wrap_socket(srv.socket,server_side=True)
(root/'port').write_text(str(srv.server_address[1]));srv.serve_forever()
