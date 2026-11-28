# نقطه ادامه معتبر — A23-43 (۲۸ نوامبر ۲۰۲۶)

# سکنا — نقطه ادامه A23-43 | ۲۸ نوامبر ۲۰۲۶

## A23-42 — پذیرش آزمایشگاهی ابزار اجرای مستقل مالک
- ابزار `qa/a23-42/public-owner-apply.php` commit `346d1c950ab89064c0d15859e93eda9a2e0e09e0`، workflow `.github/workflows/sokna-a23-42-owner-executor.yml` commit `0b79b5752ad98eb797c346f96f91e8a6f9b168fb`، run `46165348900`، job `141041545590` SUCCESS. شاهد اصل artifact 15271143419، SHA `15503de8b91469390ca6b3cecd4e032a253db0179a4c14c16e55410929212269`، ابزار استخراج‌شده SHA `f899073a3444eaeaf960cf478e8339d52167996d1461ce6451a632f8140a546d`.
- روی همان webroot واقعی Apache و MariaDB مستقل، 35jc→35jd مسیر Routine: سه رد قبل از mutation (`OPERATOR_ATTESTATION_REQUIRED`, `STATE_ATTESTATION_MISMATCH`, `RESTORE_MUST_BE_INDEPENDENT`)، تطبیق exact restore DB با active، قفل exclusive موجود، 259 فایل و شش pin، فقط تعویض atomic فایل مجاز، replay بدون mutation دوم، state/config/install lock ثابت، Commit رسمی 13 migration و terminal readback. Apache واقعی 200→403→200 و owner smoke موفق؛ هیچ تغییری روی هاست واقعی یا engine.
- این ابزار فقط در محیط آزمایشگاهی 35jc/Routine/Linux پذیرفته شد؛ ماتریس 8/8 قبلی روی cold owner route است، نه ادعای اجرای این ابزار روی هر هشت ترکیب. در اجرای A23-42 تأیید full-file backup صرفاً attestation آزمایشگاهی بود؛ full backup و توقف/drain واقعی worker/cron/relay مستقلاً توسط ابزار تأیید نمی‌شوند. مقایسه DB در تراکنش read-only است و تضمین عدم نویسنده بیرونی نیست. شرط مالک، metadata/ACL/xattr و مسیر canonical؛ حداکثر 250000 ردیف برای هر جدول در verifier؛ عدم تأیید directory fsync/power-loss. بدون دور زدن مجوزهای OS، بدون web endpoint، بدون خودکارسازی reopen. خروجی production/reopen=false.

## A23-43 — گیت تجمیعی تطبیق شواهد
- ابزار `A23-43-PUBLIC-FACTORY-GATE.py`، 89/89 کنترل PASS، `PASS_EXACT_PUBLIC_LAB_FACTORY_EVIDENCE_GATE`؛ شامل 6 کنترل منفی mutation receipt؛ نه 89 آزمون جدید نرم‌افزاری. SHA/CRC اصل evidence، تمام 8 receipt مسیر Public، دو layout Clean، owner executor/replay/terminal و هویت تراکنش، all six pins، رد claim اشتباه reopen، و Local final factory receipt تطبیق. هیچ اجرای مجدد Local یا ماتریس Public.
- آرشیو تجمیعی **صرفاً نگهداری، نه نصب** `SOKNA-A23-43-CONSOLIDATED-FACTORY-ARCHIVE-NOT-INSTALL.zip` SHA `951306922f832c8d66cbd9258bdbde1f8c1f1d35cf7c928ae6b458f39221b147`؛ CRC و تطبیق بایت تمام entryها PASS. چهار بسته اصلی + owner archive مستقل + دو ابزار + رسید و NO-INSTALL marker. همه بایت‌های داخلی اصلی ثابت، نام/پرچم QA حفظ شده، هیچ انتشار یا تحویل مجاز نیست.

| عضو | SHA256 |
|---|---|
| packages/PUBLIC-35JD-UPDATE-QA-NOT-INSTALL.zip | `0ff7eb3c2f261f1fbc8ab7f7466d6a509ee4412ba9b99195fc81f15d743d83bc` |
| packages/PUBLIC-35JD-CLEAN-QA-NOT-INSTALL.zip | `70057da26f95809a913aceda6d7ab51fb75b8c3b948de46a9018cffcd15780af` |
| packages/PUBLIC-35JD-PROTECTED-OWNER-QA-NOT-INSTALL.zip | `d43ec039b807d281b1e94d2b2205c35ba848e2b4596e8a15f16666e670e4c2e3` |
| packages/LOCAL-231GM-CLEAN-WEB-QA-NOT-INSTALL.zip | `b136b53e1e99d3dde0cbcc6139008b831bea73bdc2e51dd32e027a091c03c81c` |
| owner-tools/public-owner-readback.php | `f57501d934b672d0487dffb92d3022fc1bf0380c3b145e9dbc1237058ec2d5ea` |
| owner-tools/public-owner-apply.php | `f899073a3444eaeaf960cf478e8339d52167996d1461ce6451a632f8140a546d` |
| packages/SOKNA-LOCAL-231GM-CONTROLLED-UPDATE.zip | `db88cc47b02b2cfdac240738f175735cbb44e9c1fb3b826aca8f0228a73c088c` |

## وضعیت و تصمیم
- Local Universal final factory accepted A23-40؛ Local Clean Web Windows/Linux accepted (runtime prerequisites محدود). Public managed update 8/8 و Clean دو layout پذیرفته آزمایشگاهی؛ evidence factory A23-43 پذیرفته، نه formal product release یا host acceptance.
- موانع صریح: احراز مدیر هاست/SSH/CLI یا مسیر معتبر پنل، توقف و drain همه writerها، پشتیبان واقعی مستقل DB و فایل و restore، تطبیق origin و metadata/ACL و authority sync قبل reopen؛ ابزار اجرایی A23-42 در همین دامنه آزمایشگاهی و readback A23-41، بررسی امنیت Public NTFS مسدود A23-25 (دور زده نشود)، official Windows Services 1.1.26 lifecycle هنوز پذیرفته نشده؛ formal historical restore و میدان DNS/TLS/OPcache/QR/PWA جدا. R268 workflow جانبی run 46165347779 FAILURE مستقل؛ حل نشده. هیچ scope restriction محصول بدون اختیار اعمال نشد.
- **قدم بعدی:** بررسی مانع نصاب رسمی Windows و مسیر واقعی احراز میزبان بدون تغییر engine؛ برای Windows ACL از محدودیت ابزار عبور نکن. هیچ آزمون موفق را دوباره اجرا نکن مگر بایت/دامنه عوض شود؛ هیچ بسته QA را فقط با تغییر نام یا receipt تبدیل به نسخه عملیاتی نکن.
- source A23-23 `a632310a446fb1036c72896a6f9816a250be35a378771cf2070b84378abc6810`، frozen A23-29 `53883ee4d5449be10ff4b171b1ccea7a15f5b382c71ded28b35fa2c8beadc032` ثابت؛ main/engine/canonical Emergency/host/device/budget settings بدون تغییر. هزینه واقعی از صورتحساب مستقلاً احراز نشده. 231gl/35jc تحویل قبلی ثابت. `combined_delivery_authorized=false`, `production_authorized=false`.

مرجع: https://github.com/mobaraki20/SoknaCafeV3/actions/runs/46165348900 ؛ Library `/Cafe/SOKNA-Workspace/QA-CURRENT/` ؛ Drive https://drive.google.com/drive/folders/1dPh1oXTtlvQdWkWAvOO4ZD00L5ndenma

---

# نقطه ادامه معتبر — A23-30 (۲۸ نوامبر ۲۰۲۶)

- مرجع کامل `SOKNA-A23-30-RECOVERY-CURRENT-FA.md`. مالک مجوز صریح اصلاح فقط `src/Emergency/PublicTakeoverService.php` را داد؛ old SHA `100b9cd37384eea6828ed64ddfba9dac968e5912d6b62dafec2a66c55849e986` → new `948ac3beb554f5309950164eca5390342ad21681f9aa68631d7b31f0debcab45`؛ پنج protected دیگر و engine ثابت. سورس A23-23 ثابت؛ هیچ تغییر main/canonical/host.
- A23-29 run 46159414575 SUCCESS، پنج ZIP مستقل byte-exact؛ artifact 15269320948 outer SHA `53883ee4d5449be10ff4b171b1ccea7a15f5b382c71ded28b35fa2c8beadc032`. `SOKNA-A23-29-FROZEN-PACKAGES-QA-NOT-INSTALL.zip` و builder/owner contract در هر دو محل. چهار بسته 231gm/35jd و جزء مستقل، flags قرنطینه false. شماره‌ها آزمایشی‌اند، 231gl/35jc معتبر قبلی ثابت.
- A23-30 run 46159659125 SUCCESS 4/4 jobs، actual 35jc→35jd Routine/Emergency با backup/restore 27 جدول و 13 migrations، 259 فایل exact Clean، دو guard منفی protected reject، cold owner یک فایل و پنج ثابت، authority fence smoke PASS. Public Clean root و /public/menu روی Apache/PHP/DB و signed publish PASS، Local Clean Web setup PASS (نه Windows full). چهار شاهد ZIP و هش در گزارش. پیش‌اجرای 46159625202 به علت job context FAIL؛ فقط workflow اصلاح شد. R268 attribution مستقل FAIL باقی است.
- ادامه: Local Universal native exact از مسیر استاندارد و بدون دور زدن flags/engine، بقیه originها، رسمی‌سازی owner transition و fault/recovery (cold disposable فعلی ابزار عملیاتی نیست)، exact Windows installer/ACL، historical restore رسمی، field/آموزش و factory final. مجوز همین فایل دوباره درخواست نشود؛ هیچ انتشار/نصب واقعی مجاز نیست. PASSهای قبلی بدون ضرورت تکرار نشوند.

---

# نقطه ادامه معتبر — A23-28 (۲۸ نوامبر ۲۰۲۶)

- A23-28 run 46158645644 SUCCESS، 23 کنترل مرحله‌ای MariaDB واقعی، 231gb format 2 / 90 migration → restore هم‌ساختار در QA → 0091/0092/0093 رسمی → 93 migration. 104 جدول/1312 ردیف/121 رسانه؛ ده جدول منتخب و همه media exact، مقصد مستقل fenced؛ direct restore روی seeded 93 رد. مسیر QA با جابه‌جایی موقت سه migration در کپی آزمایشگاهی و proof اصلی BrowserSetup، نه operator-ready. اثر جزئی 0091 و داده غیرخالی دو جدول منتخب هنوز جداگانه احراز نشده. شاهد ZIP اصل `SOKNA-A23-28-STAGED-HISTORICAL-EVIDENCE.zip` SHA `861f81d9d9fe4ad200f709489e54fa199c4843a725fd2360da632366fc0d7f2c`. مرجع `SOKNA-A23-28-RECOVERY-CURRENT-FA.md`.
- نصاب و ACL Windows باز، R268 producer artifact API empty و attribution باز، protected 5/6 و تصمیم رسمی مالک لازم؛ هیچ تغییر محصول/engine/canonical/main. A23-23 آخرین سورس QA (SHA در گزارش)، 231gl/35jc ثابت؛ factory و انتشار چهار بسته هنوز مجاز نیستند.

---

# نقطه ادامه ثبت‌شده — A23-27 (۲۸ نوامبر ۲۰۲۶)

- مرجع `SOKNA-A23-27-RECOVERY-CURRENT-FA.md`. A23-24 run 46157613804 FAILURE: exact Windows Services 1.1.26 SHA و PE version، bootstrap/core extraction/elevation PASS؛ wizard CI تکمیل نشد، lifecycle proof ندارد. A23-27 run 46158083666 FAILURE: همان EXE، core واقعی SHA e2fd5f45532a142e30a9f89d2f2cf112d5410339fdf6b304de3b5dae5dae1cbd، elevation PASS؛ اجرای silent کد 1، لاگ silent غایب، علت اثبات نشده. هیچ پذیرش رسمی Windows installer. A23-25 NTFS/ACL ابزار مسدود؛ دور زده نشد.
- A23-26 run 46158003938، actual MariaDB 11.4.14، 17 کنترل PASS: نسخه واقعی 231fw/83 مهاجرت/format1 در برابر 231gl QA/93/format2. legacy media ناقص و downgrade هر دو رد؛ همه 115/119 جدول، هش رسانه و هویت ثابت. فقط محافظت منفی سازگاری پذیرش شد؛ positive cross-schema باز. 231gk same-schema پیشتر A23-21 پذیرفته. اصل 231gb/90 format2 برای آزمون بعدی موجود؛ اجرای data migration 0091 ضروری در مسیر معتبر. سه ZIP شاهد اصلی با SHA/CRC در گزارش.
- سورس محصول ثابت A23-23، SHA a632310a446fb1036c72896a6f9816a250be35a378771cf2070b84378abc6810 و full patch SHA a6a27a4f1c497a4c883ab285dd1079e7b00e8c7ac5be602ff443ae10cdc9d4f4. QA-only NOT INSTALL؛ نسخه‌های 231gl/35jc ثابت. هیچ تغییر product/main/engine/canonical/real hosts/budget. ادامه: L02 exact installed lifecycle و L09 positive different-schema، Windows ACL/host، protected Emergency owner، R268 مستقل FAIL، factory/four packages و آموزش/field. PASSها تکرار نشوند.

---

# نقطه ادامه معتبر — A23-23 (۲۸ نوامبر ۲۰۲۶)

- مرجع `SOKNA-A23-23-RECOVERY-CURRENT-FA.md`. A23-22 run 46154517151 SUCCESS: 16 کنترل SCM واقعی Supervisor 0.3.26.0 (A21 exact clean web/Public fixture)، 8 کنترل تازه pending/revoke/expiry metadata/renew، همان ciphertext 20,033,364 bytes بدون duplicate، signed renewal و download/restore مستقل MariaDB 11.4.12 exact. Native service lifecycle در این دامنه پذیرفته، release_qualified=false و installer_tested=false. A23-15 server-side expiry قبلی و A23-22 metadata expiry جدا؛ نصب رسمی هنوز باز. Evidence `SOKNA-A23-22-SCM-VAULT-LIFECYCLE-EVIDENCE.zip`.
- A23-23 واقعی Apache/PHP/Linux: نقص lexical path protection، سه مسیر web-visible با storage safe غلط و HTTP 200 sentinel. دو فایل managed PublicMaintenanceStorage/PublicSetupService اصلاح؛ 17 سناریوی candidate PASS (health/preflight، path/alias/base/permission، واقعی OS ACL، upload/finalize/download دو مسیر مجاز و 403 cross-install و direct). هیچ DB در این گیت storage آزموده نشد؛ Windows ACL/reparse و host alias/AllowOverride/field جدا. Evidence `SOKNA-A23-23-VAULT-STORAGE-ACL-EVIDENCE-QA-ONLY.zip`؛ جزئیات هش در گزارش.
- سورس `SOKNA-A23-23-CUMULATIVE-SOURCE-QA-ONLY.zip` SHA `a632310a446fb1036c72896a6f9816a250be35a378771cf2070b84378abc6810`، 886 فایل/28 delta نسبت A21، 2 delta نسبت A23-18، full patch SHA `a6a27a4f1c497a4c883ab285dd1079e7b00e8c7ac5be602ff443ae10cdc9d4f4`، independent rebuild exact و lint/CRC PASS، protected 6/6 نسبت parent و 5/6 نسبت A21. QA-only NOT INSTALL و factory_accepted=false. main/engine/canonical Emergency/real hosts/real devices/budget settings untouched. 231gl/35jc ثابت.
- ادامه: L02 exact official installer و prerequisites، historical schema matrix و مسیر عملیاتی recovery، Windows ACL/host fault و field DNS/TLS/QR/PWA، protected owner، factory و چهار بسته و آموزش. A23-10/15/18/19/20/21/22/23 PASSهای قبلی بی‌دلیل تکرار نشوند. R268 attribution مستقل FAIL ثبت شد. بدون انتشار جدید یا اجازه نصب.

---

# نقطه ادامه معتبر — A23-21 (۲۸ نوامبر ۲۰۲۶)

- مرجع `SOKNA-A23-21-RECOVERY-CURRENT-FA.md` و قرارداد `SOKNA-A23-21-OFFLINE-RECOVERY-CONTRACT-FA.md`. A23-19 run 46153513630: 13/13 service sync/guest ACK exact PASS، 4 browser checks PASS، سپس Manifest timeout و run FAIL. A23-20 run 46153719588 SUCCESS: 15/15 Chromium و 4 fixture، guest/staff QR launcher و manifest واقعی، بدون تغییر محصول. A23-21 run 46153925992 SUCCESS: actual 231gk backup → A23-18 independent fresh CLI restore؛ 104 جدول/1319 رکورد/121 رسانه؛ 10 مجموعه تجاری و همه media hash exact؛ wrong SHA و retry روی مقصد پر رد شدند؛ source unchanged، operational_ready=false و public_not_configured. هر دو schema 93؛ همه نسخه‌های تاریخی پذیرفته نیستند. سه ZIP شواهد اصل با SHA در گزارش.
- آخرین سورس بدون تغییر: `SOKNA-A23-18-CUMULATIVE-SOURCE-QA-ONLY.zip` SHA `42dbd87aef7e5e43f6f0c66df7f7d1817708ca2cad75ff317fdde47c25ea22c8`، 886 فایل/27 delta A21، full patch `A23-18-CUMULATIVE-QA-ONLY.patch` SHA `c6dfa6329f1434ebb9111ab121fa87799519ca998b1ef2d2fa489fb5381b65ff`. QA-only NOT INSTALL. هیچ تغییر جدید managed/protected. factory_accepted=false.
- گیت سرویس و مرورگر origin آزمایشگاهی پذیرفته؛ actual Apache/PHP/DB/DNS/TLS/QR phone/PWA installed و OPcache میزبان باز. Windows رسمی 1.1.26 با Maintenance 0.3.18 و QA مستقل 0.3.26.5 بررسی شدند؛ 89 blob native source exact با f38c؛ پذیرش exact installer/native pending credential هنوز باز. باقی: رسمی‌سازی recovery historical formats/ACL/fault و سقف، protected Emergency owner، factory و چهار بسته، field/آموزش. 231gl/35jc ثابت؛ main/engine/host/real systems/budget settings تغییر نکرده؛ بدون انتشار. R268 attribution مستقل FAIL حفظ شود. PASSهای پیشین را بدون دلیل تکرار نکن.

---

# نقطه ادامه معتبر — A23-18 (۲۸ نوامبر ۲۰۲۶)

- مرجع `SOKNA-A23-18-RECOVERY-CURRENT-FA.md`. A23-17 بازتولید OPcache مستقل با کنترل منفی؛ چهار فایل managed و readback/rollback PASS در run 46152609945 اما آخرین وضعیت انتقال هم‌ثانیه FAIL. A23-18 یک فایل managed، sequence زیر قفل موجود؛ run 46152750089 SUCCESS 49/49 روی PHP/HTTP/MariaDB 11.4.14 واقعی. root↔subfolder و loopback cross-origin، هویت، PWA HTTP، QR token، retirement و rollback خودکار بعد health 503، ۵ رکورد هم‌ثانیه ترتیب قطعی و ۸ جدول ثابت. شواهد اصلی هر دو run محفوظ در ZIP جدا. actual DNS/TLS/browser/QR scan و post-origin sync/ACK هنوز باز.
- سورس `SOKNA-A23-18-CUMULATIVE-SOURCE-QA-ONLY.zip` SHA `42dbd87aef7e5e43f6f0c66df7f7d1817708ca2cad75ff317fdde47c25ea22c8`، 886 فایل/27 delta نسبت A21، full patch SHA `c6dfa6329f1434ebb9111ab121fa87799519ca998b1ef2d2fa489fb5381b65ff`، مستقل byte-exact و syntax/CRC PASS. Protected 6/6 vs parent، 5/6 vs A21، canonical unchanged. QA-only NOT INSTALL و factory_accepted=false.
- ادامه: origin actual browser/QR/DNS/TLS و post-origin sync/ACK؛ رسمی‌سازی Windows installer/native credential lifecycle، large/offline/historical full restore، Vault/ACL، protected owner، integrated factory و exact release packages، field/آموزش. A23-10/12/13/15 موفق بی‌دلیل تکرار نشوند. نسخه‌های 231gl/35jc ثابت؛ main/engine/host/real systems/budget settings تغییر نکرده؛ هیچ انتشار تازه. R268 attribution مستقل FAIL.

---

# نقطه ادامه معتبر — A23-16 (۲۸ نوامبر ۲۰۲۶)

- مرجع `SOKNA-A23-16-RECOVERY-CURRENT-FA.md`. A23-16 Apache 26 route controls: root flat بدون Alias مسیر /public را 403 می‌کند؛ Alias صریح به همان root مسیرها را به ورودی می‌رساند و internal/dotfile 403 باقی؛ marker مصنوعی، نه Apache/PHP/DB end-to-end. `.htaccess` دست‌نخورده. شرط host alias و آزمون واقعی باقی.
- A23-15 baseline در run 46150663216 روی MariaDB 11.4.14/HTTP: 6 کنترل مشاهده، signed target proof صحیح اما target health 404 قبل commit و preflight fail closed. وصله 2 فایل managed Local: current health + signed coherent binding هر دو + actual target route marker (204/header، no redirect)، target health و PWA بعد commit همچنان اجباری. 7 HTTP direct controls PASS، candidate preflight 9 controls PASS در run 46150663216؛ execute بعد commit mismatch، run کلی FAIL. run 46150575384 fixture encrypted secret missing، فقط fixture اصلاح شد.
- run 46150825935 diagnostic: 9 preflight +1 rollback PASS، signed commit phase committed و disk target root درست، HTTP اول stale /public، HTTP دوم root درست، signed rollback phase rolled_back و config hashes exact. **گیت readback FAIL، علت نهایی نامعلوم**؛ نه بی‌اعتبار کردن بررسی، نه ادعای انتقال کامل. پیش‌نیاز ادامه، علت اختلاف readback و گیت two-sided actual host/fault/browser است. سه artifact اصل و SHA در گزارش.
- سورس `SOKNA-A23-16-CUMULATIVE-SOURCE-QA-ONLY.zip` SHA `14145a205c7b46ceb4365d14fb3433c2bca5cfd0a601d707539e64491da7d397`، 886 فایل/25 delta نسبت A21، دو مسیر نسبت A23-15، full patch SHA `ce05755f83df6189903703f574126b2670d4729aae67da9a422651a252b5f4a4`، rebuild مستقل و lint/CRC PASS. Candidate کار جاری، NOT INSTALL و factory_accepted=false؛ parent A23-15 قبل از وصله محفوظ. Protected 6/6 vs parent، 5/6 vs A21 ثابت؛ canonical untouched. شواهد `SOKNA-A23-16-ORIGIN-EVIDENCE-QA-ONLY.zip`.
- مانده: readback/fault/complete rebind، actual browser/QR/DNS/TLS، Windows installer qualification و native credential pending/revoke/renew/expiry، official restore large/historical، Vault/ACL/host filesystem، protected owner و factory exact packages، field/آموزش. A23-10 SCM و A23-12/13 transfer+ACK را بی‌دلیل تکرار نکن. نسخه‌های تحویلی 231gl/35jc ثابت؛ هیچ انتشار، main، موتور، هاست، بودجه یا نصب واقعی تغییر نکرد.

---

# نقطه ادامه معتبر — A23-15 (۲۸ نوامبر ۲۰۲۶)

- مرجع `SOKNA-A23-15-RECOVERY-CURRENT-FA.md` و شواهد `SOKNA-A23-15-VAULT-ORIGIN-EVIDENCE-QA-ONLY.zip`. مبنای exact A23-14 (هش تطبیق داده شد)؛ A23-10/12/13/14 تکرار نشدند. هیچ CI تازه؛ PHP/HTTP loopback و filesystem واقعی، داده مصنوعی. Vault renewal/revoke/expiry mid-upload 22 assertion PASS؛ expiry با fixture، grace واقعی. A23-15-VLT-QUOTA-01 actual race 2/8 accepted برای یک ظرفیت. candidate 3 فایل managed، 36 PASS (22 regression +14 تازه)، 48 concurrent begins: 6 accepted,42 rejected، صفر oversubscription، finalize/retention موازی و dedupe state/receipt. SHA patch `a4c44bcb3b728ed3119ce16ba5d219fb4283038fc4b8d22b17738a2d738e4223`. Native pending renewal/expiry و filesystem واقعی جدا.
- A23-15-ORIGIN-01 actual file-level: old `/public/menu` after subfolder→root launcher null، candidate یک فایل `DeploymentRebindService.php`، 43 PASS direct (25 baseline شامل مشاهده، نه HTTP/MariaDB). overlap child→parent شناخته‌شده redirect با token و staff ID؛ canonical namespace و ambiguous prefix مقدم، نه همه QR/host. SHA patch `9461449a01256a76b53697b021b35c4161c7599597d2dff8ddbeb24d38e598bf`؛ گیت دوطرفه HTTP/MariaDB، مرورگر، DNS/TLS/host rewrite جدا.
- آخرین سورس QA-only: `SOKNA-A23-15-CUMULATIVE-SOURCE-QA-ONLY.zip` SHA `6325f641218534be83b36a4f7274968376b90d7fe7fe82b8290f7d06e1e32c98`، 886 فایل/24 delta نسبت A21، چهار مسیر نسبت parent. full patch `6ed186ab9742c670017c6c2e5e9966826889fa24c24606a5f47d668ddfe03fec`، rebuild مستقل byte-exact، syntax/CRC PASS. Protected 6/6 ثابت نسبت parent و 5/6 نسبت A21؛ canonical untouched. factory_accepted=false. Evidence SHA `45156ac5974e1cf34e7fae817654c90c19ef4518db59e4581273d6189619dd03`.
- مانده: origin/path actual two-sided و recovery fault/browser/QR؛ Windows Services installer qualification، native pending/revoke/renew/expiry؛ رسمی‌سازی restore حجیم/offline/historical full و caps، vault filesystem/ACL و protected factory، exact packages و field/آموزش. PASSهای قبلی بی‌دلیل تکرار نشوند؛ آمار پرونده تاریخی دست‌نخورده. 231gl/35jc ثابت، هیچ تغییر محیط عملیاتی یا انتشار/merge/engine/budget.

---

# نقطه ادامه معتبر — A23-14 (۲۸ نوامبر ۲۰۲۶)

- مرجع `SOKNA-A23-14-RECOVERY-CURRENT-FA.md`. A23-12/13 و A23-10 از روی run و artifact اصلی مجدداً تطبیق داده شدند، اجرا تکرار نشد. گزارش قدیمی A23-07 دیگر مرجع وضعیت جاری نیست. A23-14 QR: 10 PASS روی تابع واقعی JS و decode SVG مصنوعی، QR استاندارد فاقد ID، ثابت بودن آدرس/توکن شرط حفظ QR؛ گوشی واقعی جدا. A23-14-SETUP-01: stale ID در setup/status نسخه A23-12 با HTTP واقعی بازتولید شد. اصلاح یک فایل managed، run 46145126197 SUCCESS، 2 OBSERVED +20 acceptance، MariaDB واقعی 11.4.14 و HTTP loopback، fixture انتقال مصنوعی؛ نه takeover تازه. وضعیت نصب نامعلوم paired باقی و ID خالی، بدون اجازه fresh pairing؛ config/DB بدون mutation در خواندن. Evidence QR و Setup در دو ZIP.
- آخرین سورس QA-only: `SOKNA-A23-14-CUMULATIVE-SOURCE-QA-ONLY.zip` SHA256 `fa537ae8c1d3938de8d9a5ebf63a7ff2ed17ccc5558d6ca5691a3b60d130714f`، 886 فایل/21 مسیر delta نسبت A21، یک مسیر متفاوت نسبت A23-12، بازسازی مستقل byte-exact و syntax/CRC PASS. Full patch SHA `34b0d6100a978e618652681bd31581429e875107e7684f33a320cf35135b2a1d`. Protected 5/6 ثابت، canonical unchanged، factory not accepted. نسخه نصب نیست.
- مانده: domain/path same-instance و gapهای fresh replacement، actual browser/QR تغییر آدرس؛ Windows Services installer qualification، pending/revoke/renew/expiry؛ رسمی‌سازی recovery حجیم و تاریخی کامل، Vault candidate/ACL؛ protected factory و final exact packages، field و آموزش تصویری. گیت‌های service-level new-ID تا guest ACK و SCM scheduled backup→Vault→restore قبول در دامنه قبلی؛ تکرار ممنوع مگر تغییر مرتبط. نسخه‌های 231gl/35jc ثابت؛ بدون merge/main/engine/host/budget change یا انتشار.

---

# نقطه ادامه معتبر — A23-13 (۲۸ نوامبر ۲۰۲۶)

- A23-12: گیت 46141940371 PASS 47، actual owner consent + new-ID restore + lost-response resume با سرویس محصول و ثبت config، fence و default routing. A23-13: 46142364836 PASS 59 (47 prerequisite + 12 new guest controls)، HTTP/MariaDB واقعی، guest order pending_approval، committed ACK، retry یک order/receipt و source unchanged. آخرین سورس A23-12 QA-only 886 فایل/20 delta، SHA256 `079f4b9c201b464b38b7c0ba65e43fc8be807f4b78d54bb314cb6679dcf07ea5`، rebuild مستقل و syntax و CRC PASS. A23-13 تغییر محصول ندارد. Protected 5/6 unchanged، factory not accepted. اسناد `SOKNA-A23-12-RECOVERY-CURRENT-FA.md` و `SOKNA-A23-13-RECOVERY-CURRENT-FA.md`، شواهد هر دو run.
- گیت service-level انتقال دستگاه تا guest ACK پذیرفته شده؛ actual browser/QR قدیمی/field جدا. اولویت ادامه: domain/path same-instance و gapهای fresh replacement؛ گیت نصب رسمی Windows Services (SCM PASS A23-10)، renewal/expiry/restart pending؛ رسمی‌سازی recovery حجیم و historical full، Vault candidate/ACL، protected factory و final package acceptance؛ سپس field و آموزش تصویری واقعی. PASSهای قبلی بی‌دلیل تکرار نشوند.
- نسخه‌های 231gl/35jc بدون تغییر؛ انتشار عملیاتی انجام نشده. هیچ تغییر canonical/main/engine یا محیط کافه/خانه/هاست/بودجه؛ R268 attribution مستقل failure حفظ شده.

---

# نقطه ادامه فعلی — A23-11 (۲۸ نوامبر ۲۰۲۶)

- مرجع `SOKNA-A23-11-RECOVERY-CURRENT-FA.md`. گیت 46141333923 SUCCESS، 34 کنترل MariaDB 11.4.14 و HTTP واقعی، owner login/CSRF/confirmation و code، restore مستقل new-ID، revoke old، fence 5 دور sync، signed activation و implicit menu/staff/PWA روی new ID، explicit old not redirected، 8 گروه داده و رسانه exact، migration 0013 resume/replay و no backfill تاریخی. Artifact 15261534638 SHA `1073c528615964ea2b1f5336a167777a45ebf232dbfa57d509b105dedb5d4893`؛ config commit مقصد با harness پس از proof، نه مسیر رسمی Local؛ lost reply، guest ACK و browser هنوز باز. دو شکست قبلی فقط harness (duplicate shared class؛ config path اشتباه در process مشترک)، run نهایی source config SHA unchanged.
- سورس تجمیعی `SOKNA-A23-11-CUMULATIVE-SOURCE-QA-ONLY.zip` SHA `5f18ab2abf522112c6f8196ee081b72c8625c69a72aab35aa5669fff07c1b0eb`، 886 فایل، 19 مسیر تغییر/افزوده، delta parent 7 مسیر، syntax+CRC+hash exact PASS، Protected 5/6 و canonical ثابت. NOT INSTALL. گیت مذکور 13 مسیر patch آزمون است نه full cumulative.
- ادامه اصلی بدون تکرار: actual Local new-ID entry و durable journal پیش از consume، expected restored source/target/epoch preflight، signed pending proof، lost response resume، UI admin/CSRF، never-paired path، PublicSetupService status و default anchor، QR قدیمی و guest order/ACK، domain/path. سپس installer رسمی SCM (خود SCM و lifecycle پذیرفته)، renewal/expiry، Vault candidate، official large restore/historical full، full cumulative + protected factory، field. نسخه‌های 231gl/35jc ثابت، بدون تغییر محیط واقعی.

---

# نقطه ادامه فعلی — A23-10 (۲۸ نوامبر ۲۰۲۶)

- مرجع `SOKNA-A23-10-RECOVERY-CURRENT-FA.md`. گیت 46140127761 SUCCESS، ۲۰ assertion MariaDB واقعی 11.4.14: شاهد non-secret هویت مبدأ در transaction restore، digest و target/op، حفظ config و هویت مستقل، rollback و tamper rejection، عدم export marker؛ source/target business/media exact. **این شاهد consent/previous pairing نیست؛ new-ID transfer همچنان باز.** اجرای 46140020065 به علت دو PDO مختلف در fixture در کنترل tamper متوقف؛ فقط harness اصلاح شد.
- گیت SCM واقعی 46140217102 SUCCESS، ۱۱ کنترل Supervisor 0.3.26.0 از exact core f38c20083068e540d593876a2c527c51e0157f92، LocalSystem واقعی و signed configure/ACL/DPAPI، restart و REMOTE_VERIFIED و 20,033,187 bytes، download و restore مستقل MariaDB 11.4.12 با تطبیق receipt/business/media. **installer_tested=false، release_qualified=false**؛ رسمی‌سازی باینری تحویلی/installer و pending renewal/revoke/expiry هنوز باز. Worker harness و SCM پذیرفته شده را تکرار نکن مگر تغییر مرتبط.
- سورس تجمیعی `SOKNA-A23-10-CUMULATIVE-SOURCE-QA-ONLY.zip` SHA256 `47ccea05feac826c2ca21429ab5b06ee09a77fa520f4b32a352035d8efc0c2a3`، 885 فایل، 15 مسیر تغییر/افزوده، delta parent 3 فایل، syntax+CRC PASS، Protected 5/6 و canonical ثابت؛ NOT INSTALL.
- ادامه اصلی: owner consent و durable new-ID transfer، public default binding/QR، signed proof/ACK و lost reply، مسیر never paired، domain/path. سپس تکمیل صلاحیت SCM رسمی و gap renewal/expiry، Vault candidate و factory protected، رسمی‌سازی restore حجیم و historical full و UI/میدانی. نسخه‌های 231gl/35jc ثابت؛ هیچ انتشار یا تغییر محیط واقعی.

---

# نقطه ادامه فعلی — A23-09 (۲۸ نوامبر ۲۰۲۶)

- مرجع `SOKNA-A23-09-RECOVERY-CURRENT-FA.md`؛ سه گیت موفق: 46138865463 Windows authenticated multipart، 46139096748 actual Windows scratch crash، 46139337559 actual native Windows scheduler→HTTPS Vault→download→restore. مدارک receipt/hash واقعی دریافت شدند.
- L16: اصلاح 419→403 فقط recovery-upload، code csrf_expired ثابت؛ فایل 20,031,302 بایت، default 2M/8M رد، bounded 32M/34M فقط runner قبول، رد CSRF و history unchanged. مسیر رسمی caps/آفلاین و UI نصب هنوز باز. A23-BKP-03: 10 Windows و 14 Linux PASS، قفل/kill/reclaim واقعی، ACL و رگرسیون full candidate جدا.
- L18/P17: native core f38c20083068e540d593876a2c527c51e0157f92 Worker exact blob 6fbf672d65598d4507fddd2c7009b866600b2ada، actual DPAPI + Apache SCM + Worker background + real HTTPS Vault و DB مستقل و restore exact، 20,033,271 bytes، ۱۹ assertion، restart no duplicate. **Supervisor نصب‌شده به عنوان SCM و release qualification و expiry/renewal/unknown pending در چرخه واقعی جدا**؛ flag false پابرجا. از تکرار lifecycle پذیرفته بدون تغییر اجتناب شود.
- آخرین سورس تجمیعی `SOKNA-A23-09-CUMULATIVE-SOURCE-QA-ONLY.zip` SHA256 `3c9ff24f418254ae6bd5822053b4fe3583a57c6e42d7be03ab3293e78dea1f8b`؛ 885 فایل، 14 مسیر تغییر/افزوده، فقط endpoint جدید نسبت A23-08. NOT INSTALL، Protected 5/6، canonical دست‌نخورده.
- ادامه: تمرکز new-ID انتقال کامل و consent/default binding/lost reply و سفارش ACK، حالت never paired؛ Public تغییر URL؛ پذیرش رسمی protected و candidate/full regression؛ SCM/qualification native و رسمی شدن large restore/installer؛ L09 فقط historical full (CP121 minimal قبلاً PASS). نسخه‌های تحویلی 231gl/35jc ثابت، هیچ تغییر محیط عملیاتی.

---

# نقطه ادامه فعلی — A23-08 (۲۸ نوامبر ۲۰۲۶)

- مرجع جدید: `SOKNA-A23-08-RECOVERY-CURRENT-FA.md`. Vault واقعی روی exact A21 در Linux و MariaDB 11.4.14 با TLS معتبر، ۱۵/۱۵ PASS، run 46137841368، artifact 15260635654. ۲۰٬۰۳۵٬۹۷۹ بایت، بازیابی DB مستقل/هویت جدید و رسانه کامل، بدون فایل مبدأ در مسیر؛ نه پذیرش scheduler/Windows SCM یا cutover new-ID.
- سورس تجمیعی QA-only `SOKNA-A23-08-CUMULATIVE-SOURCE-QA-ONLY.zip` SHA 1dc1bcd85d308726ae1c9e466b3b2250bb73e1713f0025c4fbf7e464a48b9fa2؛ ۸۸۵ فایل، ۱۳ مسیر تغییر/اضافه، delta بازسازی دقیق، syntax PASS، Protected 5/6. **نصب نشود**؛ گیت یکپارچه و protected/factory باز. canonical و نسخه های تحویل 231gl/35jc ثابت.
- Windows multipart 46138071103: default 2M/8M رد 413 و bounded positive SHA PASS؛ گیت کلی قرمز در CSRF منفی؛ اجرای 46138228869 مجدداً positive SHA PASS، پاسخ واقعی CSRF 500/code=csrf_expired نه 419؛ رد نمادین دیده شد ولی assertion نهایی عدم ثبت فایل اجرا نشد. گیت کامل باز. مرجع دقیق Maintenance core f38c20083068e540d593876a2c527c51e0157f92 و worker blob 6fbf672d65598d4507fddd2c7009b866600b2ada، `release_qualified=false`. اختلاف manifest تاریخی با csproj، باینری واقعی هنوز احراز نشده. اولویت: new-ID/owner/binding، Windows scheduler، پذیرش یکپارچه و کارخانه. نتیجه PASS قبلی بی‌دلیل تکرار نشود.

---

# سکنا — نقطه ادامه معتبر، اجرای دسته‌ای و مسیر انتشار

## A23-07 — آخرین نقطه ادامه بازیابی (باز، ۲۸ نوامبر ۲۰۲۶)

مرجع `SOKNA-A23-07-RECOVERY-CURRENT-FA.md`: گیت A23-06 با config ثابت دو HTTP مستقل و fixture DB مشترک، رد هویت اشتباه واقعی و حفظ تنظیمات/دفتر تأیید شد؛ 46136533721 در hot config visibility شکست، 46136654552 PARTIAL فقط ۳ دور sync و ۱۲ رسانه باقی؛ گیت نهایی 46136785928 SUCCESS، receipt PASS، ۵ نوبت 28→20→12→4→تکمیل، config قدیم و intake بسته در همه مراحل ناقص، ۶ گروه داده تجاری ثابت، binding و ledger و activation موفق. دامنه فقط resume پس از journal مصنوعی همان شناسه، نه consent/pairing واقعی یا انتقال new-ID. candidate A23-06 ثابت؛ هیچ سورس/بسته عملیاتی تغییر نکرد. A23-TRN-03/04 مسیر new-ID و پیش‌فرض Public، مالکیت/ACK و Local هرگز paired نشده، protected gate و scratch Windows و adapter/Vault/scheduler باز. منبع تاریخی BackupSchedulerWorker در شاخه Maintenance 0.3.18 blob 6fbf672d65598d4507fddd2c7009b866600b2ada، release_qualified=false؛ احراز باینری جاری و پذیرش SCM/DPAPI/Vault کامل لازم، نه تغییر پرچم. گیت resume موفق را تکرار نکن مگر تغییر مرتبط؛ نسخه‌های 231gl/35jc ثابت.


## A23-06 — آخرین نقطه ادامه بازیابی (باز، ۲۸ نوامبر ۲۰۲۶)

مرجع `SOKNA-A23-06-RECOVERY-CURRENT-FA.md`: محافظ اولیه پس از restore و UI آزمایشی (۱۱ PHP +۸ JS fixture، مرورگر blocked)؛ resume جایگزینی Public تازه با همان شناسه پس از مصرف کد و پاسخ نامعلوم (۴۵ کنترل قراردادی PASS). **گیت واقعی 46135768454 FAILURE**؛ ۷ کنترل اولیه واقعی از جمله رد initialPair و حفظ config و signed proof paused موفق؛ پس از تغییر default binding مقصد، assertion رد در خط۲۵ real-resume.php شکست (`unexpected accepted`)، علت قطعی نامعلوم، receipt نهایی/full sync پذیرفته نشده. بررسی visibility config و proof و رفع قبل از تکرار هدفمند. ۱۰ مسیر تجمیع A23-05/06 syntax PASS فقط. محافظ UI به تنهایی منتشر نشود: مسیر بازیابی new-ID و Local هرگز paired نشده لازم است. protected A23-05 همچنان جدا، canonical ثابت. Vault/scheduler و scratch Windows باز. شواهد در دو ZIP A23-06 و سند. نسخه‌های 231gl/35jc بدون تغییر؛ از تکرار PASSهای مستقل خودداری کن.

## A23-05 — آخرین نقطه ادامه بازیابی (باز، ۲۸ نوامبر ۲۰۲۶)

مرجع `SOKNA-A23-05-RECOVERY-CURRENT-FA.md`: A23-TRN-01/02 وصله محدود QA روی سه کلاس Public، run 46134128796 SUCCESS، 48 assertion MariaDB واقعی + امضای واقعی و kernel/adapterهای HTTP، حفظ نصب دیگر/کار queued، revoke مبدأ، epoch جلوتر، منع intake تا auth/menu/availability/11 model/media کامل، retry مثبت. **Protected check 5/6 در candidate، کلاس PublicTakeoverService.php حفاظت‌شده است؛ هیچ انتشار از Universal یا تغییر مرجع canonical مجاز نیست بدون گیت رسمی protected.** A23-TRN-03: رابط Local گزینه انتقال قدیمی دارد اما API public_reenroll عمداً 409؛ مسیر same-identity جایگزین انتقال تازه نیست. A23-TRN-04: default_installation_id Public/QR/مسیر پیش‌فرض در takeover تغییر نکرده؛ آزمون cutover یکپارچه و owner/journal/resume/ACK هنوز باز. هسته HTTP در process آزموده شده، نه HTTP socket/مرورگر یا publisher کامل. شواهد `SOKNA-A23-GUARDED-TRANSFER-EVIDENCE.zip` و candidate manifest و protected check. وصله scratch Windows همچنان قبل آزمون متوقف و hash gate ثابت؛ گیت‌های موفق A23 قبلی معتبر. نسخه 231gl/35jc و محیط واقعی بدون تغییر؛ از تکرار PASS جلوگیری کن.

## A23-04 — آخرین نقطه ادامه بازیابی (باز، ۲۸ نوامبر ۲۰۲۶)

مرجع `SOKNA-A23-04-RECOVERY-CURRENT-FA.md`: وصله آزمایشی A23-BKP-03 فضای موقت backup/inspect با قفل اختصاصی، ۱۴ کنترل واقعی Linux موفق، پاک‌سازی هنگام اخذ قفل بعدی (نه فوری). گیت Windows 46132800954 پیش از آزمون با A23_PATCH_DRIFT متوقف شد، تغییر workflow بعدی پذیرفته نشد؛ hash gate حفظ شود. ممیزی انتقال اختیار A23-TRN دو فرضیه درباره intake قبل sync و مقصد موجود؛ run 46132889881 SUCCESS در اجرای ممیزی، رسید OBSERVED: هر دو نقص در MariaDB واقعی نسخه دقیق 35jc بازتولید شدند (مقصد موجود تغییر کرد و مبدأ revoke شد؛ مقصد تازه قبل sync دارای flags فعال). پرونده‌های A23-TRN-01/02 باز، نه PASS انتقال؛ آزمون سطح سرویس/DB و نه HTTP end-to-end. شواهد قبلی Windows restore و snapshot و Public host recovery معتبرند؛ هیچ نسخه جدید و هیچ تغییر محیط عملیاتی.

## A23-03 — آخرین نقطه ادامه بازیابی (باز، ۲۸ نوامبر ۲۰۲۶)

مرجع `SOKNA-A23-03-RECOVERY-CURRENT-FA.md`: Windows بازیابی >512 MiB با adapter QA-only روی مقصد sibling موفق در خود restore، 104 جدول/1319 رکورد/121 رسانه، تطبیق مالی و هویت و fence؛ run 46131868794 کلی FAILURE به علت assertion غلط صفر بودن مقصدهای چاپ پیش‌فرض. گیت نهایی اصلاح‌شده 46132059724 SUCCESS، receipt PASS با 561543541 bytes، تنظیمات چاپ مقصد دقیقاً ثابت و عامل/صف مبدأ منتقل نشد؛ پذیرش فقط adapter QA، نه انتشار یا cutover واقعی. L04 سازگاری snapshot با commit واقعی دو session و مقادیر دو جدول PASS-EXACT در run 46131981801. A23-BKP-03 فایل موقت رمزگشایی inspect پس از kill واقعی Linux باقی ماند، خارج Webroot و private؛ نقص مرتبط با scratch تاریخی CP121 اما مسیر inspect جدا، حفظ receipt/hold و cleanup ایمن لازم. هیچ محصول/بسته تغییر نکرد. ادامه طبق سند، نه تکرار گیت‌های قبلی یا ساخت نسخه زودهنگام.

## A23-02 — آخرین نقطه ادامه بازیابی (باز، ۲۸ نوامبر ۲۰۲۶)

مرجع تکمیلی `SOKNA-A23-02-RECOVERY-CURRENT-FA.md` و ماتریس ۳۶ سناریوی A23. P05 بازیابی کامل Public دقیق 35jc روی Apache/MariaDB مستقل PASS (46131059009)، DNS/TLS/control panel FIELD. Vault 25 HTTP +28 regression؛ v1 در SIGKILL orphan دارد، v2 روی Linux staging kill بدون orphan، هنوز QA-only. Windows backup تجاری >512 MiB تولید شد؛ helper legacy setup-machine در migration شکست (46130901719)، مسیر استاندارد BrowserSetup + adapter QA-only در 46131320222 قبل از restore به علت adoption تنظیمات مبدأ از پوشه والد (nested target) متوقف شد؛ بازتولید مستقیم: nested=existing، sibling=new. گیت بعدی مقصد sibling و state=new بدون حذف محافظ؛ سپس gapهای lifecycle/automation/cutover را طبق سند تکمیل کن. نسخه‌های 231gl/35jc و بسته‌های تحویلی ثابت؛ هیچ نصب واقعی یا انتشار جدید.

## A23 — ممیزی پشتیبان و انتقال، قبل از مستندسازی جامع (باز)

مرجع ادامه جدید `SOKNA-A23-RECOVERY-TRANSFER-CURRENT-FA.md`؛ درخواست مالک برای بررسی جامع Local/Public. A23-VLT-01 نقص واقعی نشت tmp قطعه oversize روی 35jc بازتولید شد؛ وصله محدود QA-only، 28 assertion قبلی PASS و tmp صفر در نسخه آزمایشی؛ وارد محصول یا انتشار نشده. L16/L17 بررسی ظرفیت upload و recovery فایل بزرگ، گیت کامل Windows/new PC، host backup و cutover Public، automation/Vault/retention باز؛ مرحله بعد مطابق ترتیب A23، نه تکرار آزمون A21/A22. نسخه‌های معتبر 231gl/35jc ثابت، هیچ اقدام روی سیستم واقعی. قبل از مستندسازی جامع حوزه A23 را تعیین تکلیف کن. شواهد `SOKNA-A23-RECOVERY-TRANSFER-EVIDENCE-QA-ONLY.zip`.

## A22 — آخرین نقطه معتبر پیش از نصب (۲۸ نوامبر ۲۰۲۶)

مرجع جدید `SOKNA-A22-CURRENT-FA.md` در همین پوشه: ۲۲ گروه اندازه‌گیری MariaDB واقعی موفق در run 46128361944 و آزمون تکمیلی دو معیار گزارش در run 46128828715. تمام ۱۲ پیگیری غیرمسدودکننده با وضعیت دقیق per-ID ثبت شدند؛ MEASURED مساوی CLOSED نیست. هیچ تغییر محصول یا نسخه جدید، هیچ نقص مسدودکننده جدید اثبات نشد. آمار کل تاریخی را از پذیرش جزئی کسر نکن. نسخه‌های تحویل 231gl/35jc و رسید A21 ثابت؛ پذیرش میدانی بعد از backup/preflight و تطبیق نسخه واقعی. برنامه A22 و شواهد در Library و Drive نگهداری شده‌اند. از تکرار آزمون‌های موفق و آغاز چرخه بهینه‌سازی بی‌هدف پرهیز شود.

## آخرین نقطه معتبر پس از دسته ضروریات

**آخرین وضعیت معتبر تکمیلی:** 18/21 پذیرش فنی در دامنه آزمون (01–18)، صفر شکاف نرم‌افزاری مشخص‌شده، 3 میدانی (19–21)؛ چاپ فیزیکی 04/13 جدا. 13/13 معیار ضروری دیروز نیز پذیرش فنی دارند. تطبیق ضروریات دیروز و شواهد مشترک در `SOKNA-A21-ESSENTIAL-RECONCILIATION-CURRENT-FA.md`. وضعیت این بخش بر تاریخچه مقدم است.

چهار بسته قبلی ثابت‌اند؛ clean web دقیق روی Windows و حفظ ترجیحات چاپ پس از update پذیرفته شد. 13 ضرورت دیروز: 13 پذیرفته در دامنه شواهد؛ Windows/CLI business restore با سرویس‌های متوقف (523/544) و قطع فرایند cleanup رسانه (346) موفق شدند. پرونده 10 کنترل هندسه ۱۲ ترکیب واقعی موفق؛ سپس آزمون میدانی. تصمیم CP78: بدون EXE جدید Web، استفاده از نصاب‌های مستقل زیرساخت موجود. از تاریخچه قدیمی پایین سند به عنوان صف جاری استفاده نکن.


## دستور مالک (آخرین و مقدم بر شیوه گزارش‌دهی قبلی)
کار روی ۲۱ پرونده پس از نصب باید تا حد امکان در دسته‌های بزرگ و فنیِ وابسته انجام شود. توقف بعد از هر فایل، هر آزمون یا هر اصلاح و درخواست «ادامه بده» ممنوع است. در هر نوبت تا جایی که محیط و ابزار واقعاً اجازه می‌دهند همه کارهای مستقل قابل انجام را پشت سر هم انجام بده؛ گزارش اصلی تجمیعی باشد. پیام کوتاه پیشرفت در حین اجرای طولانی، پایان کار یا درخواست تأیید نیست. در صورت انسداد یک شاخه، فقط کار مستقل و ضروری را پیش ببر؛ از تکرار آزمون پذیرفته، تولید نسخه QA بی‌هدف، باز کردن دامنه جدید و جایگزینی آزمون واقعی با fixture برای اعلام اختتام پرهیز کن. اگر مانع مشترک واقعاً همه کارهای باقی را مسدود کرد، دقیقاً همان مانع، مرحله انجام‌شده و نقطه ادامه را ثبت کن. ابزار یا محدودیت ایمنی دور زده نشود. هیچ هزینه یا دستکاری سیستم زنده مجاز نیست.

## نقطه شروع قطعی
مسیر Library: `/Cafe/SOKNA-Workspace/QA-CURRENT/`
- `SOKNA-POST-RELEASE-21-CASES-CURRENT-FA.md`: دفتر مرجع ۲۱ پرونده، تاریخچه، شواهد و قواعد دامنه؛ ابتدا جدول بالای سند و آخرین مدخل را بخوان.
- `SOKNA-POST-RELEASE-A21-SOURCE-QA-ONLY.zip`: تنها مرجع فعلی سورس. SHA256: `a1740cb594053c85c810f1641aeba0024cc3636ffab90b994c26935018ee75f1`. این ZIP نصب‌پذیر نیست. ۸۸۴ فایل (۶۲۶ Local + ۲۵۸ Public)، CRC سالم. Local tree `e9d4a0e7f524d78dba676990cfbc83ec36ce9fd4d6548c8d3ab3cf8852c23728`، Public tree `515d993be47e0e7fd67614955d348ebcc17e80f87ed4b595ac8ae0343b25272c`.
- `SOKNA-A21-FINAL-FACTORY-INTAKE-QA-ONLY.zip`: ورودی دقیقِ آماده‌سازی سورس، نه نصاب و نه کارخانه جایگزین. manifest همه ۸۸۴ فایل، ۴۶ فایل اصلاحی، ۸۳۸ ثابت، ۱۷۵ مسیر محافظت‌شده بررسی‌شده، هش‌های پایه و مقصد، اسکریپت کنترل خواندنی و رسید آزمون بازسازی. بازسازی بایت‌به‌بایت و پنج آزمون رد ورودی ناقص/خراب موفق. اختلاف با A12 فقط ۱۱ فایل. پوشش نحوی ۵۱۴ فایل: ۵۱۲ فایل همان بایت‌های آزمون A20 و دو فایل تغییر یافته A21 دوباره lint شدند. هیچ تغییر جدید در محصول در این مرحله انجام نشده است. رسیدهای قبلی فقط تاریخی‌اند و مجوز بسته جدید نیستند.
- `SOKNA-A20-REMAINING-ACCEPTANCE-FA.md` و `SOKNA-A21-INVOICE-ARCHIVE-EVIDENCE.zip`: جزئیات معیارها و آزمون‌های تکمیلی. شواهد A01 تا A21 در همین مسیر حفظ شده‌اند. از قدیمی‌ترین فایل‌های پروژه برای آغاز دوباره استفاده نکن.
- آخرین تحویل کنترل‌شده: Local 231gk (GitHub run 46067310389, artifact 15230883392)، Public 35jb (run 46063873053, artifact 15230470712). این تحویل اپراتور است نه احراز نصب واقعی کافه. آخرین گیت کامل موفق A12 run 46083503273؛ A13 رفتار ورود و A14 چاپِ پیش‌نمایش، سربرگ‌ها و stale/reconnect شواهد پذیرش جزئی دارند. گیت A15/A16 برای ثبت Workflow توسط کنترل ایمنی ابزار متوقف شد. از آن مسیر دوباره تلاش برای دور زدن نکن؛ محیط مجازِ QA واقعی برای ادامه لازم است. در محیط محلی موجود PHP/PDO هست اما PDO MySQL و MariaDB Server نیست. این مانع اجرای گیت واقعی است، نه ادعای خرابی محصول و نه محدودیت سهمیه GitHub.

## فازهای بزرگ اجرایی (حجم کار، وابستگی و خروجی)
### فاز ۱ ـ یک پذیرش یکپارچه واقعی روی A21، بدون ایجاد نسخه تازه تا یافتن نقص مشخص
پیش‌نیاز: محیط مستقل مجاز PHP + MariaDB واقعی + Chromium، داده کاملاً مصنوعی، نه کافه یا خونه. ابتدا manifest/هش را با ورودی بالا تطبیق بده. راه‌اندازی Local/Public و همگام‌سازی signed واقعی یک بار برای کل دسته. اگر نقصی واقعاً بازتولید شد، فقط پرونده مرتبط را اصلاح کن؛ تمام اصلاحات این فاز را یکجا تجمیع کن و فقط آزمون وابسته و رگرسیون مشترک را اجرا کن. نتایج هر پرونده مستقل ثبت شوند. هفت گروه زیر در یک فاز هستند، نه هفت توقف گزارش:

| گروه | پرونده | معیار اجرایی باقی‌مانده و شاهد لازم |
|---|---|---|
| ۱. رابط مشترک/کاتالوگ | 01,07,08,09,10,11,14 | صفحات کامل واقعی هر پنج تب کاتالوگ در 390/1280، کنترل help باز و قابل کلیک بدون برش، دکمه متناسب با محتوا، فیلتر و پاکسازی؛ مودال با رد/انصراف در محیط disposable بدون پاکسازی داده زنده؛ فلش مستقل و عملکرد باز/بسته. شواهد A14/A16/A18 را تکرار مستقل نکن. |
| ۲. سفارش/منوی Public | 05,06,17 | آیتم عضو منوی فعال در DB مستقل و مدل `table_draft_context` همگام‌شده signed؛ انتخاب میز و افزودن تک‌سایز و سه‌سایز، کاهش LIFO، minus کنار تعداد، عدم افزایش ارتفاع، بازیابی پیش‌نویس؛ منوی عادی و QR با تصاویر مصنوعی نسبت‌های متفاوت و بدون تصویر، قاب مربع یکسان در هر گروه، کلیک روی کارت و نبود viewer مستقل؛ 390/1280 و smoke عرض باریک. از اشتباه fixture قبلی (آیتم بدون منوی فعال) جلوگیری کن. |
| ۳. ورود | 12 | رفتار مستقل A13 QA-PASS، login source ثابت؛ فقط smoke حساب دوم/ماندن انتخاب/عدم ماندن رمز و چیدمان A15 در گیت نسخه نهایی. |
| ۴. مالی و هزینه | 02,03,16,18 | چهار مسیر مشتری/آرشیو، سند واقعی آزمایشی از DB، پرداخت چند روشی، اصلاح و برگشت، مبلغ تاریخی، جستجوی شماره/میز/تاریخ و نام مشتری در Local، پوشش 90 روز/240 سند Public بدون وعده همه تاریخ و بدون افزودن هویت مشتری، صفحه‌بندی و retry A21 با HTTP واقعی، تاریخچه و نقش‌ها، فرم هزینه و تاریخچه. A12 و A20/A21 پایه پذیرش، فقط gaps/رگرسیون واقعی. |
| ۵. چاپ | 04,13 | ذخیره نسخه جدید قالب استاندارد در DB، بازخوانی، reset و مستقل بودن فونت‌ها، قالب 58/80 و پیش‌نمایش؛ حالت دستی/خودکار لغو و برگشت موجودی طبق A12 قبلاً پذیرفته؛ کنترل حفظ preference بعد از update و ایجاد job چاپ مجدد دستی در فاز ۲. چاپ فیزیکی به فاز ۳ منتقل شود، پذیرش ساختگی ممنوع. |
| ۶. داشبورد | 15 | A14 stale/reconnect واقعی قبلاً موفق؛ اکنون فقط کنترل تغییرات A19 در نقش‌های واقعی و حالت صفر/غایب/قدیمی/روز کاری قبلی و recovery. داده فاقد مجوز نباید به کارت مالی برسد. |
| ۷. بررسی میدانی‌پذیری | 19,20,21 | آماده‌سازی دستور تست واحد برای نام splash، LAN امن، مجوز و تحویل Push؛ آزمون فیزیکی نیازمند کافه/گوشی واقعی، مستقل از گیت غیرمیدانی. وضعیت FIELD-PENDING حفظ شود؛ هیچ ادعای موفقیت واقعی LAN/Push بدون شاهد. |

خروجی فاز ۱: ماتریس PASS/FAIL/BLOCKED هر ID و شاهد HTTP/DB/تصویر واقعی، رگرسیون وابسته و هش سورس نهایی. تنها موارد باقی‌مانده طبق معیارها پذیرفته شوند. اگر هیچ نقص محصولی نیست همان سورس ثابت A21 را نگه دار. مورد خارج ۲۱ پرونده فقط در صف پیشنهاد ثبت و قبل اصلاح مجوز مالک اخذ شود.

### فاز ۲ ـ انتشار استاندارد تجمیعی (پس از قبولی فاز ۱)
یک مجموعه نهایی از یک سورس پذیرفته‌شده، نه انتشار پیاپی اصلاحات کوچک. استفاده از کارخانه موجود پروژه با manifest و نسخه/metadata تازه توسط خود کارخانه. برای Local و Public بسته Universal Update + Clean Install، مستقل از مسیر و میزبان؛ کنترل دقیق مبدأهای پشتیبانی‌شده از رسیدهای موجود و اطلاعات نسخه واقعی. مبدأ آخرین تحویل 231gk/35jb باید در ماتریس جدید پوشش داده شود؛ پشتیبانی تاریخی را بدون شاهد جدید تعمیم نده. گیت خود بسته نهایی: نصب تمیز، ارتقای واقعی، حفظ تنظیمات/اطلاعات/اتصال/قالب/حالت چاپ، rollback و recovery استاندارد، Public routine/emergency در ریشه و زیرپوشه، Local Windows/native preflight و رسیدهای لازم. کارخانه موجود باید مجوز مناسب همان بایت‌ها را صادر کند؛ هیچ بازنویسی دستی metadata، کپی PASS قبلی، تغییر موتور نصب یا ساخت بسته جایگزین خارج مسیر استاندارد. بسته QA-only قابل نصب معرفی نشود. آخرین نمونه‌های مسیر کارخانه در GitHub:
- Local: run 46067310389، commit `f04434879340ae3730119f2fd9e14ff5d7b8013a`، `.github/workflows/sokna-cc20-grouped.yml`، native matrix و controlled delivery receipt.
- Public: run 46063873053، commit `71a80c2aae4710e1599fd379ffe8829bc99f5f98`، `.github/workflows/sokna-cc20-grouped.yml` و `qa/cc52/build_public52.py`، مسیرهای routine/emergency و clean HTTP. این نمونه‌ها برای شناخت کارخانه‌اند، برای A21 بدون سازگارسازی ورودی رسمی و گیت جدید قابل استفاده به‌عنوان رسید نیستند.
خروجی فاز ۲: چهار بسته استاندارد با هش/نسخه/رسید همان artifact، گزارش تمام سناریوهای پذیرفته یا باز، بدون نصب خودکار. فقط سطح انتشار مجاز طبق رسیدها اعلام شود.

### فاز ۳ ـ یک نوبت آزمون میدانی و آموزش (وقتی مالک پشت سیستم کافه است)
تست‌های وابسته به دستگاه را یکجا و فقط با مجوز مالک انجام بده: نسخه واقعی نصب، backup و preflight، Android splash «سکنا»، LAN روی Wi-Fi با DNS/TLS و fallback امن، Push فراخوان/آماده‌سازی برای نقش‌های مجاز در پس‌زمینه و صفحه خاموش، یک چاپ واقعی و بررسی چاپ مجدد/لغو دستی. LocalEndpoint loopback امن حفظ شود؛ firewall خاموش نشود؛ تنظیمات واقعی خودسرانه تغییر نکند. تا شاهد واقعی، FIELD-PENDING. بعد از گزارش میدانی پرونده‌ها طبق معیارهای خودشان CLOSED شوند. در صورت نیاز به دخالت مالک یک درخواست یکپارچه با مسیرهای دقیق، نه سؤال جداگانه برای هر پرونده.

## گزارش‌دهی و مدیریت حجم کار
- بعد از هر گروه کوچک صرفاً در دفتر ثبت کن و کار مستقل بعدی را ادامه بده. گزارش قابل استفاده در پایان بزرگ‌ترین دسته ممکن، با نتیجه واقعی و مانع مشخص؛ نه درخواست مکرر «ادامه بده». پیام‌های کوتاه لازم در حین اجرا نباید باعث توقف شوند. هیچ ادعای فعالیت پس از پایان پاسخ یا تضمین کار بدون نوبت اجرایی؛ در محدودیت فنی واقعی، نقطه ادامه را پیش از پایان ثبت کن.
- همزمان‌سازی شواهد: نام فایل، SHA256، نسخه، commit/run/artifact، نوع آزمون (واقعی / fixture / میدانی) و نتیجه؛ تفاوت QA-PASS جزئی با CLOSED حفظ شود. قبل از پایان هر دسته بزرگ، سورس معتبر و مستندات را در Library ذخیره کن.
- مبنای فعلی: ۱ پرونده رفتار QA-PASS (12؛ smoke نهایی مانده)، ۳ پرونده وابسته به دستگاه (19,20,21؛ 19 نام manifest اصلاح شده)، ۱۷ پرونده با پذیرش فنی جزئی و نیاز به تکمیل/گیت. هیچ پرونده به‌طور نهایی مختومه اعلام نشده؛ شمارش وضعیت فنی به معنای درصد پیشرفت یا تأیید محصول نیست.
- ترتیب شروع بعدی: مستقیماً فاز ۱ با A21. اگر محیط واقعی مجاز هنوز فراهم نیست، این مانع مشترک را یک بار ثبت کن؛ در غیاب نقص تازه یا آزمون مستقل واقعاً باقی‌مانده، تولید A22/A23 و تکرار fixture کمکی به انتشار نمی‌کند. از کاربر نخواه دوباره تاریخچه یا قواعد را توضیح دهد.

## آخرین تکمیل و مانع اجرایی
چک‌لیست میدانی مستقل `SOKNA-POST-RELEASE-FIELD-CHECKLIST-FA.md` در QA-CURRENT آماده است؛ آن را فقط پس از پذیرش فنی/بسته‌سازی و مجوز مالک اجرا کن. بررسی استاندارد نصب MariaDB در محیط محلی فعلی به خطای DNS مخزن رسمی Debian رسید؛ PHP 8.4.24 موجود، PDO MySQL/MariaDB غایب. این محیط را به عنوان DB واقعی گزارش نکن. محدودیت ابزار GitHub دور زده نشده. هیچ گیت واقعی جدید، بسته نصب یا اختتام جدید ایجاد نشده؛ سورس A21 ثابت است.

## ورودی اجرایی آماده برای دسته واقعی
`SOKNA-A21-INDEPENDENT-REAL-QA-RUNNER.zip` (QA-only، SHA256 `460bb76e27ca9f46b5b745581a0ddeac3558dfb0ac403743811ce3a724eec421`) در QA-CURRENT: README-FA، run_gate.py، gaps.php، browser_gaps.py و current-preflight.json. این ابزار مستقل صرفاً setup واقعی و چند شکاف وابسته را یکجا آماده می‌کند؛ **گیت کامل نیست و سناریوهای جدید هنوز اجرا نشده‌اند**. چهار fixture قبلی با Git blob و ref ثابت، کنترل exact A21 و MariaDB دورریختنی خالی پیش‌شرط‌اند. اجرای preflight فعلی فقط hash/CRC/۸۸۴ مسیر و مرورگر را پذیرفت؛ پنج افزونه PHP و fixture محلی و محیط واقعی DB غایب، BLOCKED قبل از اتصال. در محیط مجاز README را دنبال کن، سپس گروه‌های باقی فاز ۱ و گیت استاندارد فاز ۲ را تکمیل کن. هیچ توسعه تازه/تغییر A21 یا انتشار انجام نشده. ابزار GitHub دور زده نشود.

## تشخیص مجدد اتصال GitHub — ۲۸ نوامبر ۲۰۲۶
- دسترسی خواندن و نوشتن عادی مجدداً تأیید شد. Workflow مستقل و بی‌خطر، فقط echo TEST PASS، در شاخه `qa/connection-diagnostic-20261128` و commit `da926ceffe60feea0aafee018d1de039e37c3a75` ثبت و اجرا شد. [Run 46119838601](https://github.com/mobaraki20/SoknaCafeV3/actions/runs/46119838601)، job 140901710382، نتیجه SUCCESS؛ لاگ واقعی TEST PASS. هیچ سورس محصول، شاخه اصلی، تنظیمات مخزن یا بودجه تغییر نکرد. اجرای نامرتبط قدیمی 46119837641 ناموفق بود و به این گیت مربوط نیست. رسید `SOKNA-GITHUB-CONNECTION-DIAGNOSTIC-20261128.json`.
- نتیجه: انسداد عمومی نوشتن و اجرای GitHub Actions ثابت نیست؛ آزمون ساده موفق است. این نتیجه به معنای تأیید ثبت محتوای گیت A21 یا رفع رد ایمنی اختصاصی A15/A16 نیست. گیت A21 اجرا نشده؛ محدودیت پیشین دور زده نشود. سورس A21 ثابت، هیچ پرونده جدید مختومه و هیچ بسته‌ای منتشر نشده. نقطه ادامه فقط اجرای پذیرش واقعی همان A21 در مسیر مجاز و سپس کارخانه استاندارد است.


## A21 — بازگشت اجرای واقعی GitHub، ۲۸ نوامبر
- گیت دسته‌ای روی شاخه `qa/post-release-a10-20261128` ثبت شد: commit `8add0052daf5ada0d999869a375701de1c3450fe`، run https://github.com/mobaraki20/SoknaCafeV3/actions/runs/46120261422. سورس محصول در شاخه اصلی و نصب زنده تغییر نکرده.
- ورودی A21 با diff خوانا از A14، SHA256 `0d68e3d64773cff1d73ab86a956e985c4d4b3b9ecf4f54c2084398dd621be820` در Library (`SOKNA-A21-FROM-A14-QA.patch`) و GitHub؛ بازسازی محلی با `git apply --check` و مقایسه بایت‌به‌بایت هر ۸۸۴ فایل موفق. گیت GitHub همان هش دقیق درخت Local/Public را کنترل می‌کند.
- دو اسکریپت QA مستقل `qa/post-release-a10/a21-gaps.php` و `a21-browser.py` از runner قبلی؛ نصب Local/Public و signed sync در MariaDB خالی، سپس ذخیره قالب، کاتالوگ/عضویت منو، و آزمون صفحات واقعی و پیش‌نویس. این گیت فقط دسته منتخب پذیرش فنی است، نه گیت انتشار کامل.
- نتیجه در زمان ثبت اولیه: RUNNING؛ موفقیت ثبت Workflow و شروع اجرا تأیید شده، نتیجه آزمون‌ها هنوز معلوم نیست.


## A21 — پذیرش واقعی تکمیلی، اجرای دسته‌ای
- Run 46120261422 commit `8add0052daf5ada0d999869a375701de1c3450fe`، MariaDB 11.4.13 و exact A21 هر ۸۸۴ فایل. `CATALOG=0 BROWSER=0 PRINT=255`. چهار گروه واقعی (۵ تب کاتالوگ و پیش‌نویس Public در 390/1280) موفق: ساخت واقعی آیتم عضو منوی فعال، پنج مدل signed ACK، auth واقعی، ارتفاع ثابت، کاهش LIFO و بازیابی پیش‌نویس. تصاویر مرور شدند؛ هیچ سفارش یا اطلاعات به سیستم زنده ارسال نشد. PRINT به دلیل فرض اشتباه وجود footer_font_size در استاندارد و مقدار 1 رد شد؛ اعتبارسنجی محصول درست عمل کرد. شواهد `SOKNA-A21-GROUPED-REAL-QA-EVIDENCE.zip`، SHA256 `a5235c8b3c1b7fe87514c181a56320deae01b6a21a5d7969f5350ad597d3dc8a`، artifact 15253591748.
- Run 46121250292 commit `4508e9f16ae470d18bdda36903cd43e68e2f83e7`، نتیجه SUCCESS، exact A21 بدون تغییر محصول. فقط fixture چاپ fallback از base_font_size را رعایت کرد؛ ۱۲ کنترل نسخه جدید/مقدار مستقل/بقیه تنظیمات/قالب قبلی/فعال‌سازی/rollback برای مشتری و آماده‌سازی PASS؛ `PRINT=0 DASHBOARD=0`. قطع heartbeat در MariaDB مستقل، حفظ پنج KPI واقعی و اتصال مجدد signed در مرورگر PASS؛ شواهد `SOKNA-A21-FOLLOWUP-REAL-QA-EVIDENCE.zip`، SHA256 `8fbc0622813da4f83d4471e8e37d7ad23061c7e4a2dfc4134ce4a473da989d94`، artifact 15253837946.
- Run 46121577228 commit `efa098b253227ed6c6c5a043778c26b84bddc7bc`: دسته واقعی مالی/منو با ۲۳ تسویه و برگشت و روش پرداخت، اسناد تاریخی، تصاویر synthetic از مسیر اصلی واردسازی و انتشار signed، تست موبایل و دسکتاپ. در زمان ثبت در جریان. پس از نتیجه نهایی به‌روز شود. هیچ گیت نصب/انتشار جدید هنوز انجام نشده است.

**نقطه ادامه:** نتیجه run 46121577228 را مستقیماً دریافت کن. آزمون کاتالوگ/پیش‌نویس/ذخیره قالب/داشبورد را تکرار نکن مگر تغییر وابسته. پس از رفع هر خطای واقعی و پذیرش شکاف‌های ضروری، سراغ کارخانه استاندارد و گیت exact package برو. هیچ ادعای release یا نصب پیش از شواهد همان بسته.

## آخرین نقطه معتبر — ۲۸ نوامبر، A21
نتایج واقعی تکمیلی مالی/منو به جدول دفتر ۲۱ پرونده افزوده شد؛ run 46122131612 موفق، بدون تغییر محصول. از تکرار آزمون‌های پذیرفته‌شده اجتناب شود. کارخانه run 46122453416 فعال: چهار بسته 231gl/35jc ساخته شدند؛ build، Local clean web، Public clean و شش ارتقای Public موفق؛ چهار native Local باقی. نقطه ادامه: نتیجه همین run و receipt aggregation. فایل‌های QA-only تا مجوز همان هش نصب نشوند. پس از گیت، سطح مجوز و حدود نسخه مبدأ را صریح گزارش کن. Local clean web نیازمند runtime نصب‌شده است، نه نصاب Windows مستقل؛ تست Android/LAN/Push/چاپ فیزیکی هنوز میدانی است.

- ادامه آخر: فقط run 46122947853 را بررسی کن؛ run اولیه 46122453416 ده رسید موفق دارد، دو سناریوی fault برای schema برابر نیازمند اصلاح harness بودند. run 46122787227 خطای کامپایل harness داشت، اکنون نام متغیر اصلاح شده. محصول و چهار بسته دقیق تغییر نکرده‌اند. `SOKNA-A21-EXACT-FACTORY-CANDIDATES-QA-ONLY.zip` و `SOKNA-A21-FACTORY-QUALIFICATION-PARTIAL-EVIDENCE.zip` حفظ شده‌اند. در صورت موفقیت run تکمیلی، ابتدا رسید نهایی همان چهار hash را احراز و سپس بسته‌های کنترل‌شده تحویل بده؛ در غیر این صورت فقط علت واقعی همان آزمون را ثبت کن. تکرار آزمون‌های قبلی یا ساخت نسخه تازه بی‌دلیل ممنوع.

## نتیجه نهایی معتبر — تحویل 231gl/35jc
گیت تکمیلی 46122947853 هر دو سناریوی recovery و delivery را پذیرفت. رسید دقیق `SOKNA-A21-DELIVERY-RECEIPT.json` و `SOKNA-A21-FACTORY-FINAL-EVIDENCE.zip`، بسته یکجای `SOKNA-A21-231GL-35JC-CONTROLLED-DELIVERY.zip` با SHA256 `68461c32298c61ceb302a86e417452bacb2ba8ae7b4e596bead29393f8232a55`. تحویل کنترل‌شده مجاز، پذیرش میزبان واقعی و نصب خودکار ممنوع. از بسته QA-only یا نسخه قدیمی استفاده نشود. Local clean فقط web با runtime واجد شرایط؛ Public clean مسیر/DB جدا. در صورت روشن بودن کافه و درخواست مالک، چک‌لیست میدانی را یکجا و با ثبت نسخه/backup/preflight اجرا کن. وضعیت پرونده‌ها طبق جدول دفتر، نه ادعای اختتام ۲۱/۲۱.


# تطبیق ضروریات ۲۷ نوامبر با پذیرش A21 — ۲۸ نوامبر ۲۰۲۶

مبنای تحویل کنترل‌شده: Local 231gl / Public 35jc. سورس A21 ثابت، SHA256 `a1740cb594053c85c810f1641aeba0024cc3636ffab90b994c26935018ee75f1`. هیچ تغییر محصول، نسخه، موتور نصب، انتشار تازه یا دسترسی به سیستم واقعی کافه/خانه در این دسته انجام نشد. مجوز تحویل همان رسید نهایی 46122947853 و شروط backup/preflight است؛ رسیدهای تکمیلی QA مجوز جدید نیستند.

## ۱۳ ضرورت دیروز (مرجع RELEASE-PRIORITY-33-FA.md)

| پرونده | نتیجه تطبیق شاهد | باقی‌مانده |
|---|---|---|
| SYS-L519 | پذیرش فنی: 46035057016 مرورگر احرازشده، پاسخ‌های ناقص مستقل با fixture، جلوگیری از فعال شدن عملیات | شاهد واقعی سناریوی پاسخ ناقص همان قرارداد؛ نه ادعای خطای واقعی همه سرویس‌ها |
| SYS-L520 | پذیرش فنی: 46035057016 کنترل هش و نسخه و انصراف؛ 46122453416/46122947853 اجرای native واقعی بسته دقیق | پذیرش میزبان کافه جدا |
| SYS-L521 | پذیرش فنی: 46035057016 پاسخ دیررس و readback غلط/ناقص؛ 46047859562 و 46122947853 بازیابی native بعد از قطع نصب | پذیرش میدانی جدا |
| SYS-L523 | جزئی: 46051883882، 46061159826، 46064469872 قطع/نتیجه نامعلوم تراکنش restore، حفظ داده و رسانه و قرنطینه، retry امن | شاهد مستقل Windows CLI برای business restore با توقف سرویس‌ها؛ rollback نصب جایگزین این شاهد نیست |
| SYS-L524 | پذیرش فنی: 46053021698 peer واقعی در دسترس/خارج دسترس، fence و هویت مستقل، عدم ACK کاذب | میزبان عملیاتی جدا |
| SYS-L544 | جزئی: 46064469872 reconciliation مقصد خالی و seed، حفظ فایل‌ها و نتیجه committed/rollback | همان شاهد مشترک Windows/CLI پرونده 523؛ تکرار DB پذیرفته لازم نیست |
| SYS-L545 | پذیرش فنی: 46035057016، 46025224471 و 46064469872 بازیابی مثبت/منفی و multipart واقعی | دامنه Windows مشترک 523/544 جدا |
| SYS-L546 | پذیرش فنی: همان گیت‌ها، ciphertext خراب، مسیر خطا و recovery | دامنه Windows مشترک جدا |
| HALL-20261126-DISCOUNT-UI-02 | پذیرش فنی در دامنه آزموده: 46048827841 اسناد/اصلاحیه/حسابرسی restore واقعی و replay؛ 46061309391 signed peer قدیم/جدید و pending مرورگر، بدون POST تکراری | پذیرش میدانی و ترکیب نسخه آزمون‌نشده ادعا نمی‌شود |
| FIN-L220 | پذیرش فنی روی بایت بسته تحویلی: 46124830652 چهار گروه مالی واقعی و ۷ ردیف ثبت‌شده، تاریخ صریح/آتی/اکنون، فیلتر نامعتبر و تاریخ هزینه | فرم‌های خارج از دامنه آزمون ادعا نمی‌شود |
| REP-L281 | پذیرش فنی: 46054915113 نقش API/خروجی workbook؛ 46124830652 هشت ترکیب واقعی نقش و میزبان، کنترل نمایش و خروجی | گسترش مجوز انجام نشد |
| ADM-L454 | پذیرش فنی: 46033365859 چهار race واقعی guest/staff؛ relay job 140688352310 در 46052903856 موفق، peer در 46053021698 موفق | بدون تغییر منطق race |
| GUEST-L346 | جزئی: 46022644947 گروه‌های unlink failure/lock/reupload موفق، شکست iframe مستقل؛ 46064469872 حفظ رسانه در restore | شاهد مستقل قطع ناگهانی فرایند cleanup، نه فقط unlink failure |

نتیجه: ۱۰ معیار فنی در دامنه شواهد پذیرفته، ۳ جزئی (دو گروه اجرایی مشترک). این طبقه‌بندی به معنای مختومه بودن سراسری ۱۰ پرونده یا محاسبه دوباره کل بک‌لاگ نیست. ۸ مورد میدانی و ۱۲ مورد غیرمسدودکننده سند دیروز همچنان طبق همان سند؛ از شمارش تکراری بین دو دفتر خودداری شود. عدد کل تاریخی ۲۰۲/۳۳/۲ مربوط به CC32B است، نه امروز؛ شمار جدید کل تا تطبیق دفتر معتبر per-ID اعلام نشود.

## تکمیل شکاف‌های امروز
- 46124830652: چهار هش دقیق کنترل شد؛ FINANCE=0 VERIFY=0 REPORTS=0 REPRINT=0؛ UI=1 به علت selector/مسیر اشتباه تست. ۱۴ صفحه/ترکیب واقعی سربرگ و راهنما، عدم overflow، دو فلش اتصال؛ چاپ مجدد دستی یک job واقعی و replay بدون job دوم، تنظیم چاپ خودکار آماده‌سازی خاموش ماند. artifact 15255477382.
- 46125140528: چهار گروه Local/Public در 390/1280، مودال آرشیو آیتم/دسته با دو مرحله انصراف بدون POST تغییر یا alert مرورگر، فلش مستقل قالب چاپ، help صفحه مشترکین؛ موفق. artifact 15255775105. تصویر یکی از مودال‌های دسکتاپ لبه بالایی نزدیک سقف viewport است؛ در fixture با scroll reset بازتولید نشد. فقط کنترل بصری متمرکز 10 باقی؛ نه نقص قطعی یا نیاز به تغییر نسخه. پذیرش رفتاری 11 مستقل است.
- 46124878781: نصب تمیز وب دقیق 231gl روی Windows disposable، HTTP setup و MariaDB واقعی، 93 migration و رد تکرار؛ موفق. artifact 15254684447. طبق تصمیم صریح مالک CP78 مورخ 26 نوامبر، EXE مستقل جدید Web از دامنه حذف شده؛ Prerequisites Setup + Windows Services Setup مستقل، سپس Local Clean Web ZIP و Browser Setup. آزمون وب جایگزین پذیرش مجدد نصب اجزای زیرساخت از صفر یا میزبان کافه نیست؛ runtime_lock_qualified=false در رسید clean.
- 46125232773: ارتقای واقعی 231gk -> 231gl با panel استاندارد Windows و DB، COMMITTED و replay موفق. تنظیم `printing.quick.auto_direct=1` و `printing.quick.auto_preparation=0` قبل/بعد یکسان. artifact 15255680815، physical_print_tested=false.
- نتیجه دفتر ۲۱ مورد: 17 QA-PASS در دامنه آزمون نرم‌افزار (01,02,03,04,05,06,07,08,09,11,12,13,14,15,16,17,18)، 1 PARTIAL-QA (10)، 3 FIELD-PENDING (19,20,21)؛ چاپ فیزیکی 04/13 نیز جدا باقی. هیچ CLOSED میدانی بدون شاهد.

## بسته‌ها و شواهد
| فایل | SHA256 |
|---|---|
| Local update 231gl | a0763360131c6e948bd3bff2acdac41afa657a8a1eef336b3ed9de9537092202 |
| Local clean web 231gl | 707e64815c039224af1a8be6a55f89932e482f004c15a6a46913b41bfad1fa10 |
| Public update 35jc | 7d7bd5b6943a5c860ca7fb7b750d1268540630f9fce27ccf5a559359674b61a2 |
| Public clean 35jc | 641e70ebc45da13eaf538f93cdd7a50567b75109135b24b8fc7573b0349e5402 |
| SOKNA-A21-ESSENTIAL-GAPS-EVIDENCE.zip | c6f356a3d6634e9e19fa3867428f11e625bc8f60d928234f2e056a4af51e3123 |
| SOKNA-A21-ESSENTIAL-UI-FINAL-EVIDENCE.zip | 74c4fc85dc899ff0a1435e13bcde6a516058941287f71afc1f4c80d93e471357 |
| SOKNA-A21-NATIVE-CLEAN-WINDOWS-RECEIPT.zip | fbe49a77ca02fdb297f87bdcb2645a05479bb179006542a0efa360ef69d91381 |
| SOKNA-A21-PRINT-PREFERENCE-AFTER-UPDATE-RECEIPT.zip | 4a4199dd636521ae5bf41cd52cbfe361c8adb2c4c5f3b8e22a4d260d5b38d017 |

شاخه QA آخرین commit `6f516489937c6f3ee4b5b274de19c97b438dc0ec`. تغییرات فقط آزمون‌ها. شکست workflow جانبی sokna-r268-candidate-attribution مستقل از گیت‌های بالا؛ نتیجه آن PASS اعلام نشده. مسیر ادامه فقط شکاف‌های مستقل مشخص شده و سپس پذیرش یکجای میدانی؛ ساخت نسخه جدید بدون نقص اثبات‌شده ممنوع.

## نتیجه نهایی دسته ضروریات — A21 بدون تغییر سورس و بسته، ۲۸ نوامبر ۲۰۲۶
- 46126805031 job 140923089521: `UI=0`، ۱۲ کنترل واقعی مودال آرشیو آیتم/دسته، ردیف اول و آخر، 360×640، 390×844، 1280×900؛ کنترل ابعاد، داخل viewport و hit-test هر دو دکمه و تصاویر مرور شده. scroll صفحه در ثبت هندسه صفر است؛ پذیرش موقعیت‌های اسکرول عمومی از این آزمون ادعا نمی‌شود. این run در کل failure بود به علت media harness و Windows harness؛ نتیجه مستقل UI معتبر است. شواهد `SOKNA-A21-MODAL-GEOMETRY-EVIDENCE.zip` SHA256 `e969dc4371139a26061cdccd8926ef1bfd097b0572cee444c272ce5c42d3f014`، artifact 15256310484.
- 46126999449 job 140923690273، SUCCESS: قطع واقعی فرایند PHP آزمایشی قبل/بعد از commit در MariaDB 11.4؛ وضعیت signaled/termsig=9 در هر دو؛ فایل‌های آرشیوی در مرز محفوظ، DB قبل rollback و بعد pending معتبر، ادامه cleanup و ثبت done، هش سه مسیر تصویر فعال و ردیف فعال بدون تغییر. شاهد `SOKNA-A21-MEDIA-INTERRUPTION-EVIDENCE.zip` SHA256 `54e4c32c097d50c7b196154d44f1fb3aad137652f9a552d0fc89ac670a16cba5`، artifact 15256560267. شکست پیشین فقط انتظار نادرست کد خروج child در harness بود، نه تغییر محصول.
- 46127057760 job 140923874734، SUCCESS: Windows واقعی، نصب منبع و دو مقصد مستقل آزمایشی، توقف Apache و کنترل سایر نویسنده‌ها، backup رمزنگاری‌شده واقعی و تسویه ثبت‌شده؛ CLI اصلی در حالت rollback بازگشت seed/قرنطینه رسانه را انجام داد، و در حالت committed با کد target_not_empty و exit 1 رد کرد؛ بدون تأیید توقف سرویس‌ها exit 2؛ داده‌های تجاری مقصد و منبع، هر دو درخت رسانه و backup مطابق شاهد باقی ماندند. نتیجه نامعلوم تراکنش با fault injection کنترل‌شده روی PDO واقعی (نه ادعای قطع واقعی برق ویندوز). شکست‌های قبلی: مسیر فایل harness، تشخیص legacy در مقصد تو‌در‌تو، انتظار کد خطای نادرست؛ فقط harness اصلاح شد. شاهد `SOKNA-A21-WINDOWS-CLI-RECOVERY-EVIDENCE.zip` SHA256 `d970719d408ec85ea294ecbc7cf393170dd9599a896863aaacba4ada4462387a`، artifact 15256275849.
- جمع‌بندی جایگزین وضعیت‌های قدیمی: ۱۳/۱۳ ضروریات نرم‌افزاری دیروز در معیارهای آزموده QA-PASS، ۱۸/۲۱ امروز QA-PASS نرم‌افزاری، صفر شکاف نرم‌افزاری مشخص‌شده در این دو دسته؛ ۱۹–۲۱ میدانی و چاپ فیزیکی ۰۴/۱۳ و پذیرش نصب واقعی باقی. ۸ میدانی و ۱۲ غیرمسدودکننده فهرست دیروز به معنای ۲۰ مورد جدید مجزا نیستند. عدم ادعای اختتام جامع بک‌لاگ. برای مورد ۱۰، شاهد کاتالوگ و مودال واقعی تکمیل شد؛ تراکم انتخاب‌گر حساب دارای شاهد fixture قبلی A15، نه آزمون تعاملی تازه همین گیت. نسخه‌های 231gl و 35jc همان بایت‌های تحویل قبلی و رسید 46122947853 را دارند؛ هیچ محصول/موتور/بسته تازه‌ای تغییر یا منتشر نشد. نصب واقعی فقط پس از preflight و backup و تأیید مالک. نصاب مستقل Web طبق CP78 خارج از دامنه؛ پذیرش runtime/prerequisites از صفر جداست.


---

# نقطه ادامه معتبر — A23-33 (۲۸ نوامبر ۲۰۲۶)

- مرجع `SOKNA-A23-33-RECOVERY-CURRENT-FA.md`. A23-31 run 46160238030 SUCCESS، native Windows واقعی VerifyOnly سه مبدأ تاریخی 231fw/231gk/231gl بر ZIP ثابت 231gm؛ Stage هر سه `RELEASE_SET_NOT_INSTALLABLE_STAGE_FORBIDDEN`، عدم ایجاد sequence/stage/operation. منفی پذیرفته، نصب مثبت باز. برای مثبت قرارداد رسمی qualification، بدون دستکاری engine/flags بی‌شاهد.
- A23-32 run 46160330850 هر دو route واقعی: managed commit 35jd و 13 migration با فایل قدیمی owner موفق و fence برداشته شد. اثبات critical نقص تحویل مرکب، نه پذیرش محصول. شش pin و گیت مستقل عملیاتی قبل traffic الزامی. A23-33 audit مستقل 16/16 کنترل (2 مثبت cold QA، 2 رد واقعی، 12 رد مصنوعی)؛ صرفاً receipt validation، runtime/installer نیست.
- سورس A23-23 و پنج ZIP A23-29 ثابت، نه انتشار نه تغییر main/engine/canonical یا محیط عملیاتی. 231gl/35jc ثابت. Local positive admission/activation، independent owner operator، سایر originها و field/installer/ACL/restore رسمی/آموزش/final factory باز. شواهد کامل و SHA و مسیر ادامه در گزارش.

---

# نقطه ادامه معتبر — A23-36 (۲۸ نوامبر ۲۰۲۶)

- مرجع `SOKNA-A23-36-RECOVERY-CURRENT-FA.md` و قرارداد `SOKNA-A23-36-PUBLIC-OWNER-FIELD-CONTRACT-FA.md`. A23-34 run 46160949748 هر 5 job SUCCESS: 231fw/231gk/231gl → 231gm COMMITTED واقعی native Windows + MariaDB و مستقل backup/restore، دو fault GL APACHE_STOPPED و POINTER_SWITCHED بازگشت سالم. مشتق خصوصی runner outer `3413458d12fe45029988b3edcf374c9cdfc59585c199938b47fd13668b0398a5` با qualification تاریخی core ثابت A21 و inner web همان frozen، نه outer قرنطینه، نه تحویل؛ فقط receiptها آپلود شدند. final outer/تحویل مجاز هنوز باز.
- A23-35 run 46161020558 هر دو route SUCCESS: cold owner transaction QA-only با backup proof/lock/pins/pre-DDL، رد گیت‌های ناقص و ادامه idempotent پس از قطع تزریق‌شده rename قبل receipt. A23-36 run 46161272021 SUCCESS همان webroot واقعی Apache 200/403/200، توقف سرویس و گیت مستقل بیرونی، verify شش pin و 13 migrations پیش از reopen. قابلیت هاست واقعی و ابزار مستقل operator هنوز احراز نشده.
- سورس A23-23 و پنج ZIP A23-29 ثابت. 231gl/35jc قبلی ثابت. نه انتشار، نه تغییر engine/canonical/main یا میزبان. گیت نهایی Local exact، Public سایر مبادی و owner عملیاتی، Windows installer/ACL، مسیر رسمی staged restore، field و آموزش و final delivery باقی. شواهد هش‌دار و مسیر دقیق در گزارش. 


---

# نقطه ادامه معتبر — A23-37 (۲۸ نوامبر ۲۰۲۶)

- مرجع `SOKNA-A23-37-RECOVERY-CURRENT-FA.md` و `SOKNA-A23-37-PUBLIC-MATRIX-RECEIPT.json`. 6/6 مسیر تاریخی باقی‌مانده Public موفق: run 46161851449 چهار PASS (35iy/35jb هر دو route) و دو FAIL صرفاً harness قدیمی 35ip؛ run 46161931975 دو PASS 35ip پس از اصلاح فقط harness. با A23-30، 8/8 origin/route Public روی frozen دقیق A23-29، independent backup restore، حفظ ستون/ردیف قبلی، owner مستقل cold و شش pin، 259 clean parity، 13 migration. prerequisite قبلی repair 35ip و chain fixture واقعی؛ نه host field.
- Windows Public ACL هنوز باز: کنترل mode در Windows در PublicMaintenanceStorage اجرا نمی‌شود، A23-25 ابزار مسدود. Native Local SCM/ACL قبلی را با Public Windows اشتباه نکن. Inno سورس بررسی شد، علت exit1 A23-27 قطعی نیست.
- سورس A23-23، پنج ZIP A23-29 و تحویل قبلی ثابت. نه انتشار و نه تغییر موتور/میزبان. گیت final outer Local و مسیر عملیاتی مالک Public، Windows installer/ACL، staged restore رسمی، field و آموزش باقی؛ 8/8 Public و 5/5 Local آزمایشگاهی تکرار نشود.


---

# نقطه ادامه معتبر — A23-39 (۲۸ نوامبر ۲۰۲۶)

- مرجع `SOKNA-A23-39-RECOVERY-CURRENT-FA.md` و receipt `SOKNA-A23-39-FINAL-SCOPE-AUDIT-RECEIPT.json`. A23-38 run 46162652818 SUCCESS، exact Windows Clean Web 231gm با سه پیش‌نیاز پین‌شده و setup HTTP واقعی، 93 migrations و رد نصب تکراری. SHA شاهد `5c924a9a76a3953f69cf2d0ddd85c8daca349a7a47e4fe1266dae4b19f044724`. runtime_lock_qualified=false؛ نه EXE یا میزبان واقعی.
- A23-39 تطبیق شواهد 72/72 PASS فقط audit، نه نصب؛ source و frozen و receiptهای 5 Local/8 Public/clean/gate و scope installer بررسی شدند. هر دو Clean Web در دامنه آزمایشگاهی پذیرفته. گیت نهایی Local outer و ابزار عملیاتی مستقل Public، EXE/Windows Public ACL و میدان باز. نه تغییر محصول/engine/main/canonical/بودجه/میزبان و نه انتشار. PASSهای قبلی تکرار نشوند.
- ادامه: final controlled outer با قرارداد واقعی کارخانه و گیت بایت نهایی، مسیر مستقل عملیاتی Public با quiet/backup/6 pins، official installer و field. A23-23 آخرین سورس، A23-29 آخرین ZIP ثابت، A23-39 checkpoint. factory_accepted=false، delivery_authorized=false، production_authorized=false.


---

# سکنا — نقطه ادامه A23-41 | ۲۸ نوامبر ۲۰۲۶

## A23-40 — گیت کارخانه فایل نهایی Local Universal: پذیرفته
- Workflow `.github/workflows/sokna-a23-40-local-final-exact-gate.yml`؛ ابتدا commit `b8cf0023fc165db931cc284cc23c284a29d28b3d` run 46163839361 خطای YAML و بدون Job، اصلاح `0a72be8d8a07d251ebbf5d255e8a46421ead1830` run 46163904054 خطای مسیر `delivery/a2334-factory-receipt.json` داخل artifact پیش از ساخت/نصب؛ اصلاح نهایی `12cf80c7838a5f0354c37b9a8d48cefac0bb4c0c` run **46164105504 SUCCESS**. هیچ تغییر سورس محصول، هسته native یا بایت‌های inner web برای این رفع harness انجام نشد.
- ساخت final controlled Local با همان قرارداد تاریخی A21/CC54 (صلاحیت مؤلفه ثابت f38c20083068e540d593876a2c527c51e0157f92) و پنج receipt مثبت A23-34 روی inner web دقیق. outer جدید `db88cc47b02b2cfdac240738f175735cbb44e9c1fb3b826aca8f0228a73c088c`، inner `b136b53e1e99d3dde0cbcc6139008b831bea73bdc2e51dd32e027a091c03c81c`، 627 فایل، 93 مهاجرت ثابت. status controlled field acceptance pending، qualification scope تاریخی مؤلفه + آزمون‌های exact و final gate، نه پذیرش میدان. نام بسته `SOKNA-LOCAL-231GM-CONTROLLED-UPDATE.zip`. A23-29 قرنطینه و A23-34 ورودی خصوصی تغییر نکردند. مجوز انتشار مشترک صادر نشده است.
- هر 5 job Windows و final-gate مستقل موفق: R307/231fw (83→93)، GK/231gk و GL/231gl (93→93) واقعی panel، COMMITTED و replay و پشتیبان/restore مستقل؛ GL APACHE_STOPPED و POINTER_SWITCHED به RECOVERED_TO_PREVIOUS_SLOT با ledger 93. هر پنج روی exact outer یکسان، نه بازاستفاده ادعایی receipt خصوصی. final-gate job 141039091761، receipt `PASS_EXACT_LOCAL_CONTROLLED_OPERATOR_FACTORY_GATE`, `local_factory_accepted=true`, `combined_delivery_authorized=false`, `production_host_accepted=false`, `automatic_deployment_authorized=false`. هیچ نصب میدان، انتشار یا تعمیم به Maintenance ناشناخته مجاز نیست. **دیگر final exact Local را تکرار نکن مگر بایت یا محدوده تغییر کند.**
- آرشیو کارخانه `SOKNA-A23-40-LOCAL-FINAL-FACTORY-GATE.zip` artifact 15271665278 SHA256 `11b667d45f3aea63cdeec5855791ba60cf527f47c63e203ba1503fc9ababb1b1`. فقط محل نگهداری کنترل‌شده Library/Drive؛ برای نصب به کاربر تحویل نشده. شامل بسته نهایی و رسید مستقل. رسید اصل `SOKNA-A23-40-LOCAL-FINAL-GATE-RECEIPT.json`. SHA/CRC outer و inner و SHA هر 5 receipt اصل نسبت به receipt نهایی تطبیق شد.

| شاهد native | artifact / job | SHA256 |
|---|---|---|
| SOKNA-A23-40-NATIVE-R307-NONE-EVIDENCE.zip | 15269739963 / 141037706808 | 4e27b7d1b7dfcf81f25a5fb253ff5d91bbeabeac651e453be7ba0b7d54f2ad47 |
| SOKNA-A23-40-NATIVE-GK-NONE-EVIDENCE.zip | 15271365543 / 141037706685 | e132acf1928a85442115f5fedfb18f48d8a7a3f414b44cf83ce816cbcbbb493c |
| SOKNA-A23-40-NATIVE-GL-NONE-EVIDENCE.zip | 15271205464 / 141037706933 | 509786e296e1a2b3099cf819defcaf9a6225523ce8a75c535ae9051524752840 |
| SOKNA-A23-40-NATIVE-GL-APACHE-STOPPED-EVIDENCE.zip | 15271195827 / 141037706967 | 9584ee4ecc2c2c0200b103031de0584f060441ebddd6172b88c02d5c66e4e065 |
| SOKNA-A23-40-NATIVE-GL-POINTER-SWITCHED-EVIDENCE.zip | 15270414276 / 141037706914 | 71762f2fc9c7e80474b7f5b72bc072492c2722f232a9e25f26854c6298172602 |

## A23-41 — ابزار مستقل فقط‌خواندنی Public
- ابزار `qa/a23-41/public-owner-readback.php` commit اولیه `9e9f9810eea5aae24a3a8e7db90cba7b8829ee18`؛ run 46164072740 FAILURE خطای parse PHP کلمه رزروشده NEW، بدون تغییر فایل محصول. اصلاح ثابت `b8f533597a1067990884ca82e0af6f0e37c63930`؛ workflow `.github/workflows/sokna-a23-41-owner-readback.yml` commit نهایی `01a15df7d33ee33cdbc8dcbc98bf2a54a14f3d39` run **46164220868** job 141038059823 SUCCESS. شاهد اصل `SOKNA-A23-41-PUBLIC-OWNER-READBACK-EVIDENCE.zip` artifact 15270589756 SHA `1f4f3602b404e8334278ba35dade76feea6fff38fceeeb5e36fcc61fd34afbd5` و شاهد شکست `SOKNA-A23-41-INITIAL-FAILURE-EVIDENCE.zip` artifact 15270712767 SHA `6552abbfbd63c0269aa3103d6ea8e0d1d48e851ba7c366d29a0e839185cc17fc`.
- فایل دقیق `A23-41-PUBLIC-OWNER-READBACK.php` SHA `f57501d934b672d0487dffb92d3022fc1bf0380c3b145e9dbc1237058ec2d5ea`، PHP lint محلی و CI PASS. فقط PHP CLI Linux خارج webroot، SHA دو ZIP، canonical paths، همه 259 فایل، six pins، shared lock، native readback و actual DB READ ONLY + migration physical verification، رد authority transition معلق. ابزار هیچ stage/activate/commit/SQL DDL/host write/traffic reopen ندارد. روی همان actual Apache 35jc→35jd، سه receipt اصل pending owner required (12 migrations, old owner)، pending owner applied (12, six pins)، terminal (13, six pins) و negative terminal with old owner رد؛ state/config/install lock readback ثابت در مرز owner. Apache واقعی 200→403→200؛ عملیات مستقل تغییر فایل هنوز توسط harness آزمایشگاهی A23-35 انجام شد، نه این ابزار فقط‌خواندنی. هیچ ادعای احراز توقف/backup واقعی یا مجوز بازگشایی خودکار. `SOKNA-A23-41-PUBLIC-OWNER-READBACK-CONTRACT-FA.md` دامنه و شرایط را ثبت می‌کند.

## باقی‌مانده و اولویت مرحله بعد
1. Local Universal final factory accepted؛ Local Clean Web Linux/Windows exact پذیرفته، پیش‌نیازهای مشخص. **کارخانه Local را دوباره نساز و آزمون‌های موفقش را تکرار نکن.** فایل نهایی Local در آرشیو A23-40 و receipt مستقل آماده جمع در تحویل مشترک پس از رفع موانع است؛ پذیرش میدان و verified installed host preflight باقی است. نسخه جدید عملیاتی هنوز منتشر نشده.
2. Public: ماتریس 8/8 frozen و Clean آزمایشگاهی پذیرفته. ابزار readback A23-41 تکمیل؛ ابزار اجرایی مستقل مالک برای محیط واقعی هنوز فقط QA proof دارد. لازم است قرارداد اپراتور مستقل با verified backup و توقف/drain واقعی و receipt نهایی به نسخه قابل تحویل تبدیل شود؛ بدون web endpoint و بدون تغییر engine یا سایر protected. نهایی کردن provenance/بسته Public و receipt exact همان بایت‌ها؛ اگر بایت‌های نهایی عوض شوند، فقط گیت لازم برای تغییر انجام شود، نه تکرار بی‌دلیل ماتریس گذشته. A23-32 نقص managed-only را اثبات کرده و نباید با سلامت HTTP تنها منتشر شود. میزبان واقعی هنوز در اختیار نیست.
3. EXE Windows Services 1.1.26 و ACL NTFS Public از قبل باز؛ علت قطعی silent failure اثبات نشده، A23-25 منع ابزار دور زده نشود. از آزمون‌های کور نصاب قبلی خودداری. staged historical recovery رسمی و field DNS/TLS/OPcache/QR/PWA و مستندات آموزشی جدا باقی هستند. محدودیت محصول را بدون مجوز مالک تغییر نده.
4. source A23-23 SHA `a632310a446fb1036c72896a6f9816a250be35a378771cf2070b84378abc6810`؛ frozen A23-29 outer `53883ee4d5449be10ff4b171b1ccea7a15f5b382c71ded28b35fa2c8beadc032` هر دو تطبیق مجدد. Local final A23-40 مستقل؛ Public frozen ثابت. main/engine/canonical Emergency/host/device/budget settings untouched. صورتحساب مستقلاً احراز نشده. R268 attribution workflow جانبی همچنان FAIL؛ مستقل. انتشار مشترک و production_authorized=false. 231gl/35jc تحویل قبلی ثابت؛ وضعیت نصب میدان از support جدید احراز شود.

مراجع: https://github.com/mobaraki20/SoknaCafeV3/actions/runs/46164105504 ؛ https://github.com/mobaraki20/SoknaCafeV3/actions/runs/46164220868 ؛ Library `/Cafe/SOKNA-Workspace/QA-CURRENT/` ؛ Drive https://drive.google.com/drive/folders/1dPh1oXTtlvQdWkWAvOO4ZD00L5ndenma


---

# سکنا — نقطه ادامه A23-45 | ۲۸ نوامبر ۲۰۲۶

## A23-44/45 — تعیین دامنه مانع نصب رسمی Windows Services
- مرجع اصل انتشار `windows-services-v1.1.26` و RC `windows-services-v1.1.26-issue55-rc.1` هر دو commit `4c6e5dde946befc409b7ce7da1cfcf8e99a8da1d` و EXE یکسان SHA256 `c40f8cf57f3d1af9baa44473f818155f1244686776846ebaa355191fbae08a88`، 280257654 بایت. run اصلی `41169910298` موفق در ساخت و اعتبارسنجی باینری، planner، Maintenance-only 0.3.18 و Print rollback؛ release notes نصب کامل میدان را تأیید نمی‌کند. این بررسی اعتبار شواهد تاریخی است، نه آزمون جدید موفق نصب.
- Manifest دقیق Local final A23-40 `db88cc47b02b2cfdac240738f175735cbb44e9c1fb3b826aca8f0228a73c088c` حداقل Supervisor و Update Engine = 0.3.22. Windows Services 1.1.26 شامل Runtime 1.0.7، Print 6.2.10، Supervisor/Engine 0.3.18، Recovery 0.1.3؛ نصب این EXE به‌تنهایی شرط نسخه Local را تامین نمی‌کند. مسیر منبع تاریخی 0.3.18→0.3.22 موجود ولی زنجیره نصب تازه با exact EXE پذیرفته نشده. 0.3.26.5 QA-only (target binaries 0.3.26.0) با شواهد run 42806860062 از 0.3.22/23/24/25 مستقل پذیرفته آزمایشگاهی، نه انتشار یا مسیر مستقیم از 0.3.18. استفاده از نصاب قدیمی برای نصب موجود دارای Maintenance سازگار ضروری نیست؛ تنزل نسخه یا جایگزینی دستی ممنوع.
- A23-44 workflow `.github/workflows/sokna-a23-44-official-installer-ui-diagnostic.yml` commit `6a97477e8097d176dda1ccd6b23360b6bbb86150`، run `46166994538` job `141046628585` FAILURE، artifact `15272087504` SHA `abc0d3ab5215d63bed9a050993404341cca7e491e1cd0936aae1b163385338a4` CRC سالم. Windows Server 2022، exact EXE hash/PE، bootstrap extraction/elevation، Inno 6.7.1 administrative، پنجره واقعی فرزند `.tmp` در همان SessionId=2؛ 249 مشاهده فرایند، 248 مشاهده پنجره با عنوان «سکنا | نصب جدید». UIA root enumeration هیچ کنترل دکمه‌ای ثبت نکرد؛ 0 کلیک، timeout 180 ثانیه. `core_completed=false`, `shell_hashes_verified=false`, `lifecycle_completed=false`.
- A23-45 workflow `.github/workflows/sokna-a23-45-official-installer-window-readback.yml` commit `79b2b2eab2f8753259c9976a6a8234a5a1680eae`، run `46167332540` job `141047665038` FAILURE، artifact `15272142592` SHA `6a819618e379205b08a26285ac0af29c1f3158b39bb580e1e4404cb79669992e` CRC سالم. روش استاندارد UIA FromHandle روی شناسه پنجره واقعی و همان session، نام «سکنا | نصب جدید»، class=TWizardForm ثبت شد، اما هیچ دکمه‌ای قابل خواندن نبود، 0 کلیک، توقف محدود 40 ثانیه. همان سه flag false. هیچ تغییر elevation، desktop permission، ACL، RedirectionGuard، تنظیمات امنیتی یا نصاب. نتیجه: مانع اتوماسیون رابط جادوگر اثبات شده، نه علت قطعی داخلی یا خرابی نصب‌کننده. تکرار همان آزمایش‌های UI/Silent یا تلاش برای دورزدن مجوزها ممنوع؛ نیاز به محیط Windows تعاملی معتبر برای نصب سرویس‌ها، نه نصب سیستم‌عامل.
- قرارداد `SOKNA-A23-44-HOST-ADMISSION-CONTRACT-FA.md` SHA `163622167fc4409bc78500184100f93a7bb9d1b9f8251afd9e6f49085774668d`، جداکردن ارتقای نصب موجود از زنجیره fresh install و Public host gate. برای ارتقای موجود فقط One Support تازه، exact origin/identity/hash، native preflight و backup واقعی و نبود عملیات معلق و Maintenance سازگار؛ هیچ اقدام میدانی بدون اختیار. نصب تازه نیازمند قبولی زنجیره رسمی prerequisites + Services + Maintenance سازگار + setup/SCM. Public نیازمند مدیر میزبان، quiet window، full backup و restore مستقل، six pins، pre-DDL/terminal و مجوز reopen؛ NTFS Public همچنان BLOCKED A23-25، دور زده نشود.

## وضعیت جاری و اولویت ادامه
- **A23-40 Local Universal final factory پذیرفته؛ A23-38 Local Clean Web و A23-37 Public matrix 8/8 و A23-30 Public Clean پذیرفته آزمایشگاهی؛ A23-42 owner executor و A23-41 readback آزمایشگاهی؛ A23-43 شواهد تجمیعی 89/89، آرشیو `SOKNA-A23-43-CONSOLIDATED-FACTORY-ARCHIVE-NOT-INSTALL.zip` SHA `951306922f832c8d66cbd9258bdbde1f8c1f1d35cf7c928ae6b458f39221b147` ثابت. اینها آزمون جدید نیستند.**
- نصب کامل رسمی Windows Services، زنجیره fresh Maintenance، Public NTFS و احراز actual host هنوز باز؛ بازیابی تاریخی رسمی و field جدا. R268 workflow جانبی 46167331340 FAILURE حل‌نشده. اگر محیط تعاملی مجاز وجود ندارد، نتیجه BLOCKED ثبت شود و به آموزش/آماده‌سازی مستندات و پرونده‌های مستقل باقی‌مانده برگرد؛ نصب موجود را معطل آزمون تکراری نصاب قدیمی نکن، ولی انتشار مشترک بدون رفع گیت‌های واقعی مجاز نیست. برای نصب موجود گزارش تازه کافی برای ارزیابی است، نه لزوماً نصب مجدد Services. هیچ بسته QA را صرف تغییر اسم منتشر نکن.
- سورس A23-23 و بسته‌های A23-43 بدون تغییر؛ main/engine/canonical Emergency/host/device/budget settings unchanged. صورتحساب مستقلاً احراز نشده. `combined_delivery_authorized=false`, `production_authorized=false`. 231gl/35jc آخرین تحویل قبلی، نه نسخه مشاهده‌شده میدان. هیچ نصب یا انتشار جدیدی انجام نشد.

مراجع: https://github.com/mobaraki20/SoknaCafeV3/actions/runs/46166994538 ؛ https://github.com/mobaraki20/SoknaCafeV3/actions/runs/46167332540 ؛ https://github.com/mobaraki20/SoknaCafeV3/actions/runs/41169910298


---

# سکنا — تصمیم نهایی چرخه غیرمیدانی A23-46
۲۸ نوامبر ۲۰۲۶ | ادامه A23-45 | **HOLD انتشار مشترک؛ بدون بازسازی یا تکرار آزمون موفق**

## نتیجه واقعی
- Local Universal 231gm: گیت کارخانه فایل نهایی ۶/۶ (A23-40، run 46164105504)؛ نصب واقعی روی دستگاه مشخص هنوز پذیرفته نشده. نسخه داخلی نامزد `231gm-a23-qa-20261128`، بدون تغییر.
- Local Clean Web: Windows و Linux پذیرفته آزمایشگاهی؛ ۹۳ migration؛ این نتیجه نصب رسمی سرویس‌ها از صفر نیست.
- Public Universal 35jd: ۸/۸ مسیر آزمایشگاهی از چهار مبدأ با پیش‌نیازهای دقیق، شواهد کارخانه A23-43 پذیرفته. ابزار مستقل مالک A23-42 فقط در Linux/Apache/Routine/35jc آزمایش شده، نه تمام هشت مسیر. Public Clean دو layout پذیرفته آزمایشگاهی، ۱۳ migration. نامزدها QA-NOT-INSTALL باقی‌اند.
- هیچ آزمون نرم‌افزاری جدید در این مرحله اجرا نشده؛ صرفاً تطبیق سلامت آرشیو موجود و تصمیم تحویل. ۸۹ کنترل A23-43 قبلاً اجرا شده و شمار آزمون‌های جدید محسوب نمی‌شود. هیچ فایل محصول یا بسته داخلی بازسازی/تغییر نام داده نشده.

## حکم جداگانه هر مسیر
| مسیر | حکم | شرط دقیق رفع مانع |
|---|---|---|
| Local موجود | پذیرش کارخانه کامل؛ پذیرش میزبان باز | One Support تازه، هویت دقیق مبدأ 231fw/231gk/231gl، باینری/سرویس سازگار (حداقل Supervisor/Engine 0.3.22، نسخه کافی نیست)، پشتیبان قابل‌بازیابی، native preflight و بدون عملیات معلق؛ سپس تصمیم تحویل کنترل‌شده |
| Local نصب تازه | Web پذیرفته؛ زنجیره کامل مسدود | Windows موجود، پیش‌نیاز رسمی، اجرای تعاملی نصاب سرویس‌ها و Maintenance سازگار، رسید سلامت SCM و Web؛ 1.1.26 به‌تنهایی کافی نیست |
| Public موجود | ماتریس و انتقال مستقل آزمایشگاهی پذیرفته؛ انتشار عملیاتی باز | گزارش تازه، exact origin و شش protected pin، مدیر میزبان/CLI مجاز، توقف و drain همه writerها، پشتیبان مستقل فایل و DB و restore، metadata/ACL معتبر، pre-DDL و terminal readback، احراز sync؛ بدون بازگشایی خودکار |
| Public نصب تازه | دو layout آزمایشگاهی پذیرفته؛ انتشار باز | میزبان واقعی و پیش‌نیاز/امنیت/پذیرش نهایی؛ NTFS برای Public روی Windows پذیرفته نشده و محدودیت ابزار A23-25 دور زده نشود |

## تنها اطلاعاتی که اکنون برای تصمیم نصب موجود لازم است
۱. خروجی تازه One Support از سیستم مقصد (خانه یا کافه)، بدون ارسال رمز یا کلید جداگانه.
۲. خروجی تازه پشتیبانی Public همان محیط، با وضعیت نسخه و سلامت؛ نوع OS میزبان و امکان CLI و توقف نویسنده‌ها/پشتیبان و بازیابی توسط مدیر میزبان. این بررسی‌ها ابتدا فقط‌خواندنی‌اند؛ مجوز نصب نیستند.
۳. اگر هدف نصب تازه سرویس‌هاست، آزمون تعاملی واقعی EXE و زنجیره Maintenance در محیط غیرعملیاتی. برای بروزرسانی نصب موجود با Maintenance سازگار، اجرای مجدد 1.1.26 شرط نیست.

## موانع مستقل باقی‌مانده
- Windows Services 1.1.26: A23-24/27/44/45 تکمیل نصب را اثبات نکردند؛ UIA جادوگر کنترل قابل استفاده نداشت. علت قطعی silent failure ثابت نشده. تکرار همان روش و دورزدن محافظ‌ها ممنوع. حداقل 0.3.22 در Local؛ زنجیره 0.3.18→0.3.22→0.3.26 از صفر پذیرفته یکپارچه نیست.
- Public NTFS: BLOCKED؛ نتیجه Linux قابل تعمیم نیست. هیچ محدودیت دامنه محصول بدون اجازه مالک اعمال نشد.
- بازیابی تاریخی بین schemaها: A23-28 feasibility آزمایشگاهی است، نه روال رسمی قابل تحویل. R268 attribution: دو آرشیو اصلی با SHA ثبت‌شده پیدا نشده‌اند؛ جستجوی این مرحله نیز فقط manifest/SHA و اسناد را برگرداند. فایل جایگزین یا نسبت‌دادن مصنوعی ممنوع. R268 workflow جانبی حل‌نشده است.
- آزمون میدان DNS/TLS/OPcache/QR/PWA، چاپ فیزیکی و مستندات آموزشی جدا و ناقص‌اند. این گزارش اختتام کل بک‌لاگ یا ۱۷ راهنما نیست.

## حفظ شواهد
آرشیو A23-43 ثابت، SHA256 `951306922f832c8d66cbd9258bdbde1f8c1f1d35cf7c928ae6b458f39221b147`؛ CRC سالم. بایت‌های اعضا در `SOKNA-A23-46-RELEASE-DECISION.json` ثبت شده‌اند. رسید Local و Public هر دو combined_delivery_authorized=false و field acceptance منفی دارند. فایل‌های NOT-INSTALL صرفاً مرجع کارخانه‌اند، نه فایل نصب.

مرجع: `SOKNA-A23-40-LOCAL-FINAL-GATE-RECEIPT.json`، `SOKNA-A23-43-PUBLIC-FACTORY-GATE-RECEIPT.json`، `SOKNA-A23-44-HOST-ADMISSION-CONTRACT-FA.md`، `SOKNA-A23-45-RECOVERY-CURRENT-FA.md`.

**نقطه ادامه A23-46:** تا دریافت شاهد جدید یا رفع مانع واقعی، هیچ آزمون موفق/مسدود قبلی را تکرار نکن. فقط در صورت تغییر بایت یا دامنه، گیت مرتبط را اجرا کن. انتشار مشترک و production مجاز نیست؛ آخرین تحویل قبلی 231gl/35jc ثابت و وضعیت میدان امروز نامعلوم. main، موتور، canonical Emergency، میزبان و بودجه بدون تغییر؛ صورتحساب مستقلاً احراز نشده. هیچ Release یا نصب عملیاتی جدید انجام نشده است.


---

# سکنا — A23-47 | سازگاری Maintenance 0.3.27 و توقف تا شاهد میدانی
۲۸ نوامبر ۲۰۲۶ | ادامه A23-46

## شاهد جدید و اصلاح دامنه
- در گزارش گفت‌وگوی ۲۷ نوامبر، نصب Windows Services 1.1.27، Runtime 1.0.7، Print 6.2.11، Maintenance 0.3.27 و Local 231fw/Public 35jb گزارش شده بود؛ اصل گزارش تازه یا نام فایل دقیق در جستجو بازیابی نشد. این صرفاً سابقه گزارش‌شده است، نه مشاهده فعلی. 231gl/35jc تحویل قبلی A21 است و شاهد فعلی نصب این دو نداریم.
- انتشار GitHub `windows-services-v1.1.27-print-stop-rc.1` commit `c5c8076cd7eebd95297787d1c9945d95a780556f` پیش‌انتشار UAT، EXE SHA256 `1e4aa93fd5a53036fa91085f74bceebf24fdb68a8f82b0d406256a47d3ead5f4`؛ Manifest دقیق شامل Runtime 1.0.7، Print 6.2.11، Maintenance Supervisor/Engine 0.3.18 و Recovery 0.1.3 است. نسخه نصاب Windows Services به معنی نسخه واقعی Maintenance نیست. 1.1.26 آخرین مرجع رسمی پیشین بررسی‌شده؛ 1.1.27 نیز به‌تنهایی حداقل 0.3.22 بسته Local را تأمین نمی‌کند. برای نصب موجود با Maintenance سازگار، اجرای مجدد EXE قدیمی لازم نیست.
- پیش‌انتشار `sokna-maintenance-0327-r125-compat-qa-20261110` commit `d4bf92845de03dbf781510deb34d313fe7b09724`، EXE SHA `cd55273e84cba349cc59fc260a7457f720f3b2756277ad4f404868e598dd5`، run `42870528935` موفق؛ پیش‌انتشار Universal `sokna-maintenance-universal-0327-bridge-qa-20261111` commit `150e26750e8d91da653863077f8488f66bb9c9c1`، EXE SHA `a2f5344fea64bf1149fb9eba10bda74e70cebbcc1ff8d54faa06ebf831d1036d`، run `42911092583` هر سه job موفق. هر دو QA-only و نه مجوز میدان. درخت مستقیم 89 فایل `windows/maintenance/src/` در دو commit 0.3.27 کاملاً یکسان است؛ با f38c20083068e540d593876a2c527c51e0157f92 چهار اختلاف دارد: `MaintenanceIdentityVersionProof.cs` و سه csproj Core/Supervisor/UpdateEngine. تغییر عملکردی مربوط به احراز رسیدهای مستقل Maintenance است؛ سه فایل نسخه تغییر کرده‌اند. به همین دلیل دامنه جدید A23-47 تکرار بی‌دلیل A23-40 نیست.

## A23-47 — آزمون هدفمند موفق
- Workflow `.github/workflows/sokna-a23-47-local-maintenance-0327.yml` commit `b5708a9734b4b33bc628bb570c53fa60987e120e`، run **46170917204 SUCCESS**، job 141058910354. همان بسته نهایی A23-40 با SHA `db88cc47b02b2cfdac240738f175735cbb44e9c1fb3b826aca8f0228a73c088c` از artifact نهایی دانلود شد؛ بازسازی/تغییر metadata انجام نشد. همان harness پذیرفته‌شده A23-40 در checkout موقت، 89 فایل سورس دقیق 0.3.27 با تطبیق محلی SHA و چهار اختلاف شناخته‌شده؛ هیچ تغییر در سورس اصلی GitHub یا engine عملیاتی انجام نشد.
- Windows واقعی آزمایشگاهی، Apache/MariaDB pinned، مبدأ دقیق R307/231fw tree `5455c9d2ea4762a050d826f59c1896f7e22827b1cdad9f6106bca356ba94b186`، مقصد tree `eafca029104766a9db40c3ad0e3bc2c05b73974521aa3f634d1f7dba9541b513`، backup/restore مستقل، native admission، panel activate، COMMITTED، ledger 83→93، readback HTTP و config/install lock ثابت در دامنه harness. یک مسیر مثبت جدید روی سورس 0.3.27، نه آزمون کل ماتریس روی باینری رسمی. `published_exe_binary_tested=false`, `actual_field_host=false`, `distribution_authorized=false`.
- شاهد `SOKNA-A23-47-LOCAL-0327-SOURCE-COMPATIBILITY-EVIDENCE.zip` artifact 15272669459، SHA256 `13382687818fd46e3d64207fb163a8fb94a6704d8f810d69acc7f7069780f58b`، CRC و دو receipt تطبیق یافت. R268 run جانبی 46170915896 همچنان FAILURE؛ مستقل و بدون تغییر.
- آرشیو A23-43 و همه اعضا نسبت به A23-46 SHA/CRC ثابت، بدون بازسازی. هیچ انتشار یا نصب روی خانه/کافه/هاست، تغییر main/engine/canonical یا تنظیم بودجه؛ صورتحساب مستقلاً احراز نشده.

## تصمیم ادامه — بدون ایجاد چرخه تازه
حکم A23-46 همچنان برقرار؛ A23-47 فقط شکاف سازگاری سورس نسخه گزارش‌شده Maintenance را برای مبدأ 231fw پوشش داد. هیچ ادعای پذیرش باینری دقیق میدان، نصب کامل تازه یا مجوز مشترک. گزارش فعلی واقعی در اختیار نیست؛ نسخه/هویت/هش، سلامت، پشتیبان و native preflight واقعی لازم است. تنها ورودی موردنیاز برای مسیر نصب موجود One Support تازه Local و گزارش پشتیبانی Public همان مقصد است؛ مدیر میزبان Public باید OS، امکان CLI و توقف نویسنده‌ها/پشتیبان مستقل را احراز کند. نصب تازه Windows و Public NTFS (BLOCKED، دور زده نشود)، formal historical recovery، R268 attribution و میدان/آموزش مستقل باقی. آزمون موفق A23-47 و A23-40/43 تکرار نشود مگر شواهد/دامنه جدید. نسخه جدید منتشر نشده؛ 231gl/35jc تحویل قبلی محفوظ است. `combined_delivery_authorized=false`, `production_authorized=false`.

مرجع: https://github.com/mobaraki20/SoknaCafeV3/actions/runs/46170917204 ؛ https://github.com/mobaraki20/SoknaCafeV3/actions/runs/42870528935 ؛ https://github.com/mobaraki20/SoknaCafeV3/actions/runs/42911092583


---

# سکنا — A23-48 | اصلاح مرجع نصب Windows و تصمیم ادامه
۲۸ نوامبر ۲۰۲۶ | ادامه A23-47

## مرجع صحیح نصب کامل
- با یادآوری مالک، انتشار R91 در تاریخ ۲ نوامبر بازیابی شد: `sokna-r91-windows-web-home-cafe-uat-20261102`، commit `3466686ee6ba21cb5851d23a5e4c748baa4c600f`؛ پیش‌انتشار UAT، نه Production. فایل `SOKNA-Windows-Services-Setup-1.1.28.exe` حجم 280271990، SHA256 `c044d95b8d248657ae18c72f939afb0f520e50ebc81987c401cbeb660089e0a9` طبق metadata GitHub. 1.1.26 دیگر مرجع آخرین نصاب شناخته‌شده نیست؛ ادعای آخرین نسخه مطلق بدون فهرست کامل انتشارها نمی‌شود. نسخه نصب‌شده میدان نیز مستقل احراز نشده است.
- Manifest همان commit: Runtime 1.0.7، Print 6.2.11، Supervisor/Engine 0.3.19، Recovery 0.1.3. حداقل Local 231gm = 0.3.22. به‌روزرسانی مستقل Maintenance بعدی 0.3.27 قبلاً وجود داشته؛ شماره EXE جامع نشان‌دهنده نسخه واقعی Maintenance نیست. تنزل نسخه ممنوع.
- اجرای اصلی 41352976112 SUCCESS: چهار job Windows print/build (124986995778)، web (124986995988)، native-link (124989049939)، publish (124989761700). فایل workflow `.github/workflows/r91-home-cafe.yml` در commit فوق نشان می‌دهد گیت کامل پنج‌جزئی شامل build/hash/version و planner-self-test است؛ native-link یک EXE جداگانه scoped 0.3.19 را روی Supervisor قبلی می‌آزماید، نه نصب تازه EXE جامع. بنابراین پذیرش تاریخی build معتبر است؛ full fresh install جدید اثبات نشده است.

## مانع واقعی در منطق نصب تازه
- `packaging/windows/setup-ui/ComponentUpdatePlanner.cs` Git blob `d93b83be8e96983e3ca185f01822a802e2b19ace` در 1.1.26 و 1.1.28 یکسان است. در BuildRow نبود جزء required به Install منجر می‌شود؛ برای `maintenance-recovery-console` اقدام Install/Update/Repair به `Blocked` و `blocked_recovery_lifecycle` تبدیل می‌شود. Manifest 1.1.28، Recovery را required=true، primary=false و parent_component=maintenance تعریف کرده. PromoteDependentActions والد Maintenance را در این وضعیت Blocked می‌کند. IsBlocked با وجود هر ردیف Blocked true است. پس در فرض نصب تازه فاقد Recovery، مسیر استاندارد planner مسدود است. این استنتاج مستقیم سورس است، نه اجرای تازه کامل 1.1.28 یا تشخیص علت قطعی تمام خطاهای EXE.
- شواهد مستقل آموزش EDU-F006 (run 46137841574) قبلاً تصویر Dashboard واقعی 1.1.26 و Maintenance مسدود را نشان داده‌اند. مسیر مستقل مجاز نصب تازه Recovery در مراجع بررسی‌شده احراز نشد. هیچ کپی دستی، جعل receipt، تغییر محافظ، تغییر ACL یا تغییر موتور انجام نشد. تکرار UIA/Silent قدیمی بدون حل این پیش‌شرط متوقف است. نیازمند مسیر مستقل رسمی Recovery و سپس نصب و پذیرش سازگار کل سرویس‌ها در Windows غیرعملیاتی؛ تغییر محافظ بدون مجوز انجام نشود. نصب تازه سیستم‌عامل خارج از دامنه است.

## شواهد A23-47 و بسته‌های ثابت
- run 46170917204 job 141058910354 SUCCESS، artifact 15272669459. ZIP `SOKNA-A23-47-LOCAL-0327-SOURCE-COMPATIBILITY-EVIDENCE.zip` SHA `13382687818fd46e3d64207fb163a8fb94a6704d8f810d69acc7f7069780f58b`، CRC سالم و دو receipt مطابق. exact target `db88cc47b02b2cfdac240738f175735cbb44e9c1fb3b826aca8f0228a73c088c`، 231fw→231gm، COMMITTED، 93 migration، independent restore و panel activation PASS. این آزمون روی سورس 0.3.27 ساخته‌شده در runner است؛ published_exe_binary_tested=false، actual_field_host=false. آزمون جدید تکرار نشود.
- آرشیو کارخانه A23-43 SHA `951306922f832c8d66cbd9258bdbde1f8c1f1d35cf7c928ae6b458f39221b147` بدون تغییر و مجوز نصب ندارد. Local Universal کارخانه PASS؛ Local Clean Web و Public Universal (8/8 مسیر) و Public Clean و ابزارهای owner پذیرش دامنه آزمایشگاهی دارند. انتشار مشترک هنوز مجاز نیست.

## حکم اجرایی
- نصب موجود Local: نصاب کامل قدیمی شرط به‌روزرسانی نیست. One Support تازه، هویت دقیق مبدأ، Maintenance واقعی، هش/رسید، پشتیبان و native preflight لازم. نصب تازه: مانع Recovery و زنجیره نسخه‌ها باز. Public: گزارش تازه، توقف همه writerها و پشتیبان و restore مستقل و شش pin و مجوز مدیر میزبان لازم؛ NTFS Windows Public همچنان BLOCKED A23-25 و دور زده نشود. formal historical recovery و R268 provenance و پذیرش میدانی مستقل باقی‌اند.
- نتیجه: `combined_delivery_authorized=false`, `production_authorized=false`. هیچ انتشار، نصب زنده، تغییر بسته یا موتور/main/canonical Emergency یا تنظیم بودجه انجام نشد. صورتحساب مستقلاً بررسی نشده. 231gl/35jc آخرین تحویل قبلی است نه نسخه مشاهده‌شده میدان. مرجع نصاب در دفتر پروژه اصلاح شد؛ راهنمای آموزشی جداگانه باید به همین تفکیک نسخه‌ها توجه کند. برای نصب موجود درخواست تکرار آزمایش EXE یا آزمون‌های بسته قبلی نکن.

مراجع: https://github.com/mobaraki20/SoknaCafeV3/releases/tag/sokna-r91-windows-web-home-cafe-uat-20261102 ؛ https://github.com/mobaraki20/SoknaCafeV3/actions/runs/41352976112 ؛ https://github.com/mobaraki20/SoknaCafeV3/actions/runs/46170917204


---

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