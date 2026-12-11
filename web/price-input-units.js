(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.PriceInputUnits = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  function describe(context = {}) {
    const location = String(context.location || "").trim().toLowerCase();
    const currency = String(context.currency || "USD").trim().toUpperCase();
    const action = String(context.action || "").trim().toUpperCase();
    const market = String(context.market || "").trim().toUpperCase().replace(/[ _-]/g, "");
    const usa = ["usa", "us", "u.s.", "u.s.a.", "united states", "united states of america"].includes(location);
    const israel = ["israel", "il", "state of israel"].includes(location);
    const bond = String(context.assetClass || context.asset_class || "").trim().toUpperCase() === "BOND";
    if (!["DIVIDEND", "INTEREST", "FEE"].includes(action)) {
      const usdFaceQuote = bond && currency === "USD" && (usa || context.marketPriceInput && ["OTC", "OTCMKTS", "US", "USA", "FINRA", "TREASURY", "BOND"].includes(market));
      if (usdFaceQuote) return { unitKey: "USD per $100 face", hintKey: "Enter dollars per $100 of face value. A quote of 97.591 on $21,000 face value costs $20,494.11 before accrued interest and fees.", currency, divisor: 100 };
      const scaled = context.marketPriceInput
        ? currency === "ILS" && ["TASE", "TLV", "TELAVIV"].includes(market)
        : israel || (usa && bond);
      if (scaled && currency === "ILS") return { unitKey: "Agorot", hintKey: "Enter agorot: 100 agorot = ₪1 per recorded unit. The app divides the entered price by 100 once.", currency, divisor: 100 };
      if (scaled && currency === "USD") return { unitKey: "US cents", hintKey: "Enter U.S. cents: 100 cents = $1 per recorded unit; 1 cent = $0.01. For example, 8,000 units at 100 cents total $8,000 before fees.", currency, divisor: 100 };
      if (scaled) return { unitKey: "Hundredths of {currency}", hintKey: "Enter hundredths of {currency}: 100 = 1 {currency} per recorded unit. The app divides the entered price by 100 once.", currency, divisor: 100 };
    }
    if (currency === "USD") return { unitKey: "US dollars", hintKey: "Enter U.S. dollars per recorded unit: 1 = $1. Dividends, interest and fees use currency units directly, including for bonds.", currency, divisor: 1 };
    return { unitKey: "{currency} per unit", hintKey: "Enter {currency} per recorded unit. Dividends, interest and fees use currency units directly, including for bonds.", currency, divisor: 1 };
  }
  function transactionEntryPrice(row) {
    const raw = row.price_input;
    if (row.price == null || row.price === "") return raw ?? "";
    const { divisor } = describe({ ...row, market: row.stock_market, marketPriceInput: true });
    const entry = Number(row.price) * divisor;
    return raw != null && Math.abs(Number(raw) - entry) <= 1e-12 * Math.max(1, Math.abs(entry)) ? raw : entry;
  }
  function bind(nodes, context, translate = (value) => value) {
    const info = describe(context);
    const localize = (key) => translate(key).replaceAll("{currency}", info.currency);
    const unit = localize(info.unitKey), hint = localize(info.hintKey);
    if (nodes.unit) nodes.unit.textContent = unit;
    if (nodes.hint) nodes.hint.textContent = hint;
    if (nodes.input) {
      nodes.input.title = hint;
      if (nodes.hint?.id) nodes.input.setAttribute("aria-describedby", nodes.hint.id);
    }
    if (nodes.info) {
      nodes.info.title = hint;
      nodes.info.dataset.tooltip = hint;
      nodes.info.setAttribute("aria-label", hint);
    }
    return info;
  }
  return { describe, bind, transactionEntryPrice };
});
