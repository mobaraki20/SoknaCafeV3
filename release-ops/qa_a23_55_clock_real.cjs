const fs=require('fs'),cp=require('child_process'),assert=require('node:assert/strict');
const W=process.env.QA_WORK,F=JSON.parse(fs.readFileSync(W+'/outcome-private.json')), P='http://127.0.0.1:18766/public';
const {chromium}=require(W+'/pw/node_modules/playwright');
const helper=__dirname+'/qa_a23_54_exact_outcome_fixture.php',key='sokna:staff-command-ledger:v1:/public:'+F.actor;
function ck(x,m){assert(x,m);console.log('PASS '+m)}
function run(...args){return cp.execFileSync('php',[helper,W,...args],{encoding:'utf8'});}
function state(){return JSON.parse(run('state'))}
async function auth(p){
 await p.goto(P+'/staff/login');const h=p.locator('[data-login-selection]');await h.waitFor({state:'attached'});
 if(await h.inputValue()!==F.actor){await p.locator('.sc-login-flow-change').click();await p.locator('[data-login-account][data-account-key="'+F.actor+'"]').click();await p.locator('.sc-login-stable-picker').waitFor({state:'hidden'});}
 await p.locator('input[name=password]').fill('synthetic-qa-admin-not-real');await Promise.all([p.waitForNavigation(),p.locator('form[data-login-form] button[type=submit]').click()]);ck(!p.url().includes('/login'),'real authenticated user');
}
(async()=>{
 ck(process.env.GITHUB_ACTIONS==='true'&&process.env.SOKNA_QA_DISPOSABLE==='YES','disposable only');
 const browser=await chromium.launch({channel:'chrome',headless:true}),ctx=await browser.newContext({viewport:{width:390,height:900},locale:'fa-IR',serviceWorkers:'block'});
 let blockClock=false,posts=[];
 await ctx.route('https://127.0.0.1:18781/**',r=>r.abort('failed'));
 // Simulate an old page-time anchor, not a forged clock endpoint or order reply.
 await ctx.route(P+'/staff/operator/',async route=>{
  const response=await route.fetch();let html=await response.text();
  ck(/data-server-now="[^"]+"/.test(html),'actual stale-page fixture anchor');
  html=html.replace(/data-server-now="[^"]+"/g,'data-server-now="'+new Date(Date.now()-600000).toISOString()+'"');
  await route.fulfill({response,body:html});
 });
 await ctx.route(P+'/api/staff/realtime/clock?*',async route=>{if(blockClock)await route.abort('failed');else await route.continue()});
 const p=await ctx.newPage();p.setDefaultTimeout(20000);
 p.on('request',r=>{if(r.method()==='POST'&&new URL(r.url()).pathname==='/public/api/staff/realtime')posts.push(r.postDataJSON())});
 try{
  let r=await ctx.request.get(P+'/api/staff/realtime/clock?nonce=qa-clock-noauth');ck(r.status()===401,'anonymous clock denied');
  await auth(p);
  r=await ctx.request.get(P+'/api/staff/realtime/clock?nonce=x');ck(r.status()===400,'invalid nonce denied');
  r=await ctx.request.get(P+'/api/staff/realtime/clock?nonce=qa-clock-fresh');let j=await r.json();ck(r.ok()&&j.nonce==='qa-clock-fresh'&&j.projection_id===F.actor&&Math.abs(Date.parse(j.server_time)-Date.now())<10000,'actual authenticated server clock');
  ck(r.headers()['cache-control'].includes('no-store'),'clock no-store');
  await p.goto(P+'/staff/operator/');await p.waitForFunction(()=>!!window.SoknaHallTransport?.orderTransport);
  ck(await p.evaluate(()=>Date.now()-Date.parse(window.SoknaLocale.nowInstant()))>500000,'actual locale anchor more than 500 seconds old');
  await p.evaluate(()=>window.SoknaPublicRealtime.model('operations'));
  await p.waitForFunction(()=>window.SoknaHallTransport.orderTransport.canMutate(),{},{timeout:20000});
  ck(await p.evaluate(()=>window.SoknaHallTransport.orderTransport.canMutate()),'actual visible Watch revalidates mutation readiness');
  const before=state(),c=F.cases['not-sent'],d=F.cases['worker-expired'];
  blockClock=true;
  const blocked=await p.evaluate(async x=>{try{await window.SoknaHallTransport.orderTransport.finalizeAtomic(x);return {success:true}}catch(e){return {code:e.code,blocked:e.blocked_before_send}}},d.envelope.payload);
  ck(blocked.code==='command_clock_unavailable'&&blocked.blocked===true&&posts.length===0,'clock failure blocks before send');
  ck(await p.evaluate(k=>!(JSON.parse(localStorage.getItem(k)||'[]')).length,key),'clock failure leaves no phantom intent');
  ck(JSON.stringify(state())===JSON.stringify(before),'failed clock causes no business mutation');
  blockClock=false;
  const pending=p.evaluate(x=>window.SoknaHallTransport.orderTransport.finalizeAtomic(x),c.envelope.payload);
  const post=await p.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname==='/public/api/staff/realtime');
  ck(post.status()===202&&posts.length===1,'actual new order queued once');
  const sent=posts[0];ck(Math.abs(Date.parse(sent.created_at)-Date.now())<10000&&Date.parse(sent.expires_at)-Date.parse(sent.created_at)===180000,'actual envelope uses fresh 180-second deadline');
  run('relay');
  const result=await pending;
  ck(result.success===true&&result.atomic===true&&Number(result.order_id)>0,'actual canonical order committed via relay');
  const after=state();ck(after['not-sent'].orders.length===1&&after['not-sent'].orders[0].id==result.order_id,'one actual Local order for stale-page intent');
  ck(after['worker-expired'].orders.length===0&&posts.length===1,'no blocked or duplicate order');
  fs.writeFileSync(W+'/receipts/a23-55-real-clock.json',JSON.stringify({status:'PASS_REAL_CLOCK_ORDER',stale_page_seconds:600,actual_backend:true,post_count:1,clock_failure_no_post:true,actual_local_orders:1,production_authorized:false},null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
