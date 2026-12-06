"""Exact Public 35jw Emergency render evidence only.
No actual Emergency entrypoint, authentication, POST, database, mutation,
or installed host. Use the existing authorized hosted browser workflow.
"""
import hashlib, http.server, json, pathlib, subprocess, sys, tempfile, threading, zipfile
from playwright.sync_api import sync_playwright

H = lambda b: hashlib.sha256(b).hexdigest()
SOURCE_SHA = "61aaf66b1cdcd28ef2d336c9f9a872fac93803d02e0fe5a9ed07b97c5bfced6d"
CLEAN_SHA = "5ef2a8395aae5a1529008a1bfd8edb502dcc8e7b6138d794b140a83d75a5fc3b"
TEMPLATE_SHA = "6e575c738e9f5989f23c4703ba26cac4c1e2beb63020861a83aee728cd29cad7"
FONT_SHA = "4e3fa217d38fdafc1fea4414ceb58ca5e662cf0ab5fa735a8c8c20e8b42cad92"
source, clean, out = map(pathlib.Path, sys.argv[1:])
out.mkdir(parents=True, exist_ok=True)
assert H(source.read_bytes()) == SOURCE_SHA
assert H(clean.read_bytes()) == CLEAN_SHA
checks, images = [], []
def check(label, result):
    if not result:
        raise AssertionError(label)
    checks.append(label)
with tempfile.TemporaryDirectory(prefix="sokna-emergency-render-") as tmp:
    root = pathlib.Path(tmp)
    with zipfile.ZipFile(source) as s, zipfile.ZipFile(clean) as c:
        raw = c.read("emergency-next.php")
        assert H(raw) == TEMPLATE_SHA and s.read("emergency-next.php") == raw
        for n in ("VERSION.txt", "assets/brand/Sokna-AppIcon-256.png", "src/Core/PublicFontRuntime.php"):
            assert c.read(n) == s.read(n) or n == "VERSION.txt"
            (root/n).parent.mkdir(parents=True, exist_ok=True)
            (root/n).write_bytes(c.read(n))
    # Fetch only the exact font pinned by the original runtime. Do not
    # include the font bytes in the QA artifact.
    font = root/"storage/ui-fonts/Vazirmatn-Variable.woff2"
    subprocess.run(["php", "-r", 'require $argv[1]."/src/Core/PublicFontRuntime.php";if(!\\Sokna\\PublicEdge\\Core\\PublicFontRuntime::ensure($argv[1]))exit(1);', str(root)], check=True)
    assert H(font.read_bytes()) == FONT_SHA
    code = raw.decode("utf-8")
    helpers = code[code.index("function g39_e("):code.index("function g39_json(")]
    start = code.index("    $staged=is_array($snap")
    end = code.index("</html>", start)+len("</html>")
    template = code[start:end]
    assert template.count("<!doctype html>") == 1
    assert "g39_csrf()" in template and "g39_https()" in template
    # Exact admission and markup, display-only fixtures. No entrypoint or
    # action handler is copied; the test server permits only static GET.
    prefix = """<?php
    $root=__DIR__;
    $case=$argv[1];
    $version=trim(file_get_contents($root.'/VERSION.txt'));
    $db='ready';$forwardBridgeAvailable=true;
    $notice=$error=$errorCode=$oneTimeCode='';$logs=[];
    $cspNonce='synthetic-render-only';
    $snap=['staged'=>['version'=>$version,'staged_at'=>'2026-12-06T00:00:00Z'],
           'current_version'=>$version,'active_version'=>$version,
           'managed_tree_matches_expected'=>true,'managed_tree_sha256'=>str_repeat('a',64)];
    if($case==='release_pending'){$snap['maintenance_release_pending']=true;$snap['staged']=null;}
    function g39_csrf():string{return 'synthetic-display-only';}
    function g39_https():bool{return true;}
    """
    fixture=root/"render-fixture.php"
    fixture.write_text(prefix+helpers+template, encoding="utf-8")
    for case in ("ready", "release_pending"):
        result=subprocess.run(["php",str(fixture),case],capture_output=True,check=True)
        assert not result.stderr, result.stderr.decode(errors="replace")
        (root/(case+".html")).write_bytes(result.stdout)
    class Static(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            path=self.path.split("?",1)[0]
            choices={"/ready.html":(root/"ready.html","text/html; charset=utf-8"),
                     "/release_pending.html":(root/"release_pending.html","text/html; charset=utf-8"),
                     "/font.php":(font,"font/woff2")}
            if path not in choices:
                self.send_error(404);return
            p,mime=choices[path]
            self.send_response(200);self.send_header("Content-Type",mime);self.end_headers()
            self.wfile.write(p.read_bytes())
        def do_POST(self): self.send_error(405)
        def log_message(self,*args): pass
    server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Static)
    t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            for case in ("ready","release_pending"):
                for width,height in ((1280,900),(390,844)):
                    label=f"{case}-{width}"
                    context=browser.new_context(viewport={"width":width,"height":height},service_workers="block")
                    page=context.new_page()
                    errs=[]
                    page.on("pageerror",lambda e: errs.append(str(e)))
                    page.goto(f"http://127.0.0.1:{server.server_port}/{case}.html",wait_until="networkidle")
                    page.evaluate("document.fonts.ready")
                    check(label+":font",page.evaluate("document.fonts.check('14px Vazirmatn') && [...document.fonts].some(f=>f.family==='Vazirmatn'&&f.status==='loaded')"))
                    details=page.locator("details").filter(has=page.locator("summary",has_text="نصب، ترمیم و بازیابی"))
                    details.locator("summary").first.click()
                    stage=page.locator("form[action='?action=stage'] button[type=submit]")
                    activate=page.locator("form[action='?action=activate'] button")
                    commit=page.locator("form[action='?action=commit'] button")
                    check(label+":stage_activate_commit",stage.is_enabled()==(case=="ready") and activate.is_enabled()==(case=="ready") and commit.count()==int(case=="release_pending") and (case=="ready" or commit.is_enabled()))
                    check(label+":legacy_disabled",page.locator("form[action='?action=repair'] button").is_disabled() and page.locator("form[action='?action=rollback'] button").is_disabled())
                    check(label+":rtl",page.locator("html").get_attribute("dir")=="rtl")
                    check(label+":viewport",page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"))
                    check(label+":no_script_error",not errs)
                    image=out/(label+".png")
                    page.screenshot(path=str(image),full_page=True,animations="disabled")
                    images.append({"file":image.name,"sha256":H(image.read_bytes())})
                    context.close()
            browser.close()
    finally:server.shutdown();server.server_close();t.join()
    (out/"receipt.json").write_text(json.dumps({"status":"PASS_RENDERED_EMERGENCY_VISUAL_SCOPE","source_sha256":SOURCE_SHA,"clean_sha256":CLEAN_SHA,"template_sha256":TEMPLATE_SHA,"font_sha256":FONT_SHA,"checks":checks,"images":images,"actual_authentication":False,"actual_database":False,"actual_mutation":False,"field_acceptance":False,"production_authorized":False},indent=2))
