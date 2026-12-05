#!/usr/bin/env bash
# ./run.sh script.py [args]
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
export ROCM_PATH="${ROCM_PATH:-/opt/rocm}"
export LD_LIBRARY_PATH="$ROCM_PATH/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PYTHONPATH="$PWD/third_party/warp:$PWD/third_party/mujoco_warp"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MJW_BLOCKDIM_BATCHED_CHOLESKY=32 MUJOCO_GL="${MUJOCO_GL:-egl}"
exec .venv/bin/python "$@"
