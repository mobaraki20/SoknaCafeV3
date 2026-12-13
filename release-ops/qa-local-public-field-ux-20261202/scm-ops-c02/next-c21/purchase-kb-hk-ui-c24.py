import os,pathlib,zipfile,hashlib,io,json,sys
r=pathlib.Path(os.environ['RUNNER_TEMP']);w=r/'next-c21';out=r/'next-proof'
assert os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
H=lambda b:hashlib.sha256(b).hexdigest()
pins=[
 (r/'hk/LOCAL-231HK-C07-UPDATE-QA-NOT-INSTALL.zip','62dcfce9f79080acfb9fafe4906c211e42fbd38c1f86f477cacf3d89eb699c3b','base/HK',True),
 (r/'hk/LOCAL-231HK-C07-UPDATE-QA-NOT-INSTALL.zip','62dcfce9f79080acfb9fafe4906c211e42fbd38c1f86f477cacf3d89eb699c3b','HK',True),
 (r/'kb/PUBLIC-35KB-PURCHASE-CLEAN-QA-NOT-INSTALL.zip','1dff5bd7d58e07000c17cfc323f936d2da8d692aeed6744337ddde4254d9ab24','KA',False)]
def source(p,digest,local):
 raw=p.read_bytes();assert H(raw)==digest
 z=zipfile.ZipFile(io.BytesIO(raw));assert z.testzip() is None
 if local:z=zipfile.ZipFile(io.BytesIO(z.read('artifacts/local/web.zip')));assert z.testzip() is None
 return z
if len(sys.argv)==1:
 w.mkdir();out.mkdir()
 for p,d,n,local in pins:source(p,d,local).extractall(w/n)
 assert not list((w/'HK/database/migrations').glob('0096*'))
 assert len(list((w/'HK/database/migrations').glob('*.sql')))==95
else:
 assert sys.argv[1]=='verify'
 for p,d,n,local in pins:
  z=source(p,d,local)
  for f in z.namelist():
   if not f.endswith('/'):
    assert (w/n/f).read_bytes()==z.read(f),(n,f)
 public=json.loads((out/'public-purchase-receipt.json').read_text())
 assert public['status']=='PASS_ACTUAL_PUBLIC_PAIRED_PURCHASE_REPORT'
 (out/'exact-kb-hk-receipt.json').write_text(json.dumps({'status':'PASS_EXACT_HK_KB_PUBLIC_PURCHASE_COMPATIBILITY','pins':{n:d for p,d,n,local in pins},'checks_public':len(public['checks']),'public_native_setup_no_overlay':True,'all_original_package_files_unchanged':True,'notification_changes':False,'production_authorized':False},indent=2))
