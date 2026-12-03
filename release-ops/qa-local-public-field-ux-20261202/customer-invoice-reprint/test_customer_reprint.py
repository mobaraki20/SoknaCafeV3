#!/usr/bin/env python3
"""Real Chromium, actual Local template and JS; synthetic fetch, no DB/printer/live host."""
import argparse,pathlib,subprocess,json,re
from playwright.sync_api import sync_playwright
P=pathlib.Path
ap=argparse.ArgumentParser();ap.add_argument('local_root',type=P);a=ap.parse_args();root=a.local_root.resolve()
markup=subprocess.check_output(['php','-r',"$canPayment=true;$isAdmin=false;$csrf='fixture-csrf';$workspaceApi='subscribers/api.php';$workspaceAsset=static fn($p)=>$p;require $argv[1];",str(root/'resources/shared-staff-ui/subscribers-workspace.php')],text=True)
# Actual template, product CSS and scripts served from a disposable virtual browser origin.
html='<!doctype html><html dir="rtl" lang="fa"><head><base href="https://fixture.invalid/qa-subpath/"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"></head><body data-page="subscribers">'+re.sub(r'<script[^>]*>.*?</script>','',markup,flags=re.S)+'</body></html>'
fixture=r'''
window.SoknaUI={toast:(m,o)=>window.messages.push({m,o})};window.messages=[];window.sent=[];window.outcome='pending';window.hold=null;
const customer=(id,balance)=>({id,name:'مشتری '+id,mobile:'09120000000',balance,active:1});
const inv=(id,status)=>({id,invoice_number:'QA-'+id,status,subtotal:120,discount:20,tax_amount:0,total:100,business_date:'2026-12-01',created_at:'2026-12-01 10:00:00',lines:[{item_name_snapshot:'آیتم',unit_price_snapshot:120,quantity:1,final_amount:100}]});
window.customers=[customer(1,100),customer(2,0)];window.data={1:[inv(11,'completed'),inv(12,'reversal'),inv(13,'reversed'),inv(14,'pending'),inv(0,'completed')],2:[inv(21,'completed')]};
const ok=j=>({ok:true,status:200,json:async()=>j});
window.fetch=async (u,o={})=>{const url=new URL(u,document.baseURI);const act=url.searchParams.get('action');if(act==='search')return ok({success:true,rows:customers,pagination:{total:2,offset:0,limit:50}});if(act==='detail'){const id=Number(url.searchParams.get('id'));return ok({success:true,detail:{subscriber:customers.find(x=>x.id===id),ledger:[],invoices:data[id],invoice_pagination:{total:data[id].length,offset:0,limit:30},ledger_pagination:{total:0,offset:0,limit:80}}});}if(o.method==='POST'){const p=JSON.parse(o.body);window.sent.push({url:url.pathname,method:o.method,headers:o.headers,p});const state=window.outcome;const reply=(s)=>ok({success:true,result:{settlement_id:p.settlement_id,request_id:p.request_id,job_id:555,status:s}});if(state==='hold')return await new Promise(resolve=>window.hold=()=>resolve(reply('pending')));if(state==='lost')throw new Error('test network interruption');if(state==='bad')return ok({success:true,result:{settlement_id:p.settlement_id+1,request_id:p.request_id,job_id:555,status:'pending'}});if(state==='denied')return {ok:false,status:403,json:async()=>({success:false,message:'دسترسی ندارید'})};return reply(state)}throw Error('unexpected fixture URL '+u)};
'''
checks=[]
def ck(ok,label):
 assert ok,label
 checks.append(label);print('PASS',label,flush=True)
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 for width in (390,1280):
  page=browser.new_page(viewport={'width':width,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  # Static about:blank fixture. No HTTP navigation or requests. Asset scripts are loaded as text.
  page.set_content(html);page.evaluate("(() => {"+fixture+"})()");page.add_style_tag(content=(root/'public/assets/product-ui.css').read_text());page.add_script_tag(content=(root/'public/assets/staff-app/data-panels.js').read_text());page.add_script_tag(content=(root/'public/assets/subscribers-workspace.js').read_text())
  page.locator('[data-subscriber-id="1"]').click();row=page.locator('[data-invoice-reprint="11"]');row.wait_for(state='attached');ck(page.locator('[data-invoice-reprint]').count()==1,f'{width}: only completed, valid invoice exposes action')
  # Native details opens; button is inside exact historical invoice document, not a payment form.
  page.locator('details.sc-invoice-standard-disclosure').first.locator('summary').click();b=row.locator('button');note=row.locator('[role=status]');ck(b.is_visible() and b.is_enabled(),f'{width}: action visible within expanded invoice')
  page.evaluate("window.outcome='hold'");b.click();page.wait_for_function('window.sent.length===1 && !!window.hold');ck(b.is_disabled(),f'{width}: disabled during in-flight')
  page.evaluate("document.querySelector('[data-invoice-reprint] button').click()");ck(page.evaluate('window.sent.length')==1,f'{width}: duplicate click suppressed')
  p=page.evaluate('window.sent[0]');ck(p['url']=='/qa-subpath/finance/api.php' and p['p']['action']=='receipt_reprint' and p['p']['settlement_id']==11 and p['p']['csrf_token']=='fixture-csrf' and p['headers']['X-CSRF-Token']=='fixture-csrf' and set(p['p'])=={'action','settlement_id','request_id','csrf_token'},f'{width}: exact existing receipt API, subpath and CSRF, no payment fields')
  page.evaluate('window.hold()');note.wait_for(state='visible');ck('صف چاپ' in note.inner_text() and b.is_enabled(),f'{width}: truthful queued feedback, intentional reprint possible')
  page.evaluate("window.outcome='lost'");b.click();page.wait_for_function('window.sent.length===2 && document.querySelector("[data-invoice-reprint] button").textContent.includes("تلاش مجدد")');ck('قطعی نیست' in note.inner_text() and page.evaluate('window.sent.length')==2,f'{width}: lost response is uncertain, no automatic retry')
  page.evaluate("window.outcome='pending'");b.click();page.wait_for_function('window.sent.length===3 && document.querySelector("[data-invoice-reprint] button").textContent.includes("چاپ مجدد فیش")');ck(page.evaluate('window.sent[1].p.request_id===window.sent[2].p.request_id && window.sent[0].p.request_id!==window.sent[1].p.request_id'),f'{width}: explicit retry same request ID, separate deliberate print new ID')
  page.evaluate("window.outcome='blocked'");b.click();page.wait_for_function('window.sent.length===4 && document.querySelector("[data-invoice-reprint] [role=status]").textContent.includes("آماده نیست")');ck('آماده نیست' in note.inner_text(),f'{width}: blocked print warning')
  page.evaluate("window.outcome='bad'");b.click();page.wait_for_function('window.sent.length===5 && document.querySelector("[data-invoice-reprint] button").textContent.includes("تلاش مجدد")');ck('قطعی نیست' in note.inner_text(),f'{width}: wrong response identity not claimed success')
  # Re-render while print is pending: the operation remains single-flight for the same invoice.
  page.evaluate("window.outcome='hold'");b.click();page.wait_for_function('window.sent.length===6');page.locator('[data-refresh]').click();row.wait_for(state='attached');page.locator('details.sc-invoice-standard-disclosure').first.locator('summary').click();ck(row.locator('button').is_disabled(),f'{width}: in-flight survives account refresh')
  # Hold an old element and simulate a stale interaction after switching customer.
  page.evaluate('window.oldButton=document.querySelector("[data-invoice-reprint] button")');page.locator('[data-subscriber-id="2"]').click();row2=page.locator('[data-invoice-reprint="21"]');row2.wait_for(state='attached');page.locator('details.sc-invoice-standard-disclosure').first.locator('summary').click();ck(row2.locator('button').is_visible(),f'{width}: paid customer also has historical receipt action')
  page.evaluate('window.oldButton.disabled=false;window.oldButton.click();window.hold()');ck(page.evaluate('window.sent.length')==6,f'{width}: stale old account action cannot submit')
  page.evaluate("window.outcome='denied'");row2.locator('button').click();page.wait_for_function('window.sent.length===7 && document.querySelector("[data-invoice-reprint] [role=status]").textContent.includes("دسترسی")');ck(page.evaluate('window.sent[6].p.settlement_id')==21,f'{width}: correct current invoice and server denial shown')
  ck(not errors,f'{width}: no runtime JS errors')
  page.close()
 browser.close()
print(f'PASS {len(checks)} real-browser assertions; synthetic transport only')
