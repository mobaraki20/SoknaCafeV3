# سکنا — تصمیم ادامه صرفاً انتشار A23-59 | ۱ دسامبر ۲۰۲۶

دستور مالک: به قسمت سالم دست نزن؛ فقط مانع واقعی انتشار را اصولی و پایدار رفع کن. این سند وضعیت فعلی را بر گزارش‌های قدیمی مقدم می‌داند، بدون تغییر تصمیم یا کاهش استاندارد پذیرش. مرجع ماشینی [a23-59-release-continuity.json](a23-59-release-continuity.json). سورس fc4ff35db3bf5660a1e009641807d5ebeac3700a9a41400a1768559a1fcb31ed، Local 231gu / Public 35jk ثابت، Windows KEEP. هیچ‌یک از چهار ZIP تغییر یا بازسازی نشده‌اند.

## تقدم آخرین پذیرش
[مرحله 50B](https://drive.google.com/open?id=1ab8KrRW6fbOe35AT9kwE2oHsBm0U34CR) و [52](https://drive.google.com/open?id=1bppvuzqj6MmUU_2BFnWIaIwOzFkBBTGt) ۹ ضرورت باقی داشتند. [تطبیق نهایی A21، ۲۸ نوامبر](https://drive.google.com/open?id=1o_nxF1BfDmCLqrCD26-U6fCFydh3awW5) هر ۹ و مجموع ۱۳ ضرورت همان دوره را در دامنه فنی آزموده پذیرفته است. [دفتر ۲۱ مورد](https://drive.google.com/open?id=1szbj64KiXwKT2e08o82FFZnIbBrGKBLY): ۱۸ نرم‌افزاری پذیرفته، سه میدانی، چاپ فیزیکی جدا. اعداد تاریخی را جمع نزن و به وضعیت قبل از پذیرش برنگرد. هیچ یک از ۹ مورد به عنوان پرونده توسعه انجام‌نشده طبقه‌بندی نمی‌شود. پذیرش دقیق بسته جدید یا میدان از این حکم استنتاج نمی‌شود.

| شناسه | مرجع اصلی و مانده واقعی |
|---|---|
| SYS-L520 | Exact A23-59 existing-origin normal native and dual Public route QA PASS. Installed binary/host and final operator identity separate. |
| SYS-L521 | Exact A23-59 GK interruption recovery at APACHE_STOPPED and POINTER_SWITCHED PASS; prior late response/readback preserved. No replay of successful installation tests. |
| SYS-L523 | A21 Windows CLI acceptance and subsequent scratch/restore-identity/independent restore evidence retained; BusinessBackupService and authority dependency changed since A21. Only reconcile exact changed recovery dependencies against later receipts; not a new whole restore backlog. |
| SYS-L524 | Prior peer/fence, guarded transfer, signed guest ACK and browser evidence retained. Later authority/sync dependency changes require narrow evidence linkage, not general peer testing. |
| SYS-L544 | A21 CLI seed/media proof supersedes old partial label; preserve. Same changed recovery dependency linkage as SYS-L523, shared evidence not duplicate tests. |
| SYS-L545 | Prior multipart, restore and subsequent Windows/Vault evidence retained; link only affected dependency proofs. |
| SYS-L546 | Prior corrupt ciphertext/recovery rejection and later scratch/restore evidence retained; link only affected dependency proofs. |
| GUEST-L346 | A21 actual child kill before/after commit PASS. Local GuestContent/identity/bootstrap.php and all SQL: 99 exact prior files; Bootstrap.php only changed TableChangeService wiring. Preserve original cleanup scope; no rerun absent affected dependency or reproduced failure. |
| FIN-L220 | Original FINANCE=0 VERIFY=0 REPORTS=0 REPRINT=0; unrelated UI=1 retained. 106 Local Finance/Tax/Expenses/migration files exact. Finance API diff adds only separately routed account_preview_print branch; no existing financial action removed. Preserve original explicit-date/expense/tax scope, no blanket acceptance of later Hall/print/field or untested forms. |

## شاهد واقعی حفظ محصول
آرشیو اصلی A21 (Artifact 15254366335) دریافت شد؛ SHA و CRC، مقایسه مستقل Clean قدیم با source و Clean فعلی، ۴۲ قبل/بعد، صفر حذف، ۱۰۵ SQL قبلی ثابت + یک SQL افزایشی Public. ۸۳۷ فایل قدیمی نسبت به **سورس** فعلی ثابت و ۸۳۶ نسبت به **Clean** فعلی ثابت است: یک اختلاف بیشتر مربوط به شناسنامه managed Local تولیدشده در کارخانه است (هفت metadata نسبت به source، هشت نسبت به Clean). هر ۸۸۶ مسیر سورس در Clean مقصد حاضر است؛ Local inner web همان Clean است، Public payload همه فایل‌های مشترک بایت‌به‌بایت برابر و شش مسیر مستقل طبق قرارداد خارج آن‌اند. ۹۹ فایل دامنه cleanup/هویت/SQL و ۱۰۶ فایل مالی/مالیات/هزینه/SQL در Local با A21 یکسان‌اند. این مقایسه رفتار همه مسیرها یا پذیرش میدانی را اثبات نمی‌کند، ولی دلیل مشخصی برای تغییر یا تکرار عمومی این بخش‌ها ایجاد نکرده است.

## فقط چهار شرط اصلی باقی
- R146: اتصال شواهد رویدادهای مصوب، نه تکرار dispatcher یا فراخوان و diagnostics پذیرفته در دامنه آزمون.
- ماتریس مصوب: تطبیق آخرین شواهد per-ID با وابستگی‌های واقعاً تغییرکرده، نه بازکردن همه سوابق.
- بصری: اتصال تصاویر بررسی‌شده در دامنه اصلی؛ فقط مانده مستند و مشخص.
- هویت بسته عملیاتی: چهار ZIP فعلی دقیق و QA هستند؛ رسید مستقل operator و مجوز تحویل هنوز صادر نشده. از مسیر موجود کارخانه/تحویل کنترل‌شده استفاده شود، نه تغییر نام یا flags.

این همان چهار شرط REG-003 است، هیچ شرط جدیدی وضع نشده. ۲۷ HOLD اصلی محفوظ؛ ۱۹ مختومه، یک ادغام، هفت مانده فنی تاریخی نه هفت مانع تازه انتشار. هر PASS قبلی با هویت و دامنه اصلی حفظ شود. وضعیت‌های طراحی، میدانی و غیرضروری به توسعه جدید تبدیل نشوند. فقط در صورت رگرسیون بازتولیدشده یا تغییر وابستگی مؤثر مستند، بررسی متمرکز و در صورت لزوم اصلاح محدود با حفظ baseline. اگر مدرک ناقص است، اول اصل مدرک را بازیابی کن؛ نه تغییر محصول. نصب موجود و نصب تازه و پذیرش میدان جدا؛ پیش‌نیازهای امنیتی، پشتیبان مستقل و احراز مبدأ در عملیات مجاز حذف نمی‌شوند. R268 مستقل است. هیچ Source promotion به main یا release مجاز نیست. 


## تنها نقص اثبات‌شده در دامنه اصلی R146
[اصلاح محدود قرارداد سه فراخوان Public](A23_59_R146_CONFIRMED_CORRECTION_FA.md) و [پین سورس اصلاح‌شده](a23-59-r146-correction-source-candidate.json) را بخوان. سورس A23-59 اصلی و چهار ZIP قبلی محفوظ؛ نامزد اصلاح فقط سورس است و پذیرش کارخانه/مجوز تحویل ندارد. Local بایت‌به‌بایت ثابت. برای همین نقص کنترل بازگشت ماندگار ثبت شد؛ هیچ پرونده نامرتبط باز نشود.


## تصمیم اجرایی ۶ دسامبر ۲۰۲۶ — تعیین دامنه REG-003، بدون تغییر نتیجه تاریخی یا کنترل فنی

به استناد دستور صریح مالک درباره خاتمه چرخه بررسی تاریخی و اجازه بازنگری معیارهای صرفاً مستندی، این بند مرز اعمال سیاست انتشار جاری را روشن می‌کند. اصل REG-003-RELEASE-PRIORITY-DECISION-FA.md مورخ ۱۱ نوامبر، ابزارهای source-first و نتایج/رجیسترهای تاریخی به همان شکل محفوظ‌اند.

- ابزار تاریخی check_source_preservation-source-first.py به دو SHA ثابت R157، دقیقاً 583/222 فایل، نبود هر افزوده/حذف و برابری کامل catalog SQL قدیمی پین شده است. این فرض‌ها فقط برای checkpoint خود معتبرند؛ عدم انطباق یک نسخه تجمعی دارای افزوده و migration مصوب با این اعداد، به‌خودی‌خود نقص یا مانع تازه انتشار نیست. اجرای دوباره آن برای 231hg/35jw یا تغییر پین‌های تاریخی برای سبز کردن نتیجه ممنوع است. کنترل فنی معادل در مسیر جاری همان source intake/checkpoint و source-to-exact-candidate، کارخانه و گیت‌های واقعی مؤلفه است: احراز هویت، حفظ همه تغییرات مصوب، SQL تاریخی و migration افزایشی مجاز، manifest/payload و هش نهایی همچنان لازم‌اند. Source Intake به تنهایی پذیرش رفتار یا اجازه تحویل نیست.
- دو PIN غایب R157 و مقایسه میزبان در ابزار تاریخی از قبل diagnostic بودند؛ کمبود صرفاً آرشیوی (از جمله شمارش سوابق/تصاویر تاریخی غیرقابل انتساب به یک تعهد مصوب فعلی) در پرونده تاریخی با NOT_VERIFIED حفظ می‌شود و به کار توسعه یا مطالبه بازسازی سند تبدیل نمی‌شود. اگر یک معیار رفتاری، بصری یا حفظ اصلاح واقعاً در دامنه مصوب جاری است، شواهد معتبر همان معیار ضروری می‌ماند؛ نبود چنین شواهدی را نمی‌توان صرفاً مستندی نامید. معیارهای مجهول/ردشده/تعلیقی در HOLD اصلی باقی می‌مانند، نه PASS و نه تعهد جدید.
- check_historical_coverage-source-first.py در حالت release هشت boolean واقعی را با شرط all جمع می‌کند؛ گزینه scope-specific، override یا disposition مستندی ندارد. وضعیت تاریخی 4/8 و سه شکاف r146_toast_dialog_behavior_audited، approved_fix_matrix_verified و visual_regression_source_verified همچنان NOT_VERIFIED در دامنه کامل تاریخی‌اند. source_package_identity_verified نیز فقط در محدوده هویت فنی exact candidate دارای شاهد است، نه هویت و مجوز operator. هیچ boolean یا گزارش قبلی تغییر نمی‌کند. جایگزین کردن این شرط‌ها با true، دستکاری گیت برای عبور، یا استفاده از یک receipt جدید به عنوان waiver مجاز نیست.
- بررسی سه مسیر Public Clean، Local Clean و Public Update مستقل است. فقدان qualification Local Update، LAN یا پذیرش مقصد دیگری، مانع فنی بررسی Clean یا Public نیست. مجوز بررسی سورس checkpoint مشترک 231hg-35jv-recovered-joint-qa-20261205 و شواهد دقیق بسته‌ها حفظ می‌شوند؛ مجوز بررسی با مجوز تحویل operator و مجوز نصب مقصد یکسان نیست. تحویل کنترل‌شده همان بایت‌ها از مسیر receipt موجود فقط پس از اثبات معیارهای ضروری دامنه مصوب همان بسته و مجوز واقعی تحویل ممکن است. همه کنترل‌های امنیت، حفاظت داده، backup/restore، auth، origin و صحت نصب fail-closed هستند.
- حکم نهایی درباره بازنگری محدود: خاتمه بررسی تاریخی قطعی است؛ بازسازی آرشیو یا آزمون گذشته برای پر کردن denominator ممنوع. هیچ سازوکار پذیرفته‌شده فعلی برای تبدیل شکاف رفتار/ماتریس/بصری اثبات‌نشده به مجوز انتشار پیدا نشد. تصویب مالک فقط برای معیار صرفاً مستندی است و نمی‌تواند به جای اثبات یک الزام واقعی رفتار یا ایمنی عمل کند. برای انتشار بی‌قید، REG-003 همچنان BLOCKED؛ برای تحویل کنترل‌شده نیز تا تعیین رسمی دامنه مصوب و احراز هویت operator، receipt مجاز صادر نشده است. توقف همین پرونده تعیین تکلیف می‌شود، نه شروع چرخه تازه جستجو یا تغییر محصول.
