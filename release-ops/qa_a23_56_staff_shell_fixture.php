<?php
declare(strict_types=1);
// Render the actual ProductShell and shared Hall partial with synthetic permissions.
if(PHP_SAPI!=='cli'||getenv('GITHUB_ACTIONS')!=='true'||$argc!==3)exit(2);
[$script,$root,$c]=$argv;if(!in_array($c,['local','public'],true))exit(2);
if($c==='local'){
 require $root.'/src/Core/Session.php';
 $_SERVER['SCRIPT_NAME']='/operator/index.php';$_SERVER['SCRIPT_FILENAME']=$root.'/public/operator/index.php';$_SERVER['DOCUMENT_ROOT']=$root.'/public';
}
foreach(['SCDS','LocalUrl','AssetUrl','ProductShell'] as $name)require $root.'/src/UI/'.$name.'.php';
if($c==='public')\Sokna\Local\UI\LocalUrl::configure('');
final class SyntheticShellCore {
 public function auth():object{return new class{public function hasCapability(string $cap,array $user):bool{return in_array($cap,['orders_floor','cashier_accounts','shift_supervision','preparation'],true);}};}
 public function time():object{return new class{public function timezone():string{return 'Asia/Tehran';}public function nowUtcIso():string{return '2026-12-01T00:00:00Z';}};}
 public function uiPreferences():object{return new class{public function forUserContext(array $u):array{return [];}};}
}
$core=new SyntheticShellCore();$user=['id'=>1,'role'=>'admin','display_name'=>'کاربر آزمایشی','installation_id'=>'qa','projection_id'=>'qa','_staff_ui'=>['mode'=>$c,'body_attrs'=>['projection-id'=>'qa']]];
\Sokna\Local\UI\ProductShell::start($core,$user,'سالن و میزها','operator','وضعیت میزها');
$hallConfig=['csrf'=>'','mode'=>$c,'auto_load'=>false,'can_order'=>true,'can_cashier'=>true,'can_supervise'=>true,'can_admin'=>true,'api'=>'/qa/hall','order_api'=>'/qa/order','finance_api'=>'/qa/finance','subscriber_api'=>'/qa/subscriber','printing_url'=>''];
$hallAsset=static fn(string $p):string=>\Sokna\Local\UI\ProductShell::asset($p);
require $root.'/resources/shared-staff-ui/hall-workspace.php';
foreach(['assets/order-line-ui.js','assets/staff-app/order-draft-workspace.js','assets/hall-settlement-v32.js'] as $p)echo '<script src="'.\Sokna\Local\UI\ProductShell::asset($p).'" defer></script>';
\Sokna\Local\UI\ProductShell::end();
