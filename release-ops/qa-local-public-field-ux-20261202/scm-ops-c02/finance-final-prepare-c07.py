import os,pathlib,runpy,subprocess
P=pathlib.Path;here=P(__file__).parent
runpy.run_path(str(here/'ops05-ui-public-prepare-c07.py'))
w=P(os.environ['RUNNER_TEMP'])/'ops';local=w/'local';public=w/'public'
def change(p,a,b):
 s=p.read_text();assert s.count(a)==1,(str(p),a,s.count(a));p.write_text(s.replace(a,b))
# Negotiate the inner archive format on the existing authenticated model ACK.
# An immutable prepared model retains its original source_version on retry.
# A rollback between ACK and delivery remains safe: old range readers reject
# missing legacy rows rather than report incomplete totals.
p=public/'src/Http/RemoteReadModelHttpAdapter.php'
change(p,"if(function_exists('gzdecode'))$result['body']['model_encodings']=['gzip-base64-v1'];","if(function_exists('gzdecode'))$result['body']['model_encodings']=['gzip-base64-v1'];\n            if(($result['body']['ok']??false)===true&&\\Sokna\\Shared\\ReportItemArchiveCodec::supported())$result['body']['report_item_archive_formats']=['sokna-report-items-zlib-v1'];")
p=local/'src/Domain/PublicEdge/PublicEdgeSyncClient.php'
change(p,"['supported'=>$supported,'expires_at'=>time()+86400]","['supported'=>$supported,'expires_at'=>time()+86400,'report_items_zlib'=>($body['ok']??false)===true&&in_array('sokna-report-items-zlib-v1',(array)($body['report_item_archive_formats']??[]),true),'report_items_expires_at'=>time()+120]")
change(p,'    private function projectionWirePayload(array $payload): array',"""    public function supportsPackedReportArchive(): bool
    {
        if($this->observability===null)return false;
        try{
            $cap=$this->observability->readJsonFile($this->projectionEncodingPath());
            return ($cap['report_items_zlib']??false)===true&&(int)($cap['report_items_expires_at']??0)>=time();
        }catch(Throwable){return false;}
    }

    private function projectionWirePayload(array $payload): array""")
p=local/'src/Domain/PublicEdge/PublicProjectionBuilder.php'
change(p,'public function remoteModelsFor(array $keys): array','public function remoteModelsFor(array $keys,bool $packedReportArchive=false): array')
change(p,"$add('reports',$this->remoteReportWorkspace());","$add('reports',$this->remoteReportWorkspace($packedReportArchive));")
change(p,'private function remoteReportWorkspace(): array','private function remoteReportWorkspace(bool $packedReportArchive=false): array')
change(p,"$packed=\\Sokna\\Shared\\ReportItemArchiveCodec::pack($report['archive']['items']);","$packed=$packedReportArchive?\\Sokna\\Shared\\ReportItemArchiveCodec::pack($report['archive']['items']):null;")
p=local/'src/Domain/PublicEdge/PublicEdgePublisherService.php'
change(p,'$models=$this->builder->remoteModelsFor([$key]);$model=$models[0]??null;','$models=$this->builder->remoteModelsFor([$key],$key===\'reports\'&&$this->client->supportsPackedReportArchive());$model=$models[0]??null;')
# Legacy V1 and LAN direct readers keep the old archive shape. No codec support
# is inferred from a version string, unsigned field or transport compression.
for root in [local,public]:
 p=root/'src/Shared/ReportItemArchiveCodec.php'
 change(p,'    public static function pack(array $rows): ?array',"""    private static function memoryLimit(): int
    {
        $raw=trim((string)ini_get('memory_limit'));
        if($raw==='-1')return PHP_INT_MAX;
        if(!preg_match('/^([0-9]+)\\s*([KMG]?)$/iD',$raw,$m))return 0;
        $unit=[''=>1,'K'=>1024,'M'=>1048576,'G'=>1073741824][strtoupper($m[2])];
        return (int)min(PHP_INT_MAX,(float)$m[1]*$unit);
    }

    public static function supported(): bool
    {
        return function_exists('gzcompress')&&function_exists('gzuncompress')&&self::memoryLimit()>=134217728;
    }

    private static function enoughMemory(int $bytes,int $count): bool
    {
        return self::supported()&&self::memoryLimit()-memory_get_usage(true)>=$bytes*8+$count*1024+8388608;
    }

    public static function pack(array $rows): ?array""")
 change(p,"$n=strlen($json);if($n>self::MAX_RAW)return null;","$n=strlen($json);if($n>self::MAX_RAW||!self::enoughMemory($n,count($rows)))return null;")
 change(p,"||!function_exists('gzuncompress'))return null;","||!self::enoughMemory($x['raw_bytes'],$x['count']))return null;")
p=public/'src/Setup/PublicSetupService.php'
change(p,"'sodium','openssl','session','zip'","'sodium','openssl','session','zip','zlib'")
change(p,"        $checks[]=$this->check('root_write'","        $checks[]=$this->check('report_codec_memory',\\Sokna\\Shared\\ReportItemArchiveCodec::supported(),(string)ini_get('memory_limit'),'zlib and PHP memory_limit >= 128M');\n        $checks[]=$this->check('root_write'")
for root,paths in [(local,['src/Shared/ReportItemArchiveCodec.php','src/Domain/PublicEdge/PublicEdgeSyncClient.php','src/Domain/PublicEdge/PublicProjectionBuilder.php','src/Domain/PublicEdge/PublicEdgePublisherService.php']),(public,['src/Shared/ReportItemArchiveCodec.php','src/Setup/PublicSetupService.php','src/Http/RemoteReadModelHttpAdapter.php'])]:
 for path in paths:subprocess.run(['php','-l',str(root/path)],check=True)
print('PASS ACK-negotiated bounded report archive candidate; legacy V1 unchanged, no transport ceiling increase')
