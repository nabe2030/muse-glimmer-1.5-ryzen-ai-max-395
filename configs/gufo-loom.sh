#!/bin/bash
# Gufo 0.42.0 with the community Loom package rubixhacker/muse-glimmer-1.5-30b-loom (revision in models.csv).
#   ./gufo-loom.sh longctx         min_p 0.05, the row in the README. The drafter is requested but stays inactive:
#                                  Gufo 0.42.0 samples requests with min_p > 0 on the host, without drafting.
#   ./gufo-loom.sh longctx-minp0   the client sends min_p 0 instead, and the drafter works
# The package holds programs only; it refers to the official GGUF files (see its model.json).
set -eu
MODELS=${MODELS:-/path/to/models}   # contains the package directory and the GGUF files it refers to
PORT=${PORT:-8080}
IMAGE=ghcr.io/gufo-org/toolboxes/gufo-runtime@sha256:da68a18fa6e9253d8ca1f1543c1a64fbcb3163004b234aff6e08d902399368cc
A=(--context 262144 --sessions 1 --cache-ram-bytes off --speculative dflash2)   # 262,144 is the limit of the package
case ${1:-} in longctx) A+=(--min-p 0.05);; longctx-minp0) ;; *) echo "usage: $0 longctx|longctx-minp0" >&2; exit 2;; esac
exec docker run --rm --network host --device /dev/kfd --device /dev/dri --group-add video --group-add render \
  --security-opt seccomp=unconfined -v "$MODELS":/models:ro "$IMAGE" \
  gufo serve llm --model /models/muse-glimmer-1.5-30b-loom "${A[@]}" --host 127.0.0.1 --port "$PORT"
# The original run used a Kubernetes pod with the same image and arguments; this docker form has not been run as is.
