#!/usr/bin/env bash
# Everything is fetched, patched, installed and built inside this folder.
# Needs: Linux, an AMD GPU with ROCm/HIP, git, uv, a C++ compiler. Safe to run again.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
export ROCM_PATH="${ROCM_PATH:-/opt/rocm}"
export LD_LIBRARY_PATH="$ROCM_PATH/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
panda_commit=79a68d43c43bf2a2b281495be4c0fe7759506db2

# 1. the AMD forks of Warp and MuJoCo Warp (git submodules) and our changes to them
git submodule update --init third_party/warp third_party/mujoco_warp
for name in warp mujoco_warp; do
    if git -C third_party/$name apply --reverse --check "$PWD/patches/$name.patch" 2>/dev/null; then
        echo "$name: patch already applied"
    else
        git -C third_party/$name apply "$PWD/patches/$name.patch"
        echo "$name: patch applied"
    fi
done

# 2. the Franka Panda model (only that folder of MuJoCo Menagerie)
if [[ ! -d third_party/mujoco_menagerie ]]; then
    git clone --filter=blob:none --no-checkout --sparse https://github.com/google-deepmind/mujoco_menagerie.git third_party/mujoco_menagerie
    git -C third_party/mujoco_menagerie sparse-checkout set franka_emika_panda
    git -C third_party/mujoco_menagerie checkout --detach "$panda_commit"
fi

# 3. Python environment (PyTorch: CPU build; it only runs the small PPO networks)
[[ -x .venv/bin/python ]] || uv venv --python 3.12 .venv
grep -v '^torch==' requirements.lock | uv pip install --python .venv/bin/python -r -
uv pip install --python .venv/bin/python "$(grep '^torch==' requirements.lock)" \
    --index-url https://download.pytorch.org/whl/cpu

# 4. build Warp for the GPU (HIP_ARCH: see `rocminfo`; developed on gfx1201, RX 9070 XT)
if [[ ! -f third_party/warp/warp/bin/warp.so || "${REBUILD:-0}" == 1 ]]; then
    mkdir -p .cache
    .venv/bin/python third_party/warp/build_lib.py --rocm-path="$ROCM_PATH" \
        --hip-arch="${HIP_ARCH:-gfx1201}" --no-standalone --no-use-libmathdx 2>&1 | tee .cache/warp-build.log
fi
echo 'Ready: ./run.sh scripted.py'
