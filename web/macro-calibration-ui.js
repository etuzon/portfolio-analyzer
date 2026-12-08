(() => {
  "use strict";
  const endpoint = "/api/market-research/macro-calibration";
  const outcomes = {
    occurred: ["Outcome occurred", "התוצאה התרחשה"],
    did_not_occur: ["Outcome did not occur", "התוצאה לא התרחשה"],
    conditioning_absent: ["Preceding path did not occur", "המסלול הקודם לא התרחש"],
    inconclusive: ["Evidence inconclusive", "אין די ראיות להכרעה"],
  };
  const escape = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
  const clock = new Intl.DateTimeFormat("sv-SE", {timeZone:"Asia/Jerusalem", year:"numeric", month:"2-digit", day:"2-digit"});
  const localDate = () => clock.format(new Date());
  const displayDate = iso => (iso.includes("T") ? clock.format(new Date(iso)) : iso).split("-").reverse().join("/");
  const localTime = iso => new Intl.DateTimeFormat("en-GB", {timeZone:"Asia/Jerusalem", hour:"2-digit",minute:"2-digit",second:"2-digit"}).format(new Date(iso));
  let active = null;

  function render(result, context) {
    const panel = document.getElementById("macroCalibrationPanel");
    const mount = document.getElementById("macroCalibrationContent");
    if (!panel || !mount) return;
    const key = JSON.stringify([context.owner, result.id, context.language, context.canWrite]);
    if (active?.key === key) {
      active.result = result;
      active.updateChance?.();
      return;
    }
    const view = {key, result, started:false};
    active = view;
    mount.replaceChildren();
    const local = (en, he) => context.language === "he" ? he : en;
    const label = value => escape(context.translate(value));
    const digits = n => {
      if (!Number.isFinite(n)) return "—";
      const options = n > 0 && n < .001 ? {maximumSignificantDigits:3}
        : n < 1 && n > .999 ? {maximumSignificantDigits:17} : {maximumFractionDigits:3};
      return n.toLocaleString(context.language === "he" ? "he-IL" : "en-GB", options);
    };
    const percent = n => Number.isFinite(n) ? context.percent(n, 3) : "—";
    const status = message => { if (active === view) mount.querySelector("[data-status]").textContent = message; };
    const busy = (form, value) => { for (const button of form.querySelectorAll("button")) button.disabled = value; };
    function errorMessage(error) {
      const messages = {
        invalid_horizon: ["Choose an end date after today.", "יש לבחור תאריך סיום לאחר היום."],
        already_frozen: ["A forecast is already frozen for this outcome, cycle and window.", "כבר נשמרה תחזית לתוצאה, למחזור ולתקופה אלה."],
        already_resolved: ["An outcome has already been recorded.", "כבר תועדה תוצאה."],
        window_open: ["Record the outcome after the end date.", "אפשר לתעד את התוצאה לאחר תאריך הסיום."],
        missing_probability: ["Enter an arrow probability first.", "יש להזין תחילה הסתברות לחץ."],
        invalid_source: ["Enter an HTTP or HTTPS source link.", "יש להזין קישור למקור מסוג HTTP או HTTPS."],
        invalid_observation_date: ["Enter the observation date and a valid time if needed.", "יש להזין את תאריך התצפית ושעה תקינה לפי הצורך."],
        observation_outside_window: ["The observation must follow the freeze time and fall within the forecast window.", "התצפית חייבת להתרחש לאחר מועד שמירת התחזית ובתוך חלון התצפית."],
        same_day_needs_time: ["For an observation on the freeze date, enter its Jerusalem time.", "לתצפית ביום שמירת התחזית יש להזין את השעה לפי שעון ירושלים."],
        incomplete_observation_window: ["For an event that did not occur, use the full end date and leave the time blank.", "לאירוע שלא התרחש יש להזין את תאריך הסיום המלא ולהשאיר את השעה ריקה."],
      };
      return local(...(messages[error?.code] || ["The request failed. Check the fields and retry.", "הבקשה נכשלה. בדקו את השדות ונסו שוב."]));
    }
    function showHistory(data) {
      if (active !== view) return;
      const {summary, records} = data;
      const grade = local("Scored", "דורגו");
      const resultLabel = out => local(...outcomes[out]);
      const inputSource = source => ({manual:local("Manually entered", "הזנה ידנית"), provided:local("Supplied input", "נתון שסופק"),
        assumption:local("Scenario assumption", "הנחת תרחיש")})[source];
      const summaryRows = [
        [grade, String(summary.graded)], [local("Event cycles", "מחזורי אירוע"), String(summary.cycles)],
        [local("Pending", "ממתינות"), String(summary.pending)], [local("Ungraded", "לא דורגו"), String(summary.ungraded)],
        [local("Brier score", "ציון ברייר"), digits(summary.brier)],
        [local("Comparable forecasts", "תחזיות להשוואה"), String(summary.paired)],
        [local("Forecast Brier on comparable cases", "ציון ברייר לתחזית במקרים בני השוואה"), digits(summary.paired_brier)],
        [local("Prior-cycle baseline Brier", "ציון ברייר לשיעור ההיסטורי ממחזורים קודמים"), digits(summary.baseline_brier)],
      ];
      const table = (headers, body) => `<div class="table-wrap"><table><thead><tr>${headers.map(h=>`<th scope="col">${escape(h)}</th>`).join("")}</tr></thead><tbody>${body}</tbody></table></div>`;
      const bandTable = summary.bands.length ? table([local("Probability band", "טווח הסתברות"), grade, local("Mean forecast", "תחזית ממוצעת"), local("Observed rate", "שיעור בפועל")],
        summary.bands.map(b=>`<tr><td><bdi>${percent(b.lower)}–${percent(b.upper)}</bdi></td><td>${b.count}</td><td>${percent(b.forecast)}</td><td>${percent(b.observed)}</td></tr>`).join("")) : "";
      const today = localDate();
      mount.querySelector("[data-history]").innerHTML = records.length ? `
        <p><bdi>${escape(summary.model_version)}</bdi> · ${summaryRows.map(([name,value])=>`${escape(name)} <bdi><strong>${escape(value)}</strong></bdi>`).join(" · ")}</p>
        <p class="section-note">${local("Brier measures squared error from 0 to 1 for the probabilities you froze, including manual entries. Lower is better. Cycles are equally weighted. The baseline uses comparable cycles resolved before the forecast.", "ציון ברייר מודד את ריבוע שגיאת ההסתברות, בין 0 ל־1, עבור התחזיות ששמרתם, כולל הזנות ידניות. ציון נמוך עדיף. לכל מחזור משקל שווה. קו הבסיס מבוסס על מחזורים דומים שהוכרעו לפני שמירת התחזית.")}</p>
        ${bandTable}${records.map(r=>`<details class="macro-prior-panel"><summary>${label(r.label)} · <bdi>${percent(r.probability)}</bdi> · <bdi>${displayDate(r.horizon)}</bdi></summary>
        <p>${r.conditions.map(label).join(" → ")} → ${label(r.label)}</p>
        ${inputSource(r.probability_source) ? `<p>${escape(inputSource(r.probability_source))} ${r.assumption_date ? `· <bdi>${escape(r.assumption_date)}</bdi>` : ""}</p>` : ""}
        <p dir="auto">${escape(r.criterion)}</p><p>${local("Cycle", "מחזור")} <bdi>${escape(r.cycle)}</bdi> · ${local("Frozen", "נשמרה")} <bdi>${displayDate(r.frozen_at)} ${localTime(r.frozen_at)}</bdi> ${local("Jerusalem time", "שעון ירושלים")} · <bdi>${escape(r.model_version)}</bdi></p>
        ${!r.observation_start || r.resolution && !r.resolution.observed_on ? `<p>${local("Observation window unverified. This receipt is ungraded.", "חלון התצפית לא אומת. התחזית אינה מדורגת.")}</p>` : ""}
        ${r.resolution ? `<p>${escape(resultLabel(r.resolution.outcome))}
          ${r.resolution.observed_on ? ` · ${local("Observed", "נצפתה")} <bdi>${displayDate(r.resolution.observed_on)} ${escape(r.resolution.observed_time || "")}</bdi>` : ""}
          · ${local("Recorded", "תועדה")} <bdi>${displayDate(r.resolution.recorded_at)}</bdi> · <a href="${escape(r.resolution.source_url)}" target="_blank" rel="noopener noreferrer">${local("Outcome source", "מקור לתוצאה")}</a></p>`
          : context.canWrite && r.observation_start && r.horizon < today ? `<form data-resolve="${escape(r.id)}" class="macro-ai-tools">
          <label class="field"><span>${local("Observed outcome", "תוצאה שנצפתה")}</span><select name="outcome">${Object.keys(outcomes).map(out=>`<option value="${out}">${escape(resultLabel(out))}</option>`).join("")}</select></label>
          <label class="field"><span>${local("Observation date", "תאריך התצפית")}</span><input name="observed_on" dir="ltr" placeholder="dd/mm/yyyy" pattern="[0-9]{2}/[0-9]{2}/[0-9]{4}" maxlength="10" required></label>
          <label class="field"><span>${local("Jerusalem time, required on the freeze date", "שעה לפי שעון ירושלים, נדרשת ביום שמירת התחזית")}</span><input type="time" name="observed_time" dir="ltr"></label>
          <label class="field"><span>${local("Public source URL", "קישור למקור ציבורי")}</span><input name="source_url" type="url" dir="ltr" required></label>
          <button>${local("Record outcome", "תיעוד התוצאה")}</button></form>` : `<p>${local("Awaiting a documented outcome after the end date.", "ממתינה לתוצאה מתועדת לאחר תאריך הסיום.")}</p>`}</details>`).join("")}`
        : `<p>${local("No frozen forecasts for this scenario.", "טרם נשמרו תחזיות לתרחיש זה.")}</p>`;
    }
    async function load() {
      const request = view.request = (view.request || 0) + 1;
      status(local("Loading forecasts…", "התחזיות נטענות…"));
      try {
        const data = await context.api(endpoint + "?workflow=" + encodeURIComponent(result.id));
        if (request !== view.request || active !== view) return;
        showHistory(data);
        status("");
      } catch (error) { if (request === view.request) status(errorMessage(error)); }
    }
    function start() {
      if (view.started || !panel.open || active !== view) return;
      view.started = true;
      mount.innerHTML = `<p class="section-note">${local("Freeze one arrow's conditional probability before its outcome window closes. Record the observation after the end date. Only forecasts whose preceding events occurred receive a score.", "שמרו את ההסתברות המותנית של חץ אחד לפני תום חלון התוצאה. תעדו את התצפית לאחר תאריך הסיום. רק תחזיות שהאירועים הקודמים במסלולן התרחשו מקבלות ציון.")}</p>
        ${context.canWrite ? `<form data-freeze class="macro-ai-tools">
        <label class="field"><span>${local("Arrow to evaluate", "חץ להערכה")}</span><select name="node">${view.result.nodes.map(n=>`<option value="${escape(n.id)}">${label(n.label)}</option>`).join("")}</select><small data-chance></small></label>
        <label class="field"><span>${local("Measurable outcome and threshold", "תוצאה מדידה וסף להכרעה")}</span><input name="criterion" maxlength="500" required></label>
        <label class="field"><span>${local("Event or policy cycle", "אירוע או מחזור מדיניות")}</span><input name="cycle" maxlength="100" required></label>
        <label class="field"><span>${local("Observation end date", "תאריך סיום התצפית")}</span><input name="horizon" dir="ltr" placeholder="dd/mm/yyyy" pattern="[0-9]{2}/[0-9]{2}/[0-9]{4}" maxlength="10" required></label>
        <button type="submit">${local("Freeze forecast", "שמירת תחזית קבועה")}</button></form>` : ""}
        <button data-refresh class="secondary compact-button">${local("Refresh forecast history", "רענון היסטוריית התחזיות")}</button>
        <p data-status role="status"></p><div data-history></div>`;
      const form = mount.querySelector("[data-freeze]");
      const canFreeze = node => Number.isFinite(node?.probability) && node.probabilitySource !== "implied";
      view.updateChance = () => {
        if (!form) return;
        const node = view.result.nodes.find(n=>n.id === form.elements.node.value);
        let message = local("Enter a probability in the breakdown first.", "יש להזין תחילה הסתברות בפירוט ההסתברויות.");
        if (node?.probabilitySource === "conflict") {
          message = local("Correct the chances of a rise and a fall in the probability breakdown.",
            "תקנו את הסיכויים לעלייה ולירידה בפירוט ההסתברויות.");
        } else if (node?.probabilitySource === "implied") {
          message = local("The other direction has a 100% chance, implying 0% for this arrow. To freeze it, enter 0% in the breakdown.",
            "לכיוון ההפוך הוזנה הסתברות של 100%, ולכן ההסתברות של החץ הזה היא 0%. כדי לקבע אותה, הזינו 0% בפירוט ההסתברויות.");
        } else if (canFreeze(node)) {
          message = local("Conditional probability ", "הסתברות מותנית ") + percent(node.probability);
        }
        form.querySelector("[data-chance]").textContent = message;
        form.querySelector("button").disabled = view.saving || !canFreeze(node);
      };
      form?.elements.node.addEventListener("change", view.updateChance);
      view.updateChance();
      mount.querySelector("[data-refresh]").addEventListener("click", load);
      mount.onsubmit = async event => {
        event.preventDefault();
        const submitted = event.target;
        if (active !== view || view.saving) return;
        const fields = Object.fromEntries(new FormData(submitted));
        let address = endpoint;
        if (submitted === form) {
          const node = view.result.nodes.find(n=>n.id === fields.node);
          if (!canFreeze(node)) return;
          Object.assign(fields, {probability:node.probability, probability_source:node.probabilitySource, model_version:view.result.modelVersion, workflow:result.id,
            horizon:fields.horizon.split("/").reverse().join("-")});
        } else if (submitted.dataset.resolve) {
          fields.observed_on = fields.observed_on.split("/").reverse().join("-");
          address += "/" + encodeURIComponent(submitted.dataset.resolve) + "/outcome";
        } else return;
        view.request++;
        view.saving = true;
        busy(submitted, true);
        try {
          const data = await context.api(address, {method:"POST", body:JSON.stringify(fields)});
          if (active !== view) return;
          view.request++;
          showHistory(data);
          status(local("Saved.", "נשמר."));
        } catch (error) { status(errorMessage(error)); }
        finally { view.saving = false; busy(submitted, false); view.updateChance(); }
      };
      load();
    }
    panel.ontoggle = start;
    start();
  }
  function reset() {
    active = null;
    const panel = document.getElementById("macroCalibrationPanel");
    const mount = document.getElementById("macroCalibrationContent");
    if (panel) { panel.ontoggle = null; panel.open = false; }
    if (mount) { mount.onsubmit = null; mount.replaceChildren(); }
  }
  window.PortfolioMacroCalibration = {render, reset};
})();
