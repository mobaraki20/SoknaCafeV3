"""Run actual pinned Worker --preview, offline synthetic payloads from exact old/new Local ZIPs."""
import sys,pathlib,zipfile,hashlib,json,subprocess,os
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
OLD='39401bbfd6a470c27d45b181980061431ebff72e4d28baac22fc2e2b6888617c'
NEW='22b65644768b6b29c4020317710468a8b24966f00791fe4864b4d0442d2d3468'
REF='d4bf92845de03dbf781510deb34d313fe7b09724'
def main():
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_OS')=='Windows'
 old,new,worker,agent_root,out=map(P,sys.argv[1:]);assert worker.is_file()
 assert subprocess.check_output(['git','-C',str(agent_root),'rev-parse','HEAD'],text=True).strip()==REF
 out.mkdir(parents=True,exist_ok=False)
 rows={}
 for mode,p,h in [('baseline',old,OLD),('candidate',new,NEW)]:
  assert H(p.read_bytes())==h
  t=out.parent/mode;t.mkdir()
  with zipfile.ZipFile(p) as z:
   assert z.testzip() is None
   for n in ('src/Domain/Printing/PrintException.php','src/Domain/Printing/PrintTemplatePackageService.php'):
    f=t/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(z.read(n))
  target=t/'payloads.json'
  subprocess.run(['php',str(P(__file__).with_name('qa_a23_57_preview_payloads.php')),str(t),mode,str(target)],check=True,timeout=30)
  rows[mode]={r['id']:r for r in json.loads(target.read_text(encoding='utf-8'))}
 assert len(rows['candidate'])==len(rows['baseline'])==8 and rows['candidate'].keys()==rows['baseline'].keys()
 results=[]
 def render(case,label,payload,profile,fmt):
  path=out/f'{case}-{label}.{fmt}';inp=out.parent/f'{case}-{label}.json'
  dpi=profile['dpi'];assert dpi==203
  data=dict(payload_json=json.dumps(payload,ensure_ascii=False,separators=(',',':')),paper_width_mm=profile['paper_width_mm'],printable_width_mm=profile['printable_width_mm'],dpi_x=dpi,dpi_y=dpi,output_path=str(path),output_format=fmt,max_payload_bytes=240000,max_text_characters=100000,max_items=500,max_height_pixels=24000,max_pixel_area=24000000,max_output_bytes=2000000)
  inp.write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
  r=subprocess.run([str(worker),'--preview',str(inp)],capture_output=True,timeout=30)
  assert r.returncode==0,(case,label,r.returncode,r.stderr.decode(errors='replace'))
  m=json.loads(r.stdout);b=path.read_bytes();assert m['success'] and m['output_sha256']==H(b) and m['output_format']==fmt and m['bundled_font']
  assert b.startswith(b'%PDF-' if fmt=='pdf' else b'\x89PNG\r\n\x1a\n') and m['width']>0 and m['height']>0
  return {'file':path.name,'sha256':H(b),'width':m['width'],'height':m['height'],'renderer_version':m['renderer_version'],'font_family':m['font_family']}
 for k,r in rows['candidate'].items():
  b=rows['baseline'][k];assert b['profile']==r['profile']
  a=r['draft'];ref=r['reference'];assert a==ref,(k,'unexpected payload difference')
  oldp=b['draft'].copy();oldp['title']=r['expected_title'];assert oldp==a,(k,'unrelated payload difference')
  oldres=render(k,'baseline',b['draft'],r['profile'],r['format'])
  newres=render(k,'candidate',a,r['profile'],r['format'])
  expected=render(k,'reference',ref,r['profile'],r['format'])
  assert newres['sha256']==expected['sha256'] and oldres['sha256']!=newres['sha256'],k
  results.append({'id':k,'status':'PASS','baseline':oldres,'candidate':newres,'reference':expected})
  (out/'receipt.json').write_text(json.dumps({'status':'PASS' if len(results)==8 else 'INCOMPLETE','source_ref':REF,'old_local_clean_sha256':OLD,'new_local_clean_sha256':NEW,'worker_sha256':H(worker.read_bytes()),'actual_worker_preview_process':True,'physical_printer_tested':False,'installed_agent_binary_tested':False,'production_authorized':False,'cases':results},indent=2),encoding='utf-8')
 print('PASS 8 actual Windows Worker preview parity cases; no spooler or host changes')
if __name__=='__main__':main()
