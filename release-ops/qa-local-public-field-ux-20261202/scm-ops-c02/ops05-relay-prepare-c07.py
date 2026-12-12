import os,pathlib,runpy,subprocess
P=pathlib.Path;here=P(__file__).parent
runpy.run_path(str(here/'ops05-ui-local-prepare-c07.py'))
w=P(os.environ['RUNNER_TEMP'])/'ops';local=w/'local';public=w/'public'
def change(p,a,b):
 s=p.read_text();assert s.count(a)==1,(str(p),a,s.count(a));p.write_text(s.replace(a,b))
names=['search','status','prepare','charge','recover','finalize']
kinds=['settlement.accommodation_'+n for n in names]
allk=','.join(repr(k) for k in kinds);writek=','.join(repr(k) for k in kinds[2:])
p=local/'src/Domain/Integrations/AccommodationService.php'
change(p,'    public function recoverItemizedCharge(int $transferId',"""    public function assertPartialTransferIdentity(int $transferId,int $sessionId,string $requestId,array $actor): void
    {
        $this->assertCashier($actor);
        $r=$this->byId($transferId);
        if(!is_array($r)||$sessionId<1||(int)$r['session_id']!==$sessionId||($r['allocation_mode']??'legacy_full')!=='itemized'||!preg_match('/^[A-Za-z0-9._:-]{8,96}$/D',$requestId)||!hash_equals((string)($r['prepare_request_id']??''),$requestId))
            throw new IntegrationStateConflict('transfer_identity_conflict','شناسه انتقال با درخواست اصلی مطابقت ندارد.',409);
    }

    public function recoverItemizedCharge(int $transferId""")
p=local/'src/Relay/SettlementRealtimeAdapter.php'
change(p,'        private readonly LateServedAccountingService $lateServed,','        private readonly LateServedAccountingService $lateServed,\n        private readonly \\Sokna\\Local\\Domain\\Integrations\\AccommodationService $accommodation,')
change(p,"if(!in_array($kind,['settlement.commit'","if(!in_array($kind,["+allk+",'settlement.commit'")
change(p,"        if($kind==='settlement.late_catalog')","""        if($kind==='settlement.accommodation_search')
            return ['rows'=>$this->accommodation->searchReservations((string)($payload['q']??''),$actor)];
        if($kind==='settlement.accommodation_status'){
            $identity=(string)($payload['prepare_request_id']??'');
            if(!preg_match('/^[A-Za-z0-9._:-]{8,96}$/D',$identity))throw new SettlementException('invalid_request_id','شناسه پیگیری معتبر نیست.',422);
            return $this->accommodation->transferStatusForSession((int)($payload['session_id']??0),$actor,$identity,isset($payload['transfer_id'])?(int)$payload['transfer_id']:null);
        }
        if($kind==='settlement.accommodation_prepare'){
            if(($payload['mode']??'')!=='itemized')throw new SettlementException('invalid_mode','مسیر اقامتگاه راه دور فقط انتخاب اقلام را می‌پذیرد.',422);
            $r=$this->accommodation->prepareItemized((int)($payload['session_id']??0),(string)($payload['reservation_code']??''),(array)($payload['selection']??[]),$payload,(string)($payload['prepare_request_id']??''),$actor);
            return ['id'=>(int)$r['id'],'reservation_code'=>(string)$r['reservation_code'],'amount'=>(int)$r['amount']];
        }
        if(in_array($kind,['settlement.accommodation_charge','settlement.accommodation_recover','settlement.accommodation_finalize'],true)){
            $id=(int)($payload['transfer_id']??0);$identity=(string)($payload['prepare_request_id']??'');
            $this->accommodation->assertPartialTransferIdentity($id,(int)($payload['session_id']??0),$identity,$actor);
            $r=match($kind){
                'settlement.accommodation_charge'=>$this->accommodation->attemptCharge($id,$actor),
                'settlement.accommodation_recover'=>$this->accommodation->recoverItemizedCharge($id,$identity,$actor),
                default=>$this->accommodation->finalizeLocal($id,$actor),
            };
            if(($r['success']??true)===false)return ['success'=>false,'code'=>(string)($r['code']??'accommodation_result_uncertain'),'message'=>'نتیجه انتقال نیازمند پیگیری همان شناسه است.'];
            $s=$r['local']??$r;
            return ['settlement_id'=>(int)($s['settlement_id']??0),'session_id'=>(int)($s['session_id']??0),'destination'=>(string)($s['destination']??''),'invoice_number'=>(string)($s['invoice_number']??''),'closes_session'=>(bool)($s['closes_session']??false),'remaining_total'=>(int)($s['remaining_total']??0)];
        }
        if($kind==='settlement.late_catalog')""")
p=local/'src/Core/Bootstrap.php'
change(p,'new SettlementRealtimeAdapter($this->identityRepository(), $this->settlements(), $this->lateServed())','new SettlementRealtimeAdapter($this->identityRepository(), $this->settlements(), $this->lateServed(), $this->accommodation())')
p=local/'src/Relay/RealtimeDispatchService.php'
change(p,'    public function isMutation(array $envelope): bool','    public function isExternalSaga(array $envelope): bool\n    {\n        return in_array((string)($envelope[\'kind\']??\'\'),['+writek+'],true);\n    }\n\n    public function isMutation(array $envelope): bool')
change(p,"if(in_array($kind,['settlement.commit','settlement.late_catalog'","if(in_array($kind,["+allk+",'settlement.commit','settlement.late_catalog'")
p=local/'src/Domain/LanStaff/LanStaffRealtimeReceiptService.php'
change(p,'public function dispatch(string $installationId,array $envelope,callable $handler,?int $trustedPublicNow=null): array','private function dispatchNonAtomic(string $installationId,array $envelope,callable $handler,?int $trustedPublicNow=null,bool $externalSaga=false): array')
change(p,'        [$state,$result,$error]=$this->invoke($handler);',"""        if($externalSaga){
            try{$v=$handler();$state='committed';$result=is_array($v)?$v:[];$error='';
                if(($result['success']??true)===false){$state='unknown_review';$error='accommodation_saga_unconfirmed';}
            }catch(Throwable){$state='unknown_review';$result=['success'=>false,'code'=>'accommodation_saga_unconfirmed','message'=>'نتیجه انتقال را با همان شناسه اولیه بررسی کنید.'];$error='accommodation_saga_unconfirmed';}
        }else{[$state,$result,$error]=$this->invoke($handler);}""")
change(p,'    private function dispatchNonAtomic(','    public function dispatch(string $installationId,array $envelope,callable $handler,?int $trustedPublicNow=null): array\n    {\n        return $this->dispatchNonAtomic($installationId,$envelope,$handler,$trustedPublicNow);\n    }\n\n    public function dispatchExternalSaga(string $installationId,array $envelope,callable $handler,?int $trustedPublicNow=null): array\n    {\n        if(!in_array((string)($envelope[\'kind\']??\'\'),['+writek+'],true))throw new \\LogicException(\'unsupported external saga\');\n        return $this->dispatchNonAtomic($installationId,$envelope,$handler,$trustedPublicNow,true);\n    }\n\n    private function dispatchNonAtomic(')
p=local/'src/Domain/LanStaff/LanStaffGatewayService.php'
change(p,'private const RT_CAP=[','private const RT_CAP=['+','.join(repr(k)+"=>'finance.settle'" for k in kinds)+',')
change(p,":$this->receipts->dispatch((string)$session['installation_id'],$envelope,fn()=>$this->realtime->dispatch($envelope));",":($this->realtime->isExternalSaga($envelope)?$this->receipts->dispatchExternalSaga((string)$session['installation_id'],$envelope,fn()=>$this->realtime->dispatch($envelope)):$this->receipts->dispatch((string)$session['installation_id'],$envelope,fn()=>$this->realtime->dispatch($envelope)));")
p=local/'src/Domain/PublicEdge/PublicEdgeRelayService.php'
for suffix in [',$trustedNow','']:
 a="                }else{\n                    $receipt=$this->realtimeReceipts->dispatch($this->client->installationId(),$envelope,fn()=>$this->dispatchAuthorizedPublicRealtime($envelope)"+suffix+");"
 b="                }elseif($this->realtime->isExternalSaga($envelope)){\n                    $receipt=$this->realtimeReceipts->dispatchExternalSaga($this->client->installationId(),$envelope,fn()=>$this->dispatchRealtimeMutationWithVisibility($envelope)"+suffix+");\n"+a
 change(p,a,b)
change(p,'$processed++;if($atomicMutation)$processedKinds[]=$kind;','$processed++;if($atomicMutation||$this->realtime->isExternalSaga($envelope))$processedKinds[]=$kind;')
p=public/'src/Realtime/RealtimeService.php'
change(p,"        'settlement.commit', 'settlement.late_catalog'","        "+allk+", 'settlement.commit', 'settlement.late_catalog'")
change(p,"        'settlement.commit' => 'finance.settle',","".join("        "+repr(k)+" => 'finance.settle',\n" for k in kinds)+"        'settlement.commit' => 'finance.settle',")
# No remote UI activation in this backend-only candidate.
for root,paths in [(local,['src/Domain/Integrations/AccommodationService.php','src/Core/Bootstrap.php','src/Relay/SettlementRealtimeAdapter.php','src/Relay/RealtimeDispatchService.php','src/Domain/LanStaff/LanStaffRealtimeReceiptService.php','src/Domain/LanStaff/LanStaffGatewayService.php','src/Domain/PublicEdge/PublicEdgeRelayService.php']),(public,['src/Realtime/RealtimeService.php'])]:
 for path in paths:subprocess.run(['php','-l',str(root/path)],check=True)
print('PASS explicit bounded external saga relay candidate; remote UI still disabled')
