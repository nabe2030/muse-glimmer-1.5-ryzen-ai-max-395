# Muse Glimmer 1.5 on Ryzen AI Max+ 395: Benchmarks — a big jump in code-editing ability

Meta released Muse Glimmer 1.5 (30B) on December 18, 2026, and social media quickly filled up with claims about how good it is for AI-assisted development. Our GPUs were busy, so the next day we started measuring it on the GMKtec EVO-X2, a mini PC built on the AMD Ryzen AI Max+ 395 (Strix Halo).

On top of the lab's four standard axes (speed, Japanese, image reading and code editing), we looked at how it behaves behind a harness such as OpenCode and at long context up to 512K tokens, comparing three inference engines. Results from GembaBench, which measures the model on tasks close to real server operations, are in [GUFO.md](GUFO.md).

> Japanese version (Qiita): https://qiita.com/nabe2030/items/614936362c08ba7be1b3

## Update: Glimmer 1.5 on Gufo (December 23, 2026)

A new community extension runs Glimmer 1.5 on Gufo at up to 1M tokens with tool calls, and it changes the speed picture below. **GembaBench, our benchmark of server-operations tasks, finished in 2 h 04 min, 37% less than on llama.cpp and faster than Qwen4-35B-A3B.** Reading 512K tokens dropped from about 46 to about 32 minutes.

![GembaBench time](figures/gufo_fig1_gembabench.png)

**Full results: [GUFO.md](GUFO.md)**

## Update: faster prefill on Gufo (December 24, 2026)

We then worked on the weak point, reading long inputs. **A 512K-token conversation now resumes in about 2 seconds instead of being read again for 29 minutes, even after a server restart or a date change.** The first read is 10% faster with bit-identical output. The article covers the profiling, eight kernel variants including the ones that failed, and the power modes of the EVO-X2. The three unofficial patches are in [patches/](patches/README.md).

![Read time before and after](figures/prefill_fig5_result.png)

**Full results: [PREFILL.md](PREFILL.md)**

## Update: faster generation on Gufo (December 25, 2026)

Next came generation. **Tree speculative decoding makes it 26% faster for a single user (37.5 to 47.2 tok/s), and the replies stay identical.** The drafter had been proposing 16 candidates per position while only one path was used. The article explains how the tree is built, how the output stays bit-identical, and why the gain shrinks with concurrent requests. The patches for extension 0.6.1 are in [patches/v0.6.1/](patches/v0.6.1/README.md).

![Generation speed, chain and tree](figures/tree_fig3_speed_c1.png)

**Full results: [TREE.md](TREE.md)**

## Update: head-to-head with the latest Qwen4 (December 26, 2026)

Finally, we measured Qwen4-35B-A3B again on Gufo 0.45.0 and compared it with Glimmer 1.5 and our patches. **On GembaBench the two are even: 159 and 156 points out of 166, with 4 h 29 min and 4 h 17 min of model time.** Qwen4 generates 3 times faster but writes 3.65 times as many tokens. This replaces the comparison with Qwen4 in the December 23 update above, where it ran on Gufo 0.40.0.

![Speed, tokens and model time](figures/qwen4_fig2_speed_tokens_time.png)

**Full results: [QWEN4.md](QWEN4.md)**

The rest of this page is the first round of measurements, published on December 21–22, with its original numbers.

## TL;DR

- **Code editing (Aider Polyglot) reaches 78.2% with fixes**, well ahead of Qwen4-35B-A3B on the same EVO-X2 (60.0%) and Glimmer 1.0 (48.0%).
- **Generation is slow.** For a single user (c=1) it runs at about 13 tok/s without a drafter. Unlike the MoE Qwen4 (about 80 tok/s on Gufo), Glimmer 1.5 is a dense model, so memory bandwidth sets the ceiling.
- **For a single user, the official drafter (DFlash-2) gives about 1.7x** (from about 13 to 22–23 tok/s). **At 8 concurrent requests (a team sharing one server), running without the drafter is faster** (about 52 tok/s). Meta's recommended draft length of 15 is too long for this machine.
- **Answers stay correct at 512K context.** But even llama.cpp needs about 46 minutes to read a 512K prompt, and Meta's own engine (muse-inference) is slower still, at about 2 h 13 min.
- **Japanese (JamC-QA): 57.2%**, higher than the comparison models (note that only 1.5 reasons before answering).
- **All 13 image-reading tasks scored 100%**, but even at the shortest reasoning setting each task takes 20–66 s, 6–10x longer than Qwen4.

## 1. What Muse Glimmer 1.5 is

Muse Glimmer 1.5 is a 30B dense model distilled from Meta's larger Muse Wonder. It is Apache 2.0 licensed, accepts text, images and video, and has a 1M-token (1,048,576) context. It keeps the same architecture and size as 1.0 (released in August) while greatly improving coding and agentic performance.

![Fig. 1](figures/fig1_positioning.png)

In third-party evaluation it scores 31 on the Artificial Analysis Intelligence Index v5.1, the highest among open models of 40B or less (Fig. 1). That is a big jump from 1.0's 6, above Qwen4-35B-A3B (24 at xhigh reasoning), and above MiMo-V2.6-Pro (1.02T) and Mistral Large 4 (1.05T), which have more than 30 times as many parameters.

| | Muse Glimmer 1.5 | Muse Glimmer 1.0 | Qwen4-35B-A3B |
|---|---|---|---|
| Architecture | dense | dense | MoE |
| Parameters | 29.6B (incl. ~1.8B image encoder) | 29.6B | 35B (~3B active per token) |
| Context | 1M | 128K (default) | 1M |
| Input | text, image, video | text, image | text, image |
| Reasoning | low / medium / high / xhigh (cannot be turned off) | effort setting | can be turned off |
| Official quantization-aware 4-bit weights | INT4, NVFP4 | — | — |
| Official drafter | DFlash-2 | DFlash | MTP |
| License | Apache 2.0 | Apache 2.0 | Apache 2.0 |

The architecture has a notable feature: 39 of its 52 layers use sliding-window attention that only looks at the previous 2,048 tokens, and only 13 layers attend to the whole context. The KV cache therefore grows slowly with context length; even at 512K, GPU memory use was only 24 GiB.

### Dense vs. MoE

On the same EVO-X2, Glimmer 1.5 is much slower than Qwen4 because it is dense rather than MoE (Fig. 2).

![Fig. 2](figures/fig2_dense_vs_moe.png)

For every token it generates, an LLM reads all the weights it uses from memory. Dense Glimmer 1.5 reads all of its weights every time (about 15.7 GB in INT4). MoE Qwen4 only reads the experts selected for that token (about 3B parameters). The Ryzen AI Max+ 395 has 256 GB/s of memory bandwidth, so dividing by the amount read gives a rough ceiling of about 16 tok/s for Glimmer 1.5. The measured c=1 speed without a drafter is 13.2 tok/s, close to that ceiling.

So for a dense model, the key to speed is not faster compute but how many tokens you advance per read of the weights. That is what a drafter (speculative decoding) does: a small draft model guesses several tokens ahead and the main model verifies them in one pass. Every accepted guess is a token gained from the same weight read.

## 2. NVIDIA CUDA vs. Vulkan, HIP and Gufo on AMD

On NVIDIA GPUs, both llama.cpp and vLLM run on CUDA and use NVIDIA-tuned matrix multiplication and attention. On the AMD Ryzen AI Max+ 395 there are three routes (Fig. 3).

![Fig. 3](figures/fig3_stack.png)

- **Vulkan**: a cross-vendor graphics API. llama.cpp's Vulkan backend is a separate implementation from its CUDA backend, and its strength is that it runs on any GPU.
- **HIP (ROCm)**: AMD's CUDA-like platform. llama.cpp's HIP backend is the CUDA source compiled for AMD, and vLLM also runs on ROCm. Meta's newly released engine, muse-inference, also uses HIP kernels from the same lineage as llama.cpp on AMD (model assembly, drafter control and chat formatting are Meta's own code).
- **Gufo**: an inference engine dedicated to the Ryzen AI Max+ 395. It ships hand-written kernels (GPU compute routines) for each supported model.

### Why Gufo is fast

In earlier posts we showed that on the EVO-X2, Qwen4-35B-A3B runs at about 80 tok/s on Gufo, far faster than llama.cpp (42.5 on HIP, 45.5 on Vulkan). Reading Gufo's source and development notes, the reasons are:

- Per-model kernels with layer widths and quantization formats fixed at build time.
- Several operations fused into one kernel to cut memory reads and writes.
- Dedicated prefill kernels using the matrix instructions (WMMA).
- Draft length chosen automatically from the expected acceptance rate (in llama.cpp you set it by hand).

Note that for Qwen4, Gufo used MTP and llama.cpp did not, so not all of the gap comes from the kernels.

### Running Glimmer 1.5 on Gufo

Glimmer 1.5 is not yet among Gufo's officially supported models. Within two days of release, the community had produced two ways to run it:

- **Community Loom package**: an AMD precompiled-model package (Loom) that ran as-is on Gufo 0.42.0. Its prefill was the fastest of the three engines, about 540 tok/s at 32K (Section 5). However, a single request is capped at 262,144 tokens (fixed in both the package configuration and constants in the code), so it cannot reach 512K.
- **Community Gufo extension**: reviewed by Gufo's maintainers and listed in their registry. Its source caps length at 32,768 by a code constant and rejects any request that contains tools. Since harnesses such as OpenCode cannot use it, we did not measure it.

A third option, [franzmoca's Gufo extension](https://github.com/franzmoca/muse-glimmer-gufo-extension) (up to 1,048,576 tokens, with tool calls), appeared while we were finishing this article. We have since measured it, and it works with OpenCode: see [GUFO.md](GUFO.md).

Dedicated engines like Gufo are not usable the moment a new model comes out. Until support arrives, from Gufo itself or from a community extension, the way to run a new model is llama.cpp (Vulkan or HIP builds), which works with any model.

### What happened with vLLM (ROCm)

We ran vLLM 0.35.0 (ROCm build) with unquantized BF16 weights. Text worked without problems; we did not measure images.

- **Startup warning**: vLLM has a dedicated attention path for AMD GPUs, but Glimmer 1.5 does not use it and vLLM warns that it fell back to the generic (Triton) implementation. Reading the source, this is not because the Ryzen AI Max+ 395 is unsupported. The dedicated path cannot handle sliding-window attention (layers that only look at the previous 2,048 tokens), and 39 of Glimmer 1.5's 52 layers are of that kind.
- **Why images were not measured**: the fix that supports Glimmer 1.5's image position handling has not been merged into vLLM yet.

## 3. Test environment and conditions

| Item | Details |
|---|---|
| Hardware | GMKtec EVO-X2 (Ryzen AI Max+ 395, 128 GB memory with 96 GiB assigned to the GPU) |
| OS | Ubuntu 26.04 LTS |
| llama.cpp | b13499 (master as of 2026-12-19, 79513e8f), Vulkan and HIP builds (hipcc 7.14, ROCm 7.2.2) |
| Other engines | vLLM 0.35.0 (ROCm, BF16), muse-inference 0.1.0rc7 (ROCm 10), Gufo 0.42.0 + community Loom package |
| Quantization | Official INT4 GGUF (Q4_K, 15.7 GB). BF16 for vLLM only |
| Drafter | Official DFlash-2 (`--spec-type draft-dflash2`) |
| Reasoning | low for speed and JamC-QA; high for images (also measured at low and medium); high for Aider; medium for long context |
| Sampling | Meta's recommended values: temperature 1.0, top_p 0.95, top_k 64. min_p was 0.05, llama.cpp's default, on llama.cpp and Gufo; muse-inference ignores min_p, and it was not set for the vLLM speed runs (vLLM's default is 0) |
| KV cache | F16 for llama.cpp, q4_1 for muse-inference |
| Prompt cache | Disabled for speed runs (checked that no cache was used). The llama.cpp server was restarted for every measurement point; vLLM used one server for all concurrency levels |

The model card, Meta's settings page and Unsloth's guide all give the same temperature, top_p and top_k. Meta notes that temperature 0 produces flat, repetitive answers, so instead of matching the lab's earlier runs (temperature 0) we used the recommended values.

## 4. Speed, and when to use the drafter

We ran 200 ShareGPT prompts at concurrency c=1, 4 and 8. c=1 corresponds to a single user; c=8 to a team sharing one server. Values are total output tok/s including reasoning tokens.

![Fig. 4](figures/fig4_speed.png)

Three takeaways:

**For a single user, use the drafter.** At c=1 it gives about 1.7x, taking roughly 13 tok/s to 22–23 tok/s.

**For concurrent use, turn the drafter off.** With several requests in flight, the main model already processes many requests per weight read, so there is little waste to recover. Adding the drafter's guess-and-verify work turns every rejected guess into pure overhead.

**Meta's recommended length of 15 is too long for this machine.** At length 15 the acceptance rate is around 13%, so most guesses are rejected. At length 4 it is around 38%. For a single user (c=1) we also tried length 7, which was 6–7% faster than length 4.

| Configuration | c=1 | c=4 | c=8 | Acceptance |
|---|---:|---:|---:|---:|
| HIP, no drafter | 13.2 | 35.1 | 51.6 | — |
| Vulkan, no drafter | 13.2 | 38.1 | 52.2 | — |
| HIP, drafter (length 4) | 21.8 | 38.8 | 45.0 | 38–39% |
| Vulkan, drafter (length 4) | 23.1 | 27.7 | 34.2 | 38–39% |
| HIP, drafter (length 15, Meta default) | 22.8 | 30.1 | 32.5 | 13% |
| Ref.: vLLM (BF16), no drafter | 4.3 | 16.0 | 29.6 | — |
| Ref.: vLLM (BF16), drafter (length 15) | 10.0 | 31.8 | 48.6 | 13% |

The vLLM c=1 value without the drafter (4.3) is from 50 prompts; all other values in this table are from 200.

A social media post claimed that the drafter published by Unsloth is "closer to the original weights than the official one", but compared with the official drafter we saw no difference in acceptance rate or speed (within 0.5 points).

### Where HIP and Vulkan trade places

At c=1, Vulkan is slightly faster; at c=4 and 8 with the drafter, HIP is 30–40% faster. Vulkan also slows down sharply once the draft length reaches 8 or more.

![Fig. 5](figures/fig5_hip_vulkan.png)

This crossover is explained by the number of columns computed at once (Fig. 5). With a drafter, the main model verifies "draft length + 1" tokens (columns) per request in one pass, and concurrent requests multiply that. llama.cpp switches between a matrix-vector path for few columns and a matrix-matrix path for many, and the switch point is 8 columns in both the HIP and Vulkan backends.

Converting the measurements into time per draft-verify step, HIP and Vulkan are nearly identical up to 8 columns; above 9 columns only Vulkan slows down sharply. (In Fig. 5, the 200-prompt points use the mean time per token and the pilot points at 9 and 16 columns use the median. With the mean, the pilot points would be 131 and 144 ms on HIP and 303 and 271 ms on Vulkan, which does not change the conclusion.) If you use the drafter on Vulkan, keep the length at 7 or less so that you stay within 8 columns.

## 5. Long context (up to 512K)

For AI-assisted development behind a harness such as OpenCode, we consider 512K the minimum useful context. We ran a passkey-retrieval test (extracting a code word hidden in a long text) from 32K to 512K and compared prefill and generation speed across three engines.

![Fig. 6](figures/fig6_longctx_prefill.png)

| Engine | Length | Passkey | Prefill tok/s | Decode tok/s | Time to read input |
|---|---|---|---:|---:|---:|
| llama.cpp HIP (drafter, length 4) | 32K | 3/3 | 388 | 20.8 | 1 min 21 s |
| | 128K | 3/3 | 320 | 27.3 | 6 min 38 s |
| | 256K | 3/3 | 259 | 16.6 | 16 min 19 s |
| | 512K | 3/3 | 187 | 14.4 | 45 min 44 s |
| muse-inference (Meta, drafter, length 15) | 32K | 3/3 | 306 | 29.6 | 1 min 42 s |
| | 128K | 3/3 | 177 | 7.5 | 12 min 0 s |
| | 256K | 3/3 | 113 | 11.8 | 37 min 34 s |
| | 512K | 3/3 | 64 | 6.3 | 2 h 12 min 51 s |
| Gufo + community Loom package | 32K | 3/3 | 540 | 13.7 | 58 s |
| | 128K | 3/3 | 415 | 11.7 | 5 min 7 s |
| | 256K | 3/3 | 319 | 9.8 | 13 min 15 s |

The 256K runs used about 254,000 tokens, to stay under the 262,144-token limit of the Loom package.

**Correctness was fine.** For 1.0 there were reports of answers breaking down at long context on HIP, but with 1.5 every engine retrieved all three passkeys up to 512K.

**The problem is prefill time.** A dense 30B model is heavy at prefill too: even llama.cpp HIP needs about 46 minutes to read 512K. Meta's muse-inference was 2–3x slower than llama.cpp above 128K. Gufo + Loom has the fastest prefill but only goes to 256K. Also, under these conditions (min_p 0.05), the drafter did not work on Loom, so its generation was slow.

**In real use, the model does not reread everything each time.** Across 105 requests from a short OpenCode task, the prompt cache reused 92% of the input and 87% of the time was spent on generation. For work that uses long context, it is reasonable to expect the first read to be slow and the rest to be governed by generation speed.

We also tried a llama.cpp PR (#35154) that stores the KV cache of the global-attention layers in 4 bits. GPU memory dropped from 24.0 to 19.7 GiB, but generation at 512K fell from 14.4 to 10.5 tok/s. The EVO-X2 has plenty of memory, so we stayed with F16.

## 6. Japanese (JamC-QA)

We ran all 2,309 JamC-QA questions (4-choice, 3-shot) on HIP with reasoning low. The output cap was set to 8,192, with margin over the maximum of 659 tokens seen in a 60-question trial run.

| | Accuracy | Reasoning | Temperature | Hardware / engine |
|---|---:|---|---:|---|
| Muse Glimmer 1.5 (no drafter) | **57.77%** | low (reasoned on every question) | 1.0 | EVO-X2, llama.cpp HIP |
| Muse Glimmer 1.5 (drafter) | **57.17%** | low (reasoned on every question) | 1.0 | EVO-X2, llama.cpp HIP |
| Qwen4-35B-A3B | 53.44% | none | 0 | EVO-X2, Gufo |
| Muse Glimmer 1.0 | 52.62% | not set (reasoned on 8 questions) | 0 | DGX Spark, llama.cpp CUDA |

1.5 scored about 5 points above 1.0 and about 4 points above Qwen4. However, 1.5 cannot turn reasoning off, so it reasons before answering, while the two comparison models did not reason. This measurement cannot tell how much of the gap is knowledge.

### Does the drafter lower accuracy?

For 1.0 there were reports that enabling the drafter on ROCm lowered accuracy considerably, so we ran the full set both with and without the drafter. The difference was −0.61 points, inside the lab's threshold (±1.0 point). **We found no clear effect of the drafter on accuracy.**

An initial 300-question comparison showed a −3.67-point gap. At temperature 1.0 the same question can get a different answer every time, so 300 questions is not enough to rise above the noise. When comparing at the recommended sampling settings, the full set was necessary.

### How much does quantization cost?

We also ran the full set once with the unquantized BF16 weights, on vLLM without a drafter. The prompts, reasoning level and sampling values (including min_p 0.05) were the same as in the llama.cpp runs.

| Weights | Engine | Correct (of 2,309) | Accuracy |
|---|---|---:|---:|
| BF16 | vLLM 0.35.0 (ROCm) | 1,376 | 59.59% |
| INT4 (Q4_K) | llama.cpp HIP | 1,334 | 57.77% |

INT4 scored 1.82 points lower than BF16, but **this comparison is not enough to say that INT4 lowers accuracy**. The 95% confidence interval runs from 3.75 points lower to 0.11 points higher (paired sign test, p = 0.071). Compared with the INT4 run that used the drafter, the gap was 2.43 points (p = 0.015).

The gap also mixes two things: the weights (BF16 vs. INT4) and the engine (vLLM vs. llama.cpp). We did not run both formats on the same engine, so we cannot separate them. Meta's model card gives an average accuracy loss of 2.0% for INT4. Our gap is of a similar size, but Meta's figure is an average from its own evaluation, not a JamC-QA result.

Here too, 300 questions overstated the gap. In earlier, separate runs on the first 300 questions, BF16 was 6.33 points ahead of INT4 with the drafter (p = 0.025). On the full set, the same comparison gives 2.43 points.

### Reasoning that never stops

Without the drafter, one question returned no answer after 20 minutes. Running that question 16 times each, both with and without the drafter, 1 in 16 runs kept repeating the same word inside its reasoning until it hit the output cap. In Aider, too, reasoning alone reached the output cap (32,768 tokens) 5 times. It is rare overall, but for day-to-day use you should always set an output cap.

## 7. Image reading

We ran the lab's standard 13 tasks (5 descriptions of trade-show photos, 5 JSON extractions from the same photos, and 3 PPE checks on work-site photos) at reasoning high, medium and low.

![Fig. 7](figures/fig7_image_time.png)

| | 1.5 low | 1.5 medium | 1.5 high | Qwen4-35B-A3B (Gufo) | Muse Glimmer 1.0 |
|---|---:|---:|---:|---:|---:|
| People in PPE images (1, 4 and 2) | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| Equipment present or not (19 items judgeable from the images) | 19/19 | 19/19 | 19/19 | 19/19 | 19/19 |
| Returned parseable JSON | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| Returned the people count in JSON as an integer | 5/5 | 5/5 | 5/5 | 4/5 | 3/5 |
| Mean reasoning length (characters, descriptions) | 291 | 1,967 | 5,377 | 0 (no reasoning) | 1,176 |

Every condition scored 100%, so these 13 tasks did not separate the models on correctness. Shortening reasoning to low did not reduce correctness either. The difference is time (Fig. 7). Low takes 30–50% of the time of high, but is still 6–10x slower than Qwen4, for three reasons:

- Generation is about a quarter of Qwen4's speed (dense vs. MoE).
- Loading an image takes about 9 s (about 1 s for Qwen4). In JSON extraction this is about 40% of the time at low.
- Even at low it reasons a little (reasoning cannot be turned off).

When asked to count people in a photo of a crowded venue, it answered 35, 42 and 28 on different runs. It is not suited to exact counting.

## 8. Code editing (Aider Polyglot)

We ran Aider Polyglot's 225 problems (6 languages) at reasoning high, with 8 in parallel. It took 17 h 18 min.

![Fig. 8](figures/fig8_aider.png)

| | Glimmer 1.5 | Qwen4-35B-A3B (Gufo) | Glimmer 1.0 |
|---|---:|---:|---:|
| Pass on first attempt | 71 (31.6%) | 50 (22.2%) | 46 (20.4%) |
| Pass after fixes | **176 (78.2%)** | 135 (60.0%) | 108 (48.0%) |
| Runs that hit the output cap | 5 | 30 | 114 |
| Mean time per problem | 2,166 s | 1,387 s | 598 s |
| Output cap | 32,768 | 32,768 | 8,192 |
| Temperature | 1.0 (recommended) | 0 | 0 |

With fixes, it solved 41 more problems than Qwen4 and 68 more than 1.0. Against Qwen4, reasoning effort and output cap were the same; only the temperature differed. 1.0 ran with a short output cap of 8,192 and hit it 114 times, so not all of the gap to 1.0 is model progress.

By language, JavaScript (89.8%), Python (85.3%) and Rust (83.3%) were high, and only C++ was lower at 61.5%. Aider's automatic lint check tends to flag correct C++ headers and ask for repeated fixes; 122 of the 123 such requests were for C++ (the comparison models ran under the same conditions).

## 9. Conclusion

- Code-editing ability is a clear step up for a 30B local model. On the other hand, a dense 30B model already runs close to the memory-bandwidth ceiling of the Ryzen AI Max+ 395, and software tricks alone cannot bring it to MoE speeds. Choosing between capability and speed means using it alongside Qwen4 rather than instead of it.
- The official recommendation (draft length 15) looks like a value tuned for fast NVIDIA GPUs. It is worth re-measuring for your hardware and usage (single user or concurrent).
- 512K works, but the first read takes 46 minutes. Agents that use long context need to be designed around prompt-cache reuse.
- On AMD, the Vulkan and HIP builds of the same llama.cpp are good at different things, and dedicated engines (Gufo) cannot keep up right after a release. Meta's own engine was not the fastest either. When trying a new model, measure rather than assume an engine.

## Files

- `GUFO.md` — follow-up: Glimmer 1.5 on Gufo, with GembaBench
- `PREFILL.md` — follow-up: faster prefill and a lasting KV cache on Gufo
- `TREE.md` — follow-up: faster generation with tree speculative decoding on Gufo
- `QWEN4.md` — follow-up: head-to-head with the latest Qwen4 setup on GembaBench
- `figures/` — figures used in the articles (`gufo_*` for GUFO.md, `prefill_*` for PREFILL.md, `tree_*` for TREE.md, `qwen4_*` for QWEN4.md)
- `scripts/make_figs.py`, `scripts/make_figs_gufo.py`, `scripts/make_figs_prefill.py`, `scripts/make_figs_tree.py`, `scripts/make_figs_qwen4.py` — scripts that draw the figures
- `data/` — measurement results (CSV)
- `configs/` — launch settings used for the measurements (llama.cpp arguments, etc.)
- `patches/` — unofficial patches for the Gufo extension (MIT license): for 0.6.0 at the top, for 0.6.1 in `v0.6.1/`
