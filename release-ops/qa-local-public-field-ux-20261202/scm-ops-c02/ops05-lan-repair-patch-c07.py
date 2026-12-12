"""Apply a bounded transport repair to verified JZ source in disposable CI."""
import pathlib,sys,subprocess
def change(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b)
def patch(root):
    f=pathlib.Path(root)/'assets/staff-app/public-hall-transport.js'
    s=f.read_text(encoding='utf-8')
    s=change(s,"const modelMetaFor=key=>","""const houseMutations=new Set(['settlement.accommodation_prepare','settlement.accommodation_charge','settlement.accommodation_recover','settlement.accommodation_finalize']);
const isHouseMutation=kind=>houseMutations.has(kind);
const isHouseKind=kind=>String(kind).startsWith('settlement.accommodation_');
function houseTrace(phase,kind='',route='',requestId='',extra={}){
 document.dispatchEvent(new CustomEvent('sokna:house-transport-trace',{detail:{phase,kind,route,correlation:requestId?hashText128(requestId):'',...extra}}));
}
const modelMetaFor=key=>""")
    s=change(s,"if(!row){if(kind==='table_draft.finalize_atomic'){","if(!row){if(kind==='table_draft.finalize_atomic'||isHouseMutation(kind)){")
    s=change(s,"if(row.kind==='table_draft.finalize_atomic'){if(route==='lan')","if(row.kind==='table_draft.finalize_atomic'||isHouseMutation(row.kind)){if(route==='lan')")
    s=change(s,"if(lanState==='ready'&&routeHint!=='public'){try{const lr=await lanJson('realtime_result'","if((lanState==='ready'||(isHouseMutation(kind)&&routeHint==='lan'&&lanConfigured()))&&routeHint!=='public'){try{const lr=await lanJson('realtime_result'")
    s=change(s,"const state=String(lr.state||'');if(['committed'","const state=String(lr.state||'');if(isHouseMutation(kind))houseTrace('receipt',kind,'lan',requestId,{state});if(['committed'")
    s=change(s,"if(!OFFLINE_LAN_BOOTSTRAP&&!(isCustomerPrint(kind)&&routeHint==='lan')){try{const r=await json(u('/api/staff/realtime/result')","if(!OFFLINE_LAN_BOOTSTRAP&&!((isCustomerPrint(kind)||isHouseMutation(kind))&&routeHint==='lan')){try{const r=await json(u('/api/staff/realtime/result')")
    s=change(s,"let routeHint=String(record.route||''),recovered=null,correctionLanAttempted=false,previewLanAttempted=false;if(remembered.reused){recovered=await readCommandResult(requestId,'',Math.min(deadlineAt,Date.now()+900),routeHint,kind);if(recovered)return recovered;}","""let routeHint=String(record.route||''),recovered=null,correctionLanAttempted=false,previewLanAttempted=false,houseLanAttempted=false;
 if(remembered.reused){recovered=await readCommandResult(requestId,'',Math.min(deadlineAt,Date.now()+900),routeHint,kind);if(recovered)return recovered;if(isHouseMutation(kind)&&routeHint){const e=requestError('request_pending');e.unknown_outcome=true;e.request_id=requestId;throw e;}}
 if(isHouseKind(kind)){if(lanConfigured()&&lanState!=='ready'&&Date.now()>=lanDisabledUntil)await probeLan(false);routeHint=lanState==='ready'&&lanRealtimeKinds!==null&&lanRealtimeKinds.has(kind)?'lan':'public';}
""")
    s=change(s,"if(!OFFLINE_LAN_BOOTSTRAP&&lanConfigured()&&Date.now()>=lanDisabledUntil&&(lanState==='ready'||(stale&&lanState==='unknown')))","if(!isHouseKind(kind)&&!OFFLINE_LAN_BOOTSTRAP&&lanConfigured()&&Date.now()>=lanDisabledUntil&&(lanState==='ready'||(stale&&lanState==='unknown')))")
    s=change(s,"routeHint='lan';if(isCustomerPrint(kind))previewLanAttempted=true;","routeHint='lan';if(isHouseMutation(kind)){houseLanAttempted=true;houseTrace('send',kind,'lan',requestId,{prepare_ref:hashText128(String(payload.prepare_request_id||'')),transfer_ref:hashText128(String(payload.transfer_id||0))});}if(isCustomerPrint(kind))previewLanAttempted=true;")
    s=change(s,"else if(!e?.blocked_before_send)suspendLan(code||'write_failed',3000);","else if(!e?.blocked_before_send&&!(isHouseMutation(kind)&&e?.unknown_outcome))suspendLan(code||'write_failed',3000);")
    s=change(s,"if(!isCustomerPrint(kind)&&kind!=='table_draft.finalize_atomic'&&code!=='unsupported_kind'","if(!isCustomerPrint(kind)&&!isHouseMutation(kind)&&kind!=='table_draft.finalize_atomic'&&code!=='unsupported_kind'")
    s=change(s," if(isCustomerPrint(kind)&&previewLanAttempted){",""" if(houseLanAttempted){
  houseTrace('reconcile',kind,'lan',requestId);
  const existing=await readCommandResult(requestId,'',deadlineAt,'lan',kind);
  if(existing)return existing;
  const e=requestError('request_pending','نتیجه انتقال در شبکه داخلی نامعلوم است؛ تنها وضعیت همان شناسه بررسی شود.');
  e.request_id=requestId;e.unknown_outcome=true;throw e;
 }
 if(isCustomerPrint(kind)&&previewLanAttempted){""")
    s=change(s,"markCommandRoute(requestId,'public',kind);routeHint='public';let initialTrace='';","markCommandRoute(requestId,'public',kind);routeHint='public';if(isHouseMutation(kind))houseTrace('send',kind,'public',requestId,{prepare_ref:hashText128(String(payload.prepare_request_id||'')),transfer_ref:hashText128(String(payload.transfer_id||0))});let initialTrace='';")
    s=change(s,"previewPrintContractReady=false,houseContractReady=false;","previewPrintContractReady=false,houseContractReady=false,houseIdentityContract=false;")
    s=change(s,"houseContractReady=j.stale!==true&&p.finance_projection?.status==='ready'&&p.finance_projection?.accommodation_itemized_contract===1&&h.accommodation_enabled===true;","houseIdentityContract=p.finance_projection?.accommodation_itemized_contract===1;houseContractReady=j.stale!==true&&p.finance_projection?.status==='ready'&&houseIdentityContract&&h.accommodation_enabled===true;houseTrace('model','operations',modelMetaFor('operations').transport,'',{finance_state:String(p.finance_projection?.status||''),contract:houseIdentityContract,ready:houseContractReady,stale:j.stale===true});")
    s=change(s,"async function financeRequest(url,opt={}){","""async function authorizeHouse(kind,fresh){
 if(!caps().cashier)throw requestError('forbidden');
 if(fresh){await operations();if(!houseContractReady)throw requestError('local_unavailable','مسیر اقامتگاه برای ثبت تازه آماده نیست.');}
 else if(!houseIdentityContract){try{await operations()}catch{/* A live authenticated advertised LAN capability can independently authorize status. */}}
 if(!fresh&&lanConfigured()&&lanState!=='ready')await probeLan(true);
 const lanAuthorized=lanState==='ready'&&lanRealtimeKinds!==null&&lanRealtimeKinds.has(kind);
 if((!fresh&&!houseIdentityContract&&!lanAuthorized)||!liveMutationReady()||(!publicCommandReady&&!lanAuthorized))throw requestError('local_unavailable','مسیر پیگیری انتقال در دسترس نیست؛ شناسه قبلی محفوظ است.');
}
async function financeRequest(url,opt={}){""")
    s=change(s,"await operations();if(!caps().cashier||!houseContractReady||!liveMutationReady())throw requestError('local_unavailable','مسیر اقامتگاه در نسخه فعلی یا ارتباط تازه در دسترس نیست.');","await authorizeHouse(action==='reservation_search'?'settlement.accommodation_search':'settlement.accommodation_status',action==='reservation_search');")
    s=change(s,"await operations();if(!caps().cashier||!houseContractReady||!liveMutationReady())throw requestError('local_unavailable','مسیر اقامتگاه آماده نیست.');","await authorizeHouse('settlement.'+action,action==='accommodation_prepare');")
    # Domain authorization, signed live route, exact transfer/prepare identity
    # and account signature checks remain unchanged. No new prepare when
    # finance projection is blocked.
    f.write_text(s,encoding='utf-8')
    subprocess.run(['node','--check',str(f)],check=True)
    print('PASS scoped Public external financial transport syntax')
    h=pathlib.Path(root)/'assets/staff-app/hall-workspace.js'
    s=h.read_text(encoding='utf-8')
    s=change(s,"let accountLoadSeq=0,hallLoadSeq=0;","let accountLoadSeq=0,hallLoadSeq=0,accountLoadTask=null,settlementOpening=false;")
    s=change(s,"async function loadAccount(id){","""function loadAccount(id){
 const desired=Number(id);if(desired<1||desired!==Number(selectedTableId))return Promise.resolve();
 if(accountLoadTask?.table===desired)return accountLoadTask.promise;
 const task={table:desired,promise:null};accountLoadTask=task;
 task.promise=loadAccountInternal(desired).finally(()=>{if(accountLoadTask===task)accountLoadTask=null});
 return task.promise;
}
async function loadAccountInternal(id){""")
    s=change(s,"async function settleHallAccount(){if(!financeAccount||!featureSettlement)return;","""async function settleHallAccount(){if(settlementOpening)return;settlementOpening=true;try{
 const table=Number(selectedTableId);
 if(!canCashier||!featureSettlement||table<1)throw new Error('این حساب برای تسویه آماده نیست.');
 if(accountLoadTask?.table===table)await accountLoadTask.promise;
 if(!financeAccount&&table===Number(selectedTableId))await loadAccount(table);
 if(table!==Number(selectedTableId)||!financeAccount||Number(account?.table?.session_id)!==Number(financeAccount.session?.id))throw new Error(financeError||'حساب مالی آماده نیست؛ دوباره بررسی کنید.');
""")
    s=change(s,"await load()}})}\nasync function detachAccountForFollowup","await load()}})}finally{settlementOpening=false;}}\nasync function detachAccountForFollowup")
    s=change(s,"discountOpen=false;settleHallAccount()","discountOpen=false;settleHallAccount().catch(err=>actionError(err,'تسویه'))")
    s=change(s,"()=>settleHallAccount());const bill","()=>settleHallAccount().catch(err=>actionError(err,'پیگیری تسویه')));const bill")
    h.write_text(s,encoding='utf-8')
    subprocess.run(['node','--check',str(h)],check=True)
    print('PASS coalesced Hall account refresh and observable settlement failure')

if __name__=='__main__':patch(sys.argv[1])
