# Muse Glimmer 1.5 on Gufo: 37% less time on server-operations tasks with OpenCode

Qwen4-35B-A3B generates tokens 2.6 times faster, yet Muse Glimmer 1.5 finished the work first.

In [our first round of benchmarks](README.md), Meta's Muse Glimmer 1.5 (30B) was strong at code editing but slow on the GMKtec EVO-X2, a mini PC built on the AMD Ryzen AI Max+ 395 (Strix Halo). We measured it again on Gufo, an inference engine dedicated to the Ryzen AI Max+ 395, using a newly released community extension.

The sentence at the top is the result of running GembaBench, a benchmark of server-operations tasks, end to end behind the OpenCode harness. This article looks at why the order flipped and how practical the setup is.

> Japanese version (Qiita): https://qiita.com/nabe2030/items/d5e5740a16458ebab6b6

> Follow-up (December 26, 2026): both models have become faster since this article, Qwen4 more so, and they are now about even. See [QWEN4.md](QWEN4.md). The numbers below are the original ones.

> Follow-up (December 24, 2026): we cut the 512K read by a further 10% and made long conversations survive restarts and date changes. See [PREFILL.md](PREFILL.md).

## TL;DR

- **Use Glimmer 1.5 for code editing and server work; use Qwen4 to read hundreds of thousands of tokens in one go.** Qwen4 reads a 512K input and answers in about 4 minutes. Glimmer 1.5 needs about 32 minutes just to read it.
- **GembaBench took 2 h 04 min**, 37% less than on llama.cpp (3 h 17 min) and less than Qwen4-35B-A3B on Gufo (2 h 39 min). Scores were about the same.
- **The reason is how much each model reasons.** Qwen4 generates 2.6x faster but wrote 3.5x as many tokens, and 6.4x as many reasoning tokens.
- **Generation speed is 31.1 tok/s for a single user and 67.3 tok/s in total at 4 concurrent requests**, 1.35x and 1.7x the fastest llama.cpp configuration.
- **Reading 512K tokens dropped from about 46 to about 32 minutes.** Answers were also correct at 1M tokens.

## 1. Test environment

| Item | Details |
|---|---|
| Hardware | GMKtec EVO-X2 (Ryzen AI Max+ 395, 128 GB memory with 96 GiB assigned to the GPU) |
| Engine | Gufo 0.44.0 + [muse-glimmer-gufo-extension](https://github.com/franzmoca/muse-glimmer-gufo-extension) 0.2.0 |
| Model | Meta's official INT4 weights (safetensors) and the official DFlash-2 drafter |
| Baseline | llama.cpp b13499 with Meta's official INT4 GGUF (Q4_K) |
| Harness | OpenCode 2.4.5 |
| Sampling | temperature 1.0, top_p 0.95, top_k 64, min_p 0.05 |
| Reasoning | high for GembaBench and OpenCode, medium for long context, low for generation speed |

This is not one of the two community options covered in Section 2 of the [README](README.md). It supports a 1M-token context, tool calls and several sessions at once, so it works with OpenCode.

GembaBench was run with [PR #18](https://github.com/franzmoca/muse-glimmer-gufo-extension/pull/18) applied to the extension (see Section 6). The other measurements used 0.2.0 as released.

## 2. GembaBench

[GembaBench](https://github.com/nabe2030/gembabench) is our lab's benchmark that gives an agent six tasks close to real server operations, from investigation to upgrades and containment. Each task is run three times and compared by the median.

### Time

![Fig. 1](figures/gufo_fig1_gembabench.png)

| Task (min:s) | Glimmer 1.5 + Gufo | Glimmer 1.5 + llama.cpp | Qwen4-35B-A3B + Gufo | Flash-Next + Strata |
|---|---:|---:|---:|---:|
| T1 Audit | 17:44 | 32:26 | 17:22 | 25:23 |
| T2 Forensics | 23:27 | 37:11 | 33:58 | 25:13 |
| T3 Upgrade plan | 27:12 | 38:41 | 43:37 | 47:23 |
| T4 Upgrade | 27:24 | 39:38 | 38:16 | 36:37 |
| T5 Containment | 21:53 | 39:35 | 17:22 | 43:18 |
| T6 Search fix | 5:51 | 9:56 | 8:41 | 12:36 |
| **Total (h:min:s)** | **2:03:31** | **3:17:27** | **2:39:16** | **3:10:30** |

Compared with llama.cpp, all six tasks got faster. The number of steps and the amount of generated text were nearly the same, so most of the gain comes from engine speed. In the server logs, prefill was 1.56x faster (308 → 479 tok/s) and generation 1.45x faster (23.3 → 33.9 tok/s).

Compared with Qwen4, the total was 22% shorter, but not every task was: Qwen4 was faster on T5, and T1 was about even. The Qwen4 and Flash-Next results come from [our December 12 article (Japanese)](https://qiita.com/nabe2030/items/52106ecb5ee2aaef9c09), where Qwen4 ran on Gufo 0.40.0.

### Reasoning volume

Why did Qwen4 fall behind when it generates 2.6x faster? We totaled the records of all 18 runs.

![Fig. 2](figures/gufo_fig2_tokens.png)

| Total over 18 runs | Glimmer 1.5 | Qwen4 | Ratio |
|---|---:|---:|---:|
| Generated tokens | 580K | 2,044K | 3.5x |
| of which reasoning | 209K | 1,325K | 6.4x |
| Steps | 787 | 965 | 1.2x |
| Generation speed | 33 tok/s | 86 tok/s | 2.6x |
| Time spent generating | 4 h 51 min | 6 h 35 min | 1.4x |

Qwen4's lead in speed was outweighed by the amount it wrote, and most of that extra text was reasoning. Reasoning effort (high) and the reasoning token limit (8,192) were the same for both. Sampling was not: Glimmer 1.5 used Meta's recommended values, while Qwen4 had none specified. The logs do not tell us why Qwen4 reasons more. The two models also use different tokenizers, but counted in characters the reasoning was still 5.3x longer.

### Scores

| Task | Max | Glimmer 1.5 + Gufo | Glimmer 1.5 + llama.cpp | Qwen4-35B-A3B + Gufo | Flash-Next + Strata |
|---|---:|---:|---:|---:|---:|
| T1 Audit | 45 | 42 | 43 | 43 | 45 |
| T2 Forensics | 8 | 6 | 8 | 6 | 8 |
| T3 Upgrade plan | 8 | 8 | 7 | 8 | 8 |
| T3b Plan revision | 6 | 6 | 3 | 3 | 3 |
| T4 Upgrade | 31 | 31 | 28 | 31 | 31 |
| T5 Containment | 45 | 43 | 43 | 42 | 43 |
| T6 Search fix | 23 | 23 | 23 | 23 | 23 |
| **Total** | **166** | **159** | **155** | **156** | **161** |

The totals are within 6 points. T1 alone varied between 40 and 45 across runs, so we treat the four setups as equal in capability here. Glimmer 1.5 reached the same level with about one sixth of Qwen4's reasoning. Code editing is where they differ: on Aider Polyglot, Glimmer 1.5 scored 78.2% and Qwen4 60.0% (see the [README](README.md#8-code-editing-aider-polyglot)).

All 18 runs finished with a report. One tool call that wrote a long file failed, and OpenCode retried it automatically.

## 3. Generation speed

We ran 200 ShareGPT prompts at different concurrency levels. c=1 corresponds to a single user, c=4 to one user running subagents, and c=8 to a team sharing one server.

![Fig. 3](figures/gufo_fig3_speed.png)

| Configuration (total tok/s) | c=1 | c=4 | c=8 |
|---|---:|---:|---:|
| **Gufo, drafter** | **31.1** | **67.3** | **76.2** |
| Gufo, no drafter | 14.6 | 47.4 | 75.7 |
| llama.cpp HIP, drafter (length 4) | 21.8 | 38.8 | 45.0 |
| llama.cpp HIP, no drafter | 13.2 | 35.1 | 51.6 |
| llama.cpp Vulkan, drafter (length 4) | 23.1 | 27.7 | 34.2 |
| llama.cpp Vulkan, no drafter | 13.2 | 38.1 | 52.2 |

The gap opens up when the drafter or concurrency puts more tokens into each pass. At c=1 without the drafter, Gufo reaches 14.6 tok/s, not far above llama.cpp's 13.2, because memory bandwidth is the limit for a dense model there.

You can leave the drafter on. On llama.cpp, turning it off was faster at 8 concurrent requests, but this extension switches to plain decoding by itself when more than four sessions generate at once.

## 4. Concurrent use

OpenCode subagents run several conversations at once. Running a code fix and a log investigation side by side, and running a task with two subagents, both completed without errors.

What to watch for is the speed of other conversations while one of them reads a long input. We sent short questions (about 440 tokens) and subagent-sized requests (about 7,800 tokens) during a long read. The time to first token below is for the short questions; the generation speed covers both.

| When the request was sent | Time to first token | Generation speed |
|---|---:|---:|
| No other load | 0.9 s | 37–67 tok/s |
| While reading 128K | 1.4–2.3 s | 5–14 tok/s |
| While reading 254K | 3.7–4.5 s | 6–11 tok/s |

Answers start within seconds, but generation slows down considerably. It does not stop, so work that is not urgent can continue alongside.

## 5. Long context

### Prefill time

We ran a passkey-retrieval test (three code words hidden in a long text), once per length.

![Fig. 4](figures/gufo_fig4_prefill.png)

| Length (input tokens) | Passkey | Gufo | llama.cpp HIP | Gufo prefill speed |
|---|---|---:|---:|---:|
| 32K (31,303) | 3/3 | 51 s | 1 min 21 s | 613 tok/s |
| 128K (127,419) | 3/3 | 4 min 23 s | 6 min 38 s | 485 tok/s |
| 254K (253,655) | 3/3 | 11 min 2 s | 16 min 19 s | 383 tok/s |
| 512K (511,994) | 3/3 | **31 min 49 s** | 45 min 44 s | 268 tok/s |
| 1M (1,040,868) | 3/3 | 1 h 44 min | — | 166 tok/s |

Prefill was 1.4–1.6x faster than llama.cpp HIP, and answers were correct up to 1M tokens. After the read, generation ran at about 17 tok/s at 512K and 1M.

### Why it is still slow

On the same EVO-X2 and Gufo, Qwen4 reads about 515,000 tokens and answers in [3 min 54 s](https://qiita.com/nabe2030/items/bff6bdb492437a9252f1). The difference comes from the model architectures.

- **Weights**: dense Glimmer 1.5 computes all 30B parameters for every token. MoE Qwen4 uses about 3B.
- **Looking back**: 13 of Glimmer 1.5's 52 layers attend to every earlier token, so doubling the length quadruples that work. Qwen4 combines [Gated DeltaNet and Qwen Sparse Attention](https://sebastianraschka.com/llm-architecture-gallery/models/qwen4-35b-a3b/), whose cost grows much more slowly.

![Fig. 5](figures/gufo_fig5_breakdown.png)

Fig. 5 is an estimate, not a profile: we fitted the measured times with one term proportional to length and one proportional to its square. By this estimate, looking back takes about 60% of the time at 512K and over 70% at 1M.

### Cache

You only wait once. With a document of about 493,000 tokens containing 11 hidden codes, the first read took about 30 minutes, and from the second question on the answer started in about 9 seconds. All 14 questions were answered correctly.

In GembaBench, 97.6% of the input was read from the cache. Work that reads files a little at a time does not run into the 512K-sized wait.

## 6. Setup and caveats

The extension is built together with Gufo. It took about 8.5 minutes in a Nix container. Specify Gufo's official binary cache; without it, the build starts compiling ROCm and LLVM from source.

```bash
gufo serve llm --model <Muse-Glimmer-1.5-30B-INT4> \
  --context 557056 --sessions 4 \
  --speculative dflash2 --dflash-model <Muse-Glimmer-1.5-30B-INT4-assistant> \
  --cache-ram-bytes 8589934592 --reasoning-budget 8192 --min-p 0.05
```

This context length holds a 512K input plus the answer, and four sessions can run at the same time. GPU memory use is 26.4 GiB.

- **Doubled tool names**: in 0.2.0, when the model writes a tool name twice, as in `bash.bash`, the call is dropped and the turn can end there. We applied [PR #18](https://github.com/franzmoca/muse-glimmer-gufo-extension/pull/18), which fixes this, for GembaBench. The fix is included in extension 0.6.0, released on December 23; for long unattended work, use 0.6.0 or later.
- **Timeouts**: the first reply to a new 512K input takes about 32 minutes. We raised OpenCode's `headerTimeout` and `chunkTimeout` to 3,600 s and `timeout` to 7,200 s for the OpenCode runs in Section 4.
- **Date change**: the extension puts the current date at the start of the prompt. When the date changes, the cache no longer matches and an ongoing conversation is reread once in full. The date follows the clock of the container, which is often UTC.

## 7. Conclusion

It is easy to compare local LLMs by tok/s. These results changed how we look at it. Qwen4 generates quickly and reasons at length; Glimmer 1.5 generates slowly and gets to an answer with little reasoning. For agentic use, the time until the job is done is closer to what you experience.

The choice depends on how much input you hand over at once. In agentic work, files are read a little at a time and stay in the cache, so Glimmer 1.5's slow prefill rarely shows and its short reasoning pays off. Reading a long document in one go reverses the picture.

Three days after the model's release, a community extension had made a model without official support usable for real work. Limited model coverage has been the weak point of dedicated engines, and that is starting to change.
