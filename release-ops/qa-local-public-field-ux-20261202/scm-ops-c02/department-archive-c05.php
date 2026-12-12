<?php
declare(strict_types=1);
namespace Sokna\PublicEdge\Remote;
final class PublicDepartmentSalesArchive {
 const SECTIONS=['kitchen','hot_bar','cold_bar','none','other','unknown','mixed'];
 const FIELDS=['quantity','gross','discount','tax','net_sales'];
 private static function day($s):bool {if(!is_string($s)||!preg_match('/^(\\d{4})-(\\d{2})-(\\d{2})$/D',$s,$p))return false;return checkdate((int)$p[2],(int)$p[3],(int)$p[1]);}
 public static function report(array $a,array $meta,string $from,string $to,array $sections):?array {
  if(($meta['stale']??true)!==false||($a['format']??'')!=='sokna-department-sales-v1'||($a['status']??'')!=='available'||($a['currency']??'')!=='IRT'||($a['basis']??'')!=='completed_and_reversal_settlement_lines_session_open_day')return null;
  $first=$a['range']['from']??null;$last=$a['range']['to']??null;
  if(!self::day($from)||!self::day($to)||!self::day($first)||!self::day($last)||$from>$to||$from<$first||$to>$last||$first>$last)return null;
  if((new \DateTimeImmutable($first))->diff(new \DateTimeImmutable($last))->days!==365)return null;
  if($sections===[''])$sections=[];$sections=array_values(array_unique($sections));if(array_diff($sections,self::SECTIONS))return null;
  $facts=$a['daily']??null;if(!is_array($facts)||count($facts)>12000)return null;
  $empty=array_fill_keys(self::FIELDS,0);$total=$empty;$groups=[];$seen=[];
  foreach($facts as $r){
   $day=$r['day']??null;$key=$r['section']??null;$m=$r['sections']??null;
   if(!self::day($day)||$day<$first||$day>$last||!in_array($key,self::SECTIONS,true)||!is_array($m)||!array_is_list($m)||!$m||array_diff($m,array_slice(self::SECTIONS,0,6))||count(array_unique($m))!==count($m))return null;
   if($key==='mixed'?count($m)<2:($m!==[$key]))return null;
   sort($m);$id=$day.':'.$key.':'.implode(',',$m);if(isset($seen[$id]))return null;$seen[$id]=1;
   foreach(self::FIELDS as $f)if(!is_int($r[$f]??null))return null;
   if($r['gross']-$r['discount']+$r['tax']!==$r['net_sales'])return null;
   if($day<$from||$day>$to||($sections&&!in_array($key,$sections,true)&&!($key==='mixed'&&array_intersect($m,$sections))))continue;
   if(!isset($groups[$key]))$groups[$key]=['section'=>$key]+$empty;
   foreach(self::FIELDS as $f){$groups[$key][$f]+=$r[$f];$total[$f]+=$r[$f];}
  }
  ksort($groups);return ['range'=>['from'=>$from,'to'=>$to],'sections'=>$sections,'groups'=>array_values($groups),'totals'=>$total,'currency'=>'IRT','bundle_allocation'=>'mixed_once_not_component_revenue'];
 }
}
