# کارخانه مشترک انتشار سکنا — مسیر یکپارچهٔ ساخت و کنترل بسته (۱۷ نوامبر ۲۰۲۶)

## نتیجه اجرایی

ورودی اصلی همان [SOKNA Unified Release Factory](https://github.com/mobaraki20/SoknaCafeV3/actions/workflows/sokna-release-factory.yml) است. از این پس در یک Workflow، سه مسیر مجزا دارد:

| مسیر | کارکرد | وضعیت خروجی |
|---|---|---|
| `historical-r233` | نسخهٔ مرجع R233؛ Local + Public + QA Windows/MariaDB | QA موقت، نه قابل نصب عملیاتی |
| `legacy-public-35ic` | بسته‌های دقیق R265/35if و R266/35ig از سازنده R268؛ بررسی *همان ZIPهای اصلی* در گیت مشترک | دو مرحله فقط برای Emergency قدیمی؛ QA و پذیرش میدانی باز |
| `registered-candidate` | ورود بستهٔ جدید از هر بسته‌ساز موجود در GitHub با قرارداد نسخه‌بندی‌شده، Run ID و SHA | کنترل ساختاری بایت‌ها؛ سایر آزمون‌های تخصصی و پذیرش هنوز باید برای همان بسته ضمیمه شوند |

**نکتهٔ حیاتی:** «ساخته‌شده داخل کارخانه» و «کنترل بایت‌ها توسط کارخانه» دو موضوع مستقل‌اند. بسته‌های تاریخی R265/R266 *خارج* از کارخانه ساخته شده‌اند، اما اکنون امکان کنترل مجدد همان فایل‌ها از **ورودی مشترک** را دارند. وجود رسید به‌تنهایی تأیید نصب عملیاتی نیست.

## استفاده برای بسته جدید بدون ساخت کارخانه موازی

۱. با سازندهٔ اصلی همان مؤلفه، ZIP را بساز و در **همان اجرای سازنده** به‌عنوان Artifact ثبت کن. از دستورهای موقت یا کپی دستی روی سرور برای جایگزینی فایل خروجی استفاده نکن.

۲. در GitHub روی شاخهٔ همان سورس تأییدشده، یک قرارداد `sokna-candidate-contract-v1` در `release-ops/` ثبت کن. مثال:

```json
{
  "schema": "sokna-candidate-contract-v1",
  "component": "public",
  "producer": {
    "run_id": 123456789,
    "artifact": "PUBLIC-RXXX-EXACT-QA-PACKAGES"
  },
  "source_authority": {
    "approved_checkpoint": "APPROVED_WORKSPACE_CHECKPOINT",
    "source_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  },
  "packages": [
    {
      "file": "SOKNA-RXXX-PUBLIC-UPDATE.zip",
      "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
      "component": "public",
      "kind": "public-update",
      "version": "3.0.0-g3.6-workspace.35xx-rxxx"
    }
  ],
  "production_authorized": false
}
```

اعداد و SHA مثال هستند و نباید به‌عنوان مقادیر واقعی استفاده شوند. Package Kind برای Local می‌تواند `local-update` / `local-legacy-update` / `local-clean` و برای Public `public-update` / `public-clean` باشد. از هر نام فایل و SHA یکسان در همه مراحل QA استفاده می‌شود.

۳. مسیر GitHub Actions → Unified Factory را اجرا کن و گزینهٔ `registered-candidate` را انتخاب کن؛ سه مقدار `candidate_contract_path`، `candidate_run_id` و `candidate_artifact` را دقیقاً مطابق قرارداد بده. یا سازندهٔ آینده خودش `.github/workflows/sokna-release-factory.yml` را با `workflow_call` و همین ورودی‌ها فراخوانی کند. خروجی `SOKNA-UNIFIED-FACTORY-CANDIDATE-DECISION-ONLY` یک گزارش JSON قابل رهگیری است.

۴. گیت مشترک `.github/workflows/sokna-release-candidate-gate.yml` پیش از دریافت Artifact قرارداد را با Run ID مقایسه می‌کند و پس از دریافت، **خود بایت‌های ZIP** و Manifest/Tree را می‌خواند. در یک اجرا که سازنده خودش کارخانه را صدا بزند، `built_inside_factory=true` تنها وقتی قابل ثبت است که Producer Run ID همان Run ID گیت باشد؛ برای بازآزمایی بسته‌ای قدیمی مقدار آن false است. اگر فایل مفقود یا SHA غلط باشد، FAIL و نه PASS.

۵. **تفاوت مهم:** مسیر `registered-candidate` فعلاً گیت ساختاری است، نه جایگزین QA اختصاصی نصب. تا وقتی تأیید نسخه مبدأ، Source/REG-003، Database Migration و Recovery، Windows یا Public HTTP، مالی/چاپ/ارتباطات و پذیرش واقعی به همان SHA متصل نشده‌اند، `source_approved=false` و `production_authorized=false` باقی می‌مانند. هیچ دکمه «رد کردن هشدار» یا انتشار خودکار نداریم.

## مسیر خاص R265/R266

در GitHub Actions → Unified Factory گزینهٔ `legacy-public-35ic` را انتخاب کن. این مسیر از قرارداد `release-ops/external-public-r268-provenance.json` و Artifact تاریخی Run **44025587468** استفاده می‌کند و حتماً بایت‌های واقعی R265 و R266 را دوباره بررسی می‌کند؛ دستکاری بایت‌ها یا ساخت ZIP جدید وجود ندارد.

- مبدأ خاص: R249 / `35ic` با ۸ Migration و Emergency محدود به تغییر کد.
- بسته اول: R265 / `35if`، بدون SQL جدید؛ بعد از Commit باید ۸ Migration بماند.
- بسته دوم: R266 / `35ig`، سه Migration جدید؛ بعد از Commit باید ۱۱ Migration باشد.
- **این دو مرحله راه‌حل یک‌باره برای نسل قدیمی است.** برای هر نسخه جدید Public، قاعده عمومی «یک ZIP یکسان برای Routine و Emergency همان نسخه» پابرجاست.
- فیش پذیرش نهایی هاست فقط پس از تأیید Backup و Restore مستقل، Health پس از هر مرحله، عدم سفارش مهمان فعال و بررسی مالک Local/Public صادر می‌شود.

**محدودیت نگهداری:** Artifact اصلی R268 با نگهداری هفت‌روزه ایجاد شده بود. اگر منقضی شود، مسیر مرتبط عمداً FAIL می‌شود؛ باید همان بایت‌های پین‌شده از آرشیو قابل اعتماد دوباره تحت یک Run قابل رهگیری وارد شوند. نتیجه QA قبلی به یک Artifact بازسازی‌شده نسبت داده نشود.

## گزارش اجباری کنار خروجی

- `Factory gate used: YES/NO`
- `Built inside factory: YES/NO`
- `Producer workflow + run ID` و `Factory run ID`
- `Source checkpoint + exact source SHA`، نوع بسته و مبناهای پشتیبانی‌شده
- `ZIP SHA256` **همان فایل تحویلی**
- نتیجه بررسی‌های ساختاری و دیتابیس / Windows / Public Routine+Emergency
- `field backup/restore`، `installed host activation`، `guest sync`، `print physical` و سایر کنترل‌های مرتبط PASS/FAIL/NOT_RUN
- `operator release status`: تا وقتی شواهد لازم کامل نباشند، **BLOCKED**

## اصول ایمنی

Workflowها فقط مجوز **خواندن** GitHub و **آپلود گزارش QA** دارند؛ هیچ کد محصول، Maintenance/PrintAgent، دیتابیس، هاست یا بسته‌ای نصب/منتشر نمی‌شود. سورس `main` به‌تنهایی به‌عنوان نسخه جدید نهایی پذیرفته نیست؛ آخرین Workspace و تصمیم‌های REG-003/۲۷ HOLD پیش‌نیاز پذیرش سورس است. کنترل ساختاری موفق به‌معنای اثبات رفتار نسخه جدید نیست.

**معیار اتمام یکپارچه‌سازی در این مرحله:** یک ورودی GitHub برای R233 و R265/R266 و بسته‌های بعدی، یک گیت عمومی قابل فراخوانی، و رسید تفکیک‌شدهٔ منشأ ساخت و تأیید SHA؛ برای ادعای «انتشار خودکار نصب‌پذیر کامل» هنوز اتصال سازنده‌های اصلی هر مؤلفه و آزمون میدانی همان بسته لازم است.

## اتصال خودکار سازندهٔ آینده در همان اجرای GitHub (بدون دانستن SHA از قبل)

برای خودکارسازی واقعی، **لازم نیست قبل از Build، SHA فایل هنوز ساخته‌نشده را حدس بزنی یا در Git Commit کنی**. پس از اینکه سازندهٔ اصلی ZIP را تولید کرد، همان Job با SHA256 فایل اصلی یک `candidate-contract.json` در کنار ZIP داخل **همان Actions Artifact** ایجاد می‌کند. ساختار آن همان `sokna-candidate-contract-v1` بالاست، فقط `producer.run_id` برابر رشتهٔ `"same_run"` است و `packages[].sha256` از بایت ZIP ساخته‌شده محاسبه می‌شود.

سپس خود سازنده در GitHub این Job قابل استفادهٔ مجدد را به‌عنوان وابستگی فراخوانی می‌کند:

```yaml
candidate-qa:
  needs: [build]
  uses: ./.github/workflows/sokna-release-factory.yml
  permissions:
    contents: read
    actions: read
  with:
    track: registered-candidate
    candidate_contract_path: artifact:candidate-contract.json
    candidate_run_id: ${{ github.run_id }}
    candidate_artifact: EXACT-ORIGINAL-CANDIDATE-ARTIFACT
```

این ورودی فقط وقتی پذیرفته می‌شود که **Producer Run ID و Factory Run ID یکسان باشند** و قرارداد در خود همان Artifact باشد؛ تفاوت نام، SHA، فایل اضافه یا تکراری باعث توقف می‌شود. این راه برای سازنده‌های جدید Public و Local قابل استفاده است؛ **اما ثبت SOURCE/REG-003 در خود Manifest توسط سازنده هنوز به معنای تأیید مستقل سورس نیست**. بنابراین موفقیت این Job فقط QA فایل را اثبات می‌کند، و پذیرش دیتابیس و نصب همان بسته به گیت‌های اختصاصی نیاز دارد.

این اتصال برخلاف مسیر R265/R266 که **آرشیو تاریخی خارج از کارخانه** را دوباره بررسی می‌کند، در خود اجرای سازنده انجام می‌شود؛ دو خروجی در رسید با `built_inside_factory` و `factory_validated_exact_bytes` مشخص‌اند.


## پیوست‌های QA سازندهٔ واقعی

چون بعضی سازنده‌ها (مانند R268) علاوه بر ZIP اصلی، یک Manifest جداگانه دارند، در قرارداد `sokna-candidate-contract-v1` می‌توان فیلد اختیاری `supporting_files` داشت:

```json
"supporting_files": [
  {
    "file": "R265-R266-OFFLINE-MANIFEST.json",
    "sha256": "YOUR_REAL_SHA256_AFTER_BUILD"
  }
]
```

همه فایل‌های داخل Artifact باید در `packages`، `supporting_files` یا `candidate-contract.json` مجازِ همان اجرای سازنده ثبت شده باشند. پیوست‌ها صرفاً JSON/متن کوچک و SHA-پین‌شده هستند، نه فایل اجرایی یا جایگزین بسته نصب. درگاه، فایل اضافی یا پیوست تغییرکرده را رد می‌کند. وجود پیوست QA به‌تنهایی تأیید Source/Database/Host نیست.


## نکتهٔ فنی حیاتی: Checkout مستقل ابزار و سورس سازنده

گیت reusable ممکن است از شاخهٔ قدیمی R268 یا از یک سازندهٔ دیگر فراخوانی شود. GitHub در `workflow_call` به‌صورت پیش‌فرض `actions/checkout` را از **ref سازنده** اجرا می‌کند؛ این ref لزوماً ابزارهای کارخانه جدید را ندارد. به همین دلیل دو Checkout جداگانه لازم است:

- `producer-checkout/`: سورس و قرارداد ثبت‌شدهٔ سازنده، در همان ref واقعی Producer؛
- `factory-tools/`: کد کنترل انتشار از **Commit دقیق بررسی‌شده و ثابت** `d01ed17f0fe12ddcdb49e990086d6afaf2c3f445`، مستقل از ref سازنده.

بستهٔ اصلی صرفاً از Artifact همان Run دریافت می‌شود؛ ابزار کارخانه نه از فایل‌های قدیمی سازنده و نه از URL هاست. شناسه Commit ابزار در گزارش GitHub ثبت می‌شود. در ارتقای بعدی خود کارخانه باید این SHA با یک PR و آزمون جدید به‌روزرسانی شود؛ تغییر تصادفی `main` اجازه تغییر پنهان موتور کنترل همان بسته را نمی‌دهد.


## C-REL-SIMPLIFY-01 — ورودی واحد برای ادامه انتشار (۶ دسامبر ۲۰۲۶)

برای انتشار جدید، ابتدا active-source + source-register و سپس صریحاً track=registered-candidate را انتخاب کنید. historical-r233 فقط replay تاریخی است؛ default تاریخی Workflow دلیل اجرای آن در انتشار جاری نیست. pinned factory-tools commit و producer run/artifact/hash برای اعتبار منشأ محفوظ‌اند. وجود بایت‌های durable در Library به تنهایی Factory PASS نیست و بازیابی بدون تغییر SHA باید به منشأ اصلی متصل بماند.

در revision جدید ابزارهای release-ops، audit.py پس از static PASS، فیلد افزایشی declared_update_contract را از همان Manifest و بایت payload استخراج می‌کند (هویت هدف، هویت‌های مبدأ اعلام‌شده، حداقل‌های اعلام‌شده Maintenance/Engine، SHA Web داخلی و شمار فایل SQL). candidate_admission.py همین داده را در package_inputs کنار SHA و kind/version حمل می‌کند؛ دیگر برای آماده‌سازی read-only این اطلاعات نباید از شماره نسخه در نام فایل، HF یا R233 حدس زده یا دوباره تایپ شوند. فیلدهای جدید فقط projection داده هستند: declared baseline != qualified baseline، تعداد فایل SQL != ledger نصب‌شده، minimum != exact tested executable. هیچ PASS Native یا مجوز نصب از آن‌ها حاصل نمی‌شود. در Clean و legacy هیچ قرارداد Update استنباط نمی‌شود. گزارش قدیمی بدون این فیلدها به همان شکل معتبر است؛ برای استخراج فیلد تازه از بایت دقیق موجود، آزمون Native قبلی تکرار نشود.

این تغییر ابزار جاری Workspace است؛ تا ارتقای مجاز و آزموده‌شده pin مستقل factory-tools، رسید Workflow با pin قبلی الزاماً این فیلدها را ندارد. تغییر ورودی، trigger، انتخاب ماتریس و اجرای native Local در این مأموریت انجام نشده و محدودیت اجرایی قبلی پابرجاست. برای نسل بعدی، schema و reader موجود native-qa-plan باید در یک اصلاح جداگانه و مجاز از قرارداد دقیق و evidence catalog استفاده کنند، نه از نسخه‌های hardcode یا عبارت commit؛ نسخه‌های آزمون‌شده و fault/backup/auth/qualification هیچ‌گاه با حداقل‌های Manifest جایگزین نشوند.


### ادامه C-REL-SIMPLIFY-01 — اعتبارسنجی مستقل ورودی Update در Workspace

در همان ابزار موجود `native-qa-plan/check_native_qa_plan.py`، زیرحالت فقط‌خواندنی `review-update-input <exact ZIP> <independently pinned SHA256> <local-update|public-update>` از `audit.py` و `declared_update_contract` استفاده می‌کند. در صورت وجود رسید جدید معتبر، `--candidate-receipt <original JSON> --receipt-sha256 <independently pinned SHA256>`، همان ردیف `package_inputs` را با نتیجه واقعی audit مقایسه می‌کند. برای این بررسیِ مستقل Local، دیگر نیازی به برنامه HF، catalog مشترک Public یا Foundation/successor نیست؛ مقصد، مبدأهای اعلام‌شده، SHA Web و minimumها از ZIP دقیق می‌آیند. آرشیو تاریخی برای بازتولید شواهد و actual native origin همچنان لازم است. این مسیر نه plan اجرایی تولید می‌کند، نه github-output، نه fault انتخاب می‌کند، نه workflow فراخوانی می‌کند، نه صلاحیت نصب یا منشأ مستقل کارخانه را اثبات می‌کند. رسید قدیمی فاقد package_inputs را به رسید جدید تبدیل نکنید؛ در صورت عدم وجود آن فقط audit read-only انجام می‌شود. هیچ تغییر در schema/validator تاریخی، prepare_local_native_bridge.py، ورودی/trigger Workflow، pin factory-tools، بایت محصول یا qualification انجام نشده است. شرط اتصال آتی همچنان اصلاح مجاز runner موجود و انتخاب مستقل exact executable pair و شواهد ضروری است. نتیجه این بررسی ورودی هرگز جایگزین source authority، origin qualification یا پنل Native نیست.
