# طرح پیشنهادی زیرساخت دائمی توسعه و QA سکنا — 2026-12-03
Status: PROPOSED / NOT IMPLEMENTED. No installation or production authorization.
## هدف
حذف وابستگی به محیط موقت چت، Workflow اختصاصی هر نسخه و artifact منقضی‌شونده. حفظ کارخانه و آزمون‌های موجود، نه بازنویسی محصول.
## معماری
1. GitHub منبع نسخه‌دار سورس، اسکریپت‌های آزمون و دستور ساخت. Library نسخه پشتیبان مستقل و هش‌دار. نسخه‌های عملیاتی و داده‌ها جدا.
2. محیط آزمون قابل بازتولید Linux با PHP 8.3 و ZipArchive/PDO MySQL/mbstring/curl و MariaDB سازگار با نسخه‌های عملیاتی، Apache/TLS، مرورگر Chromium؛ محیط Windows مستقل برای Maintenance و Local. نسخه و digest وابستگی‌ها ثبت و ارتقا با بررسی انجام شود. داده‌ها و credentials صرفاً آزمایشگاهی.
3. یک Workflow عمومی Native در کارخانه، با ورودی‌های صریح و اعتبارسنجی‌شده (commit دقیق، نوع مؤلفه، شناسه و هش آرشیو، catalog مبدأهای مجاز، نوع آزمون از فهرست ثابت). کد آزمون نسخه‌دار، بازبینی‌شده و بدون دستور دلخواه از ورودی. هیچ دسترسی به production، secrets عملیاتی یا deploy. گزارش و candidate bytes همان run، SHA256 و منشأ ثبت شود.
4. امکان شروع رسمی از GitHub Actions و محیط توسعه مجاز مانند Codex Cloud با تنظیمات قابل استفاده مجدد؛ هیچ تضمین رفع محدودیت ابزار ChatGPT وجود ندارد و کنترل‌های دسترسی نباید تضعیف شوند. در صورت لزوم کاربر فقط اتصال/تأیید اولیه محیط را انجام می‌دهد؛ نه اجرای دستی هر نسخه. اول GitHub-hosted، خرید VPS فعلاً لازم نیست. runner مستقل فقط در صورت نیاز اثبات‌شده، جدا از production و کوتاه‌عمر.
5. gate قطعی: نصب از مبدأ دقیق، بارگذاری و authorization واقعی Local/Emergency، interruption/retry/rollback، DB backup/restore مستقل و health/readback، نصب successor از همان رابط، حفظ data و host ini و مالک محافظت‌شده؛ Windows native برای بسته Local، ماتریس مبدأهای تأییدشده، یک ZIP ثابت Public هر دو مسیر و یک ZIP Local همه مبدأهای واجد شرایط. شبیه‌سازی جایگزین native نیست.
6. نگهداری سورس کامل و مبناهای دقیق و build manifest و رسید در ذخیره پایدار با کنترل readback و نسخه پشتیبان؛ artifact موقت تنها مرجع نباشد. هیچ انتشار بر اساس version label یا PASS قدیمی.
## اولویت اجرا
A) تأیید یک محیط توسعه متصل و اجرای native smoke test بدون محصول؛ ثبت PHP extensions، DB و Windows runtime و قابلیت آغاز/دریافت نتیجه از مسیر رسمی.
B) پیاده‌سازی و بازبینی Workflow عمومی با قرارداد ثابت و ورودی محدود؛ آزمون منفی، کنترل scope و جلوگیری از deploy. عدم دسترسی به مجوز مناسب = BLOCKED، نه دور زدن.
C) نخستین مصرف: آرشیو SOKNA-NATIVE-QA-CONTINUATION-20261203-NOT-INSTALL.zip در Library، نسخه‌های 231hd/35jt/35ju QA و مبنای فعلی 231hb/35jo؛ verify pins، native first Local update + Emergency successor، rollback/resume؛ حفظ تمام اصلاحات قبلی.
D) ادغام گیت عمومی در factory پس از پذیرش، مستندات کوتاه برای تمام پروژه‌ها؛ بررسی بازیابی محیط و تکرار آزمون از setup مستقل.
## مرز فعلی
GitHub connector خواندن و برخی rerunها را پشتیبانی می‌کند، dispatch با ورودی جدید در ابزار فعلی موجود نیست؛ ثبت Workflow خاص قبلی رد شده است. این طرح جایگزین اثبات اجرا نیست؛ در این مرحله هیچ Workflow جدیدی اجرا نشده، هیچ سرور خریداری نشده و هیچ فایل عملیاتی تغییر نکرده است.