import os,pathlib,runpy,subprocess
P=pathlib.Path;here=P(__file__).parent
runpy.run_path(str(here/'ops05-relay-prepare-c07.py'))
w=P(os.environ['RUNNER_TEMP'])/'ops';local=w/'local';public=w/'public'
def change(p,a,b):
 s=p.read_text();assert s.count(a)==1,(str(p),a,s.count(a));p.write_text(s.replace(a,b))
# Negotiated capability comes from an authenticated fresh Local operations projection.
p=local/'src/Domain/PublicEdge/PublicProjectionBuilder.php'
change(p,"'finance_projection'=>$finance['state'],","'finance_projection'=>$finance['state']+['accommodation_itemized_contract'=>1],")
p=public/'src/Remote/RemoteStaffPageRenderer.php'
change(p,"'settlement_accommodation'=>false","'settlement_accommodation'=>$canCashier")
p=public/'assets/staff-app/public-hall-transport.js'
change(p,"previewPrintContractReady=false;","previewPrintContractReady=false,houseContractReady=false;")
change(p,"return {j,p,h};}","houseContractReady=j.stale!==true&&p.finance_projection?.status==='ready'&&p.finance_projection?.accommodation_itemized_contract===1&&h.accommodation_enabled===true;return {j,p,h};}")
change(p,"accommodation_enabled:typeof h.accommodation_enabled==='boolean'?h.accommodation_enabled:null","accommodation_enabled:houseContractReady")
change(p,"async function financeRequest(url,opt={}){const parsed=absolute(url),action=String(parsed.searchParams.get('action')||'');","""async function financeRequest(url,opt={}){const parsed=absolute(url),action=String(parsed.searchParams.get('action')||'');
 if(['reservation_search','accommodation_transfer_status'].includes(action)){
  await operations();if(!caps().cashier||!houseContractReady||!liveMutationReady())throw requestError('local_unavailable','مسیر اقامتگاه در نسخه فعلی یا ارتباط تازه در دسترس نیست.');
  if(action==='reservation_search'){const r=await realtime('settlement.accommodation_search',{q:String(parsed.searchParams.get('q')||''),client_read:uid('house-read')});return {success:true,rows:r.rows||[]};}
  const p={session_id:Number(parsed.searchParams.get('session_id')||0),prepare_request_id:String(parsed.searchParams.get('prepare_request_id')||''),client_read:uid('house-read')};
  if(parsed.searchParams.has('transfer_id'))p.transfer_id=Number(parsed.searchParams.get('transfer_id'));
  return {success:true,result:await realtime('settlement.accommodation_status',p)};
 }""")
change(p,"const action=String(p.action||'');delete p.action;if(action==='late_served_catalog')","""const action=String(p.action||'');delete p.action;
 if(['accommodation_prepare','accommodation_charge','accommodation_recover','accommodation_finalize'].includes(action)){
  await operations();if(!caps().cashier||!houseContractReady||!liveMutationReady())throw requestError('local_unavailable','مسیر اقامتگاه آماده نیست.');
  if(action==='accommodation_prepare'){p.prepare_request_id=String(p.request_id||'');delete p.request_id;}
  if(!/^[A-Za-z0-9._:-]{8,96}$/.test(String(p.prepare_request_id||''))||!Number.isSafeInteger(Number(p.session_id))||Number(p.session_id)<1)throw requestError('invalid_request_id');
  // New transport command only; the business transfer identity and immutable financial
  // payload are held by the modal and verified independently by the Local domain.
  p.client_attempt=uid('house-explicit');const result=await realtime('settlement.'+action,p);
  if(result.success===false)throw requestError(result.code||'request_pending',result.message);
  return {success:true,result};
 }
 if(action==='late_served_catalog')""")
# Re-use the exact Local hold and recovery functions in the paired modal.
p=public/'assets/hall-settlement-v32.js'
s=p.read_text();source=(local/'public/assets/hall-settlement-v32.js').read_text()
def one(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
a=source.index('const SETTLEMENT_PENDING_KEY=');b=source.index('const settlementFocusable=',a)
hold=source[a:b];a=hold.index('async function checkSettlementStatus()');b=hold.index('async function checkAccommodationStatus()',a);hold=hold[:a]+hold[b:]
# On Public the domain hold is separate from the transport ledger. Only exact
# accommodation receipts with complete identity can release the domain hold.
hold=hold.replace("transfer_id:Number(h.transfer_id),prepare_request_id:h.prepare_payload.request_id","transfer_id:Number(h.transfer_id),session_id:Number(h.session_id),prepare_request_id:h.prepare_payload.request_id")
hold=hold.replace("action:'accommodation_finalize',transfer_id:Number(hold.transfer_id)","action:'accommodation_finalize',transfer_id:Number(hold.transfer_id),session_id:Number(hold.session_id),prepare_request_id:hold.prepare_payload.request_id")
hold=hold.replace(" const finalize=accommodation&&state.accommodationRecoveryState", " const finalize=accommodation&&state.accommodationRecoveryState")
hold=hold.replace(" if(hold.type==='settlement'&&", " if(hold.type==='settlement')throw new Error('ابتدا تسویه قبلی را در دفتر مالی تعیین تکلیف کنید.');\n if(hold.type==='settlement'&&")
hold=hold.replace(" if(hold.type==='accommodation'&&hold.partial){"," if(!hold.partial)throw new Error('انتقال پیشین نیازمند بررسی دفتر مالی است.');\n if(hold.type==='accommodation'&&hold.partial){")
one("const settlementFocusable=","""function assertSettleReceipt(answer,payload){
 const item=answer?.result?.local||answer?.result||answer;
 if(!Number.isSafeInteger(item?.settlement_id)||item.settlement_id<1||Number(item.session_id)!==Number(payload.session_id)||item.destination!==payload.destination||typeof item.invoice_number!=='string'||!item.invoice_number.trim()||typeof item.closes_session!=='boolean')throw new Error('رسید قطعی انتقال معتبر نیست؛ همان انتقال را بررسی کنید.');
 return answer;
}
"""+hold+"const settlementFocusable=")
one("function renderEntry(){","""async function submitPublicPartialHouse(){
 if(state.busy||state.pendingRequestId||state.pendingAccommodation||state.receiptUnverified||!state.partialHouse||!state.accommodationEnabled||state.selectedReservation?.partial_eligible!==true||!state.review||state.review.loading||Number(state.review.total)<=0||!itemSelection().length||settlementCurrencyDrifted())return;
 try{
  if(readFinancialHold())throw new Error('ابتدا انتقال قبلی را تعیین تکلیف کنید.');
  const hold={type:'accommodation',kind:'accommodation',partial:true,session_id:Number(state.account.session.id),reservation_code:String(state.selectedReservation.reservation_code),transfer_id:0,phase:'preparing'};
  hold.prepare_payload={action:'accommodation_prepare',...expected(),mode:'itemized',request_id:rid('house-partial'),selection:itemSelection(),reservation_code:hold.reservation_code};
  saveFinancialHold(hold);state.pendingAccommodation=hold;state.accommodationRecoveryState='unconfirmed';
 }catch(e){state.error=e.message;render();return;}
 return resumePartialAccommodation();
}
function renderEntry(){""")
a=s.index('function renderEntry()');b=s.index('function tenderBox',a);part=s[a:b]
assert part.count('data-settle-view="accommodation"')==1
part=part.replace('data-settle-view="accommodation"','data-settle-view="itemized"').replace('جست‌وجوی رزرو و انتقال کل مانده','انتخاب اقلام و ثبت در رزرو')
s=s[:a]+part+s[b:]
a=s.index('function renderItemized()');b=s.index('function renderSubscriber()',a);part=s[a:b]
anchor='${tenderBox(total,total>0)}${receiptToggle()}'
assert part.count(anchor)==1
part=part.replace(anchor,anchor+"${settleFeature('accommodation')&&state.accommodationEnabled&&!state.pendingRequestId&&review&&!review.loading&&total>0&&itemSelection().length?'<button class=\"sc-button sc-button--secondary\" type=\"button\" data-settle-house-partial>ثبت اقلام انتخابی در حساب اقامتگاه</button>':''}")
s=s[:a]+part+s[b:]
a=s.index('function renderAccommodation()');b=s.index('\nfunction ',a+1);part=s[a:b]
assert part.count('${messages()}${accountBox()}')==1
part=part.replace('${messages()}${accountBox()}',"${messages()}${accountBox(true)}<div class=\"sui-settlement-info\">مبلغ اقلام انتخاب شده (نه کل مانده): <strong>${finalMoney(Number(state.review?.total||0))}</strong></div>")
part=part.replace('finalMoney(Number(state.account?.remaining_total||0))','finalMoney(Number(state.review?.total||0))')
s=s[:a]+part+s[b:]
one("state.reservationResults=Array.isArray(j.rows)?j.rows:[];","state.reservationResults=Array.isArray(j.rows)?j.rows.filter(r=>r.partial_eligible===true):[];")
one("let body=state.view===","let body=state.pendingAccommodation?financialHoldPanel():state.view===")
one("const currencyAtOpen=settlementCurrencyToken();const previousRequest=","const currencyAtOpen=settlementCurrencyToken();let hold=null;try{hold=readFinancialHold()}catch(e){window.SoknaUI?.toast?.(e.message,{tone:'danger'});return false}if(hold&&Number(hold.session_id)!==Number(account.session.id)){window.SoknaUI?.toast?.('ابتدا انتقال قبلی این تب را تعیین تکلیف کنید.',{tone:'danger'});return false}const previousRequest=")
one("if(currencyAtOpen===null&&!previousRequest)","if(currencyAtOpen===null&&!previousRequest&&!hold)")
one("state.pendingRequestId=String(previousRequest?.request_id||'');render();","state.pendingRequestId=String(previousRequest?.request_id||'');state.pendingAccommodation=hold;state.accommodationRecoveryState='';render();")
one("function close(){","function close(){if(state.pendingAccommodation){state.error='ابتدا نتیجه همان انتقال را بررسی کنید.';render();return;}")
one("async function submit(kind){if(state.busy","async function submit(kind){if(state.pendingAccommodation)return checkAccommodationStatus();if(kind==='accommodation')return submitPublicPartialHouse();if(state.busy")
one("mount.addEventListener('click',e=>{","""mount.addEventListener('click',e=>{
 if(e.target.closest('[data-settle-check-status]')){void checkAccommodationStatus();return}
 if(e.target.closest('[data-settle-house-resume]')){void resumePartialAccommodation();return}
 if(e.target.closest('[data-settle-accommodation-finalize]')){void finalizePostedAccommodation();return}
 if(state.pendingAccommodation)return;
 if(e.target.closest('[data-settle-house-partial]')){
  if(state.busy||state.pendingRequestId||state.receiptUnverified||!state.review||state.review.loading||!itemSelection().length||Number(state.review.total)<=0)return;
  invalidateItemizedReview();state.partialHouse=true;state.partialSubscriber=false;state.view='accommodation';state.selectedReservation=null;state.reservationResults=[];state.reservationQuery='';state.reservationSearchState='idle';state.error='';render();return;
 }""")
one("const v=e.target.closest('[data-settle-view]');if(v){","const v=e.target.closest('[data-settle-view]');if(v){state.partialHouse=false;")
# A late entry cannot hide an unresolved House hold.
one("if(!open(account,options))return false;void showLate();","if(!open(account,options))return false;if(!state.pendingAccommodation)void showLate();")
p.write_text(s)
for p in [public/'assets/hall-settlement-v32.js',public/'assets/staff-app/public-hall-transport.js']:subprocess.run(['node','--check',str(p)],check=True)
for p in [local/'src/Domain/PublicEdge/PublicProjectionBuilder.php',public/'src/Remote/RemoteStaffPageRenderer.php']:subprocess.run(['php','-l',str(p)],check=True)
print('PASS paired Public/LAN UI candidate: same durable hold, signed capability, external saga')
