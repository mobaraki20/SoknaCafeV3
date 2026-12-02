# Cumulative source-only QA builder; never produces an installable release.
import sys, hashlib, zipfile, io
from pathlib import Path
from tempfile import TemporaryDirectory
if len(sys.argv)!=3: raise SystemExit('usage: builder exact-231ha.zip empty-output-dir')
package=Path(sys.argv[1]); QA_WORK=Path(sys.argv[2]).resolve(); QA_BASE=QA_WORK/'baseline'
assert hashlib.sha256(package.read_bytes()).hexdigest()=='5014b19e320ff6ec769b0b5b61b7b7a660883ffcfec1fb18c8abfd68c6088485'
assert not QA_WORK.exists() or not any(QA_WORK.iterdir()), 'empty QA output required'
QA_BASE.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(package) as z: web=z.read('artifacts/local/web.zip')
with zipfile.ZipFile(io.BytesIO(web)) as z:
    assert z.testzip() is None
    for member in z.namelist():
        assert not member.startswith('/') and '..' not in Path(member).parts
    z.extractall(QA_BASE)
from pathlib import Path
import shutil, hashlib, json
R=QA_WORK; B=QA_BASE; W=R/'web'
if not W.exists():shutil.copytree(B,W)
changes={}
def edit(rel,fn):
 p=W/rel;s=(B/rel).read_text();t=fn(s);assert t!=s,rel;p.write_text(t);changes[rel]={'before':hashlib.sha256((B/rel).read_bytes()).hexdigest(),'after':hashlib.sha256(p.read_bytes()).hexdigest()}
def rep(s,a,b):
 assert s.count(a)==1,(a[:120],s.count(a));return s.replace(a,b,1)
# Persist authenticated user settings with existing JSON column, strict boolean.
edit('src/Domain/Account/UserUiPreferenceService.php',lambda s:rep(s,"        // Named report views", "        if(array_key_exists('toast_routine_enabled',$input)&&is_bool($input['toast_routine_enabled']))$out['toast_routine_enabled']=$input['toast_routine_enabled'];\n\n        // Named report views"))
# Existing preference queue provides acknowledged save, without a second writer in the same tab.
def prefs(s):
 s=rep(s,"const valid={theme:","const valid={toast_routine_enabled:v=>typeof v==='boolean',theme:")
 s=rep(s,"    cfg.values=j.preferences;retryFailures=0;","    if(Object.hasOwn(patch,'toast_routine_enabled')&&j.preferences.toast_routine_enabled!==patch.toast_routine_enabled)throw new Error('preference_receipt_invalid');\n    cfg.values=j.preferences;retryFailures=0;\n    document.dispatchEvent(new CustomEvent('sokna:ui-preferences-saved',{detail:{patch,values:cfg.values}}));")
 return s
edit('public/assets/user-ui-preferences.js',prefs)
edit('public/account/index.php',lambda s:rep(s,'      </form>\n    </section>\n  </div>\n</section>','''      </form>
      <form class="sc-card__body sc-form" data-toast-pref-form>
        <div class="sc-section-title"><div><h2>پیام‌های شناور</h2><p>پیام‌های عادی در گوشه صفحه؛ مستقل از اعلان روی دستگاه.</p></div></div>
        <label class="sc-check-line"><input type="checkbox" name="toast_routine_enabled" disabled> نمایش پیام‌های عادی و موفقیت عملیات</label>
        <small class="sc-help">خطاها، هشدارها و پیام‌های ضروری همیشه نمایش داده می‌شوند.</small>
        <div class="sc-actions"><button class="sc-button" type="submit" disabled>ذخیره تنظیم نمایش</button></div>
        <div class="sc-alert" role="status" aria-live="polite" data-toast-pref-status hidden></div>
      </form>
    </section>
  </div>
</section>'''))
# Saved state is explicit, never optimistic. No cross-user/browser localStorage seed.
edit('public/assets/account-workspace.js',lambda s:rep(s,'\nload();\n})();','''
const toastForm=$('[data-toast-pref-form]'),toastCfg=window.__SOKNA_UI_PREFERENCES__;
if(toastForm&&toastCfg?.mode==='local'&&toastCfg.endpoint){
  const field=toastForm.elements.toast_routine_enabled,submit=toastForm.querySelector('button[type=submit]'),feedback=toastForm.querySelector('[data-toast-pref-status]');
  let requested=null;
  const lock=busy=>{field.disabled=busy;submit.disabled=busy;};
  const show=(m,bad=false)=>{feedback.textContent=m;feedback.hidden=!m;feedback.classList.toggle('sc-alert--danger',bad);};
  field.checked=toastCfg.values?.toast_routine_enabled===true;lock(false);
  toastForm.addEventListener('submit',e=>{e.preventDefault();if(requested!==null)return;requested=field.checked;lock(true);show('در حال ذخیره تنظیم نمایش…');document.dispatchEvent(new CustomEvent('sokna:ui-preference-intent',{detail:{key:'toast_routine_enabled',value:requested}}));});
  document.addEventListener('sokna:ui-preferences-saved',e=>{if(requested===null||e.detail?.patch?.toast_routine_enabled!==requested)return;field.checked=e.detail?.values?.toast_routine_enabled===true;requested=null;lock(false);show('تنظیم نمایش ذخیره شد. در تب‌های دیگر، صفحه را تازه کنید.');});
  document.addEventListener('sokna:ui-preferences-sync-failed',()=>{if(requested===null)return;requested=null;field.checked=toastCfg.values?.toast_routine_enabled===true;lock(false);show('ذخیره تنظیم نمایش تأیید نشد؛ پیش از تغییر دوباره، تنظیمات را بازخوانی کنید.',true);});
}
load();
})();'''))
# Central UI policy. Critical messages never disappear because routine messages arrive.
def dialogs(s):
 s=rep(s,"  let activeToast=null;\n  const toast=(message,{tone='success',title='',duration=null,actionLabel='',onAction=null,key=''}={})=>{",'''  let activeToast=null;
  const waitingToasts=[];
  const rank=t=>t==='danger'?3:t==='warning'?2:1;
  // Unclassified feedback stays visible until its caller is explicitly reviewed.
  const routineAllowed=()=>window.__SOKNA_UI_PREFERENCES__?.mode!=='local'||window.__SOKNA_UI_PREFERENCES__?.values?.toast_routine_enabled===true;
  const drainToast=()=>{if(activeToast||!waitingToasts.length)return;waitingToasts.sort((a,b)=>rank(b.options.tone)-rank(a.options.tone));const next=waitingToasts.shift();toast(next.message,next.options);};
  const toast=(message,{tone='success',title='',duration=null,actionLabel='',onAction=null,key='',routine=false}={})=>{''')
 s=rep(s,"    if(!String(message||'').trim())return null;","    if(!String(message||'').trim())return null;\n    if(routine===true&&['success','info'].includes(safeTone)&&!(actionLabel&&typeof onAction==='function')&&!routineAllowed())return null;")
 s=rep(s,"    if(activeToast?.item.isConnected&&activeToast.item.parentElement!==region)activeToast.dismiss();","    if(activeToast?.item.isConnected&&activeToast.item.parentElement!==region)region.append(activeToast.item);")
 s=rep(s,"    if(safeTone!=='danger'&&previous&&previous.region===region&&now-previous.at<toastDedupeWindowMs)return activeToast?.item||null;\n    if(activeToast?.item.isConnected&&activeToast.tone==='danger'&&['info','success'].includes(safeTone))return activeToast.item;\n    activeToast?.dismiss?.();",'''    if(rank(safeTone)===1&&previous&&previous.region===region&&now-previous.at<toastDedupeWindowMs)return activeToast?.item||null;
    if(activeToast?.item.isConnected){
      const currentRank=rank(activeToast.tone),incomingRank=rank(safeTone);
      if(currentRank>1&&incomingRank===1)return activeToast.item;
      if(currentRank>1&&incomingRank>1){
        const next={message,options:{tone:safeTone,title,duration,actionLabel,onAction,key:identity,routine}};
        if(incomingRank<=currentRank){if(!waitingToasts.some(x=>x.options.key===identity))waitingToasts.push(next);return activeToast.item;}
        if(!waitingToasts.some(x=>x.options.key===activeToast.identity))waitingToasts.push(activeToast.replay);
      }
      activeToast.dismiss(false);
    }''')
 s=rep(s,"    const entry={identity,item,at:now,tone:safeTone,timer:null,dismiss:null};\n    entry.dismiss=()=>{if(entry.timer)clearTimeout(entry.timer);item.remove();if(activeToast===entry)activeToast=null;};",'''    const entry={identity,item,at:now,tone:safeTone,timer:null,dismiss:null,replay:{message,options:{tone:safeTone,title,duration,actionLabel,onAction,key:identity,routine}}};
    entry.dismiss=(advance=true)=>{if(entry.timer)clearTimeout(entry.timer);item.remove();if(activeToast===entry){activeToast=null;if(advance!==false)queueMicrotask(drainToast);}};''')
 # when save disables routine, remove only active routine; important messages are relocated from closed dialogs.
 s=rep(s,"  addEventListener('sokna:toast',event=>",'''  document.addEventListener('close',()=>queueMicrotask(()=>{if(activeToast?.item.isConnected)ensureToastRegion().append(activeToast.item)}),true);
  document.addEventListener('sokna:ui-preferences-saved',()=>{if(!routineAllowed()&&activeToast?.replay?.options?.routine===true&&rank(activeToast.tone)===1&&!activeToast.replay.options.actionLabel)activeToast.dismiss();});
  addEventListener('sokna:toast',event=>''')
 return s
edit('public/assets/ui-dialogs.js',dialogs)
edit('public/assets/product-ui.css',lambda s:rep(s,'.sc-toast{pointer-events:auto;','.sc-toast{pointer-events:none;')+'\n/* Toast body must not intercept operational controls. Only intentional actions remain interactive. */\n.sc-toast__action,.sc-toast__close{pointer-events:auto}\n')
# Mark only previously audited routine confirmations. Other success messages retain feedback until audited.
def hall(s):
 s=rep(s,"const toast=(m,tone='success',title='')=>window.SoknaUI?.toast?.(m,{tone,title});","const toast=(m,tone='success',title='',routine=false)=>window.SoknaUI?.toast?.(m,{tone,title,routine});")
 for a,b in [("toast(`سفارش ${L.integer(result?.order_number||0)} در حساب میز ثبت شد.`, 'success','ثبت سفارش');","toast(`سفارش ${L.integer(result?.order_number||0)} در حساب میز ثبت شد.`, 'success','ثبت سفارش',true);"),("toast('میز خالی بسته شد.');","toast('میز خالی بسته شد.','success','',true);"),("else toast(result.message||'حساب به میز جدید منتقل شد.','success','تغییر میز');","else toast(result.message||'حساب به میز جدید منتقل شد.','success','تغییر میز',true);"),("toast(`حساب از میز ${L.integer(completedMoveSource)} منتقل شد.`, 'success','انتقال میز');","toast(`حساب از میز ${L.integer(completedMoveSource)} منتقل شد.`, 'success','انتقال میز',true);")]:s=rep(s,a,b)
 # Read both snapshots before replacing in-memory financial state. Existing session and snapshot validation remains.
 a=s.index('async function loadFinanceAccount(');b=s.index('\n// QA10:',a)
 s=s[:a]+'''async function readFinanceAccount(latest){
    const sessionId=Number(latest?.table?.session_id||0);
    if(!canCashier||sessionId<1)return {value:null,error:''};
    const pending=Array.isArray(latest?.pending_orders)?latest.pending_orders.length:Number(latest?.table?.pending_order_count||0);
    if(pending>0)return {value:null,error:'ابتدا سفارش تازه را تأیید یا رد کنید.'};
    try{
        const j=await request(`${financeApi}?action=account&session_id=${encodeURIComponent(sessionId)}`),candidate=j.account||null;
        if(!candidate||Number(candidate.session?.id||0)!==sessionId)throw new Error('پاسخ مالی با نشست این میز تطبیق ندارد؛ اطلاعات را دوباره دریافت کنید.');
        return {value:candidate,error:''};
    }catch(e){return {value:null,error:e.message||'حساب مالی آماده نیست.'};}
}
''' +s[b:]
 s=rep(s,'let accountLoadSeq=0,hallLoadSeq=0,accountDraftScope=\'\';', '''let accountLoadSeq=0,hallLoadSeq=0,accountDraftScope='';
let printPointer=null,printFlight=false;
const printControlSelector='[data-account-print-control]';
accountPane.addEventListener('pointerdown',e=>{if(e.target.closest(printControlSelector))printPointer=e.pointerId;},true);
for(const type of ['pointerup','pointercancel'])window.addEventListener(type,e=>{if(e.pointerId===printPointer)printPointer=null;},true);
window.addEventListener('blur',()=>{printPointer=null});
const printInteraction=()=>Boolean(accountPane.querySelector('[data-account-print-menu]:not([hidden])'))||printPointer!==null;
const printContext=()=>JSON.stringify([account,financeAccount,financeError,mutationsAllowed(),Boolean(snap?.financial_stale)]);''')
 s=rep(s,'async function loadAccount(id){','async function loadAccount(id,background=false){')
 s=rep(s,'''        if(accountDraftScope!==incomingScope){
            resetAccountEditorForSession();accountDraftScope=incomingScope;
        }
        account=latest;financeAccount=null;financeError='';
        if(Number(account?.table?.session_id)>0)await loadFinanceAccount(Number(account.table.session_id),loadSeq);
        if(loadSeq!==accountLoadSeq||desired!==Number(selectedTableId))return;
        renderAccount();''','''        const previousContext=printContext();
        if(accountDraftScope!==incomingScope){
            resetAccountEditorForSession();accountDraftScope=incomingScope;
            account=null;financeAccount=null;financeError='';renderAccountEmpty('در حال دریافت حساب میز…');
        }
        const financial=await readFinanceAccount(latest);
        if(loadSeq!==accountLoadSeq||desired!==Number(selectedTableId))return;
        account=latest;financeAccount=financial.value;financeError=financial.error;
        // Preserve the actual clickable nodes only when the entire account and financial
        // context are unchanged. Any changed session/data/error closes the old menu.
        if(background&&printInteraction()&&incomingScope&&previousContext===printContext())return;
        renderAccount();''')
 s=rep(s,'async function load(){','async function load(background=false){')
 s=rep(s,'if(selectedTableId&&selected){await loadAccount(selectedTableId)}','if(selectedTableId&&selected){await loadAccount(selectedTableId,background)}')
 s=rep(s,"if(Date.now()-lastHallLoadAt<1200)return;load()};let timer=setInterval(()=>{if(document.hidden||!orderView.hidden||!hallHostVisible())return;load()},8000)","if(Date.now()-lastHallLoadAt<1200)return;load(true)};let timer=setInterval(()=>{if(document.hidden||!orderView.hidden||!hallHostVisible())return;load(true)},8000)")
 s=rep(s,'window.SoknaSharedHall={refresh:load,','window.SoknaSharedHall={refresh:()=>load(true),')
 # Single flight independent of element replacement. Preserve existing server permission checks.
 anchor='function closePrintMenu(){'
 s=rep(s,anchor,'''async function runHallPrint(action,title){
 if(printFlight)return;
 printFlight=true;closePrintMenu();syncHallPrintFlight();
 try{await action()}catch(err){toast(err?.message||'درخواست چاپ انجام نشد.','danger',title)}finally{printFlight=false;syncHallPrintFlight()}
}
function syncHallPrintFlight(){const toggle=accountPane.querySelector('[data-account-print-toggle]');if(toggle){toggle.disabled=printFlight;toggle.setAttribute('aria-busy',String(printFlight));}}
'''+anchor)
 s=rep(s,"accountPane.querySelector('[data-account-print-preparation]')?.addEventListener('click',e=>SoknaUI.busy(e.currentTarget,async()=>{closePrintMenu();try{await reprintPreparationFromMenu()}catch(err){toast(err?.message||'درخواست چاپ مجدد انجام نشد.','danger','فیش آماده‌سازی')}}));accountPane.querySelector('[data-account-print-customer]')?.addEventListener('click',e=>SoknaUI.busy(e.currentTarget,async()=>{closePrintMenu();try{await printCustomerReceiptFromMenu()}catch(err){toast(err?.message||'درخواست چاپ انجام نشد.','danger','فیش مشتری')}}));", "accountPane.querySelector('[data-account-print-preparation]')?.addEventListener('click',()=>runHallPrint(reprintPreparationFromMenu,'فیش آماده‌سازی'));accountPane.querySelector('[data-account-print-customer]')?.addEventListener('click',()=>runHallPrint(printCustomerReceiptFromMenu,'فیش مشتری'));syncHallPrintFlight();")
 return s
edit('public/assets/staff-app/hall-workspace.js',hall)
# Inline status in reports already presents same feedback.
edit('public/assets/reports-workspace.js',lambda s:rep(s,"duration:bad?0:4500,key}","duration:bad?0:4500,key,routine:!bad}"))
edit('public/assets/hall-settlement-v32.js',lambda s:rep(s,"'حساب با قلم جاافتاده تازه شد.',{tone:'success'}","'حساب با قلم جاافتاده تازه شد.',{tone:'success',routine:true}"))
(R/'changes.json').write_text(json.dumps(changes,indent=2));print('files changed',len(changes))


from pathlib import Path
import hashlib,json
R=QA_WORK;W=R/'web';B=QA_BASE
def rep(s,a,b):
 assert s.count(a)==1,(a[:120],s.count(a));return s.replace(a,b,1)
def edit(rel,fn):
 p=W/rel;s=p.read_text();t=fn(s);assert s!=t,rel;p.write_text(t)
# Only an authenticated caller's own operational print receipt; never return content, bridge metadata, credentials or other actors' jobs.
def print_service(s):
 a='    public function enqueueTx('
 return rep(s,a,'''    /** Read-only receipt for one exact, user-owned operational print intent. */
    public function operationalPrintReceipt(string $kind,int $entityId,string $requestId,array $user): array
    {
        $uid=(int)($user['id']??0);
        if($uid<1||$this->identity->findActiveById($uid)===null)throw new PrintException('forbidden','حساب کاربری فعال نیست.',403);
        if($entityId<1)throw new PrintException('invalid_print_entity','شناسه چاپ معتبر نیست.',422);
        $requestId=self::requestId($requestId);
        [$prefix,$entity,$jobType]=match($kind){
            'preparation_round'=>['prep:reprint:order:','order_reprint','preparation_reprint'],
            'preparation_account'=>['prep:reprint:all:session:','session_preparation_reprint','preparation_reprint'],
            'customer_preview'=>['account:preview:session:','account_preview','customer_receipt'],
            'customer_receipt'=>['receipt:reprint:settlement:','settlement_reprint','customer_receipt_reprint'],
            default=>throw new PrintException('invalid_print_kind','نوع چاپ معتبر نیست.',422),
        };
        // A preview has its own job type; check the real enqueue contract below.
        $key=$prefix.$entityId.':'.$requestId;
        $q=$this->pdo->prepare('SELECT id,status FROM print_jobs WHERE idempotency_key=? AND entity_type=? AND entity_id=? AND job_type=? AND requested_by_user_id=? LIMIT 1');
        $q->execute([$key,$entity,(string)$entityId,$jobType,$uid]);$row=$q->fetch(PDO::FETCH_ASSOC);
        if(!is_array($row))return ['found'=>false,'request_id'=>$requestId];
        return ['found'=>true,'request_id'=>$requestId,'job_id'=>(int)$row['id'],'status'=>(string)$row['status']];
    }

'''+a)
# check exact preview job type in enqueue source, not a guessed value
s=(W/'src/Domain/Printing/PrintService.php').read_text();i=s.index("'account:preview:session:'.$sessionId."); print(s[i-190:i+100]);
# Use verified preview type.
assert "enqueueTx('customer_account_preview','customer_receipt',$payload,'account_preview'" in s
edit('src/Domain/Printing/PrintService.php',lambda s: print_service(s).replace("'customer_preview'=>['account:preview:session:','account_preview','customer_receipt']","'customer_preview'=>['account:preview:session:','account_preview','customer_account_preview']").replace('        // A preview has its own job type; check the real enqueue contract below.\n',''))
edit('public/operator/api.php',lambda s:rep(s,"        if($action==='account')",'''        if($action==='print_request_status'){
            $kind=$_GET['kind']??'';$requestId=$_GET['request_id']??'';$raw=$_GET['entity_id']??'';
            if(!is_string($kind)||!is_string($requestId)||!is_string($raw)||!ctype_digit($raw)||!in_array($kind,['preparation_round','preparation_account','customer_preview','customer_receipt'],true))
                WebAction::json(['success'=>false,'code'=>'invalid_print_request','message'=>'درخواست پیگیری چاپ معتبر نیست.'],422);
            $id=filter_var($raw,FILTER_VALIDATE_INT,['options'=>['min_range'=>1]]);
            if($id===false)WebAction::json(['success'=>false,'code'=>'invalid_print_request','message'=>'شناسه چاپ معتبر نیست.'],422);
            $actor=WebAction::requireAny($core,[str_starts_with($kind,'preparation_')?'orders_floor':'cashier_accounts']);
            WebAction::json(['success'=>true,'result'=>$core->printing()->operationalPrintReceipt($kind,$id,$requestId,$actor)]);
        }
        if($action==='account')'''))
# First use the exact receipt instead of blindly resending ambiguous POSTs. Scoped to Local only.
def hall2(s):
 s=rep(s,"let printPointer=null,printFlight=false;","let printPointer=null,printFlight=false,renderedPrintContext='';")
 s=rep(s,"const previousContext=printContext();","const previousContext=renderedPrintContext;")
 s=rep(s,"function renderAccountEmpty(message='یک میز در سرویس را انتخاب کنید تا حساب همان میز اینجا باز شود.'){syncHallSelectionState();","function renderAccountEmpty(message='یک میز در سرویس را انتخاب کنید تا حساب همان میز اینجا باز شود.'){renderedPrintContext='';syncHallSelectionState();")
 s=rep(s,"const t=account.table;if(!Number(t.session_id)){renderAccountEmpty", "const t=account.table;if(!Number(t.session_id)){renderAccountEmpty") if False else s
 # Snapshot context captured on actual render, not after replacing snapshot during refresh.
 s=rep(s,";accountPane.innerHTML=`<div class=\"sc-hall-account-card sui-account-panel\">",";renderedPrintContext=printContext();accountPane.innerHTML=`<div class=\"sc-hall-account-card sui-account-panel\">")
 # Account header includes compact status in same panel, not a blocking Toast.
 s=rep(s,'<span class="is-emphasis">${esc(duration(t.started_at))}</span></div></div><div class="sc-hall-account-head-actions">','<span class="is-emphasis">${esc(duration(t.started_at))}</span></div><small data-hall-print-feedback class="sc-hall-print-feedback" role="status" aria-live="polite" hidden></small></div><div class="sc-hall-account-head-actions">')
 # Existing successful and failure paths for remote stay unchanged.
 s=rep(s,"const result=await mutate({action:'order_reprint',order_id:orderId,request_id:clientRequestId('prep-reprint')});const status=", "const result=await submitHallPrint('preparation_round',orderId,{action:'order_reprint',order_id:orderId},'prep-reprint',mutate);if(!result)return;const status=")
 s=rep(s,"const result=await mutate({action:'order_reprint',scope:'all',session_id:selectedSessionId,table_id:selectedTableId,request_id:clientRequestId('prep-reprint-all')});", "const result=await submitHallPrint('preparation_account',selectedSessionId,{action:'order_reprint',scope:'all',session_id:selectedSessionId,table_id:selectedTableId},'prep-reprint-all',mutate);if(!result)return;")
 s=rep(s,"const j=await financeMutate({action:'receipt_reprint',settlement_id:settlementId,request_id:clientRequestId('receipt-reprint')});const st=", "const j=await submitHallPrint('customer_receipt',settlementId,{action:'receipt_reprint',settlement_id:settlementId},'receipt-reprint',financeMutate);if(!j)return;const st=")
 s=rep(s,"const j=await financeMutate({action:'account_preview_print',session_id:sessionId,expected_session_id:sessionId,expected_remaining_total:Number(a.remaining_total),expected_signature:String(a.signature||''),request_id:clientRequestId('account-preview')});", "const j=await submitHallPrint('customer_preview',sessionId,{action:'account_preview_print',session_id:sessionId,expected_session_id:sessionId,expected_remaining_total:Number(a.remaining_total),expected_signature:String(a.signature||'')},'account-preview',financeMutate);if(!j)return;")
 # Preserve exact selected session while the receipt chooser is open (same rule as prep chooser).
 s=rep(s,"async function reprintCustomerReceiptFromMenu(){const receipts=", "async function reprintCustomerReceiptFromMenu(){const receiptScope=currentPrintScope();const receipts=")
 s=rep(s,"if(settlementId<1)return;const j=await submitHallPrint", "if(settlementId<1)return;if(receiptScope!==currentPrintScope()||!mutationsAllowed()){toast('حساب میز تغییر کرده است؛ دوباره انتخاب کنید.','warning','فیش مشتری');return;}const j=await submitHallPrint")
 a="async function runHallPrint(action,title){"
 new='''// Local-only readback. A server acknowledgement is not proof of paper output.
const localHallPrint=()=>window.__SOKNA_UI_PREFERENCES__?.mode==='local'&&/^local:user:[1-9]\\d*$/.test(String(window.__SOKNA_UI_PREFERENCES__?.owner||''))&&(!transport||transport.host==='local');
const currentPrintScope=()=>accountScope(account?.table?.id,account?.table?.session_id);
const printLane=kind=>kind.startsWith('preparation_')?'preparation':'customer';
const printLabel=lane=>lane==='preparation'?'آماده‌سازی':'مشتری';
const printKey=(scope,lane)=>'sokna.hall.print.v1:'+api+':'+String(window.__SOKNA_UI_PREFERENCES__?.owner||'')+':'+scope+':'+lane;
const printFeedback=new Map(),printPolls=new Map();
const printPendingStates=new Set(['pending','reserved','claimed','started','unconfirmed','blocked','unknown','recovery_hold']);
const printAllStates=new Set([...printPendingStates,'submitted','failed','cancelled']);
const printTerminal=state=>['submitted','failed','cancelled'].includes(state);
function readPrintRecord(scope,lane){
 const key=printKey(scope,lane),raw=sessionStorage.getItem(key);if(!raw)return null;const r=JSON.parse(raw);
 if(!r||r.scope!==scope||r.lane!==lane||!['preparation_round','preparation_account','customer_preview','customer_receipt'].includes(r.kind)||printLane(r.kind)!==lane||!Number.isSafeInteger(r.entity_id)||r.entity_id<1||!/^[-A-Za-z0-9._:]{8,80}$/.test(String(r.request_id||''))||!printPendingStates.has(r.state)||!Number.isSafeInteger(r.job_id)||r.job_id<0||typeof r.payload!=='string')throw new Error('شناسه پیگیری چاپ معتبر نیست؛ قبل از چاپ دوباره، وضعیت چاپ را بررسی کنید.');return r;
}
function savePrintRecord(r){const key=printKey(r.scope,r.lane),text=JSON.stringify(r);sessionStorage.setItem(key,text);if(sessionStorage.getItem(key)!==text)throw new Error('ثبت شناسه پیگیری چاپ ممکن نشد.');}
function printStatusText(r){const id=r.job_id>0?' · '+L.integer(r.job_id):'';const labels={pending:'در صف',reserved:'رزرو شد',claimed:'پذیرفته شد',started:'در حال ارسال',submitted:'تحویل به صف ویندوز',failed:'ناموفق',cancelled:'لغو شد',blocked:'مسیر چاپ آماده نیست',unknown:'نتیجه نامشخص',recovery_hold:'نیازمند بررسی',unconfirmed:'ثبت هنوز تأیید نشده',sending:'در حال ثبت'};return 'فیش '+printLabel(r.lane)+' · '+(labels[r.state]||'نیازمند بررسی')+id;}
function syncHallPrintFeedback(){
 const node=accountPane.querySelector('[data-hall-print-feedback]');if(!node||!localHallPrint())return;const scope=currentPrintScope();let values=[];
 for(const lane of ['preparation','customer']){const k=printKey(scope,lane);let r=printFeedback.get(k);try{const saved=scope?readPrintRecord(scope,lane):null;if(saved){r=r?.state==='sending'?r:saved;if(!printFlight&&!printPolls.has(k)&&!printFeedback.has(k)){printFeedback.set(k,saved);schedulePrintReadback(saved);}}}catch{r={lane,state:'unknown',job_id:0};}if(r)values.push(r);}
 const text=values.map(printStatusText).join(' | ');if(node.textContent!==text)node.textContent=text;node.title=text;node.hidden=!text;node.dataset.tone=values.some(r=>['unknown','unconfirmed','blocked','failed','recovery_hold'].includes(r.state))?'warning':'neutral';
}
function showPrintRecord(r,state=r.state){printFeedback.set(printKey(r.scope,r.lane),{...r,state});syncHallPrintFeedback();}
async function readPrintReceipt(r){
 const q=new URLSearchParams({action:'print_request_status',kind:r.kind,entity_id:String(r.entity_id),request_id:r.request_id});const j=await request(api+'?'+q.toString()),v=j.result;
 if(!v||v.request_id!==r.request_id||typeof v.found!=='boolean')throw new Error('رسید پیگیری چاپ قابل تأیید نیست.');
 if(!v.found)return null;
 const id=Number(v.job_id||0),state=String(v.status||'');if(!Number.isSafeInteger(id)||id<1||!printAllStates.has(state)||state==='unconfirmed'||(r.job_id>0&&r.job_id!==id))throw new Error('رسید پیگیری چاپ معتبر نیست.');return {...r,job_id:id,state};
}
function applyPrintReceipt(r){
 const k=printKey(r.scope,r.lane),saved=readPrintRecord(r.scope,r.lane);if(!saved||saved.request_id!==r.request_id)return false;
 const previous=saved.state;if(printTerminal(r.state))sessionStorage.removeItem(k);else savePrintRecord(r);showPrintRecord(r);
 if(r.state!==previous&&['failed','blocked','unknown','recovery_hold','cancelled'].includes(r.state))toast(printStatusText(r)+'؛ قبل از چاپ مجدد وضعیت را بررسی کنید.',r.state==='failed'?'danger':'warning','وضعیت چاپ');return true;
}
function schedulePrintReadback(r){
 const k=printKey(r.scope,r.lane);if(printPolls.has(k))return;const control={request_id:r.request_id};printPolls.set(k,control);
 void(async()=>{for(const wait of [650,1100,1500,2000,2500,3000]){await new Promise(resolve=>setTimeout(resolve,wait));try{const saved=readPrintRecord(r.scope,r.lane);if(!saved||saved.request_id!==r.request_id)break;const received=await readPrintReceipt(saved);if(received&&applyPrintReceipt(received)&&printTerminal(received.state))break;}catch{/* Unavailable readback is not proof of failure; retain exact request. */}}})().finally(()=>{if(printPolls.get(k)===control)printPolls.delete(k)});
}
async function submitHallPrint(kind,entityId,payload,prefix,send){
 if(!localHallPrint())return send({...payload,request_id:clientRequestId(prefix)});
 const scope=currentPrintScope(),lane=printLane(kind),key=printKey(scope,lane);if(!scope||!mutationsAllowed())throw new Error('حساب میز برای چاپ آماده نیست.');
 const serialized=JSON.stringify(payload);let r=readPrintRecord(scope,lane);
 if(r){
  // Re-click means follow up first, not another print. Never send a new ID while old outcome is pending.
  const received=await readPrintReceipt(r);if(received){applyPrintReceipt(received);if(!printTerminal(received.state))schedulePrintReadback(received);return null;}
  if(r.state!=='unconfirmed'||r.job_id>0||r.kind!==kind||r.entity_id!==entityId||r.payload!==serialized){toast('نتیجه چاپ قبلی تأیید نشده؛ ابتدا همان چاپ را در مدیریت چاپ بررسی کنید.','warning','پیگیری چاپ');return null;}
  if(!await SoknaUI.confirm('پیگیری همان درخواست چاپ','رسید قطعی دیده نشده است. فقط همان درخواست قبلی با همان شناسه دوباره ارسال شود؟'))return null;
  if(scope!==currentPrintScope()||!mutationsAllowed()){toast('حساب میز تغییر کرده است؛ درخواست دوباره ارسال نشد.','warning','پیگیری چاپ');return null;}
 }else{r={scope,lane,kind,entity_id:entityId,request_id:clientRequestId(prefix),payload:serialized,state:'unconfirmed',job_id:0};savePrintRecord(r);}
 showPrintRecord(r,'sending');
 try{
  const j=await send({...payload,request_id:r.request_id}),v=j?.result??j,id=Number(v?.job_id||0),state=String(v?.status||'');
  if(!Number.isSafeInteger(id)||id<1||!printAllStates.has(state)||state==='unconfirmed')throw new Error('رسید ثبت چاپ کامل نیست.');
  if(r.job_id>0&&r.job_id!==id)throw new Error('رسید چاپ با شناسه قبلی تطبیق ندارد.');
  const received={...r,job_id:id,state};applyPrintReceipt(received);if(!printTerminal(state))schedulePrintReadback(received);
 }catch(err){
  // Even HTTP/transport failure can follow a committed enqueue. Keep the durable ID and use readback.
  showPrintRecord(r,'unconfirmed');schedulePrintReadback(r);toast('نتیجه ثبت چاپ تأیید نشد؛ برای جلوگیری از چاپ تکراری همان درخواست را پیگیری کنید.','warning','پیگیری چاپ');
 }
 return null;
}
'''
 s=rep(s,a,new+a)
 s=rep(s,"toggle.setAttribute('aria-busy',String(printFlight));}}","toggle.setAttribute('aria-busy',String(printFlight));}syncHallPrintFeedback();}")
 return s
edit('public/assets/staff-app/hall-workspace.js',hall2)
edit('public/assets/product-ui.css',lambda s:s+'''\n.sc-hall-print-feedback{display:block;color:var(--sc-muted);font-size:10px;line-height:1.35;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-inline-size:100%;margin-block-start:2px}\n.sc-hall-print-feedback[data-tone="warning"]{color:var(--sc-warning)}\n.sc-hall-print-feedback[hidden]{display:none}\n''')
# If explicit save cannot be verified after terminal failure, don't silently replay this preference later.
edit('public/assets/user-ui-preferences.js',lambda s:rep(s,"      stopped=true;\n      document.dispatchEvent", "      stopped=true;delete queue.toast_routine_enabled;\n      document.dispatchEvent"))
# Classify explicitly redundant messages in additional inspected Local paths.
def mark(rel,old,new):
 def f(s):
  if "const toast=(m,tone='success',title='')=>window.SoknaUI?.toast?.(m,{tone,title});" in s:s=rep(s,"const toast=(m,tone='success',title='')=>window.SoknaUI?.toast?.(m,{tone,title});","const toast=(m,tone='success',title='',routine=false)=>window.SoknaUI?.toast?.(m,{tone,title,routine});")
  elif "const toast=(message,tone='success',title='')=>window.SoknaUI?.toast?.(message,{tone,title});" in s:s=rep(s,"const toast=(message,tone='success',title='')=>window.SoknaUI?.toast?.(message,{tone,title});","const toast=(message,tone='success',title='',routine=false)=>window.SoknaUI?.toast?.(message,{tone,title,routine});")
  return rep(s,old,new)
 edit(rel,f)
mark('public/assets/catalog-workspace.js',"toast('تصویر به آلبوم اضافه شد.')","toast('تصویر به آلبوم اضافه شد.','success','',true)")
mark('public/assets/account-workspace.js',"toast('نام نمایشی ذخیره شد.')","toast('نام نمایشی ذخیره شد.','success','',true)")
mark('public/assets/account-workspace.js',"toast('تنظیم دریافت اعلان ذخیره شد.')","toast('تنظیم دریافت اعلان ذخیره شد.','success','',true)")
mark('public/assets/guest-content-workspace.js',"toast('متن جایگزین ذخیره شد.','success')","toast('متن جایگزین ذخیره شد.','success','',true)")
mark('public/assets/guest-content-workspace.js',"toast('تصویر آرشیو شد.','success')","toast('تصویر آرشیو شد.','success','',true)")
mark('public/assets/guest-content-workspace.js',"toast(`تصویر ${item?.name||'آیتم'} ذخیره شد.`,'success')","toast(`تصویر ${item?.name||'آیتم'} ذخیره شد.`,'success','',true)")
mark('public/assets/guest-content-workspace.js',"toast('آخرین وضعیت ثبت‌شدهٔ وب عمومی بازخوانی شد؛ همگام‌سازی جدیدی آغاز نشد.','info')","toast('آخرین وضعیت ثبت‌شدهٔ وب عمومی بازخوانی شد؛ همگام‌سازی جدیدی آغاز نشد.','info','',true)")
mark('public/assets/finance-workspace.js',"toast('روش پیگیری تسویه تغییر کرد.','success','پیگیری حساب')","toast('روش پیگیری تسویه تغییر کرد.','success','پیگیری حساب',true)")
# Generate exact changed file inventory from untouched extracted baseline.
changes={}
for p in W.rglob('*'):
 if p.is_file():
  r=p.relative_to(W);q=B/r
  if q.is_file() and p.read_bytes()!=q.read_bytes():changes[str(r)]={'before':hashlib.sha256(q.read_bytes()).hexdigest(),'after':hashlib.sha256(p.read_bytes()).hexdigest()}
(R/'changes.json').write_text(json.dumps(changes,indent=2));print('files changed',len(changes))


from pathlib import Path
R=QA_WORK/'web'
def replace(file,old,new,count=1):
 p=R/file;s=p.read_text();n=s.count(old);assert n==count,(file,n,old);p.write_text(s.replace(old,new))
# Avoid losing a preference written from another open tab between read and write.
p='src/Domain/Account/UserUiPreferenceService.php'
replace(p,"""        if($userId<1)throw new \\InvalidArgumentException('user_required');$current=$this->forUser($userId);$valid=$this->normalize($patch);
        foreach($valid as $key=>$value)$current[$key]=$value;$json=json_encode($current,JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES|JSON_THROW_ON_ERROR);
        $q=$this->pdo->prepare('INSERT INTO user_ui_preferences(user_id,preferences_json) VALUES(?,?) ON DUPLICATE KEY UPDATE preferences_json=VALUES(preferences_json),updated_at=CURRENT_TIMESTAMP');$q->execute([$userId,$json]);return $current;""","""        if($userId<1)throw new \\InvalidArgumentException('user_required');
        $valid=$this->normalize($patch);
        if($valid===[])return $this->forUser($userId);
        $ownsTransaction=!$this->pdo->inTransaction();if($ownsTransaction)$this->pdo->beginTransaction();
        try{
            // Create only a missing row, then lock the current row before merging.
            // A second tab changing theme must not undo the first tab's toast choice.
            $this->pdo->prepare('INSERT INTO user_ui_preferences(user_id,preferences_json) VALUES(?,?) ON DUPLICATE KEY UPDATE user_id=user_id')->execute([$userId,'{}']);
            $q=$this->pdo->prepare('SELECT preferences_json FROM user_ui_preferences WHERE user_id=? FOR UPDATE');$q->execute([$userId]);
            $raw=$q->fetchColumn();if($raw===false)throw new \\RuntimeException('preference_row_missing');
            $decoded=json_decode((string)$raw,true);$current=is_array($decoded)?$this->normalize($decoded):[];
            foreach($valid as $key=>$value)$current[$key]=$value;
            $json=json_encode($current,JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES|JSON_THROW_ON_ERROR);
            $this->pdo->prepare('UPDATE user_ui_preferences SET preferences_json=?,updated_at=CURRENT_TIMESTAMP WHERE user_id=?')->execute([$json,$userId]);
            if($ownsTransaction)$this->pdo->commit();return $current;
        }catch(\\Throwable $e){if($ownsTransaction&&$this->pdo->inTransaction())$this->pdo->rollBack();throw $e;}""")
# Do not replay a held earlier patch on pagehide before an inflight request finishes.
# Otherwise the old request can commit later and undo the more recent preference.
p='public/assets/user-ui-preferences.js'
replace(p,"if(stopped||!Object.keys(queue).length)return;const body={preferences:queue}","if(stopped||inflight||!Object.keys(queue).length)return;const body={preferences:queue}")
# Mark only redundant or independently visible messages; preserve actionable confirmations.
p='public/assets/staff-app/hall-workspace.js'
replace(p,"toast('پذیرش سفارش آنلاین در Local و وب عمومی به‌روز شد.','success')","toast('پذیرش سفارش آنلاین در Local و وب عمومی به‌روز شد.','success','',true)")
# This operation visibly updates the account. A failed cancellation print is still a warning.
replace(p,"failed?'warning':'success','لغو سفارش')","failed?'warning':'success','لغو سفارش',!failed)")
# Audit revealed incorrect severity for local-only marketing publication and unsaved newer edit.
p='public/assets/marketing-workspace.js'
replace(p,"refreshed?'success':'warning'","'warning'",2)
p='public/assets/guest-content-workspace.js'
replace(p,"toast(mediaDetailKey===key&&altRevision!==revision?'نسخه ارسالی ذخیره شد؛ تغییر تازه هنوز ذخیره نشده است.':'متن جایگزین ارسالی ذخیره شد.','success')","toast(mediaDetailKey===key&&altRevision!==revision?'نسخه ارسالی ذخیره شد؛ تغییر تازه هنوز ذخیره نشده است.':'متن جایگزین ارسالی ذخیره شد.',mediaDetailKey===key&&altRevision!==revision?'warning':'success','',Boolean(refreshed)&&mediaDetailKey===key&&altRevision===revision)")
p='public/assets/operations-workspace.js'
replace(p,"const toast=(m,tone='success',title='')=>window.SoknaUI?.toast?.(m,{tone,title})","const toast=(m,tone='success',title='',routine=false)=>window.SoknaUI?.toast?.(m,{tone,title,routine})")
replace(p,"toast(ok?'پیشرفت شمارش ذخیره شد.':'بعضی ردیف‌ها هنوز ذخیره نشده‌اند.',ok?'success':'warning')","toast(ok?'پیشرفت شمارش ذخیره شد.':'بعضی ردیف‌ها هنوز ذخیره نشده‌اند.',ok?'success':'warning','',ok)")
# A retry can only reuse the exact original selection. In the preparation chooser,
# moving to another account before choosing an order must fail closed even for one round.
# Existing check session/table; add context check to multi-round chooser.
p='public/assets/staff-app/hall-workspace.js'
replace(p,"const selectedSessionId=Number(account?.table?.session_id||0),selectedTableId=Number(account?.table?.id||0);","const selectedSessionId=Number(account?.table?.session_id||0),selectedTableId=Number(account?.table?.id||0),selectedPrintContext=printContext();")
replace(p,"if(Number(account?.table?.session_id||0)!==selectedSessionId||Number(account?.table?.id||0)!==selectedTableId){toast('حساب میز تغییر کرده است؛ دوباره انتخاب کنید.'","if(Number(account?.table?.session_id||0)!==selectedSessionId||Number(account?.table?.id||0)!==selectedTableId||printContext()!==selectedPrintContext){toast('حساب میز تغییر کرده است؛ دوباره انتخاب کنید.'")
# Receipt chooser: same table/session but changed financial account invalidates selection.
replace(p,"const receiptScope=currentPrintScope();const receipts=","const receiptScope=currentPrintScope(),receiptContext=printContext();const receipts=")
replace(p,"if(receiptScope!==currentPrintScope()||!mutationsAllowed())","if(receiptScope!==currentPrintScope()||receiptContext!==printContext()||!mutationsAllowed())")
print('Stage 3 targeted changes applied')

# Preserve the post-stage-2 race fix that was already present in the saved QA tree.
replace('public/assets/staff-app/hall-workspace.js','if(printPolls.has(k))return;const control=','if(printPolls.get(k)?.request_id===r.request_id)return;const control=')
replace('public/assets/staff-app/hall-workspace.js','await new Promise(resolve=>setTimeout(resolve,wait));try{const saved=readPrintRecord(r.scope,r.lane);','await new Promise(resolve=>setTimeout(resolve,wait));try{if(printPolls.get(k)!==control)break;const saved=readPrintRecord(r.scope,r.lane);')
replace('public/assets/staff-app/hall-workspace.js','const serialized=JSON.stringify(payload);let r=readPrintRecord(scope,lane);','const serialized=JSON.stringify(payload),expectedContext=printContext();let r=readPrintRecord(scope,lane);')
replace('public/assets/staff-app/hall-workspace.js',"if(scope!==currentPrintScope()||!mutationsAllowed()){toast('حساب میز تغییر کرده است؛ درخواست دوباره ارسال نشد.","if(scope!==currentPrintScope()||expectedContext!==printContext()||!mutationsAllowed()){toast('حساب میز تغییر کرده است؛ درخواست دوباره ارسال نشد.")
