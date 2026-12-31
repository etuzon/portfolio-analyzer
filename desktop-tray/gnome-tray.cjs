const { execFile, spawn } = require("node:child_process");
const path = require("node:path");
const { createInterface } = require("node:readline");
const { setTimeout: delay } = require("node:timers/promises");
const { promisify } = require("node:util");

const run = promisify(execFile);

async function waitForGnomeTray(waitAtLogin) {
  const deadline = performance.now() + (waitAtLogin ? 15000 : 0);
  // Electron may be left on its GTK fallback if AppIndicators starts after it.
  do {
    try {
      const { stdout } = await run("gdbus", [
        "call", "--session", "--dest", "org.kde.StatusNotifierWatcher",
        "--object-path", "/StatusNotifierWatcher",
        "--method", "org.freedesktop.DBus.Properties.Get",
        "org.kde.StatusNotifierWatcher", "IsStatusNotifierHostRegistered",
      ], { timeout: 500 });
      if (stdout.trim() === "(<true>,)") return true;
    } catch (error) {
      if (error.code === "ENOENT") return false;
    }
    // GNOME can also be configured without AppIndicators.
    if (performance.now() < deadline) await delay(250);
  } while (performance.now() < deadline);
  return false;
}

async function createGnomeTray({ waitAtLogin, iconDirectory, onActivate, onExit }) {
  if (process.platform !== "linux" || !process.env.XDG_CURRENT_DESKTOP?.split(":").includes("GNOME")) return null;
  if (!await waitForGnomeTray(waitAtLogin)) return null;

  return new Promise(resolve => {
    // GJS is part of GNOME. Keep Electron's tray as the fallback if the helper
    // cannot register, or if the desktop has no AppIndicator host.
    const child = spawn("gjs", ["-m", path.join(__dirname, "gnome-indicator.mjs"), iconDirectory],
      { stdio: ["pipe", "pipe", "inherit"] });
    const lines = createInterface({ input: child.stdout });
    const timeout = setTimeout(() => child.kill(), 3000);
    let ready = false;
    let stopping = false;
    child.stdin.on("error", () => child.kill());
    child.once("close", () => {
      clearTimeout(timeout);
      lines.close();
      if (!ready) resolve(null);
      else if (!stopping) {
        // AppIndicators can keep an exited item's actor for 500 ms.
        setTimeout(() => { if (!stopping) onExit(); }, 600).unref();
      }
    });
    child.once("error", () => child.stdin.destroy());
    lines.on("line", line => {
      if (line === "activate" && ready && !stopping) onActivate();
      if (line !== "ready" || ready) return;
      clearTimeout(timeout);
      ready = true;
      resolve({
        update(badged, tooltip) {
          if (child.stdin.writable) child.stdin.write(JSON.stringify({ badged, tooltip }) + "\n");
        },
        destroy() {
          stopping = true;
          child.stdin.end();
        },
      });
    });
  });
}

module.exports = { createGnomeTray };
