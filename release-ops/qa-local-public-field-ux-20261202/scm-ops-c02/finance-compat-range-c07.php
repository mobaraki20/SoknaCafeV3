<?php
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=realpath($argv[1]);$w=dirname($root);if(!is_file($w.'/.disposable-gate'))exit(3);
require $root.'/bootstrap.php';
$p=json_decode(file_get_contents($w.'/actual-report.json'),true,512,JSON_THROW_ON_ERROR);$a=$p['archive'];
$from=$a['from'];$to=$a['to'];
$r=\Sokna\PublicEdge\Http\PublicReportArchiveRange::aggregate($p,$from,$to);
if($argv[2]==='yes'){if($r===null)throw new RuntimeException('complete actual archive unreadable');if(isset($a['items_packed'])&&count($r['top_items'])!==20)throw new RuntimeException('dense top items');}
else if($r!==null)throw new RuntimeException('incomplete old or unsupported archive accepted');
echo 'PASS exact range reader '.$argv[2].PHP_EOL;
