<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('GITHUB_ACTIONS')!=='true')exit(2);
$root=realpath($argv[1]);$work=dirname($root);
if(!is_file($work.'/.disposable-gate'))exit(3);
require $root.'/bootstrap.php';require $work.'/public/src/Remote/PublicDepartmentSalesArchive.php';
$c=sokna_local_bootstrap(require $work.'/config.php');$p=$c->database();
$f=json_decode(file_get_contents($work.'/department-reference.json'),true,512,JSON_THROW_ON_ERROR);
$day=$f['to'];$from=$f['from'];$old=$f['all'];
function check($ok,$msg){if(!$ok)throw new RuntimeException($msg);echo "PASS $msg\n";}
function measure($name,$fn){$t=hrtime(true);$r=$fn();echo 'METRIC '.$name.' '.round((hrtime(true)-$t)/1e6,2)." ms\n";return $r;}
$p->exec("SET @qa_table=(SELECT MIN(id) FROM cafe_tables), @qa_period=(SELECT MIN(id) FROM financial_periods)");
$p->exec("SET @qa_day=".$p->quote($day));
$p->beginTransaction();
$p->exec("INSERT INTO table_sessions(public_token,table_id,status,started_at,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot,ended_at) SELECT CONCAT('c07-dense-',seq),@qa_table,'closed',DATE_SUB(@qa_day,INTERVAL seq-1 DAY),DATE_SUB(@qa_day,INTERVAL seq-1 DAY),'qa','qa','04:00',DATE_SUB(@qa_day,INTERVAL seq-1 DAY) FROM seq_1_to_366");
$p->exec("INSERT INTO orders(public_code,client_token,table_id,session_id,order_source,status,total_amount,business_order_number,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) SELECT CONCAT('C07D',id),CONCAT('c07-dense-order-',id),table_id,id,'staff','completed',1000000,1900000000,business_date,'qa','qa','04:00' FROM table_sessions WHERE public_token LIKE 'c07-dense-%'");
$p->exec("INSERT INTO order_items(order_id,item_name,unit_price,quantity,ordered_quantity,preparation_station,line_total) SELECT o.id,CONCAT('QA item ',n.seq),10000,1,1,ELT(1+MOD(n.seq,3),'hot_bar','cold_bar','kitchen'),10000 FROM orders o CROSS JOIN seq_1_to_100 n WHERE o.client_token LIKE 'c07-dense-order-%'");
$p->exec("INSERT INTO settlement_records(session_id,financial_period_id,invoice_number,invoice_snapshot_json,destination,table_name_snapshot,subtotal,total,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) SELECT s.id,@qa_period,CONCAT('C07-DENSE-',s.id),'{}','direct','QA',1000000,1000000,s.business_date,'qa','qa','04:00' FROM table_sessions s WHERE s.public_token LIKE 'c07-dense-%'");
$n=$p->exec("INSERT INTO settlement_record_lines(settlement_id,order_item_id,order_id,item_name_snapshot,unit_price_snapshot,quantity,gross_amount,net_amount,final_amount) SELECT r.id,i.id,o.id,i.item_name,10000,1,10000,10000,10000 FROM settlement_records r JOIN orders o ON o.session_id=r.session_id JOIN order_items i ON i.order_id=o.id WHERE r.invoice_number LIKE 'C07-DENSE-%'");
$p->commit();check($n===36600,'36600 synthetic settled financial lines across 366 days');
$local=measure('local_full_year',fn()=>$c->reporting()->departmentSalesReport($from,$day,[]));
check($local['totals']['net_sales']===$old['net_sales']+366000000,'dense exact amount conservation');
$one=measure('local_selected',fn()=>$c->reporting()->departmentSalesReport($from,$day,['hot_bar','kitchen']));
$snapshot=measure('snapshot',fn()=>\Sokna\Local\Domain\Reporting\PublicDepartmentSalesSnapshot::build($p,$day));
$size=strlen(json_encode($snapshot,JSON_THROW_ON_ERROR));echo "METRIC archive_bytes $size facts ".count($snapshot['daily'])."\n";
check(count($snapshot['daily'])>=1098&&$size<=524288,'dense daily facts within byte budget');
$direct=measure('archive_read',fn()=>\Sokna\PublicEdge\Remote\PublicDepartmentSalesArchive::report($snapshot,['stale'=>false],$from,$day,[]));
check($direct!==null&&$direct['totals']===$local['totals'],'dense archive equals actual Local report');
file_put_contents($work.'/department-reference.json',json_encode(['from'=>$from,'to'=>$day,'all'=>$local['totals'],'selected'=>$one['totals'],'groups'=>$one['groups'],'archive_rows'=>count($snapshot['daily'])],JSON_THROW_ON_ERROR));
echo "METRIC peak_php_bytes ".memory_get_peak_usage(true)."\n";
