"""One-file Local QA delta. Original A23-49 and all other component bytes remain immutable."""
import hashlib, json, os, pathlib, sys
assert os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("SOKNA_QA_DISPOSABLE")=="YES"
root=pathlib.Path(sys.argv[1]).resolve()
assert root.name=="local" and root.is_relative_to(pathlib.Path(os.environ["RUNNER_TEMP"]).resolve())
H=lambda b:hashlib.sha256(b).hexdigest()
def snapshot():return {p.relative_to(root).as_posix():H(p.read_bytes()) for p in root.rglob("*") if p.is_file()}
before=snapshot()
name="src/Domain/Printing/PrintService.php"
p=root/name
assert before[name]=="76e1966b86c6273653279638c11165ce6a6f401b945708d7ef44d622db66f8d5"
s=p.read_bytes().decode("utf-8")
def once(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
once("self::nullable($data['last_submission_at']??null,30)","self::heartbeatSubmissionTime($data['last_submission_at']??null)")
anchor="    public function pdfTestBridge(array $user,int $preferredAgentId=0): array"
helper=r'''    /** Worker wire timestamps carry an offset; Local DATETIME is Tehran wall time. */
    private static function heartbeatSubmissionTime(mixed $value): ?string
    {
        if($value===null||(is_string($value)&&trim($value)===''))return null;
        if(!is_string($value)||strlen($value)>64)
            throw new PrintException('invalid_last_submission_at','زمان آخرین ارسال چاپ معتبر نیست.',422);
        try{
            $local=\Sokna\Shared\IranTime::localDb($value);
            if(!preg_match('/^[1-9]\d{3}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/D',$local))
                throw new \InvalidArgumentException('invalid_datetime');
            return $local;
        }catch(\InvalidArgumentException){
            throw new PrintException('invalid_last_submission_at','زمان آخرین ارسال چاپ معتبر نیست.',422);
        }
    }

'''
once(anchor,helper+anchor)
p.write_bytes(s.encode("utf-8"))
after=snapshot()
assert before.keys()==after.keys() and [n for n in before if before[n]!=after[n]]==[name]
receipt={"status":"ONE_FILE_QA_DELTA","checkpoint":"A23-50-PRINT-HEARTBEAT-QA","base":"A23-49","source_archive_sha256":"51a3251d8bdc715f1806e36da7cf6ccc1c66a82f40d14dd29f07c1a25a122b2b","changed_path":name,"before":before[name],"after":after[name],"unchanged_local_files":len(before)-1,"migration_changed":False,"public_changed":False,"windows_changed":False,"production_authorized":False,"delivery_authorized":False}
(root.parent/"delta-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
print(json.dumps(receipt,indent=2))
