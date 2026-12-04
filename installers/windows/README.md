# FX JPEG — Windows Installer (1.1.0)

## One-Step Installer (No Inno Setup Required)

Run `setup.bat` as Administrator — it handles everything in one step:

1. **Checks latest version** from GitHub (https://github.com/ionix2727/fx-jpeg)
2. **Installs Python dependencies** (PySide6, Pillow)
3. **Builds/install** the application
4. **Creates** Start Menu + Desktop shortcuts
5. **Registers** in Add/Remove Programs for easy uninstall

### How to use

1. **Extract** this folder (or clone the repo)
2. **Right-click** `setup.bat` → **Run as administrator**
3. **Wait** for the version check and installation to complete
4. **Launch** — Start Menu → FX JPEG, or Desktop shortcut

### What it does

- Fetches the latest release version from GitHub API
- Installs required Python packages (PySide6, Pillow)
- Copies the application to `C:\Program Files\FX JPEG\`
- Creates shortcuts in Start Menu and on Desktop
- Registers the application for easy uninstall

### Uninstall
- Settings → Apps → FX JPEG → Uninstall, or
- Run: `rmdir /s /q "C:\Program Files\FX JPEG"`

---

## Manual / Portable Installation

If you don't want an installer at all:

1. **Build** the app: `python scripts\build.py`
2. **Copy** `dist\FX JPEG\` to any folder (e.g., `C:\FXJPEG\`)
3. **Run** `C:\FXJPEG\FX JPEG.exe`
4. **First launch** — Windows SmartScreen may warn; click **More info** → **Run anyway**

## Running the Application

- FX JPEG runs on **Windows x64** (64-bit Intel/AMD processors) and ARM64.
- All processing happens locally — no account, no upload, no telemetry.
- The app compares JPEG variants, decodes each one, and keeps the smallest result
  that still matches the original pixels visually.

## Notes

- No .NET Framework or Visual C++ redistributable is required — the app is standalone
  from PyInstaller bundling.
- Windows SmartScreen may show a warning on first run; this is normal for locally-signed
  executables and can be dismissed.
- The script fetches the latest version from GitHub automatically, so you always get
  the most recent release.