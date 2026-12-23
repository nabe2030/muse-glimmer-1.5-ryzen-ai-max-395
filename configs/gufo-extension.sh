#!/bin/bash
# Gufo 0.44.0 with franzmoca/muse-glimmer-gufo-extension 0.2.0: build and server settings behind GUFO.md.
#   ./gufo-extension.sh build          Gufo 6162ae2 + extension 0.2.0 (8c06dd0): everything except GembaBench
#   ./gufo-extension.sh build-pr18     the same plus PR #18 (8a0ba3e): GembaBench
#   ./gufo-extension.sh MEASUREMENT    (see the case list below)
# The extension's flake.nix pins the Gufo commit, so checking out the extension commit selects both.
set -eu
MODELS=${MODELS:-/path/to/models}   # contains muse-glimmer-1.5-30b-int4/ and muse-glimmer-1.5-30b-int4-assistant/, see models.csv
WORK=${WORK:-/path/to/work}         # sources and the Nix store of the build
PORT=${PORT:-8080}
NIX=nixos/nix@sha256:c6d705b3a31501522d4492c4c136d785618a593ea0f30a6be1cbf3e5d8e0fc90

build() {  # build COMMIT NAME
  mkdir -p "$WORK/nix"
  [ -d "$WORK/ext-$2" ] || git clone https://github.com/franzmoca/muse-glimmer-gufo-extension "$WORK/ext-$2"
  git -C "$WORK/ext-$2" fetch origin "$1"; git -C "$WORK/ext-$2" checkout --detach "$1"
  # keep the Nix store outside the container, so that the result can be run later
  [ -d "$WORK/nix/store" ] || docker run --rm -v "$WORK/nix":/out "$NIX" sh -c 'cp -a /nix/. /out/'
  # without the binary cache, Nix compiles ROCm and LLVM from source
  docker run --rm -v "$WORK/nix":/nix -v "$WORK/ext-$2":/ext:ro "$NIX" sh -c '
    git config --global --add safe.directory "*"
    nix --extra-experimental-features "nix-command flakes" \
      --option extra-substituters https://gufo.cachix.org \
      --option extra-trusted-public-keys gufo.cachix.org-1:rfZe3n4lHINgyoACKzs5EthIZmBNvEyCCtufUpth0PE= \
      build -L --no-write-lock-file --out-link /nix/result-'"$2"' "git+file:///ext"'
}

serve() {  # serve BUILD [gufo serve llm arguments]
  local b=$1; shift
  exec docker run --rm --network host --device /dev/kfd --device /dev/dri --group-add video --group-add render \
    --security-opt seccomp=unconfined -e HOME=/tmp -e TZ=UTC -v "$WORK/nix":/nix:ro -v "$MODELS":/models:ro python:3.12-slim \
    "/nix/result-$b/bin/gufo" serve llm --model /models/muse-glimmer-1.5-30b-int4 --served-model-name glimmer15 \
    "$@" --min-p 0.05 --host 127.0.0.1 --port "$PORT"
}

DRAFT=(--speculative dflash2 --dflash-model /models/muse-glimmer-1.5-30b-int4-assistant)
AGENT=(--context 557056 --sessions 4 --cache-ram-bytes 8589934592 --reasoning-budget 8192)
case ${1:-} in
build)             build 8c06dd01e9e1ddb32d46a93226816c7f84cbfc2d 0.2.0;;
build-pr18)        build 8a0ba3efa18b9b6bdcbbf5839ec95058503c1bad pr18;;
speed)             C=${2:?concurrency}; serve 0.2.0 --context 4096 --sessions "$C" --cache-ram-bytes off "${DRAFT[@]}";;
speed-nodraft)     C=${2:?concurrency}; serve 0.2.0 --context 4096 --sessions "$C" --cache-ram-bytes off;;
longctx)           serve 0.2.0 --context 557056 --sessions 1 --cache-ram-bytes off "${DRAFT[@]}";;    # 32K to 512K
longctx-nodraft)   serve 0.2.0 --context 557056 --sessions 1 --cache-ram-bytes off;;                  # 32K to 254K
longctx-1m)        serve 0.2.0 --context 1048576 --sessions 1 --cache-ram-bytes off "${DRAFT[@]}";;
concurrent)        serve 0.2.0 --context 557056 --sessions 4 --cache-ram-bytes off "${DRAFT[@]}";;    # short questions during a long read
opencode)          serve 0.2.0 "${AGENT[@]}" "${DRAFT[@]}";;
gembabench)        serve pr18 "${AGENT[@]}" "${DRAFT[@]}";;
*) echo "usage: $0 build|build-pr18|speed C|speed-nodraft C|longctx|longctx-nodraft|longctx-1m|concurrent|opencode|gembabench" >&2; exit 2;;
esac
# The original runs used a Kubernetes pod with the same image and arguments; this docker form has not been run as is.
