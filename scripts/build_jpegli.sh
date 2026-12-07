#!/usr/bin/env bash
# Build static cjpegli and ssimulacra2 from a pinned jpegli commit into bin/.
# jpegli publishes no releases, so the commit is the version. Extra CMake
# arguments are passed through (e.g. -T ClangCL on Windows).
set -euo pipefail
cd "$(dirname "$0")/.."
commit=c7d342c25d3587ac0110c915989ad94f414b6c8d

git init -q vendor/jpegli
git -C vendor/jpegli fetch -q --depth 1 https://github.com/google/jpegli "$commit"
git -C vendor/jpegli checkout -q FETCH_HEAD
git -C vendor/jpegli submodule update -q --init --depth 1 third_party/highway third_party/skcms \
  third_party/libjpeg-turbo third_party/lcms third_party/libpng third_party/zlib third_party/sjpeg

# No PNG/JPEG/GIF/EXR support: both tools read only PPM/PGM. They run on macOS 13+,
# and on Windows the C++ runtime is linked in, so nothing has to be installed first.
cmake -S vendor/jpegli -B vendor/jpegli-build -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF \
  -DBUILD_TESTING=OFF -DJPEGLI_ENABLE_DEVTOOLS=ON -DJPEGLI_ENABLE_BENCHMARK=OFF \
  -DJPEGLI_ENABLE_JPEGLI_LIBJPEG=OFF -DJPEGLI_ENABLE_SJPEG=OFF -DJPEGLI_ENABLE_OPENEXR=OFF \
  -DJPEGLI_ENABLE_MANPAGES=OFF -DJPEGLI_ENABLE_DOXYGEN=OFF -DJPEGLI_ENABLE_JNI=OFF \
  -DJPEGLI_BUNDLE_LIBPNG=OFF -DCMAKE_DISABLE_FIND_PACKAGE_PNG=ON -DCMAKE_DISABLE_FIND_PACKAGE_JPEG=ON \
  -DCMAKE_DISABLE_FIND_PACKAGE_GIF=ON -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DCMAKE_OSX_DEPLOYMENT_TARGET=13.0 \
  -DCMAKE_POLICY_DEFAULT_CMP0091=NEW -DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded "$@"
cmake --build vendor/jpegli-build --config Release --target cjpegli ssimulacra2 --parallel 3

out=vendor/jpegli-build/tools
suffix=
if [[ -f "$out/Release/cjpegli.exe" ]]; then out="$out/Release"; suffix=.exe; fi
mkdir -p bin
cp "$out/cjpegli$suffix" "$out/ssimulacra2$suffix" bin/
