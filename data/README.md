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

## Follow-up on Gufo (GUFO.md)

| File | Used in | Contents |
|---|---|---|
| `gembabench_runs.csv` | GUFO.md Fig. 1, Section 2 | Score and time of every run: 4 setups, 6 tasks, 3 runs each |
| `gembabench_tokens.csv` | GUFO.md Fig. 2, Section 2 | Generated and reasoning tokens, steps and time split per run, for Glimmer 1.5 and Qwen4 on Gufo |
| `gembabench_server_totals.csv` | GUFO.md Sections 2 and 5 | Prefill and generation speed and cache use from the server logs |
| `gufo_speed.csv` | GUFO.md Fig. 3, Section 3 | Speed at concurrency 1, 4 and 8. The llama.cpp rows are in `speed.csv` |
| `gufo_long_context.csv` | GUFO.md Fig. 4, Fig. 5, Section 5 | Long-context runs up to 1M tokens. The llama.cpp rows are in `long_context.csv` |
| `gufo_concurrent_requests.csv` | GUFO.md Section 4 | Short requests sent alone, and while a 128K or 254K request was being read or answered |

Notes:

- `gembabench_runs.csv`: the tables in GUFO.md use the median of the three runs for each task. T3 has a second score for the plan revision (T3b), and its time covers both parts. Runs stopped by the watchdog count as runs. The Qwen4 and Flash-Next rows come from the December 12 article.
- `gembabench_tokens.csv`: prefill is the time from the start of a step to its first token, generation is from the first token to the end of the stream, and other is the rest, mostly tool execution. One failed step of Glimmer 1.5 (T3, run 3) adds 492 s of generation time, but its tokens were not recorded.
- `gembabench_server_totals.csv`: these totals include a few short check requests made before the runs, so they differ slightly from `gembabench_tokens.csv`. The two engines draft different lengths, so their acceptance rates are not directly comparable.
- `gufo_speed.csv`: TTFT comes from the server log. Gufo sends an empty first event at once, which the benchmark client counts as the first token, so the client's TTFT and TPOT are left out. No acceptance rate is given at concurrency 8, where the drafter is almost never used.
- `gufo_long_context.csv` and `gufo_concurrent_requests.csv`: every row is a single run. In the second file, the short requests have about 440 or about 7,800 input tokens.

## Faster prefill on Gufo (PREFILL.md)

| File | Used in | Contents |
|---|---|---|
| `prefill_breakdown.csv` | PREFILL.md Fig. 1, Section 2 | Time split of one 2,048-token prefill pass at two depths, before the patches |
| `prefill_kernel_variants.csv` | PREFILL.md Fig. 3, Section 4 | Change in the time of one global attention layer for each kernel variant |
| `prefill_long_context.csv` | PREFILL.md Fig. 5, Section 4 | Read time of every run, before and after the patches |
| `prefill_resume.csv`, `prefill_disk_cache_size.csv` | PREFILL.md Section 5 | Time to first token after a date change or restart; disk use per conversation |
| `prefill_power_modes.csv`, `prefill_power_temperature.csv` | PREFILL.md Fig. 7, Section 6 | The three power modes; GPU temperature per minute while reading 254K in Performance mode |
| `prefill_other_sessions.csv` | PREFILL.md Section 7 | Generation of other sessions while a long input is read |
| `prefill_two_requests.csv` | PREFILL.md Section 7 | Total speed at concurrency 2 |

Notes:

- `prefill_kernel_variants.csv`: measured on one layer and 2,048 rows with synthetic KV, alternating between variants after warm-up. The original kernel takes 178 ms at 128K and 709 ms at 512K. Empty cells were not measured. Fig. 3 shows the middle of a range where a range is given.
- `prefill_other_sessions.csv`: the 128K rows are means of three runs.
- `prefill_power_modes.csv`: power, clock and temperature are read from the GPU driver once a second, leaving out the first 15 s of each read; energy covers the whole read. Power is package power (PPT), not power at the wall. The 254K Balanced value is the one in `prefill_long_context.csv`; it was not measured again.
- `prefill_power_temperature.csv`: means over each minute. Minute 0 includes the start of the load.
- `prefill_two_requests.csv`: 200 ShareGPT prompts, as in `gufo_speed.csv`. The values at concurrency 1, 4 and 8 in that file are from extension 0.2.0.

## Tree speculative decoding on Gufo (TREE.md)

| File | Used in | Contents |
|---|---|---|
| `tree_speed_topics.csv`, `tree_steps.csv` | TREE.md Fig. 3, Section 5 | Generation speed, tokens per step and step time on three topics |
| `tree_speed_concurrency.csv` | TREE.md Fig. 4, Section 5 | Total speed and time to first token at concurrency 1, 2 and 4 |
| `tree_long_context.csv` | TREE.md Section 5 | Prefill and generation speed with 32K, 35K and 133K inputs |
| `tree_verify_cost.csv` | TREE.md Fig. 5, Sections 2 and 6 | Time of the main model by the number of tokens in a pass, at three depths |
| `tree_overhead.csv` | TREE.md Section 4 | Time a tree adds to a chain with the same number of tokens |
| `tree_exactness.csv` | TREE.md Section 4 | Checks that the output does not change |

Notes:

- Chain and tree are the same build, with `--draft-tree=false` and the default. Every value is from one run, with fixed seeds, so both generate the same text.
- `tree_speed_topics.csv` leaves out the time to read the prompts; `tree_speed_concurrency.csv` includes it. Time to first token counts until the first visible text arrives.
- The three topics were measured on a build that also logs each step; the computation is the same.
- `tree_verify_cost.csv` was measured with chains. From 17 tokens on, the pass is shared by two requests.
- `tree_overhead.csv` includes 0.025 ms to move the K/V of the accepted path and 0.012 ms to build the tree.

## Head-to-head with Qwen4 (QWEN4.md)

| File | Used in | Contents |
|---|---|---|
| `qwen4_runs.csv` | QWEN4.md Fig. 1, Section 3 | Score and time of every run: 2 setups, 6 tasks, 3 runs each |
| `qwen4_totals.csv` | QWEN4.md Fig. 2, Sections 3 to 5 | Speed, tokens, steps and model time over 18 runs, for the new and the previous measurements |
| `qwen4_speed_by_prompt.csv` | QWEN4.md Fig. 3, Section 6 | Speed by prompt length during GembaBench |

Notes:

- `qwen4_runs.csv`: T3 has a second score for the plan revision (T3b), and its time covers both parts. `time_to_end_of_work_s` differs from `time_s` only for the two runs the watchdog stopped: it counts until the model finished its work and report. It is read from the logs, not measured again.
- `qwen4_totals.csv`: tokens, steps and times come from the OpenCode records, speeds from the server logs. For Gufo 0.40.0 no server log was available, so its speeds also come from the OpenCode records. The number of failed tool calls is given only for the new measurements.
- `qwen4_speed_by_prompt.csv`: the text differs between the two models, so each row also reflects what was being written. Glimmer 1.5 has only 33 requests of 150K tokens or more.
