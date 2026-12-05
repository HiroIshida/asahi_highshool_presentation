#!/usr/bin/env bash
# Solve the fridge problem and open the search tree in Chrome.
# Options are passed to the demo, e.g. ./run.sh --cans 2 --seed 1
set -euo pipefail

cd "$(dirname "$(readlink -f "$0")")"

if ! command -v uv >/dev/null; then
  echo "uv is required: https://docs.astral.sh/uv/getting-started/installation/" >&2
  exit 1
fi

out="out/tree.svg"
args=("$@")
for ((i = 0; i < ${#args[@]}; i++)); do
  case "${args[i]}" in
    --out) out="${args[i + 1]:-$out}" ;;
    --out=*) out="${args[i]#--out=}" ;;
    -h | --help) exec uv run planning-demo --help ;;
  esac
done

uv run planning-demo "$@"

if command -v google-chrome >/dev/null; then
  google-chrome --new-window "file://$(readlink -f "$out")" >/dev/null 2>&1 &
else
  echo "Open ${out} in a web browser."
fi
