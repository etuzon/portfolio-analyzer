const fs = require("node:fs");
const path = require("node:path");
const { X509Certificate } = require("node:crypto");
const { app, BrowserWindow, Menu, Tray, dialog, ipcMain, nativeImage, screen, shell } = require("electron");
const { configFile } = require("./setup.cjs");

app.setName("Accounts Manager Tray");
app.setPath("userData", path.dirname(configFile));

const labels = {
  en: { app: "Accounts Manager", open: "Open summary", dashboard: "Open dashboard", refresh: "Retry",
    quit: "Quit", alarms: "Alarms", offline: "Could not connect to Accounts Manager.",
    incompatible: "This Accounts Manager server needs the desktop tray feature." },
  he: { app: "מנהל החשבונות", open: "פתיחת הסיכום", dashboard: "פתיחת לוח הבקרה", refresh: "ניסיון חוזר",
    quit: "יציאה", alarms: "התראות", offline: "לא ניתן להתחבר למנהל החשבונות.",
    incompatible: "בשרת מנהל החשבונות נדרשת תמיכה ביישום הסמל." },
};

async function start() {
  let config;
  try {
    config = JSON.parse(fs.readFileSync(configFile, "utf8"));
    if (new URL(config.origin).origin !== config.origin || !config.origin.startsWith("https://")) throw new Error();
  } catch {
    dialog.showErrorBox("Accounts Manager Tray", "Run npm run setup in desktop-tray to configure the server.");
    app.quit();
    return;
  }

  app.dock?.hide();
  const target = config.origin + "/?desktop=tray";
  const panel = new BrowserWindow({
    title: labels.en.app, show: false, frame: false, width: 630, height: 665, skipTaskbar: true,
    resizable: false, backgroundColor: "#0d1323", autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"), partition: "persist:accounts-tray",
      nodeIntegration: false, contextIsolation: true, sandbox: true, backgroundThrottling: false,
    },
  });
  const contents = panel.webContents;
  const session = contents.session;
  session.setPermissionRequestHandler((_contents, _permission, callback) => callback(false));
  session.setPermissionCheckHandler(() => false);
  const readPaths = new Set(["/api/health", "/api/auth/session", "/api/portfolio/tray", "/api/alerts", "/api/local/events", "/api/settings/client-state"]);
  const authWritePaths = new Set(["/api/auth/login", "/api/auth/change-password", "/api/auth/logout"]);
  session.webRequest.onBeforeRequest({ urls: ["http://*/*", "https://*/*"] }, (request, callback) => {
    const url = new URL(request.url);
    const allowed = url.origin === config.origin && (
      request.method === "GET" && (!url.pathname.startsWith("/api/") || readPaths.has(url.pathname))
      || request.method === "POST" && authWritePaths.has(url.pathname)
    );
    callback({ cancel: !allowed });
  });

  if (config.fingerprint) {
    const hostname = new URL(config.origin).hostname;
    session.setCertificateVerifyProc((request, callback) => {
      if (request.hostname !== hostname) return callback(-3);
      try {
        const certificate = new X509Certificate(request.certificate.data);
        const now = Date.now();
        const valid = certificate.fingerprint256 === config.fingerprint
          && Date.parse(certificate.validFrom) <= now && now <= Date.parse(certificate.validTo);
        return callback(valid ? 0 : -2);
      } catch {
        return callback(-2);
      }
    });
  }
  contents.on("will-navigate", (event, url) => { if (url !== target) event.preventDefault(); });
  contents.on("will-redirect", (event, url) => { if (url !== target) event.preventDefault(); });
  contents.on("will-attach-webview", event => event.preventDefault());
  contents.setWindowOpenHandler(() => ({ action: "deny" }));
  contents.on("before-input-event", (event, input) => {
    if (input.type === "keyDown" && input.key === "Escape") {
      event.preventDefault();
      panel.hide();
    }
  });

  const icon = name => nativeImage.createFromPath(path.join(__dirname, "icons", name + ".png"));
  const normal = icon("portfolio");
  const alert = icon("alarm");
  const tray = new Tray(normal);
  let count = 0;
  let motion = true;
  let flash = false;
  let language = "en";
  let connected = false;
  let retry;
  let handshake;
  let showingAlert = false;
  const copy = () => labels[language];
  const openDashboard = () => { void shell.openExternal(config.origin + "/"); };

  function updateTray() {
    const alertVisible = Boolean(count && (!motion || flash));
    if (alertVisible !== showingAlert) {
      showingAlert = alertVisible;
      tray.setImage(alertVisible ? alert : normal);
    }

  }

  function updateTooltip() {
    tray.setToolTip(count ? `${copy().app} · ${copy().alarms} ${count}` : copy().app);
  }

  function openPanel() {
    const cursor = screen.getCursorScreenPoint();
    const anchor = tray.getBounds();
    const anchored = anchor.width > 0 && anchor.height > 0;
    const point = anchored ? { x: anchor.x + anchor.width / 2, y: anchor.y + anchor.height / 2 } : cursor;
    const area = screen.getDisplayNearestPoint(point).workArea;
    const width = Math.min(area.width, 630);
    const height = Math.min(area.height, 665);
    const minX = area.x, maxX = area.x + area.width - width;
    const below = anchored ? anchor.y + anchor.height + 6 : point.y + 8;
    const above = anchored ? anchor.y - height - 6 : point.y - height - 8;
    const y = below + height <= area.y + area.height ? below : above;
    panel.setBounds({
      x: Math.round(Math.max(minX, Math.min(maxX, point.x - width / 2))),
      y: Math.round(Math.max(area.y, Math.min(area.y + area.height - height, y))),
      width, height,
    });
    panel.show();
    panel.focus();
    if (connected) contents.send("tray-refresh");
    else load();
  }

  function failure(reason = "offline") {
    connected = false;
    count = 0;
    updateTray();
    updateTooltip();
    clearTimeout(retry);
    clearTimeout(handshake);
    const words = copy();
    const page = `<!doctype html><html lang="${language}" dir="${language === "he" ? "rtl" : "ltr"}"><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'"><title>${words.app}</title><body style="margin:0;padding:32px;color:#e1eaff;background:#0d1323;font:16px system-ui"><h1>${words.app}</h1><p role="status">${words[reason]}</p><p>${words.refresh}…</p></body></html>`;
    void panel.loadURL("data:text/html;charset=UTF-8," + encodeURIComponent(page)).catch(() => {});
    retry = setTimeout(load, 30000);
  }

  let loading = false;
  function load() {
    if (loading) return;
    clearTimeout(retry);
    loading = true;
    panel.loadURL(target).then(() => {
      if (!connected) handshake = setTimeout(() => failure("incompatible"), 2500);
    }).catch(() => failure()).finally(() => { loading = false; });
  }

  function refresh() {
    if (connected) contents.send("tray-refresh");
    else load();
  }

  function contextMenu() {
    return Menu.buildFromTemplate([
      { label: copy().open, click: openPanel },
      { label: copy().dashboard, click: openDashboard },
      { label: copy().refresh, click: refresh },
      { type: "separator" },
      { label: copy().quit, click: () => app.quit() },
    ]);
  }

  const trusted = event => event.sender === contents && event.senderFrame === contents.mainFrame
    && event.senderFrame.url === target;
  ipcMain.on("tray-status", (event, status) => {
    if (!trusted(event) || !status || !Number.isSafeInteger(status.alarms) || status.alarms < 0) return;
    if (Object.hasOwn(labels, status.language) && language !== status.language) {
      language = status.language;
      if (process.platform === "linux") tray.setContextMenu(contextMenu());
    }
    if (count === 0 && status.alarms > 0) flash = true;
    count = status.alarms;
    motion = status.motion === true;
    clearTimeout(handshake);
    connected = true;
    updateTray();
    updateTooltip();
  });
  ipcMain.on("tray-command", (event, action) => {
    if (!trusted(event)) return;
    if (action === "dashboard") openDashboard();
    if (action === "hide") panel.hide();
    if (action === "quit") app.quit();
  });

  const blink = setInterval(() => {
    if (!count || !motion) return;
    flash = !flash;
    updateTray();
  }, 650);
  if (process.platform === "linux") tray.setContextMenu(contextMenu());
  tray.on("right-click", () => tray.popUpContextMenu(contextMenu()));
  tray.on("click", () => panel.isVisible() ? panel.hide() : openPanel());
  panel.on("blur", () => panel.hide());
  let quitting = false;
  panel.on("close", event => {
    if (quitting) return;
    event.preventDefault();
    panel.hide();
  });
  contents.on("render-process-gone", () => failure());
  app.on("second-instance", openPanel);
  app.on("before-quit", () => {
    quitting = true;
    clearInterval(blink);
    clearTimeout(retry);
    clearTimeout(handshake);
  });
  updateTooltip();
  if (process.argv.includes("--show")) openPanel();
  else load();
}

if (!app.requestSingleInstanceLock()) app.quit();
else app.whenReady().then(start);
