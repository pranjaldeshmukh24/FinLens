#!/bin/bash
set -eu
cd "$(dirname "$0")"
export FINLENS_WRITER=""
export FINLENS_JUDGE=Qwen/Qwen2.5-0.5B-Instruct
exec /bin/bash "Start FinLens.command"
