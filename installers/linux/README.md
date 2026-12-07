# FX JPEG — Linux installer

Download the files for this version from
[GitHub Releases](https://github.com/ionix2727/fx-jpeg/releases): the release carries
`FX-JPEG-<version>-Linux-x64.deb` and `FX-JPEG-<version>-Linux-x64.tar.gz`, both built by the
`Desktop builds` workflow on Ubuntu 22.04. They need glibc 2.35 or newer
(Ubuntu 22.04+, Debian 12+, Linux Mint 21+).

## Option 1: portable archive (tar.gz) — no root required

1. **Extract** the archive in the folder where you want the application:
   ```bash
   tar -xzf FX-JPEG-<version>-Linux-x64.tar.gz
   ```
   This creates a `FX JPEG/` directory.

2. **Run the app**:
   ```bash
   cd "FX JPEG"
   ./"FX JPEG"
   ```

3. **Optional — add to PATH**, so `fx-jpeg` works from any directory (run this from
   inside the extracted `FX JPEG/` folder):
   ```bash
   sudo ln -s "$(pwd)/FX JPEG" /usr/local/bin/fx-jpeg
   ```

4. **Optional — application menu entry**: create
   `~/.local/share/applications/fx-jpeg.desktop`:
   ```ini
   [Desktop Entry]
   Type=Application
   Name=FX JPEG
   Exec=/usr/local/bin/fx-jpeg %F
   Icon=image-x-generic
   Terminal=false
   Categories=Graphics;Photography;
   MimeType=image/jpeg;
   ```

## Option 2: Debian package (.deb) — Ubuntu/Debian/Mint

1. **Install** it with `apt`, which also pulls in the Qt libraries it needs:
   ```bash
   sudo apt install ./FX-JPEG-<version>-Linux-x64.deb
   ```

2. **Launch FX JPEG** from the application menu, or run `fx-jpeg` in a terminal.

3. **Remove** it with:
   ```bash
   sudo apt remove fx-jpeg
   ```

The package installs the application in `/opt/fx-jpeg/`, adds the `/usr/bin/fx-jpeg`
symlink, a menu entry and a 512×512 icon. `apt` installs the system libraries it
needs; after installing, a post-install script runs `FX JPEG --self-test` and warns
if any compression level does not work. Python is inside the package.

## Building it yourself

From the repository root:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
bash scripts/build_jpegli.sh
python scripts/build.py --mozjpeg bin/mozjpegtran
packaging/linux/package.sh <version> "dist/FX JPEG"
```

`package.sh` needs `dpkg-deb` (package `dpkg`) and writes both files into `dist/`.

## Notes

- Everything runs locally: no account, no upload, no telemetry.
- If Qt complains about missing libraries, install:
  ```bash
  sudo apt-get install libgl1 libegl1 libdbus-1-3 libfontconfig1 \
    libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-image0 \
    libxcb-keysyms1 libxcb-randr0 libxcb-render-util0 libxcb-shape0 \
    libxcb-sync1 libxcb-xfixes0 libxcb-xinerama0 libxcb-xkb1
  ```
  These are the libraries the Qt xcb platform plugin links against. Without
  them Qt exits with `Could not load the Qt platform plugin "xcb"`; the `.deb`
  depends on all of them, so `apt install ./FX-JPEG-…deb` handles it.
- The published build targets **Linux x64** (64-bit Intel/AMD). There is no ARM64
  build; on ARM64, build the application, `mozjpegtran` and the jpegli tools yourself with
  the steps above.
