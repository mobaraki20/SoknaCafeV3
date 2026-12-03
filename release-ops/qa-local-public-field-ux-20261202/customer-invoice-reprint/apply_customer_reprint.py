#!/usr/bin/env python3
"""Apply the approved Local-only account invoice reprint UI to exact cumulative source."""
import argparse,hashlib,pathlib
P=pathlib.Path
PATH='public/assets/subscribers-workspace.js'
OLD='19e1a32a3684381e6b682ea1b559887d912f808eb470a097ff2b7419288de648'
H=lambda b:hashlib.sha256(b).hexdigest()
HELPER='''// Local account invoices use the existing cashier receipt API, never a new settlement.
// A lost response can be retried explicitly with the SAME request ID within this page.
const invoiceReprints=new Map();
function invoiceReprintAllowed(invoice){const id=Number(invoice?.id);return !current?.coverage&&invoice?.status==='completed'&&Number.isSafeInteger(id)&&id>0;}
function invoiceReprintContextMatches(c){return c.generation===detailSeq&&c.subscriberId===currentId&&c.subscriberId===Number(current?.subscriber?.id)&&Array.isArray(current?.invoices)&&current.invoices.some(r=>Number(r.id)===c.id&&invoiceReprintAllowed(r));}
function refreshInvoiceReprint(id){
 const state=invoiceReprints.get(id)||{};
 for(const row of root.querySelectorAll('[data-invoice-reprint]')){
  if(Number(row.dataset.invoiceReprint)!==id)continue;
  const b=row.querySelector('button'),note=row.querySelector('[role="status"]');
  b.disabled=!!state.busy;b.setAttribute('aria-busy',String(!!state.busy));
  b.textContent=state.busy?'در حال ارسال درخواست چاپ…':state.requestId?'تلاش مجدد همان درخواست چاپ':'چاپ مجدد فیش مشتری';
  note.textContent=state.message||'';note.hidden=!state.message;note.className=state.warning?'sc-muted sc-alert--warning':'sc-muted';
 }
}
async function reprintSubscriberInvoice(context){
 if(!invoiceReprintContextMatches(context))return;
 const id=context.id,previous=invoiceReprints.get(id)||{};if(previous.busy)return;
 const key=previous.requestId||requestId('subscriber-reprint-');
 const state={busy:true,requestId:key,message:'',warning:false};invoiceReprints.set(id,state);refreshInvoiceReprint(id);
 try{
  const j=await req('finance/api.php',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify({action:'receipt_reprint',settlement_id:id,request_id:key,csrf_token:csrf})});
  const r=j?.result||{},st=String(r.status||'');
  if(j.success!==true||Number(r.settlement_id)!==id||r.request_id!==key||!Number.isSafeInteger(Number(r.job_id))||Number(r.job_id)<1||!['pending','reserved','claimed','started','submitted','failed','unknown','recovery_hold','cancelled','blocked'].includes(st))throw new Error('پاسخ چاپ معتبر نیست.');
  const uncertain=st==='unknown'||st==='recovery_hold';
  state.requestId=uncertain?key:null;state.warning=uncertain||['blocked','failed','cancelled'].includes(st);
  state.message=st==='blocked'?'درخواست ثبت شد، اما مسیر چاپ آماده نیست؛ صف چاپ را بررسی کنید.':uncertain?'وضعیت چاپ قطعی نیست؛ صف چاپ را بررسی کنید.':st==='failed'||st==='cancelled'?'درخواست چاپ ناموفق یا لغوشده است؛ صف چاپ را بررسی کنید.':st==='submitted'?'درخواست به چاپگر ارسال شده است؛ خروج کاغذ را بررسی کنید.':'فیش مشتری به صف چاپ ارسال شد.';
 }catch(e){
  // Never automatically resubmit. Keep the ID when the outcome is uncertain.
  const definite=Number(e?.httpStatus)>=400&&Number(e?.httpStatus)<500&&Number(e?.httpStatus)!==409;
  state.requestId=definite?null:key;state.warning=true;
  state.message=definite?(e.message||'چاپ مجدد انجام نشد.'):'نتیجه چاپ قطعی نیست؛ صف چاپ را بررسی کنید. تلاش مجدد در همین صفحه با همان شناسه انجام می‌شود.';
  toast(state.message,definite?'danger':'warning','چاپ فیش مشتری');
 }finally{state.busy=false;refreshInvoiceReprint(id);}
}
function invoiceReprintControl(invoice){
 const id=Number(invoice.id),context={id,subscriberId:Number(current.subscriber.id),generation:detailSeq};
 const row=el('div','sc-actions');row.dataset.invoiceReprint=String(id);
 const b=el('button','sc-button sc-button--secondary','چاپ مجدد فیش مشتری');b.type='button';b.addEventListener('click',()=>{if(!b.disabled)void reprintSubscriberInvoice(context)});
 const note=el('small','sc-muted');note.setAttribute('role','status');note.hidden=true;row.append(b,note);return row;
}
'''

def apply(root):
 p=root/PATH;raw=p.read_bytes();assert H(raw)==OLD,'unexpected cumulative Local baseline'
 s=raw.decode('utf-8');anchor='function renderInvoiceCards(body){';assert s.count(anchor)==1
 s=s.replace(anchor,HELPER+anchor,1)
 before="  section.append(window.SoknaStaffDataPanels.renderInvoiceDisclosure({...invoice,party:current.subscriber?.name,destination_label:'حساب مشتری'}));"
 after="""  const card=window.SoknaStaffDataPanels.renderInvoiceDisclosure({...invoice,party:current.subscriber?.name,destination_label:'حساب مشتری'});
  if(invoiceReprintAllowed(invoice))card.lastElementChild.append(invoiceReprintControl(invoice));
  section.append(card);"""
 assert s.count(before)==1;s=s.replace(before,after,1)
 before=' body.append(section);\n}\nfunction renderRemoteDocuments(body){'
 after=' body.append(section);\n}\nfunction renderRemoteDocuments(body){'
 # The body is attached by renderDetail; refresh only after attachment.
 before='renderLocalInvoiceDocuments(body);d.append(body)}'
 after='renderLocalInvoiceDocuments(body);d.append(body);for(const r of current.invoices||[])if(invoiceReprintAllowed(r))refreshInvoiceReprint(Number(r.id))}'
 assert s.count(before)==1;s=s.replace(before,after,1)
 p.write_bytes(s.encode('utf-8'));print('before',OLD,'after',H(p.read_bytes()))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('local_root',type=P);apply(a.parse_args().local_root)
