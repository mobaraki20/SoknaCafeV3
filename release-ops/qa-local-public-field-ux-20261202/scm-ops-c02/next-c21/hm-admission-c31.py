"""Admission of exact HL and HM, not composition or delivery."""
import hashlib,io,json,os,pathlib,zipfile
r=pathlib.Path(os.environ["RUNNER_TEMP"])
assert os.environ["RUNNER_ENVIRONMENT"]=="github-hosted" and os.environ["GITHUB_ACTIONS"]=="true"
work=r/"next-c21"
out=r/"next-proof";out.mkdir()
def sha(b):return hashlib.sha256(b).hexdigest()
def unpack(name,path,outer,web,dest):
 raw=(r/name/path).read_bytes();assert sha(raw)==outer
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  assert z.testzip() is None
  b=z.read("artifacts/local/web.zip")
  assert sha(b)==web
  m=json.loads(z.read("release-set.json"))
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  assert z.testzip() is None
  assert all(not pathlib.PurePosixPath(n).is_absolute() and ".." not in pathlib.PurePosixPath(n).parts for n in z.namelist())
  z.extractall(dest)
 return m
# HK is the legacy directory convention of next-db-setup.php, not the package identity.
hl=unpack("hl","LOCAL-231HL-PURCHASE-QA-NOT-INSTALL.zip","ae83d160bdd546a7a94f9e61f39546248fc70cfea137b4a7a3b33bd6e8270792","e3b2ae86171a9174e9fc51d4159902d60dd514e2337571002257f6f51c95b20d",work/"base/HK")
hm=unpack("hm","LOCAL-231HM-NOTIFICATION-QA-NOT-INSTALL.zip","a5442f8bec5dc02ceadb44fd9cef9b9991346ebe853bcd7ecf6458293b22dfa9","5e74bfca513fd06b98b1289e4a249b829157539fae656e286e94d627aa16ae63",work/"HK")
assert not hm["for_install"] and not hm["production_pass"]
assert hm["supported_baselines"][0]["local"]==hl["targets"]["local"]
(out/"c31-hm-inputs.json").write_text(json.dumps({"status":"EXACT_INPUTS","source_commit":os.environ["GITHUB_SHA"],"origin":hl["targets"]["local"],"target":hm["targets"]["local"],"production_authorized":False},indent=2))
