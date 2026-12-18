#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [[ -x "$HOME/Projects/FinLens/.venv/bin/python" ]]; then
    python="$HOME/Projects/FinLens/.venv/bin/python"
elif [[ -x .venv/bin/python ]]; then
    python="$PWD/.venv/bin/python"
else
    python=python3
fi
export FINLENS_WRITER="${FINLENS_WRITER-Qwen/Qwen2.5-0.5B-Instruct}"
exec "$python" -B server.py --merge-local --open
