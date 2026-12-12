import os,pathlib,runpy,subprocess
P=pathlib.Path;here=P(__file__).parent
runpy.run_path(str(here/('department-prepare-c05.py' if os.environ.get('SCM_OPS_C07_INTEGRATED')=='YES' else 'finance-prepare-c05.py')))
local=P(os.environ['RUNNER_TEMP'])/'ops'/'local'
def change(p,a,b):
 s=p.read_text();assert s.count(a)==1,(str(p),a,s.count(a));p.write_text(s.replace(a,b))
def add(p,src):
 assert not p.exists();p.write_bytes((here/src).read_bytes())
add(local/'src/Domain/Integrations/HouseChargeContract21.php','house-charge-contract-c06.php')
add(local/'database/migrations/0095_accommodation_itemized_transfers.sql','0095_accommodation_itemized_transfers.sql')
p=local/'bootstrap.php'
change(p,"require_once __DIR__ . '/src/Domain/Integrations/AccommodationService.php';","require_once __DIR__ . '/src/Domain/Integrations/HouseChargeContract21.php';\nrequire_once __DIR__ . '/src/Domain/Integrations/AccommodationService.php';")
p=local/'src/Domain/Integrations/AccommodationTransport.php'
change(p,"    public function charge(array $payload)","    public function reservation(string $code): array{return $this->request('reservation','GET',['reservation_code'=>$code],7);}\n    public function charge(array $payload)")
# A malformed write response is uncertain regardless of HTTP status.
change(p,"'ambiguous'=>$status>=500,'retryable'=>$status>=500","'ambiguous'=>$method!=='GET'||$status>=500,'retryable'=>$status>=500")
p=local/'src/Domain/Finance/SettlementService.php'
change(p,"bool $allowItemizedSubscriber=false): array","bool $allowItemizedSubscriber=false,bool $allowItemizedAccommodation=false): array")
change(p,"&&!($allowItemizedSubscriber&&$destination==='subscriber'&&$mode==='itemized'))","&&!($allowItemizedSubscriber&&$destination==='subscriber'&&$mode==='itemized')&&!($allowItemizedAccommodation&&$destination==='accommodation'&&$mode==='itemized'))")
change(p,"SELECT * FROM accommodation_transfers WHERE session_id=? LIMIT 1 FOR UPDATE","SELECT * FROM accommodation_transfers WHERE session_id=? AND resolved_at IS NULL LIMIT 1 FOR UPDATE")
change(p,"            $account=$this->accountTx($sessionId);\n            $this->assertExpected(\n", """            if($destination==='accommodation'){
                $partial=($accommodationTransfer['allocation_mode']??'legacy_full')==='itemized';
                if($partial!==($mode==='itemized')||($partial&&(!$allowItemizedAccommodation||$requestId!=='accommodation-finalize-'.$accommodationTransferId||$selection!==self::normalizeSelection(json_decode((string)$accommodationTransfer['selection_json'],true,512,JSON_THROW_ON_ERROR)))))
                    throw new SettlementStateConflict('accommodation_allocation_conflict','اقلام انتقال قطعی اقامتگاه قابل تغییر نیست.',409);
            }
            $account=$this->accountTx($sessionId);
            $this->assertExpected(
""")
change(p,"UPDATE accommodation_transfers SET local_finalize_pending=0 WHERE id=?","UPDATE accommodation_transfers SET local_finalize_pending=0,resolved_at=CASE WHEN allocation_mode=\\'itemized\\' THEN NOW() ELSE resolved_at END,resolution_method=CASE WHEN allocation_mode=\\'itemized\\' THEN \\'itemized_settled\\' ELSE resolution_method END WHERE id=?")
change(p,"UPDATE accommodation_transfers SET local_reversal_pending=0 WHERE id=?","UPDATE accommodation_transfers SET local_reversal_pending=0,resolved_at=CASE WHEN allocation_mode=\\'itemized\\' THEN NOW() ELSE resolved_at END,resolution_method=CASE WHEN allocation_mode=\\'itemized\\' THEN \\'itemized_reversed\\' ELSE resolution_method END WHERE id=?")
change(p,"    public function accountTx(int $sessionId", """    /** Server-calculated, immutable partial external invoice. Caller owns session lock and transaction. */
    public function prepareExternalItemizedTx(int $sessionId,int $actorUserId,array $selection,array $expected): array
    {
        if(!$this->pdo->inTransaction())throw new \\LogicException('External settlement preparation requires an open transaction.');
        $account=$this->accountTx($sessionId);
        $this->assertExpected($account,(int)($expected['expected_session_id']??0),(int)($expected['expected_remaining_total']??-1),(string)($expected['expected_signature']??''));
        $review=$this->reviewSelection($account,self::normalizeSelection($selection));
        if((int)$review['total']<1)throw new SettlementException('invalid_amount','مبلغ انتقال باید مثبت باشد.',409);
        $issuedAt=date('Y-m-d H:i:s');
        $issued=$this->periods->issueDocumentNumberTx($issuedAt,$actorUserId,'I');
        return ['account'=>$account,'review'=>$review,'issued'=>$issued,'snapshot'=>$this->paymentSnapshot($account,$review,(string)$issued['invoice_number'],$issuedAt)];
    }

    /** Serialize external state transitions with the existing table-session lock. */
    public function lockExternalSessionTx(int $sessionId): void
    {
        if(!$this->pdo->inTransaction())throw new \\LogicException('External session lock requires transaction.');
        $this->sessionTx($sessionId);
    }

    private function assertNoPendingPartialExternalTx(int $sessionId,?int $ownTransfer=null): void
    {
        $this->lockExternalSessionTx($sessionId);
        $q=$this->pdo->prepare("SELECT id FROM accommodation_transfers WHERE session_id=? AND allocation_mode='itemized' AND resolved_at IS NULL LIMIT 1 FOR UPDATE");
        $q->execute([$sessionId]);$id=$q->fetchColumn();
        if($id!==false&&(int)$id!==$ownTransfer)throw new SettlementStateConflict('accommodation_transfer_open','ابتدا نتیجه انتقال اقامتگاه را تعیین تکلیف کن.',409);
    }

    public function accountTx(int $sessionId""")
# Reversal and discount operations must not invalidate an unresolved external partial transfer.
change(p,"            if($sessionId>0&&$this->hasActiveItemizedTx($sessionId)){","            $this->assertNoPendingPartialExternalTx($sessionId);\n            if($sessionId>0&&$this->hasActiveItemizedTx($sessionId)){")
change(p,"            $stmt=$this->pdo->prepare('SELECT * FROM settlement_records WHERE id=? FOR UPDATE');\n            $stmt->execute([$settlementId]);$record=", """            $lookup=$this->pdo->prepare('SELECT session_id,accommodation_transfer_id FROM settlement_records WHERE id=?');
            $lookup->execute([$settlementId]);$ref=$lookup->fetch(PDO::FETCH_ASSOC);
            if(is_array($ref))$this->assertNoPendingPartialExternalTx((int)$ref['session_id'],$externalConfirmed?(int)$ref['accommodation_transfer_id']:null);
            $stmt=$this->pdo->prepare('SELECT * FROM settlement_records WHERE id=? FOR UPDATE');
            $stmt->execute([$settlementId]);$record=""")
# Existing full preparation retains the original no-prior-receipts rule.
p=local/'src/Domain/Integrations/AccommodationService.php'
change(p,"WHERE session_id=? LIMIT 1');\n        $q->execute([$sessionId]);","WHERE session_id=? ORDER BY (resolved_at IS NULL) DESC,id DESC LIMIT 1');\n        $q->execute([$sessionId]);")
change(p,"            $existing=$this->bySessionTx($sessionId);","            $this->settlements->lockExternalSessionTx($sessionId);\n            $existing=$this->bySessionTx($sessionId);")
change(p,"SELECT * FROM accommodation_transfers WHERE session_id=? LIMIT 1 FOR UPDATE","SELECT * FROM accommodation_transfers WHERE session_id=? AND resolved_at IS NULL LIMIT 1 FOR UPDATE")
change(p,"            $transfer=$this->byIdTx($transferId);\n            if($transfer===null)", """            $hint=$this->byId($transferId);
            if($hint!==null)$this->settlements->lockExternalSessionTx((int)$hint['session_id']);
            $transfer=$this->byIdTx($transferId);
            if($transfer===null)""")
change(p,"            if(in_array((string)$transfer['status'],['void_pending','void_failed','voided'],true))","            if(!empty($transfer['resolved_at']))throw new IntegrationStateConflict('transfer_resolved','این انتقال تعیین تکلیف شده است.',409);\n            if(in_array((string)$transfer['status'],['void_pending','void_failed','voided'],true))")
change(p,"            $this->pdo->prepare(\"UPDATE accommodation_transfers SET status='pending',attempt_count", """            if(($transfer['allocation_mode']??'legacy_full')==='itemized'){
                $account=$this->settlements->accountTx((int)$transfer['session_id']);
                if(!hash_equals((string)$transfer['account_signature'],(string)$account['signature']))throw new IntegrationStateConflict('account_changed','حساب پس از آماده‌سازی تغییر کرده است؛ هزینه ارسال نشد.',409);
                $wire=json_decode((string)$transfer['wire_invoice_snapshot_json'],true,512,JSON_THROW_ON_ERROR);
                $hash=self::payloadHash(self::chargePayloadBase((string)$transfer['external_order_id'],(string)$transfer['reservation_code'],(int)$transfer['amount'],$wire));
                if(!hash_equals((string)$transfer['payload_hash'],$hash))throw new IntegrationStateConflict('transfer_payload_changed','فاکتور انتقال تغییر کرده است؛ ارسال متوقف شد.',409);
            }
            $this->pdo->prepare("UPDATE accommodation_transfers SET status='pending',attempt_count""")
change(p,"        $snapshot=self::canonicalArray($snapshot);\n        $chargePayload=", """        $partial=($transfer['allocation_mode']??'legacy_full')==='itemized';
        if($partial)$snapshot=json_decode((string)$transfer['wire_invoice_snapshot_json'],true,512,JSON_THROW_ON_ERROR);
        $snapshot=self::canonicalArray($snapshot);
        $chargePayload=""")
change(p,"        if(!hash_equals(strtolower((string)($transfer['payload_hash']??'')),$payloadHash)||!hash_equals((string)($transfer['invoice_snapshot_json']??''),$canonicalSnapshot)){","        if(!$partial&&(!hash_equals(strtolower((string)($transfer['payload_hash']??'')),$payloadHash)||!hash_equals((string)($transfer['invoice_snapshot_json']??''),$canonicalSnapshot))){")
change(p,"        $result=$this->transport->charge($chargePayload+['payload_hash'=>$payloadHash,'requested_at'=>date(DATE_ATOM)]);","        $result=$this->transport->charge($chargePayload+['payload_hash'=>$payloadHash,'requested_at'=>date(DATE_ATOM)]);\n        if($partial&&!empty($result['success'])&&!HouseChargeContract21::confirmed($result,(string)$transfer['external_order_id'],'posted'))$result=['success'=>false,'ambiguous'=>true,'code'=>'house_ack_unverified'];")
change(p,"'session_id'=>(int)$transfer['session_id'],'destination'=>'accommodation','mode'=>'full',","'session_id'=>(int)$transfer['session_id'],'destination'=>'accommodation','mode'=>($transfer['allocation_mode']??'legacy_full')==='itemized'?'itemized':'full','selection'=>json_decode((string)($transfer['selection_json']??'[]'),true,512,JSON_THROW_ON_ERROR),")
change(p,"'expected_remaining_total'=>(int)$transfer['amount'],'expected_signature'","'expected_remaining_total'=>(int)($transfer['expected_remaining_total']??$transfer['amount']),'expected_signature'")
change(p,"            ],$user);\n        }catch(Throwable $e){\n            $this->pdo->prepare('UPDATE accommodation_transfers SET local_finalize_pending","            ],$user,false,false,true);\n        }catch(Throwable $e){\n            $this->pdo->prepare('UPDATE accommodation_transfers SET local_finalize_pending")
change(p,"            $transfer=$this->byIdTx($transferId);if($transfer===null)","            $hint=$this->byId($transferId);if($hint!==null)$this->settlements->lockExternalSessionTx((int)$hint['session_id']);\n            $transfer=$this->byIdTx($transferId);if($transfer===null)")
change(p,"            $this->pdo->prepare(\"UPDATE accommodation_transfers SET status='void_pending',void_requested_by_user_id", """            if(($transfer['allocation_mode']??'legacy_full')==='itemized'){
                $other=$this->bySessionTx((int)$transfer['session_id']);
                if($other!==null&&(int)$other['id']!==$transferId)throw new IntegrationStateConflict('transfer_conflict','انتقال دیگری در حال پیگیری است.',409);
                $doc=$this->pdo->prepare("SELECT id FROM settlement_records WHERE accommodation_transfer_id=? AND status='completed' LIMIT 1 FOR UPDATE");$doc->execute([$transferId]);$docId=(int)($doc->fetchColumn()?:0);
                if($docId<1)throw new IntegrationStateConflict('local_finalize_required','ابتدا تسویه محلی انتقال را تعیین تکلیف کن.',409);
                $later=$this->pdo->prepare("SELECT 1 FROM settlement_records sr WHERE sr.session_id=? AND sr.id>? AND sr.status='completed' AND NOT EXISTS(SELECT 1 FROM settlement_records rv WHERE rv.reverses_settlement_id=sr.id AND rv.status='reversal') LIMIT 1");$later->execute([(int)$transfer['session_id'],$docId]);
                if($later->fetchColumn()!==false)throw new IntegrationStateConflict('later_settlement_exists','ابتدا رسید جدیدتر را برگشت بزن؛ هزینه اقامتگاه تغییر نکرد.',409);
                $this->pdo->prepare("UPDATE accommodation_transfers SET resolved_at=NULL,resolution_method=NULL WHERE id=?")->execute([$transferId]);
            }
            $this->pdo->prepare("UPDATE accommodation_transfers SET status='void_pending',void_requested_by_user_id""")
change(p,"        $transfer=$this->byId($transferId);$result=$this->transport->void(['external_order_id'=>(string)$transfer['external_order_id'],'reason'=>$reason,'requested_at'=>date(DATE_ATOM)]);","        $transfer=$this->byId($transferId);$result=$this->transport->void(['external_order_id'=>(string)$transfer['external_order_id'],'reason'=>$reason,'requested_at'=>date(DATE_ATOM)]);\n        if(($transfer['allocation_mode']??'legacy_full')==='itemized'&&!empty($result['success'])&&!HouseChargeContract21::confirmed($result,(string)$transfer['external_order_id'],'voided',(string)$transfer['remote_transaction_id']))$result=['success'=>false,'ambiguous'=>true,'code'=>'house_void_ack_unverified'];")
# When more than one historical allocation exists, choose the unresolved operation, not merely newest.
for path in ['src/Domain/Orders/TableChangeService.php','src/Domain/Orders/GuestOrderService.php','src/Domain/Finance/LateServedAccountingService.php']:
 p=local/path
 change(p,'FROM accommodation_transfers WHERE session_id=? ORDER BY id DESC LIMIT 1 FOR UPDATE','FROM accommodation_transfers WHERE session_id=? AND resolved_at IS NULL ORDER BY id DESC LIMIT 1 FOR UPDATE')
p=local/'src/Domain/Integrations/AccommodationService.php'
change(p,"    public function attemptCharge(int $transferId", (here/'house-partial-prepare-c06.txt').read_text()+"\n    public function attemptCharge(int $transferId")
for p in [local/'src/Domain/Finance/SettlementService.php',local/'src/Domain/Integrations/AccommodationService.php',local/'src/Domain/Integrations/AccommodationTransport.php',local/'src/Domain/Integrations/HouseChargeContract21.php']:
 subprocess.run(['php','-l',str(p)],check=True)
print('PASS partial accommodation candidate overlay; no package or external live mutation')

# Exact transfer recovery identity; never reuse an older receipt for a lost prepare reply.
p=local/'src/Domain/Integrations/AccommodationService.php'
change(p,'public function transferStatusForSession(int $sessionId,array $user): array','public function transferStatusForSession(int $sessionId,array $user,?string $prepareRequestId=null,?int $transferId=null): array')
change(p,"        $q=$this->pdo->prepare('SELECT id,session_id,reservation_code,status,attempt_count,suspicious_response,local_finalize_pending FROM accommodation_transfers WHERE session_id=? ORDER BY (resolved_at IS NULL) DESC,id DESC LIMIT 1');\n        $q->execute([$sessionId]);", """        $where='session_id=?';$args=[$sessionId];
        if($prepareRequestId!==null&&$prepareRequestId!==''){
            if(!preg_match('/^[A-Za-z0-9._:-]{8,96}$/D',$prepareRequestId))throw new IntegrationException('invalid_request_id','شناسه درخواست معتبر نیست.',422);
            $where.=' AND prepare_request_id=?';$args[]=$prepareRequestId;
        }
        if($transferId!==null&&$transferId>0){$where.=' AND id=?';$args[]=$transferId;}
        if(count($args)===1){
            $check=$this->pdo->prepare("SELECT 1 FROM accommodation_transfers WHERE session_id=? AND allocation_mode='itemized' LIMIT 1");
            $check->execute([$sessionId]);if($check->fetchColumn()!==false)return ['state'=>'requires_review','session_id'=>$sessionId,'code'=>'transfer_identity_required'];
            $where.=" AND allocation_mode='legacy_full'";
        }
        $q=$this->pdo->prepare('SELECT id,session_id,reservation_code,status,attempt_count,suspicious_response,local_finalize_pending FROM accommodation_transfers WHERE '.$where.' LIMIT 1');
        $q->execute($args);""")
# Exact completed replays are read-only and must not be blocked by a later open allocation.
p=local/'src/Domain/Finance/SettlementService.php'
s=p.read_text()
a=s.index("            if($destination!=='accommodation'){\n                $acc=")
b=s.index("            $mode=",a)
block=s[a:b];s=s[:a]+s[b:]
anchor="            // A zero-value invoice still closes a real accounted table;"
assert s.count(anchor)==1
s=s.replace(anchor,block+anchor)
p.write_text(s)
# The previous guard checked reversal before its idempotent lookup; keep the session lock,
# but only block a new reversal, not a read-only replay of a committed one.
change(p,"if(is_array($ref))$this->assertNoPendingPartialExternalTx((int)$ref['session_id'],$externalConfirmed?(int)$ref['accommodation_transfer_id']:null);","if(is_array($ref))$this->lockExternalSessionTx((int)$ref['session_id']);")
change(p,"            $later=$this->pdo->prepare(\n                \"SELECT 1 FROM settlement_records sr WHERE sr.session_id=? AND sr.id>?","            $this->assertNoPendingPartialExternalTx((int)$record['session_id'],$externalConfirmed?(int)$record['accommodation_transfer_id']:null);\n            $later=$this->pdo->prepare(\n                \"SELECT 1 FROM settlement_records sr WHERE sr.session_id=? AND sr.id>?")
change(p,"            if($this->isDiscountCorrectionAbandoned($sessionId,$requestId,true))","            $this->assertNoPendingPartialExternalTx($sessionId);\n            if($this->isDiscountCorrectionAbandoned($sessionId,$requestId,true))")
change(p,"        if(!$this->pdo->inTransaction())throw new \\LogicException('Order cancellation refund requires an existing transaction.');","        if(!$this->pdo->inTransaction())throw new \\LogicException('Order cancellation refund requires an existing transaction.');\n        $this->assertNoPendingPartialExternalTx($sessionId);")
change(p,"    public function rebaseRemainingDiscountAfterAdjustmentTx(int $sessionId,string $requestId,array $actor,bool $fullCancellation=false): void\n    {\n        if(!$this->pdo->inTransaction())throw new \\LogicException('Order adjustment requires an open transaction.');","    public function rebaseRemainingDiscountAfterAdjustmentTx(int $sessionId,string $requestId,array $actor,bool $fullCancellation=false): void\n    {\n        if(!$this->pdo->inTransaction())throw new \\LogicException('Order adjustment requires an open transaction.');\n        $this->assertNoPendingPartialExternalTx($sessionId);")
# A partial charge acknowledged after a prior full-mode request must not be finalized under the old identity.
p=local/'public/finance/api.php'
change(p,"transferStatusForSession((int)($_GET['session_id']??0),$user)","transferStatusForSession((int)($_GET['session_id']??0),$user,isset($_GET['prepare_request_id'])?(string)$_GET['prepare_request_id']:null,isset($_GET['transfer_id'])?(int)$_GET['transfer_id']:null)")
change(p,"        WebAction::json(['success'=>true,'result'=>$core->accommodation()->prepare((int)($data['session_id']??0),$reservation,$expected,$user)]);","        if(($data['mode']??'full')==='itemized')WebAction::json(['success'=>true,'result'=>$core->accommodation()->prepareItemized((int)($data['session_id']??0),$reservation['reservation_code'],(array)($data['selection']??[]),$expected,(string)($data['request_id']??''),$user)]);\n        WebAction::json(['success'=>true,'result'=>$core->accommodation()->prepare((int)($data['session_id']??0),$reservation,$expected,$user)]);")
for p in [local/'src/Domain/Integrations/AccommodationService.php',local/'src/Domain/Finance/SettlementService.php',local/'public/finance/api.php']:
 subprocess.run(['php','-l',str(p)],check=True)
print('PASS exact accommodation recovery and Local HTTP dispatch candidate')

if os.environ.get('SCM_OPS_C07_INTEGRATED')=='YES':
 public=local.parent/'public'
 p=public/'src/Remote/RemoteStaffPageRenderer.php'
 change(p,'<form data-department-form><label>از','<form class="sc-form sc-stack" data-department-form><label class="sc-field">از')
 change(p,'</label><label>تا <input type="date" name="to"','</label><label class="sc-field">تا <input type="date" name="to"')
 change(p,'<fieldset><legend>بخش‌ها (بدون انتخاب: همه)</legend>','<fieldset><legend>بخش‌ها (بدون انتخاب: همه)</legend><div class="sc-check-grid">')
 change(p,"echo '</fieldset><button type=\"submit\" class=\"sc-button\">نمایش گزارش","echo '</div></fieldset><button type=\"submit\" class=\"sc-button\">نمایش گزارش")
 subprocess.run(['php','-l',str(p)],check=True)
 print('PASS composed subscriber + department + accommodation Web source; existing responsive check-grid')
