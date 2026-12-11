const { execFile } = require("node:child_process");
const { setTimeout: delay } = require("node:timers/promises");
const { promisify } = require("node:util");

const run = promisify(execFile);

async function waitForGnomeTray() {
  if (process.platform !== "linux" || !process.env.XDG_CURRENT_DESKTOP?.split(":").includes("GNOME")) return;

  const deadline = performance.now() + 15000;
  // Electron may be left on its GTK fallback if AppIndicators starts after it.
  while (performance.now() < deadline) {
    try {
      const { stdout } = await run("gdbus", [
        "call", "--session", "--dest", "org.kde.StatusNotifierWatcher",
        "--object-path", "/StatusNotifierWatcher",
        "--method", "org.freedesktop.DBus.Properties.Get",
        "org.kde.StatusNotifierWatcher", "IsStatusNotifierHostRegistered",
      ], { timeout: 500 });
      if (stdout.trim() === "(<true>,)") return;
    } catch (error) {
      if (error.code === "ENOENT") return;
    }
    // GNOME can also be configured without AppIndicators.
    await delay(250);
  }
}

module.exports = { waitForGnomeTray };
