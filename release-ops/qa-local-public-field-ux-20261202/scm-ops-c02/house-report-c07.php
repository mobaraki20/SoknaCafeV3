<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=realpath($argv[1]);if(!$root||basename($root)!=='local'||!is_file(dirname($root).'/.disposable-gate'))exit(2);
require $root.'/bootstrap.php';require dirname($root).'/public/src/Remote/PublicDepartmentSalesArchive.php';
$c=sokna_local_bootstrap(require dirname($root).'/config.php');
$f=json_decode(file_get_contents(dirname($root).'/c05-finance.json'),true,512,JSON_THROW_ON_ERROR);
$day=$f['day'];$from=(new DateTimeImmutable($day))->modify('-365 days')->format('Y-m-d');
$a=\Sokna\Local\Domain\Reporting\PublicDepartmentSalesSnapshot::build($c->database(),$day);
foreach([[],['hot_bar','kitchen'],['cold_bar'],['mixed']] as $sel){
 $local=$c->reporting()->departmentSalesReport($from,$day,$sel);
 $remote=\Sokna\PublicEdge\Remote\PublicDepartmentSalesArchive::report($a,['stale'=>false],$from,$day,$sel);
 if($remote===null||$remote['totals']!==$local['totals'])throw new RuntimeException('integrated report totals mismatch '.json_encode($sel));
 echo 'PASS integrated House/direct/subscriber ledger and department totals '.json_encode($sel).PHP_EOL;
}
