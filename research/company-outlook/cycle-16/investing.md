# What to check before trusting a forecast

15/12/2026 · [Study](README.md) · [Detailed issuer research](finance/README.md) · [Original failures and successes](failures.md) · [Direct AI instructions](../../../.agents/skills/buffett-davidi-analysis/references/early-warnings.md)

An investor can be right about a company's competitive rank and still miss a decline in its earnings. Keep three questions separate. Is operating profit per sales dollar falling compared with last year? Is it falling behind its original competitors? Will the cash and refinancing terms support the investment plan? Use the first two as distinct measurable outcomes. A financing review requires additional evidence about obligations and maturities.

## Two investment perspectives

[Warren Buffett's 1986 letter](https://www.berkshirehathaway.com/letters/1986.html) asks what spending is required to maintain competitive position and unit volume. [His 2007 discussion of See's](https://www.berkshirehathaway.com/letters/2007ltr.pdf#page=6) illustrates how much additional capital growth can absorb. Estimate recurring operating profit, test the customer response to price changes, and reconcile cash spent to sustain the business. Check whether retained funds produced incremental after-tax profit after the ramp-up period. A strong franchise can still be a poor acquisition at the price paid.

[Ishay Davidi's account of FIMI](https://www.ynet.co.il/articles/0,7340,L-4935203,00.html) and [his account of intervention and leverage](https://www.calcalist.co.il/local/articles/0,7340,L-3753193,00.html) suggest different questions. Where is the operational bottleneck? Who has authority to change procurement, equipment, product mix or management? What is funded and when should unit cost, throughput, defects, collections or customer retention improve? Compare the unchanged plan and an intervention that runs late or fails. Track how much value reaches each diluted minority share after new funding. Evidence of a controlling investor's involvement alone earns no improvement in the forecast.

These ideas motivate checks. Neither investor proposed these numerical rules. No weights were fitted and no return forecasts follow.

## Each warning on its own

For the next full year, the first numerical column counts actual peer declines among all warnings with an outcome, before applying any forecast rule. The second asks how many correct three-way calls change, net, if that warning alone turns a mixed Q3 with one weak component into a decline. The denominator includes every graded, eligible observation for that warning. The third gives misses avoided and extra false alarms from the same change. Positive numbers in the last column have opposite implications. Compare within rows. The eligible companies differ across rows.

| Warning tested | Declines / warnings | Net correct / eligible | Misses saved / extra alarms | Mechanism to investigate |
|---|---:|---:|---:|---|
| Q3 net margin below both prior years | 55/177 | −27/427 | 19 / 63 | Recurring cost increases versus seasonality, gains and taxes |
| Cash after tangible investment below net income | 39/168 | −27/428 | 13 / 57 | Cash conversion, maintenance and capital expansion |
| Gross margin fell | 43/138 | −20/267 | 14 / 46 | Pricing relative to costs, mix and customer retention |
| Both annual and Q3 operating margins fell | 45/134 | −22/477 | 14 / 47 | Persistent execution difficulties or a common industry shock |
| Selling and administrative costs per sales dollar rose | 54/174 | −22/311 | 13 / 57 | Fixed cost absorption, temporary integration, intentional investment |
| Acquisition or disposal filing | 14/55 | −8/500 | 5 / 16 | Changes to the comparable business and its financing |
| Q3 sales fell | 64/177 | −24/500 | 14 / 56 | Selling prices, shipments, lost orders or currency effects |
| Inventory per sales dollar rose | 46/135 | −20/255 | 12 / 41 | Excess stock, a weaker denominator or production for confirmed orders |
| Customer advances per sales dollar fell | 36/115 | −13/215 | 15 / 37 | Cancellations, changed terms or faster delivery |
| Current liabilities exceeded current assets | 20/65 | −9/500 | 9 / 23 | Maturity mismatch or recurring customer financing |
| Current long-term debt exceeded cash | 16/42 | 0/308 | 7 / 13 | Refinancing terms, committed lines, restricted cash |
| Pretax operating return fell | 39/126 | −15/235 | 16 / 46 | Capital committed before returns or permanent erosion |
| Median peer sales fell | 40/160 | −16/500 | 14 / 44 | Market contraction with different competitor exposures |
| June US policy ceiling rose year over year | 103/333 | −39/500 | 34 / 108 | Debt resets and financing-sensitive customers |
| Distress or accounting reliability filing | 2/13 | −6/500 | 1 / 8 | Material events with little direct coverage |

[Exact calculations](protocol.md) · [Independent warnings](standalone.csv) · [All matched changes, including severity and bounds](factors.csv) · [Separate operating tests](downside.csv)

A tie on overall accuracy can hide worse outcomes. The debt-versus-cash rule saved seven misses while adding 13 false alarms and increasing opposite errors from 9 to 15. Some new false alarms replace already incorrect predictions. The standalone inventory warning identified 46 of 71 peer declines. Its separate own-margin test involved 324 observations and measured a different event. Neither result licenses a blanket downgrade.

## What original reports add

### Cash, sustainable profit and investment returns

* In [Gilat FY2020](https://www.gilat.com/wp-content/uploads/Gilat-Financial-Table-Q4-2020.pdf), USD 37.611m of operating profit less a USD 53.633m net merger and litigation benefit gives a USD 16.022m loss. It exposed dependence on a nonrecurring item. Extrapolating that loss would have missed [FY2021's initial USD 2.534m profit](https://www.gilat.com/wp-content/uploads/Gilat-Financial-Table-Q4-2021.pdf).
* In [Enterprise Products Partners FY2023](https://www.sec.gov/Archives/edgar/data/1061219/000106121924000006/form10k.htm), USD 7,569m of operating cash less 422m sustaining cash outlays leaves 7,147m. Growth projects consumed a further 2,844m, leaving 4,303m. The distribution calculation's 413m includes accruals. Working capital movements already affect operating cash. Check noncontrolling and preferred claims before inferring common-unit cash. [FY2025](https://www.sec.gov/Archives/edgar/data/1061219/000106121926000006/epd-20251231.htm) includes 632m of asset purchases in 5,620m of capital investment. Deduct those only once.
* Across [eight annual reports](maintenance.csv), using cash remaining after sustaining investment to predict next consolidated profit direction got 5/7 right but missed both declines. Using all spending got 4/7 and caught both declines at the cost of three false alarms. Repeating the last change got 4/7, missed both and raised one false alarm. For dollar errors, carrying the profit **level** forward averaged USD 489.76m absolute error versus 1,647.33m and 1,699.56m for the respective cash measures. These seven forecasts began at annual filing, partway into the target year. The spending split improves the description of cash needs. It performed poorly as a profit estimate.
* The return test uses operating profit divided by average positive assets less cash and current liabilities plus current maturities of long-term debt. The financing and cash definitions are incomplete. To evaluate capital allocation, reconcile operating taxes, working capital, leases, goodwill and purchase consideration. Compare incremental after-tax operating profit over a compatible interval to the incremental capital committed. Show dollars separately when the denominator is small or negative. Direct comparison of the tested pretax ratio to an after-tax cost of capital is invalid.

### Sales, pricing and organic demand

[The first annual releases for P&G and Kimberly-Clark](../cycle-14/finance/commercial.md) disclose sales drivers. For FY2019–25 the [test](commercial.csv) signs each driver separately at the prior release and asks whether the **next release** shows operating margin down more than 0.5 points. A negative contribution warns. A reported zero carries no warning. A missing contribution stays unknown. Of 14 possible outcomes, Kimberly-Clark FY2025 lacked comparable scope. The guidance test also required a two-sided range or point estimate.

| Prior disclosure | Graded | Misses out of four | False alarms | Matched repeat of last margin warning, misses / false alarms |
|---|---:|---:|---:|---:|
| Reported growth | 13 | 4 | 0 | 3 / 5 |
| Organic growth | 13 | 4 | 1 | 3 / 5 |
| Price contribution | 13 | 3 | 0 | 3 / 5 |
| Volume contribution | 13 | 3 | 4 | 3 / 5 |
| Initial organic guidance midpoint | 12 | 4 | 0 | 3 / 4 |

The only price warning that caught a decline preceded [P&G's FY2019 impairment](https://www.sec.gov/Archives/edgar/data/80424/000008042419000044/fy1819q4amj8-kexhibit991.htm). Adding back that charge alone for diagnosis changes the result to stable. [Excluding three discontinuous comparisons](finance/ancillary.csv) leaves ten price tests and all three remaining declines missed. Compare customer retention, net realized prices, promotions, mix and unit costs before inferring a durable advantage. The issuer-defined organic bridge cannot fully separate acquisitions. At [Etsy in Q3 2021](https://www.sec.gov/Archives/edgar/data/1370637/000137063721000070/etsy-20210930.htm), the acquisition note reduced the apparent sales increase from 17.93% to 12.53% on an illustrative combined basis. Customer cohorts also pointed to slowing demand. Neither fact established the future impairment or competitors' performance.

### Israel, management execution and economic shocks

* **Management.** In [20 dated Gilat and Ormat releases](finance/README.md) there were 16 guidance attempts, 11 scope-compatible comparisons, nine correct revenue directions and two missed declines out of four. Both misses came from Gilat. Using the last signed error to adjust the guide worsened average absolute error from 3.16% to 3.70% of prior sales in ten common cases. None of eight Ormat product backlog comparisons established matching snapshot and recognition dates. Ask what remains unrecognized, enforceable and due in the relevant quarter.
* **Capital and control.** [Tadir-Gan in August 2018](https://mayafiles.tase.co.il/rpdf/1182001-1183000/P1182043-00.pdf#page=3) disclosed order and financing pressure despite controlling-owner participation. The [FY2019 comparison](https://mayafiles.tase.co.il/rpdf/1285001-1286000/P1285990-00.pdf#page=61) shows total loss narrowing by USD 14.756m as 14.983m of discontinued losses disappeared. Continuing losses **widened** by 0.227m. An operating improvement of 0.721m could not cover 0.948m higher net financing costs. Check refinancing and dilution alongside a plant recovery.
* **Exposure.** The [Bank of Israel on 26/02/2024](https://boi.org.il/en/communication-and-publications/press-releases/the-monetary-committee-decides-on-february-26-2024-to-leave-the-interest-rate-unchanged-at-45-percent/) estimated a seasonally adjusted 5.2% quarterly GDP decline in Q4 2023. [Strauss's March 2024 disclosure](https://mayafiles.tase.co.il/rpdf/1581001-1582000/P1581914-00.pdf#page=229) described an initial surge in staples and different demand for appliances. In the [FY2024 presentation](https://ir.strauss-group.com/wp-content/uploads/2024/08/Reporting-Package-FY-2024-ENG.pdf#page=270), comparable Israel sales rose 6.2% after combining the previous ₪4,074m and ₪793m bases. Israel Coffee sales rose to ₪830m while operating profit fell from ₪107m to ₪95m. Group market share cannot identify product-level retention. Trace actual sourcing, workforce availability, freight, inventory consumption, currency hedges and repricing dates. No general geopolitical multiplier follows.
* **Acquisitions.** [Gilat FY2024](https://www.sec.gov/Archives/edgar/data/897322/000117891325001071/zk2532800.htm) showed Satellite Networks sales up USD 29.647m and gross profit down USD 4.387m after DataPath. Reconcile acquired sales and margin, integration costs, unit economics and financing before assuming organic improvement.

The US filing cohort, deliberately selected commercial issuers, partnership and Israeli examples have different timing and outcomes. Combining them would inflate the evidence. Actual management quality, the return from a controlling owner's actions, unit pricing elasticity, a causal war effect and enforceable backlog remain unresolved across the broader population.

## Use directly with an AI

Invoke `$buffett-davidi-analysis` with a business, as-of date and reporting horizon. For example, ask for a dated comparison of the company's own operating margins, cash after sustaining investment, and performance against identified competitors. Ask what could invalidate the consensus, what evidence would support an intervention, and which next filing could refute it. The [steps and examples](../../../.agents/skills/buffett-davidi-analysis/references/early-warnings.md) work independently of the dashboard.
