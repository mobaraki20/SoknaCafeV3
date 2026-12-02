# سکنا — مرحله تجمعی Field UX: Local 231hb / Public 35jo
وضعیت: QA_NOT_INSTALL. هیچ تغییر روی main، میزبان یا نسخه نصب‌شده.
مبنا Local SHA256 25bfd1ba2bb00bdbf0ebbdb3f6c9690ef8d2e368c1f778be779bb5f7c6a854cf؛ Public Clean SHA256 a0b0ae16c4a79b71d5e05b3f597e4415ea15843276a7fce7e987d38679dad513.
دلتا تولیدشده در Workspace: SOKNA-231HB-35JO-FIELD-UX-QA-NOT-INSTALL.zip، SHA256 ff9430747c8857a6035194e38623e180b307ee3d68cc526260564803810e167d؛ manifest SHA256 0aa2c631746df9cb18afb0ffe4f4721e9f7557d0619778cbefd0fd5653888986. این commit صرفاً سند است؛ محتوای دلتا در فایل QA است و نباید ادعای ثبت کد محصول یا اجرای CI شود.
## کار انجام‌شده
- ۱۳ فایل Local، ۹ فایل Public. بدون migration، تغییر Agent، دامنه چاپ، منطق مالی/سفارش، تنظیمات هاست یا نسخه محصول.
- پیشنهاد ویژه: حذف قاعده ناسازگار ارتفاع مستقل Public، هندسه مشترک پیش‌فرض، حذف عنوان فرعی تکراری، حفظ عنوان اختصاصی. آزمون هندسه ۵ عرض × دو محیط و ۱۶ assertion renderer با runtime مصنوعی PASS.
- MOVE-02 و UI به‌روزرسانی: جداسازی کش بر مبنای آدرس کامل/شناسه نصب/کلید فعلی؛ عدم پذیرش cache بدون binding؛ تفکیک مشاهده نسخه فعال از اثبات مجاز بودن ارتقا. نصب اول تنها با stage سرور و تطبیق دقیق نسخه/هش و نبود وضعیت بازیابی. کنترل سمت سرور unchanged. ۲۶ assertion identity و ۱۳ assertion cache PASS.
- MOVE-01: نام بخش ناقص و کد پیگیری؛ علت اولین توقف اثبات نشده؛ باز. MOVE-03: readback زنده بعد انتقال؛ MOVE-04: تفکیک رنگ؛ MOVE-05: انتهای صفحه جمع‌شونده و بازشدن هنگام pending. آزمون انتقال واقعی هنوز اجرا نشده.
- ممیزی قبلی پنل Local در 654842a19d6b358540b35096e1e9f3154ebe8f9d: hidden/disabled اولیه، پیام انسانی، single-flight read، عدم خواندن زودهنگام، عدم POST مجدد، نمایش مشروط بررسی وضعیت، حفظ گیت سلامت نسخه فعال، پیام موفقیت بعد reload. ۹ کنترل HTML اولیه و ۸ assertion progress با I/O مصنوعی PASS.
- ۱۸ بررسی syntax PHP/JS PASS. طبق ۲۷ مسیر shared manifest، ۱۶→۲۱ فایل برابر. ۶ اختلاف باقیمانده: product-ui.css، product-shell.js، user-ui-preferences.js، sellable-picker.js، reports-workspace.js و reports-workspace.php؛ کپی سراسری ممنوع. تست همه صفحات/نقش‌ها و بازتولید manifest در انتشار باقی است.
## قید حیاتی Public
Public support 35jo، ۱۳/۱۳ migration، ۲۵۵ managed files، tree SHA256 0f58cb81c8965b27da9e10e8fe04fa24261d28f8079ee6beda758d569a96912c. ۲۵۳ فایل مطابق Clean، php.ini و .user.ini در نصب واقعی تولید شده‌اند و در Clean نیستند. حفظ فایل‌های تنظیمات؛ مبنای ارتقای واقعی باید field exact باشد. بسته UPDATE مجزا در فایل‌های بازیابی‌شده یافت نشد؛ Clean دقیق مبنا بود.
## موارد باز
اولین توقف sync بدون trace علت قطعی ندارد؛ ۶ مسیر parity با تفکیک قابلیت‌های میزبان؛ آزمون authenticated browser دو محیط و native PHP/MariaDB و Windows، first update و rollback Public، و انتقال مجدد در محیط ایزوله. Workspace فاقد PDO MySQL/ZipArchive/mbstring بود. گیت انتشار NOT PASSED؛ فایل دلتا صرفاً برای ادامه توسعه. هیچ نصب دستی روی Public انجام نشود. چاپ فیزیکی همچنان تعلیق، مستندات قبلی محفوظ.
