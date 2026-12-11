<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$w=realpath($argv[1]);$cfg=require $w.'/config.php';
if(($cfg['db']['host']??'')!=='127.0.0.1'||($cfg['db']['name']??'')!=='sokna_cp150'||($cfg['db']['pass']??'')!==getenv('QA_DB_PASSWORD'))exit(2);
require $w.'/local/bootstrap.php';$c=sokna_local_bootstrap($cfg);$p=$c->database();$actor=$p->query("SELECT id,role FROM users WHERE username='qa-target'")->fetch(PDO::FETCH_ASSOC);
$cat=$c->catalogAdmin();$menu=(int)$cat->saveMenu(['name'=>'QA C03 menu','status'=>'active','sort_order'=>-1000],$actor)['id'];
$category=(int)$cat->saveCategory(['name'=>'QA C03 menu category','menu_ids'=>[$menu]],$actor)['id'];
$ids=[];foreach(['Single','Small','Medium','Large','Bundle','Choice A','Choice B'] as $i=>$name)$ids[]=(int)$cat->saveItem(['name'=>'QA C03 '.$name,'category_id'=>$category,'menu_ids'=>[$menu],'price'=>100000+10000*$i,'sort_order'=>$i],$actor)['id'];
$members=[];foreach(['small','medium','large'] as $i=>$label)$members[]=['item_id'=>$ids[$i+1],'label'=>$label,'sort_order'=>$i+1];
$family=(int)$cat->saveVariantFamily(['name'=>'QA C03 family','category_id'=>$category,'members'=>$members],$actor)['id'];
$cat->saveBundle(['bundle_item_id'=>$ids[4],'choice_label'=>'QA C03 choice','components'=>[['component_item_id'=>$ids[5],'mode'=>'choice','quantity'=>1,'price_delta'=>0],['component_item_id'=>$ids[6],'mode'=>'choice','quantity'=>1,'price_delta'=>5000]]],$actor);
for($i=0;$i<18;$i++){
  $x=(int)$cat->saveCategory(['name'=>'QA C03 category '.str_pad((string)$i,2,'0',STR_PAD_LEFT).' sample','menu_ids'=>[$menu],'sort_order'=>10+$i],$actor)['id'];
  $cat->saveItem(['name'=>'QA C03 rail item '.$i,'category_id'=>$x,'menu_ids'=>[$menu],'price'=>100000],$actor);
}
$p->prepare('INSERT INTO cafe_tables(name,table_number,code,access_token) VALUES(?,?,?,?)')->execute(['QA C03 free',801,'qa-c03-free','qa-c03-free-token']);$table=(int)$p->lastInsertId();
$q=$p->prepare('SELECT menu_key FROM menus WHERE id=?');$q->execute([$menu]);$key=(string)$q->fetchColumn();
$models=$c->publicProjectionBuilder()->remoteModelsFor(['table_draft_context']);$rows=array_column($models[0]['payload']['catalog'],null,'id');
foreach($ids as $id)if(!isset($rows[$id]))throw new RuntimeException('actual catalog member missing');
file_put_contents($w.'/gap-catalog.json',json_encode(['menu'=>$menu,'menu_key'=>$key,'category'=>$category,'family'=>$family,'ids'=>array_slice($ids,0,4),'bundle'=>$ids[4],'choices'=>array_slice($ids,5),'table'=>$table],JSON_THROW_ON_ERROR));echo "PASS C03 synthetic real catalog with variants, bundle and 19 categories\n";
if(($argv[2]??'')==='public'){
 $publisher=$c->publicEdgePublisher();$keys=['table_draft_context','operations','reports','subscribers','guest_operational'];$publisher->seedProjectionInvalidations($keys,'qa.c03.catalog');$r=$publisher->syncProjectionModelsV2(250,8,20,null,$keys);foreach($keys as $k)if(($r['models'][$k]['ok']??false)!==true)throw new RuntimeException('signed model ACK '.$k);
 for($i=0;$i<24;$i++){$r=$publisher->syncGuestPublication(20);if(($r['success']??false)!==true)throw new RuntimeException('guest publish');if(($r['state']['media_ready']??false)===true)break;}
 if(($r['state']['media_ready']??false)!==true)throw new RuntimeException('guest publication not ready');
 if(($publisher->syncHeartbeat(5)['success']??false)!==true)throw new RuntimeException('signed heartbeat');
 echo "PASS signed real catalog and guest publication\n";
}
