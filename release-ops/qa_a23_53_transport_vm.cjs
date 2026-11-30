const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const src=fs.readFileSync(process.argv[2],'utf8');
const key='sokna:staff-command-ledger:v1:/:qa-synthetic',id='qa-order-001',kind='table_draft.finalize_atomic';
const commit={ok:true,state:'committed',result:{success:true,atomic:true,order_id:123,order_number:123}};
const rejected={ok:true,state:'rejected',error_code:'session_changed',result:{success:false,_transport_trace:{local_state:'rejected',trace_id:'skt1-123'}}};
const expired={ok:true,state:'expired',error_code:'command_expired_before_claim',result:{}},absent={ok:false,error:'not_found'},results=[];
function make({row={},lan=absent,pub=absent,lanConfigured=true,failDurable=false,empty=false}={}){
 const map=new Map(empty?[]:[[key,JSON.stringify([{request_id:id,kind,table_id:9,session_id:10,fingerprint:'synthetic',route:'public',keep_until:Date.now()+60000,...row}])]]);
 const storage={getItem:k=>map.get(k)??null,setItem:(k,v)=>{if(failDurable)throw Error('quota');map.set(k,v)},removeItem:k=>map.delete(k)};const session=new Map();const sess={getItem:k=>session.get(k)??null,setItem:(k,v)=>session.set(k,v),removeItem:k=>session.delete(k)};const calls=[],events=[];
 const win={SoknaLocale:{nowInstant:()=>new Date().toISOString()},__SOKNA_STAFF_TRANSPORT_TEST__:{resultTimeoutMs:80,workflowDeadlineMs:120,pollIntervalMs:5}};
 const c={window:win,document:{body:{dataset:{projectionId:'qa-synthetic',lanBaseUrl:lanConfigured?'https://lan.example.invalid':'',lanToken:'synthetic',lanPrevalidated:'1',canOrder:'1'}},hidden:true,addEventListener(){},dispatchEvent(e){events.push(e)}},localStorage:storage,sessionStorage:sess,location:{href:'https://public.example.invalid/staff/'},navigator:{},CustomEvent:class{constructor(type,options={}){this.type=type;this.detail=options.detail}},URL,URLSearchParams,AbortController,performance,Date,JSON,console,setTimeout,clearTimeout,setInterval:()=>0,queueMicrotask:()=>{},fetch:async(url,opt)=>{
 const u=new URL(url,'https://public.example.invalid'),isLan=u.hostname==='lan.example.invalid',action=u.searchParams.get('action'),method=opt.method||'GET';calls.push({route:isLan?'lan':'public',method,path:u.pathname,action,id:u.searchParams.get('request_id')});
 let obj;if(action==='health')obj={ok:true,mode:'local_lan',projection_id:'qa-synthetic',transport:{realtime_kinds:[kind]}};else if(u.pathname.endsWith('/read')||action==='read')obj={ok:true,stale:false,connectivity:{local_fresh:true},payload:{hall:{tables:[],final_amount_rial:false},orders:[],waiter_calls:[]}};else if(method==='POST')obj={ok:true,state:'queued'};else {obj=isLan?lan:pub;if(isLan&&obj.ok===true)obj={request_id:id,...obj};}
 return {ok:obj.ok!==false,status:obj.ok===false?404:200,json:async()=>obj};}};win.addEventListener=()=>{};vm.createContext(c);vm.runInContext(src,c);return {a:win.SoknaHallTransport.orderTransport,win,map,session,calls,events};
}
async function test(label,config,state,remain){const h=make(config);const r=await h.a.reconcilePendingFinalization(9);assert.equal(r.state,state,label);if(state==='committed'){const row=h.a.pendingFinalizationForTable(9);assert(row?.confirmed_result?.order_id===123,label+' durable terminal receipt');assert.equal(h.a.acknowledgeFinalization(id,'wrong'),false);assert.equal(h.a.acknowledgeFinalization(id,row.fingerprint),true);}assert.equal(!!h.a.pendingFinalizationForTable(9),remain,label);assert.equal(h.calls.filter(c=>c.method==='POST').length,0,label);assert(h.calls.filter(c=>c.id).every(c=>c.id===id));results.push({label,state,remain,lan:h.calls.filter(x=>x.route==='lan').length,public:h.calls.filter(x=>x.route==='public').length,posts:0});return h;}
(async()=>{
 await test('legacy public route -> LAN committed, public absent',{lan:commit},'committed',false);
 await test('legacy public route -> LAN committed, public expired',{lan:commit,pub:expired},'committed',false);
 await test('legacy public expiry without LAN receipt',{pub:expired},'pending',true);
 await test('legacy public expiry no LAN configured',{pub:expired,lanConfigured:false},'pending',true);
 await test('new public-only expiry',{row:{route_history_v:1,lan_attempted:false,public_attempted:true},pub:expired},'rejected',false);
 await test('both routes attempted expiry',{row:{route_history_v:1,lan_attempted:true,public_attempted:true},pub:expired},'pending',true);
 await test('legacy expired retention still fenced',{row:{keep_until:Date.now()-1}},'pending',true);
 await test('legacy expired retention recovers original',{row:{keep_until:Date.now()-1},lan:commit},'committed',false);
 await test('LAN canonical rejection',{lan:rejected,pub:expired},'rejected',false);
 await test('public canonical rejection even when LAN unavailable',{pub:rejected,lanConfigured:false},'rejected',false);
 await test('public rejection without canonical trace',{pub:{ok:true,state:'rejected',error_code:'forbidden',result:{success:false}},lanConfigured:false},'pending',true);
 await test('request identity conflict remains unknown',{pub:{...rejected,error_code:'request_id_conflict'}},'pending',true);
 await test('malformed committed result remains unknown',{lan:{...commit,result:{success:true}},pub:{...commit,result:{success:true}}},'pending',true);
 await test('LAN wrong receipt identity ignored',{lan:{...commit,request_id:'different'}},'pending',true);
 await test('Public commit after LAN missing',{pub:commit},'committed',false);
 await test('unknown review remains fenced',{lan:{ok:true,state:'unknown_review'},pub:{ok:true,state:'unknown_review'}},'pending',true);
 const h=make({lan:commit});await assert.rejects(h.a.finalizeAtomic({table_id:9,expected_session_id:10,items:[{id:222,quantity:3}]}),e=>e.blocked_before_send===true);assert.equal(h.calls.filter(c=>c.method==='POST').length,0);results.push({label:'new edited cart is not treated as previous commit',posts:0});
 const d=make({empty:true,lanConfigured:false,failDurable:true});await d.win.SoknaPublicRealtime.model('operations');await assert.rejects(d.a.finalizeAtomic({table_id:9,expected_session_id:10,items:[{id:222,quantity:3}]}),e=>e.blocked_before_send===true);assert.equal(d.calls.filter(c=>c.method==='POST').length,0);results.push({label:'durable ledger failure prevents POST',posts:0});
 const x=make({empty:true,lanConfigured:false});await x.win.SoknaPublicRealtime.model('operations');await assert.rejects(x.a.finalizeAtomic({table_id:9,expected_session_id:10,items:[{id:222,quantity:3}]}));const row=JSON.parse(x.map.get(key))[0];assert.equal(row.route_history_v,1);assert.equal(row.lan_attempted,false);assert.equal(row.public_attempted,true);assert.equal(row.keep_until,Number.MAX_SAFE_INTEGER);assert.equal(x.calls.filter(c=>c.method==='POST').length,1);results.push({label:'new public-only intent history persisted before POST',posts:1});
 const durable=make({lan:commit});let c=await durable.a.reconcilePendingFinalization(9);assert.equal(c.state,'committed');const receipt=JSON.parse(durable.map.get(key))[0];const reopened=make({row:receipt,lanConfigured:false});const recovered=await reopened.a.reconcilePendingFinalization(9);assert.equal(recovered.state,'committed');assert.equal(reopened.calls.length,0);assert.equal(reopened.a.acknowledgeFinalization(id,'synthetic'),true);results.push({label:'confirmed receipt persists across restart until matching acknowledgement',posts:0});
 console.log(JSON.stringify({status:'PASS_TARGETED_TRANSPORT_VM',cases:results,actual_network:false,production_authorized:false},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
