const { contextBridge, ipcRenderer } = require("electron");

if (process.isMainFrame) {
  contextBridge.exposeInMainWorld("accountsTray", {
    report: status => ipcRenderer.send("tray-status", status),
    command: action => ipcRenderer.send("tray-command", action),
    onRefresh: callback => ipcRenderer.on("tray-refresh", () => callback()),
  });
}
