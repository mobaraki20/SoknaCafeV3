<?php
declare(strict_types=1);
namespace Sokna\Local\Domain\Reporting;
use PDO;
/** Aggregate financial lines once in SQL. Bounded signed daily facts, no invented bundle prices. */
final class PublicDepartmentSalesSnapshot {
 public static function build(PDO $pdo,string $day):array {
  $date=\DateTimeImmutable::createFromFormat('!Y-m-d',$day);
  if(!$date||$date->format('Y-m-d')!==$day)throw new \InvalidArgumentException('day');
  $from=$date->modify('-365 days')->format('Y-m-d');
  $q=$pdo->prepare("SELECT ts.business_date day,oi.preparation_station,CASE WHEN oi.bundle_distribution_origin_id IS NOT NULL AND oi.bundle_distribution_origin_id<>0 THEN 1 ELSE 0 END bundle_distribution_origin_id, b.station_list,CASE WHEN b.component_count>0 THEN 1 ELSE 0 END component_count,
  SUM(IF(r.status='completed',l.quantity,-l.quantity)) quantity,
  SUM(IF(r.status='completed',l.gross_amount,-l.gross_amount)) gross_amount,
  SUM(IF(r.status='completed',l.discount_amount,-l.discount_amount)) discount_amount,
  SUM(IF(r.status='completed',l.tax_amount,-l.tax_amount)) tax_amount,
  SUM(IF(r.status='completed',l.final_amount,-l.final_amount)) final_amount
  FROM settlement_record_lines l JOIN settlement_records r ON r.id=l.settlement_id JOIN table_sessions ts ON ts.id=r.session_id
  LEFT JOIN order_items oi ON oi.id=l.order_item_id AND (oi.item_id=l.item_id_snapshot OR oi.item_id IS NULL)
  LEFT JOIN (SELECT order_item_id,COUNT(*) component_count,GROUP_CONCAT(DISTINCT preparation_station_snapshot ORDER BY preparation_station_snapshot SEPARATOR ',') station_list FROM order_item_bundle_components GROUP BY order_item_id) b ON b.order_item_id=oi.id
  WHERE ts.business_date BETWEEN ? AND ? AND r.status IN ('completed','reversal')
  GROUP BY ts.business_date,oi.preparation_station,CASE WHEN oi.bundle_distribution_origin_id IS NOT NULL AND oi.bundle_distribution_origin_id<>0 THEN 1 ELSE 0 END,b.station_list,CASE WHEN b.component_count>0 THEN 1 ELSE 0 END LIMIT 12001");
  $q->execute([$from,$day]);$rows=$q->fetchAll(PDO::FETCH_ASSOC);
  if(count($rows)>12000)throw new \OverflowException('department archive exceeds bound');
  $daily=[];foreach($rows as $row){$row['status']='completed';$daily[$row['day']][]=$row;}
  $facts=[];foreach($daily as $d=>$lines){$report=ReportingService::summarizeDepartmentSales($lines);
   foreach($report['groups'] as $row){if($row['section']==='mixed')continue;$row['sections']=[$row['section']];$facts[]=['day'=>$d]+$row;}
   foreach($report['mixed_membership'] as $row){$row['section']='mixed';$facts[]=['day'=>$d]+$row;}
  }
  $out=['format'=>'sokna-department-sales-v1','status'=>'available','range'=>['from'=>$from,'to'=>$day],'currency'=>'IRT','basis'=>'completed_and_reversal_settlement_lines_session_open_day','daily'=>$facts];
  if(strlen(json_encode($out,JSON_THROW_ON_ERROR))>524288)throw new \OverflowException('department archive byte budget');
  return $out;
 }
}
