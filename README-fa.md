# westfaelischer-anzeiger-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/westfaelischer-anzeiger-mcp

سرور MCP **فقط‌خواندنی** و غیررسمی برای **[wa.de](https://www.wa.de)** (روزنامهٔ «وستفالیشر آنتسایگر») — روزنامهٔ منطقه‌ای هام (گروه ایپن، تیراژ فروخته‌شده حدود ۹۱٫۶ هزار نسخه با سربرگ‌هایش «زوستر آنتسایگر»، «لودنشایدر ناخریشتن» و «در پاتریوت»، IVW سه‌ماههٔ سوم ۲۰۲۶)، تنها روزنامهٔ روزانهٔ هام، برای هام، بونن، برگکامن، درن‌اشتاین‌فورت، ورنه، ولور و منطقهٔ هل‌ویگ — از طریق فیدهای رسمی RSS (بدون کلید، بدون ورود) و صفحات مقالات که متن کامل آن‌ها از پاراگراف‌های `<article>` رندرشده در سرور می‌آید. تازه‌ترین خبرها، خبرها بر اساس بخش و شهر، جست‌وجوی کلیدواژه، خبرها بر اساس نویسنده، فهرست بخش‌ها و متن کامل مقالات. بدون کلید، بدون ورود.

> ساختهٔ محمد عباسی، بخشی از «کارخانهٔ MCP آلمان». وابسته به wa.de نیست.

## برای ایجنت‌های هوش مصنوعی

به پیکربندی کلاینت MCP اضافه کنید (stdio):

```json
{
  "mcpServers": {
    "westfaelischer-anzeiger": {
      "command": "uvx",
      "args": ["westfaelischer-anzeiger-mcp==0.1.0"]
    }
  }
}
```

یا به‌صورت محلی اجرا کنید: `python -m wa_mcp.server` (نیازمند `mcp<2` و `httpx`).

## ابزارها

| ابزار | توضیح |
|------|-------------|
| `wa_latest` | تازه‌ترین خبرهای wa.de (فید اصلی رسمی RSS، ۴۰ مورد)، جدیدترین اول — `limit` بین ۱ تا ۴۰. هر مورد عنوان، لینک مقاله، خلاصه، بخش (از مسیر لینک)، اسلاگ شهر (boenen، bergkamen، hamm و…)، نویسنده (dc:creator — در حدود ۴۰٪ موارد خالی)، آدرس تصویر (media:thumbnail، ۱۲۸۰×۷۲۰) و زمان انتشار دارد |
| `wa_by_section` | تازه‌ترین خبرهای wa.de از یک بخش (فید رسمی RSS بخش؛ ۴۰ مورد، kultur بیست مورد) — `section`: ‏`politik`، `lokales`، `sport`، `nordrhein-westfalen`، `deutschland`، `welt`، `wirtschaft`، `stars-tv`، `verbraucher`، `leben`، `hamm` یا `kultur`؛ `limit` بین ۱ تا ۴۰. ‏bvb، schalke، polizei، wissen، auto، reise، gesundheit، karriere و اسلاگ شهرها بخش نیستند (فیدشان HTTP 200 می‌دهد ولی دقیقاً همان فید اصلی را دارد) |
| `wa_by_city` | تازه‌ترین خبرهای wa.de دربارهٔ یک شهر/مکان (اسلاگ شهر از مسیر لینک) در فید اصلی و بخش‌ها — `city` (مثلاً «hamm»، «boenen»، «bergkamen»، «drensteinfurt» یا محله‌ای از هام مثل «rhynern»؛ تطبیق زیررشته‌ای، بدون حساسیت به بزرگی حروف)، `limit` بین ۱ تا ۴۰ |
| `wa_search_news` | جست‌وجوی خبرهای wa.de با کلیدواژه (عنوان + خلاصه + بخش + شهر + نویسنده) در فید اصلی رسمی RSS و دوازده فید بخشی — `query` (مثلاً «Hamm» یا «Weihnachtsmarkt»)، `limit` بین ۱ تا ۴۰. جدیدترین اول، بدون تکراری بر اساس لینک |
| `wa_by_author` | تازه‌ترین خبرهای wa.de از یک نویسنده (فیلد dc:creator فیدها) در فید اصلی و بخش‌ها — `author` (مثلاً «Jens Kiffmeier»، تطبیق زیررشته‌ای، بدون حساسیت به بزرگی حروف)، `limit` بین ۱ تا ۴۰. حدود ۴۰٪ موارد فید نویسنده ندارند و هرگز تطبیق نمی‌خورند |
| `wa_sections` | بخش‌های wa.de با آدرس فید رسمی RSS آن‌ها — politik، lokales، sport، nordrhein-westfalen، deutschland، welt، wirtschaft، stars-tv، verbraucher، leben، hamm، kultur |
| `wa_get_article` | متن یک مقالهٔ wa.de (پاراگراف‌های `<article>` رندرشده در سرور) — `url`: آدرس مقالهٔ wa.de ‏(/politik/<slug>-zr-<id>.html، /lokales/bergkamen/<slug>-<id>.html). عنوان، زمان انتشار، نویسنده، بخش، شهر، متن و تعداد واژه را برمی‌گرداند. مقالات محلی دیوار ثبت‌نام دارند: صفحهٔ دیواردار `paywalled: true` را فقط با خلاصه برمی‌گرداند (یا نمونهٔ منتشرشده، اگر صفحه داشته باشد). آدرس فید، صفحهٔ اصلی و لینک‌های بیرونی رد می‌شوند |
| `wa_health` | بررسی دسترسی (ok / blocked / error) — یک درخواست مؤدبانه |

یادداشت‌ها:
- سرور فیدهای رسمی **RSS** را می‌خواند — فید اصلی `https://www.wa.de/rssfeed.rdf` (۴۰ مورد، عنوان کانال «wa.de - wa.de»، بررسی زنده ۲۰۲۶-۱۲-۱۳) و دوازده فید بخشی `https://www.wa.de/<section>/rssfeed.rdf` ‏(politik، lokales، sport، nordrhein-westfalen، deutschland، welt، wirtschaft، stars-tv، verbraucher، leben، hamm — هر کدام ۴۰ مورد — و kultur، ۲۰ مورد؛ همه بررسی زنده ۲۰۲۶-۱۲-۱۳، هر کدام فقط موارد بخش خودش).
- **بسیاری از اسلاگ‌های محتمل دقیقاً همان فید اصلی‌اند و بخش نیستند:** ‏/bvb/، /schalke/، /polizei/، /wissen/، /auto/، /reise/، /gesundheit/، /karriere/، /immobilien/، /trauer/، /soest/، /ahlen/، /beckum/، /bergkamen/، /boenen/، /drensteinfurt/، /kamen/، /luenen/، /selm/، /werne/، /unna/ و بیشتر، هر کدام HTTP 200 با همان ۴۰ مورد فید اصلی می‌دهند. `wa_by_section` آن‌ها را رد می‌کند؛ برای مکان‌ها از `wa_by_city` استفاده کنید.
- **موارد فید نویسنده، شهر و تصویر دارند ولی دسته‌بندی ندارند** — بخش از مسیر لینک می‌آید (/politik/، /lokales/ و…) و شهر از بخش دوم لینک‌های /lokales/<city>/ (در فید Lokales نمونه: boenen یازده، drensteinfurt ده، bergkamen ده، welver پنج، werne چهار) یا محلهٔ هام در لینک‌های /hamm/<district>-ort<id>/. ‏۲۴ مورد از ۴۰ مورد فید اصلی نویسندهٔ `dc:creator` دارند؛ هر ۴۰ مورد تصویر `media:thumbnail` دارند (۱۲۸۰×۷۲۰).
- **متن مقاله، صادقانه:** صفحات wa.de **یک بلوک JSON-LD از نوع WebPage دارند که mainEntity آن NewsArticle است** (headline، description، datePublished، author، isAccessibleForFree — بدون articleBody) — متن از پاراگراف‌های `<article>` خوانده می‌شود. پاراگراف‌های حاشیه‌ای حذف می‌شوند: خط «Von: …» (به‌عنوان نویسنده نگه داشته می‌شود)، پاراگراف سربرگ ادغام‌شدهٔ مقالات محلی («<headline>Erstellt: vor … Von: <author>») و تودهٔ ویجت اشتراک‌گذاری «KommentareDruckenRegistrierung nötigTeilen…» — که **با شرح عکس و لید در یک `<p>` ادغام شده، پس کل پاراگراف حذف می‌شود**؛ خلاصه به‌جای آن از description در JSON-LD می‌آید. نمونه: مقالهٔ Politik هشت پاراگراف متن / ۴۶۱ واژه، مقالهٔ Lokales/Bergkamen شش پاراگراف / ۳۳۲ واژه.
- **دیوار ثبت‌نام (بررسی زنده):** مقالات محلی نشان regWall و `isAccessibleForFree=false` دارند. بعضی با این حال متن کامل را در HTML رندرشده در سرور دارند (نمونهٔ Bergkamen — با `paywalled: true` به‌عنوان نمونهٔ منتشرشده برگردانده می‌شود)؛ بعضی فقط پاراگراف لید ادغام‌شده با تودهٔ ویجت را دارند (نمونهٔ گالری Bönen — بعد از فیلتر متنی نمی‌ماند، پس ابزار `paywalled: true` را فقط با خلاصه برمی‌گرداند). مقالات سراسری/بخشی نمونه رایگان‌اند (`isAccessibleForFree=true`). هرگز متن ساختگی نیست.
- **صفحهٔ ویدیو نیست:** در هیچ فیدی لینک ویدیو پیدا نشد (همهٔ لینک‌های نمونه به `.html` ختم می‌شوند) — شاخهٔ ویدیو وجود ندارد.
- **یادداشت نام:** ‏`wa-mcp` در PyPI و npm دست یک CLI نامرتبط است، پس نام پکیج/مخزن `westfaelischer-anzeiger-mcp` است (در PyPI و npm آزاد، هر دو ۴۰۴؛ رجیستری رسمی MCP و Glama هیچ سرور wa.de ندارند؛ جست‌وجوی GitHub هیچ سرور MCP برای wa.de پیدا نمی‌کند — مسیری کاملاً خالی). پیشوند ابزارها `wa_` می‌ماند.
- داده: فیدهای عمومی RSS و صفحات مقالات wa.de — بدون کلید، بدون ورود، فقط‌خواندنی.

## توسعه

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — آفلاین، فیدهای واقعی ضبط‌شده را پارس می‌کند (اصلی ۴۰ مورد، Politik چهل، Lokales چهل) به‌علاوهٔ سه صفحهٔ مقالهٔ واقعی (Politik رایگان، Lokales/Bergkamen دیوار ثبت‌نام با نمونه، Bönen دیوار ثبت‌نام فقط خلاصه)
- `tests/test_live.py` — درخواست‌های زندهٔ محتاطانه به wa.de

تست‌ها: ۴۱/۴۱ سبز (۳۱ آفلاین + ۱۰ زنده، ۲۰۲۶-۱۲-۱۳).

## مجوز

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — رایگان برای استفادهٔ شخصی و غیرتجاری؛ استفادهٔ تجاری مجوز جداگانه می‌خواهد (LICENSE را ببینید).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
