"""Management verified C68 exact transformations; caller checks all before/after hashes."""
def apply_c68(root):
 def change(path, edits):
  p=root/path;s=p.read_bytes().decode('utf-8')
  for a,b in edits:
   assert s.count(a)==1,(path,a[:80])
   s=s.replace(a,b)
  p.write_bytes(s.encode('utf-8'))
 p='src/Http/PublicProjectedReportExport.php'
 change(p,[(r"""        $overview=[];foreach(self::SUMMARY_KEYS as $key)$overview[]=[$key,$number($summary,$key),in_array($key,['invoice_count','completed_settlements','reversals','order_count','cancelled_orders','guest_orders','staff_orders'],true)?'count':'toman'];""",r"""        // An itemized settlement may exist before a final invoice is closed.
        // The invoice count is distinct from payment operations; an average with
        // zero or unknown final invoices is undefined, even if a legacy producer
        // sent a numeric placeholder. Match the report UI and preserve true zero
        // averages when one or more final invoices actually exist.
        $invoiceCount=$number($summary,'invoice_count');
        $overview=[];foreach(self::SUMMARY_KEYS as $key){
            $value=$number($summary,$key);
            if($key==='invoice_count'&&$invoiceCount!==null&&$invoiceCount<0)$value=null;
            if($key==='avg_ticket'&&($invoiceCount===null||$invoiceCount<=0))$value=null;
            $overview[]=[$key,$value,in_array($key,['invoice_count','completed_settlements','reversals','order_count','cancelled_orders','guest_orders','staff_orders'],true)?'count':'toman'];
        }"""),("['مقدار ناموجود','سلول خالی به معنای مقدار نامعلوم است نه صفر.']","['مقدار ناموجود','سلول خالی به معنای مقدار نامعلوم یا تعریف‌نشده است نه صفر.'],['میانگین فاکتور','بر مبنای فاکتور نهایی، نه تعداد عملیات پرداخت؛ اگر تعداد فاکتور نهایی صفر یا نامعلوم باشد، میانگین خالی است.']")])
 change('assets/staff-app/public-health.js',[(r"""  summary.className='sc-public-health__operator-status '+(problem?'is-warning':active>0?'is-busy':'is-ok');
  if(!connected)summary.textContent='ارتباط با سامانهٔ کافه نیازمند بررسی است؛ پیش از ثبت عملیات جدید، وضعیت اتصال را بررسی کنید.';""",r"""  summary.className='sc-public-health__operator-status '+(state==='offline'?'is-offline':problem?'is-warning':active>0?'is-busy':'is-ok');
  if(state==='offline')summary.textContent='ارتباط با سامانهٔ کافه قطع است؛ '+(c.last_seen_at?'آخرین ارتباط ثبت‌شده: '+dt(c.last_seen_at)+'؛ ':'زمان آخرین ارتباط نامشخص است؛ ')+'پیش از ثبت عملیات جدید، وضعیت اتصال را بررسی کنید.';
  else if(state==='degraded')summary.textContent='ارتباط با سامانهٔ کافه ناپایدار است؛ تأیید تازه دریافت نشده است.';
  else if(!connected)summary.textContent='مسیر انجام عملیات نیازمند بررسی است؛ پیش از ثبت عملیات جدید، وضعیت اتصال را بررسی کنید.';""")])
 change('assets/product-ui.css',[('.sc-public-health__operator-status.is-warning{border-inline-start:3px solid var(--sc-warning)}','.sc-public-health__operator-status.is-warning{border-inline-start:3px solid var(--sc-warning)}\n.sc-public-health__operator-status.is-offline{border-inline-start:3px solid var(--sc-danger)}')])
