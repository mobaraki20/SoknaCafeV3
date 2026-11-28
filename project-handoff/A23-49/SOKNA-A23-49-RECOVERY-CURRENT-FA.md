# سکنا — A23-49 | نمایش مانده حساب میز به ریال
تاریخ: ۲۸ نوامبر ۲۰۲۶؛ ادامه A23-48.

## دستور جدید مالک
با فعال بودن تیک ریال، تنها مبلغ نهایی ردیف قابل پرداخت پایین حساب میز، قبل از پنجره تسویه، به ریال و بدون توضیح/واحد دوم نمایش داده شود. تنظیم خاموش = تومان. سایر مبالغ، ثبت مالی، تسویه، تخفیف، مالیات، چاپ، SQL و موتور بروزرسانی بدون تغییر. دامنه Local و Public. در نبود مانع ضروری انتشار؛ موانع باقی‌مانده A23-48 پابرجا هستند.

## انجام‌شده
- علت مستقیم: هر دو مسیر فعال staff-app/hall-workspace.js در renderAccount از finalMoney (قالب تومان) استفاده می‌کردند، با وجود دریافت authoritative final_amount_rial در snapshot. فقط ردیف is-payable به payableMoney متصل شد و formatter موجود SoknaFinalAmountCurrency.format با همان root.dataset.finalAmountRial به کار رفت. عدم دسترسی formatter در وضعیت ریال = خط تیره، نه مبلغ اشتباه. finalMoney برای عملیات دیگر تغییر نکرد. financeSummary همان مانده قابل پرداخت و در نبود financeAccount همان جمع سفارش‌های تأییدشده با عنوان اصلی را حفظ می‌کند؛ جمع تأییدشده جایگزین مانده تأییدشده نیست.
- دو فایل سورس تغییر کرد: local/public/assets/staff-app/hall-workspace.js و public/assets/staff-app/hall-workspace.js. مسیر Local در public/operator/index.php و Public در RemoteStaffPageRenderer احراز شد. هر دو node --check موفق.
- ۱۲ گروه آزمون DOM در Chromium واقعی با تابع financeSummary و قالب summary استخراج‌شده از فایل‌های دقیق Clean جدید و formatter واقعی، داده نمونه: مبلغ معمول، تخفیف/مالیات و پرداخت قبلی، صفر، نبود حساب مالی، عدد بزرگ، نبود formatter؛ روشن/خاموش/روشن معکوس بدون تغییر مبلغ canonical یا سایر ردیف‌ها. تست کامل برنامه با لاگین/دیتابیس/فعال‌سازی میزبان انجام نشده. دو PNG نمونه ردیف مالی موجود است (تصویر کل برنامه نیست).
- بررسی تطبیق با A23-29: مجموعه فایل‌های Clean ثابت (627 Local، 259 Public)، تنها JS فعال و metadata نسخه/هویت/منشأ و در Public نشان نسخه owner تغییر؛ تمام SQLهای 93/13 و شش protected pin و سازگاری مبدأ ثابت. سورس 886 فایل؛ فقط دو فایل محصول و دو فایل metadata آرشیو تفاوت دارند. هیچ تغییر روی کافه، خانه، هاست، main، موتور و canonical Emergency انجام نشد.

## خروجی‌های دقیق محفوظ، فقط QA
- سورس تجمیعی `SOKNA-A23-49-CUMULATIVE-SOURCE-QA-ONLY.zip` SHA256 `51a3251d8bdc715f1806e36da7cf6ccc1c66a82f40d14dd29f07c1a25a122b2b`؛ parent A23-23 با SHA256 `a632310a446fb1036c72896a6f9816a250be35a378771cf2070b84378abc6810`.
- patch `A23-49-HALL-PAYABLE-RIAL.patch` SHA256 `8518a72072acf6bf754b86aaa6e57bb574331ce4208456a23416b7d6bec833ab`.
- آرشیو بسته‌ها و شواهد `SOKNA-A23-49-FACTORY-CANDIDATES-QA-NOT-INSTALL.zip` SHA256 `de9da29dd59a9af3d9c0acc9c0914830668aeaa15dc8bc52cf36a6f6230f69b6`؛ CRC سالم، recipe و رسید factory/browser همراه.
- `LOCAL-231GN-CLEAN-WEB-QA-NOT-INSTALL.zip` SHA256 `a41295cff4d9d65a80447dd3dff0a59c140cf468c99af694264e4d66efa55055`، 9500313 بایت.
- `LOCAL-231GN-UPDATE-QA-NOT-INSTALL.zip` SHA256 `3858583ff2502a420acfd77e530564081df0aac109184d1023074a187fb38ceb`، 9449066 بایت.
- `PUBLIC-35JE-CLEAN-QA-NOT-INSTALL.zip` SHA256 `bddbc91a55a9f18f84279d2ca87fe557d27cbf2abc6dacf23c074f162ecefa1f`، 1439922 بایت.
- `PUBLIC-35JE-PROTECTED-OWNER-QA-NOT-INSTALL.zip` SHA256 `81b219c331530a839ef39ff9aa5c7bc83083bb55ee44cabc029af03fdfbcfb7a`، 4020 بایت.
- `PUBLIC-35JE-UPDATE-QA-NOT-INSTALL.zip` SHA256 `6238037c3800d2e663793624589349c7fd49d6f5ff37d790e3159d5328e274c0`، 1431897 بایت.

## حکم انتشار و نقطه ادامه
نامزدهای جدید 231gn و 35je جایگزین سورس کاندید قبلی برای بررسی بعدی هستند؛ مجوزهای exact A23-40/A23-43/A23-47 به بایت‌های جدید منتقل نمی‌شوند. از آزمون‌های غیرمرتبط قبلی دوباره استفاده شود، ولی گیت لازم برای بایت‌های تغییرکرده، بسته دقیق و owner/readback pin نسخه جدید هنوز انجام نشده؛ ابزارهای مستقل A23-41/42 به نسخه و هش قبلی مقیدند و نباید با کاندید جدید به عنوان ابزار پذیرفته‌شده اجرا شوند. بسته قبلی A23-43 بدون تغییر محفوظ؛ تحویل قبلی 231gl/35jc هنوز آخرین تحویل کنترل‌شده ثبت‌شده است نه نسخه مشاهده‌شده میدان. برای نصب موجود، One Support تازه Local و Public، native preflight/backup و احراز میزبان لازم؛ Windows Services 1.1.28 و Recovery نصب تازه و NTFS Public مستقل باقی‌اند. انتشار QA به عنوان عملیاتی ممنوع؛ هیچ انتشار GitHub جدید یا نصب زنده در این نوبت انجام نشد. `combined_delivery_authorized=false`, `production_authorized=false`. ادامه هدفمند: بررسی دقیق ردیف مبلغ در UI کامل و گیت‌های لازم فایل‌های جدید، نه تکرار تمام آزمون‌های قدیمی.