# ممیزی تأخیر Print Agent 6.2.11 — QA غیرقابل نصب
مبنای سورس: cc51f679546195a467da8ecc78f2ffc74ed14564. گزارش‌های ۲ دسامبر Agent 6.2.11 را فعال نشان می‌دهند؛ تطابق بایتی با فایل اجرایی نصب‌شده هنوز اثبات نشده است.
## یافته‌های سورس
- PrintAgentService.cs: 184–211: پس از Claim موفق، Accept و Process در همان چرخه اجرا می‌شوند. مکث Poll پیش‌فرض idle=4000ms و active=1000ms مربوط به چرخه‌هاست؛ تنظیم واقعی نصب فعلی تأیید نشده است.
- PrintAgentService.cs: 917–1022: آماده بودن مقصد، ترتیب Job، Start API، ثبت durable و Worker مجزا برای هر Job. مهلت Worker 25s و بودجه Report 5s مکث ثابت نیستند.
- Worker/Program.cs: 95–120: انتظار start signal با گام 50ms؛ پس از دریافت سیگنال، SubmitAsync.
- Worker/ReceiptRenderer.cs: 15–36: بوم موقت 16000 تا 48000 پیکسل ارتفاع؛ فونت‌ها در هر فرایند تازه load می‌شوند. در عرض 72.1mm و DPI فرضی 203، staging حدود 26.4MiB داده 24bit دارد. این حجم فرض محاسباتی است و زمان واقعی آن اندازه‌گیری نشده.
- Worker/WinspoolAdapter.cs: 10–55 و 62–117: CreateDC، Render، fence پایدار، StartDoc، StartPage/تبدیل تصویر به 1bit/SetDIBitsToDevice/EndPage و EndDoc. تبدیل به ازای هر copy تکرار می‌شود. هیچ Sleep پنج‌ثانیه‌ای در این مسیر نیست. تماس‌های GDI و driver می‌توانند بلوکه شوند؛ زمان آن‌ها در support فعلی وجود ندارد.
- PrintAgentService.cs: 320–345، 393–409، 1149–1150 و SingleFlightWork.cs: رقابت dispatch و completion pulse قبلاً با patch_agent_report_timing.py هدف‌گیری شده است. این اصلاح به تأخیر گزارش مربوط است، نه اثبات افزایش سرعت خروج کاغذ.
## وصله تجمعی
patch_agent_phase_timing.py سه blob اصلی را pin و کنترل می‌کند، ابتدا وصله قبلی report را اجرا می‌کند و سپس 16 جایگزینی دقیق روی Models.cs، WinspoolAdapter.cs و PrintAgentService.cs اعمال می‌کند. WorkerResult فقط فیلد nullable محلی PhaseTiming دارد؛ پروتکل server report تغییر نمی‌کند. مسیر موفق واقعی، زمان‌های start، prepare، worker، device، render، fence، startdoc، pages، enddoc، adapter_total و outcome را با Stopwatch و شناسه Job/Attempt در log محلی ثبت می‌کند. بازه‌ها تو در تو هستند و نباید جمع زده شوند. اطلاعات محتوا، نام مشتری، token و payload به log افزوده نمی‌شود. نتیجه ناموفق/مبهم و قواعد retry دست نخورده‌اند. این وصله هیچ چاپی ایجاد نمی‌کند و قالب، DPI و Poll را تغییر نمی‌دهد.
## اعتبارسنجی
16 anchor در سورس بازیابی‌شده کنترل شد؛ این نتیجه static است. Windows workflow برای compile واقعی Service/Worker و roundtrip مدل محلی ثبت شد؛ هیچ PASS اجرای CI یا چاپ واقعی هنوز تأیید نشده. SQL QA R2 و آزمون native تنظیمات شخصی نیز هنوز نتیجه تأییدشده ندارند.
## گیت بعدی
نتیجه Windows CI، مرور trace واقعی و مقایسه زوجی آماده‌سازی/تسویه در صف Cash با زمان کلیک تا کاغذ؛ سپس اصلاح فقط گلوگاه اثبات‌شده. اگر render غالب بود، اندازه staging و بارگذاری font با آزمون برابری raster و حد بلندترین فیش بررسی شوند؛ اگر driver غالب بود، مسیر GDI و spooler بررسی شود؛ اگر report غالب بود، اصلاح قبلی report با اندازه‌گیری جداگانه بررسی شود. Wake و کاهش Poll فعلاً باز و بدون تغییر. نسخه 231ha و سرویس عملیاتی دست نخورده. بدون merge یا انتشار.
