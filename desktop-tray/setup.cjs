const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");
const { spawn } = require("node:child_process");
const { X509Certificate } = require("node:crypto");
const { parseArgs } = require("node:util");

const platform = process.platform;
const id = "org.accountsmanager.tray";
const xdgConfig = process.env.XDG_CONFIG_HOME || path.join(os.homedir(), ".config");
const configDirectory = platform === "darwin"
  ? path.join(os.homedir(), "Library", "Application Support", id)
  : path.join(xdgConfig, id);
const configFile = path.join(configDirectory, "connection.json");
const startupFile = platform === "darwin"
  ? path.join(os.homedir(), "Library", "LaunchAgents", id + ".plist")
  : path.join(xdgConfig, "autostart", id + ".desktop");

function save(file, data) {
  fs.mkdirSync(path.dirname(file), { recursive: true, mode: 0o700 });
  const temporary = file + "." + process.pid;
  fs.writeFileSync(temporary, data, { mode: 0o600, flag: "wx" });
  fs.renameSync(temporary, file);
}

function desktopQuote(value) {
  if (/[\r\n\0]/u.test(value)) throw new Error("The installation path contains unsupported characters.");
  // Exec quoting is processed after the desktop-entry string escapes.
  const quoted = value.replace(/["`$\\]/gu, "\\$&").replace(/%/gu, "%%");
  return '"' + quoted.replace(/\\/gu, "\\\\") + '"';
}

function startupContents(args, system = platform) {
  if (system === "darwin") {
    const xml = value => value.replace(/[&<>]/gu, character => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[character]);
    return `<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "https://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>${id}</string>
  <key>ProgramArguments</key><array>${args.map(arg => `<string>${xml(arg)}</string>`).join("")}</array>
  <key>RunAtLoad</key><true/>
  <key>LimitLoadToSessionType</key><string>Aqua</string>
</dict></plist>
`;
  }
  return `[Desktop Entry]
Type=Application
Name=Accounts Manager
Exec=${args.map(desktopQuote).join(" ")}
Terminal=false
X-GNOME-Autostart-enabled=true
`;
}

function setup() {
  if (!["darwin", "linux"].includes(platform)) throw new Error("This tray client supports Linux and macOS.");
  const { values } = parseArgs({ options: {
    url: { type: "string", default: "https://localhost:6443" },
    certificate: { type: "string" },
    "disable-autostart": { type: "boolean" },
    "no-launch": { type: "boolean" },
  } });
  if (values["disable-autostart"]) {
    fs.rmSync(startupFile, { force: true });
    process.stdout.write("Accounts Manager tray login startup disabled.\n");
    return;
  }
  const url = new URL(values.url);
  if (url.protocol !== "https:" || url.username || url.password || url.pathname !== "/" || url.search || url.hash) {
    throw new Error("Provide the HTTPS origin of Accounts Manager, including its port when needed.");
  }
  const localCertificate = path.resolve(__dirname, "../certs/server.crt");
  const certificate = values.certificate || (url.origin === "https://localhost:6443" && fs.existsSync(localCertificate) ? localCertificate : null);
  const fingerprint = certificate ? new X509Certificate(fs.readFileSync(certificate)).fingerprint256 : null;
  const electron = require("electron");
  const launchArgs = [__dirname];
  save(configFile, JSON.stringify({ origin: url.origin, fingerprint }) + "\n");
  save(startupFile, startupContents([electron, ...launchArgs]));
  if (!values["no-launch"]) {
    const child = spawn(electron, [...launchArgs, "--show"], { detached: true, stdio: "ignore" });
    child.on("error", () => process.stderr.write("Could not launch the tray. Run npm start to view the error.\n"));
    child.unref();
  }
  process.stdout.write("Accounts Manager tray configured to start at desktop login.\n");
}

if (require.main === module) {
  try {
    setup();
  } catch (error) {
    process.stderr.write(`Tray setup failed: ${error.message}\n`);
    process.exitCode = 1;
  }
}
module.exports = { configFile, startupFile, startupContents };
