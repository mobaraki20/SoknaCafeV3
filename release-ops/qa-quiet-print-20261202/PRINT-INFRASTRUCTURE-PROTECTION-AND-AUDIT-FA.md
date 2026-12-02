# سکنا | مرجع دائمی حفاظت از زیرساخت چاپ و ممیزی ریسک
تاریخ: ۲ دسامبر ۲۰۲۶ — وضعیت: READ_ONLY_AUDIT / QA_ONLY / NO_INSTALL / NO_RELEASE
این سند تصمیم مهندسی این مرحله است؛ مجوز انتشار یا تأیید کامل همه سناریوهای تاریخی نیست. در ادامه توسعه باید این مرجع همراه با سورس تجمعی و دفتر موارد باز حفظ شود؛ هیچ گیت قدیمی بدون شواهد جدید حذف یا PASS نشود.

## ۱. هویت و منشأ
- Local عملیاتی گزارش‌شده در دو Support اخیر: 3.0.0-g6.2-workspace.231ha-disaster-recovery-qa-20261202.
- آرشیو دقیق LOCAL-231HA-CONTROLLED-UPDATE.zip: SHA256 5014b19e320ff6ec769b0b5b61b7b7a660883ffcfec1fb18c8abfd68c6088485؛ web.zip: 218e138b1f0d8d92dba0b75980cc4e7b5811d550fcede38168d39b483ff702b7؛ 628 فایل استخراج‌شده، 94 فایل زیر مسیر migration (تعداد فایل، نه ادعای ledger اجرایی). سه فایل هویت انتخابی VERSION.txt، bootstrap.php و SupportBundleWriter.php در هر دو Support نسخه 231ha با آرشیو مطابقت دارند؛ برابری همه فایل‌های نصب‌شده هنوز اثبات نشده.
- Agent گزارش‌شده در دو Support جدید 6.2.11، پروتکل 4، minimum 6.2.5، recommended 6.2.9. سورس بررسی‌شده در commit cc51f679546195a467da8ecc78f2ffc74ed14564؛ تطابق بایتی EXE نصب‌شده با آن هنوز تأیید نشده. 6.2.12 و R323 شواهد QA تاریخی‌اند، نه مبنای نصب فعلی.
- مبنای Local توسعه Stage3-R2 غیرقابل نصب؛ 17 فایل تجمعی قبلی و صفر migration جدید. وصله Agent در همین شاخه QA، جدا از Local. هیچ ساخت بسته نصب، merge، deploy یا تغییر عملیاتی در این ممیزی انجام نشده.
- تجربه اخیر مالک: اختلاف پایدار بین سرعت فیش آماده‌سازی و تسویه مشاهده نشده؛ مسئله واحد PRINT-PHYSICAL-LATENCY باز است. معیار: کلیک تا شروع خروج واقعی کاغذ، نه toast یا submitted_at. هدف 1–2 ثانیه صرفاً هدف پیشنهادی غیرتضمینی است؛ تعیین هدف نهایی پس از baseline.

## ۲. شواهد میدان و محدودیت آنها
سه گزارش 163441-f88befde (231gk، Agent stale)، 164335-b7f8a2f7 و 170715-f3b2c829 (231ha، Agent 6.2.11 متصل) بررسی شدند. دو گزارش جدید: Agent 1، هر دو مقصد customer_receipt و prep_shared روی Cash، یک نسخه، عرض کاغذ 80mm/عرض چاپ 72.1mm، combined و ready. backlog و attention و stalled_unclaimed در لحظه snapshot صفر؛ این به معنای صفر انتظار در طول روز نیست.
محاسبه دوباره با دو snapshot 231ha و dedupe شناسه Job: 65 مورد submitted یک‌تلاش با زمان کامل؛ 43 preparation_reprint، 20 customer_receipt، 2 customer_account_preview. میانه queue→claim به ترتیب 2، 1.5، 2 ثانیه؛ claim→accept صفر در دقت ثانیه‌ای؛ accept→report پنج ثانیه برای هر سه؛ queue→report 7، 6.5 و 7 ثانیه. دامنه کل آماده‌سازی 1–10 و تسویه 1–9 ثانیه. تحلیل قبلی شامل 66 Job در سه snapshot بود. حتی snapshotهای 231ha ممکن است Job تاریخی از قبل ارتقا داشته باشند. این آمار مشاهداتی منتخب است، نه آزمون کنترل‌شده، نه زمان خروج کاغذ. منشأ دقیق پنج ثانیه اثبات نشده.

## ۳. نقشه مسیر و قراردادهای محافظت‌شده
| لایه | قرارداد واجب | مرجع در سورس |
|---|---|---|
| رابط سالن | درخواست کاربر یک بار؛ پاسخ مبهم به معنی مجوز تولید Job تازه نیست؛ تغییر میز/حساب بین تأییدها نباید چاپ تازه بسازد؛ خطاها قابل مشاهده حتی با Toast خاموش | public/assets/staff-app/hall-workspace.js؛ hall-settlement-v32.js؛ Stage3 QA |
| مالک سفارش/تسویه | ثبت چاپ در تراکنش مالک؛ چاپ مجدد دور و حساب کامل مجزا؛ قفل table→session→orders؛ گزینه چاپ تسویه اختیاری؛ چاپ یا نتیجه چاپ نباید ثبت مالی را دوباره اجرا کند | OrderStaffActionService.php:936–970؛ SettlementService.php:823–830 |
| ایجاد Job | requireTx، snapshot محتوا، SHA256، idempotency_key یکتا، رد تعارض محتوا/مقصد، pending یا blocked، ثبت قبل از wake | PrintService.php:248–269؛ migration 0015 |
| API v4 | احراز Agent؛ probe/heartbeat/claim/attempt_status/renew/accept/start/report؛ کنترل Agent+Attempt+lease؛ replay همان بدنه یا 409 | PrintAgentV4HttpAdapter.php؛ PrintService.php:604–741 |
| claim/lease | snapshot پاسخ claim و ترتیب j.id؛ محدودیت batch/attempt cycle؛ فقط رزرو منقضی پیش از Accept آزاد شود؛ عدم آزادسازی خودکار started/ambiguous | PrintService.php:610–648,1063–1067 |
| Accept و Start | receipt محلی + content hash معتبر؛ Accept پیش از Start؛ ثبت سرور پیش از مجوز Worker | PrintService.php:697–719؛ PrintAgentService.cs:917–1022 |
| صف SQLite | synchronous=FULL؛ receipt ثابت در replay؛ تطبیق scope و مقصد؛ outcome و outbox پایدار؛ جلوگیری از اجرای دوباره پس از restart | LocalQueueStore.cs؛ RecoveryPolicy.cs |
| Coordinator | single owner؛ ترتیب job و attempt، آماده بودن مقصد؛ بعد Claim موفق پردازش همان چرخه؛ Poll و Wake تنها تحریک چرخه | PrintAgentService.cs:184–211,917–929؛ PrintWakeSignal.cs |
| Worker | process مستقل؛ guard پیش از start signal؛ timeout، kill tree و اثبات پایان؛ بدون نتیجه قطعی/اثبات پایان، recovery_hold | Runtime/WorkerSupervisor.cs؛ Worker/Program.cs:95–120 |
| Fence و Spooler | fence پایدار قبل StartDoc؛ نتیجه معتبر با Job/Attempt/Receipt/hash؛ پس از احتمال تحویل، retry خودکار ممنوع؛ submitted فقط پذیرش صف نه کاغذ | WinspoolAdapter.cs:10–55؛ PrintAgentService.cs:1017–1125 |
| وضعیت و گزارش | ارسال دوباره همان report نه چاپ دوباره؛ کنترل scope، backoff، auth/reconciliation؛ نتیجه نامشخص نیازمند تصمیم انسانی و audit | Runtime/ReportDispatcher.cs؛ PrintService.php:661–733 |
| Bridge | loopback روی دستگاه صحیح، Origin، pairing، replay، expiry، bounded signal؛ Wake فعلی صرفاً pulse است و مجوز چاپ نیست | LocalBridgeService.cs:185–305؛ PrintWakeSignal.cs |
| رندر | فارسی/RTL، فونت، یادداشت، جدول، ترتیب ایستگاه، ابعاد 58/80، DPI native 1:1 و raster تک‌بیتی؛ هیچ تغییر قالب برای سرعت | ReceiptRenderer.cs؛ WinspoolAdapter.cs؛ R214/R215/R320–323 |
| استقرار/بازیابی | حفظ SQLite/outbox/unknown، قرارداد نسخه، مسیر برگشت کنترل‌شده، نصب واقعی و support identity؛ عدم reset صف یا نصب مجدد برای حل حدسی | R239؛ AgentVersionCompatibility؛ support identity |

نکات تکمیلی: در Local، هر claim با مقصد ready می‌تواند حتی در صف خالی row ثبت کند؛ کاهش Poll بدون سنجش بار MariaDB و حجم write ممنوع. timeout پنج ثانیه report و 25 ثانیه Worker، مکث ثابت نیستند. SQLite busy_timeout=5000 نیز سقف انتظار contention است، نه دلیل اثبات‌شده پنج ثانیه. چاپ آماده‌سازی و مصرف رسپی به ایستگاه وابسته‌اند (R305b)؛ تغییر ایستگاه برای افزایش سرعت ممنوع. مسیر پشتیبان/تغییر مقصد فقط با کنترل وضعیت مجاز و audit. در بررسی سورس هیچ تضمین exactly-once فیزیکی در قطع برق/ابهام وجود ندارد؛ قرارداد جلوگیری از retry خودکار در ابهام و تصمیم انسانی است.

## ۴. تاریخچه و آزمون‌های معتبر (حدود شواهد)
- R178: نمونه قبلی 13s قبل claim و 1s بعد برای prep test؛ 3s+5s برای customer test. Wake مدیریتی بعد از enqueue، بدون job جدید، و fallback polling. https://github.com/mobaraki20/SoknaCafeV3/commit/bebf9c87b0371fa30e03f779becc4c2871c22f3f
- R214/R215: workflow رندر 58/80 و یادداشت/هدر؛ مشاهده workflow به معنای PASS اجرای آن نیست. https://github.com/mobaraki20/SoknaCafeV3/commit/b859473b8d4707307787f1b4a556df2a7b577912 و https://github.com/mobaraki20/SoknaCafeV3/commit/00779442b8e80e90e90d03e05da262fdb15b731f
- R226: گیت PHP/MariaDB و endpoint template/CSRF. https://github.com/mobaraki20/SoknaCafeV3/commit/331d5903a7ce7d742da2dc463ed01543602fe482
- R239: اجرای native-real-exe موفق (run 43709369819)، سند workflow گیت ارتقای 6.2.11→6.2.12، حفظ unknown SQLite و supervisor. نتیجه مربوط به بسته تاریخی است؛ مجوز ارتقای امروز نیست. https://github.com/mobaraki20/SoknaCafeV3/actions/runs/43709369819
- R305b: ممیزی پیشین صراحتاً کاهش فوری Poll و تعمیم بی‌گیت Wake را رد کرده است؛ رابطه none و رسپی. https://github.com/mobaraki20/SoknaCafeV3/blob/qa/sokna-r305b-print-latency-station-20261120/r305b/qa/AUDIT-FA.md
- R320: patch byte/application PASS، نه Windows compile یا physical print. R321: ترتیب آماده‌سازی؛ R322 run 44875961486: windows-agent و static موفق؛ local-print-owner شکست (migration 0059 در fixture تاریخی). R323: قرارداد nested claim اصلاح شده؛ PASS تازه به آن تعمیم داده نمی‌شود. https://github.com/mobaraki20/SoknaCafeV3/actions/runs/44875961486
- A23-50: ایراد تاریخ/offset heartbeat در Local با HTTP/PHP/MariaDB واقعی بازتولید شد، رفع هدفمند و آزمون دقیق بسته 231go موفق؛ run 46474240556 موفق، ولی نه چاپ فیزیکی و نه اثبات علت انحصاری خرابی میدان. https://github.com/mobaraki20/SoknaCafeV3/actions/runs/46474240556
- تست‌های واقعی سورس Agent مرجع: tests/Sokna.PrintAgent.Tests/Program.cs شامل restart پیش/پس Accept، WorkerLaunching بدون proof، crash بعد fence، durable result، report بدون reprint، idempotency، payload mismatch، scope/auth/retry، rollback compatibility؛ tests/Sokna.PrintAgent.Worker.Tests/Program.cs شامل PDF sink و fence. مسیر تاریخی branch fix/print-worker-cross-thread-mutex-release-20261101 دیده شد اما commit رأس آن مربوط به support identity است؛ جزئیات اولیه رفع mutex در این ممیزی مستقلاً بازسازی نشده‌اند.
- Stage3-R2: 35 مرورگر و 7 PHP از مرحله پیشین، 11 کنترل projection شبیه‌سازی، 17 فایل تجمعی؛ SQL query واقعی اکنون PASS روی MariaDB 10.6 و 11.4 در run 46940367250 (دو job موفق، schema مصنوعی محدود، نه migration کامل). https://github.com/mobaraki20/SoknaCafeV3/actions/runs/46940367250
- Agent report-timing patch در سورس pin شده: run 46938192279 موفق؛ compile Service و actual report timing/single-flight regression. این شواهد پس از گزارش قبلی که run قابل مشاهده نبود بازیابی شد. نه Worker کامل/physical print و نه اثبات رفع latency. https://github.com/mobaraki20/SoknaCafeV3/actions/runs/46938192279
- Runهای موازی 46940362913 و 46938187437 نتیجه failure ولی job قابل بازیابی نبود؛ علت مشخص نشده و به عنوان CI ancillary unresolved ثبت می‌شوند، نه PASS یا شکست آزمون اصلی موفق. Agent phase-timing commit 133fda221d5cd40efe7762148abd3c0525eb4f1f هنوز push run قابل بازیابی ندارد؛ compile Service+Worker و roundtrip آن NOT VERIFIED. native user preferences نیز NOT VERIFIED.

## ۵. تصمیم حفاظت و ماتریس تغییر
| پیشنهاد | ریسک | تصمیم |
|---|---|---|
| تحلیل لاگ/Support موجود بدون تغییر | کم | انجام شود |
| زمان‌سنجی محلی صرفاً QA، بدون تغییر منطق و بدون payload/token | کم تا متوسط | فقط بعد از compile، regression و بررسی log overhead؛ فعلاً candidate، نه نصب |
| تغییر report scheduling | متوسط | PASS هدفمند؛ مسئله مستقل سرعت گزارش؛ جداگانه ادغام شود فقط پس از اثبات سود و عدم پسرفت؛ برای latency کاغذ کافی نیست |
| Wake محدود | متوسط تا زیاد | مشروط به اثبات queue wait غالب؛ طراحی محدود به job committed، destination/agent درست، بدون افشای pairing مدیریتی، rate limit و fallback Poll؛ browser localhost روی میزبان غیر Agent آزمایش شود |
| کوتاه کردن Poll | متوسط تا زیاد | فعلاً ممنوع؛ اندازه‌گیری بار، نرخ claim خالی، contention و backoff لازم |
| Renderer / raster / font | زیاد | فعلاً ممنوع؛ فقط با اثبات سهم قابل توجه، benchmark cold/warm، pixel parity، 58/80، RTL، متن بلند، یادداشت و نسخه‌های چاپ |
| تغییر worker process isolation، parallel printing، SQLite durability، lease/fence/retry/transaction | بسیار زیاد | خارج از دامنه بهینه‌سازی؛ فقط پروژه جدا با اثبات ضرورت و تأیید صریح |
| driver/Spooler config یا نصب مجدد | زیاد | بدون تشخیص و rollback برنامه‌ریزی‌شده ممنوع |

## ۶. گیت‌های الزام‌آور قبل از هر تغییر عملیاتی
G0 هویت: ثبت Local/Agent exact hash، config غیرمحرمانه و queue driver؛ مبنای سالم و rollback با حفظ صف.
G1 baseline: در زمان خلوت، اندازه‌گیری click→paper start برای هر نوع چاپ؛ حداقل 10 نمونه هر مسیر در شرایط مشابه (پیشنهاد طراحی، نه شرط مالک)، cold/warm، طول/تعداد آیتم و صف خالی/شلوغ جدا؛ میانه و p95 توصیفی، با نمونه کم فقط جهت‌نما. فقط چاپ آزمایشی یا کار عادی مجاز؛ بدون چاپ تکراری ناخواسته یا تسویه مصنوعی در داده واقعی.
G2 localization: queue→claim، accept→start، start→worker، open device/render/fence/StartDoc/pages/EndDoc و paper start؛ بازه‌های nested جمع نشوند؛ report مستقل و clock domain جدا. لاگ موجود قبل از افزودن ابزار تشخیصی؛ در صورت نیاز phase patch جدا از report fix نیز ارزیابی شود تا اثر دو تغییر مخلوط نشود. تکرارپذیری علت، سپس انتخاب یک تغییر کوچک.
G3 correctness: روی exact Local PHP/MariaDB واقعی و Windows Agent واقعی (Workspace برای ابزار موجود، GitHub QA برای runtime لازم؛ نه production): سفارش و اصلاح/لغو و reprint دور و همه حساب، رسید اختیاری تسویه و پیش‌فاکتور، تغییر میز هنگام تأیید، double-click/replay/conflicting body، CSRF/auth، concurrency دو agent/مقصد، queue fallback، offline/paper out، timeout/lease قبل Accept، قطع ارتباط پس از accept/start/fence/spool/report و restart، عدم auto-reprint unknown، rollback با حفظ outbox/receipt، مالی و موجودی بدون اثر مضاعف.
G4 visual: raster exact comparison پیش/پس در 58/80، 203 و DPIهای پشتیبانی‌شده، متن فارسی، فیش بلند، یادداشت، template variants، ترتیب بخش و copies؛ هیچ تغییر در فیش سالم بدون مجوز.
G5 performance/security: benchmark idle/active و burst، حجم DB writes، CPU/memory، نرخ wake abuse/expiry/replay/unauthorized، عدم افشای pairing، fallback بدون bridge و cross-host. هیچ وعده سرعت قبل از اندازه‌گیری.
G6 integrated release: همه گیت‌های مرتبط با commit/run/job/artifact معتبر؛ نصب تمیز و ارتقا از نسخه واقعی در QA، rollback امن با preserve state، ثبت هش سورس تجمعی و فایل‌های محافظت‌شده؛ بدون merge/install/deploy تا اجازه مستقل.
G7 field acceptance: مقایسه قبل/بعد در سخت‌افزار Cash واقعی، نه PDF یا spooler status؛ عدم گم‌شدن/تکرار و افت کیفیت/ترتیب؛ معیار موفقیت توافق‌شده بر مبنای baseline. تا آن زمان PRINT-PHYSICAL-LATENCY = OPEN؛ تفاوت اختصاصی prep vs settlement = NOT REPRODUCED (نه رفع اثبات‌شده).

## ۷. خروجی و موارد باز
ممیزی این دور core-path و سوابق کلیدی را پوشش داد؛ فهرست کامل همه commitهای تاریخی، برابری EXE نصب‌شده، config و داده زمانی فیزیکی، CI phase patch و native preferences، گیت کلی MariaDB R322 و شکست ancillary هنوز کامل نیست. این سند هیچ‌یک را بسته اعلام نمی‌کند. اولویت: baseline کم‌ریسک و بازیابی شواهد موجود، تکمیل CI هدفمند، سپس تصمیم مبتنی بر داده؛ نه برنامه‌نویسی حدسی.
تمام اصلاحات UI/Toast و idempotency و preference پیشین در Stage3-R2 حفظ می‌شوند؛ این ممیزی آنها را لغو نمی‌کند و به هیچ فایل عملکردی دست نمی‌زند. در چت بعدی ابتدا این سند و PRINT-PHASE-AUDIT-FA.md و manifest Stage3-R2 را بخوان، سپس فقط مورد باز مرتبط را پیش ببر.
