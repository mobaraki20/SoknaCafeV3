const {chromium}=require(process.env.QA_WORK+'/pw/node_modules/playwright'),fs=require('fs');
const W=process.env.QA_WORK,F=JSON.parse(fs.readFileSync(W+'/cp144-fixture.json')),L='http://127.0.0.1:18765',P='http://127.0.0.1:18766/public';
function ck(x,m){if(!x)throw Error(m);console.log('PASS '+m)}
async function auth(p,b){await p.goto(b+(b===L?'/login.php':'/staff/login'));const h=p.locator('[data-login-selection]');await h.waitFor({state:'attached'});let key=b===L?'qa-target':'user:'+F.users.find(x=>x.name==='qa-target').id;
if(await h.inputValue()!==key){await p.locator('.sc-login-flow-change').click();await p.locator('[data-login-account][data-account-key="'+key+'"]').click();await p.locator('.sc-login-stable-picker').waitFor({state:'hidden'});}
await p.locator('input[name=password]').fill('synthetic-qa-admin-not-real');await Promise.all([p.waitForNavigation(),p.locator('form[data-login-form] button[type=submit]').click()]);ck(!p.url().includes('/login'),'actual authenticated page');}

const cp=require('child_process');
const fixture=F.hall.partial;
const root='[data-operator-workspace]', pay='.sc-hall-summary-row.is-payable strong';
const fmt=(n,r)=>new Intl.NumberFormat('fa-IR').format(n*(r?10:1))+(r?' ریال':' تومان');
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function account(){
 const code='$w=$argv[1]; require $w."/local/bootstrap.php"; $cfg=require $w."/config.php"; if(($cfg["db"]["host"]??"")!=="127.0.0.1"||($cfg["db"]["name"]??"")!=="sokna_cp150")exit(2); $c=sokna_local_bootstrap($cfg);$a=$c->settlements()->account((int)$argv[2]);echo json_encode(["remaining_total"=>$a["remaining_total"],"remaining_subtotal"=>$a["remaining_subtotal"],"receipt_count"=>$a["receipt_count"],"discount_type"=>$a["session"]["discount_type"],"discount_value"=>$a["session"]["discount_value"],"remaining_discount"=>$a["remaining_discount"],"paid_total"=>$a["paid_total"],"remaining_tax"=>$a["remaining_tax"],"signature"=>$a["signature"]],JSON_THROW_ON_ERROR);';
 return JSON.parse(cp.execFileSync('php',['-r',code,W,String(fixture.session)],{encoding:'utf8'}));
}
async function policy(p,wanted){
 if(!p.url().includes('/admin/'))await p.goto(L+'/admin/');
 const tab=p.locator('[data-tab="settings"]');
 if(await tab.getAttribute('aria-selected')!=='true')await tab.click();
 const form=p.locator('[data-settings-form]');
 const box=form.locator('input[name=final_amount_rial]');
 await box.waitFor({state:'visible'});
 await p.waitForFunction(()=>{const f=document.querySelector('[data-settings-form]');return f&&f.elements.cafe_name.value&& !f.elements.final_amount_rial.disabled;});
 await p.waitForFunction(()=>{const f=document.querySelector('[data-settings-form]');return f&&f.dataset.soknaBusy!=='1'&&f.dataset.soknaDirty!=='1'&&f.checkValidity()&&!f.querySelector('button[type=submit]').disabled});
 if(await box.isChecked()!==wanted){
   await box.setChecked(wanted);
   ck(await box.isChecked()===wanted,'checkbox changed to '+wanted);
   await p.waitForFunction(()=>document.querySelector('[data-settings-form]')?.dataset.soknaDirty==='1');
   const response=p.waitForResponse(r=>r.request().method()==='POST'&&r.url().includes('/admin/api.php'));
   await form.locator('button[type=submit]').click();
   let r;
   try{r=await response;}catch(e){console.log('SETTINGS DIAG '+JSON.stringify(await form.evaluate(f=>({valid:f.checkValidity(),dirty:f.dataset.soknaDirty,disabled:f.querySelector('button[type=submit]').disabled,check:f.elements.final_amount_rial.checked,invalid:[...f.elements].filter(x=>x.validity&&!x.validity.valid).map(x=>x.name),status:document.querySelector('[data-admin-workspace] [data-status]')?.textContent}))));await p.screenshot({path:W+'/receipts/admin-fail.png'});throw e;}
   const body=await r.json();
   ck(r.ok()&&body.result?.saved===true&&body.result.final_amount_rial===wanted,'actual authenticated settings save '+wanted);
   await p.waitForFunction(()=>document.querySelector('[data-admin-workspace] [data-status]')?.textContent.includes('ذخیره و دوباره تأیید شد'));
   await p.waitForFunction(()=>{const f=document.querySelector('[data-settings-form]');return f?.dataset.soknaDirty!=='1'&&f?.dataset.soknaBusy!=='1'&&!f?.querySelector('button[type=submit]').disabled});
 }
 ck(await box.isChecked()===wanted,'setting checkbox readback '+wanted);
 // The real v2 worker owns publication after initial bootstrap; do not send legacy writes after v2 activation.
}
(async()=>{
 if(process.env.GITHUB_ACTIONS!=='true'||process.env.SOKNA_QA_DISPOSABLE!=='YES')throw Error('DISPOSABLE_ONLY');
 const before=account();ck(before.remaining_total>0&&before.paid_total>0&&before.remaining_discount>0,'real partial payment and discount fixture');
 const b=await chromium.launch({channel:'chrome',headless:true});
 const admin=await b.newContext({viewport:{width:1280,height:900},locale:'fa-IR'});
 const ap=await admin.newPage();await auth(ap,L);
 const contexts=[], baseline={}, results=[];
 try{
 for(const width of [390,1280])for(const base of [L,P]){
  const ctx=await b.newContext({viewport:{width,height:900},locale:'fa-IR'}),p=await ctx.newPage();p.setDefaultTimeout(20000);
  await auth(p,base);contexts.push({base,width,p,ctx,label:(base===L?'local':'public')+'-'+width});
 }
 for(const [phase,wanted] of [['off',false],['on',true],['back',false]]){
   await policy(ap,wanted);
   for(const {base,width,p,label} of contexts){
    await p.goto(base+(base===L?'/operator/':'/staff/operator/'));
    if(base===P){
      let last=null;
      for(let attempt=0;attempt<20;attempt++){
        last=await p.evaluate(async ({base,sid})=>{const r=await fetch(base+'/api/staff/read?model=operations',{cache:'no-store',credentials:'same-origin'});let j=await r.json();let d=j.payload||{};return {status:r.status,stale:j.stale,freshness:j.freshness?.reason,policy:d.hall?.final_amount_rial,finance:d.finance_projection,accounts:(d.settlement_accounts||[]).filter(x=>Number(x.session_id)===sid).map(x=>({remaining_total:x.remaining_total,paid_total:x.account?.paid_total,remaining_discount:x.account?.remaining_discount}))};},{base:P,sid:fixture.session});
        if(last.status===200&&last.stale===false&&last.policy===wanted&&last.finance?.status==='ready'&&last.accounts.length===1&&last.accounts[0].remaining_total===before.remaining_total)break;
        await p.waitForTimeout(1000);
      }
      console.log('PUBLIC MODEL READBACK '+label+' '+phase+' '+JSON.stringify(last));
      ck(last?.status===200&&last.stale===false&&last.policy===wanted&&last.finance?.status==='ready'&&last.accounts.length===1&&last.accounts[0].remaining_total===before.remaining_total,label+' actual fresh signed projection');
      await p.reload();
    }
    await p.locator('[data-table-id="'+fixture.table+'"]').click({timeout:30000});
    const row=p.locator(pay);
    await row.waitFor({state:'visible',timeout:30000});
    try{await p.waitForFunction(({sel,expected,rial})=>document.querySelector(sel)?.textContent.trim()===expected&&document.querySelector('[data-operator-workspace]')?.dataset.finalAmountRial===rial,{sel:pay,expected:fmt(before.remaining_total,wanted),rial:wanted?'1':'0'},{timeout:20000});}catch(e){console.log('HALL ACTUAL '+label+' '+phase+' '+JSON.stringify(await p.evaluate(()=>({amount:document.querySelector('.is-payable strong')?.textContent,label:document.querySelector('.is-payable span')?.textContent,policy:document.querySelector('[data-operator-workspace]')?.dataset.finalAmountRial,notice:document.querySelector('[data-account-pane] .sc-alert')?.textContent}))));throw e;}
    const text=await row.innerText();ck(text===fmt(before.remaining_total,wanted),label+' '+phase+' payable '+text);
    ck(await p.locator('.is-payable span').innerText()==='قابل پرداخت',label+' label');
    // Read all rows, label, readiness and currency in one browser task. Separate
    // locator reads may span two asynchronous renders. No acceptance during loading.
    const expectedOther=[];
    if(before.remaining_discount>0){
      expectedOther.push({label:base===L?(before.paid_total>0?'مانده اقلام':'جمع اقلام'):(before.receipt_count>0?'جمع اقلام پرداخت‌نشده':'جمع اقلام'),amount:fmt(before.remaining_subtotal,false)});
      expectedOther.push({label:'تخفیف '+(before.discount_type==='percent'?new Intl.NumberFormat('fa-IR').format(before.discount_value)+'٪':'مبلغ'),amount:'− '+fmt(before.remaining_discount,false)});
    }
    if(before.remaining_tax>0)expectedOther.push({label:'مالیات',amount:'+ '+fmt(before.remaining_tax,false)});
    if(before.paid_total>0)expectedOther.push({label:'پرداخت‌شده تا این لحظه',amount:fmt(before.paid_total,false)});
    const read=()=>p.evaluate(()=>{const pane=document.querySelector('[data-account-pane]')||document.querySelector('.sc-hall-account-card')?.parentElement;
      const rs=[...document.querySelectorAll('.sc-hall-summary-row')].map(e=>({label:e.querySelector('span')?.textContent.trim(),amount:e.querySelector('b,strong')?.textContent.trim(),payable:e.classList.contains('is-payable')}));
      return {busy:pane?.getAttribute('aria-busy')==='true',ready:document.querySelector('[data-account-settle]')?.disabled===false,policy:document.querySelector('[data-operator-workspace]')?.dataset.finalAmountRial,rows:rs};
    });
    let other=null, samples=[];
    for(let i=0;i<8;i++){
      const v=await read();samples.push(v);
      console.log('ATOMIC HALL '+label+' '+phase+' '+JSON.stringify(v));
      if(!v.busy&&v.ready){
        const payable=v.rows.filter(x=>x.payable).map(({label,amount})=>({label,amount}));
        other=v.rows.filter(x=>!x.payable).map(({label,amount})=>({label,amount}));
        ck(v.policy===(wanted?'1':'0')&&same(payable,[{label:'قابل پرداخت',amount:fmt(before.remaining_total,wanted)}]),label+' '+phase+' atomic payable');
        ck(same(other,expectedOther),label+' '+phase+' authoritative other rows expected '+JSON.stringify(expectedOther)+' actual '+JSON.stringify(other));
        if(phase==='off')baseline[label]=other;else ck(same(other,baseline[label]),label+' other rows unchanged');
      }
      await p.waitForTimeout(150);
    }
    ck(other!==null,label+' coherent ready financial snapshot');
    fs.writeFileSync(W+'/receipts/hall-'+label+'-'+phase+'-samples.json',JSON.stringify({samples,expectedOther},null,2));
    const button=p.locator('[data-account-settle]');ck(await button.isEnabled(),label+' real settlement enabled');await button.click();
    const modal=p.locator('[data-settlement-mount] [role=dialog]');await modal.waitFor({state:'visible'});
    ck((await modal.innerText()).includes(fmt(before.remaining_total,wanted)),label+' settlement final currency');
    await p.screenshot({path:W+'/receipts/hall-'+label+'-'+phase+'.png'});
    await modal.locator('[data-settle-close]').click();await modal.waitFor({state:'hidden'});
    results.push({label,phase,actual:text,expected:fmt(before.remaining_total,wanted),otherRows:other,settlement:true});
   }
   ck(same(before,account()),phase+' unchanged actual settlement data and signature');
 }
 fs.writeFileSync(W+'/receipts/a2349-hall-receipt.json',JSON.stringify({status:'PASS',clean_archive_exact:true,real_mariadb:true,real_authenticated_http:true,real_signed_projection:true,rows:results,financial_before:before,financial_after:account(),production_authorized:false},null,2));
 }catch(e){fs.writeFileSync(W+'/receipts/a2349-hall-partial.json',JSON.stringify({status:'PARTIAL_FAIL',rows:results,financial_before:before,error:String(e),production_authorized:false},null,2));for(const {p,label} of contexts)await p.screenshot({path:W+'/receipts/fail-'+label+'.png'}).catch(()=>{});throw e;}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
