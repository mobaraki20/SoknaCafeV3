<?php
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$w=realpath($argv[1]);if(!is_file($w.'/.disposable-gate'))exit(2);
$p=$w.'/config.php';$c=require $p;
$c['integrations']['accommodation']=['enabled'=>true,'base_url'=>'http://127.0.0.1:18889','api_key'=>'synthetic-c07-house-only'];
file_put_contents($p,'<?php return '.var_export($c,true).';');
