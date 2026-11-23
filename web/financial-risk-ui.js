/* Read-only analysis and explicitly dated local evidence; never records trades. */
let financialRiskView={version:0,context:null,account:"",security:"",evidence:null,funding:null};
function financialRiskSelection() {
  if (state.financialSelection) return state.financialSelection;
  try {
    const value=JSON.parse(localStorage.getItem(`financialRiskSelection:${currentUser()?.id || ""}`) || "null");
    if (value && Number.isInteger(value.horizon_days) && value.horizon_days>0 && value.horizon_days<=1827
      && Number.isFinite(value.threshold_pct) && value.threshold_pct>0 && ["terminal","drawdown"].includes(value.loss_definition))return value;
  } catch (_) { /* Use the user-approved starting setting. */ }
  return {...PortfolioFinancialRisk.DEFAULT_SELECTION};
}
function financialRiskModal() {
  if ($("financialRiskModal")) {
    const root=$("financialRiskModal");
    $("financialRiskTitle").textContent=t("Financial risk");
    root.querySelector('.modal-card > .section-note').textContent=`${t("Company finances, scenario losses and historical frequency answer different questions. No overall risk score or future loss probability is inferred.")} ${t("Securities and cash; employee equity and savings without underlying allocations are excluded.")}`;
    root.querySelector('.section-head [data-close]').setAttribute("aria-label",t("Close"));
    return root;
  }
  const root=document.createElement("div");root.id="financialRiskModal";root.className="modal";root.hidden=true;
  root.innerHTML=`<section class="modal-card wide financial-risk-card" role="dialog" aria-modal="true" aria-labelledby="financialRiskTitle"><div class="section-head"><h2 id="financialRiskTitle" tabindex="-1">${esc(t("Financial risk"))}</h2><button type="button" class="icon-button" data-close aria-label="${esc(t("Close"))}">×</button></div><p class="section-note">${esc(t("Company finances, scenario losses and historical frequency answer different questions. No overall risk score or future loss probability is inferred."))} ${esc(t("Securities and cash; employee equity and savings without underlying allocations are excluded."))}</p><div id="financialRiskControls"></div><p id="financialRiskStatus" class="status-line" role="status" aria-live="polite"></p><div id="financialRiskResults"></div><div id="financialRiskEvidence"></div><div id="financialRiskFunding"></div></section>`;
  document.body.append(root);return root;
}
async function openFinancialRisk(account="",security="",opener=document.activeElement) {
  financialRiskModal();
  financialRiskView={version:financialRiskView.version+1,context:null,account,security,evidence:null,funding:null};
  openModal("financialRiskModal",opener);
  const parent=opener?.closest?.(".modal:not([hidden])");
  if(parent && parent.id!=="financialRiskModal") {$("financialRiskModal").dataset.parentModalId=parent.id;parent.inert=true;parent.setAttribute("aria-hidden","true");}
  await loadFinancialRisk();
  if(!$("financialRiskModal").hidden)$("financialRiskTitle").focus({preventScroll:true});
}
async function loadFinancialRisk() {
  const view=financialRiskView,version=++view.version;
  let phase="read";
  if(!view.context)for(const id of ["financialRiskControls","financialRiskResults","financialRiskEvidence","financialRiskFunding"])$(id).replaceChildren();
  $("financialRiskStatus").textContent=t("Loading saved financial evidence…");
  try {
    const context=await api(`/api/portfolio/financial-risk/context?base_currency=${encodeURIComponent(state.baseCurrency)}`);
    if(view!==financialRiskView || version!==view.version)return;
    context.financial_selection=financialRiskSelection();view.context=context;
    phase="display";
    renderFinancialRiskControls();renderFinancialRiskResults();
    $("financialRiskStatus").textContent="";
    await Promise.all([loadFinancialRiskEvidence(),loadFinancialFunding()]);
  } catch (error) {
    if(view!==financialRiskView || version!==view.version)return;
    const message=phase==="display"?"Financial data loaded, but the analysis could not be displayed. Retry; if the problem continues, reload the page.":
      error?.code==="risk_context_stale"?"Portfolio data changed while the analysis was loading. Retry to use the latest saved evidence.":
      error?.code==="risk_context_not_ready"?"Saved evidence is being prepared. Retry in a moment.":
      error?.status===401?"Sign in again to load financial risk.":
      error?.status===403?"Your current permissions do not allow this analysis.":
      "Could not load financial risk. Check the connection and retry.";
    $("financialRiskStatus").innerHTML=`${esc(t(message))} <button type="button" class="secondary compact-button" data-financial-retry>${esc(t("Retry"))}</button>`;
  }
}
function financialRiskField(name,label,value="",type="number",extra="") {
  const numeric=type==="number"?`${/\bstep\s*=/.test(extra)?"":' step="any"'} inputmode="decimal"`:"";
  return `<label class="field"><span>${esc(t(label))}</span><input name="${esc(name)}" ${type==="date"?'type="text" class="date-field" placeholder="dd/mm/yyyy" inputmode="numeric" dir="ltr"':`type="${type}"${numeric}`} value="${esc(type==="date" && value?formatDate(value):value ?? "")}" ${extra} /></label>`;
}
function financialRiskSelect(name,label,value,choices) {
  return `<label class="field"><span>${esc(t(label))}</span><select name="${esc(name)}">${choices.map(([key,text])=>`<option value="${esc(key)}"${String(key)===String(value)?" selected":""}>${esc(t(text))}</option>`).join("")}</select></label>`;
}
function renderFinancialRiskControls() {
  const view=financialRiskView,context=view.context,selection=financialRiskSelection();
  $("financialRiskControls").innerHTML=`<form id="financialRiskSelectionForm" class="financial-risk-fields">${financialRiskSelect("account","Account",view.account,[["","Total portfolio"],...context.accounts.map(a=>[String(a.id),accountLabel(a)])])}${financialRiskField("threshold_pct","Loss threshold (%)",selection.threshold_pct,"number",'min="0.01" required')}${financialRiskField("horizon_days","Period (calendar days)",selection.horizon_days,"number",'min="1" max="1827" step="1" required')}${financialRiskSelect("loss_definition","Loss measured",selection.loss_definition,[["drawdown","Any time from the start"],["terminal","At period end"]])}<button type="submit">${esc(t("Apply"))}</button></form><p class="section-note">${esc(t("Starting setting: 20% loss at any time during 365 days, measured from the starting value. Change the controls to compare another question."))}</p>`;
}
function financialRiskScope() {
  const view=financialRiskView,c=view.context;
  return view.account?{...c,source_issues:c.source_issue_accounts?.length && !c.source_issue_accounts.includes(view.account)?[]:c.source_issues,
    source_issue_accounts:c.source_issue_accounts?.filter(id=>id===view.account),accounts:c.accounts.filter(a=>String(a.id)===view.account),items:c.items.filter(i=>String(i.holding?.account_id)===view.account),transactions:c.transactions.filter(tx=>String(tx.account_db_id)===view.account)}:c;
}
function financialRiskAmount(value,currency=state.baseCurrency) {
  let digits=2;
  try {digits=new Intl.NumberFormat("en",{style:"currency",currency}).resolvedOptions().maximumFractionDigits;} catch { /* Retain the existing display fallback for unknown codes. */ }
  return Number.isFinite(value)?money(value,currency,digits):t("Unknown");
}
function containFinancialRiskTables(root) {
  if(!root)return;
  for(const table of root.querySelectorAll("table")) {
    if(table.parentElement.classList.contains("financial-risk-table-scroll"))continue;
    const wrapper=document.createElement("div");wrapper.className="financial-risk-table-scroll";wrapper.tabIndex=0;
    wrapper.setAttribute("role","region");wrapper.setAttribute("aria-label",t("Scrollable financial data"));
    table.before(wrapper);wrapper.append(table);
  }
}
function financialRiskReason(code) {
  return t(({history_missing:"No saved history is available.",price_history:"Saved dated prices are missing.",fx_history:"Matching historical exchange rates are missing.",stale_history:"Saved history is too old for a current assessment.",insufficient_history:"At least 100 overlapping historical windows are needed to report frequency.",derivative_history_model:"Historical derivative repricing needs additional dated pricing evidence.",nonpositive_equity:"Loss percentage is undefined when net equity is zero, negative or unknown.",selection_required:"Choose a loss threshold, period and definition.",invalid_history:"Some historical observations are invalid.",valuation_stale:"A current dated valuation is missing. Update Prices and reload analysis.",source_positions_unknown:"Future-dated transactions make current positions uncertain. Review Transactions, then reload analysis."})[code] || "Some required evidence is missing.");
}
function financialRiskSecurityMetric(row, field, currency) {
  const status=row[`${field}_status`];
  if(status==="not_applicable")return t("Not applicable");
  if(status==="unknown")return t("Unknown");
  const value=row[field==="duration"?"duration_years":"notional"];
  return Number.isFinite(value)?field==="duration"?fmt(value,2):financialRiskAmount(value,currency):t("Unknown");
}
function financialRiskCreditEvidence(row) {
  const credit=row.credit || {},research=credit.research || {};
  const names={moodys:"Moody’s",sp:"S&P",fitch:"Fitch"};
  const labels={completed_no_rating:"No public rating found",unrated:"Unrated",withdrawn:"Withdrawn",
    conflicting:"Conflicting evidence",stale:"Stale evidence",wrong_scope:"Rating not eligible for this calculation",lookthrough_required:"Underlying ratings required"};
  const primary=credit.opinions?.length?credit.opinions.map(record=>`<bdi dir="ltr">${esc(names[record.agency] || record.agency)}: ${esc(record.rating)}</bdi>`).join(" · ")
    :esc(t(labels[credit.status] || "Unknown"));
  const date=value=>{
    const stamp=value?new Date(value):null;
    return stamp && Number.isFinite(stamp.getTime())?new Intl.DateTimeFormat("en-GB",{timeZone:"Asia/Jerusalem",day:"2-digit",month:"2-digit",year:"numeric"}).format(stamp):t("Unknown");
  };
  const agencies=Array.isArray(research.agencies)?research.agencies:[];
  const agencyLabel=record=>record.research_status==="completed_no_rating"?t("No public rating found")
    :record.stale?t("Stale evidence"):t(({rated:"Rating available",unrated:"Unrated",withdrawn:"Withdrawn",conflicting:"Conflicting evidence"})[record.status] || "Unknown");
  const lines=agencies.map(record=>`${names[record.agency] || record.agency}: ${agencyLabel(record)}${record.checked_at?` · ${t("Last checked")}: ${date(record.checked_at)}`:""}`);
  const explanation=[credit.required?t("A suitable bond rating is required. No public rating found does not complete the credit-risk inputs.")
    :credit.applicability==="optional"?t("Issuer ratings are optional for ordinary-stock scenarios. A completed search does not establish low risk."):t("Credit evidence must match the instrument and rating scope."),
    t("No public rating found is a search result, not confirmation that a rating does not exist.")].join(" ");
  if(!research.checked_at && research.status==="not_checked")return primary;
  const stale=research.research_stale?` · ${t("Old search result")}`:"";
  return `<details class="financial-risk-credit-details"><summary title="${esc([explanation,...lines].join("\n"))}">${primary}${esc(stale)}</summary><p class="section-note">${esc(explanation)}</p><ul>${agencies.map(record=>`<li><bdi dir="ltr">${esc(names[record.agency] || record.agency)}</bdi>: ${esc(agencyLabel(record))}${record.checked_at?` · ${esc(t("Last checked"))}: <bdi>${esc(date(record.checked_at))}</bdi>`:""}</li>`).join("")}</ul></details>`;
}
function financialCurrencyExposure(assessment,context) {
  const exposure=assessment.exposures,base=assessment.base_currency || context.base_currency || state.baseCurrency;
  const amount=value=>financialRiskAmount(value,base);
  const baseLabel=currencyDisplayLabel(base);
  const values=Array.isArray(exposure.currency_values)?exposure.currency_values:[];
  const valueRows=values.map(row=>`<tr><td>${esc(row.currency?currencyDisplayLabel(row.currency):t("Unknown currency"))}</td>${[row.cash_value,row.investment_value,row.total_value].map(value=>`<td><bdi>${esc(amount(value))}</bdi></td>`).join("")}</tr>`).join("");
  const valueExplanation=assistantText("Grouped by each holding or account currency; all amounts are valued in {currency}. Stocks, funds and bonds are included.",{currency:baseLabel});
  const valueTable=()=>`<details><summary>${esc(t("Cash and investment values by currency"))}</summary><p class="section-note">${esc(valueExplanation)}</p><table><thead><tr>${["Currency","Cash","Investments","Total"].map(label=>`<th>${esc(t(label))}</th>`).join("")}</tr></thead><tbody>${valueRows}</tbody></table><p class="section-note">${esc(t("This groups position values, not each company's economic currency risks. Derivatives use position value, not underlying notional. Collateral already included in a position value is counted there once; collateral held in cash remains in Cash. Unknown prices or exchange rates leave affected totals unknown."))}</p>${values.some(row=>row.stale_valuation_count>0)?`<p class="section-note">${esc(t("Uses saved position values. Some prices are missing or stale; see the security table for valuation dates."))}</p>`:""}${assessment.recorded_loans>0?`<p class="section-note">${esc(t("This table shows asset values. Recorded loan balances are shown under Account funding and deducted from net equity."))}</p>`:""}${primaryInputs}</details>`;
  const explanation=assistantText("Currency amounts are net economic exposure valued in {currency}, not cash balances in the row currency.",{currency:baseLabel});
  const basis=assistantText("Percentage base: {amount}. This is gross security exposure plus positive cash and separately recorded collateral.",{amount:amount(exposure.denominator)});
  const rows=exposure.currencies.map(row=>`<tr><td>${esc(currencyDisplayLabel(row.key))}</td><td><bdi>${esc(amount(row.value))}</bdi></td><td><bdi>${esc(Number.isFinite(row.weight_pct)?fmt(row.weight_pct,1)+"%":t("Unknown"))}</bdi></td></tr>`).join("");
  const sources=Array.isArray(exposure.currency_sources)?exposure.currency_sources:[];
  const unmapped=Array.isArray(exposure.currency_unmapped)?exposure.currency_unmapped:[];
  const account=id=>{
    const row=context.accounts?.find(value=>String(value.id)===String(id));
    return row?accountLabel(row):String(id || t("Unknown"));
  };
  const sourceName=row=>row.kind==="cash"?t("Cash balance"):row.kind==="loan"?t("Recorded loans"):row.kind==="collateral"?t("Separately recorded collateral"):[row.parent_symbol && row.parent_symbol!==row.symbol?row.parent_symbol:"",row.symbol].filter(Boolean).join(" → ") || t("Investment exposure");
  const sourceDate=row=>{
    if(row.kind==="cash")return t("Local account ledger");
    if(row.kind==="loan") {const day=context.accounts?.find(account=>String(account.id)===String(row.account_id))?.loan_summary?.as_of;return day?formatDate(day):t("Unknown");}
    const key=row.parent_security_key || row.security_key,symbol=row.parent_symbol || row.symbol;
    const security=assessment.securities.find(value=>String(value.account_id)===String(row.account_id) && (key?value.security_key===key:Boolean(symbol) && value.symbol===symbol));
    return security?.valuation_date?`${formatDate(security.valuation_date)}${security.valuation_status!=="current"?` · ${t("Missing or stale valuation")}`:""}`:t("Unknown");
  };
  const fxDate=quote=>{
    for(const value of [quote.time,quote.date]) {
      if(value===null || value===undefined || value==="")continue;
      const date=new Date(typeof value==="number" && value<1e12?value*1000:value);
      if(Number.isFinite(date.getTime()))return formatDate(date.toISOString().slice(0,10));
    }
    return t("Unknown");
  };
  const fxRows=(context.fx?.quotes || []).filter(row=>row && Number.isFinite(row.quote?.rate) && row.quote.rate>0);
  const fxInputs=fxRows.length?`<h4>${esc(t("Saved exchange-rate inputs"))}</h4><p class="section-note">${esc(t("These saved rates belong to this assessment and may differ from the market ticker. A direct conversion rate takes precedence over its inverse."))}</p><table><thead><tr>${["Currency pair","Rate","Observation date","Source"].map(label=>`<th>${esc(t(label))}</th>`).join("")}</tr></thead><tbody>${fxRows.map(row=>`<tr><td><bdi>${esc(row.pair)}</bdi></td><td><bdi>${esc(fmt(row.quote.rate,6))}</bdi></td><td><bdi>${esc(fxDate(row.quote))}</bdi></td><td>${esc(Object.keys(row.status || {}).map(name=>typeof providerDisplayName==="function"?providerDisplayName(name):name).join(" · ") || t("Unknown"))}</td></tr>`).join("")}</tbody></table>`:"";
  const valueSources=Array.isArray(exposure.currency_value_sources)?exposure.currency_value_sources:[];
  const primaryInputs=valueSources.length?`<details><summary>${esc(t("Show cash and investment inputs"))}</summary><p class="section-note">${esc(t("These are the signed account cash and individual position values included above, converted to the reporting currency using this assessment's saved FX inputs."))}</p><table><thead><tr>${["Currency","Source","Account","Valuation date or ledger","Value in reporting currency"].map(label=>`<th>${esc(t(label))}</th>`).join("")}</tr></thead><tbody>${valueSources.map(row=>`<tr><td>${esc(row.currency?currencyDisplayLabel(row.currency):t("Unknown currency"))}</td><td><bdi>${esc(sourceName(row))}</bdi></td><td>${esc(account(row.account_id))}</td><td>${esc(sourceDate(row))}</td><td><bdi>${esc(amount(row.value))}</bdi></td></tr>`).join("")}</tbody></table>${fxInputs}</details>`:"";
  const breakdown=sources.length?`<details><summary>${esc(t("Show currency calculation inputs"))}</summary><p class="section-note">${esc(t("Adding the signed contributions for each currency gives the net amount above. Investment values use saved holdings, prices, exchange rates and supported economic currency allocations; cash uses the local account balance."))}</p><table><thead><tr>${["Currency","Source","Account","Valuation date or ledger","Contribution in reporting currency"].map(label=>`<th>${esc(t(label))}</th>`).join("")}</tr></thead><tbody>${sources.map(row=>`<tr><td>${esc(currencyDisplayLabel(row.currency))}</td><td><bdi>${esc(sourceName(row))}</bdi></td><td>${esc(account(row.account_id))}</td><td>${esc(sourceDate(row))}</td><td><bdi>${esc(amount(row.value))}</bdi></td></tr>`).join("")}</tbody></table>${fxInputs}</details>`:"";
  const missing=unmapped.length?`<details><summary>${esc(t("Investments without a supported currency breakdown"))}</summary><p class="section-note">${esc(t("These investments remain in the gross percentage base but are not assigned to a currency without supporting evidence."))}</p><table><thead><tr><th>${esc(t("Security"))}</th><th>${esc(t("Account"))}</th><th>${esc(t("Exposure valued in reporting currency"))}</th></tr></thead><tbody>${unmapped.map(row=>`<tr><td><bdi>${esc(row.symbol)}</bdi></td><td>${esc(account(row.account_id))}</td><td><bdi>${esc(amount(row.value))}</bdi></td></tr>`).join("")}</tbody></table></details>`:assessment.gaps?.some(row=>["economic_fx","fund_lookthrough"].includes(row.code))?`<p class="section-note">${esc(t("Some investments lack a supported currency breakdown."))}</p>`:"";
  return `${valueTable()}<details><summary>${esc(t("Economic currency breakdown (supported inputs only)"))}</summary><p class="section-note">${esc(explanation)}</p><table><thead><tr><th>${esc(t("Currency exposure"))}</th><th>${esc(assistantText("Net exposure ({currency})",{currency:baseLabel}))}</th><th>${esc(t("Absolute net exposure / gross base"))}</th></tr></thead><tbody>${rows}</tbody></table><p class="section-note">${esc(basis)} ${esc(t("Percentages use the absolute net amount per currency. Offsetting positions and missing currency allocations mean the rows do not necessarily add to 100%."))}</p>${breakdown}${missing}</details>`;
}
function renderFinancialRiskResults() {
  const view=financialRiskView;if(!view.context)return;
  const context=financialRiskScope();context.financial_selection=financialRiskSelection();
  const snapshot=riskHistoryCalculate(context),risk=snapshot.total,assessment=risk.assessment;
  if(!assessment) {$("financialRiskResults").textContent=t("Some required evidence is missing.");return;}
  view.assessment=assessment;
  const fact=(label,value)=>`<div><dt>${esc(t(label))}</dt><dd>${esc(value)}</dd></div>`;
  const severe=assessment.severe,h=assessment.historical;
  const tables=["issuers","sectors","countries","currencies"].map(key=>key==="currencies"?financialCurrencyExposure(assessment,context):`<details><summary>${esc(t(({issuers:"Issuer exposure",sectors:"Sector exposure",countries:"Country exposure",currencies:"Currency exposure"})[key]))}</summary><table><thead><tr><th>${esc(t("Exposure"))}</th><th>${esc(t("Amount"))}</th><th>${esc(t("Share of gross exposure and cash assets"))}</th></tr></thead><tbody>${assessment.exposures[key].map(row=>`<tr><td>${esc(key==="countries"?countryName(row.key):key==="currencies"?currencyDisplayLabel(row.key):row.key)}</td><td><bdi>${esc(financialRiskAmount(row.value))}</bdi></td><td><bdi>${Number.isFinite(row.weight_pct)?esc(fmt(row.weight_pct,1))+"%":esc(t("Unknown"))}</bdi></td></tr>`).join("")}</tbody></table></details>`).join("");
  const scenarios=severe.scenarios.filter(s=>s.complete).sort((a,b)=>b.loss-a.loss);
  const securityTable=`<h3>${esc(t("Security market, credit and liquidity exposure"))}</h3><table><thead><tr>${["Security","Position value","Derivative notional exposure","Valuation date","Credit evidence","Bond duration (years)","Average daily volume (20 days)"].map(label=>`<th>${esc(t(label))}</th>`).join("")}</tr></thead><tbody>${assessment.securities.map(row=>`<tr><td><bdi>${esc(row.symbol)}</bdi></td><td><bdi>${esc(financialRiskAmount(row.market_value))}</bdi></td><td><bdi>${esc(financialRiskSecurityMetric(row,"notional",assessment.base_currency))}</bdi></td><td><bdi>${esc(row.valuation_date?formatDate(row.valuation_date):t("Unknown"))}</bdi>${row.valuation_status!=="current"?`<small>${esc(t("Missing or stale valuation"))}</small>`:""}</td><td>${financialRiskCreditEvidence(row)}</td><td>${esc(financialRiskSecurityMetric(row,"duration",assessment.base_currency))}</td><td>${Number.isFinite(row.liquidity?.average_daily_volume_20d)?esc(fmt(row.liquidity.average_daily_volume_20d,0)):esc(t("Unknown"))}</td></tr>`).join("")}</tbody></table><p class="section-note">${esc(t("Company strength is separate from a security's price, credit and trading liquidity. Bond duration and derivative notional are not applicable to ordinary shares and are not missing stock-risk inputs. Average volume does not establish executable market depth, bid-ask spread or the time needed to sell."))}</p>`;

  const fundingMetric=(row,field,status)=>row[status]==="not_applicable"?t("Not applicable")
    :row[status]==="unknown"?t("Unknown"):financialRiskAmount(row[field],assessment.base_currency);
  const fundingTable=`<h3>${esc(t("Account funding"))}</h3><table class="financial-risk-funding-table"><thead><tr>${["Account","Negative cash","Recorded loans","Annual loan interest estimate","Futures loss cash requirement","Futures collateral shortfall","Loans"].map(label=>`<th${label==="Annual loan interest estimate"?` title="${esc(t("Annualized cost at the current principal and interest rate; future repayments and rate changes are excluded."))}"`:""}>${esc(t(label))}</th>`).join("")}</tr></thead><tbody>${assessment.funding.map(f=>`<tr><td><bdi dir="auto">${esc(accountLabel(context.accounts.find(a=>String(a.id)===f.account_id) || {}))}</bdi></td><td><bdi>${esc(financialRiskAmount(f.negative_cash,assessment.base_currency))}</bdi></td><td><bdi>${esc(fundingMetric(f,"recorded_loans","loan_balance_status"))}</bdi></td><td><bdi>${esc(fundingMetric(f,"loan_annual_interest","annual_interest_status"))}</bdi></td><td><bdi>${esc(fundingMetric(f,"variation_margin","variation_margin_status"))}</bdi></td><td><bdi>${esc(fundingMetric(f,"margin_call","margin_call_status"))}</bdi></td><td><button type="button" class="secondary compact-button" data-account-loans="${esc(f.account_id)}">${esc(t("Loans"))}</button></td></tr>`).join("")}</tbody></table><p class="section-note">${esc(t("Loan balances reduce net equity. Negative cash remains separate and can represent additional borrowing."))} ${esc(t("Negative cash remains visible in each account. Other accounts' cash is not assumed transferable or eligible collateral. Unknown broker rules mean margin calls and forced liquidation remain unquantified."))}</p>`;
  $("financialRiskResults").innerHTML=`${context.source_issues?.includes("future_transactions")?`<p class="status-line" role="status">${esc(t("Future-dated transactions make current positions uncertain. Review Transactions, then reload analysis."))}</p>`:""}<p class="section-note">${esc(t("As of"))}: <bdi>${esc(formatDate(assessment.as_of))}</bdi> · ${esc(t("Model"))}: <bdi>${esc(assessment.model)}</bdi></p><dl class="financial-risk-facts">${fact("Net equity",financialRiskAmount(assessment.net_equity))}${fact("Gross economic exposure",financialRiskAmount(assessment.gross_exposure))}${fact("Largest supported severe scenario loss",financialRiskAmount(severe.loss))}${fact("Loss as a percentage of net equity",Number.isFinite(severe.loss_pct)?fmt(severe.loss_pct,2)+"%":t("Unknown"))}</dl><p class="section-note">${esc(t("The severe cases include a 99% single-issuer share drop and a 200% price increase. These are illustrative assumptions, not maximum losses or probabilities."))} ${severe.status!=="ok"?esc(t("Scenario coverage is incomplete. Supported cases are shown; missing evidence does not mean zero risk.")):""}</p><details><summary>${esc(t("Supported severe scenarios"))}</summary><table><thead><tr><th>${esc(t("Scenario"))}</th><th>${esc(t("Loss"))}</th><th>${esc(t("Loss as a percentage of net equity"))}</th></tr></thead><tbody>${scenarios.map(s=>`<tr><td>${esc(financialScenarioLabel(s.name))}</td><td><bdi>${esc(financialRiskAmount(s.loss))}</bdi></td><td>${Number.isFinite(s.loss_pct)?esc(fmt(s.loss_pct,2))+"%":esc(t("Unknown"))}</td></tr>`).join("")}</tbody></table></details><details><summary>${esc(t("Existing instantaneous stress loss"))}</summary>${riskBadge(risk)}<p class="section-note">${esc(t("The existing stress-loss model and its saved history keep their original meaning. This is separate from company finances and historical frequency."))}</p></details><h3>${esc(t("Historical downside"))}</h3><p class="section-note">${esc(t("Price basis"))}: ${esc(t(h.basis==="adjusted_close"?"Adjusted close":"Unadjusted close"))}</p><dl class="financial-risk-facts">${fact("Historical VaR (95%)",financialRiskAmount(h.var))}${fact("Historical expected shortfall (95%)",financialRiskAmount(h.expected_shortfall))}${fact("Observed loss frequency",Number.isFinite(h.event_frequency_pct)?fmt(h.event_frequency_pct,2)+"%":t("Unknown"))}${fact("Historical windows",String(h.sample_count))}${fact("History period",h.from && h.to?`${formatDate(h.from)} – ${formatDate(h.to)}`:t("Unknown"))}</dl><p class="section-note">${esc(h.reason?financialRiskReason(h.reason):t("Historical windows overlap and are not independent. Observed frequency is not a prediction of the next year's probability."))} ${esc(t("Current positions and signed cash are held fixed along matching historical price and exchange-rate paths. Missing histories remain unavailable."))}</p><h3>${esc(t("Exposure and concentration"))}</h3><p class="section-note">${esc(t("Gross exposures use signed position values for ordinary securities and underlying notional for derivatives. Option notional is not delta exposure; hedges are assessed together in scenarios."))}</p>${tables}<p class="section-note">${esc(t("Unresolved underlying exposure"))}: <bdi>${esc(financialRiskAmount(assessment.exposures.unresolved_value))}</bdi>. ${esc(t("More symbols alone do not establish diversification. Fund managers are not the underlying investments."))}</p>${securityTable}${fundingTable}`;
  if(typeof containFinancialRiskTables === "function")containFinancialRiskTables($("financialRiskResults"));
  if(typeof mountRiskChatActions === "function")mountRiskChatActions();
  const historyNote=document.createElement("p");historyNote.className="section-note";historyNote.textContent=t("Historical paths use daily closing observations, so intraday drops are unobserved. Each endpoint is the first common observation on or after the requested calendar date, within seven days; actual sample dates remain visible.");
  const historyHeading=[...$("financialRiskResults").querySelectorAll("h3")].find(node=>node.textContent===t("Historical downside"));
  if(historyHeading)historyHeading.after(historyNote);else $("financialRiskResults").append(historyNote);
}
function financialScenarioLabel(name) {
  let text=name,fx="";
  if(text.endsWith(":fx_down")){text=text.slice(0,-8);fx=t("Foreign currency weakens");}
  if(text.endsWith(":fx_up")){text=text.slice(0,-6);fx=t("Foreign currency strengthens");}
  const pos=text.indexOf(":"),key=pos<0?text:text.slice(0,pos),issuer=pos<0?"":text.slice(pos+1);
  return [t(({market_down:"Market decline",market_up:"Market increase",issuer_near_total:"Issuer share loss of 99%",issuer_jump:"Issuer price increase of 200%",volatility_up:"Volatility increases by 10 percentage points",volatility_down:"Volatility decreases by 10 percentage points",sector_down:"Sector decline of 50%",economic_country_down:"Economic country decline of 50%"})[key] || "Adverse scenario"),issuer,fx].filter(Boolean).join(" · ");
}
const FINANCIAL_COMPANY_FIELDS=[["revenue","Revenue"],["net_income","Net income"],["operating_income","Operating income"],["interest_expense","Interest expense"],["operating_cash_flow","Operating cash flow"],["capital_expenditures","Capital expenditure"],["cash","Cash"],["current_assets","Current assets"],["current_liabilities","Current liabilities"],["long_term_debt","Long-term debt"],["total_debt","Total debt"],["debt_due_12m","Debt due within 12 months"],["committed_facilities","Committed credit facilities"]];
function financialRiskRegisteredSecurities() {
  const view=financialRiskView,c=view.context || {},rows=new Map();
  for(const item of (c.items || []).filter(i=>!view.account || String(i.holding?.account_id)===view.account)) {
    const key=item.financial_risk?.security_key || item.stress_risk?.security_key;
    if(key)rows.set(key,item);
  }
  for(const row of c.registered_securities || [])if(row.security_key && !rows.has(row.security_key))rows.set(row.security_key,{holding:row,financial_risk:{security_key:row.security_key}});
  return [...rows.entries()];
}
function financialRiskUnderlyingChoices(savedKey) {
  const choices=financialRiskRegisteredSecurities().filter(([key])=>key!==financialRiskView.security).map(([key,item])=>[key,
    [item.holding.symbol,item.holding.name,item.holding.currency?currencyDisplayLabel(item.holding.currency):""].filter(Boolean).join(" · ")]);
  if(savedKey && !choices.some(([key])=>key===savedKey))choices.unshift([savedKey,"Saved underlying"]);
  return [["","Choose underlying security"],...choices];
}
function financialRiskCurrencyChoices(saved) {
  return [["","Unknown"],...[...new Set([...(typeof currencyCodes==="function"?currencyCodes():["ILS","USD","EUR"]),saved].filter(Boolean))].map(code=>[code,currencyDisplayLabel(code)])];
}
function financialRiskUnderlyingActions(item,evidence) {
  const keys=new Set(),contract=evidence.contract || item?.financial_risk?.contract || {};
  if(contract.underlying_key)keys.add(contract.underlying_key);
  const metadata=item?.stress_risk || {},children=metadata.lookthrough_verified===true?metadata.lookthrough || metadata.fund_components || []:[];
  for(const child of children) {
    const key=child.item?.financial_risk?.security_key || child.item?.stress_risk?.security_key || child.security_key;
    if(key)keys.add(key);
  }
  const matches=financialRiskRegisteredSecurities().filter(([key,row])=>key!==financialRiskView.security
    && (keys.has(key) || keys.has(row.stress_risk?.issuer_id)));
  return matches.length?`<div class="financial-risk-actions">${matches.map(([key,row])=>`<button type="button" class="secondary compact-button" data-financial-underlying="${esc(key)}">${esc(t("View underlying company"))}: <bdi>${esc(row.holding.symbol)}</bdi></button>`).join("")}</div>`:"";
}
function applyFinancialContractFields() {
  const form=$("financialRiskEvidenceForm");if(!form)return;
  const kind=form.elements.namedItem("contract.kind")?.value;
  const common=new Set(["kind","as_of","source_url","notes","underlying_key","underlying_currency","underlying_price","multiplier","maturity_date","settlement","market_value_basis","margin_account_id"]);
  const option=new Set(["option_type","strike","exercise_style","quote_basis","implied_volatility","risk_free_rate","dividend_yield","premium_fully_paid"]);
  const future=new Set(["futures_price","unsettled_pnl","margin_posted","margin_account_id","margin_in_cash"]);
  for(const field of form.querySelectorAll('[name^="contract."]')) {
    const key=field.name.slice(9),active=key==="kind" || Boolean(kind) && (common.has(key) || kind==="option" && option.has(key) || kind==="future" && future.has(key))
      && !(key==="unsettled_pnl" && form.elements.namedItem("contract.market_value_basis")?.value==="posted_margin");
    field.closest("label").hidden=!active;field.disabled=!active || !canWrite();
  }
  const basis=form.elements.namedItem("contract.market_value_basis");
  if(basis)for(const choice of basis.options)choice.disabled=kind==="option" && !["","market_value"].includes(choice.value);
}
function financialRiskPositionContract(evidence,accountId) {
  const contract={...(evidence.local_data?.contract || evidence.contract || {})};
  for(const key of ["unsettled_pnl","margin_posted","margin_in_cash","margin_account_id","premium_fully_paid"])delete contract[key];
  const position=evidence.position_values?.[accountId];
  if(accountId) {
    for(const key of ["as_of","source_url","notes"])delete contract[key];
    contract.margin_account_id=accountId;
    if(position)Object.assign(contract,position);
  }
  return contract;
}
function financialRiskPositionMessage(accountId) {
  return financialRiskView.evidence?.position_values?.[accountId]?.binding_status==="unavailable"
    ?t("Position trades changed after this evidence was saved. Review the retained amounts and source date, then save fresh position evidence."):"";
}
function loadFinancialRiskPositionFields(accountId) {
  const form=$("financialRiskEvidenceForm"),evidence=financialRiskView.evidence;if(!form || !evidence)return;
  const contract=financialRiskPositionContract(evidence,accountId);
  if(!accountId)for(const key of ["as_of","source_url","notes"])delete contract[key];
  for(const key of ["as_of","source_url","notes","unsettled_pnl","margin_posted","margin_in_cash","premium_fully_paid","market_value_basis"]) {
    const field=form.elements.namedItem(`contract.${key}`);if(!field)continue;
    field.value=key==="as_of" && contract[key]?formatDate(contract[key]):String(contract[key] ?? "");
    field.removeAttribute("aria-invalid");
  }
  applyFinancialContractFields();
  const status=$("financialRiskEvidenceStatus");if(status)status.textContent=financialRiskPositionMessage(accountId);
}
async function loadFinancialRiskEvidence() {
  const view=financialRiskView,c=view.context;if(!c)return;
  const requestVersion=view.evidenceVersion=(view.evidenceVersion || 0)+1;
  const securities=financialRiskRegisteredSecurities();
  if(!securities.some(([key])=>key===view.security))view.security=securities[0]?.[0] || "";
  const target=$("financialRiskEvidence");target.innerHTML=`<h3>${esc(t("Company and security evidence"))}</h3>${financialRiskSelect("financialSecurity","Security",view.security,securities.map(([key,item])=>[key,[item.holding.symbol,item.holding.name,item.holding.currency?currencyDisplayLabel(item.holding.currency):""].filter(Boolean).join(" · ")]))}<div id="financialRiskSecurityEvidence"></div>`;
  if(!view.security)return;
  try {
    const key=view.security,evidence=await api(`/api/financial-risk/inputs?security_key=${encodeURIComponent(key)}`);
    if(view!==financialRiskView || view.security!==key || view.evidenceVersion!==requestVersion)return;
    view.evidence=evidence;renderFinancialSecurityEvidence();
  } catch (_) {if(view===financialRiskView && view.evidenceVersion===requestVersion)$("financialRiskSecurityEvidence").innerHTML=`<p class="status-line" role="status">${esc(t("Could not load evidence. Select Retry to load it again."))}</p><button type="button" class="secondary compact-button" data-financial-evidence-retry>${esc(t("Retry"))}</button>`;}
}
function renderFinancialSecurityEvidence() {
  const view=financialRiskView,e=view.evidence;if(!e)return;
  const selectedItem=financialRiskRegisteredSecurities().find(([key])=>key===view.security)?.[1];
  const companyApplicable=e.company_applicable!==false && !["ETF","FUND","MUTUALFUND","OPTION","FUTURE"].includes(String(selectedItem?.holding?.asset_class || "").toUpperCase()) && !selectedItem?.financial_risk?.contract?.kind;
  const company=e.company || {},assessment=PortfolioFinancialRisk.companyAssessment(company,e.as_of),local=e.local_data || {},c=local.company || {};
  const positionAccount=view.account || String(selectedItem?.holding?.account_id || "") || local.contract?.margin_account_id || "";
  const contract=financialRiskPositionContract(e,positionAccount);
  const ratios=[["interest_coverage","Interest coverage (times)"],["current_ratio","Current ratio (times)"],["free_cash_flow","Free cash flow"],["net_margin_pct","Net margin (%)"],["fcf_margin_pct","FCF margin (%)"],["net_debt","Net debt"],["refinancing_gap","Near-term refinancing gap"]];
  const amount=value=>Number.isFinite(value)?fmt(value,2):t("Unknown");
  const raw=FINANCIAL_COMPANY_FIELDS.map(([key,label])=>`<tr><td>${esc(t(label))}</td><td><bdi>${esc(amount(assessment.metrics[key]))}</bdi></td></tr>`).join("");
  $("financialRiskSecurityEvidence").innerHTML=`<p class="section-note">${esc(t("Fiscal period"))}: <bdi>${esc(company.period_start?formatDate(company.period_start):t("Unknown"))} – ${esc(company.fiscal_date?formatDate(company.fiscal_date):t("Unknown"))}</bdi> · ${esc(t("Published"))}: <bdi>${esc(company.filing_date?formatDate(company.filing_date):t("Unknown"))}</bdi> · ${esc(company.currency?currencyDisplayLabel(company.currency):t("Unknown"))}</p><p class="section-note">${esc(t(company.verification_status==="user_entered"?"Local assumptions; not independently verified.":"Saved provider evidence; review its date and source."))} ${esc(t("Missing or stale reports do not produce a company risk score."))}</p>${companyApplicable?`<table><tbody>${raw}${ratios.map(([key,label])=>`<tr><td>${esc(t(label))}</td><td><bdi>${esc(amount(assessment.ratios[key]))}</bdi></td></tr>`).join("")}</tbody></table>`:""}${assessment.specialized?`<p class="section-note">${esc(t("Financial businesses require specialized capital, liquidity, asset-quality and earnings evidence. Industrial-company ratios are not substituted."))}</p>`:""}<p class="section-note">${esc(t(companyApplicable?"Business concentration, refinancing and liquidity remain unknown where dated disclosures are missing.":"Choose the registered underlying company for company finances. Fund-manager finances do not assess the fund holdings."))}</p>${company.source_url?`<a href="${esc(company.source_url)}" target="_blank" rel="noopener noreferrer">${esc(t("Source"))}</a>`:""}${!companyApplicable?financialRiskUnderlyingActions(selectedItem,e):""}<details><summary>${esc(t("Edit local financial evidence"))}</summary><form id="financialRiskEvidenceForm"><fieldset ${canWrite() && companyApplicable?"":"disabled"}><legend>${esc(t("Company reports"))}</legend><p class="section-note">${esc(t("Enter amounts in the report currency, using full currency units. Blank fields remain unknown. A complete annual period and publication date are required."))}</p><div class="financial-risk-fields">${financialRiskProvenance("company",c)}${financialRiskField("company.period_start","Period start",c.period_start,"date")}${financialRiskField("company.fiscal_date","Fiscal period end",c.fiscal_date,"date")}${financialRiskField("company.filing_date","Publication date",c.filing_date,"date")}${financialRiskSelect("company.currency","Report currency",c.currency || "",financialRiskCurrencyChoices(c.currency))}${financialRiskField("company.sector","Sector",c.sector,"text")}${financialRiskField("company.industry","Industry",c.industry,"text")}${FINANCIAL_COMPANY_FIELDS.map(([key,label])=>financialRiskField(`company.metrics.${key}`,label,c.metrics?.[key])).join("")}</div><label class="field"><span>${esc(t("Business exposures: type, name, percent; one per line"))}</span><textarea name="company.business_exposures" rows="3">${esc((c.business_exposures || []).map(r=>`${r.dimension}, ${r.key}, ${r.weight*100}`).join("\n"))}</textarea></label><p class="section-note">${esc(t("Types: customer, supplier, segment, sector, country, currency. Disclosed weights may be partial; they are not normalized."))}</p><details><summary>${esc(t("Specialized financial-business evidence"))}</summary><p class="section-note">${esc(t("Ratios below use percent; debt/EBITDA uses times. FFO, capital, reserves and assets use report currency units."))}</p><div class="financial-risk-fields">${["cet1_ratio","tier1_ratio","nonperforming_assets_ratio","liquidity_coverage_ratio","net_interest_margin","solvency_ratio","combined_ratio","ffo","debt_to_ebitda","occupancy_rate","unencumbered_assets","regulated_capital","capital_requirement","technical_reserves"].map(key=>financialRiskField(`company.specialized.${key}`,financialSpecializedLabel(key),c.specialized?.[key]===undefined?"":financialSpecializedPercent(key)?c.specialized[key]*100:c.specialized[key])).join("")}</div></details></fieldset><fieldset ${canWrite()?"":"disabled"}><legend>${esc(t("Derivative contract"))}</legend><p class="section-note">${esc(t("Contract terms apply to this exact security. Quantity is contracts; the multiplier gives underlying units per contract. Posted margin is collateral, not the maximum loss."))}</p><p class="section-note">${esc(t("Choose Position account before entering position amounts. Changing the account loads its saved amounts and source details, or blanks when none are saved. Unsaved position fields are replaced; save before switching accounts."))}</p><p class="section-note">${esc(t("Enter unsettled P/L and posted margin as total position amounts in the derivative settlement currency, not per-contract amounts."))} <bdi>${esc(selectedItem?.holding?.currency?currencyDisplayLabel(selectedItem.holding.currency):t("Unknown"))}</bdi></p><div class="financial-risk-fields">${financialRiskSelect("contract.kind","Contract kind",contract.kind || "",[["","Not a derivative"],["option","Option"],["future","Future"]])}${financialRiskSelect("contract.margin_account_id","Position account",contract.margin_account_id || "",[["","Unknown"],...view.context.accounts.map(a=>[String(a.id),accountLabel(a)])])}${financialRiskProvenance("contract",contract)}${financialRiskSelect("contract.underlying_key","Underlying security",contract.underlying_key || "",financialRiskUnderlyingChoices(contract.underlying_key))}${financialRiskSelect("contract.underlying_currency","Underlying currency",contract.underlying_currency || "",financialRiskCurrencyChoices(contract.underlying_currency))}${financialRiskField("contract.underlying_price","Underlying price",contract.underlying_price)}${financialRiskField("contract.multiplier","Contract multiplier",contract.multiplier)}${financialRiskField("contract.maturity_date","Maturity date",contract.maturity_date,"date")}${financialRiskSelect("contract.option_type","Option type",contract.option_type,[["","Unknown"],["call","Call"],["put","Put"]])}${financialRiskField("contract.strike","Strike price",contract.strike)}${financialRiskSelect("contract.exercise_style","Exercise style",contract.exercise_style,[["","Unknown"],["european","European"],["american","American"]])}${financialRiskSelect("contract.settlement","Settlement",contract.settlement,[["","Unknown"],["cash","Cash"],["physical","Physical delivery"]])}${financialRiskSelect("contract.quote_basis","Quote basis",contract.quote_basis,[["","Unknown"],["per_unit","Per underlying unit"],["per_contract","Per contract"]])}${financialRiskField("contract.implied_volatility","Implied volatility (%)",contract.implied_volatility===undefined?"":contract.implied_volatility*100)}${financialRiskField("contract.risk_free_rate","Annual risk-free rate (%)",contract.risk_free_rate===undefined?"":contract.risk_free_rate*100)}${financialRiskField("contract.dividend_yield","Dividend yield (%)",contract.dividend_yield===undefined?"":contract.dividend_yield*100)}${financialRiskField("contract.futures_price","Current futures settlement price",contract.futures_price)}${financialRiskField("contract.unsettled_pnl","Current unsettled profit or loss",contract.unsettled_pnl)}${financialRiskSelect("contract.market_value_basis","Recorded position value represents",contract.market_value_basis,[["","Unknown"],["market_value","Market value"],["unsettled_pnl","Unsettled profit or loss"],["posted_margin","Posted margin"]])}${financialRiskSelect("contract.premium_fully_paid","Option premium fully paid",String(contract.premium_fully_paid ?? ""),[["","Unknown"],["true","Yes"],["false","No"]])}${financialRiskField("contract.margin_posted","Posted margin amount",contract.margin_posted)}${financialRiskSelect("contract.margin_in_cash","Posted margin included in recorded cash",String(contract.margin_in_cash ?? ""),[["","Unknown"],["true","Yes"],["false","No"]])}</div></fieldset><p id="financialRiskEvidenceStatus" class="status-line" role="status"></p><div class="financial-risk-actions"><button type="submit" ${canWrite()?"":"disabled"}>${esc(t("Save local evidence"))}</button><button type="button" class="secondary compact-button" data-clear-financial-evidence ${canWrite()?"":"disabled"}>${esc(t("Clear local evidence"))}</button></div></form></details>`;
  $("financialRiskSecurityEvidence").insertAdjacentHTML("afterbegin",typeof riskChatButton === "function"?riskChatButton("company",{account:(view.context.items || []).some(i=>i.financial_risk?.security_key===view.security && String(i.holding?.account_id)===view.account)?view.account:"",security:view.security}):"");
  applyFinancialContractFields();
  $("financialRiskEvidenceStatus").textContent=financialRiskPositionMessage(positionAccount);
  containFinancialRiskTables($("financialRiskSecurityEvidence"));
}
function financialSpecializedPercent(key) {return /ratio$|margin$|rate$/.test(key);}
function financialSpecializedLabel(key) {return ({cet1_ratio:"CET1 capital ratio (%)",tier1_ratio:"Tier 1 capital ratio (%)",nonperforming_assets_ratio:"Nonperforming assets (%)",liquidity_coverage_ratio:"Liquidity coverage (%)",net_interest_margin:"Net interest margin (%)",solvency_ratio:"Solvency ratio (%)",combined_ratio:"Combined ratio (%)",ffo:"Funds from operations",debt_to_ebitda:"Debt / EBITDA (times)",occupancy_rate:"Occupancy (%)",unencumbered_assets:"Unencumbered assets",regulated_capital:"Regulated capital",capital_requirement:"Capital requirement",technical_reserves:"Technical reserves"})[key];}
function financialRiskProvenance(prefix,data) {
  return financialRiskField(`${prefix}.as_of`,"Evidence date",data.as_of,"date")+financialRiskField(`${prefix}.source_url`,"Source URL",data.source_url,"url")+`<label class="field financial-risk-wide-field"><span>${esc(t("Source or assumption notes"))}</span><textarea name="${esc(prefix)}.notes" rows="2">${esc(data.notes || "")}</textarea></label>`;
}
function financialRiskDraft(form) {
  const result={company:{},contract:{}};
  for(const [name,raw] of new FormData(form)) {
    const value=String(raw).trim();if(!value)continue;
    const [section,key,metric]=name.split(".");if(!result[section])continue;
    const invalid=code=>{const error=new Error(code);error.fieldName=name;throw error;};
    let normalized=value;
    if(["as_of","fiscal_date","filing_date","period_start","maturity_date","repayment_date"].includes(key)) {normalized=parseDateInput(value);if(!normalized)invalid("date");}
    else if(key==="business_exposures") normalized=value.split("\n").filter(Boolean).map(line=>{const cells=line.split(",").map(s=>s.trim());if(cells.length!==3 || !Number.isFinite(Number(cells[2])))invalid("exposure");return {dimension:({לקוח:"customer",ספק:"supplier",מגזר:"segment",ענף:"sector",מדינה:"country",מטבע:"currency"})[cells[0]] || cells[0],key:cells[1],weight:Number(cells[2])/100};});
    else if(metric || ["underlying_price","multiplier","strike","implied_volatility","risk_free_rate","dividend_yield","futures_price","unsettled_pnl","margin_posted","annual_rate","eligible_collateral","maintenance_requirement","available_cash"].includes(key)) {
      normalized=Number(value);if(!Number.isFinite(normalized))invalid("number");
      if(["implied_volatility","risk_free_rate","dividend_yield","annual_rate"].includes(key) || key==="specialized" && financialSpecializedPercent(metric))normalized/=100;
    } else if(["premium_fully_paid","margin_in_cash","transferable"].includes(key))normalized=value==="true";
    if(metric) {(result[section][key] ||= {})[metric]=normalized;}else result[section][key]=normalized;
  }
  if(!result.contract.kind)result.contract={};
  return result;
}
function financialRiskFormError(form,status,error,funding=false) {
  if(!funding && error.message==="financial_risk_position_observation_predates_trade") {
    status.textContent=t("The evidence date must be on or after this position's latest trade date. Review the amounts and trade dates, then save current evidence.");
    const date=form.elements.namedItem("contract.as_of");date?.setAttribute("aria-invalid","true");date?.focus();return;
  }
  const fieldName=funding?error.fieldName?.replace(/^company\./,"funding."):error.fieldName;
  const field=fieldName?form.elements.namedItem(fieldName):null;
  if(field) {
    status.textContent=t(({date:"Enter valid dates in dd/mm/yyyy format.",number:"Enter a finite number or leave the field empty.",exposure:"Enter one exposure per line: type, name, percent."})[error.message] || "Check the highlighted field.");
    field.setAttribute("aria-invalid","true");field.focus();
  } else status.innerHTML=`${esc(t("Could not save. Check dates, units and source details. If the evidence changed, reload it before retrying."))} ${esc(t("Copy any changes you want to keep before reloading saved evidence."))} <button type="button" class="secondary compact-button" ${funding?"data-financial-funding-retry":"data-financial-evidence-retry"}>${esc(t("Reload saved evidence"))}</button>`;
}
async function saveFinancialRiskEvidence(clear=false) {
  const view=financialRiskView,e=view.evidence;if(!e || !canWrite() || view.saving)return;
  const requestedSecurity=view.security;
  view.evidenceVersion=(view.evidenceVersion || 0)+1;
  const status=$("financialRiskEvidenceStatus"),form=$("financialRiskEvidenceForm");
  try {
    const data=clear?undefined:financialRiskDraft(form);view.saving=true;
    form.querySelectorAll("button").forEach(b=>b.disabled=true);status.textContent=t("Saving…");
    const saved=await api("/api/financial-risk/inputs",{method:clear?"DELETE":"PUT",body:JSON.stringify({security_key:view.security,expected_identity:e.identity_token,expected_revision:e.revision,...(data?{data}:{})})});
    if(view!==financialRiskView || view.security!==requestedSecurity)return;
    view.evidence=saved;status.textContent=t("Saved. Reload analysis to use the updated evidence.");
    $("financialRiskStatus").innerHTML=`${esc(t("Saved. Reload analysis to use the updated evidence."))} <button type="button" class="secondary compact-button" data-financial-retry>${esc(t("Reload analysis"))}</button>`;
  } catch (error) {if(view===financialRiskView && view.security===requestedSecurity)financialRiskFormError(form,status,error);}
  finally {view.saving=false;if(form.isConnected)form.querySelectorAll("button").forEach(b=>b.disabled=!canWrite());}
}
async function loadFinancialFunding() {
  const view=financialRiskView,target=$("financialRiskFunding");target.innerHTML="";if(!view.account)return;
  const requestedAccount=view.account,requestVersion=view.fundingVersion=(view.fundingVersion || 0)+1;
  try {
    const f=await api(`/api/financial-risk/funding?account_id=${encodeURIComponent(requestedAccount)}`);if(view!==financialRiskView || view.account!==requestedAccount || view.fundingVersion!==requestVersion)return;
    view.funding=f;const d=f.data || {};
    target.innerHTML=`<details><summary>${esc(t("Edit account funding evidence"))}</summary><form id="financialFundingForm"><fieldset ${canWrite()?"":"disabled"}><p class="section-note">${esc(t("Enter funding amounts in this account's currency. Maintenance requirement is a money amount, not a percent. These facts do not establish future broker margin calls."))} <bdi>${esc(currencyDisplayLabel(f.currency))}</bdi></p><div class="financial-risk-fields">${financialRiskProvenance("funding",d)}${financialRiskSelect("funding.cash_status","Negative cash classification",d.cash_status,[["unknown","Unknown"],["confirmed_borrowing","Confirmed borrowing"],["settlement_timing","Settlement timing"]])}${financialRiskField("funding.annual_rate","Annual borrowing rate (%)",d.annual_rate===undefined?"":d.annual_rate*100)}${financialRiskField("funding.repayment_date","Repayment date",d.repayment_date,"date")}${financialRiskField("funding.eligible_collateral","Eligible collateral amount",d.eligible_collateral)}${financialRiskField("funding.maintenance_requirement","Maintenance requirement amount",d.maintenance_requirement)}${financialRiskField("funding.available_cash","Accessible cash for obligations",d.available_cash)}${financialRiskSelect("funding.transferable","Transfers explicitly permitted",String(d.transferable || false),[["false","No"],["true","Yes"]])}</div></fieldset><p id="financialFundingStatus" class="status-line" role="status"></p><button type="submit" ${canWrite()?"":"disabled"}>${esc(t("Save funding evidence"))}</button></form></details>`;
  } catch (_) {if(view===financialRiskView && view.account===requestedAccount && view.fundingVersion===requestVersion)target.innerHTML=`<p class="status-line" role="status">${esc(t("Could not load evidence. Select Retry to load it again."))}</p><button type="button" class="secondary compact-button" data-financial-funding-retry>${esc(t("Retry"))}</button>`;}
}
document.addEventListener("click",event=>{
  const open=event.target.closest("[data-open-financial-risk]");
  if(open) {
    const mobile=Boolean(open.closest("#appNavigation")) && window.matchMedia("(max-width: 760px)").matches;
    openFinancialRisk(open.dataset.openFinancialRisk,open.dataset.financialSecurity || "",mobile?$("navigationToggle"):open);
    if(mobile)setMobileNavigation(false);
  }
  if(event.target.closest("[data-financial-retry]"))loadFinancialRisk();
  if(event.target.closest("[data-financial-evidence-retry]"))loadFinancialRiskEvidence().then(()=>$("financialRiskEvidence").querySelector('[name="financialSecurity"]')?.focus({preventScroll:true}));
  if(event.target.closest("[data-financial-funding-retry]"))loadFinancialFunding();
  const underlying=event.target.closest("[data-financial-underlying]");
  if(underlying){financialRiskView.security=underlying.dataset.financialUnderlying;loadFinancialRiskEvidence().then(()=>$("financialRiskEvidence").querySelector('[name="financialSecurity"]')?.focus({preventScroll:true}));}
  if(event.target.closest("[data-clear-financial-evidence]"))saveFinancialRiskEvidence(true);
});
document.addEventListener("change",event=>{
  if(event.target.name==="financialSecurity"){financialRiskView.security=event.target.value;loadFinancialRiskEvidence();}
  if(["contract.kind","contract.market_value_basis"].includes(event.target.name))applyFinancialContractFields();
  if(event.target.name==="contract.margin_account_id")loadFinancialRiskPositionFields(event.target.value);
  if(event.target.name==="contract.underlying_key") {
    const selected=financialRiskRegisteredSecurities().find(([key])=>key===event.target.value)?.[1];
    const currency=event.target.form?.elements.namedItem("contract.underlying_currency"),code=selected?.holding?.currency;
    if(currency && code && [...currency.options].some(option=>option.value===code))currency.value=code;
  }
  if(event.target.id==="appLanguage" && $("financialRiskModal"))financialRiskModal();
});
document.addEventListener("input",event=>{
  if(event.target.closest?.("#financialRiskEvidenceForm,#financialFundingForm"))event.target.removeAttribute("aria-invalid");
  if(event.target.closest?.("#financialRiskSelectionForm")){event.target.setCustomValidity("");event.target.removeAttribute("aria-invalid");}
});
document.addEventListener("invalid",event=>{
  const field=event.target;if(!field.closest?.("#financialRiskSelectionForm"))return;
  if(field.name==="horizon_days" || field.name==="threshold_pct") {
    field.setCustomValidity(t(field.name==="horizon_days"?"Choose a whole number of calendar days from 1 to 1827.":"Enter a loss threshold of at least 0.01%."));
    field.setAttribute("aria-invalid","true");
  }
},true);
document.addEventListener("submit",async event=>{
  if(event.target.id==="financialRiskSelectionForm") {
    event.preventDefault();const data=new FormData(event.target),selection={threshold_pct:Number(data.get("threshold_pct")),horizon_days:Number(data.get("horizon_days")),loss_definition:data.get("loss_definition")};
    if(!event.target.reportValidity() || !Number.isInteger(selection.horizon_days))return;
    state.financialSelection=selection;try{localStorage.setItem(`financialRiskSelection:${currentUser()?.id || ""}`,JSON.stringify(selection));}catch(_){}
    financialRiskView.account=String(data.get("account") || "");financialRiskView.context.financial_selection=selection;
    renderFinancialRiskResults();await Promise.all([loadFinancialRiskEvidence(),loadFinancialFunding()]);
  }
  if(event.target.id==="financialRiskEvidenceForm"){event.preventDefault();await saveFinancialRiskEvidence();}
  if(event.target.id==="financialFundingForm") {
    event.preventDefault();const view=financialRiskView,f=view.funding;if(!f || view.fundingSaving || !canWrite())return;
    const form=event.target,status=$("financialFundingStatus"),requestedAccount=view.account;
    view.fundingVersion=(view.fundingVersion || 0)+1;
    try {
      // Reuse the typed field parser with a neutral section alias.
      const copy=form.cloneNode(true);for(const input of copy.querySelectorAll("[name]")) {const live=form.elements.namedItem(input.name);input.value=live.value;input.name=input.name.replace(/^funding\./,"company.");}
      const data=financialRiskDraft(copy).company;view.fundingSaving=true;status.textContent=t("Saving…");
      form.setAttribute("aria-busy","true");form.querySelectorAll("button").forEach(b=>b.disabled=true);
      const saved=await api("/api/financial-risk/funding",{method:"PUT",body:JSON.stringify({account_id:requestedAccount,expected_identity:f.identity_token,expected_revision:f.revision,data})});
      if(view===financialRiskView && view.account===requestedAccount){view.funding=saved;status.textContent=t("Saved. Reload analysis to use the updated evidence.");$("financialRiskStatus").innerHTML=`${esc(t("Saved. Reload analysis to use the updated evidence."))} <button type="button" class="secondary compact-button" data-financial-retry>${esc(t("Reload analysis"))}</button>`;}
    }catch(error){if(view===financialRiskView && view.account===requestedAccount)financialRiskFormError(form,status,error,true);}
    finally{view.fundingSaving=false;if(form.isConnected){form.setAttribute("aria-busy","false");form.querySelectorAll("button").forEach(b=>b.disabled=!canWrite());}}
  }
});
