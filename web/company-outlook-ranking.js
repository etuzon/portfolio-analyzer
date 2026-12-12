(() => {
  const modal = $("outlookPeerRankingModal");
  if (!modal) return;

  const status = $("outlookPeerRankingStatus");
  const rows = $("outlookPeerRankingRows");
  const retry = $("outlookPeerRankingRetry");
  let active;

  function isCurrent(view) {
    return active === view && !modal.hidden && view.session === state.auth?.csrfToken
      && view.userId === state.auth?.user?.id;
  }

  function renderRanking(data) {
    const basis = {
      saved: "Ranking saved with this forecast.",
      current: "Ranking recalculated from current reports for the original comparison group.",
      unavailable: "Comparable rankings are unavailable. You can still research each company.",
    };
    status.textContent = t(basis[data.basis] || basis.unavailable);
    retry.hidden = data.basis !== "unavailable";
    const headings = ["Rank", "Company", "Fiscal date", "Comparison score", "Actions"];
    rows.innerHTML = `<table class="outlook-peer-ranking-table">
      <caption class="sr-only">${esc(t("Peer ranking"))}</caption>
      <thead><tr>${headings.map(label => `<th scope="col">${esc(t(label))}</th>`).join("")}</tr></thead>
      <tbody>${data.items.map(company => `<tr>
        <td>${esc(company.rank == null ? t("Not available") : fmt(company.rank, 0))}</td>
        <td><bdi dir="ltr">${esc(company.symbol)}</bdi>
          ${company.name && company.name !== company.symbol ? `<small dir="auto">${esc(company.name)}</small>` : ""}
          ${company.symbol === data.symbol ? `<small>${esc(t("Forecast company"))}</small>` : ""}</td>
        <td><bdi>${esc(company.fiscal_date ? formatDate(company.fiscal_date) : "—")}</bdi></td>
        <td><bdi>${esc(outlookScoreText(company.score))}</bdi></td>
        <td><button class="secondary compact-button" type="button" data-outlook-peer-research="${esc(company.symbol)}" aria-label="${esc(t("Deep research for {symbol}").replace("{symbol}", company.symbol))}">${esc(t("Deep research"))}</button></td>
      </tr>`).join("")}</tbody>
    </table>`;
  }

  async function loadRanking(view) {
    rows.innerHTML = "";
    retry.hidden = true;
    status.textContent = t("Loading peer ranking…");
    modal.setAttribute("aria-busy", "true");
    try {
      const data = await api(`/api/company-outlook/predictions/${encodeURIComponent(view.id)}/peer-ranking`);
      if (!isCurrent(view)) return;
      renderRanking(data);
    } catch {
      if (!isCurrent(view)) return;
      status.textContent = t("Could not load the peer ranking.");
      retry.hidden = false;
    } finally {
      if (isCurrent(view)) modal.removeAttribute("aria-busy");
    }
  }

  async function researchPeer(view, button) {
    if (!isCurrent(view) || view.researching) return;
    if ($("companyOutlookWorkbench")?.getAttribute("aria-busy") === "true") {
      status.textContent = t("A company analysis is already running. Try again when it finishes.");
      return;
    }
    const symbol = button.dataset.outlookPeerResearch;
    view.researching = true;
    const actions = rows.querySelectorAll("[data-outlook-peer-research]");
    actions.forEach(action => { action.disabled = true; });
    status.textContent = t("Reading current reports for {symbol}…").replace("{symbol}", symbol);
    modal.setAttribute("aria-busy", "true");
    try {
      const analysis = await api(`/api/company-outlook/predictions/${encodeURIComponent(view.id)}/peer-research?${new URLSearchParams({ symbol })}`);
      if (!isCurrent(view)) return;
      renderCompanyOutlook({ ...analysis, peerResearch: true });
      closeModal(modal);
      requestAnimationFrame(() => $("companyOutlookResultTitle")?.focus());
    } catch {
      if (!isCurrent(view)) return;
      status.textContent = t("Could not research {symbol}. Select Deep research again to retry.").replace("{symbol}", symbol);
      actions.forEach(action => { action.disabled = false; });
      button.focus({ preventScroll: true });
    } finally {
      view.researching = false;
      if (active === view) modal.removeAttribute("aria-busy");
    }
  }

  window.resetOutlookPeerRanking = () => {
    active = null;
    status.textContent = "";
    rows.innerHTML = "";
    retry.hidden = true;
    modal.removeAttribute("aria-busy");
  };

  document.addEventListener("click", event => {
    const trigger = event.target.closest?.("[data-outlook-peer-ranking]");
    if (trigger) {
      const id = trigger.dataset.outlookPeerRanking;
      active = { id, session: state.auth?.csrfToken, userId: state.auth?.user?.id };
      modal.dataset.forecastId = id;
      openModal(modal.id, trigger, { focusId: "outlookPeerRankingTitle" });
      void loadRanking(active);
      return;
    }
    if (!active || !isCurrent(active)) return;
    if (event.target === retry) {
      $("outlookPeerRankingTitle").focus({ preventScroll: true });
      void loadRanking(active);
    }
    const button = event.target.closest?.("[data-outlook-peer-research]");
    if (button) void researchPeer(active, button);
  });
})();
