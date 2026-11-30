const fs=require('fs'),cp=require('child_process');
const W=process.env.QA_WORK,L='http://127.0.0.1:18765';
const {chromium}=require(W+'/pw/node_modules/playwright');
const cases=JSON.parse(fs.readFileSync(W+'/empty-close-cases.json'));
function ck(x,m){if(!x)throw Error(m);console.log('PASS '+m)}
(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true});let p;
 try{for(const [width,key] of [[1280,'zero-browser'],[390,'zero-browser-mobile']]){
  const x=cases[key];const ctx=await b.newContext({viewport:{width,height:900},locale:'fa-IR'});p=await ctx.newPage();p.setDefaultTimeout(20000);
  await p.goto(L+'/login.php');const h=p.locator('[data-login-selection]');await h.waitFor({state:'attached'});
  if(await h.inputValue()!=='qa-target'){await p.locator('.sc-login-flow-change').click();await p.locator('[data-login-account][data-account-key="qa-target"]').click();await p.locator('.sc-login-stable-picker').waitFor({state:'hidden'});}
  await p.locator('input[name=password]').fill('synthetic-qa-admin-not-real');await Promise.all([p.waitForNavigation(),p.locator('form[data-login-form] button[type=submit]').click()]);
  ck(!p.url().includes('/login'),'real authenticated '+width);
  await p.goto(L+'/operator/');await p.locator('[data-table-id="'+x.table+'"]').click();let close=p.locator('[data-account-close-empty]');await close.waitFor({state:'visible'});
  await p.screenshot({path:W+'/receipts/empty-before-'+width+'.png'});
  const response=p.waitForResponse(r=>r.request().method()==='POST'&&r.url().includes('/operator/api.php')&&r.request().postDataJSON()?.action==='table_close_empty');
  await close.click();
  const confirm=p.getByRole('dialog').getByRole('button',{name:/تأیید|ادامه|بله|بستن|تایید/}).last();await confirm.click();
  const r=await response, body=await r.json();console.log('CLOSE '+width+' '+r.status()+' '+JSON.stringify(body));ck(r.status()===200&&body.success===true&&body.closed===true&&body.session_id===x.session,'actual close success '+width);
  await p.waitForFunction(t=>{const e=document.querySelector('[data-table-id="'+t+'"]');return e&& !e.querySelector('.sc-hall-card-total')&&!document.querySelector('[data-account-close-empty]')},x.table);
  await p.screenshot({path:W+'/receipts/empty-after-'+width+'.png'});
  const v=await p.evaluate(async id=>{const r=await fetch('/operator/api.php?action=account&table_id='+id);return await r.json()},x.table);ck(Number(v.table.session_id||0)===0,'real hall account now free '+width);await ctx.close();
 }
 fs.writeFileSync(W+'/receipts/empty-close-browser.json',JSON.stringify({status:'PASS_REAL_BROWSER',widths:[1280,390],production_authorized:false},null,2));
 }catch(e){if(p)await p.screenshot({path:W+'/receipts/browser-fail.png'}).catch(()=>{});throw e;}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
