#!/bin/bash
# 経験ライブラリの動画（public/assets/jaxon-cases.mp4）を作り直す。
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  uv venv -p 3.9 .venv
  VIRTUAL_ENV=.venv uv pip install --only-binary tinyfk -r requirements.txt
  # 論文投稿時の版。依存は requirements.txt で固定しているので入れない。
  VIRTUAL_ENV=.venv uv pip install --no-deps "selcol==0.0.4.1" \
    "git+https://github.com/HiroIshida/scikit-motionplan@c103000cde5d9a98ddf4721aa218a41355f52d0b" \
    "git+https://github.com/HiroIshida/rpbench@64bba037dd07a72dedcf54bd640bf881e514b57a"
fi
export OMP_NUM_THREADS=1
.venv/bin/python solve.py
.venv/bin/python render.py
