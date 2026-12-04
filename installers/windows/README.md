# FX JPEG — Windows Installer (1.1.0)

## Option 1: Inno Setup .exe Installer — Recommended

> **Note:** The `.exe` installer is built using Inno Setup from the `.iss` script.
> To build it yourself, run from the **project root**:
> ```cmd
> iscc.exe installers\windows\fx-jpeg.iss
> ```
> This will produce `FX-JPEG-1.1.0-Windows-x64-Setup.exe` in the `dist/` folder.
>
> **Prerequisites:**
> 1. Build the Windows app first: `python scripts/build.py`
> 2. Install Inno Setup from https://jrsoftware.org/isdl.php

1. **Download** — Run `FX-JPEG-1.1.0-Windows-x64-Setup.exe`.

2. **Setup Wizard**:
   - Click **Next** on the welcome screen.
   - Choose the installation folder or accept the default (`{app}` = `C:\Program Files\FX JPEG`).
   - Choose whether to create a **Desktop shortcut** (unchecked by default).
   - Click **Install**.

3. **Finish** — Click **Finish** to complete the installation.

4. **Launch FX JPEG**:
   - Launch from the **Start menu** → **FX JPEG** folder, or
   - Double-click the **FX JPEG.exe** desktop shortcut (if selected).

## Option 2: Manual / Portable Installation

> Use this if you don't want a traditional installer.

1. **Extract** — If you have the PyInstaller `dist/FX JPEG/` directory:
   ```cmd
   xcopy /E /Y dist\FX JPEG\ C:\FXJPEG
   ```

2. **Run the application**:
   - Double-click `C:\FXJPEG\FX JPEG.exe`, or
   - Create a shortcut pointing to `C:\FXJPEG\FX JPEG.exe`.

3. **First launch** — Windows SmartScreen may warn that the app is from an unidentified developer;
   click **More info** → **Run anyway**.

## Running the Application

- FX JPEG runs on **Windows x64** (64-bit Intel/AMD processors).
- All processing happens locally — no account, no upload, no telemetry.
- The app compares JPEG variants, decodes each one, and keeps the smallest result
  that still matches the original pixels visually.
- On first launch, you may be asked to allow access to images/folders through Windows Privacy settings.

## Removal

- Use **Add or remove programs** → uninstall **FX JPEG**, or
- Delete the installation folder (e.g., `C:\Program Files\FX JPEG\`) if you installed manually.

## Notes

- The Inno Setup script (`fx-jpeg.iss`) is in the `installers/windows/` folder.
- It configures: `AppName=FX JPEG`, `AppVersion=1.1.0`,
  `AppUpdatesURL=https://github.com/ionix2727/fx-jpeg/releases` (for the updater),
  `DefaultDirName={app}`, `ArchitecturesAllowed=x64compatible`.
- No .NET Framework or Visual C++ redistributable is required — the app is standalone
  from PyInstaller bundling.
- Windows SmartScreen may show a warning on first run; this is normal for locally-signed
  executables and can be dismissed.