import hashlib,io,os,pathlib,zipfile,json
P=pathlib.Path;r=P(os.environ['RUNNER_TEMP']);H=lambda b:hashlib.sha256(b).hexdigest()
combo=os.environ['COMBO'];l,p=combo.split('-');assert (l,p) in [('hh','jy'),('hj','jx'),('hj','jy')]
L={'hh':('hh/LOCAL-231HH-N08-CONTROLLED-UNIVERSAL-INSTALLABLE.zip','c82eb662b05ec096b6151fdc4e116927aa20eb7a417df514ea57b080acd18e4b'),'hj':('hj/LOCAL-231HJ-SCM-OPS-C03-QA-NOT-INSTALL.zip','9da92a414b104ece3c14830c21c325d86c5ecc50064deef315556f68bde4a498')}
U={'jx':('jx/PUBLIC-35JX-CLEAN-QA-NOT-INSTALL.zip','080d62d0288afa345754bd891a0f356b437bf8839bd1c1949a2b7cebc5756cae'),'jy':('jy/PUBLIC-35JY-SCM-OPS-C03-CLEAN-QA-NOT-INSTALL.zip','d642343d499305c01dc1a09eb34f4592575a43f73c239f89400964a649c20456')}
def get(row):
 raw=(r/row[0]).read_bytes();assert H(raw)==row[1];return raw
def unzip(raw,d):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  assert all(not P(n).is_absolute() and '..' not in P(n).parts and '\\' not in n for n in z.namelist())
  z.extractall(d)
w=r/'ops';w.mkdir();(r/'proof').mkdir()
with zipfile.ZipFile(io.BytesIO(get(L[l]))) as z:
 unzip(z.read('artifacts/local/web.zip'),w/'local')
unzip(get(U[p]),w/'public')
(r/'proof/identity.json').write_text(json.dumps({'combo':combo,'local_sha256':L[l][1],'public_sha256':U[p][1],'local_version':(w/'local/VERSION.txt').read_text().strip(),'public_version':(w/'public/VERSION.txt').read_text().strip(),'disposable_only':True,'production_authorized':False},indent=2))
