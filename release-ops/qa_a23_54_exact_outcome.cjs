const fs=require('fs'),cp=require('child_process'),assert=require('node:assert/strict');
const W=process.env.QA_WORK,F=JSON.parse(fs.readFileSync(W+'/outcome-private.json')), P='http://127.0.0.1:18766/public', L='http://127.0.0.1:18765';
const {chromium}=require(W+'/pw/node_modules/playwright');
const kind='table_draft.finalize_atomic',key='sokna:staff-command-ledger:v1:/public:'+F.actor,helper=__dirname+'/qa_a23_54_exact_outcome_fixture.php';
function ck(x,m){assert(x,m);console.log('PASS '+m)}
function run(...args){return cp.execFileSync('php',[helper,W,...args],{encoding:'utf8'});}
function state(){return JSON.parse(run('state'))}
async function lan(action,data=null,id=''){
 const r=await fetch(L+'/lan-staff/api.php?action='+action+(id?'&request_id='+encodeURIComponent(id):''),{method:data?'POST':'GET',headers:{Origin:new URL(P).origin,'X-Sokna-Lan-Token':F.token,'Content-Type':'application/json'},body:data?JSON.stringify(data):undefined});
 return {status:r.status,body:await r.json()};
}
async function auth(p,actor=F.actor,password='synthetic-qa-admin-not-real'){
 await p.goto(P+'/staff/login');const h=p.locator('[data-login-selection]');await h.waitFor({state:'attached'});
 if(await h.inputValue()!==actor){await p.locator('.sc-login-flow-change').click();await p.locator('[data-login-account][data-account-key="'+actor+'"]').click();await p.locator('.sc-login-stable-picker').waitFor({state:'hidden'});}
 await p.locator('input[name=password]').fill(password);await Promise.all([p.waitForNavigation(),p.locator('form[data-login-form] button[type=submit]').click()]);ck(!p.url().includes('/login'),'real authenticated Public user');
}
(async()=>{
 ck(process.env.GITHUB_ACTIONS==='true'&&process.env.SOKNA_QA_DISPOSABLE==='YES','disposable only');
 const browser=await chromium.launch({channel:'chrome',headless:true}),ctx=await browser.newContext({viewport:{width:390,height:900},locale:'fa-IR',serviceWorkers:'block'});
 const p=await ctx.newPage();p.setDefaultTimeout(20000);const calls=[];let lanDown=false,dropReply=false;
 // Route only the test TLS boundary to real loopback PHP. All response bodies/status
 // originate in actual LAN HTTP; no synthetic success or rejection is supplied.
 await ctx.route('https://127.0.0.1:18781/**',async route=>{
  const req=route.request(),u=new URL(req.url()),a=u.searchParams.get('action');calls.push({side:'lan',method:req.method(),action:a});
  if(lanDown)return route.abort('failed');
  const headers=await req.allHeaders();delete headers.host;delete headers['content-length'];
  const r=await fetch(L+u.pathname+u.search,{method:req.method(),headers,body:['GET','HEAD','OPTIONS'].includes(req.method())?undefined:req.postDataBuffer()});
  const body=Buffer.from(await r.arrayBuffer());
  if(dropReply&&req.method()==='POST'&&a==='realtime')return route.abort('failed');
  const h={};r.headers.forEach((v,k)=>{if(!['content-encoding','content-length','transfer-encoding','connection'].includes(k))h[k]=v});
  return route.fulfill({status:r.status,headers:h,body});
 });
 // Manual recovery is tested deterministically; the separate browser fixture
 // already tests automatic reconciliation and cart acknowledgement.
 await ctx.addInitScript(()=>{Object.defineProperty(document,'hidden',{get:()=>true});window.__SOKNA_STAFF_TRANSPORT_TEST__={resultTimeoutMs:1600,pollIntervalMs:100};});
 p.on('request',r=>{if(r.url().includes('/api/staff/realtime'))calls.push({side:'public',method:r.method(),url:new URL(r.url()).pathname});});
 try{
 await auth(p);await p.goto(P+'/staff/operator/');await p.waitForFunction(()=>!!window.SoknaHallTransport?.orderTransport);
 ck(await p.evaluate(()=>document.body.dataset.lanBaseUrl)==='https://127.0.0.1:18781','actual signed LAN configuration projected into full page');
 ck((await lan('health')).body.projection_id===F.actor,'real LAN auth health');
 const base=state();
 async function enqueue(c){const r=await ctx.request.post(P+'/api/staff/realtime',{data:c.envelope});const j=await r.json();ck(r.status()===202&&j.state==='queued','actual authenticated Public enqueue '+c.request);}
 async function pub(c){const r=await ctx.request.get(P+'/api/staff/realtime/result?request_id='+c.request);return {status:r.status(),body:await r.json()}}
 async function seed(c,route,known=true){
  await p.evaluate(({key,c,route,known})=>{const t=window.SoknaHallTransport.orderTransport;const row={request_id:c.request,kind:'table_draft.finalize_atomic',table_id:c.table,session_id:c.envelope.payload.expected_session_id,fingerprint:t.finalizationFingerprint(c.envelope.payload),route,created_at:c.envelope.created_at,expires_at:c.envelope.expires_at,keep_until:1};if(known)Object.assign(row,{route_history_v:1,lan_attempted:route!=='public-only',public_attempted:route!=='lan'});localStorage.setItem(key,JSON.stringify([row]));},{key,c,route,known});
 }
 const reports=[];
 async function recover(name,expected,remain){
  const c=F.cases[name],start=calls.length,before=state();
  const r=await p.evaluate(id=>window.SoknaHallTransport.orderTransport.reconcilePendingFinalization(id),c.table);
  ck(r.state===expected,name+' recovered '+expected+' actual '+r.state);
  const pending=await p.evaluate(id=>window.SoknaHallTransport.orderTransport.pendingFinalizationForTable(id),c.table);
  ck(Boolean(pending)===remain,name+' correct fence');
  if(expected==='committed')ck(pending?.confirmed_result?.order_id===before[name].order_id&&r.result.order_id===before[name].order_id,name+' exact authoritative order identity');
  ck(JSON.stringify(state())===JSON.stringify(before),name+' recovery makes no business DB mutation');
  ck(!calls.slice(start).some(x=>x.method==='POST'),name+' zero recovery POST');
  reports.push({name,expected,remain,order_count:before[name].orders.length,receipt_state:before[name].receipt_state});
  return r;
 }
 const a=F.cases['lan-only'];await seed(a,'public',false);
 // Dispatch via real authenticated LAN API and deliberately withhold its actual
 // HTTP response from the browser (loss AFTER commit).
 dropReply=true;const lost=await p.evaluate(async ({url,token,env})=>{try{await fetch(url,{method:'POST',headers:{'Content-Type':'application/json','X-Sokna-Lan-Token':token},body:JSON.stringify(env)});return false;}catch{return true;}},{url:'https://127.0.0.1:18781/lan-staff/api.php?action=realtime',token:F.token,env:a.envelope});dropReply=false;
 ck(lost&&state()['lan-only'].orders.length===1&&state()['lan-only'].receipt_state==='committed','real LAN commit despite lost browser response');
 ck((await pub(a)).status===404,'actual Public absence for LAN commit');
 await recover('lan-only','committed',true);
 await p.reload();await p.waitForFunction(()=>!!window.SoknaHallTransport?.orderTransport);
 await recover('lan-only','committed',true);
 let repeat=await lan('realtime',a.envelope);ck(repeat.body.idempotent===true&&repeat.body.result.order_id===state()['lan-only'].order_id&&state()['lan-only'].orders.length===1,'same original request replay never creates second order');
 let bad=JSON.parse(JSON.stringify(a.envelope));bad.payload.items[0].quantity=3;let conflict=await lan('realtime',bad);ck(conflict.body.state==='rejected'&&conflict.body.error_code==='request_id_conflict'&&state()['lan-only'].orders.length===1,'same id different cart rejected');
 const b=F.cases['lan-plus-expired'];ck((await lan('realtime',b.envelope)).body.state==='committed','actual second LAN commit');await enqueue(b);run('expire',b.request);let eb=await pub(b);ck(eb.body.state==='expired'&&eb.body.error_code==='command_expired_before_claim','actual Public expiration before claim');
 await seed(b,'public',false);await recover('lan-plus-expired','committed',true);
 // Explicit network fault: Public-only expiry must not release a legacy or
 // mixed-route intent while LAN authority is unreachable.
 lanDown=true;await p.reload();await p.waitForFunction(()=>!!window.SoknaHallTransport?.orderTransport);await seed(b,'public',false);await recover('lan-plus-expired','pending',true);
 const c=F.cases['public-only-expired'];await enqueue(c);run('expire',c.request);await seed(c,'public-only',true);await recover('public-only-expired','rejected',false);
 ck(state()['public-only-expired'].orders.length===0,'expired only Public never commits');
 const d=F.cases['public-commit'];await enqueue(d);run('relay');for(let i=0;i<5&&(await pub(d)).body.state!=='committed';i++)run('relay');ck((await pub(d)).body.state==='committed'&&state()['public-commit'].orders.length===1,'real signed Local relay claim and ACK committed');
 await seed(d,'public-only',true);await recover('public-commit','committed',true);
 lanDown=false;await p.reload();await p.waitForFunction(()=>!!window.SoknaHallTransport?.orderTransport);
 const e=F.cases['stale-session'];let er=await lan('realtime',e.envelope);ck(er.body.state==='rejected'&&er.body.error_code==='session_changed','actual stale session rejected by Local');
 await seed(e,'lan',true);await recover('stale-session','rejected',false);
 const g=F.cases['legacy-unknown'];await seed(g,'public',false);await recover('legacy-unknown','pending',true);
 const h=F.cases['not-sent'];await seed(h,'public',false);await recover('not-sent','pending',true);
 // Worker expiry consistency is a known open defect in A23-53, independent
 // from the two client files. Record exact returned state, do not waive gate.
 const i=F.cases['worker-expired'];await enqueue(i);run('expire',i.request);run('public-claim-expired');const wi=await pub(i);
 ck(wi.body.state==='expired'&&state()['worker-expired'].orders.length===0,'actual worker expiry no Local order');
 console.log('WORKER EXPIRY CONTRACT '+JSON.stringify({state:wi.body.state,error_code:wi.body.error_code}));
 await seed(i,'public-only',true);
 const workerCorrect=wi.body.error_code==='command_expired_before_claim';
 ck(workerCorrect,'fixed actual worker expiry reason');
 await recover('worker-expired','rejected',false);
 const j=F.cases['legacy-expired'];await enqueue(j);run('expire',j.request);run('public-claim-expired');run('legacy-clear-code',j.request);
 const old=JSON.parse(run('public-proof-state',j.request));ck(old.state==='expired'&&old.error_code===null&&old.claimed===false,'real historical never-claimed row without code');
 ck((await pub(j)).body.error_code==='command_expired_before_claim','safe historical result normalization');
 await seed(j,'public-only',true);await recover('legacy-expired','rejected',false);
 ck(JSON.stringify(JSON.parse(run('public-proof-state',j.request)))===JSON.stringify(old),'historical read normalization never rewrites row');
 await seed(j,'public',false);await recover('legacy-expired','pending',true);
 const k=F.cases['claimed-expired'];await enqueue(k);run('claimed-expired',k.request);
 const claimed=JSON.parse(run('public-proof-state',k.request));ck(claimed.state==='expired'&&claimed.claimed&&claimed.error_code==='','claimed terminal evidence remains ambiguous');
 ck((await pub(k)).body.error_code==='','no fabricated nonexecution proof for claimed terminal');
 await seed(k,'public-only',true);await recover('claimed-expired','pending',true);
 // Permission checks on existing authenticated receipt endpoints, no release action.
 const deniedLan=await fetch(L+'/lan-staff/api.php?action=realtime_result&request_id='+a.request,{headers:{Origin:new URL(P).origin,'X-Sokna-Lan-Token':F.other_token}});
 ck(deniedLan.status===403,'other actor cannot read LAN receipt');
 const other=await browser.newContext({locale:'fa-IR',serviceWorkers:'block'});const op=await other.newPage();op.setDefaultTimeout(20000);await auth(op,F.other_actor,'synthetic-member-only');
 const denied=await other.request.get(P+'/api/staff/realtime/result?request_id='+d.request);
 ck(denied.status()===403,'other actor cannot read Public receipt');await other.close();
 ck((await lan('realtime_result',null,a.request)).body.state==='committed'&&(await pub(d)).body.state==='committed','authorized receipt review uses actual canonical results only');
 const after=state();ck(Object.keys(after).every(k=>after[k].orders.length===(['lan-only','lan-plus-expired','public-commit'].includes(k)?1:0)),'exact three actual orders across ten isolated tables');
 fs.writeFileSync(W+'/receipts/real-order-outcome.json',JSON.stringify({status:'PASS_EXACT_35JF_REAL_BACKEND_SCENARIOS',reports,worker_expiry_error_code:wi.body.error_code,worker_expiry_contract_complete:workerCorrect,legacy_unclaimed_normalized:true,legacy_mixed_fenced:true,claimed_expiry_fenced:true,other_actor_receipt_denied:true,auth:'actual Public session and LAN token',network:'real PHP HTTP via controlled loopback TLS route adapter; no actual TLS qualification',relay:'real signed Local-Public exchange',physical_field:false,production_authorized:false},null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
