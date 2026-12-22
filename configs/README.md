# Launch settings

Paths, ports and host names are placeholders; engine arguments are the ones used for the measurements.

| Measurement | Server | Client settings |
|---|---|---|
| Speed (Section 4) | `llama-cpp.sh speed C N`, `vllm.sh speed on\|off` | `bench-speed.sh C`, reasoning low. vLLM without drafter at c=1 used 50 prompts, all other points 200 |
| Drafter comparison (Section 4) | `llama-cpp.sh drafter N` | `bench-speed.sh 1 40` |
| Long context (Section 5) | `llama-cpp.sh longctx`, `muse-inference.sh longctx`, `gufo-loom.sh longctx` | one request at a time, reasoning medium, max_tokens 4,096, no prompt cache; three passkeys at 10%, 50% and 90% of the text plus a 400-word essay |
| Prompt-cache reuse (Section 5) | `llama-cpp.sh opencode` | OpenCode 2.4.5, reasoning high, output limit 16,384 |
| JamC-QA (Section 6) | `llama-cpp.sh jamcqa 0\|4`, `vllm.sh jamcqa` | 8 parallel requests, 3-shot, reasoning low, max_tokens 8,192 |
| Images (Section 7) | `llama-cpp.sh images` | one request at a time, reasoning low / medium / high, max_tokens 16,384 |
| Aider Polyglot (Section 8) | `llama-cpp.sh aider` | `aider.model.settings.yml`, 8 threads, 2 tries |

## Sampling

Temperature 1.0, top_p 0.95 and top_k 64 are the values in the model card. min_p was not the same everywhere:

| Engine | min_p |
|---|---|
| llama.cpp | 0.05, its default (sent explicitly in the long-context test) |
| Gufo + Loom | 0.05, sent explicitly (0 in the `longctx-minp0` runs) |
| muse-inference | sent as 0.05, ignored by the engine |
| vLLM | not sent in the speed runs (the vLLM default is 0); 0.05, sent explicitly, for JamC-QA |

## KV cache

llama.cpp used F16 (its default) except in the PR #35154 runs. muse-inference used `q4_1`, with one fp16 run at 128K.

`models.csv` lists every model file with its repository, revision, size and sha256.
