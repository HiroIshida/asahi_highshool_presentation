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
snapshot=""
args=("$@")
for ((i = 0; i < ${#args[@]}; i++)); do
  case "${args[i]}" in
    --out) out="${args[i + 1]:-$out}" ;;
    --out=*) out="${args[i]#--out=}" ;;
    --snapshot) snapshot=1 ;;
    -h | --help) exec uv run planning-demo --help ;;
  esac
done

uv run planning-demo "$@"

files=("$out")
[[ -n $snapshot ]] && files+=("$(dirname "$out")/steps.png")
if command -v google-chrome >/dev/null; then
  urls=()
  for file in "${files[@]}"; do urls+=("file://$(readlink -f "$file")"); done
  google-chrome --new-window "${urls[@]}" >/dev/null 2>&1 &
else
  echo "Open in a web browser: ${files[*]}"
fi
