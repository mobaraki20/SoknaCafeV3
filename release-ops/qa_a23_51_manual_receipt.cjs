const fs=require('fs'),cp=require('child_process');
const W=process.env.QA_WORK,F=JSON.parse(fs.readFileSync(W+'/cp144-fixture.json')),L='http://127.0.0.1:18765';
const {chromium}=require(W+'/pw/node_modules/playwright');
const fixed=process.env.QA_VARIANT==='fixed';
function ck(x,m){if(!x)throw Error(m);console.log('PASS '+m)}
function db(s){return JSON.parse(cp.execFileSync('php',[__dirname+'/qa_a23_51_print_state.php',W,String(s)],{encoding:'utf8'}))}
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
async function auth(p,key='qa-target'){
 await p.goto(L+'/login.php');const h=p.locator('[data-login-selection]');await h.waitFor({state:'attached'});
 if(await h.inputValue()!==key){await p.locator('.sc-login-flow-change').click();await p.locator('[data-login-account][data-account-key="'+key+'"]').click();await p.locator('.sc-login-stable-picker').waitFor({state:'hidden'});}
 await p.locator('input[name=password]').fill(key==='qa-target'?'synthetic-qa-admin-not-real':'synthetic-member-only');
 await Promise.all([p.waitForNavigation(),p.locator('form[data-login-form] button[type=submit]').click()]);ck(!p.url().includes('/login'),'real authenticated '+key);
}
async function account(p,f){
 await p.goto(L+'/operator/');await p.locator('[data-table-id="'+f.table+'"]').click();
 await p.locator('.sc-hall-summary-row.is-payable strong').waitFor({state:'visible'});
 await p.waitForFunction(()=>document.querySelector('[data-account-settle]')?.disabled===false);
}
function actionResponse(p,action){return p.waitForResponse(r=>r.request().method()==='POST'&&r.url().includes('/finance/api.php')&&r.request().postDataJSON()?.action===action)}
async function post(p,body){return p.evaluate(async body=>{const r=await fetch('/finance/api.php',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});return {status:r.status,body:await r.json()}},body)}
async function claim(){
 const token=fs.readFileSync(W+'/qa-agent-token','utf8');
 const r=await fetch(L+'/print-agent/v4/api.php?action=claim',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+token},body:JSON.stringify({request_id:'qa-a2351-claim-001',agent_version:'6.2.11',protocol_version:4,limit:10,ready_destination_keys:['customer_receipt']})});
 const body=await r.json();ck(r.status===200&&body.success===true,'real authenticated agent claim');return body.jobs||[];
}
(async()=>{
 ck(process.env.GITHUB_ACTIONS==='true'&&process.env.SOKNA_QA_DISPOSABLE==='YES','disposable only');
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const results=[];let p;
 try{
 for(const [width,f] of (fixed?[[390,F.hall.partial],[1280,F.hall.race]]:[[1280,F.hall.partial]])){
  const ctx=await browser.newContext({viewport:{width,height:900},locale:'fa-IR'});p=await ctx.newPage();p.setDefaultTimeout(20000);
  await auth(p);await account(p,f);
  const before=db(f.session);ck(before.account.remaining_total===90000&&before.jobs.length===0,'real partial paid account initially no print jobs');
  await p.locator('[data-account-print-toggle]').click();await p.locator('[data-account-print-customer]').waitFor({state:'visible'});
  ck(await p.locator('[data-account-print-customer]').isEnabled(),'actual hall customer menu enabled');
  await p.screenshot({path:W+'/receipts/menu-'+width+'.png'});
  const response=actionResponse(p,'account_preview_print');await p.locator('[data-account-print-customer]').click();
  const r=await response, body=await r.json(), sent=r.request().postDataJSON();console.log('MANUAL '+width+' HTTP '+r.status()+' '+JSON.stringify(body));
  const after=db(f.session);
  ck(before.financial_sha===after.financial_sha&&same(before.account,after.account),'manual print never changes financial rows or signature');
  if(!fixed){ck(r.status()===422&&body.code==='invalid_action'&&after.jobs.length===0,'exact 231go defect: real click rejected before queue');}
  else{
   ck(r.ok()&&body.success&&after.jobs.length===1,'manual click creates exactly one job');
   const j=after.jobs[0],d=j.payload;
   ck(j.id===body.result.job_id&&j.job_type==='customer_account_preview'&&j.entity_type==='account_preview'&&Number(j.entity_id)===f.session&&j.destination_key==='customer_receipt'&&j.status==='pending','correct customer route and entity');
   ck(d.document_kind==='customer'&&d.document_role==='account_preview'&&d.invoice_number===''&&d.total===before.account.total&&d.discount===before.account.discount&&d.tax===before.account.tax,'existing nonfiscal preview contract preserved');
   const dup=await post(p,sent);ck(dup.status===200&&dup.body.result.duplicate===true&&dup.body.result.job_id===j.id&&db(f.session).jobs.length===1,'identical request replay does not duplicate');
   const stale=await post(p,{...sent,request_id:'qa-stale-'+width,expected_signature:'0'.repeat(64)});ck(stale.status===409&&stale.body.code==='account_changed','stale account rejected');
   const mismatch=await post(p,{...sent,request_id:'qa-mismatch-'+width,expected_session_id:f.session+1});ck(mismatch.status===409,'wrong expected session rejected');
   const csrf=await post(p,{...sent,request_id:'qa-csrf-'+width,csrf_token:'bad'});ck(csrf.status===419,'CSRF remains enforced');
   ck(db(f.session).jobs.length===1&&db(f.session).financial_sha===before.financial_sha,'rejections no queue or financial side effects');
   if(width===1280){
    const denied=await browser.newContext();const q=await denied.newPage();await auth(q,'qa-bar-a');const x=await post(q,{...sent,request_id:'qa-no-cashier'});ck(x.status===403,'non-cashier forbidden');await denied.close();
   }
  }
  results.push({width,http:r.status(),job_count:after.jobs.length,account_unchanged:true});await p.screenshot({path:W+'/receipts/manual-result-'+width+'.png'});await ctx.close();
 }
 // Exercise the real checkbox and actual settlement on a separate account.
 const ctx=await browser.newContext({viewport:{width:1280,height:900},locale:'fa-IR'});p=await ctx.newPage();await auth(p);const f=F.hall.lan;await account(p,f);
 const before=db(f.session);await p.locator('[data-account-settle]').click();
 await p.locator('[data-settle-view="direct"]').click();
 await p.locator('[data-receipt-print]').setChecked(true);ck(await p.locator('[data-receipt-print]').isChecked(),'actual print checkbox selected');
 const response=actionResponse(p,'settle');await p.locator('[data-settle-submit="direct"]').click();
 const r=await response,body=await r.json();console.log('SETTLEMENT '+r.status()+' '+JSON.stringify(body));
 const after=db(f.session);ck(r.ok()&&body.success&&after.receipt_count===before.receipt_count+1&&after.jobs.length===1,'settlement checkbox creates exactly one financial receipt job');
 ck(after.jobs[0].destination_key==='customer_receipt'&&after.jobs[0].entity_type==='settlement'&&after.jobs[0].payload.invoice_number!=='','actual issued invoice receipt preserved');
 await p.screenshot({path:W+'/receipts/settlement-result.png'});
 const claimed=await claim();const expected=fixed?3:1;
 ck(claimed.length===expected,'agent claim returns '+expected+' customer jobs');
 const all=[...db(F.hall.partial.session).jobs,...db(F.hall.race.session).jobs,...db(f.session).jobs];ck(all.length===expected&&all.every(j=>j.status==='reserved')&&same(all.map(j=>j.id).sort((a,b)=>a-b),claimed.map(j=>j.job.id).sort((a,b)=>a-b)),'exact expected queue jobs reserved via real API');
 fs.writeFileSync(W+'/receipts/manual-receipt.json',JSON.stringify({status:fixed?'PASS_TARGETED_MANUAL_RECEIPT_QA':'PASS_DEFECT_REPRODUCED',variant:process.env.QA_VARIANT,results,settlement_checkbox:true,agent_claim_count:claimed.length,physical_print:false,production_authorized:false},null,2));
 }catch(e){if(p)await p.screenshot({path:W+'/receipts/fail.png'}).catch(()=>{});throw e;}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
