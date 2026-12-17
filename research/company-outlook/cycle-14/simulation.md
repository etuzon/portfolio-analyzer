# What the controlled experiments test

[Interactive scenarios](report/index.html#stress) · [Generator](simulate.py) · [Paths](simulation.csv) · [Counts](mechanisms.csv) · [Independent reconstruction](qa/mechanisms.py)

**Question.** Can identical observable changes be consistent with opposite operating outcomes? Compare the same business, initial signed signal and ordinary shocks in three worlds. The signal transmits in the suggested way, transmits differently, or has no link. This is a test of financial reasoning. Its effects are specified by the researcher and do not estimate real probabilities. The generator was locked after the historical analysis and before simulation.

## Units and design

Start with 1,000 units at $100. Hold dollar interest at $1,800 before signed adjustments. The private label for each firm is just an archetype.

| Business | Material / unit | Labor / unit | Fixed cost | Elasticity magnitude | Exposed financing share | Initial pretax margin |
|---|---:|---:|---:|---:|---:|---:|
| Component maker | $46 | $19 | $23,000 | 1.5 | 65% | 10.2% |
| Branded goods | $34 | $14 | $33,000 | 0.6 | 20% | 17.2% |
| Commodity producer | $63 | $10 | $18,500 | 3.2 | 85% | 6.7% |

For each business and each of 23 channels draw 32 distinct sets of shocks with seed 140612. Draw ordinary unit growth uniformly within ±6%, material inflation within ±4%, and wage inflation within ±2.5%. Draw the absolute signal between 2.5% and 14%, alternating signs. Positive and negative deviations reflect a change around an existing level. A negative deal contribution means less acquired activity than the central path. No negative physical stock is assumed. The model does not simulate a balance sheet or estimate feasible capital budgets.

First compute the control with ordinary shocks only. In each alternative, change a single driver. Sales equal units times price plus deal sales. Pretax profit equals units times unit contribution less fixed costs, incremental charges and interest, plus deal or other incremental profit. Pretax margin is 100 times profit divided by sales. All paths require positive units, prices, materials, labor and sales. For price alone, volume is multiplied by the price ratio raised to the negative elasticity. For the rates shock, a signal of +10% means a 1 point financing change on the exposed fraction of $90,000. The capital test changes earnings on $12,000 of incremental spending. Repairs are expensed. Depreciation and investment cash flows would require separate schedules.

**Example.** A 10% increase in finished stock might bring a 4.5% markdown plus $500 carrying cost. A component maker with no other shocks would earn $5,200 on $95,500 of sales, a 5.45% pretax margin. The same buildup for a committed delivery raises units by 12% with price unchanged. That yields $14,400 on $112,000, a 12.86% margin. Relative to the 10.2% starting point both directions are material. Book value alone cannot tell the two apart.

## Mechanisms deliberately held apart

The sign column is the expected effect on margin when the signal rises. Each adverse path changes a single assumption. The detached path suppresses the signal entirely.

| Signal | Sign | If it transmits | Why it could fail | Evidence worth checking at the forecast date |
|---|:---:|---|---|---|
| Raw materials | + | More units shipped | Input inflation | Quantity, purchase commitments and supplier prices |
| Work in progress | + | Higher throughput | Additional labor and rework | Cycle time, rejects and bottlenecks |
| Finished goods | − | Markdown and carrying expense | Planned delivery | Order coverage, cancellations, valuation, age |
| Realized price | + | Higher contribution net of elasticity | Input costs rise faster | Like-for-like units, mix and inflation |
| Units | + | Fixed-cost absorption | Discounting | Net prices, returns and channel stocks |
| Organic growth | + | Continuing demand | Orders pulled forward | Repeat purchases and comparable contracts |
| Acquired activity | + | Attractive incremental margin | Thin profit plus financing | Perimeter, debt and purchase accounting |
| Currency translation | + | Higher translated revenue | Currency-linked inputs | Net cash exposure and hedges |
| Recurring charge | − | Cost persists | Charge ceases | Annual signed reconciliations and cash paid |
| Exceptional gain | + | Gain continues | Nonrecurring income | Disposal, tax or subsidy terms |
| Maintenance burden | − | Expensed repairs continue | Efficiency savings | Distinguish repair, replacement and expansion |
| Incremental return | + | Profitable capacity | Capital consumed without output | Commissioning, capital base and economic life |
| Management execution | + | Fixed-cost reduction | Spending overruns | Original target, deadline, scope and net savings |
| Productivity | + | Labor per unit falls | Implementation costs | Saleable units per hour after scrap |
| Retention | + | Continuing unit sales | Retention through discounting | Cohort prices, churn and renewal economics |
| Orders | + | Backlog ships | Weak conversion | Noncancelable units and lead times |
| Supplier activity | + | More product available | Input cost pressure | Shipments, pricing and customer mix |
| Industry cycle | + | End-market growth | Scarce materials | End demand, capacity and contracts |
| Policy rates | − | Higher debt cost | Floating cash benefit | Reset schedule, net cash and hedges |
| Collections lag | − | Credit losses | Normal volume growth | Receivable aging, contractual terms and collections |
| Product returns | − | Reduced realizations | Returns normalize | Allowances, quality and returns window |
| Expedited freight | − | Additional expense | Profitable urgent orders | Shipment deadlines and margin after freight |
| Support payments | + | Continued benefit | Replacement cost after expiry | Eligibility and sunset clauses |

## Reading the result

The design creates **2,208 unique paired experiments**, 6,624 scenario rows and 2,208 linked no-driver controls. Omit calls for one draw of each sign in every business and channel, leaving 2,070 calls per scenario. Missingness is mechanical. Classify margin moves outside ±0.5 percentage points as directional. Grade both the observed change from the initial period and the isolated change from the same path without its driver. A severe error is a direct up/down reversal.

| Mechanism | Observed hits | Observed severe | Isolated hits | Isolated severe | Isolated flat |
|---|---:|---:|---:|---:|---:|
| Suggested | 1,617 | 184 | 1,969 | 0 | 101 |
| Alternative | 322 | 1,447 | 0 | 1,588 | 482 |
| Detached | 815 | 765 | 0 | 0 | 2,070 |

The high hit rate when the proposed mechanism is imposed reflects how the paths were built. The no-link scenario also produces 815 apparent hits against the initial period through common business noise. Its isolated changes are always exactly zero. Do not pool scenario rows, assign empirical weights to the mechanisms, or use any simulated result for model acceptance. Historical evidence on freight, returns and support payments remains insufficient. These three suggestions deserve source checks only if a corresponding disclosure exists before the forecast.
