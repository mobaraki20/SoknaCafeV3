<?php
declare(strict_types=1);
use Sokna\PublicEdge\Update\RoutinePublicUpdateService;
use Sokna\PublicEdge\Emergency\PublicUpdateException;
$base=$argv[1];$r=$base.'/web';$storage=$base.'/state';
require $r.'/src/Emergency/PublicUpdateException.php';require $r.'/src/Update/RoutinePublicUpdateService.php';
function ck($ok,$msg){if(!$ok)throw new RuntimeException($msg);echo "PASS $msg\n";}
function denied(callable $f,string $reason){try{$f();throw new RuntimeException('Unexpected acceptance '.$reason);}catch(PublicUpdateException $e){ck($e->errorCode===$reason,'reject '.$reason);}}
$svc=new RoutinePublicUpdateService($r,$storage,$r.'/resources/update-trust-v1.json');
$manifest=json_decode(file_get_contents($r.'/tools/clean-install-identity-v1.json'),true);$hash=$manifest['managed_tree_sha256'];
ck($svc->verifyFreshInstallBaseline()===$hash,'exact package identity');
ck($svc->snapshot()['managed_tree_matches_expected']===null,'no state auto-enrolled by snapshot');
$path=$r.'/VERSION.txt';$v=file_get_contents($path);file_put_contents($path,$v.' ');denied(fn()=>$svc->verifyFreshInstallBaseline(),'clean_identity_mismatch');file_put_contents($path,$v);
file_put_contents($r.'/unexpected.php','test');denied(fn()=>$svc->verifyFreshInstallBaseline(),'clean_identity_mismatch');unlink($r.'/unexpected.php');
$path=$r.'/emergency.php';$v=file_get_contents($path);file_put_contents($path,$v."\n");denied(fn()=>$svc->verifyFreshInstallBaseline(),'clean_identity_mismatch');file_put_contents($path,$v);
$path=$r.'/tools/clean-install-identity-v1.json';$v=file_get_contents($path);unlink($path);denied(fn()=>$svc->verifyFreshInstallBaseline(),'clean_identity_missing');file_put_contents($path,$v);
$m=$manifest;$m['files'][]=$m['files'][0];file_put_contents($path,json_encode($m));denied(fn()=>$svc->verifyFreshInstallBaseline(),'clean_identity_invalid');file_put_contents($path,$v);
file_put_contents($r.'/install.lock','{}');denied(fn()=>$svc->initializeFreshInstallBaseline($hash),'clean_baseline_existing_state');unlink($r.'/install.lock');
file_put_contents($storage.'/routine-update-v2/leftover','test');denied(fn()=>$svc->initializeFreshInstallBaseline($hash),'clean_baseline_existing_state');unlink($storage.'/routine-update-v2/leftover');
denied(fn()=>$svc->initializeFreshInstallBaseline(str_repeat('0',64)),'clean_identity_mismatch');
ck(!is_file($storage.'/routine-update-v2/state.json'),'negative paths no ledger written');
$svc->initializeFreshInstallBaseline($hash);$s=$svc->snapshot();ck($s['managed_tree_matches_expected']===true&&$s['expected_managed_tree_sha256']===$hash&&$s['pending_verification']===null,'fresh initial ledger verified');
$b=file_get_contents($storage.'/routine-update-v2/state.json');denied(fn()=>$svc->initializeFreshInstallBaseline($hash),'clean_baseline_existing_state');ck($b===file_get_contents($storage.'/routine-update-v2/state.json'),'existing ledger unchanged');
$path=$r.'/.htaccess';$v=file_get_contents($path);file_put_contents($path,$v."\n# test\n");ck($svc->snapshot()['managed_tree_matches_expected']===false,'post-install drift not adopted');file_put_contents($path,$v);ck($svc->snapshot()['managed_tree_matches_expected']===true,'restored exact bytes align');
echo 'PASS all baseline checks'.PHP_EOL;
