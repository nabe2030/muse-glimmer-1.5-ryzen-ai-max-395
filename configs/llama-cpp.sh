#!/bin/bash
# llama.cpp server settings used for the measurements. Edit the two paths, then:
#   ./llama-cpp.sh build-hip | build-vulkan
#   ./llama-cpp.sh MEASUREMENT        (see the case list below)
# The original runs wrapped the same arguments in a Kubernetes pod; only host names and paths were changed here.
set -eu
MODELS=${MODELS:-/path/to/models}          # holds the three GGUF files listed in models.csv
LLAMA=${LLAMA:-/path/to/llama.cpp}         # checkout of 79513e8fbb9d1d668b5d5f085789576aa077b061 (b13499)
PORT=${PORT:-8080}

case ${1:-} in
build-hip)     # hipcc 7.14 (clang 23), ROCm 7.2.2 libraries
  cd "$LLAMA"; CC=hipcc CXX=hipcc cmake -B build -S . -DGGML_HIP=ON -DAMDGPU_TARGETS=gfx1151 -DCMAKE_BUILD_TYPE=Release
  exec cmake --build build -j 16 --target llama-server;;
build-vulkan)  # Mesa 26.0.8 (RADV)
  cd "$LLAMA"; cmake -B build -S . -DGGML_VULKAN=ON -DGGML_NATIVE=ON -DCMAKE_BUILD_TYPE=Release
  exec cmake --build build -j 16 --target llama-server;;
esac

# server SLOTS CONTEXT_PER_SLOT DRAFT_LENGTH(0 = no drafter) [extra arguments]
server() {
  local np=$1 ctx=$2 n=$3; shift 3
  local a=(-m "$MODELS/Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf" --alias glimmer15 -ngl 999 -fa on
           -np "$np" -c $((np * ctx)) --no-kv-unified --jinja --metrics
           --cache-ram 0 --no-cache-idle-slots --no-cache-prompt --cache-reuse 0)
  [ "$n" = 0 ] || a+=(--model-draft "$MODELS/dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf"
                      --spec-type draft-dflash2 --spec-draft-n-max "$n" -ngld 999)
  exec "$LLAMA/build/bin/llama-server" "${a[@]}" "$@" --host 127.0.0.1 --port "$PORT"
}
# The speed, JamC-QA, image (high) and Aider runs, and the 32K point of the long-context run, were started with
# --spec-type draft-dflash. llama.cpp reads the drafter type from the GGUF and switched to draft-dflash2 by itself
# (confirmed in the server logs), so the implementation that ran is the same.

case ${1:-} in
speed)        server "${2:?concurrency}" 4096 "${3:?draft length, 0 = none}";;   # restarted for every point: c = 1, 4, 8; length 0, 4, 15
drafter)      server 1 40960 "${2:?draft length: 4 or 7}";;                      # for the Unsloth drafter, change --model-draft
longctx)      server 1 557056 4;;                                                # KV cache F16 (default)
longctx-q4kv) server 1 557056 4 -ctk q4_1 -ctv q4_1 --cache-type-k-swa f16 --cache-type-v-swa f16;;  # needs PR #35154
jamcqa)       server 8 16384 "${2:?draft length: 0 or 4}";;
images)       server 1 32768 4 --mmproj "$MODELS/mmproj-Muse-Glimmer-1.5-30B-INT4.gguf" --image-max-tokens 4096;;
aider)        server 8 65536 4;;
opencode)     server 2 557056 4 --cache-prompt --cache-idle-slots --cache-ram 8192 --reasoning-budget 8192;;  # prompt cache ON
*) echo "usage: $0 build-hip|build-vulkan|speed C N|drafter N|longctx|longctx-q4kv|jamcqa N|images|aider|opencode" >&2; exit 2;;
esac
