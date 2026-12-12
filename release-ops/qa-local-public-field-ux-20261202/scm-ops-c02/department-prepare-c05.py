import runpy,os,pathlib,subprocess
P=pathlib.Path;here=P(__file__).parent
runpy.run_path(str(here/'finance-prepare-c05.py'))
r=P(os.environ['RUNNER_TEMP'])/'ops';local=r/'local';public=r/'public'
def change(p,a,b):
 s=p.read_text();assert s.count(a)==1,(str(p),a);p.write_text(s.replace(a,b))
for root,path,name in [(local,'src/Domain/Reporting/PublicDepartmentSalesSnapshot.php','department-snapshot-c05.php'),(public,'src/Remote/PublicDepartmentSalesArchive.php','department-archive-c05.php'),(public,'assets/department-report-c05.js','department-report-c05.js')]:
 p=root/path;assert not p.exists();p.write_bytes((here/name).read_bytes())
change(local/'bootstrap.php',"require_once __DIR__ . '/src/Domain/Reporting/PublicItemSalesSnapshot.php';","require_once __DIR__ . '/src/Domain/Reporting/PublicItemSalesSnapshot.php';\nrequire_once __DIR__ . '/src/Domain/Reporting/PublicDepartmentSalesSnapshot.php';")
change(public/'bootstrap.php',"require_once __DIR__ . '/src/Remote/PublicItemSalesArchive.php';","require_once __DIR__ . '/src/Remote/PublicItemSalesArchive.php';\nrequire_once __DIR__ . '/src/Remote/PublicDepartmentSalesArchive.php';")
change(local/'src/Domain/PublicEdge/PublicProjectionBuilder.php',"$report['item_sales_archive']=$sales;","""$report['item_sales_archive']=$sales;
            $department=['format'=>'sokna-department-sales-v1','status'=>'unavailable'];
            try{$department=\\Sokna\\Local\\Domain\\Reporting\\PublicDepartmentSalesSnapshot::build($this->pdo,$businessDate);}catch(\\Throwable $e){error_log('department_snapshot_failed class='.get_class($e).' code='.preg_replace('/[^A-Za-z0-9_-]/','',(string)$e->getCode()));}
            $report['department_sales_archive']=$department;""")
change(public/'src/Http/PublicStaffWorkspaceHttpAdapter.php',"        if(in_array($action,['item_groups'","""        if($action==='department_sales'){
            $caps=array_map('strval',(array)($session['capabilities']??[]));
            if(!array_intersect($caps,['cashier_accounts','shift_supervision','*']))return $this->response(403,['success'=>false,'code'=>'department_forbidden']);
            $archive=(array)($model['payload']['department_sales_archive']??[]);
            $report=\\Sokna\\PublicEdge\\Remote\\PublicDepartmentSalesArchive::report($archive,$model['meta'],(string)($query['from']??''),(string)($query['to']??''),explode(',',(string)($query['sections']??'')));
            if($report===null)return $this->response(409,['success'=>false,'code'=>'department_scope_unavailable','message'=>'بازه یا داده کامل و تازه در دسترس نیست.','staff_meta'=>$model['meta'],'available_range'=>$archive['range']??null]);
            return $this->response(200,['success'=>true,'department_sales'=>$report,'staff_meta'=>$model['meta']]);
        }
        if(in_array($action,['item_groups'""")
# Server-only opt-in for the authorized department report; never expose archive on general raw reads.
p=public/'src/Remote/RemoteReadModelService.php'
change(p,'public function read(array $session, string $modelKey, int $staleSeconds = 90): array','public function read(array $session, string $modelKey, int $staleSeconds = 90, bool $includeDepartmentArchive = false): array')
change(p,"        if ($modelKey === 'reports' && !$this->hasCapability($session,'shift_supervision')) unset($payload['activity']);","        if ($modelKey === 'reports' && !$this->hasCapability($session,'shift_supervision')) unset($payload['activity']);\n        if ($modelKey === 'reports' && (!$includeDepartmentArchive || (!$this->hasCapability($session,'cashier_accounts') && !$this->hasCapability($session,'shift_supervision')))) unset($payload['department_sales_archive']);")
p=public/'src/Http/PublicStaffWorkspaceHttpAdapter.php'
change(p,"        $model=$this->model($session,'reports');if(($model['ok']??false)!==true)return $model['response'];","        $model=$action==='department_sales'?$this->modelResult('reports',$this->core->remoteReadModels()->read($session,'reports',90,true)):$this->model($session,'reports');if(($model['ok']??false)!==true)return $model['response'];")
p=local/'src/Domain/LanStaff/LanStaffGatewayService.php'
change(p,"        if($key==='operations'&&!$this->has($session,'finance.settle'))","        if($key==='reports')unset($payload['department_sales_archive']);\n        if($key==='operations'&&!$this->has($session,'finance.settle'))")
p=public/'src/Remote/RemoteStaffPageRenderer.php';change(p,"        if($canInvoiceHistory)echo '<script src=", """        if($canInvoiceHistory||$this->has($session,'shift_supervision')){
            echo '<details class="sc-data-panel" data-department-report data-api="'.$this->e($workspaceApi).'"><summary>فروش بخش‌های آماده‌سازی</summary><div class="sc-card__body sc-stack"><p>فروش قطعی پس از برگشت، بر اساس روز شروع حساب. فروش ترکیبی فقط یک بار در جمع منظور می‌شود و سهم مالی فرضی ندارد.</p><form data-department-form><label>از <input type="date" name="from" required value="'.$this->e($from).'"></label><label>تا <input type="date" name="to" required value="'.$this->e($to).'"></label><fieldset><legend>بخش‌ها (بدون انتخاب: همه)</legend>';
            foreach(['kitchen'=>'آشپزخانه','hot_bar'=>'بار گرم','cold_bar'=>'بار سرد','none'=>'بدون بخش','other'=>'سایر','unknown'=>'نامشخص','mixed'=>'ترکیبی'] as $k=>$label)echo '<label><input type="checkbox" name="sections" value="'.$k.'">'.$label.'</label> ';
            echo '</fieldset><button type="submit" class="sc-button">نمایش گزارش</button> <button type="button" class="sc-button sc-button--secondary" data-department-export disabled>CSV</button></form><div role="status" data-department-status></div><div class="sc-table-wrap"><table class="sc-table"><thead><tr><th>بخش</th><th>تعداد</th><th>ناخالص</th><th>تخفیف</th><th>مالیات</th><th>خالص (تومان)</th></tr></thead><tbody data-department-rows></tbody></table></div></div></details><script src="'.ProductShell::asset('assets/department-report-c05.js').'" defer></script>';
        }
        if($canInvoiceHistory)echo '<script src=""")
for p in [local/'src/Domain/Reporting/PublicDepartmentSalesSnapshot.php',local/'src/Domain/PublicEdge/PublicProjectionBuilder.php',public/'src/Remote/PublicDepartmentSalesArchive.php',public/'src/Http/PublicStaffWorkspaceHttpAdapter.php',public/'src/Remote/RemoteStaffPageRenderer.php']:subprocess.run(['php','-l',str(p)],check=True)
subprocess.run(['node','--check',str(public/'assets/department-report-c05.js')],check=True)

# The Public router serves only explicitly registered static files.
change(public/'src/Http/PublicHttpKernel.php',r'reports-workspace\.js|notifications-workspace\.js',r'reports-workspace\.js|department-report-c05\.js|notifications-workspace\.js')
subprocess.run(['php','-l',str(public/'src/Http/PublicHttpKernel.php')],check=True)


# C07: preserve old historical report details losslessly within the unchanged
# transport limit. If even the bounded compact representation cannot fit,
# preserve independent models and explicitly refuse the incomplete item range.
for root in [local,public]:
 target=root/'src/Shared/ReportItemArchiveCodec.php'
 assert not target.exists()
 target.write_bytes((here/'department-item-codec-c07.php').read_bytes())
 change(root/'bootstrap.php',"require_once __DIR__ . '/src/Shared/IranTime.php';","require_once __DIR__ . '/src/Shared/IranTime.php';\nrequire_once __DIR__ . '/src/Shared/ReportItemArchiveCodec.php';")
p=local/'src/Domain/PublicEdge/PublicProjectionBuilder.php'
change(p,"            if($owns)$this->pdo->commit();return $report;","""            if(isset($report['archive']['items'])){
                $bytes=static fn(array $r):int=>strlen(json_encode(\\Sokna\\Shared\\IranTime::transport($r),JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES|JSON_PRESERVE_ZERO_FRACTION|JSON_THROW_ON_ERROR));
                if($bytes($report)>1800000){
                    $packed=\\Sokna\\Shared\\ReportItemArchiveCodec::pack($report['archive']['items']);
                    unset($report['archive']['items']);
                    if($packed!==null)$report['archive']['items_packed']=$packed;
                    if($packed===null||$bytes($report)>1800000){
                        unset($report['archive']['items_packed']);
                        $report['archive']['items_status']='unavailable';
                        $report['archive']['items_unavailable_reason']='projection_budget';
                    }
                }
            }
            if($owns)$this->pdo->commit();return $report;""")
p=public/'src/Http/PublicReportArchiveRange.php'
change(p,"||!is_array($archive['destinations']??null)||!is_array($archive['items']??null))return null;","||!is_array($archive['destinations']??null))return null;\n        $itemRows=\\Sokna\\Shared\\ReportItemArchiveCodec::rows($archive);if($itemRows===null)return null;")
change(p,"foreach($archive['items'] as $r)","foreach($itemRows as $r)")
p=public/'src/Http/PublicStaffWorkspaceHttpAdapter.php'
change(p,"        $derived=PublicReportArchiveRange::aggregate($payload,$from,$to);","""        if(($payload['archive']['items_status']??null)==='unavailable'&&!isset($payload['archive']['items'])&&!isset($payload['archive']['items_packed']))
            return $this->response(409,['success'=>false,'code'=>'report_archive_item_scope_unavailable','message'=>'جزئیات اقلام آرشیو این بازه از ظرفیت امن همگام‌سازی بیشتر است؛ گزارش کامل این بازه را از Local دریافت کنید.','staff_meta'=>$model['meta']]);
        $derived=PublicReportArchiveRange::aggregate($payload,$from,$to);""")
# Dashboard fallback consumes the same bounded exact rows. Never expose a
# decompressed bulk payload through the raw report response.
p=public/'src/Remote/RemoteStaffPageRenderer.php'
change(p,"if(!$topItems&&is_array($reports['archive']['items']??null)){foreach($reports['archive']['items'] as $item)","if(!$topItems&&is_array($itemFacts=\\Sokna\\Shared\\ReportItemArchiveCodec::rows((array)($reports['archive']??[])))){foreach($itemFacts as $item)")
for p in [local/'src/Shared/ReportItemArchiveCodec.php',local/'src/Domain/PublicEdge/PublicProjectionBuilder.php',public/'src/Http/PublicReportArchiveRange.php',public/'src/Http/PublicStaffWorkspaceHttpAdapter.php',public/'src/Remote/RemoteStaffPageRenderer.php']:subprocess.run(['php','-l',str(p)],check=True)
