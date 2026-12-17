// UI fixture only. Every request is intercepted before it can reach a server or a model.
// Requires Node, playwright-core, axe-core and a Chrome binary (optional CHROME_PATH).
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const { chromium } = require("playwright-core");

const read = filename => fs.readFileSync(path.join(__dirname, filename), "utf8");
const state = {
  revision: 1, status: "idle", stage: "idle", cycle: 23, stop_requested: false,
  reason: "", ready: true, checkpoint: false,
  settings: {model: "gpt-6.3-astra", effort: "max", auto_continue: true,
    max_cycles: 5, max_minutes: 0, max_tokens: 0, stagnation_limit: 3},
  models: {"gpt-6.3-astra": ["low", "medium", "high", "xhigh", "max", "ultra"], "test-model": ["low", "high"]},
  next_prompt: read("../default-prompt.md"), steering: "", history: [],
  best: {A: "Cycle 19 Combined", B: "Cycle 21 Business Quality", C: "No change"},
  session: {cycles: 0, tokens: 0, started_at: null}, stagnation: 0
};

async function run(browser) {
  const page = await browser.newPage({viewport: {width: 1350, height: 950}});
  page.setDefaultTimeout(7000);
  const error = [];
  const writes = [];
  let stale = false, disconnect = false;
  const sel = id => page.locator("#" + id);
  page.on("pageerror", e => error.push(e.message));
  await page.route("**/*", async route => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.origin !== "http://127.0.0.1:9091") {
      error.push("Unexpected remote request");
      return route.abort();
    }
    const name = url.pathname.slice(1);
    if (["style.css", "app.js"].includes(name)) {
      return route.fulfill({body: read(name), contentType: name === "style.css" ? "text/css" : "application/javascript"});
    }
    if (!name) {
      return route.fulfill({body: read("index.html").replace("__LOOP_TOKEN__", "fixture"), contentType: "text/html"});
    }
    if (request.headers()["x-loop-token"] !== "fixture") error.push("Missing loop token");
    if (disconnect) return route.abort();
    if (name === "api/cycles/23/download") return route.fulfill({body: "fixture", contentType: "application/zip"});
    if (request.method() === "POST") {
      writes.push(name);
      const data = request.postDataJSON();
      if (stale) {
        stale = false;
        return route.fulfill({status: 409, json: {error: "stale"}});
      }
      if (name !== "api/stop" && +request.headers()["x-loop-revision"] !== state.revision) error.push("Missing revision guard");
      if (name === "api/start") state.next_prompt = data.prompt;
      if (name === "api/resume" && state.checkpoint) {
        state.status = state.stop_requested ? "stopping" : "running";
        state.reason = "";
      } else if (name === "api/start" || name === "api/resume") {
        Object.assign(state, {status: "running", stop_requested: false, stage: "research", steering: "", reason: ""});
      } else if (name === "api/stop") {
        Object.assign(state, {status: "stopping", stop_requested: true, stage: "qa"});
      } else if (name === "api/steer") state.steering = data.text;
      else if (name === "api/settings") state.settings = data;
      else error.push("Unexpected action");
      state.revision++;
    } else if (name !== "api/state") error.push("Unexpected read");
    return route.fulfill({json: state});
  });
  const scan = async label => {
    await page.addScriptTag({path: require.resolve("axe-core/axe.min.js")});
    const scan = await page.evaluate(async () => {
      const result = await window.axe.run();
      return result.violations.map(v => [v.id, v.nodes.map(n => n.target.join(",")).join(" ")]);
    });
    if (scan.length) error.push([label, scan]);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), label);
    if (process.env.SHOTS) {
      fs.mkdirSync(path.join(__dirname, ".work"), {recursive: true});
      await page.screenshot({path: path.join(__dirname, ".work", label + ".png"), fullPage: true});
    }
  };
  const seen = async (id, string) => page.waitForFunction(([id, string]) => document.getElementById(id).textContent.includes(string), [id, string]);
  await page.goto("http://127.0.0.1:9091/");
  await sel("action").waitFor();
  await scan("initial");
  state.backlog_conflict = 24;
  await seen("notice", "Restore the matching research journal");
  assert(await sel("action").isDisabled());
  state.backlog_conflict = null;
  await sel("notice").waitFor({state: "hidden"});
  assert.match(await page.locator("main").ariaSnapshot(), /button "Start research"/);
  assert.equal(await sel("prompt").inputValue(), read("../default-prompt.md"));
  await sel("prompt").fill("   ");
  await seen("promptNote", "default Company Outlook prompt");
  assert(await sel("action").isEnabled());
  await sel("language").click();
  await seen("promptNote", "ברירת המחדל");
  await sel("helpOpen").click();
  assert.match(await sel("help").textContent(), /לרוקן את השדה/);
  assert.match(await sel("help").textContent(), /מנהל המחקר מדרג חלופות/);
  await page.keyboard.press("Escape");
  await sel("language").click();
  await sel("resetPrompt").click();
  assert.equal(await sel("prompt").inputValue(), read("../default-prompt.md"));
  await sel("steering").fill("Unsaved");
  assert(await sel("action").isDisabled());
  await sel("discard").click();
  assert(await sel("action").isEnabled());
  await sel("prompt").fill("Research public sources");
  await sel("settingsOpen").focus();
  await page.keyboard.press("Enter");
  assert.match(await sel("settings").textContent(), /Research and QA model/);
  assert.match(await sel("settings").textContent(), /Research Director uses Astra 6.3 with high reasoning effort/);
  await scan("settings");
  await sel("max_cycles").fill("0");
  await sel("save").click();
  assert.equal(await page.evaluate(() => document.activeElement.id), "max_cycles");
  await sel("max_cycles").fill("9");
  await sel("model").selectOption("test-model");
  assert.equal(await sel("effort").inputValue(), "low");
  await sel("model").selectOption("gpt-6.3-astra");
  await sel("effort").selectOption("max");
  await sel("save").click();
  await sel("settings").waitFor({state: "hidden"});
  assert.equal(state.settings.max_cycles, 9);
  assert.equal(await sel("prompt").inputValue(), "Research public sources");
  await sel("prompt").fill("");
  await sel("action").focus();
  await page.keyboard.press("Enter");
  await seen("status", "Running");
  assert.equal(state.next_prompt, read("../default-prompt.md"));
  await sel("steering").fill("Check the public annual report");
  state.stage = "qa";
  state.revision++;
  await seen("stage", "Independent QA");
  assert.equal(await sel("steering").inputValue(), "Check the public annual report");
  assert.equal(await page.evaluate(() => document.activeElement.id), "steering");
  await sel("steer").click();
  await seen("steerStatus", "Saved");
  state.stage = "director";
  state.revision++;
  await seen("stage", "Research Director");
  assert.equal(await page.locator("[aria-current=step]").textContent(), "Research Director");
  await sel("action").focus();
  await page.keyboard.press("Space");
  await seen("status", "Finishing");
  await page.reload();
  await seen("actionText", "Stop requested");
  assert(await sel("action").isDisabled());
  assert.equal(await sel("steering").inputValue(), state.steering);
  await sel("settingsOpen").click();
  assert(await sel("max_cycles").isDisabled());
  await page.keyboard.press("Escape");
  assert.equal(await page.evaluate(() => document.activeElement.id), "settingsOpen");
  await scan("stopping");
  await sel("language").click();
  await page.setViewportSize({width: 365, height: 780});
  await scan("rtl");
  const prompt = "Read the next public report.";
  const unknown = {effect:"not_comparable", pairs:0, evidence:"Inputs missing"};
  state.history.push({
    cycle: 23, status: "passed", tokens: null, next_prompt: prompt, progress: true,
    comparison:{change:"New evidence", A:{effect:"mixed", pairs:12, evidence:"Tradeoff"},
      B:unknown, C:unknown, advice:"redirect", rationale:"Duplicate cases", stop_when:"No new cases"},
    summary: "<img src=/unsafe> quoted text", recommendation: "Check public data.",
    models: ["Candidate version 9 *"], archive_sha256: "abc".repeat(21) + "1",
    finished_at: "2026-12-15T08:00:00+00:00"
  });
  Object.assign(state, {status: "stopped", stop_requested: true, reason: "user_stop", cycle: 24,
    stage: "idle", next_prompt: prompt, backlog_pending: true, revision: state.revision + 1});
  await seen("status", "נעצר");
  await seen("notice", "המחזור נשמר");
  await sel("helpOpen").click();
  assert.match(await sel("help").textContent(), /יומן ברירת המחדל/);
  await page.keyboard.press("Escape");
  await page.locator("summary").click();
  await scan("history");
  assert.match(await sel("results").textContent(), /תוצאות מעורבות · מקרים תואמים 12/);
  assert.match(await sel("results").textContent(), /מתי לעצור/);
  assert.match(await sel("results").textContent(), /15\/12\/2026/);
  assert.match(await sel("results").textContent(), /Candidate version 9 \*/);
  assert.equal(await page.locator("img").count(), 0);
  const download = page.waitForEvent("download");
  await page.locator("#results button").click();
  assert.equal((await download).suggestedFilename(), "outlook-cycle-23.zip");
  await sel("settingsOpen").click();
  await scan("rtlSettings");
  await page.keyboard.press("Escape");
  await sel("language").click();
  await seen("notice", "Cycle saved. BACKLOG.md");
  assert.match(await sel("results").textContent(), /Mixed results · Matched cases 12/);
  assert.match(await sel("results").textContent(), /Change direction/);
  Object.assign(state, {backlog_pending: false, revision: state.revision + 1});
  await sel("notice").waitFor({state: "hidden"});
  assert.equal(await page.locator("details[open]").count(), 1);
  assert.equal(await sel("prompt").inputValue(), prompt);
  stale = true;
  await sel("action").click();
  await seen("notice", "state changed");
  assert.equal(state.status, "stopped");
  await sel("action").click();
  await seen("status", "Running");
  assert.equal(state.next_prompt, prompt);
  disconnect = true;
  await seen("connectionText", "Connection lost");
  assert(await sel("action").isDisabled());
  disconnect = false;
  await sel("retry").click();
  await seen("connectionText", "Connected");
  assert(await sel("notice").isHidden());
  assert(await sel("action").isEnabled());
  await sel("helpOpen").click();
  assert.match(await sel("help").textContent(), /each saved cycle updates F-011 and F-012/);
  assert.match(await sel("help").textContent(), /redirect --prompt-file PATH/);
  assert.match(await sel("help").textContent(), /An automatic change of direction requires the completed cycle to pass QA/);
  await scan("mobileHelp");
  await page.keyboard.press("Escape");
  await page.setViewportSize({width: 320, height: 720});
  await sel("action").dispatchEvent("pointerdown");
  Object.assign(state, {stage: "qa", status: "interrupted", reason: "interrupted", stop_requested: true,
    checkpoint: true, revision: state.revision + 1});
  await seen("status", "Interrupted");
  await sel("action").dispatchEvent("click");
  await seen("notice", "state changed");
  assert.equal(state.status, "interrupted");
  await seen("explain", "finish only this cycle");
  await scan("checkpoint");
  await sel("action").click();
  await seen("actionText", "Stop requested");
  assert.equal(state.stage, "qa");

  const correction = "Verify cash settlement. Preserve the original cutoff.";
  state.history.push({
    cycle: 24, status: "rejected", progress: false, tokens: 64000,
    summary: "Evidence left grant recognition unresolved.",
    recommendation: "Reconcile the published amounts.",
    director: {
      action: "correct",
      rationale: "Verify that the contract liability was actually settled.",
      next_prompt: "Look for paid invoices or applied setoffs.",
      stop_when: "No public document confirms settlement by the cutoff."
    },
    next_prompt: correction, reason: "stagnation",
    finished_at: "2026-12-15T09:00:00+00:00"
  });
  Object.assign(state, {status: "paused", stop_requested: false, reason: "stagnation",
    cycle: 25, stage: "idle", checkpoint: false, next_prompt: correction, revision: state.revision + 1});
  await seen("reason", "Several cycles made no progress");
  const rejected = page.locator("details[data-cycle='24']");
  await rejected.locator("summary").focus();
  await page.keyboard.press("Enter");
  await rejected.getByText("Correct the report", {exact: true}).waitFor();
  assert.match(await rejected.innerText(), /QA rejected/);
  assert.match(await rejected.innerText(), /Verify that the contract liability was actually settled/);
  assert.match(await rejected.innerText(), /Look for paid invoices or applied setoffs/);
  assert.match(await rejected.innerText(), /No public document confirms settlement by the cutoff/);
  assert.match(await rejected.getByText("Correction prompt", {exact: true}).locator("+ p").innerText(), /Preserve the original cutoff/);
  assert.equal(await rejected.locator(".ranked-directions").count(), 0);

  const nextDirection = "Test supplier-switching costs against contract renewal evidence.";
  state.history.push({
    cycle: 25, status: "passed", progress: false, tokens: 45000, line_exhausted: true,
    summary: "The findings explain cash timing without enabling a consistent peer comparison.",
    recommendation: "Retain the current warning benchmark.",
    director: {
      action: "abandon", current_line: "Cash settlement timing",
      rationale: "The remaining records cannot establish a consistent comparison.",
      alternatives: [
        {objective: "B", mechanism: "Supplier-switching costs", viable: true, rationale: "Renewal dates and contract changes are public."},
        {objective: "A", mechanism: "Customer concentration", viable: true, rationale: "Disclosure consistency still needs a coverage check."},
        {objective: "C", mechanism: "Margin sensitivity", viable: false, rationale: "The available filings omit the required price and volume breakdown."}
      ],
      next_prompt: nextDirection, stop_when: "Fewer than two firms disclose comparable renewal activity."
    },
    next_prompt: nextDirection, reason: "cycle_limit", finished_at: "2026-12-15T10:00:00+00:00"
  });
  Object.assign(state, {reason: "cycle_limit", cycle: 26, next_prompt: nextDirection, revision: state.revision + 1});
  await seen("reason", "reached its cycle limit");
  assert.equal(await sel("prompt").inputValue(), nextDirection);
  const abandoned = page.locator("details[data-cycle='25']");
  await abandoned.locator("summary").click();
  assert.match(await abandoned.innerText(), /Drop the hypothesis/);
  assert.match(await abandoned.innerText(), /The researcher marked this line exhausted/);
  const alternatives = abandoned.locator(".ranked-directions li");
  assert.deepEqual(await alternatives.locator(".direction-mechanism").allTextContents(),
    ["Supplier-switching costs", "Customer concentration", "Margin sensitivity"]);
  assert.deepEqual(await alternatives.locator(".badge").allTextContents(), ["Viable", "Viable", "Unavailable"]);
  assert.equal(await abandoned.locator("p.prompt").count(), 1);
  await scan("directorHistory");
  await page.setViewportSize({width: 1350, height: 950});
  await scan("directorDesktop");
  await page.setViewportSize({width: 320, height: 720});
  await sel("language").click();
  await seen("reason", "מכסת המחזורים");
  assert.match(await rejected.innerText(), /נדחה בבקרה/);
  assert.match(await rejected.innerText(), /תיקון הדוח/);
  assert(await rejected.evaluate(element => element.open));
  assert(await abandoned.evaluate(element => element.open));
  assert.match(await abandoned.innerText(), /חלופות לפי סדר עדיפות/);
  assert.deepEqual(await alternatives.locator(".badge").allTextContents(),
    ["מתאימה לבדיקה", "מתאימה לבדיקה", "לא זמינה לבדיקה"]);
  await scan("rtlDirectorHistory");

  Object.assign(state, {reason: "director_escalate", revision: state.revision + 1});
  await seen("reason", "מנהל המחקר השהה");
  Object.assign(state, {status: "failed", stage: "director", reason: "director_error",
    detail: "invalid_director", checkpoint: true, revision: state.revision + 1});
  await seen("reason", "לא עמדה בדרישות המבנה");
  await seen("stage", "מנהל המחקר");
  assert(await sel("action").isEnabled());
  Object.assign(state, {campaign: "checkpoint", revision: state.revision + 1});
  await page.reload();
  await seen("stage", "מנהל המחקר");
  assert(await sel("action").isEnabled());
  await sel("settingsOpen").click();
  assert(await sel("save").isDisabled());
  await page.keyboard.press("Escape");
  Object.assign(state, {status:"paused", stage:"idle", reason:"cycle_limit",
    campaign:"archived", checkpoint:false, revision:state.revision+1});
  await seen("explain", "נשמר בארכיון");
  assert(await sel("action").isDisabled());
  await sel("language").click();
  await seen("explain", "Campaign cycle archived");
  assert(await sel("action").isDisabled());
  assert.deepEqual(error, []);
  assert.deepEqual(writes, ["api/settings", "api/start", "api/steer", "api/stop", "api/resume", "api/resume", "api/resume"]);
  console.log("Synthetic Chrome UI checks passed, including 11 axe scans.");
}

(async () => {
  const browser = await chromium.launch({executablePath: process.env.CHROME_PATH || "/usr/bin/google-chrome"});
  try { await run(browser); } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
