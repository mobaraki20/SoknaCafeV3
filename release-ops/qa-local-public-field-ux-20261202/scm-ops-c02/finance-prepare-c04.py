import pathlib,hashlib,io,os,zipfile,subprocess
P=pathlib.Path;r=P(os.environ['RUNNER_TEMP']); here=P(__file__).parent
H=lambda b:hashlib.sha256(b).hexdigest()
if os.environ.get('SCM_OPS_C07_INTEGRATED')=='YES':
 raw=(r/'hj/LOCAL-231HJ-CONTROLLED-HH-N08-UPDATE.zip').read_bytes()
 assert H(raw)=='d61aa714801a16e2fe2f92a87b64fde8ff58c4efcd37a82708771dce0bb8da99'
else:
 raw=(r/'hj/LOCAL-231HJ-SCM-OPS-C03-QA-NOT-INSTALL.zip').read_bytes()
 assert H(raw)=='9da92a414b104ece3c14830c21c325d86c5ecc50064deef315556f68bde4a498'
w=r/'ops';w.mkdir();(r/'proof').mkdir()
with zipfile.ZipFile(io.BytesIO(raw)) as z:
 assert z.testzip() is None
 web=z.read('artifacts/local/web.zip')
assert H(web)=='5c4855a850ff5f143b51d71f088e358837ed73930562d5806f5a165d87bad4c4'
with zipfile.ZipFile(io.BytesIO(web)) as z:
 assert z.testzip() is None
 assert all(not P(n).is_absolute() and '..' not in P(n).parts for n in z.namelist())
 z.extractall(w/'local')
local=w/'local'
subprocess.run(['patch','--batch','--forward','--fuzz=0','-p1','-i',str((here/'finance-source.patch').resolve())],cwd=local,check=True)
p=local/'src/Domain/Reporting/ReportingService.php';s=p.read_text()
old="if($selected!==[]&&!in_array($group,$selected,true))continue;"
new="if($selected!==[]&&!in_array($group,$selected,true)&&!($group==='mixed'&&array_intersect($members,$selected)))continue;"
assert s.count(old)==1;s=s.replace(old,new)
s=s.replace("selected explicitly, never charged to each member station.","included once for selected members, never charged to each member station.")
p.write_text(s)
# The Local-only report entry reuses the established shell and role gate.
p=local/'public/reports/department.php';assert not p.exists();p.write_bytes((here/'department-c04.php').read_bytes())
p=local/'public/reports/index.php';s=p.read_text();anchor="    require dirname(__DIR__,2).'/resources/shared-staff-ui/reports-workspace.php';"
assert s.count(anchor)==1
p.write_text(s.replace(anchor,"    echo '<p><a class=\"sc-button sc-button--secondary\" href=\"'.htmlspecialchars(\\Sokna\\Local\\UI\\LocalUrl::path('/reports/department.php'),ENT_QUOTES,'UTF-8').'\">فروش به تفکیک بخش</a></p>';\n"+anchor))
print('PASS exact HJ base, separate financial candidate overlay (no urgent ZIP rebuilt)')
