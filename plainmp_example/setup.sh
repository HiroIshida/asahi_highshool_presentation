#!/bin/bash
# sudo を使わずに plainmp をビルドして .venv に入れる（Ubuntu 24.04）。
set -euo pipefail
cd "$(dirname "$0")"
COMMIT=c34acb6   # plainmp 0.3.9

if [ ! -d plainmp ]; then
  git clone https://github.com/HiroIshida/plainmp.git
  git -C plainmp checkout -q "$COMMIT"
  git -C plainmp submodule update --init --recursive
fi

# ビルドに必要なライブラリは .deb を取得して .deps/root に展開する（Eigen と g++ はシステムのもの）
if [ ! -d .deps/root ]; then
  mkdir -p .deps/debs .deps/root
  (cd .deps/debs && apt-get download \
    libompl-dev libompl16t64 libode-dev libode8t64 libccd2 libboost1.83-dev \
    libboost-{serialization,filesystem,system,program-options}-dev \
    libboost-{serialization,filesystem,system,program-options}1.83-dev \
    libboost-{serialization,filesystem,system,program-options}1.83.0 libboost-atomic1.83{.0,-dev})
  for f in .deps/debs/*.deb; do dpkg-deb -x "$f" .deps/root; done
fi
ROOT="$PWD/.deps/root/usr"
LIB="$ROOT/lib/x86_64-linux-gnu"
# OMPL の CMake 設定は Boost を /usr/lib で指しているので、展開先に書き換える
sed -i "s#\([ ;\"]\)/usr/lib/x86_64-linux-gnu/libboost_#\1$LIB/libboost_#g" "$ROOT/share/ompl/cmake/omplConfig.cmake"

[ -d .venv ] || uv venv -p 3.12 .venv
export VIRTUAL_ENV="$PWD/.venv"
CMAKE_PREFIX_PATH="$ROOT" CPATH="$ROOT/include" LIBRARY_PATH="$LIB" LD_LIBRARY_PATH="$LIB" \
  LDFLAGS="-Wl,--disable-new-dtags -Wl,-rpath,$LIB" \
  uv pip install -c requirements.lock.txt ./plainmp "imageio==2.37.2" "imageio-ffmpeg==0.6.0"
