# FX JPEG — Windows installer

## One-step installer

Download `FX-JPEG-Windows-x64.zip` from
[GitHub Releases](https://github.com/ionix2727/fx-jpeg/releases), extract it, and run
`setup.bat` as Administrator. It handles everything in one step:

1. **Copies** the bundled application to `C:\Program Files\FX JPEG\`
2. **Creates** Start Menu and Desktop shortcuts for all users
3. **Registers** it in Add/Remove Programs with a working uninstaller
4. **Mentions** a newer release if one exists on GitHub (it still installs the bundled version)

No Python installation is required: the archive contains the frozen application.

### How to use

1. **Extract** the archive (right-click → Extract All)
2. **Right-click** `setup.bat` → **Run as administrator**
3. **Wait** for the copy and registration to finish
4. **Launch** — Start Menu → FX JPEG, or the Desktop shortcut

### Updating from inside the app

**Help → Check for updates** downloads the archive, verifies it against the
release's `SHA256SUMS`, extracts it and starts `setup.bat` with `/silent`. That
mode skips the questions, waits for FX JPEG to close (the executable is locked
while it runs) and then replaces the installation. Windows asks for
administrator permission once, through the usual UAC prompt.

### Uninstalling

Settings → Apps → **FX JPEG** → Uninstall. The uninstaller removes the application
folder, both shortcuts and the Add/Remove Programs entry.

### Notes

- Requires Windows 10 or newer, x64.
- `setup.bat /silent` is the mode the in-app updater uses; running it by hand
  without arguments keeps the prompts.
- Everything runs locally: no account, no upload, no telemetry.
