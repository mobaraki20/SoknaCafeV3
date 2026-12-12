<?php
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$w=realpath($argv[1]);if(!is_file($w.'/.disposable-gate'))exit(2);
$p=$w.'/config.php';$c=require $p;
$c['public']['base_url']='http://127.0.0.1:18766';
$c['lan_staff']=['enabled'=>true,'base_url'=>'https://127.0.0.1:18767','allowed_origin'=>'http://127.0.0.1:18766','mode'=>'lan_preferred_public_fallback','config_version'=>2];
file_put_contents($p,'<?php return '.var_export($c,true).';');
