# A23-55 — نتیجه intake انتشار کنترل‌شده (QA، ۱ دسامبر ۲۰۲۶)

این سند مرحله پذیرش ورودی است، نه مجوز تولید بسته قابل نصب یا پذیرش میزبان. آرشیو واقعی Library با SHA256 `5433eb848b9a0aff14088b5a5c6a8f0a5a5ec1f62f1f46d6298e973c8079f4e6` بازیابی و به صورت فقط‌خواندنی بررسی شد. سورس A23-55: `d516163f3092f8f2cca25befbf8a4e83f55eebc0def862a05311ada0bf92f5b5`. مرجع تاریخی A23-49 و تصمیم HOLD A23-46 و رسید 35jb از Drive خوانده شدند. Workspace با مسیر دقیق ثبت‌شده در active-source.json روی main در این بررسی پیدا نشد؛ این سند جانشین تصویب مرجع سورس نیست.

| مؤلفه | ورودی دقیق | SHA256 |
| --- | --- | --- |
| Local Clean | 231gq | 6568e1d672283c177e90da3f6a4e8bd7dd55c3caeeea2117320feb45d0c18742 |
| Local Update | 231gq | 0841e47cb33be3d9a6b25d3127b38af8dea15476287032148e7eeb4acf094bd2 |
| Public Clean | 35jg | 913ead142eab481061cff7f12c7544612ed86d0c5986ff98068a38d676c77970 |
| Public Update | 35jg | 6e5be3523f65f1071fc52be730589e1b2620145016b03f3426ce085a552d1097 |

## نتیجه کنترل فقط‌خواندنی
- هر چهار ZIP با هش‌های ثابت و قرارداد و تصمیم کارخانه (Local 46483225423؛ Public 46510483642) منطبق‌اند. Local Update دقیقاً همان Clean را درون خود دارد. Public Update تمام 253 فایل managed را از همان Clean دارد؛ شش فایل مستقل Emergency خارج از payload هستند.
- 627 فایل Local و 259 فایل Public با سورس A23-55 برابرند به استثنای چهار مسیر metadata هر مؤلفه: VERSION.txt، resources/build-provenance.json، resources/release-identity-v1.json؛ برای Local resources/local-managed-files-v1.json و برای Public src/Update/emergency-owner-v1.json. SQL: 93/13، بدون اختلاف بایت. مبناهای Local: 231fw/231gk/231gl؛ Public: 35ip/35iy/35jb/35jc. پذیرش فیزیکی هیچ‌کدام از این مبناها از این کنترل نتیجه نمی‌شود.
- Local: for_install=false، production_pass=false، signature=null، QUARANTINED_RELEASE_CANDIDATE. حداقل Supervisor و Engine هر دو 0.3.22. Public: installation_authorized=false، production_host_qualified=false. هر دو identity در قرنطینه‌اند.
- آزمون جدید ابزار intake در محیط بررسی: آرشیو دقیق PASS؛ حفظ همه پرچم‌های false PASS؛ آرشیو ناقص، یک بایت تغییر، بایت اضافه، مسیر مطلق و traversal همگی رد شدند. این آزمون، آزمون نصب یا پذیرش مجدد محصول نیست.

## مسیر تولید نهایی
1. ثبت مرجع انتشار A23-55 و شواهد تصویب رسمی به همان SHA، بدون حدس از main یا جایگزینی خودکار active-source. مرجع Local A23-52 با projection اثبات‌شده در A23-55 حفظ شود.
2. در کارخانه اصلی Local، قرارداد کنترل‌شده واقعی را مطابق قواعد Maintenance انتخاب کن. نام یا پرچم QA را دستی عوض نکن؛ وضعیت/امضا/sequence/expiry باید طبق قرارداد رسمی و با کلید مجاز، در صورت لزوم، تولید شوند. پذیرش outer دقیق جدید و سازگاری Maintenance لازم است؛ تست‌های محصول بی‌تغییر را فقط در حدود اثر metadata مجدداً اجرا کن.
3. در کارخانه Public، الگوی build_public52.py از کامیت cecad3d92ab25daaa7ae609a6e32f6470bc9c3d4 مرجع روش است نه مجوز. metadata نسخه و owner جدید باید با هم تولید و manifest/managed tree از همان بایت‌ها محاسبه شوند؛ فقط چهار مسیر metadata مجاز به تغییرند، شش protected pin و 13 migration ثابت. هیچ owner file وارد routine payload نشود. پس از ساخت، receipt مستقل برای همان SHA جدید، مسیرهای update و clean و انتقال owner مقید به نسخه جدید لازم است. نسخه و شناسه نهایی هنوز تصویب نشده‌اند.
4. مجوز controlled operator delivery جدا از production_host_accepted و automatic_deployment_authorized است. Preflight واقعی، نسخه باینری Maintenance، quiet writers، مالک مستقل Public، بکاپ و Restore مستقل و readback باید در مرحله مناسب احراز شوند. هیچ ابزار مستقل تازه از کاربر برای آماده‌سازی سورس لازم نیست.
5. گیت تاریخی R268 با HOLD تاریخی exact originals باقی است؛ برای سبز کردن مصنوعی workflow دستکاری نشود. نصب تازه Windows و NTFS Public جدا و حل‌نشده‌اند. سوابق legacy سفارش نامشخص با force-clear آزاد نشوند.

حکم: EXACT_QA_INPUT_PASS_RELEASE_BLOCKED. source_approved=false; operator_package_created=false; controlled_operator_delivery_authorized=false; production_authorized=false; automatic_deployment_authorized=false. هیچ بسته نصب، بازسازی، merge main یا تغییر عملیاتی انجام نشد.
