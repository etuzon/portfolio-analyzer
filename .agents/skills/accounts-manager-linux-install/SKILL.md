---
name: accounts-manager-linux-install
description: Install and verify Accounts Manager on a fresh Linux computer, including its Docker dashboard, new or existing PostgreSQL import source, and desktop tray. Use for interactive or unattended YAML-driven setup and existing PostgreSQL connection recovery.
---

# Accounts Manager Linux installation

Run from a fresh checkout in its permanent location as the target regular user.
The interactive entry point is `python3 scripts/install-linux.py`. Use
`--no-tray` for headless installation. The wizard requires Python 3, OpenSSL,
local Docker Engine 28 or newer with Compose 2.24.4 or newer and permission to use Docker.
Tray installation requires Node.js 22.12 or newer, npm, and a Linux desktop
with a notification area. GNOME uses AppIndicator support.

The dashboard listens on `https://localhost:6443` and stores its own app data
in the checkout's `data/` directory using SQLite. Choose whether to provision
an empty, private PostgreSQL import service with a persistent named volume
or connect to a pre-existing PostgreSQL instance. Use a read-only source
login. Existing Docker sources require a shared Docker network and a source
hostname visible on that network. The wizard connects as the source reader to
verify credentials and reachability. It does not load source data. Existing
source credentials and app data remain outside the repository index.

## Unattended YAML

Run `python3 scripts/install-linux.py --config /path/to/setup.yaml`. Install
PyYAML for that interpreter first. Copy the [setup YAML template](../../../scripts/linux-install/setup.example.yaml).
This is a silent installation, with status output and a nonzero exit on failure.

```yaml
postgres:
  mode: bundled
tray:
  enabled: false
```

For `postgres.mode: existing`, supply `host`, `database`, `username` and
`password_file`. The password file contains one nonempty line and must be
private (0600 or 0400). Relative paths are resolved against the YAML file.
Optional keys are `port` (5432), `ssl` (true), and `network` (none). Use
`network` only for an existing Docker network. Keep actual credentials out
of YAML, process arguments, chat, logs and Git.

With `tray.enabled: true` (also the default), use `tray.sandbox_helper` for
an absolute path to an existing trusted root-owned setuid helper. Alternatively,
`tray.install_sandbox_helper: true` authorizes installing the packaged Electron
helper through `sudo -n`, which must already be available without prompting.
Restricted Linux systems require a working sandbox. Preserve it during
troubleshooting.

## Verification and recovery

- Confirm HTTPS health using the generated `certs/server.crt` trust anchor.
  The fresh dashboard requires changing the initial administrator password
  during first sign-in. The tray separately pins the certificate.
- Confirm bundled Docker database health and lack of a published PostgreSQL
  port, or confirm existing-source connection success. For actual imports use
  the application's authorized REST workflow. A healthy empty import database
  needs compatible source tables and data before imports can succeed.
- Verify the generated XDG autostart and actual tray visibility on a real
  Linux desktop. Headless registration alone cannot establish visibility.
- Rerun setup to resume without replacing saved data, credentials or TLS
  identity. For an existing source use `--reconfigure-source` to replace
  connection settings or credentials. Keep wizard state under
  `.runtime/linux-install/`. Releases still use the repository deployment
  helper, which includes the saved wizard Compose mode.
- See the [installation instructions](../../../README.md#install-on-a-new-linux-computer)
  for complete examples and service administration.
