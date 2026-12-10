#!/bin/bash
# 「様々な問題設定で検証」の動画（public/assets/domains.mp4）を作り直す。
#   ./run.sh        … traj/ に保存した軌道から描くだけ
#   ./run.sh solve  … 問題を解き直して traj/ も作り直す（20分ほど）
set -e
cd "$(dirname "$0")"
OLD=../jaxon_demo/.venv/bin/python   # Python 3.9：質点・JAXON と、PR2 の問題の形
NEW=.venv/bin/python                 # Python 3.12：PR2・Fetch（plainmp）

clone() {   # clone URL commit directory
  [ -d "$3" ] || { git clone -q "$1" "$3"; git -C "$3" checkout -q "$2"; git -C "$3" submodule update -q --init; }
}

if [ ! -x $OLD ]; then
  (cd ../jaxon_demo && uv venv -p 3.9 .venv \
    && VIRTUAL_ENV=.venv uv pip install --only-binary tinyfk -r requirements.txt \
    && VIRTUAL_ENV=.venv uv pip install --no-deps "selcol==0.0.4.1" \
      "git+https://github.com/HiroIshida/scikit-motionplan@c103000cde5d9a98ddf4721aa218a41355f52d0b" \
      "git+https://github.com/HiroIshida/rpbench@64bba037dd07a72dedcf54bd640bf881e514b57a")
fi
if ! $OLD -c "import disbmp" 2>/dev/null; then   # 質点の RRT（Eigen3 が必要）
  clone https://github.com/HiroIshida/diplan-cpp a652f8c2c960a01afc7fed8ca142b04b45ad218e deps/diplan
  export VIRTUAL_ENV=$PWD/../jaxon_demo/.venv
  uv pip install -q scikit-build cmake ninja "setuptools<70" wheel "numpy<1.24"
  PATH=$VIRTUAL_ENV/bin:$PATH CMAKE_POLICY_VERSION_MINIMUM=3.5 \
    uv pip install -q --no-deps --no-build-isolation ./deps/diplan
fi
if [ ! -x $NEW ]; then
  uv venv -p 3.12 .venv
  export VIRTUAL_ENV=$PWD/.venv
  uv pip install -q -r requirements.txt
  clone https://github.com/HiroIshida/conway_tower 2a2318e2052b9f2daff95bb789ac76c6b4815d78 deps/conway_tower
  grep -q cmake_minimum_required deps/conway_tower/CMakeLists.txt \
    || sed -i '1i cmake_minimum_required(VERSION 3.15)' deps/conway_tower/CMakeLists.txt
  PATH=$VIRTUAL_ENV/bin:$PATH CMAKE_POLICY_VERSION_MINIMUM=3.5 \
    uv pip install -q --no-build-isolation ./deps/conway_tower
  uv pip install -q --no-deps "git+https://github.com/HiroIshida/rpbench@4141496b323be797be072933971160b3a98f90d3"
fi

mkdir -p out
export OMP_NUM_THREADS=1
if [ "$1" = solve ]; then
  $OLD export.py
  $NEW solve_arms.py
fi
$OLD render_jaxon.py
$NEW render_arms.py pr2
$NEW render_arms.py fetch
$NEW compose.py
