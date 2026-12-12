import os,pathlib,runpy,subprocess
P=pathlib.Path;here=P(__file__).parent
runpy.run_path(str(here/'ops05-recovery-prepare-c07.py'))
local=P(os.environ['RUNNER_TEMP'])/'ops'/'local'
def change(p,a,b):
 s=p.read_text();assert s.count(a)==1,(str(p),a,s.count(a));p.write_text(s.replace(a,b))
p=local/'src/Domain/Integrations/AccommodationService.php'
change(p,"'reservation_status'=>$state];if(count($out)>=30)","'reservation_status'=>$state,'partial_eligible'=>is_array($rooms)&&array_is_list($rooms)&&count($rooms)===1&&is_string($rooms[0])&&trim($rooms[0])!==''];if(count($out)>=30)")
p=local/'public/assets/hall-settlement-v32.js'
s=p.read_text()
def one(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
one(" return hold;\n}",""" if(hold.type==='accommodation'&&hold.partial){
  const p=hold.prepare_payload;if(!p||p.mode!=='itemized'||p.action!=='accommodation_prepare'||Number(p.session_id)!==Number(hold.session_id)||p.reservation_code!==hold.reservation_code||!Array.isArray(p.selection)||!p.selection.length||!/^[A-Za-z0-9._:-]{8,96}$/.test(String(p.request_id||'')))throw new Error('اطلاعات درخواست جزئی اقامتگاه ناقص است؛ بررسی مالی لازم است.');
 }
 return hold;
}""")
one(" const retry=accommodation?'':"," const retry=accommodation?(hold.partial&&['prepared','unconfirmed','failed','remote_result_unknown'].includes(state.accommodationRecoveryState)?'<button class=\"sc-button sc-button--secondary\" type=\"button\" data-settle-house-resume>ادامه یا بازیابی همان انتقال</button>':''):")
one("session_id=${encodeURIComponent(hold.session_id)}`);","session_id=${encodeURIComponent(hold.session_id)}${hold.partial?'&prepare_request_id='+encodeURIComponent(hold.prepare_payload.request_id)+(hold.transfer_id?'&transfer_id='+encodeURIComponent(hold.transfer_id):''):''}`);")
one("  state.accommodationRecoveryState=String(r.state||'unknown');","  state.accommodationRecoveryState=String(r.state||'unknown');")
one(" }catch(e){state.error=e.message||'استعلام انتقال ناموفق بود. انتقال را دوباره نفرستید.'}","  if(hold.partial&&state.accommodationRecoveryState==='remote_result_unknown')state.error='نتیجه ارسال نامعلوم است؛ تنها بازیابی صریح همان شناسه مجاز است.';\n }catch(e){state.accommodationRecoveryState='';state.error=e.message||'استعلام انتقال ناموفق بود. انتقال را دوباره نفرستید.'}")
one("async function finalizePostedAccommodation(){","""async function resumePartialAccommodation(){
 const h=state.pendingAccommodation,phase=state.accommodationRecoveryState;
 if(!h?.partial||state.busy||!['prepared','unconfirmed','failed','remote_result_unknown'].includes(phase))return;
 state.busy=true;state.accommodationRecoveryState='';state.error='';render();
 try{
  if(phase==='unconfirmed'){
   const p=await post(financeApi,h.prepare_payload);
   const id=Number(p.result?.id||p.result?.transfer_id||0);
   if(!Number.isSafeInteger(id)||id<1)throw new Error('شناسه آماده سازی دریافت نشد.');
   h.transfer_id=id;saveFinancialHold(h);
  }
  if(!Number.isSafeInteger(Number(h.transfer_id))||Number(h.transfer_id)<1)throw new Error('شناسه انتقال مشخص نیست.');
  const answer=await post(financeApi,{action:phase==='remote_result_unknown'?'accommodation_recover':'accommodation_charge',transfer_id:Number(h.transfer_id),prepare_request_id:h.prepare_payload.request_id});
  assertSettleReceipt(answer,{session_id:h.session_id,destination:'accommodation'});
  clearFinancialHold();state.pendingAccommodation=null;state.busy=false;await complete(answer);
 }catch(e){state.error=e.message||'نتیجه قطعی نیست؛ وضعیت را دوباره بررسی کنید.';state.busy=false;render();}
}
async function finalizePostedAccommodation(){""")
a=s.index('function renderItemized()');b=s.index('function renderSubscriber()',a);part=s[a:b];anchor='${tenderBox(total,total>0)}${receiptToggle()}'
assert part.count(anchor)==1
part=part.replace(anchor,anchor+"${settleFeature('accommodation')&&state.accommodationEnabled&&review&&!review.loading&&total>0&&itemSelection().length?'<button class=\"sc-button sc-button--secondary\" type=\"button\" data-settle-house-partial>ثبت اقلام انتخابی در حساب اقامتگاه</button>':''}")
s=s[:a]+part+s[b:]
a=s.index('function renderAccommodation()');b=s.index('\nfunction ',a+1);part=s[a:b]
assert part.count('${messages()}${accountBox()}')==1
part=part.replace('${messages()}${accountBox()}',"${messages()}${accountBox(Boolean(state.partialHouse))}${state.partialHouse?`<div class=\"sui-settlement-info\">مبلغ اقلام انتخاب شده (نه کل مانده): <strong>${finalMoney(Number(state.review?.total||0))}</strong></div>`:''}")
part=part.replace('finalMoney(Number(state.account?.remaining_total||0))','finalMoney(Number(state.partialHouse?state.review?.total:state.account?.remaining_total)||0)')
s=s[:a]+part+s[b:]
one("state.reservationResults=Array.isArray(j.rows)?j.rows:[];","state.reservationResults=Array.isArray(j.rows)?j.rows.filter(r=>!state.partialHouse||r.partial_eligible===true):[];")
one("    // Persist BEFORE prepare:","""    if(state.partialHouse){
     if(state.selectedReservation.partial_eligible!==true||!state.review||state.review.loading||Number(state.review.total)<=0||!itemSelection().length)throw new Error('اقلام یا رزرو معتبر نیست.');
     hold.partial=true;hold.prepare_payload={action:'accommodation_prepare',...expected(),mode:'itemized',request_id:rid('house-partial'),selection:itemSelection(),reservation_code:hold.reservation_code};
    }
    // Persist BEFORE prepare:""")
one("const prepared=await post(financeApi,{action:'accommodation_prepare',","const prepared=await post(financeApi,hold.partial?hold.prepare_payload:{action:'accommodation_prepare',")
one("if(e.target.closest('[data-settle-accommodation-finalize]'))","if(e.target.closest('[data-settle-house-resume]'))return void resumePartialAccommodation();if(e.target.closest('[data-settle-accommodation-finalize]'))")
one("const v=e.target.closest('[data-settle-view]');if(v){","""if(e.target.closest('[data-settle-house-partial]')){
  if(unresolvedSettlement()||!state.review||state.review.loading||!itemSelection().length||Number(state.review.total)<=0)return;
  invalidateItemizedReview();state.partialHouse=true;state.partialSubscriber=false;state.view='accommodation';state.selectedReservation=null;state.reservationResults=[];state.reservationQuery='';state.reservationSearchState='idle';state.error='';render();return;
 }const v=e.target.closest('[data-settle-view]');if(v){state.partialHouse=false;""")
p.write_text(s)
subprocess.run(['node','--check',str(p)],check=True)
subprocess.run(['php','-l',str(local/'src/Domain/Integrations/AccommodationService.php')],check=True)
print('PASS Local itemized House UI candidate using existing durable hold and explicit recovery')
