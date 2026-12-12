<?php
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=realpath($argv[1]);if(!is_file(dirname($root).'/.disposable-gate'))exit(2);
require $root.'/bootstrap.php';$c=sokna_local_bootstrap(require dirname($root).'/config.php');
$r=$c->publicEdgePublisher()->syncAutomaticProjection(5);
if(!($r['channels']['auth']['ok']??false)||!($r['channels']['installation']['ok']??false))throw new RuntimeException('actual signed auth projection failed: '.json_encode(array_map(fn($v)=>['ok'=>$v['ok']??null,'code'=>$v['code']??null],$r['channels']??[])));
echo "PASS actual signed auth projection with Local minted LAN token\n";
