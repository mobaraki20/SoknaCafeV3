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


## آخرین نامزد ثابت — 231gu / 35jl
[نتیجه دقیق کارخانه، ارتقا و تطبیق مستقل](A23_59_R146_FACTORY_CONTINUITY_FA.md). این نتیجه بر وضعیت QA قدیمی 35jk مقدم است؛ Local ثابت، Public جدید پذیرفته آزمایشگاهی، نه مجوز تحویل. شواهد موفق بدون تکرار حفظ شوند؛ چهار شرط اصلی REG003 همچنان بدون تغییر.


## اصلاح محدود خطای نوع اعلان تسویه
[شاهد بازتولید و اصلاح](A23_59_R146_TONE_CORRECTION_FA.md). فقط پنج مقدار اعلان؛ منطق مالی ثابت. نامزد جدید صرفاً QA؛ قبلی محفوظ؛ پذیرش کارخانه و مجوز تحویل مستقل.


## آخرین نامزد ثابت 231gv / 35jm
[پذیرش نهایی دامنه محدود کارخانه و ارتقا](A23_59_R146_TONE_FINAL_QA_FA.md). این نتیجه بر وضعیت نامزدهای قبلی مقدم است؛ REG003 کامل و مجوز انتشار هنوز برقرار نشده‌اند.


## اتصال شواهد تاریخی به 231gv / 35jm
[تطبیق دفترهای اصلی و بازبینی تصاویر](A23_59_AUTHORITY_VISUAL_CONTINUITY_FA.md). N19-08 و R142 در دامنه پذیرفته‌شده حفظ شده‌اند. تفکیک 42 رکورد، نه بک‌لاگ جدید. سورس و بسته‌ها ثابت؛ هیچ مجوز عملیاتی صادر نشده است.


## تداوم شواهد منوی مهمان بدون اجرای مجدد
[رسید قابل‌ارجاع](a23-59-guest-cart-evidence-continuity.json): هر ۳۶ تصویر آزمون قبلی بررسی و با هش رسید تطبیق یافت. ۱۱ فایل متفاوت نسبت به A23-56؛ هر دو رندر و JS/CSS اختصاصی مهمان ثابت و اختلاف CSS مشترک صرفاً الحاق قواعد سالن دسکتاپ از 821px است. پذیرش معیارهای محدود قبلی حفظ؛ نه تأیید جامع ظاهر. دو تصویر تاریخی Local 320 تراکم احتمالی مبلغ نوار پایین را نشان می‌دهند؛ خارج از سنجش N03/N25، بدون اثبات رگرسیون جدید و بدون ایجاد گیت تازه. سورس 231gv/35jm و چهار بسته ثابت؛ موانع اصلی REG003 هنوز کامل احراز نشده‌اند. برای رفع فقدان آرشیو قدیمی، تنها شواهد معادل با دامنه و هویت معتبر پذیرفته شود؛ نه برچسب‌گذاری مجدد آزمون‌های موفق.


## تصمیم جدید مالک: بررسی خود محصول، نه پرونده تاریخی
[تعیین تکلیف فعلی هفت مانده](A23_59_CURRENT_PRODUCT_FIRST_FA.md) بر دستور قبلی الزام تکمیل کامل REG003 مقدم است. تاریخچه بدون تغییر، تکمیل مستندات تاریخی گیت مستقل جاری نیست. حفاظت داده، بسته دقیق و مسیر معتبر تحویل همچنان الزامی‌اند. بدون ادعای PASS تاریخی یا مجوز عملیاتی.


## نقطه ادامه تحویل عملیاتی
[آخرین وضعیت تحویل و مرجع ادامه چت](A23_59_RESUME_DELIVERY_FA.md). سه بسته با رسید مستقل برای پیش‌بررسی آماده‌اند؛ Public Update به علت مسیر مالک QA-only هنوز خارج تحویل است. نصب میدانی مجاز اعلام نشده؛ هیچ تغییر محصول.
