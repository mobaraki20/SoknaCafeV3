from playwright.sync_api import sync_playwright
import json, os, sys
from pathlib import Path
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_231HB_QA')=='YES'
url='http://127.0.0.1:18080';checks=[]
def ck(name,ok):
 assert ok,name
 checks.append(name);print('PASS',name,flush=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True)
 c=b.new_context(viewport={'width':1366,'height':768})
 anon=b.new_context()
 ck('anonymous_denied',anon.request.get(url+'/ui-preferences/api.php').status==401);anon.close()
 def login(ctx,user,password):
  r=ctx.request.post(url+'/login.php',form={'username':user,'password':password},max_redirects=0);assert r.status in (302,303),r.status
 def page(ctx):
  p=ctx.new_page();p.goto(url+'/account/',wait_until='domcontentloaded');p.locator('[data-toast-pref-form] button').wait_for()
  p.wait_for_function("window.SoknaUI&&window.__SOKNA_UI_PREFERENCES__?.mode==='local'&&!document.querySelector('[data-toast-pref-form] button').disabled")
  return p
 login(c,'qa.admin','Disposable-231hb-only');p=page(c);field=p.locator('[name=toast_routine_enabled]');submit=p.locator('[data-toast-pref-form] button');status=p.locator('[data-toast-pref-status]')
 ck('real_storage',p.evaluate("localStorage.setItem('qa-native','yes');localStorage.getItem('qa-native')")=='yes')
 ck('default_off_and_form_enabled',not field.is_checked() and not submit.is_disabled())
 ck('csrf_rejected',c.request.post(url+'/ui-preferences/api.php',data={'preferences':{'toast_routine_enabled':True}}).status==419)
 p.evaluate("SoknaUI.toast('qa-routine',{routine:true})");ck('routine_suppressed',p.locator('.sc-toast').count()==0)
 p.evaluate("SoknaUI.toast('qa-essential',{tone:'success'})");ck('unclassified_visible',p.locator('.sc-toast').count()==1);p.locator('.sc-toast__close').click()
 field.check();submit.click();p.wait_for_function("window.__SOKNA_UI_PREFERENCES__.values.toast_routine_enabled===true")
 ck('ui_save_confirmed','ذخیره شد' in status.inner_text() and not submit.is_disabled())
 ck('server_persisted',c.request.get(url+'/ui-preferences/api.php').json()['preferences']['toast_routine_enabled'] is True)
 q=page(c);ck('second_tab_real_readback',q.locator('[name=toast_routine_enabled]').is_checked() and q.evaluate("localStorage.getItem('qa-native')")=='yes')
 p.evaluate("SoknaUI.toast('qa-enabled',{routine:true})");ck('enabled_routine_visible',p.locator('.sc-toast').count()==1)
 q.evaluate("document.dispatchEvent(new CustomEvent('sokna:ui-preference-intent',{detail:{key:'theme',value:'light'}}))")
 field.uncheck();submit.click();p.wait_for_function("window.__SOKNA_UI_PREFERENCES__.values.toast_routine_enabled===false");q.wait_for_function("window.__SOKNA_UI_PREFERENCES__.values.theme==='light'")
 prefs=c.request.get(url+'/ui-preferences/api.php').json()['preferences'];ck('both_tab_patches_persisted',prefs['toast_routine_enabled'] is False and prefs['theme']=='light' and prefs['nav_compact'] is True)
 ck('disable_clears_routine',p.locator('.sc-toast').count()==0)
 p.evaluate("SoknaUI.toast('هشدار آزمایشی اول',{tone:'warning',duration:0,routine:true});SoknaUI.toast('خطای آزمایشی',{tone:'danger',duration:0});SoknaUI.toast('هشدار آزمایشی دوم',{tone:'warning',duration:0});SoknaUI.toast('qa-routine',{routine:true})")
 ck('danger_priority','خطای آزمایشی' in p.locator('.sc-toast').inner_text());p.locator('.sc-toast__close').click();p.wait_for_timeout(100);ck('first_warning_preserved','هشدار آزمایشی اول' in p.locator('.sc-toast').inner_text());p.locator('.sc-toast__close').click();p.wait_for_timeout(100);ck('second_warning_preserved','هشدار آزمایشی دوم' in p.locator('.sc-toast').inner_text());p.locator('.sc-toast__close').click()
 p.evaluate("SoknaUI.toast('هشدار آزمایشی کلیک',{tone:'warning',duration:0});let n=document.createElement('button');n.id='qa-hit';n.textContent='hit';n.style.cssText='position:fixed;left:90px;bottom:30px;width:160px;height:30px;z-index:10';n.onclick=()=>window.qaHit=true;document.body.append(n)")
 p.locator('#qa-hit').click(timeout=1500);ck('toast_does_not_intercept_click',p.evaluate('window.qaHit') is True);p.locator('.sc-toast__close').click()
 p.evaluate("let d=document.createElement('dialog');document.body.append(d);d.showModal();SoknaUI.toast('خطای پنجره آزمایشی',{tone:'danger',duration:0});d.close()")
 p.wait_for_timeout(100);ck('dialog_error_survives','خطای پنجره آزمایشی' in p.locator('body > .sc-toast-region .sc-toast').inner_text());p.locator('.sc-toast__close').click()
 p.evaluate("SoknaUI.toast('qa-action',{tone:'info',routine:true,actionLabel:'action',onAction:()=>window.qaAction=true})");p.locator('.sc-toast__action').click();ck('action_preserved_and_clickable',p.evaluate('window.qaAction') is True)
 other=b.new_context();login(other,'qa.other','Disposable-231hb-other');op=page(other);ck('different_account_isolation',not op.locator('[name=toast_routine_enabled]').is_checked() and 'toast_routine_enabled' not in other.request.get(url+'/ui-preferences/api.php').json()['preferences']);other.close()
 q.reload(wait_until='domcontentloaded');q.wait_for_function("window.__SOKNA_UI_PREFERENCES__?.values.toast_routine_enabled===false");ck('reload_server_truth',not q.locator('[name=toast_routine_enabled]').is_checked())
 p.evaluate("window.__SOKNA_UI_PREFERENCES__.mode='public';SoknaUI.toast('qa-remote',{routine:true})");ck('remote_mode_not_suppressed',p.locator('.sc-toast').count()==1)
 b.close()
Path(sys.argv[1]).write_text(json.dumps({'status':'PASS','checks':checks,'real_http':True,'real_db':True,'real_storage':True,'field_host_tested':False},indent=2))
