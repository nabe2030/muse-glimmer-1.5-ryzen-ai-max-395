#!/bin/bash
# vLLM 0.35.0 (ROCm image v0.35.0-rocm101) with unquantized BF16 weights.
#   ./vllm.sh speed on|off     with / without the DFlash-2 drafter (one server for c = 1, 4 and 8)
#   ./vllm.sh jamcqa           no drafter, longer context
set -eu
MODELS=${MODELS:-/path/to/models}   # muse-glimmer-1.5-30b-bf16/ and muse-glimmer-1.5-30b-bf16-assistant/
PORT=${PORT:-8080}
IMAGE=vllm/vllm-openai-rocm@sha256:6735b43d690efc66934ccd55485913b68350de626b832b07cd27f53763256ea7
LEN=4096; DRAFT=${2:-off}
case ${1:-} in speed) ;; jamcqa) LEN=16384; DRAFT=off;; *) echo "usage: $0 speed on|off | jamcqa" >&2; exit 2;; esac
A=(/models/muse-glimmer-1.5-30b-bf16 --served-model-name glimmer15 --max-model-len $LEN --max-num-seqs 8
   --gpu-memory-utilization 0.90 --no-enable-prefix-caching --limit-mm-per-prompt '{"image":0,"video":0}'
   --reasoning-parser muse --host 127.0.0.1 --port "$PORT")
[ "$DRAFT" = on ] && A+=(--speculative-config '{"method":"dflash","model":"/models/muse-glimmer-1.5-30b-bf16-assistant","num_speculative_tokens":15}')
exec docker run --rm --network host --device /dev/kfd --device /dev/dri --group-add video --group-add render \
  --shm-size 4g -v "$MODELS":/models:ro -e HF_HUB_OFFLINE=1 "$IMAGE" "${A[@]}"
# --group-add: the original run used the numeric group ids of the host. If the names do not resolve in the image, do the same.
