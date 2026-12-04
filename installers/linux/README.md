# FX JPEG — Linux Installer (1.1.0)

## Option 1: Portable Archive (tar.gz) — Recommended

1. **Extract** — Open a terminal in the directory containing the archive and run:
   ```bash
   tar -xzf FX-JPEG-1.1.0-Linux-x64.tar.gz
   ```
   This creates a `FX JPEG/` directory.

2. **Run the app** — Enter the extracted directory and launch:
   ```bash
   cd "FX JPEG"
   ./FX JPEG
   ```

3. **Or add to PATH** (optional) — To run `fx-jpeg` from anywhere:
   ```bash
   sudo ln -s "$(pwd)/FX JPEG/FX JPEG" /usr/local/bin/fx-jpeg
   ```
   Then simply run `fx-jpeg` from any terminal.

4. **Create a desktop shortcut** (optional) — Create a file `~/.local/share/applications/fx-jpeg.desktop` with:
   ```ini
   [Desktop Entry]
   Name=FX JPEG
   Exec=/usr/local/bin/fx-jpeg
   Terminal=false
   Icon=/opt/fx-jpeg/assets/icon.png
   Type=Application
   Categories=Graphics;Photography;
   ```

## Option 2: Debian (.deb) — Ubuntu/Debian/Mint

> **Note:** This requires `dpkg-deb` to be installed. If you cannot build the .deb,
> use the tar.gz portable archive above instead.

1. **Build the package** — From the `packaging/linux/` directory:
   ```bash
   ./package.sh 1.1.0 "dist/FX JPEG"
   ```
   This produces `FX-JPEG-1.1.0-Linux-x64.deb` in the `dist/` folder.

2. **Install the package**:
   ```bash
   sudo dpkg -i FX-JPEG-1.1.0-Linux-x64.deb
   ```

3. **Launch FX JPEG** — Find it in your application menu, or run `fx-jpeg` from terminal.

4. **Post-install** — The script creates a symlink at `/usr/local/bin/fx-jpeg` and
   installs a `.desktop` file and a 512x512 icon.

## Running the Application

- FX JPEG runs natively on **Linux x64** (Ubuntu 20.04+, Debian 10+, Linux Mint 20+, etc.).
- All processing happens locally — no account, no upload, no telemetry.
- The app compares JPEG variants, decodes each one, and keeps the smallest result
  that still matches the original pixels visually.
- If you experience missing dependencies, install:
  ```bash
  sudo apt-get install libgl1 libegl1 libxkbcommon-x11-0 libdbus-1-3 libfontconfig1
  ```

## Removal

- **Portable**: Delete the `FX JPEG/` directory you extracted.
- ** .deb**: `sudo apt remove fx-jpeg` or `sudo dpkg -r fx-jpeg`.

## Notes

- The tar.gz archive is **self-contained** — no root access required.
- The .deb package installs to `/opt/fx-jpeg/` with a symlink at `/usr/bin/fx-jpeg`.
- This build targets **Linux x64** (64-bit Intel/AMD processors).
- ARM64 (Apple Silicon via Rosetta2) is not officially supported; use the portable tar.gz
  approach and run the binary directly.