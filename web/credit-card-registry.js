function creditExpenseCompanyName(registry, id) {
  const company = registry.companies.find((item) => item.id === id);
  if (!company) return t("Credit card");
  return company.builtin ? t(company.name) : company.name;
}

function creditExpenseReportSource(issuer) {
  return t(issuer === "yahav" ? "Bank Yahav / Isracard" : creditExpensesIssuers[issuer]);
}

function creditExpenseDefaultCompany(issuer) {
  return issuer === "yahav" ? "isracard" : issuer;
}

function creditExpenseCompaniesPanel(registry) {
  const rows = registry.companies.map((company) => [
    `<span class="credit-expenses-company">
      ${company.builtin ? `<img src="/assets/credit-card-companies/${esc(company.id)}.png" width="64" height="26" alt="" />` : ""}
      <bdi>${esc(creditExpenseCompanyName(registry, company.id))}</bdi>
    </span>`,
    ...(canWrite() ? [company.builtin ? "—" : creditExpenseButton("Edit", `data-expense-edit="card_company" data-expense-id="${esc(company.id)}"`)] : []),
  ]);
  const add = canWrite() ? creditExpenseButton("Add card company", 'data-expense-edit="card_company"', true) : "";
  return creditExpenseSection("Card company directory", creditExpensesTable(
    "Credit Card Companies", ["Card company", ...(canWrite() ? ["Actions"] : [])], rows), add);
}

function creditExpenseCardsPanel(registry) {
  const count = (item) => esc(fmt(item.statement_count, 0));
  const suffix = (item) => `<bdi dir="ltr">••${esc(item.card)}</bdi>`;
  const editable = canWrite();
  const rows = registry.cards.map((card) => [
    `<bdi>${esc(creditExpenseCompanyName(registry, card.company_id))}</bdi> ${suffix(card)}`,
    card.cardholder ? `<bdi>${esc(card.cardholder)}</bdi>` : esc(t("Cardholder unavailable")),
    esc(card.issuer ? creditExpenseReportSource(card.issuer) : t("No automatic link")),
    count(card),
    ...(editable ? [creditExpenseButton("Edit", `data-expense-edit="registered_card" data-expense-id="${esc(card.id)}"`)] : []),
  ]);
  const add = editable ? creditExpenseButton("Add credit card", 'data-expense-edit="registered_card"', true) : "";
  const registered = rows.length ? creditExpensesTable("Registered credit cards",
    ["Credit card", "Cardholder", "Statement source", "Linked statements", ...(editable ? ["Actions"] : [])], rows)
    : creditExpenseBlank("No credit cards registered yet.");
  const unlinked = registry.unlinked.map((item) => [
    `${esc(creditExpenseReportSource(item.issuer))} ${suffix(item)}`,
    count(item),
    ...(editable ? [creditExpenseButton("Add credit card", `data-expense-edit="registered_card" data-issuer="${esc(item.issuer)}" data-card="${esc(item.card)}"`)] : []),
  ]);
  return creditExpenseSection("Registered credit cards", registered, add)
    + (unlinked.length ? creditExpenseSection("Unlinked statements", creditExpensesTable("Unlinked statements",
      ["Statement card", "Saved statements", ...(editable ? ["Actions"] : [])], unlinked)) : "");
}

function creditExpenseRegistryFields(record, saved) {
  const registry = creditExpensesView.data.card_registry;
  const companies = [["", t("Choose card company")], ...registry.companies.map(({ id }) => [id, creditExpenseCompanyName(registry, id)])];
  const people = [["", t("Choose family member")], ...registry.people.map(({ id, name }) => [id, name])];
  const sources = [["", t("No automatic link")], ...Object.keys(creditExpensesIssuers).map((id) => [id, creditExpenseReportSource(id)])];
  const field = (label, name, items, selected, required) =>
    creditExpenseField(label, `<select name="${name}"${required ? " required" : ""}>${creditExpenseSelectOptions(items, selected)}</select>`);
  return `${field("Card company", "company_id", companies, saved.company_id ?? record.company_id ?? "", true)}
    ${field("Cardholder", "member_id", people, saved.member_id ?? record.member_id ?? "", true)}
    ${creditExpenseField("Last four digits", `<input name="card" type="text" inputmode="numeric" pattern="[0-9]{4}" size="8" dir="ltr" autocomplete="off" value="${esc(saved.card ?? record.card ?? "")}" required />`)}
    ${field("Statement source", "issuer", sources, saved.issuer ?? record.issuer ?? "", false)}
    <p class="credit-expenses-muted">${esc(t("Statements link by source and last four digits."))}</p>
    ${people.length === 1 ? `<p class="credit-expenses-muted">${esc(t("Add a person under Accounts & People → Family Members before saving a card."))}</p>` : ""}`;
}
