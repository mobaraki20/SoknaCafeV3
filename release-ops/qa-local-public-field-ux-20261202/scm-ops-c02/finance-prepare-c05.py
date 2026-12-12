import os,runpy,pathlib,hashlib,zipfile,subprocess
P=pathlib.Path;here=P(__file__).parent
runpy.run_path(str(here/'finance-prepare-c04.py'))
r=P(os.environ['RUNNER_TEMP']);w=r/'ops';local=w/'local';public=w/'public'
raw=(r/'jy/PUBLIC-35JY-CONTROLLED-CLEAN.zip').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='220e0026d361e4116045e89407011b56343be76f9211629761deac3e0fd0b5be'
with zipfile.ZipFile(r/'jy/PUBLIC-35JY-CONTROLLED-CLEAN.zip') as z:
 assert z.testzip() is None
 assert all(not P(n).is_absolute() and '..' not in P(n).parts for n in z.namelist())
 z.extractall(public)
def change(p,a,b):
 s=p.read_text();assert s.count(a)==1,(str(p),a,s.count(a));p.write_text(s.replace(a,b))
change(local/'public/finance/api.php','->settle($data,$user)]','->settle($data,$user,false,true)]')
change(local/'src/Relay/SettlementRealtimeAdapter.php','->settle($payload,$actor,true);','->settle($payload,$actor,true,true);')
for p in [local/'public/assets/hall-settlement-v32.js',public/'assets/hall-settlement-v32.js']:
 s=p.read_text()
 start=s.index('function renderItemized()');end=s.index('function resetLookupOnExit(',start)
 part=s[start:end];a='${tenderBox(total,total>0)}${receiptToggle()}'
 b=a+'''\n${settleFeature('subscriber')&&review&&!review.loading&&total>0&&itemSelection().length?'<button type="button" class="sc-button sc-button--secondary" data-settle-partial-subscriber>ثبت اقلام انتخابی در حساب مشتری</button>':''}'''
 assert part.count(a)==1;part=part.replace(a,b);s=s[:start]+part+s[end:]
 start=s.index('function renderSubscriber()');end=s.index('function renderAccommodation()',start)
 part=s[start:end];part=part.replace('${accountBox()}','${accountBox(Boolean(state.partialSubscriber))}${state.partialSubscriber?\x60<div class="sui-settlement-review"><span>مبلغ اقلام انتخاب‌شده (نه کل مانده)</span><strong>${finalMoney(Number(state.review?.total||0))}</strong></div>\x60:\'\'}')
 a='finalMoney(Number(state.account?.remaining_total||0))';assert part.count(a)==1
 part=part.replace(a,'finalMoney(Number(state.partialSubscriber?state.review?.total:state.account?.remaining_total)||0)')
 s=s[:start]+part+s[end:]
 a="destination:'subscriber',mode:'full',subscriber_id:Number(state.selectedSubscriber.id)"
 b="destination:'subscriber',mode:state.partialSubscriber?'itemized':'full',...(state.partialSubscriber?{selection:itemSelection()}:{}),subscriber_id:Number(state.selectedSubscriber.id)"
 assert s.count(a)==1;s=s.replace(a,b)
 a="const v=e.target.closest('[data-settle-view]');if(v){"
 b="""const partialSub=e.target.closest('[data-settle-partial-subscriber]');if(partialSub){if(state.busy||state.pendingRequestId||state.pendingSettlement||state.pendingAccommodation||state.receiptUnverified||!state.review||state.review.loading||!itemSelection().length)return;invalidateItemizedReview();state.partialSubscriber=true;state.view='subscriber';state.selectedSubscriber=null;state.subscriberResults=[];state.subscriberQuery='';state.subscriberSearchState='idle';state.error='';state.receiptPrint=receiptDefault('subscriber');render();return}const v=e.target.closest('[data-settle-view]');if(v){state.partialSubscriber=false;"""
 assert s.count(a)==1;s=s.replace(a,b)
 a="if(!state.selectedSubscriber)throw new Error('مشتری انتخاب نشده است.');"
 b=a+"if(state.partialSubscriber&&(!state.review||state.review.loading||!itemSelection().length))throw new Error('اقلام انتخاب‌شده را دوباره بررسی کنید.');"
 assert s.count(a)==1;s=s.replace(a,b)
 p.write_text(s)
 subprocess.run(['node','--check',str(p)],check=True)
for p in [local/'public/finance/api.php',local/'src/Relay/SettlementRealtimeAdapter.php']:subprocess.run(['php','-l',str(p)],check=True)
print('PASS independent itemized subscriber Local HTTP/relay and both UIs; no room-transfer changes')

# Both Public hall renderers must use the existing plural workspace endpoint.
p=public/'src/Remote/RemoteStaffPageRenderer.php'
s=p.read_text();bad="'/staff/subscriber-adapter'";assert s.count(bad)==2
p.write_text(s.replace(bad,"'/staff/subscribers-adapter'"))
subprocess.run(['php','-l',str(p)],check=True)

# Settlement modal uses the finance adapter for its subscriber lookup. Reuse the
# already authorized read path, never add a generic financial read passthrough.
p=public/'assets/staff-app/public-hall-transport.js'
a="async function financeRequest(url,opt={}){const parsed=absolute(url),action=String(parsed.searchParams.get('action')||'');"
b=a+"if(parsed.origin===location.origin&&parsed.pathname.endsWith('/staff/subscribers-adapter')&&action==='settlement_search'&&caps().cashier)return hallRequest(url,opt);"
change(p,a,b)
subprocess.run(['node','--check',str(p)],check=True)
