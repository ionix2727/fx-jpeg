# FX JPEG — Windows installer

## One-step installer

Download `FX-JPEG-<version>-Windows-x64-Setup.exe` from
[GitHub Releases](https://github.com/ionix2727/fx-jpeg/releases) and double-click it.
Windows asks for administrator permission once; there is nothing else to choose.
It installs to `C:\Program Files\FX JPEG\`, creates Start Menu and Desktop
shortcuts, replaces an earlier installation and registers an uninstaller.

The installer is not code-signed, so SmartScreen may say *Windows protected your PC*:
choose **More info → Run anyway**.

Nothing else has to be installed: Python, Qt and the compression engines are inside
the package. After copying the files the installer runs every compression level once
and reports if one fails.

### Portable archive

`FX-JPEG-Windows-x64.zip` holds the same application. Extract it and run `FX JPEG.exe`,
or run `setup.bat` to install it.

### Updating from inside the app

**Help → Check for updates** downloads the installer, verifies it against the
release's `SHA256SUMS` and opens it; it closes the running app before replacing it.

### Uninstalling

Settings → Apps → **FX JPEG** → Uninstall. The uninstaller removes the application
folder, both shortcuts and the Add/Remove Programs entry.

### Notes

- Requires Windows 10 or newer, x64.
- Everything runs locally: no account, no upload, no telemetry.
