# FX JPEG — macOS installer

Download the disk image from [GitHub Releases](https://github.com/ionix2727/fx-jpeg/releases)
(`FX-JPEG-<version>-macOS-arm64.dmg`). It is built by the `Desktop builds` workflow.

## Disk image (DMG) installation

1. **Open** — Double-click the `.dmg` to mount it.

2. **Drag to Applications** — Drag **FX JPEG.app** onto the **Applications** folder in
   the window that opens.

3. **First launch** — macOS blocks it because the app is not notarised by Apple:
   - Open **FX JPEG** once and close the warning
   - Go to **System Settings → Privacy & Security** and click **Open Anyway**

   On macOS 13 and 14, right-click (or Control-click) → **Open** also works.

4. **Remove the quarantine flag** (optional, needed only if macOS still refuses):
   - Double-click **Remove quarantine.command** in the disk image, or run:
     ```bash
     xattr -dr com.apple.quarantine "/Applications/FX JPEG.app"
     ```

5. **Launch** — Open FX JPEG from Launchpad or Applications.

## Updating from inside the app

**Help → Check for updates** downloads the disk image, verifies it against the
release's `SHA256SUMS`, mounts it and replaces `/Applications/FX JPEG.app` with
the copy inside. If `/Applications` is not writable for the current user, the
disk image is opened instead and you can drag the app across yourself.

## Notes

- The build targets **Apple Silicon (arm64)**, macOS 13 or newer
  (the bundled Qt 6.10 framework is built with a 13.0 deployment target).
- The app is ad-hoc signed, not notarised by Apple, which is why the first launch
  needs the **Open Anyway** step.
- Nothing else has to be installed: Python, Qt and the compression engines are inside
  the app. A disk image has no install step, so the app checks itself at every launch
  and says so if something does not work.
- Everything runs locally: no account, no upload, no telemetry.
- To remove it, drag **FX JPEG.app** to the Trash.
