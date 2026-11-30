#!/usr/bin/env python3
"""Narrow source-bound browser evidence. Does not close REG-003 or certify a host."""
import hashlib,json,mimetypes,os,pathlib,subprocess,sys,zipfile
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
SOURCE="d516163f3092f8f2cca25befbf8a4e83f55eebc0def862a05311ada0bf92f5b5"
def need(x,msg):
    if not x:raise AssertionError(msg)
def main():
    src=P(sys.argv[1]);out=P(sys.argv[2]);comp=sys.argv[3]
    need(os.environ.get("GITHUB_ACTIONS")=="true" and H(src.read_bytes())==SOURCE,"pinned source")
    need(comp in ("local","public"),"component")
    out.mkdir(parents=True,exist_ok=False)
    prefix="source/"+comp+"/"; tree={}
    with zipfile.ZipFile(src) as z:
        need(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),"zip")
        for n in z.namelist():
            if not n.startswith(prefix):continue
            k=n[len(prefix):];need(k and not P(k).is_absolute() and ".." not in P(k).parts and "\\" not in k,"path")
            tree[k]=z.read(n)
    need(len(tree)==(627 if comp=="local" else 259),"file count")
    source_root=out.parent/("source-"+comp)
    for k,v in tree.items():
        p=source_root/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
    prefix="public/" if comp=="local" else ""
    common=["assets/scds/tokens.css","assets/scds/components.css",prefix+"assets/product-ui.css",prefix+"assets/ui-dialogs.js"]
    guest=[prefix+"assets/scds/guest.js",prefix+"assets/scds/guest.css","src/Domain/GuestLan/GuestLanPageRenderer.php" if comp=="local" else "src/Guest/GuestPageRenderer.php"]
    if comp=="public": guest.append("assets/scds/guest-contract.css")
    receipt={"status":"INCOMPLETE","source_sha256":SOURCE,"component":comp,"asset_hashes":{k:H(tree[k]) for k in common+guest},"cases":[],"all_required_ui_issues_covered":False,"field_host_tested":False,"production_authorized":False,"scope":"actual CSS/JS and renderer on synthetic inputs; no real keyboard, no real order submission"}
    def record(page,case,w,fn):
        row={"case":case,"width":w}
        try:
            row["checks"]=fn();row["status"]="PASS"
        except Exception as e:
            row["status"]="FAIL";row["error"]=str(e)[:1500]
        try:
            p=out/(case+"-"+str(w)+".png");page.screenshot(path=str(p),animations="disabled",timeout=6000)
            row["screenshot"]={"file":p.name,"sha256":H(p.read_bytes())}
        except Exception as e:row["status"]="FAIL";row["screenshot_error"]=str(e)[:500]
        receipt["cases"].append(row)
        (out/"receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n")
        print(comp,case,w,row["status"],row.get("error",""),flush=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,args=["--no-sandbox","--disable-dev-shm-usage"])
        for w in (320,390,430,1280):
            ctx=browser.new_context(viewport={"width":w,"height":800},locale="fa-IR")
            page=ctx.new_page();page.set_default_timeout(5000);page.route("**/*",lambda r:r.abort())
            def dialog():
                page.set_content('<html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'+''.join("<style>"+tree[k].decode()+"</style>" for k in common[:3])+'<main style="min-height:1800px;padding:20px"><button id="open" class="sc-button">آزمایش تأیید</button><div id="feedback"></div></main></html>',wait_until="domcontentloaded")
                page.add_script_tag(content=tree[common[3]].decode());page.locator("#open").focus()
                page.evaluate("()=>{window.result=null;void SoknaUI.confirm('تأیید به‌روزرسانی','آیا عملیات آزمایشی ادامه پیدا کند؟',true).then(v=>window.result=v)}")
                d=page.locator("dialog[open]");d.wait_for();page.wait_for_function("document.activeElement?.value==='cancel'")
                a=d.evaluate("""d=>{const s=getComputedStyle(d),b=d.getBoundingClientRect();return {radii:[s.borderTopLeftRadius,s.borderTopRightRadius,s.borderBottomLeftRadius,s.borderBottomRightRadius],left:b.left,right:b.right,focus:document.activeElement?.value,rtl:s.direction==='rtl'}}""")
                need(len(set(a["radii"]))==1 and float(a["radii"][0].replace("px",""))>0,a)
                need(a["left"]>=-1 and a["right"]<=w+1 and a["focus"]=="cancel" and a["rtl"],a)
                a["duplicate_cancelled"]=page.evaluate("SoknaUI.confirm('duplicate','',true)")
                need(a["duplicate_cancelled"] is False,"duplicate")
                return a
            record(page,"REG001-dialog",w,dialog)
            def toast():
                a=page.evaluate("""()=>{const text='SQLSTATE[HY000]: synthetic error';let a=SoknaUI.toast(text,{tone:'danger',duration:0,key:'qa-err'});let b=SoknaUI.toast(text,{tone:'danger',duration:0,key:'qa-err'});let c=SoknaUI.toast('عملیات موفق',{tone:'success',duration:0});let f=SoknaUI.feedback('#feedback','HTTP 403',{tone:'danger'});return {deduped:a===b,priority:a===c,topLayer:!!a.closest('dialog[open]'),rawHidden:!a.textContent.includes('SQLSTATE'),count:document.querySelectorAll('dialog[open] .sc-toast').length,feedback:f.textContent,feedbackRole:f.getAttribute('role'),business:SoknaUI.errorText(new Error('موجودی کافی نیست')),abort:SoknaUI.errorText({name:'AbortError'}),network:SoknaUI.errorText(new Error('Failed to fetch'))}}""")
                need(all(a[k] for k in ("deduped","priority","topLayer","rawHidden")) and a["count"]==1,a)
                need(a["feedback"]=="برای این عملیات دسترسی لازم را ندارید." and a["feedbackRole"]=="alert" and a["business"]=="موجودی کافی نیست" and a["abort"]=="" and "ارتباط" in a["network"],a)
                return a
            record(page,"N06-R146-toast",w,toast)
            def close():
                page.keyboard.press("Escape");page.wait_for_function("window.result===false")
                page.wait_for_function("document.activeElement.id==='open'")
                need(page.locator("dialog[open]").count()==0,"dialog not closed")
                return {"cancel":True,"focusRestored":True}
            record(page,"REG001-close",w,close)
            ctx.close()
        for w in (320,390,430):
            ctx=browser.new_context(viewport={"width":w,"height":800},locale="fa-IR",is_mobile=True,has_touch=True)
            page=ctx.new_page();page.set_default_timeout(5000)
            fixture=P(__file__).with_name("qa_a23_55_reg003_guest_fixture.php")
            try:
                html=subprocess.check_output(["php",str(fixture),str(source_root),comp],timeout=15,stderr=subprocess.STDOUT)
            except subprocess.CalledProcessError as e:
                receipt["cases"].append({"case":"renderer","width":w,"status":"FAIL","error":e.output.decode(errors="replace")[:2000]});ctx.close();continue
            def route(r):
                u=urlparse(r.request.url)
                if u.hostname!="qa.invalid":return r.abort()
                if u.path=="/fixture":return r.fulfill(body=html,content_type="text/html; charset=utf-8")
                k=u.path.lstrip("/")
                for key in (prefix+k,k):
                    if key in tree and k.startswith("assets/"):return r.fulfill(body=tree[key],content_type=mimetypes.guess_type(k)[0] or "application/octet-stream")
                return r.fulfill(status=404,body="")
            page.route("**/*",route)
            def search():
                page.goto("http://qa.invalid/fixture",wait_until="domcontentloaded")
                page.locator("[data-sg-search]").fill("بستنی")
                page.wait_for_function("document.querySelectorAll('.sg-search-result-card').length===4")
                page.evaluate("""()=>{const vv=window.visualViewport;Object.defineProperty(vv,'height',{configurable:true,value:400});vv.dispatchEvent(new Event('resize'));}""")
                page.wait_for_function("document.querySelector('[data-sg-app]').classList.contains('sg-keyboard-open')")
                last=page.locator(".sg-search-result-card").last;last.scroll_into_view_if_needed()
                need(last.is_visible(),"last result hidden")
                a=page.evaluate("""()=>({count:document.querySelectorAll('.sg-search-result-card').length,keyboard:document.querySelector('[data-sg-app]').classList.contains('sg-keyboard-open'),recentHidden:[...document.querySelectorAll('.sg-recent-orders')].every(e=>getComputedStyle(e).display==='none'||e.hidden),overflow:document.documentElement.scrollWidth>innerWidth+1})""")
                need(a["count"]==4 and a["keyboard"] and a["recentHidden"] and not a["overflow"],a)
                return a
            record(page,"N01-N04-R142-search",w,search)
            def reset():
                page.locator("[data-sg-search]").fill("ناموجودآزمایشی")
                p=page.locator(".sg-search-empty-reset");p.scroll_into_view_if_needed();need(p.is_visible(),"reset not visible");p.click()
                page.wait_for_function("!document.querySelector('[data-sg-app]').classList.contains('sg-search-active')")
                need(page.locator("[data-sg-search]").input_value()=="","search not cleared")
                return {"emptyResetClickable":True,"searchCleared":True}
            record(page,"N02-R142-reset",w,reset)
            ctx.close()
        browser.close()
    receipt["status"]="PASS_NARROW_SOURCE_BEHAVIOR" if all(r["status"]=="PASS" for r in receipt["cases"]) else "BLOCKED_NARROW_SOURCE_BEHAVIOR"
    (out/"receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n")
    return 0 if receipt["status"].startswith("PASS") else 1
if __name__=="__main__":sys.exit(main())
