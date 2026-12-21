#!/bin/bash
# Client for the speed runs: vLLM's "bench serve" with ShareGPT prompts.  usage: bench-speed.sh CONCURRENCY [PROMPTS] [URL]
# The client was vllm/vllm-openai:gemma4-cu130 with a two-line fix for SSE keep-alive comments
# (fixed upstream in vLLM v0.33.0, PR #51172). None of the servers here needs the fix as far as we know.
set -eu
C=${1:?concurrency}; N=${2:-200}; URL=${3:-http://127.0.0.1:8080}
DATA=${DATA:-/path/to/ShareGPT_V3_unfiltered_cleaned_split.json}
TOKENIZER=${TOKENIZER:-/path/to/tokenizer}   # tokenizer files of meta-models/Muse-Glimmer-1.5-30B
exec vllm bench serve --backend openai-chat --base-url "$URL" --endpoint /v1/chat/completions \
  --model glimmer15 --tokenizer "$TOKENIZER" --dataset-name sharegpt --dataset-path "$DATA" \
  --num-prompts "$N" --num-warmups 1 --seed 0 --max-concurrency "$C" \
  --temperature 1.0 --top-p 0.95 --top-k 64 --extra-body '{"cache_prompt": false, "reasoning_effort": "low"}' \
  --save-result --save-detailed --result-filename "c$C-n$N.json"
