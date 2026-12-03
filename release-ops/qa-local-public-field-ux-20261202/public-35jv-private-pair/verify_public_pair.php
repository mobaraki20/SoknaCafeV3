<?php
declare(strict_types=1);
// Read-only product methods on an isolated extracted QA image; no DB or installation.
$root=realpath($argv[1]);$store=realpath($argv[2]);$expected=$argv[3];
require_once $root.'/src/Emergency/PublicUpdateException.php';
require_once $root.'/src/Update/RoutinePublicUpdateService.php';
require_once $root.'/src/Update/EmergencyOwnerCandidate.php';
$r=new Sokna\PublicEdge\Update\RoutinePublicUpdateService($root,$store,$root.'/resources/update-trust-v1.json');
$e=new Sokna\PublicEdge\Emergency\PublicUpdateService($root,$store,$root.'/resources/update-trust-v1.json');
$method=new ReflectionMethod($e,'managedTreeDigest');
$checks=[];
function ck(bool $b,string $label):void{global $checks;if(!$b)throw new RuntimeException($label);$checks[]=$label;}
ck($r->verifyFreshInstallBaseline()===$expected,'real_clean_baseline_readonly');
ck($r->managedTreeDigest()===$expected,'real_routine_managed_tree');
ck($method->invoke($e)===$expected,'real_emergency_managed_tree');
// Mutation is confined to the copied test fixture and reverted in finally.
$p=$root.'/resources/public-db-backup-profile-v1.json';$raw=file_get_contents($p);
try {file_put_contents($p,$raw."\n");try{$r->verifyFreshInstallBaseline();throw new RuntimeException('unexpected_acceptance');}catch(Sokna\PublicEdge\Emergency\PublicUpdateException $x){ck($x->errorCode==='clean_identity_mismatch','reject_changed_managed_bytes');}} finally{file_put_contents($p,$raw);}
$p=$root.'/src/Emergency/PublicUpdateException.php';$raw=file_get_contents($p);
try{file_put_contents($p,$raw."\n");try{$r->verifyFreshInstallBaseline();throw new RuntimeException('unexpected_acceptance');}catch(Sokna\PublicEdge\Emergency\PublicUpdateException $x){ck($x->errorCode==='clean_identity_mismatch','reject_changed_protected_bytes');}}finally{file_put_contents($p,$raw);}
ck($r->verifyFreshInstallBaseline()===$expected,'restored_exact_fixture');
ck(!file_exists($root.'/install.lock')&&!file_exists($root.'/config.php')&&count(scandir($store))===2,'no_install_or_state_created');
echo json_encode(['status'=>'PASS_READ_ONLY_PACKAGE_IDENTITY','checks'=>$checks,'managed_tree'=>$expected,'native_install_executed'=>false,'production_authorized'=>false],JSON_PRETTY_PRINT|JSON_UNESCAPED_SLASHES).PHP_EOL;
