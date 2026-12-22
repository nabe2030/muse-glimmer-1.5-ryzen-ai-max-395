# Data

Summary numbers behind the tables and figures. Raw logs, prompts, model answers and photos are not included.

| File | Used in | Contents |
|---|---|---|
| `reference_values.csv` | Fig. 1, Fig. 2, Section 2 | Values not measured here, with their sources |
| `speed.csv` | Fig. 2, Fig. 4, Section 4 | Speed at concurrency 1, 4 and 8 |
| `speed_draft_length_pilot.csv` | Fig. 5, Section 4 | Pilot with 6 or 24 prompts at draft lengths 2, 4, 8 and 15. Reference only |
| `step_time_by_columns.csv` | Fig. 5 | Time per draft-verify step |
| `drafter_comparison.csv` | Section 4 | Official vs. Unsloth drafter |
| `long_context.csv` | Fig. 6, Section 5 | All long-context runs, including those not in the README table |
| `jamcqa.csv`, `jamcqa_drafter_effect.csv` | Section 6 | Accuracy, and paired comparison with and without the drafter |
| `jamcqa_quantization.csv` | Section 6 | Paired comparison of BF16 (vLLM) and INT4 (llama.cpp HIP) |
| `reasoning_loop_repeat.csv` | Section 6 | One question repeated 16 times with and without the drafter |
| `image_summary.csv`, `image_tasks.csv` | Fig. 7, Section 7 | Response time, output and reasoning length; per-task checks. Photos appear only as ids |
| `aider_summary.csv`, `aider_by_language.csv` | Fig. 8, Section 8 | Pass counts, output-cap hits, time |

Notes:

- `total_tok_s` counts all output tokens, including reasoning, divided by wall time. TTFT is the time to the first token, including reasoning tokens. Each point was measured once.
- Draft acceptance comes from the server's counters. For vLLM the counters are cumulative, so each point is a difference.
- `step_time_by_columns.csv`: step time = TPOT x tokens per step, and tokens per step = 1 + draft length x acceptance rate. Fig. 5 uses the mean TPOT for the 200-prompt runs and the median for the 6-prompt pilot points (9 and 16 columns). Both versions are listed.
- `long_context.csv`: the "256K" runs used about 254,000 tokens, to stay under the 262,144 limit of the Loom package. `prompt_tokens` has the exact counts.
- `jamcqa.csv`: in the run without the drafter, one question timed out after 20 minutes and was asked again (correct). Counting the timeout as wrong gives 1,333 correct, 57.73%.
- `jamcqa_quantization.csv`: confidence intervals use the normal approximation for paired differences. The sign test is exact and two-sided.
