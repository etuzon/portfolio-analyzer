---
name: accounts-manager-tray
description: Develop, repair or verify the Linux and macOS Accounts Manager system tray, login startup, portfolio popup, and blinking alarm indicator.
---

# Accounts Manager desktop tray

Use [Accounts Manager](../accounts-manager/SKILL.md) for general project work and [feature skill maintenance](../accounts-manager-feature-skills/SKILL.md) when changing the companion. The README section **Desktop tray** describes installation, certificate setup and login startup.

## Code and behavior

- `desktop-tray/setup.cjs` writes the per-user connection and startup files. Linux uses XDG Autostart and macOS uses an Aqua LaunchAgent. Desktop login starts one background instance. The setup command opens the sign-in popup on first launch. Native tray activation and popup placement live in `desktop-tray/main.cjs`. The Ubuntu GNOME AppIndicators extension sends direct activation on a double-click. Its single-click menu includes **Open summary**. Verify direct activation and the menu on the desktop in use.
- The native tray uses a light briefcase with a handle and dark edge for contrast on both light and dark system bars. Keep `desktop-tray/icons/portfolio*.png` at 16, 32 and 48 px and `alarm*.png` as the same silhouette with an amber dot near the upper-right corner. The app artwork in `web/assets/app-icon.svg` brands the summary window. The native menu offers **Open summary** and **Quit**. The summary opens the dashboard through **Full portfolio** (לתיק המלא in Hebrew) and also provides **Quit** (יציאה). Use **Refresh** in the summary for a manual check. The companion retries its server connection automatically.
- The sandboxed Electron window uses an isolated persistent cookie profile and HTTPS. For a self-signed deployment, the setup can pin a supplied server certificate. Keep all credentials in Accounts Manager's ordinary session flow. The narrow preload bridge reports only alarm count, language and reduced-motion state, and permits fixed native actions from the configured tray page.
- `/?desktop=tray` activates the summary in `web/desktop-tray.js`. The authenticated `GET /api/portfolio/tray` reads coherent dashboard inputs and saved FX. The surface reuses the portfolio filters, group valuation infrastructure, native cash, risk engines and the dashboard's `displayedAlarms()`. Keep those contracts shared.
- The portfolio and account values are in ILS. Display currency symbols on the total and each account row. Hebrew uses ש״ח for shekels and English uses ₪. USD uses $, and distinct dollar currencies retain qualifiers such as CA$ and A$. Symbols affect display only, and the original ISO currency and signed amount still drive valuation. Cash is signed and shown in the account currency. Include recorded loans and qualifying collateral through the existing ledger rules. ESOP and separately recorded funds are outside the summary. A missing mark, FX, cash, or loan contribution yields a known subtotal or unavailable amount. The capped score meter uses 0–100, and the scenario loss percentage can exceed 100. Keep partial, estimated and nonpositive-equity states explicit.
- Poll every minute and every 15 seconds during an analytics refresh. The icon alternates between normal and badged states for alarms and uses a steady badge when reduced motion is enabled. Polls preserve available data on failure, label failed refreshes, and clear sensitive figures and alarm state when the session ends. The web dashboard owns alarm actions and explicit retries of failed enrichment. The tray Refresh button rereads the saved summary.

## Verification

Test login startup, direct activation or the desktop's menu fallback, Escape and focus-loss dismissal, Hebrew and English, sign-out, alarm appearance and clearing, reduced motion, and offline recovery. Use sanitized fixture portfolios to check mixed currencies, negative cash, missing FX, and both the capped score and uncapped stress loss. Verify native tray behavior on Linux and macOS and confirm the matching Help copy in `web/index.html` and `web/i18n.js`.
