<?php
declare(strict_types=1);
// Synthetic catalog provider; actual renderer and client assets are unmodified.
// No database, credentials, external requests or deployment.
namespace Sokna\QA {
final class Fixture {
public static function bundle(): array {
    $items=[];foreach(['بستنی وانیلی','بستنی شکلاتی','بستنی زعفرانی','بستنی توت فرنگی','چای'] as $k=>$name){
        $items[]=['id'=>$k+1,'category_id'=>1,'name'=>$name,'price'=>100000,'available'=>true,'takeaway_allowed'=>true,'description'=>'نمونه آزمایشی'];
    }
    // Separate current-featured fixture: only the changed price/card context.
    if (in_array(getenv('SOKNA_QA_FEATURED_CONTEXT'),['35jw','231hg'],true)) {
        foreach ($items as $k=>&$item) {
            $item['featured']=$k<4;
            $item['featured_position']=$k+1;
            $item['description']=$k%2===0?'نمونه آزمایشی':'توضیح آزمایشی طولانی برای بررسی چیدمان کارت پیشنهادهای کافه';
        }
        unset($item);
        $items[0]['discount_reference_price']=125000;
    }
    return ['snapshot'=>['cafe_name'=>'سکنا آزمایشی','categories'=>[['id'=>1,'name'=>'منو']],'items'=>$items,'tables'=>[['id'=>1,'name'=>'میز آزمایشی','token'=>'qa-table']]],'availability'=>['order_acceptance'=>true,'waiter_enabled_table'=>true,'tables'=>['1'=>['session'=>['status'=>'active','token'=>'qa-session','session_token'=>'qa-session']]]]];
}
public static function state(): array {return ['enabled'=>true,'model_fresh'=>true,'availability_fresh'=>true,'order_intake_enabled'=>true,'command_ready'=>true,'mutation_ready'=>true];}
}}
namespace Sokna\PublicEdge\Guest {
final class GuestRuntimeService {public function bundle(string $id):array{return \Sokna\QA\Fixture::bundle();}public function actionState(array $b):array{return \Sokna\QA\Fixture::state();}}
}
namespace Sokna\Local\Domain\GuestLan {
final class GuestLanRuntimeService {public function bundle(string $id):array{return \Sokna\QA\Fixture::bundle();}public function actionState(array $b):array{return \Sokna\QA\Fixture::state();}}
}
namespace {
if(getenv('GITHUB_ACTIONS')!=='true'||PHP_SAPI!=='cli'||$argc!==3)exit(2);
$root=$argv[1];$c=$argv[2];if($c==='local'){require $root.'/src/Domain/GuestLan/GuestLanPageRenderer.php';$renderer=new \Sokna\Local\Domain\GuestLan\GuestLanPageRenderer(new \Sokna\Local\Domain\GuestLan\GuestLanRuntimeService());}elseif($c==='public'){require $root.'/src/Guest/GuestPageRenderer.php';$renderer=new \Sokna\PublicEdge\Guest\GuestPageRenderer(new \Sokna\PublicEdge\Guest\GuestRuntimeService());}else exit(2);
$r=$renderer->render('qa-fixture',['table'=>'qa-table'],['transport_mode'=>$c==='local'?'local_lan':'public_edge','orders'=>'/qa/orders','create_order'=>'/qa/create','order_quote'=>'/qa/quote','waiter_call'=>'/qa/waiter']);
if($r['status']!==200)throw new \RuntimeException('fixture render failed');
echo $r['body'];
}
