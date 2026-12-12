<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('GITHUB_ACTIONS')!=='true')exit(2);
$root=realpath($argv[1]);require $root.'/bootstrap.php';$cfg=require dirname($root).'/config.php';
$c=sokna_local_bootstrap($cfg);$p=$c->publicEdgePublisher();
$r=$p->syncProjectionModelsV2(250,4,4,(int)(microtime(true)*1000)+20000,['reports']);
echo 'V2_RESULT '.json_encode($r,JSON_THROW_ON_ERROR).PHP_EOL;
if(!($r['success']??false))throw new RuntimeException('actual V2 report sync failure');
$h=$p->syncHeartbeat(5);if(!($h['success']??false))throw new RuntimeException('heartbeat failed');
echo "PASS actual V2 publisher and heartbeat\n";
