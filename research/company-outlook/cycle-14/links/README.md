# Can a large trading partner predict the following first quarter’s sales?

**F-012 · 14/12/2026 · Exploratory historical supplement · [עברית](#עברית)**

**Avoid transferring a trading partner's growth rate directly.** American Axle supplied driveline and metal components to General Motors. The seven original annual reports available at the 2018–24 December observation dates put GM at **37% to 47% of American Axle's prior-year net sales**. The [2023 filing](https://www.sec.gov/Archives/edgar/data/1062231/000106223124000007/axl-20231231.htm) describes the specific North American truck, SUV and crossover programs. GM represented 39% of supplier revenue that year. It does not follow that American Axle represented 39% of GM purchases.

[Protocol](protocol.md) · [41 original reports](reports.csv) · [Predictions](calls.csv) · [Outcomes](evaluated.csv) · [Metrics](results.csv) · [Year omissions](omit.csv) · [Post-result challenge](challenge.md) · [Independent checks](../qa/supplier.py)

## Two distinct tests

Use the year-over-year growth of the standalone quarter ending 30 September, known by 12 December, to forecast the other company's year-over-year growth for the quarter ending 31 March of the following year. One intervening quarter separates the two. Use American Axle consolidated net sales and GM automotive revenue excluding GM Financial, in nominal USD millions from each first 10-Q. Scope, exact interval, original acceptance and filing dates, prior-year comparatives and quarterly cross-checks are in [reports.csv](reports.csv). The contemporaneous first annual supplier report establishes each historical relationship. No current company list or later customer allocation determines eligibility. Both companies and these historical periods were already exposed. A single selected relationship cannot support industry-wide inference.

Forecasts carry the partner's Q3 growth, the company's own Q3 growth, its most recent Q1 growth or zero. An increase requires growth over +1%, a decline below −1%, otherwise the class is stable. Exact opposites are severe errors. All rows in each block use the same available cases. Accuracy is an exact directional match. Balanced accuracy averages the three class recalls. MAE and RMSE measure mean absolute error and root mean squared error in percentage points of sales growth. This separate sales question cannot change any v6 or original peer-relative Q3 grades.

| Following Q1 target | Forecast input | Matches | Balanced accuracy | Opposite errors | MAE | RMSE |
|---|---|---:|---:|---:|---:|---:|
| American Axle | GM Q3 | 3/7 | 33.3% | 2 | 21.95 | 28.44 |
| American Axle | Own Q3 | 4/7 | 44.4% | 2 | 14.56 | 15.58 |
| American Axle | Own previous Q1 | 2/7 | 22.2% | 3 | 22.66 | 34.98 |
| American Axle | Zero growth | 1/7 | 33.3% | 0 | 8.56 | 10.64 |
| GM automotive | American Axle Q3 | 3/6 | 50.0% | 2 | 11.50 | 14.46 |
| GM automotive | Own Q3 | 5/6 | 91.7% | 1 | 18.50 | 27.61 |
| GM automotive | Own previous Q1 | 4/6 | 58.3% | 0 | 5.55 | 6.75 |
| GM automotive | Zero growth | 1/6 | 33.3% | 0 | 6.71 | 8.17 |

**Customer predicting supplier.** Seven of seven attempts had full support. Replacing own Q3 with GM Q3 reduced absolute error twice and increased it five times. Its MAE disadvantage was 7.38 points, with a 95% year-resampling range of −3.41 to +19.89 points. Own Q3 still led after omitting any one origin. Even zero growth had lower MAE than either Q3 transfer. A neutral forecast can minimize magnitude errors while missing directions.

**Supplier predicting customer.** Both Q3 methods could issue on all seven attempts, but the previous-Q1 control was comparable on six. On those six, supplier Q3 lowered absolute error four times and increased it twice against GM's own Q3. MAE improved by 7.00 points, with a signed difference range of −21.49 to +4.95. Removing the 2022 origin reduced that advantage to 0.67 points. Supplier Q3 also lost two hits and added a severe reversal versus own Q3. Both zero and the prior Q1 beat it on MAE. There was only one actual decline and one stable result, so 91.7% balanced accuracy for own Q3 is fragile.

The intervals use 5,000 paired whole-year draws with replacement, seed 14012. Each direction reuses the same commercial relationship. With one relationship, no issuer-independent or industry-independent interval exists. The annual blocks can also share shocks. The two directions must remain separate. **Zero new independent evaluations.**

## What the original statements reveal

* **A numeric match does not establish organic demand.** The [American Axle Q1 2018 report](https://www.sec.gov/Archives/edgar/data/1062231/000106223118000025/axl-q12018x10q.htm) shows USD 1,858.4 million versus 1,049.9 million, growth of 77.01%. Management attributed about USD 738 million of the USD 808.5 million increase to buying MPG. Repeating that growth missed the following Q1 decline of 7.49%. No acquisition adjustment was added after seeing the miss.
* **Continuity must be verified on both sides.** GM's [Q1 2017 original](https://www.sec.gov/Archives/edgar/data/1467858/000146785817000070/gm2017q1.htm) shows USD 38,325 million of automotive revenue. The [Q1 2018 comparative](https://www.sec.gov/Archives/edgar/data/1467858/000146785818000068/gm2018q1.htm) shows 34,519 million. GM presents its former European business as discontinued. Note 19 gives 4,699 million of discontinued automotive revenue, different from the 3,806 million change. The exact reconciliation remains unresolved. Withhold GM's prior-season control at the 2018 origin. In a [post-result check](sensitivity.csv) without that control, both Q3 forecasts missed the additional decline. Supplier Q3 thus matched 3/7 compared with own Q3 5/7. MAEs were 11.25, 17.33 and 6.38 points for supplier, own and zero respectively.
* **Some surprises are unknowable at origin.** American Axle's [Q1 2020 report](https://www.sec.gov/Archives/edgar/data/1062231/000106223120000038/axl-20200331.htm) attributed about USD 169 million of the decline to pandemic production cuts and USD 182 million to its US casting divestiture. Both Q3 methods called a decline, but neither approached the magnitude of −21.85%. GM's [Q3 2023 report](https://www.sec.gov/Archives/edgar/data/1467858/000146785823000107/gm-20230930.htm) disclosed work stoppages. Such interruptions can distort the ordering of component and vehicle sales. Every affected period remains visible.
* **Vehicle volumes also failed.** On 12/12/2022 [GM Q3 automotive sales](https://www.sec.gov/Archives/edgar/data/1467858/000146785822000114/gm-20220930.htm) had risen from USD 23,426 million to 38,703 million (+65.21%). In North America, wholesale vehicles rose from 423,000 to 784,000 (+85.34% using rounded thousands). The regional sales bridge attributes about +14.6 billion USD to volume, −2.1 billion to mix and +1.7 billion to pricing. Its scope differs from global automotive revenue. [American Axle Q3](https://www.sec.gov/Archives/edgar/data/1062231/000106223122000044/axl-20220930.htm) grew 26.55%. The subsequent [supplier Q1](https://www.sec.gov/Archives/edgar/data/1062231/000106223123000043/axl-20230331.htm) rose just 4.02%, from 1,436.2 to 1,493.9 million USD. [GM's Q1 automotive revenue](https://www.sec.gov/Archives/edgar/data/1467858/000146785823000075/gm-20230331.htm) grew 11.64%. Both cross-company forecasts got direction right while overstating the change. The [post-result sensitivity](units.csv) using GM North American wholesale volumes in all seven years still matched only 3/7 with two opposite errors. MAE increased to 28.16 points. Wholesale deliveries to dealers need not coincide with retail sales or new parts orders.

**What could overturn this result?** A prior registration across many independent customer–supplier pairs should identify each economic link before observing outcomes, retain later failures, account for product-specific production schedules and customers' on-hand inventory, and verify comparable sales scope. A real lead would need to beat the company's own seasonal and current growth and zero, on matched evidence across multiple cycles, without additional severe errors. Company-wide sales can conceal order changes at one factory. The present failures do not rule out earlier, accurately dated order or inventory data.

## Reproduction

Use the repository interpreter from the project root. The first two commands replay the exact frozen tables without external access. The last two require the original local SEC cache under `.runtime/f011-cycle14-links/`.

```bash
./.venv/bin/python -B research/company-outlook/cycle-14/links/evaluate.py
./.venv/bin/python -B research/company-outlook/cycle-14/links/challenge.py
./.venv/bin/python -B research/company-outlook/cycle-14/links/read_reports.py
./.venv/bin/python -B research/company-outlook/cycle-14/links/challenge.py --archive
```

[Archive code](archive.py) selects first original filings from the two [SEC histories](metadata.csv). Each exhibit or report has a dated URL and SHA-256 receipt. Reacquiring histories can change their timestamps and contents. Use the original archives to reproduce source integrity. [Row numbering](lines.py) starts at 1 and skips empty HTML table rows. The supplier sales check subtracts cost of goods sold and gross profit. The customer check adds GM Financial and subtracts total net sales and revenue. Small display-rounding gaps are retained. [Independent QA](../qa/supplier.py) checked the 41 filings, all 14 attempts, exclusions, metrics, resampling and both post-result sensitivities. This study did not alter any live or pending origins.

## עברית

**קשר מסחרי חזק לא הספיק לחיזוי הצמיחה במכירות.** ג׳נרל מוטורס הייתה אחראית ל־37% עד 47% ממכירות אמריקן אקסל בדוחות השנתיים שהיו זמינים בכל מועד תחזית. שיעור הצמיחה בהכנסות הרכב של הלקוחה ברבעון השלישי חזה נכונה את כיוון המכירות של הספקית ברבעון הראשון הבא ב־3 מתוך 7 מקרים. חזרה על צמיחת הספקית עצמה הצליחה ב־4 מתוך 7. הטעות המוחלטת הממוצעת הייתה 21.95 נקודות אחוז לפי נתוני הלקוחה, 14.56 לפי נתוני הספקית ו־8.56 בהנחת אפס צמיחה.

בכיוון ההפוך היו שש השוואות מלאות. נתוני הספקית הצליחו ב־3 מתוך 6 לעומת 5 מתוך 6 לפי נתוני הלקוחה עצמה. הטעות הממוצעת ירדה מ־18.50 ל־11.50 נקודות אחוז, אך הנחת אפס צמיחה הניבה טעות של 6.71 בלבד. מקרה אחד לא נכנס להשוואה המלאה כי נתון ההשוואה של הרבעון הראשון השתנה לאחר מכירת הפעילות באירופה. בבדיקה נוספת, שימוש במספר כלי הרכב שג׳נרל מוטורס מסרה בסיטונות בצפון אמריקה לא שיפר את הדיוק. כל הנתונים היו חשופים בעבר. דרושים זוגות עצמאיים נוספים ונתוני הזמנות לפי מוצר לפני הסקת מסקנה רחבה.
