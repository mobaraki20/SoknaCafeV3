'use strict';
(()=>{for(const root of document.querySelectorAll('[data-department-report]')){
 const form=root.querySelector('form'),status=root.querySelector('[data-department-status]'),tbody=root.querySelector('[data-department-rows]'),exp=root.querySelector('[data-department-export]');
 const labels={kitchen:'آشپزخانه',hot_bar:'بار گرم',cold_bar:'بار سرد',none:'بدون بخش',other:'سایر',unknown:'نامشخص',mixed:'فروش ترکیبی',total:'جمع بدون تکرار'},fields=['quantity','gross','discount','tax','net_sales'];let report=null,revision=0;
 const reset=()=>{revision++;report=null;exp.disabled=true;tbody.replaceChildren();status.textContent='';};
 form.addEventListener('change',reset);
 form.addEventListener('submit',async e=>{e.preventDefault();reset();let rev=revision;status.textContent='در حال دریافت گزارش…';
 try{const data=new FormData(form),url=new URL(root.dataset.api,location.href);url.search=new URLSearchParams({action:'department_sales',from:data.get('from'),to:data.get('to'),sections:data.getAll('sections').join(',')});const res=await fetch(url,{credentials:'same-origin',cache:'no-store'});const body=await res.json();if(rev!==revision)return;if(!res.ok||!body.success)throw Error('بازه یا داده کامل و تازه در دسترس نیست.');
 report=body.department_sales;for(const row of [...report.groups,{section:'total',...report.totals}]){const tr=document.createElement('tr');for(const v of [labels[row.section],...fields.map(f=>Number(row[f]).toLocaleString('fa-IR'))]){const td=document.createElement('td');td.textContent=v;tr.append(td)}tbody.append(tr)}status.textContent='گزارش آماده است. مبلغ ترکیبی سهم فرضی هیچ بخش نیست.';exp.disabled=false;
 }catch(err){if(rev===revision){report=null;exp.disabled=true;tbody.replaceChildren();status.textContent=err.message||'خطا در دریافت گزارش';}}});
 exp.addEventListener('click',()=>{if(!report)return;const rows=[['بازه',report.range.from,report.range.to],['بخش','تعداد','ناخالص','تخفیف','مالیات','خالص تومان'],...[...report.groups,{section:'total',...report.totals}].map(r=>[labels[r.section],...fields.map(f=>r[f])])];const url=URL.createObjectURL(new Blob(['\uFEFF'+rows.map(r=>r.join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='department-sales-'+report.range.from+'-'+report.range.to+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)});
}})();
