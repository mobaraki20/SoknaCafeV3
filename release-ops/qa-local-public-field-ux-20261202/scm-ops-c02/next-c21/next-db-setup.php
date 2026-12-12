<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$root=realpath($argv[1]);$base=realpath($argv[2]);$out=$argv[3];
if(!$root||!$base||basename($root)!=='HK'||basename($base)!=='HK'||!str_starts_with($root,getenv('RUNNER_TEMP').DIRECTORY_SEPARATOR))exit(2);
$pdo=new PDO('mysql:host=127.0.0.1;port=3306;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_TIMEOUT=>3]);
if(!str_contains((string)$pdo->query('SELECT VERSION()')->fetchColumn(),'MariaDB'))throw new RuntimeException('actual MariaDB required');
if(array_diff($pdo->query('SHOW DATABASES')->fetchAll(PDO::FETCH_COLUMN),['information_schema','mysql','performance_schema','sys']))throw new RuntimeException('nonempty DB host');
$pdo->exec('CREATE DATABASE sokna_c21_notification CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci');
// Use the original exact package's native setup and historical migration engine.
require $base.'/bootstrap.php';require_once $base.'/src/Setup/BrowserSetupService.php';
$setup=new \Sokna\Local\Setup\BrowserSetupService(dirname($base),$base);
$r=$setup->installNew(['data_dir'=>dirname($base).'/data','db'=>['host'=>'127.0.0.1','port'=>'3306','name'=>'sokna_c21_notification','user'=>'root','pass'=>getenv('QA_DB_PASSWORD')],'admin_user'=>'c21-fixture-admin','admin_password'=>'synthetic-qa-admin-not-real','cafe_name'=>'QA C21','table_count'=>2]);
if(!($r['success']??false))throw new RuntimeException('actual historical setup failed');
echo "PASS baseline actual setup\n";
