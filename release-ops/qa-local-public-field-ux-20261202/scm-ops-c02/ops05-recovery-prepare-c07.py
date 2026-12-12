import os,pathlib,runpy,subprocess
P=pathlib.Path;here=P(__file__).parent
assert os.environ.get('SCM_OPS_C07_INTEGRATED')=='YES'
runpy.run_path(str(here/'house-prepare-c06.py'))
local=P(os.environ['RUNNER_TEMP'])/'ops'/'local'
def change(p,a,b):
 s=p.read_text();assert s.count(a)==1,(str(p),a,s.count(a));p.write_text(s.replace(a,b))
p=local/'src/Domain/Integrations/AccommodationService.php'
change(p,"return $this->transport->withEnabled(fn():array=>$this->attemptChargeEnabled($transferId,$user));","return $this->transport->withEnabled(fn():array=>$this->withChargeLock($transferId,fn():array=>$this->attemptChargeEnabled($transferId,$user)));")
change(p,"    private function attemptChargeEnabled(int $transferId,array $user): array","""    /** An explicit cashier recovery, never a new charge or a generic retry.
     * The same connection holds a DB advisory lock through the external call;
     * a concurrent request cannot race a live send. The lock also disappears
     * on connection loss, while the durable pending/attempt state remains.
     */
    public function recoverItemizedCharge(int $transferId,string $prepareRequestId,array $user): array
    {
        $this->assertCashier($user);
        if(!preg_match('/^[A-Za-z0-9._:-]{8,96}$/D',$prepareRequestId))
            throw new IntegrationException('invalid_request_id','شناسه درخواست معتبر نیست.',422);
        return $this->transport->withEnabled(fn():array=>$this->withChargeLock($transferId,fn():array=>$this->attemptChargeEnabled($transferId,$user,$prepareRequestId)));
    }

    private function withChargeLock(int $transferId,callable $fn): array
    {
        if($transferId<1)throw new IntegrationException('invalid_transfer','شناسه انتقال معتبر نیست.',422);
        $name='sokna_house_charge_'.substr(hash('sha256',(string)$this->pdo->query('SELECT DATABASE()')->fetchColumn().':'.$transferId),0,40);
        $lock=$this->pdo->prepare('SELECT GET_LOCK(?,0)');$lock->execute([$name]);
        if((int)$lock->fetchColumn()!==1)throw new IntegrationStateConflict('accommodation_charge_in_progress','ارسال همان انتقال در جریان است؛ دوباره وضعیت را بررسی کنید.',409);
        $lock->closeCursor();
        try{return $fn();}
        finally{$release=$this->pdo->prepare('SELECT RELEASE_LOCK(?)');$release->execute([$name]);$release->closeCursor();}
    }

    private function attemptChargeEnabled(int $transferId,array $user,?string $recoveryRequestId=null): array""")
change(p,"            if((string)$transfer['status']==='posted'){\n                $this->pdo->commit();$local=$this->finalizeLocal", """            if($recoveryRequestId!==null&&(($transfer['allocation_mode']??'legacy_full')!=='itemized'||!hash_equals((string)($transfer['prepare_request_id']??''),$recoveryRequestId)))
                throw new IntegrationStateConflict('transfer_identity_conflict','شناسه پیگیری انتقال مطابقت ندارد.',409);
            if((string)$transfer['status']==='posted'){
                $this->pdo->commit();$local=$this->finalizeLocal""")
change(p,"            if((int)($transfer['suspicious_response']??0)===1 || ((string)$transfer['status']==='pending' && (int)($transfer['attempt_count']??0)>0))\n                throw new IntegrationStateConflict('remote_result_unknown','ارسال قبلی اقامتگاه نامعلوم یا در حال انجام است؛ پیش از تلاش دوباره باید نتیجه از سیستم اقامتگاه بررسی شود.',409);","""            $unknown=(int)($transfer['suspicious_response']??0)===1 || ((string)$transfer['status']==='pending' && (int)($transfer['attempt_count']??0)>0);
            if($unknown&&$recoveryRequestId===null)
                throw new IntegrationStateConflict('remote_result_unknown','ارسال قبلی اقامتگاه نامعلوم است؛ فقط بازیابی صریح همان انتقال مجاز است.',409);
            if($recoveryRequestId!==null&&(!$unknown||(string)$transfer['status']!=='pending'))
                throw new IntegrationStateConflict('recovery_not_applicable','این انتقال در وضعیت بازیابی نتیجه نامعلوم نیست.',409);""")
# Re-use immutable metadata from the prepared wire invoice for every partial send.
change(p,"$this->transport->charge($chargePayload+['payload_hash'=>$payloadHash,'requested_at'=>date(DATE_ATOM)])","$this->transport->charge($chargePayload+['payload_hash'=>$payloadHash,'requested_at'=>$partial?(string)$snapshot['issued_at']:date(DATE_ATOM)])")
# Any unsuccessful replay remains ambiguous: do not convert an earlier uncertain commit into a definite failure.
# Charge and void have similar failure paths; modify only the charge method.
s=p.read_text()
a=s.index('    private function attemptChargeEnabled(')
b=s.index('    public function finalizeLocal(',a)
part=s[a:b];old="$ambiguous=(bool)($result['ambiguous']??false);$code=self::clip((string)($result['code']??'remote_error'),80);"
assert part.count(old)==1
p.write_text(s[:a]+part.replace(old,"$ambiguous=$recoveryRequestId!==null||(bool)($result['ambiguous']??false);$code=self::clip((string)($result['code']??'remote_error'),80);")+s[b:])

# The recovery entry point is guarded by the same finance HTTP authorization and CSRF.
p=local/'public/finance/api.php'
change(p,"    if($action==='accommodation_charge')","    if($action==='accommodation_recover')$respondAccommodation($core->accommodation()->recoverItemizedCharge((int)($data['transfer_id']??0),(string)($data['prepare_request_id']??''),$user),'بازیابی نتیجه انتقال کامل نشد.');\n    if($action==='accommodation_charge')")
for p in [local/'src/Domain/Integrations/AccommodationService.php',local/'public/finance/api.php']:subprocess.run(['php','-l',str(p)],check=True)
print('PASS explicit identity-bound partial charge recovery candidate; no automatic replay')
