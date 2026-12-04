# FX JPEG — Windows Installer (1.1.0)

## One-Step Installer (No Inno Setup Required)

Run `setup.bat` as Administrator — it handles everything in one step:

1. **Build** (if needed) — compiles the app with PyInstaller if `dist/FX JPEG/` doesn't exist
2. **Install** — copies files to `C:\Program Files\FX JPEG\`
3. **Shortcuts** — creates Start Menu and Desktop shortcuts
4. **Registration** — registers in Add/Remove Programs for easy uninstall

### How to use

1. **Extract** this folder (or clone the repo)
2. **Right-click** `setup.bat` → **Run as administrator**
3. **Wait** for "Installation complete!" message
4. **Launch** — Start Menu → FX JPEG, or Desktop shortcut

### Prerequisites
- Python 3.13+ with PyInstaller (`pip install pyinstaller`)
- Administrator privileges (for Program Files installation)

### Uninstall
- Settings → Apps → FX JPEG → Uninstall, or
- Run: `rmdir /s /q "C:\Program Files\FX JPEG"`

---

## Alternative: Inno Setup .exe Installer

If you have Inno Setup installed, you can build a traditional `.exe` installer:

```cmd
iscc.exe installers\windows\fx-jpeg.iss
```

This produces `FX-JPEG-1.1.0-Windows-x64-Setup.exe` in the `dist/` folder.

**Prerequisites:**
1. Build the Windows app first: `python scripts/build.py`
2. Install Inno Setup from https://jrsoftware.org/isdl.php

---

## Manual / Portable Installation

If you don't want an installer at all:

1. **Build** the app: `python scripts\build.py`
2. **Copy** `dist\FX JPEG\` to any folder (e.g., `C:\FXJPEG\`)
3. **Run** `C:\FXJPEG\FX JPEG.exe`
4. **First launch** — Windows SmartScreen may warn; click **More info** → **Run anyway**

## Running the Application

- FX JPEG runs on **Windows x64** (64-bit Intel/AMD processors).
- All processing happens locally — no account, no upload, no telemetry.
- The app compares JPEG variants, decodes each one, and keeps the smallest result
  that still matches the original pixels visually.

## Notes

- No .NET Framework or Visual C++ redistributable is required — the app is standalone
  from PyInstaller bundling.
- Windows SmartScreen may show a warning on first run; this is normal for locally-signed
  executables and can be dismissed.
- The `fx-jpeg.iss` Inno Setup script is still available in this folder for building
  a traditional installer if preferred.