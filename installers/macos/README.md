# FX JPEG — macOS Installer (1.1.0)

## Disk Image (DMG) Installation

1. **Download** — The `.dmg` file is a disk image. Double-click it to mount.

2. **Drag to Applications** — A window will open with an FX JPEG.app icon and an Applications folder icon.
   Drag **FX JPEG.app** onto the **Applications** folder copy to install it.

3. **First Launch** — macOS may show a warning that the app is from an unidentified developer:
   - Right-click (or Control-click) on **FX JPEG** in Applications
   - Select **Open** from the context menu
   - Click **Open** in the confirmation dialog

   Alternatively, go to **System Settings → Privacy & Security** and click **Open Anyway** next to the FX JPEG entry.

4. **Remove Quarantine Flag** (optional, for automatic launching):
   - Open **Terminal**
   - Run: `xattr -dr com.apple.quarantine /Applications/FX\ JPEG.app`
   - You may need to enter your administrator password

5. **Launch FX JPEG** — Find FX JPEG in Launchpad or Applications and click to open.

## Post-Installation

- The first time you launch FX JPEG, you may be asked to grant access to images/folders.
- No account, login, or telemetry is required — everything runs locally on your Mac.
- To remove the app, simply drag FX JPEG.app to the Trash.

## Notes

- This disk image is built for **Apple Silicon (arm64)** macOS 10.15+.
- The app is signed locally. If notarization warnings appear, right-click → Open bypasses them.
- No internet connection is required after the initial download.
- For a cleaner experience, see the included `Remove quarantine.command` script inside the disk image if you need to clear the quarantine flag via Terminal.