import sys,ssl,http.server,http.client
class Proxy(http.server.BaseHTTPRequestHandler):
 def do_GET(self): self.proxy()
 def do_OPTIONS(self): self.proxy()
 def do_POST(self): self.proxy()
 def log_message(self,*a): pass
 def proxy(self):
  assert self.path.startswith('/lan-staff/api.php?'),self.path
  raw=self.rfile.read(int(self.headers.get('Content-Length','0')))
  headers={k:v for k,v in self.headers.items() if k.lower() not in ('host','connection','accept-encoding','content-length','transfer-encoding')}
  c=http.client.HTTPConnection('127.0.0.1',18765,timeout=30)
  c.request(self.command,self.path,body=raw if self.command=='POST' else None,headers=headers)
  r=c.getresponse();data=r.read();self.send_response(r.status)
  for k,v in r.getheaders():
   if k.lower() not in ('connection','content-length','transfer-encoding','date','server'):self.send_header(k,v)
  self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data);c.close()
server=http.server.ThreadingHTTPServer(('127.0.0.1',18767),Proxy);ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(sys.argv[1],sys.argv[2]);server.socket=ctx.wrap_socket(server.socket,server_side=True);server.serve_forever()
