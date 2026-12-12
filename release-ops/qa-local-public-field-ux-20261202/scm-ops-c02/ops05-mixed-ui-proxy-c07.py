import hashlib,http.client,http.server,json,socket
# This disposable proxy only connects to the exact local synthetic House endpoint.
class Proxy(http.server.BaseHTTPRequestHandler):
 dropped=False
 first_hash=None
 first_identity=None
 def relay(self):
  body=self.rfile.read(int(self.headers.get('Content-Length',0))) if self.command=='POST' else None
  c=http.client.HTTPConnection('127.0.0.1',18888,timeout=12)
  try:
   c.request(self.command,self.path,body=body,headers={'Authorization':self.headers.get('Authorization',''),'Content-Type':self.headers.get('Content-Type','application/json')})
   resp=c.getresponse();data=resp.read()
   if self.command=='POST' and 'action=charge' in self.path:
    digest=hashlib.sha256(body).hexdigest()
    result=json.loads(data)
    if not Proxy.dropped and resp.status==200 and result.get('ok') is True:
     Proxy.dropped=True;Proxy.first_hash=digest;Proxy.first_identity=json.loads(body)['external_order_id']
     print('COMMIT_ACK_DROPPED body_sha256='+digest,flush=True)
     self.connection.shutdown(socket.SHUT_RDWR);self.connection.close();self.close_connection=True;return
    if Proxy.dropped and json.loads(body)['external_order_id']==Proxy.first_identity:
     assert digest==Proxy.first_hash,'request bytes changed on replay'
     print('EXACT_REPLAY body_sha256='+digest+' idempotent='+str(result.get('idempotent')),flush=True)
   self.send_response(resp.status)
   self.send_header('Content-Type','application/json')
   self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
  finally:c.close()
 do_GET=relay
 do_POST=relay
http.server.HTTPServer(('127.0.0.1',18889),Proxy).serve_forever()
