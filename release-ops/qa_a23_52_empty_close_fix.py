"""Two-file Local-only delta; canonical cancellation handles stock and audit."""
import os,sys,pathlib,hashlib,json
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
r=P(sys.argv[1]).resolve();assert r.name=='local' and r.is_relative_to(P(os.environ['RUNNER_TEMP']).resolve())
def snapshot():return {p.relative_to(r).as_posix():H(p.read_bytes()) for p in r.rglob('*') if p.is_file()}
before=snapshot()
name='src/Domain/Orders/TableChangeService.php';p=r/name
assert before[name]=='62daeff38899be90bf09d3114905d5904bfb16e2e0e3cae3a7e0f792b6d89db1'
s=p.read_bytes().decode('utf-8')
def once(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
once('        private readonly Observability $observability,','        private readonly Observability $observability,\n        private readonly OrderStaffActionService $orderActions,')
once('     * only when no settlement, unresolved preparation work or followup exists.','     * only when no settlement, unresolved preparation work or followup exists.\n     * Fully zero-adjusted orders may be cancelled by the canonical order owner\n     * in this same transaction; an empty projection alone is never authority.')
once("                [\"SELECT id FROM orders WHERE session_id=? AND status<>'cancelled' LIMIT 1 FOR UPDATE\",[$sessionId],'empty_close_order_exists','این حساب هنوز سفارش دارد؛ از مسیر تسویه یا لغو سفارش استفاده کن.'],\n","")
once("            $guards=[\n","            $zeroOrders=$this->zeroAdjustedOrdersTx($sessionId,$tableId);\n            $guards=[\n")
once("                [\"SELECT id FROM settlement_followup_events WHERE session_id=? LIMIT 1 FOR UPDATE\",[$sessionId],'empty_close_finance_followup','برای این حساب عملیات مالی نیازمند پیگیری ثبت شده است.'],","                [\"SELECT id FROM settlement_followup_events WHERE session_id=? LIMIT 1 FOR UPDATE\",[$sessionId],'empty_close_finance_followup','برای این حساب عملیات مالی نیازمند پیگیری ثبت شده است.'],\n                [\"SELECT id FROM remaining_account_discount_grants WHERE session_id=? LIMIT 1 FOR UPDATE\",[$sessionId],'empty_close_financial_history','این حساب سابقه تخفیف مالی دارد؛ بستن بدون رسید مجاز نیست.'],")
once('            $q=$this->pdo->prepare("UPDATE table_sessions SET status=', '''            foreach($zeroOrders as $orderId){
                // Use the existing owner, including its stock reconciliation,
                // immutable cancellation ledger and preparation print handling.
                // Any failure rolls back every cancellation and the table close.
                $result=$this->orderActions->cancelWholeOrder([
                    'order_id'=>$orderId,
                    'request_id'=>'empty-close:'.hash('sha256',$actorId.':'.$requestId.':'.$orderId),
                    'reason'=>'بستن حساب خالی پس از صفر شدن تمام اقلام با اصلاح ثبت‌شده',
                ],$actor);
                if(($result['success']??false)!==true||($result['status']??'')!=='cancelled')
                    throw new TableChangeException('empty_close_order_exists','لغو سفارش صفرشده تأیید نشد.',409);
            }
            $q=$this->pdo->prepare("UPDATE table_sessions SET status=''')
once("['table_id'=>$tableId,'session_id'=>$sessionId,'request_id'=>$requestId],JSON_UNESCAPED_UNICODE","['table_id'=>$tableId,'session_id'=>$sessionId,'request_id'=>$requestId,'zero_adjusted_cancelled_order_ids'=>$zeroOrders],JSON_UNESCAPED_UNICODE")
anchor='    public function move(array $data,array $user): array'
helper=r"""    /** Lock and classify noncancelled orders before any writes. Only complete,
     * auditable zero-quantity histories qualify; never infer empty from money.
     * The canonical cancellation owner validates stock and grouped history.
     */
    private function zeroAdjustedOrdersTx(int $sessionId,int $tableId): array
    {
        $blocked=static function(): never {
            throw new TableChangeException('empty_close_order_exists','این حساب هنوز سفارش دارد؛ از مسیر تسویه یا لغو سفارش استفاده کن.',409);
        };
        $q=$this->pdo->prepare("SELECT id,table_id,status,order_context,accounting_origin,total_amount FROM orders WHERE session_id=? ORDER BY id FOR UPDATE");
        $q->execute([$sessionId]);$orders=$q->fetchAll(PDO::FETCH_ASSOC)?:[];$eligible=[];
        foreach($orders as $order){
            if((string)$order['status']==='cancelled')continue;
            if((string)$order['status']!=='accounted'||(int)$order['table_id']!==$tableId||
               (string)$order['order_context']!=='table_service'||(string)$order['accounting_origin']!=='regular'||(int)$order['total_amount']!==0)$blocked();
            $id=(int)$order['id'];
            $q=$this->pdo->prepare('SELECT id,quantity,ordered_quantity,line_total FROM order_items WHERE order_id=? ORDER BY id FOR UPDATE');
            $q->execute([$id]);$lines=$q->fetchAll(PDO::FETCH_ASSOC)?:[];
            if($lines===[])$blocked();
            $original=0;$ids=[];
            foreach($lines as $line){
                if((int)$line['quantity']!==0||(int)$line['line_total']!==0)$blocked();
                $original+=(int)$line['ordered_quantity'];$ids[(int)$line['id']]=true;
            }
            if($original<=0)$blocked();
            $q=$this->pdo->prepare('SELECT order_item_id,from_quantity,to_quantity,delta_quantity,parent_adjustment_id,preparation_claimed_before,preparation_ack_status FROM order_item_adjustments WHERE order_id=? ORDER BY id FOR UPDATE');
            $q->execute([$id]);$changes=0;$reduced=false;
            foreach($q->fetchAll(PDO::FETCH_ASSOC)?:[] as $adjustment){
                if(!isset($ids[(int)$adjustment['order_item_id']])||
                   (int)$adjustment['preparation_claimed_before']!==0||
                   (string)$adjustment['preparation_ack_status']!=='not_required')
                    throw new TableChangeException('empty_close_preparation_history','برای این حساب سابقه آماده‌سازی وجود دارد؛ ابتدا بررسی کن.',409);
                if($adjustment['parent_adjustment_id']!==null)$blocked();
                $delta=(int)$adjustment['to_quantity']-(int)$adjustment['from_quantity'];
                if(($delta!==0&&($adjustment['delta_quantity']===null||(int)$adjustment['delta_quantity']!==$delta))||
                   ($delta===0&&$adjustment['delta_quantity']!==null))$blocked();
                $changes+=$delta;$reduced=$reduced||$delta<0;
            }
            if(!$reduced||$original+$changes!==0)$blocked();
            // The empty-close action is not consent to cancel a possibly
            // dispatched preparation slip. Unclaimed jobs may be cancelled
            // by the canonical owner, never deleted here.
            $q=$this->pdo->prepare("SELECT id FROM print_jobs WHERE entity_id=? AND entity_type IN ('order','order_reprint') AND job_type IN ('preparation','preparation_reprint') AND status NOT IN ('pending','blocked','cancelled') LIMIT 1 FOR UPDATE");
            $q->execute([(string)$id]);
            if($q->fetchColumn()!==false)throw new TableChangeException('empty_close_preparation_history','برای این حساب چاپ آماده‌سازی نیازمند بررسی وجود دارد.',409);
            $eligible[]=$id;
        }
        return $eligible;
    }

"""
once(anchor,helper+anchor)
p.write_bytes(s.encode('utf-8'))
name2='src/Core/Bootstrap.php';p=r/name2
assert before[name2]=='e70695533b02fcbd5dbd249e3243d7fc0af7a82a0384da1426a72bc866623b21'
s=p.read_bytes().decode('utf-8')
once('return $this->tableChanges ??= new TableChangeService(\n            $this->database(),$this->identityRepository(),$this->capabilities(),$this->observability()\n','return $this->tableChanges ??= new TableChangeService(\n            $this->database(),$this->identityRepository(),$this->capabilities(),$this->observability(),$this->orderStaffActions()\n')
p.write_bytes(s.encode('utf-8'))
after=snapshot()
assert before.keys()==after.keys() and set(n for n in before if before[n]!=after[n])=={name,name2}
receipt={'status':'TWO_FILE_LOCAL_QA_DELTA','changes':{n:{'before':before[n],'after':after[n]} for n in (name,name2)},'unchanged_local_files':len(before)-2,'production_authorized':False}
print(json.dumps(receipt,indent=2));(r.parent/'receipts'/'empty-close-delta.json').write_text(json.dumps(receipt,indent=2)+'\n')
