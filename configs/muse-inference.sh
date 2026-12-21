#!/bin/bash
# muse-inference 0.1.0rc7 (ROCm 10.0.0 wheels), run inside a python:3.12-slim container with a venv.
#   ./muse-inference.sh longctx | longctx-n7 | longctx-nodraft | longctx-fp16 | opencode
# Install (in the venv): the rocm-sdk-core, rocm-sdk-libraries and rocm-sdk-device-gfx1151 10.0.0 wheels, then
#   muse_inference-0.1.0rc7+rocm10.0-py3-none-manylinux_2_34_x86_64.whl from the GitHub release v0.1.0rc7
# Notes: this engine rejects thinking_token_budget (HTTP 400) and silently ignores min_p.
set -eu
MODEL=${MODEL:-/path/to/models/muse-glimmer-1.5-30b-executorch/model.ptn}   # native-int4/ files, see models.csv
PORT=${PORT:-8080}
L=(--context 557056 --concurrency 1 --prefix-cache-entries 0)
case ${1:-} in
longctx)         A=("${L[@]}" --native-kv-storage q4_1 --dflash-n-draft 15 --native-dflash-stats);;   # the row in the README
longctx-n7)      A=("${L[@]}" --native-kv-storage q4_1 --dflash-n-draft 7 --native-dflash-stats);;
longctx-nodraft) A=("${L[@]}" --native-kv-storage q4_1 --no-dflash);;
longctx-fp16)    A=("${L[@]}" --native-kv-storage fp16 --dflash-n-draft 15);;
opencode)        A=(--context 557056 --concurrency 2 --native-kv-storage q4_1 --dflash-n-draft 7);;
*) echo "usage: $0 longctx|longctx-n7|longctx-nodraft|longctx-fp16|opencode" >&2; exit 2;;
esac
exec muse-inference serve --model "$MODEL" --native-device gpu --host 127.0.0.1 --port "$PORT" "${A[@]}"
