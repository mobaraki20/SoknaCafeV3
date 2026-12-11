<?php
declare(strict_types=1);
$root=$argv[1]??throw new RuntimeException('root required');
require $root.'/src/Domain/Reporting/ReportingException.php';
require $root.'/src/Domain/Reporting/ReportingService.php';
use Sokna\Local\Domain\Reporting\ReportingService as R;
use Sokna\Local\Domain\Reporting\ReportingException;
function row($id,$section,$q,$gross,$discount,$tax,$status='completed',$members=null,$origin=null){return ['item_id'=>$id,'preparation_station'=>$section,'quantity'=>$q,'gross_amount'=>$gross,'discount_amount'=>$discount,'tax_amount'=>$tax,'final_amount'=>$gross-$discount+$tax,'status'=>$status,'component_count'=>$members===null?0:count(explode(',',$members)),'station_list'=>$members,'bundle_distribution_origin_id'=>$origin];}
$lines=[row(1,'kitchen',2,200,20,18),row(2,'hot_bar',1,100,10,9),row(3,'cold_bar',3,300,30,27),row(4,'none',1,150,15,14,'completed','cold_bar,hot_bar'),row(4,'none',1,150,15,14,'reversal','cold_bar,hot_bar'),row(5,'none',2,400,40,36,'completed','cold_bar,hot_bar'),row(6,'none',1,90,0,9,'completed','hot_bar'),row(7,null,1,80,0,0),row(8,'none',1,50,5,0),row(9,'cold_bar',1,40,0,0,'cancelled'),row(10,'other',1,70,0,0),row(11,'none',1,30,0,0,'completed',null,42)];
$n=0;function ok($c,$m){global $n;if(!$c)throw new RuntimeException($m);echo 'PASS '.(++$n).' '.$m.PHP_EOL;}
$a=R::summarizeDepartmentSales($lines);$g=array_column($a['groups'],null,'section');
ok($a['totals']===['quantity'=>13,'gross'=>1320,'discount'=>105,'tax'=>99,'net_sales'=>1314],'independently summed signed totals');
ok($g['mixed']['net_sales']===396,'bundle reversal cancels and mixed amount counted once');
ok($g['hot_bar']['net_sales']===198,'single-station bundle attribution');
ok($g['unknown']['net_sales']===110,'missing historic snapshot and distributed bundle missing components');
ok($g['none']['net_sales']===45,'explicit no-section is distinct from unknown');
ok($g['other']['net_sales']===70,'legacy other not silently rewritten');
$b=R::summarizeDepartmentSales($lines,['hot_bar','cold_bar']);ok($b['totals']['net_sales']===495,'combined exclusive selection without mixed duplication');
$c=R::summarizeDepartmentSales($lines,['hot_bar','cold_bar','mixed']);ok($c['totals']['net_sales']===891,'combined explicit mixed selection');
ok($c['mixed_membership'][0]['net_sales']===396,'mixed member stations visible independently of allocation');
foreach($a['totals'] as $k=>$v)ok(array_sum(array_column($a['groups'],$k))===$v&&array_sum(array_column($a['items'],$k))===$v,'group and item reconciliation '.$k);
ok(R::summarizeDepartmentSales([],[])['totals']['net_sales']===0,'verified empty input');
try{R::summarizeDepartmentSales($lines,['not_real']);throw new RuntimeException('invalid accepted');}catch(ReportingException $e){ok($e->errorCode==='invalid_department','invalid selection rejected');}
