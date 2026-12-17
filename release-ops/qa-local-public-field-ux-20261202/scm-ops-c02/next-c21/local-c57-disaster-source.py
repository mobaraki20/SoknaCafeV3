"""C57 source changes against exact HN3 Web; not a delivery package."""
import pathlib,zipfile,io,hashlib,os,sys,subprocess
P=pathlib.Path
assert os.environ.get('SOKNA_QA_DISPOSABLE')=='YES' and os.environ.get('GITHUB_ACTIONS')=='true'
r=P(os.environ['RUNNER_TEMP'])
z=r/'hn3'/'LOCAL-231HN3-DIRECT-HH-N08-QA-NOT-INSTALL.zip'
assert hashlib.sha256(z.read_bytes()).hexdigest()=='a5dfd76a0f6e48a6caa5e04e4201b13cb8b26b8e182d7a539e29b578ea8fcaca'
with zipfile.ZipFile(z) as a: raw=a.read('artifacts/local/web.zip')
assert hashlib.sha256(raw).hexdigest()=='b81af521fb8010fce3f3ff4c34a6946c375f02c9c5c401250bb15b4928827bfd'
root=r/'c57-disaster-web'
with zipfile.ZipFile(io.BytesIO(raw)) as a:
    assert all(not n.startswith('/') and '..' not in P(n).parts for n in a.namelist())
    a.extractall(root)
def change(a,b):
    global s
    assert s.count(a)==1,(str(path),a,s.count(a))
    s=s.replace(a,b)
def save():
    path.write_text(s)
    subprocess.run(['php8.3','-l',str(path)],check=True)
path=root/'src/Domain/Recovery/BusinessBackupService.php';s=path.read_text()
change('    private const EXCLUDED_TABLES=[',"""    private const DISASTER_PRINT_TABLES=['print_agents','print_destinations','print_jobs','print_attempts','print_claim_requests','print_claim_reconciliations'];
    private const EXCLUDED_TABLES=[""")
change('int $actorUserId=0): array\n    {\n        self::requireSodium();\n        self::validatePassphrase($passphrase);\n        $destination=', 'int $actorUserId=0,bool $disaster=false): array\n    {\n        self::requireSodium();\n        self::validatePassphrase($passphrase);\n        $destination=')
change('$this->writeSnapshot($tmp,$actorUserId)', '$this->writeSnapshot($tmp,$actorUserId,$disaster)')
change("'schema_versions'=>$manifest['schema_versions'],'created_at'=>$manifest['created_at'],","'schema_versions'=>$manifest['schema_versions'],'created_at'=>$manifest['created_at'],'schema_version'=>$manifest['schema_version'],")
change('public function restoreEncryptedToEmptyTarget(string $source,string $passphrase,int $actorUserId=0): array','public function restoreEncryptedToEmptyTarget(string $source,string $passphrase,int $actorUserId=0,bool $disaster=false): array')
change('$this->restoreSnapshot($tmp,$actorUserId)','$this->restoreSnapshot($tmp,$actorUserId,$disaster)')
change('if(!in_array($schema,[1,2],true))','if(!in_array($schema,[1,2,3],true))')
change('$allowed=array_flip($this->businessTables());\n                $restoreTables=',"""$this->assertDisasterContract($manifest,$targetVersions);
                $allowed=array_flip($this->businessTables($schema===3));
                $restoreTables=""")
change('private function writeSnapshot(string $path,int $actorUserId): array','private function writeSnapshot(string $path,int $actorUserId,bool $disaster): array')
change('$tables=$this->businessTables();','$tables=$this->businessTables($disaster);')
change("'format'=>self::FORMAT,'schema_version'=>2,'created_at'=>gmdate('c'),","'format'=>self::FORMAT,'schema_version'=>$disaster?3:2,'created_at'=>gmdate('c'),")
change("'excluded_tables'=>self::EXCLUDED_TABLES,'excluded_machine_identity'=>self::EXCLUDED_MACHINE_IDENTITY,","'excluded_tables'=>$disaster?array_values(array_diff(self::EXCLUDED_TABLES,self::DISASTER_PRINT_TABLES)):self::EXCLUDED_TABLES,'excluded_machine_identity'=>self::EXCLUDED_MACHINE_IDENTITY,")
change("            $gz=@gzopen($path,'wb9');","""            if($disaster){
                $manifest['recovery_profile']='disaster-no-print-replay-v1';
                $this->assertDisasterContract($manifest,$versions);
            }
            $gz=@gzopen($path,'wb9');""")
change("if($table==='settlement_records'&&array_key_exists('final_print_job_id',$row))","if(!$disaster&&$table==='settlement_records'&&array_key_exists('final_print_job_id',$row))")
# Never export bearer lease payload in historical claim response. Retain request and attempt history.
change("                    $payload=['kind'=>'row','table'=>$table,'value'=>$row];","""                    if($disaster&&$table==='print_claim_requests')$row['response_snapshot_json']=null;
                    $payload=['kind'=>'row','table'=>$table,'value'=>$row];""")
change('private function restoreSnapshot(string $path,int $actorUserId): array','private function restoreSnapshot(string $path,int $actorUserId,bool $disaster): array')
change("!in_array($manifest['schema_version']??0,[1,2],true)","!in_array($manifest['schema_version']??0,[1,2,3],true)")
change("        $sourceVersions=array_map('strval',(array)($manifest['schema_versions']??[]));","""        if(($manifest['schema_version']===3)!==$disaster){gzclose($gz);throw new RecoveryException('disaster_mode_required','نوع بازیابی باید با قرارداد پشتیبان یکسان باشد.',409);}
        try{$this->assertDisasterContract($manifest,$targetVersions);}catch(Throwable $e){gzclose($gz);throw $e;}
        $sourceVersions=array_map('strval',(array)($manifest['schema_versions']??[]));""")
change('$allowed=array_flip($this->businessTables());\n        // Historical','$allowed=array_flip($this->businessTables($disaster));\n        // Historical')
change('$schema===2?MediaSnapshotCodec::stage','in_array($schema,[2,3],true)?MediaSnapshotCodec::stage')
change("            // The business backup identifies its source,","""            if($disaster){
                // Atomic with the business restore. Do not assign a false submitted,
                // failed or cancelled status to historical work. No old credentials
                // or cached response can become a current printer identity.
                $this->pdo->exec('UPDATE print_jobs SET recovery_archived_at=COALESCE(recovery_archived_at,NOW()),updated_at=updated_at');
                $this->pdo->exec('UPDATE print_claim_requests SET recovery_archived_at=COALESCE(recovery_archived_at,NOW()),response_snapshot_json=NULL');
                $agents=$this->pdo->query('SELECT id FROM print_agents ORDER BY id')->fetchAll(PDO::FETCH_COLUMN);
                $retire=$this->pdo->prepare("UPDATE print_agents SET active=0,retired_at=COALESCE(retired_at,NOW()),token_hash=?,token_hint='recovery',last_error='disaster_reenrollment_required',updated_at=updated_at WHERE id=?");
                foreach($agents as $agent)$retire->execute([hash('sha256',random_bytes(32)),$agent]);
            }
            // The business backup identifies its source,""")
change("if($this->publicClient!==null&&$this->publicClient->configured()){","if(!$disaster&&$this->publicClient!==null&&$this->publicClient->configured()){")
change("}else{$publicFenceError='public_not_configured';}","}else{$publicFenceError=$disaster?'explicit_public_reenrollment_required':'public_not_configured';}")
change("'media_included'=>$schema===2,'media_file_count'=>$schema===2?count($mediaFiles):0,","'media_included'=>in_array($schema,[2,3],true),'media_file_count'=>in_array($schema,[2,3],true)?count($mediaFiles):0,'disaster_print_archive'=>$disaster,'operational_ready'=>false,")
change("if(($first['value']['schema_version']??0)===2 &&","if(in_array($first['value']['schema_version']??0,[2,3],true) &&")
change("if($schema===2)MediaSnapshotCodec::consume","if(in_array($schema,[2,3],true))MediaSnapshotCodec::consume")
change('private function businessTables(): array','private function businessTables(bool $disaster=false): array')
change('$exclude=array_flip(self::EXCLUDED_TABLES);','$exclude=array_flip($disaster?array_diff(self::EXCLUDED_TABLES,self::DISASTER_PRINT_TABLES):self::EXCLUDED_TABLES);')
change('    private function columns(string $table): array',"""    private function assertDisasterContract(array $manifest,array $targetVersions): void
    {
        if(($manifest['schema_version']??0)!==3)return;
        $versions=(array)($manifest['schema_versions']??[]);sort($versions);sort($targetVersions);
        if(($manifest['recovery_profile']??null)!=='disaster-no-print-replay-v1'||$versions!==$targetVersions||!in_array('0098_disaster_print_archive',$versions,true)||($manifest['tables']??null)!==$this->businessTables(true)||array_diff(self::DISASTER_PRINT_TABLES,(array)$manifest['tables']))
            throw new RecoveryException('disaster_contract_incompatible','ساختار یا پوشش پشتیبان حادثه معتبر نیست.',409);
        foreach(['print_jobs','print_claim_requests'] as $table)if(!in_array('recovery_archived_at',$this->columns($table),true))throw new RecoveryException('disaster_contract_incompatible','ستون بایگانی چاپ موجود نیست.',409);
    }

    private function columns(string $table): array""")
change("if($schema!==2||$sourceVersions!==$targetVersions||$restoreTables!==$this->businessTables())","if(!in_array($schema,[2,3],true)||$sourceVersions!==$targetVersions||$restoreTables!==$this->businessTables($schema===3))")
save()
path=root/'database/migrations/0098_disaster_print_archive.sql'
assert not path.exists()
path.write_text("""-- Archive marker only: routine upgrade never archives any existing job.
ALTER TABLE print_jobs ADD COLUMN recovery_archived_at DATETIME NULL DEFAULT NULL;
ALTER TABLE print_claim_requests ADD COLUMN recovery_archived_at DATETIME NULL DEFAULT NULL;
""")
path=root/'src/Domain/Printing/PrintService.php';s=path.read_text()
change("WHERE claimed_by_agent_id=? AND status IN ('reserved','claimed','started','unknown','recovery_hold')","WHERE claimed_by_agent_id=? AND recovery_archived_at IS NULL AND status IN ('reserved','claimed','started','unknown','recovery_hold')")
change("        if(is_array($claim)){\n            if(!hash_equals","        if(is_array($claim)){\n            if($claim['recovery_archived_at']!==null)throw new PrintException('disaster_print_archived','درخواست چاپ پیشین بایگانی شده است.',409);\n            if(!hash_equals")
change("WHERE j.status='pending' AND (j.next_attempt_at","WHERE j.status='pending' AND j.recovery_archived_at IS NULL AND (j.next_attempt_at")
change("WHERE id=? AND status IN('unknown','recovery_hold') FOR UPDATE","WHERE id=? AND recovery_archived_at IS NULL AND status IN('unknown','recovery_hold') FOR UPDATE")
change("            $status=(string)$job['status'];$safe=","            if($job['recovery_archived_at']!==null)throw new PrintException('disaster_print_archived','کار چاپ پیشین بایگانی شده است.',409);\n            $status=(string)$job['status'];$safe=")
change("j.status job_status,j.content_sha256,j.resolved_at FROM","j.status job_status,j.content_sha256,j.resolved_at,j.recovery_archived_at FROM")
change("throw new PrintException('invalid_lease','Lease معتبر نیست.',403);return $a;","throw new PrintException('invalid_lease','Lease معتبر نیست.',403);if($a['recovery_archived_at']!==null)throw new PrintException('disaster_print_archived','کار چاپ پیشین بایگانی شده است.',409);return $a;")
change("AND j.status='reserved' FOR UPDATE","AND j.status='reserved' AND j.recovery_archived_at IS NULL FOR UPDATE")
save()
path=root/'src/Domain/Printing/PrintManagementService.php';s=path.read_text()
change("WHERE j.status IN ('pending','reserved','claimed','started','failed','blocked','unknown','recovery_hold') ORDER","WHERE j.recovery_archived_at IS NULL AND j.status IN ('pending','reserved','claimed','started','failed','blocked','unknown','recovery_hold') ORDER")
change("WHERE j.status IN ('submitted','cancelled') ORDER","WHERE (j.recovery_archived_at IS NOT NULL OR j.status IN ('submitted','cancelled')) ORDER")
change('SELECT status,COUNT(*) c FROM print_jobs GROUP BY status','SELECT status,COUNT(*) c FROM print_jobs WHERE recovery_archived_at IS NULL GROUP BY status')
change("WHERE status='pending' AND attempt_count=0","WHERE recovery_archived_at IS NULL AND status='pending' AND attempt_count=0")
change('SELECT j.id,j.job_type,j.destination_key,j.status,','SELECT j.id,j.job_type,j.destination_key,j.status,j.recovery_archived_at,')
change("$where=\"j.status IN ('\".implode(\"','\",$allowed).\"')\";$params=[];","$where=\"j.status IN ('\".implode(\"','\",$allowed).\"')\";$where=$scope==='active'?'(j.recovery_archived_at IS NULL AND '.$where.')':'(j.recovery_archived_at IS NOT NULL OR '.$where.')';$params=[];")
save()
path=root/'tools/business-backup.php';s=path.read_text()
change("$passFile=cli_arg($argv,'--passphrase-file');if($passFile===''||!is_file($passFile))cli_fail('Passphrase file is required.');$pass=rtrim((string)file_get_contents($passFile),\"\\r\\n\");","""$passFile=cli_arg($argv,'--passphrase-file');$stdin=in_array('--passphrase-stdin',$argv,true);
if($stdin){if($passFile!=='')cli_fail('Choose one passphrase source.');$pass=stream_get_contents(STDIN,1027);if(!is_string($pass)||strlen($pass)>1024)cli_fail('Invalid passphrase.');}
else{if($passFile===''||!is_file($passFile))cli_fail('Passphrase file is required.');$pass=rtrim((string)file_get_contents($passFile),"\\r\\n");}""")
change("if($command==='create'){","if(in_array($command,['create','create-disaster'],true)){")
change("$core->businessBackup()->createEncrypted($output,$pass,0);","$core->businessBackup()->createEncrypted($output,$pass,0,$command==='create-disaster');if($command==='create-disaster'){$check=$core->businessBackup()->inspectEncrypted($output,$pass);if(($check['stream_verified']??false)!==true||($check['schema_version']??0)!==3)cli_fail('Disaster content verification failed.');$meta['stream_verified']=true;$meta['operational_ready']=false;}")
save()
path=root/'tools/restore-business-backup.php';s=path.read_text()
change("if(($argv[1]??'')!=='restore'||","if(!in_array(($argv[1]??''),['restore','restore-disaster'],true)||")
change("$result=$core->businessBackup()->restoreEncryptedToEmptyTarget($source,$pass,0);","$result=$core->businessBackup()->restoreEncryptedToEmptyTarget($source,$pass,0,$argv[1]==='restore-disaster');")
save()
print('C57 exact HN3 disaster source composed; not installable')
