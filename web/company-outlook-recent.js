(() => {
  "use strict";

  const panel = $("companyOutlookRecent");
  if (!panel) return;

  const title = $("companyOutlookRecentTitle");
  const status = $("companyOutlookRecentStatus");
  const results = $("companyOutlookRecentResults");
  const refresh = $("refreshCompanyOutlookRecent");
  let active = null;
  let lastInput = null;
  let result = null;
  let message = "";

  const disclosureItems = {
    "1.01": "Material agreement signed or amended",
    "1.02": "Material agreement terminated",
    "1.03": "Bankruptcy or receivership",
    "1.05": "Material cybersecurity incident",
    "2.01": "Acquisition or sale completed",
    "2.02": "Financial results",
    "2.03": "New financial obligation",
    "2.04": "Possible increase or acceleration of an obligation",
    "2.05": "Exit or restructuring costs",
    "2.06": "Material impairment",
    "3.01": "Listing status or compliance notice",
    "3.02": "Unregistered equity sale",
    "3.03": "Changes to shareholder rights",
    "4.01": "Change of auditor",
    "4.02": "Notice of non-reliance on previous financial statements or audit reports",
    "5.02": "Director, executive or compensation changes",
    "5.03": "Charter, bylaws or fiscal year change",
    "5.07": "Shareholder vote",
    "7.01": "Regulation FD disclosure",
    "8.01": "Other reported events",
    "9.01": "Financial statements and exhibits",
  };
  const isolate = value => `\u2066${value}\u2069`;

  function copy(key, values) {
    return Object.entries(values).reduce((label, [name, value]) => label.replaceAll(`{${name}}`, String(value)), t(key));
  }

  function sourceLink(url, label) {
    let source;
    try {
      source = new URL(url);
    } catch {
      return "";
    }
    if (source.protocol !== "https:" || source.username || source.password
      || !["www.sec.gov", "data.sec.gov", "sec.gov"].includes(source.hostname)) return "";
    return `<a href="${esc(source.href)}" target="_blank" rel="noopener noreferrer">${esc(t(label))}</a>`;
  }

  function signed(value) {
    if (!Number.isFinite(value)) return t("Not available");
    return `${value > 0 ? "+" : ""}${fmt(value, 1)}`;
  }

  function binding(view) {
    return active === view && currentUser()?.id === view.userId && state.auth.csrfToken === view.session
      && !$("researchModal").hidden && !$("researchOutlookPanel").hidden;
  }

  function itemName(code) {
    return disclosureItems[code] ? t(disclosureItems[code]) : copy("SEC item {item}", { item: isolate(code) });
  }

  function disclosure(item, company) {
    const dateLine = [copy("Filed {date}", { date: isolate(formatDate(item.filed)) })];
    if (item.report_date && item.report_date !== item.filed && item.form.startsWith("8-K")) {
      dateLine.push(copy("Earliest reported event {date}", { date: isolate(formatDate(item.report_date)) }));
    }
    const items = (item.items || []).map(code => {
      const label = disclosureItems[code] ? isolate(code) + " " + itemName(code) : itemName(code);
      if (item.applied_item === code) {
        const amount = copy("Applicable deduction of {points} points", { points: fmt(Math.abs(company.news_adjustment), 0) });
        return `<strong class="outlook-disclosure-risk">${esc(label)} · ${esc(amount)}</strong>`;
      }
      const repeated = item.form === "8-K" && company.news_status === "available" && company.risk_items?.includes(code);
      return esc(label + (repeated ? " · " + t("No additional deduction") : ""));
    });
    const context = !item.applied_item && (item.form !== "8-K" || !item.items.some(code => company.risk_items?.includes(code)));
    return `<li><bdi dir="ltr">${esc(item.form)}</bdi> · ${esc(dateLine.join(" · "))}
      ${context ? " · " + esc(t("Evidence only")) : ""}
      ${items.length ? `<div>${items.join(" · ")}</div>` : ""}
      ${sourceLink(item.source_url, "Open official disclosure")}</li>`;
  }

  function disclosureSummary(company) {
    if (!company) return "";
    const flags = company.risk_items || [];
    const warning = flags.length ? `<p class="outlook-disclosure-risk"><strong>${esc(t("Review these disclosures"))}</strong>
      · ${esc(flags.map(itemName).join(" · "))}</p>` : "";
    if (company.news_status !== "available") {
      const reason = company.news_status === "unsupported" ? "Official disclosure coverage is unsupported for this company."
        : "Disclosure coverage is incomplete. The adjustment and rank are unavailable.";
      return warning + `<p class="section-note">${esc(t(reason))}</p>`;
    }
    const filing = company.news.find(item => item.applied_item);
    if (!filing) return warning + `<p class="section-note">${esc(t(company.news.length
      ? "No original 8-K triggered a deduction." : "No recent official disclosures were found."))}</p>`;
    return warning + `<p>${esc(copy("Item {item} filed {date} accounts for the {points}-point deduction.", {
      item: isolate(filing.applied_item), date: isolate(formatDate(filing.filed)), points: fmt(-company.news_adjustment, 0),
    }))} ${sourceLink(filing.source_url, "Open official disclosure")}</p>`;
  }

  function evidence(company, expanded) {
    const quarter = company.quarter;
    const change = Number.isFinite(quarter?.net_margin_change_pp)
      ? copy("{value} percentage points", { value: isolate(signed(quarter.net_margin_change_pp)) }) : t("Not available");
    let quarterDetails = `<li>${esc(t(company.status === "unsupported" ? "Quarterly evidence is unsupported for this company." : "Comparable quarterly evidence is unavailable."))}</li>`;
    if (quarter) {
      const filingLink = sourceLink(quarter.source_url, "Open quarterly filing");
      const amount = key => isolate(Number.isFinite(quarter[key]) ? money(quarter[key], quarter.currency) : t("Not available"));
      quarterDetails = [
        copy("Quarter ends compared: {current} and {prior}", { current: isolate(formatDate(quarter.period_end)), prior: isolate(formatDate(quarter.prior_period_end)) }),
        copy("Quarterly report filed {date}", { date: isolate(formatDate(quarter.filed)) }),
        copy("{metric}: {current} versus {prior}", {
          metric: t(quarter.revenue_basis === "bank_operating_revenue" ? "Bank operating revenue" : "Reported revenue"),
          current: amount("revenue"), prior: amount("prior_revenue"),
        }),
        copy("{metric}: {current} versus {prior}", { metric: t("Net income"), current: amount("net_income"), prior: amount("prior_net_income") }),
        copy("Quarterly net margin change: {change}", { change }),
      ].map(line => `<li>${esc(line)}</li>`).join("") + (filingLink ? `<li>${filingLink}</li>` : "");
    }
    const news = company.news || [];
    const newsStatus = company.news_status === "unsupported" ? "Official disclosure coverage is unsupported for this company."
      : company.news_status !== "available" ? "Official disclosure coverage is unavailable." : "";
    const newsDetails = news.map(item => disclosure(item, company)).join("");
    return `<details class="outlook-recent-evidence" data-outlook-recent-evidence="${esc(company.symbol)}"${expanded ? " open" : ""}>
      <summary>${esc(t("Evidence"))} · <bdi dir="ltr">${esc(company.symbol)}</bdi></summary>
      <ul>${quarterDetails}</ul>
      <b>${esc(t("Official company disclosures"))}</b>
      ${newsStatus || !news.length ? `<p class="section-note">${esc(t(newsStatus || "No recent official disclosures were found."))}</p>` : ""}
      ${news.length ? `<ul>${newsDetails}</ul>` : ""}
    </details>`;
  }

  function render() {
    refresh.disabled = !lastInput || Boolean(active);
    results.setAttribute("aria-busy", String(Boolean(active)));
    if (!result) {
      status.textContent = message ? t(message) : "";
      results.replaceChildren();
      return;
    }

    const companies = result.companies;
    const target = companies.find(company => company.symbol === result.symbol);
    const ordered = [...companies].sort((a, b) => (a.rank ?? companies.length + 1) - (b.rank ?? companies.length + 1));
    const tied = companies.some(company => company !== target && company.rank === target?.rank);
    const rank = target?.rank == null ? t("Not available") : copy(tied ? "Tied {rank}/{count}" : "{rank}/{count}",
      { rank: fmt(target.rank, 0), count: fmt(result.ranked_count, 0) });
    const coverage = copy("{ranked} of {total} companies ranked", { ranked: fmt(result.ranked_count, 0), total: fmt(companies.length, 0) });
    status.textContent = copy("{symbol} · {coverage} · As of {date}", {
      symbol: isolate(result.symbol), coverage, date: isolate(formatDate(result.as_of)),
    });
    const expanded = new Set([...results.querySelectorAll("details[open]")].map(node => node.dataset.outlookRecentEvidence));
    const methodOpened = Boolean(results.querySelector("[data-outlook-recent-method][open]"));
    const headings = ["Rank", "Company", "Revenue growth versus prior year", "Net margin change (pp)", "Disclosure adjustment (points)", "Score"];
    results.innerHTML = `
      <p><b>${esc(t("Recent developments rank"))}</b> <bdi>${esc(rank)}</bdi></p>
      ${disclosureSummary(target)}
      ${!result.ranked_count && target?.news_status === "available" ? `<p class="section-note">${esc(t("A rank requires comparable evidence for the selected company and at least two peers."))}</p>` : ""}
      <p class="section-note">${esc(copy("Rank 1 has the highest score. The comparison uses quarterly results and the last {days} days of SEC filings. The saved annual forecast stays unchanged.", { days: fmt(result.window_days, 0) }))}</p>
      <div class="outlook-peer-ranking-rows" role="region" aria-label="${esc(t("Recent developments rank"))}" tabindex="0">
        <table class="outlook-peer-ranking-table">
          <caption class="sr-only">${esc(t("Recent developments rank"))}</caption>
          <thead><tr>${headings.map(label => `<th scope="col">${esc(t(label))}</th>`).join("")}</tr></thead>
          <tbody>${ordered.map(company => `<tr>
            <td>${esc(company.rank == null ? t("Not available") : fmt(company.rank, 0))}</td>
            <td>
              <bdi dir="ltr">${esc(company.symbol)}</bdi>
              ${company.name && company.name !== company.symbol ? `<small dir="auto">${esc(company.name)}</small>` : ""}
              ${company === target ? `<small>${esc(t("Selected company"))}</small>` : ""}
              ${company.risk_items?.length ? `<small class="outlook-disclosure-risk">${esc(company.risk_items.map(itemName).join(" · "))}</small>` : ""}
            </td>
            <td><bdi>${esc(Number.isFinite(company.quarter?.revenue_growth_percent) ? isolate(`${signed(company.quarter.revenue_growth_percent)}%`) : t("Not available"))}</bdi></td>
            <td><bdi>${esc(Number.isFinite(company.quarter?.net_margin_change_pp) ? isolate(signed(company.quarter.net_margin_change_pp)) : t("Not available"))}</bdi></td>
            <td><bdi>${esc(Number.isFinite(company.news_adjustment) ? isolate(signed(company.news_adjustment)) : t("Not available"))}</bdi></td>
            <td><bdi>${esc(Number.isFinite(company.score) ? isolate(`${fmt(company.score, 1)}/100`) : t("Not available"))}</bdi></td>
          </tr>`).join("")}</tbody>
        </table>
      </div>
      <details class="outlook-recent-evidence" data-outlook-recent-method${methodOpened ? " open" : ""}>
        <summary>${esc(t("How the score works"))}</summary>
        <p>${esc(t("The score starts at 50. Year-over-year revenue growth and net margin change are compared with the group medians. Each measurement can add or subtract up to 25 points, reaching the limit at 20 and 5 percentage points from the median, respectively."))}</p>
        <p>${esc(t("The app reads SEC filing categories. An earnings category alone does not say whether results improved or guidance changed. Amendments and 6-K reports provide context only."))}</p>
        <p>${esc(t("Only the largest applicable deduction in the disclosure window is applied: 15 points for bankruptcy or receivership, 10 for acceleration or increase of an obligation, or 5 for financial statements that cannot be relied on. The score has a floor of zero. Equal scores share the same rank."))}</p>
      </details>
      ${companies.map(company => evidence(company, expanded.has(company.symbol))).join("")}`;
  }

  function cancel() {
    if (!active) return;
    active.controller.abort();
    active = null;
    message = "Select Refresh developments to load this comparison.";
    render();
  }

  function reset() {
    cancel();
    lastInput = null;
    result = null;
    message = "";
    panel.hidden = true;
    render();
  }

  async function load({ symbol, peers = [], market = "", predictionId = "" }, { focus = true, refresh = false } = {}) {
    cancel();
    const user = currentUser();
    if (!user) return;
    lastInput = { symbol, peers, market, predictionId };
    result = null;
    message = "Reading quarterly reports and official disclosures…";
    const view = { controller: new AbortController(), userId: user.id, session: state.auth.csrfToken };
    active = view;
    panel.hidden = false;
    render();
    if (focus) requestAnimationFrame(() => {
      if (!$("researchModal").hidden && !$("researchOutlookPanel").hidden) title.focus();
    });
    const query = new URLSearchParams(predictionId ? { prediction_id: predictionId } : { symbol });
    if (!predictionId && peers.length) query.set("peers", peers.join(","));
    if (!predictionId && market) query.set("market", market);
    try {
      const scores = globalThis.HoldingOutlookScores;
      const data = !predictionId && !peers.length && scores?.showsRecent(symbol, market)
        ? await scores.fetchRecent(symbol, market, { refresh })
        : await api(`/api/company-outlook/recent?${query}`, { signal: view.controller.signal });
      if (!binding(view)) return;
      result = data;
    } catch {
      if (binding(view)) message = "Could not load recent developments. Select Refresh developments to retry.";
    } finally {
      if (active === view) {
        active = null;
        render();
      }
    }
  }

  $("loadCompanyOutlookRecent").addEventListener("click", () => {
    const field = $("outlookSymbol");
    const symbol = cleanSecuritySymbol(field.value);
    field.value = symbol;
    if (!symbol) {
      $("companyOutlookStatus").textContent = t("Enter a target ticker symbol");
      field.setAttribute("aria-invalid", "true");
      field.focus();
      return;
    }
    field.removeAttribute("aria-invalid");
    const peers = $("outlookPeers").value.split(",").map(cleanSecuritySymbol).filter(Boolean);
    const market = field.dataset.outlookHoldingSymbol === symbol ? field.dataset.outlookHoldingMarket : "";
    void load({ symbol, peers, market });
  });
  $("outlookPeers").addEventListener("input", reset);
  $("outlookSymbol").addEventListener("input", event => {
    reset();
    delete event.target.dataset.outlookHoldingSymbol;
    delete event.target.dataset.outlookHoldingMarket;
  });
  refresh.addEventListener("click", () => {
    if (lastInput) void load(lastInput, { refresh: true });
  });
  document.addEventListener("click", event => {
    const trigger = event.target.closest?.("[data-outlook-recent-prediction]");
    if (!trigger) return;
    void load({ symbol: trigger.dataset.outlookRecentSymbol, predictionId: trigger.dataset.outlookRecentPrediction });
  });

  globalThis.CompanyOutlookRecent = { load, cancel, reset, render };
})();
