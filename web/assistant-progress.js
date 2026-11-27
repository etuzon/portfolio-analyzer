/* Observe one authenticated question; progress never sends or restarts it. */
(() => {
  "use strict";
  const stages = new Set(["queued", "preparing", "model", "reading", "writing", "retrying", "saving", "completed", "failed"]);
  function begin({poll, isCurrent, onUpdate, now = () => Date.now(), schedule = setTimeout, cancel = clearTimeout}) {
    const requestId = globalThis.crypto?.randomUUID?.() || "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, char => {
      const value = Math.floor(Math.random() * 16); return (char === "x" ? value : value & 3 | 8).toString(16);
    });
    const started = now();
    const state = {requestId, stage: "sending", model_requests: 0, rest_requests: 0, elapsed_seconds: 0, unavailable: false};
    let stopped = false, timer = null, heartbeat = null, hasReceipt = false;
    const active = () => !stopped && isCurrent();
    const stop = () => { stopped = true; if (timer !== null) cancel(timer); if (heartbeat !== null) cancel(heartbeat); timer = null; heartbeat = null; };
    const later = () => { if (active()) { timer = schedule(tick, 1000); timer?.unref?.(); } else stop(); };
    const tick = async () => {
      if (!active()) { stop(); return; }
      state.elapsed_seconds = Math.max(0, Math.floor((now() - started) / 1000));
      try {
        const result = await poll(requestId);
        if (!active()) { stop(); return; }
        if (result?.request_id !== requestId || !stages.has(result.stage)
            || !["queued", "running", "completed", "failed"].includes(result.status)) throw new Error("Invalid progress response");
        hasReceipt = true;
        state.stage = result.stage;
        for (const key of ["model_requests", "rest_requests"]) {
          if (Number.isSafeInteger(result[key]) && result[key] >= 0 && result[key] <= 100) state[key] = result[key];
        }
        state.unavailable = false;
        if (result.status === "completed" || result.status === "failed") stop();
      } catch (error) {
        if (!active()) { stop(); return; }
        // A first 404 is normal before POST acceptance. Never resubmit here.
        if (error?.status !== 404 || hasReceipt) state.unavailable = true;
        if (error?.status === 401 || error?.status === 403) stop();
      }
      if (isCurrent()) onUpdate(state);
      later();
    };
    const beat = () => {
      if (!active()) { stop(); return; }
      state.elapsed_seconds = Math.max(0, Math.floor((now() - started) / 1000));
      onUpdate(state);
      heartbeat = schedule(beat, 1000); heartbeat?.unref?.();
    };
    timer = schedule(tick, 400); timer?.unref?.();
    heartbeat = schedule(beat, 1000); heartbeat?.unref?.();
    return {state, requestId, stop};
  }
  window.PortfolioAssistantProgress = Object.freeze({begin});
})();
