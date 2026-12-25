# Muse Glimmer 1.5 on Gufo: resuming a 512K-token conversation in 2 seconds instead of 29 minutes

In [our previous article](GUFO.md), the weak point of Muse Glimmer 1.5 was clear: it needed about 32 minutes to read a 512K-token input. On the same EVO-X2 (AMD Ryzen AI Max+ 395), Qwen4-35B-A3B needs about 4 minutes. That was painful to watch.

It is a pity, because behind OpenCode this model finishes server-operations work before Qwen4 does. So we measured where the time goes, analyzed the source code with the help of AI, and tried every idea we could come up with. This article covers what worked and what did not, with the reasons.

> Japanese version (Qiita): https://qiita.com/nabe2030/items/5894a7590d693f6fb61f

## TL;DR

- **Global attention is what makes it slow.** This is the computation that looks at every earlier token. At a depth of 512K it took 75% of the processing time.
- **Keeping the KV cache made the biggest difference.** A 512K conversation that took about 29 minutes to read resumes in about 2 seconds, even after a server restart or a date change.
- **Kernel tuning also cut the first read by 10%.** We built eight variants of the GPU kernel, and reading 512K tokens went from 31 min 49 s to 28 min 35 s. There is no coarser quantization and no skipped work: the output is bit-identical to the original.
- **We decided against a higher power mode for daily use.** The EVO-X2 has three power modes that you switch with a button on the front. Going from our usual Balanced (about 85 W) to Performance (about 120 W) made reading 10% faster, but the GPU reached 100 °C.
- **Other sessions generate 1.6x faster while a long input is being read.** During a 128K read, another session now generates at 20.4 tok/s instead of 12.8.
- **The patches are in [`patches/`](patches/README.md).** There are three: a faster attention kernel, better scheduling between sessions, and a fix that keeps the KV cache valid when the date changes. Apply them to the Gufo extension and build it to try them.

## 1. Test environment

| Item | Details |
|---|---|
| Hardware | GMKtec EVO-X2 (Ryzen AI Max+ 395, 128 GB memory with 96 GiB assigned to the GPU) |
| Power mode | Balanced (about 85 W). Section 6 also covers Performance (about 120 W) |
| Engine | Gufo 0.44.0 |
| Extension | [muse-glimmer-gufo-extension](https://github.com/franzmoca/muse-glimmer-gufo-extension) at 2b067a3 (same code as 0.6.0) |
| Model | Meta's official INT4 weights (safetensors) and the official DFlash-2 drafter |

Gufo is an inference engine for the Ryzen AI Max+ 395. Support for Glimmer 1.5 comes from a community extension, and the extension is what we tuned.

## 2. Why it is slow

### Where the time goes

The extension reads a long input in passes of 2,048 tokens (prefill). We profiled one pass with AMD's rocprofv3 at two depths: with 128K tokens already read, and with 512K.

![Fig. 1](figures/prefill_fig1_breakdown.png)

The weight computation takes 2.7 s at both depths. Only global attention grows.

In Glimmer 1.5, 13 of the 52 layers use global attention, which looks at every token read so far. This is what the previous article called "looking back". The further the read gets, the more there is to look at, and at 512K it makes up 75% of a pass. That told us where to work.

### The same KV expanded again and again

Next we analyzed the source of the kernel (the program that runs on the GPU) that computes global attention.

Information about earlier tokens sits in memory as the KV cache. The extension stores it compressed to 4 bits and expands it to 16 bits every time it is used. The original kernel read and expanded the entire past KV once for every 8 new tokens. Over a pass of 2,048 tokens, **the same KV was expanded 256 times**.

### The power limit

The other finding was how the GPU behaves. While reading, it runs at about 2.3 GHz, short of its 2.9 GHz maximum, because power tops out at about 85 W in Balanced mode.

This shaped the results that follow. When power is the limit, running more threads in parallel does not necessarily help. What helps is **doing less work**.

## 3. Plan

The analysis pointed in three directions.

![Fig. 2](figures/prefill_fig2_plan.png)

The third one, keeping the KV cache, does nothing for the first read. But if the cache of an input that has already been processed stays usable, the wait all but disappears from the second time on. We also knew from the previous article that a date change invalidates the cache and forces the whole conversation to be processed again.

With this many candidates, we narrowed them down with short trials and ran full server measurements only on what was left.

## 4. Kernel tuning

### Variants and selection

We isolated the global attention kernel and reproduced depths of 128K and 512K with synthetic data. One trial takes a few minutes. The bar for adoption was a cut of at least 10% at both depths.

![Fig. 3](figures/prefill_fig3_candidates.png)

| Variant | Idea | Time saved, and verdict |
|---|---|---|
| Fewer registers, more threads | Fit more threads on the GPU at once | None. Power is the limit, and values that no longer fit in registers spilled to memory |
| Expand once per block of KV | Reuse the expanded KV for all 2,048 tokens | 5–6% |
| Skip needless multiplications | Leave out multiplications by 1, which change nothing | 5–7%. Combined with the variants below |
| Share across 16 tokens + skip | Halve the number of expansions | 1–3%. Uses more registers, and is slower than skipping alone |
| Expand once per block + skip | Combine the two | 8–10%. Misses the bar at 128K and needs extra working memory |
| Share across 32 tokens + skip | Cut expansions to a quarter | **13–14%** |
| ... and fill idle GPU slots | Split the leftover work into smaller pieces | **16–17%. Adopted** |
| ... and change instruction priority | Reduce waiting inside the kernel | No further gain |

For reference, we also measured keeping the KV in 16 bits. It is 11% faster at 512K, but the KV cache takes 3.2x the memory, so we passed. Swapping the roles of query and key was another candidate, until the source showed that the original kernel already works that way.

One trap when measuring is GPU warm-up. For the first few seconds the GPU draws about 110 W, so whatever runs first looks faster. We warmed it up fully and then alternated between the variants.

### What we adopted

![Fig. 4](figures/prefill_fig4_share.png)

The adopted kernel expands the KV once and shares it across 32 tokens. That brings the number of expansions down from 256 to 64.

We did not expect 16 tokens to do so little and 32 to do so much. The 32-token version spreads the expansion over many threads in small pieces, so it does not need more registers. Changing how the work is divided mattered as much as how many tokens share it.

We also changed how work is assigned to the GPU. Dividing 2,048 tokens into groups of 32 leaves a remainder that does not fill all of the GPU's compute units. We split those last groups in half, which leaves fewer units idle.

Global attention now takes 16–17% less time per layer, and the output is bit-identical to the original, so this tuning cannot lower the quality of the answers.

### Read time

We built the adopted kernel into the server and ran a passkey-retrieval test (three code words hidden in a long text).

![Fig. 5](figures/prefill_fig5_result.png)

| Length | Passkey | Before | After | Change |
|---|---|---:|---:|---:|
| 32K | 3/3 | 51 s | 51 s | none |
| 128K | 3/3 | 4 min 22 s | 4 min 11 s | −4% |
| 254K | 3/3 | 11 min 2 s | 10 min 15 s | −7% |
| 512K | 3/3 | 31 min 49 s | **28 min 35 s** | **−10%** |

To be honest, we had hoped for more. But over the whole 512K read, global attention accounts for only about 60% of the time (estimated from the measured times). That is less than the 75% at a depth of 512K, because early in the read there are few tokens to look at. Nearly all of the rest is weight computation: even if attention took no time at all, the read would still take about 13 minutes. That is the nature of a dense model that computes all 30B weights for every token.

Cutting that attention by 16–17% without touching precision is what gives 10% overall. The longer the input, the larger the share of attention, and the larger the gain.

After the change, 32K and 128K were run three times each and varied by less than 1 second. 254K and 512K were run once. The "before" values are single runs; those for 254K and 512K come from the previous article (extension 0.2.0).

## 5. Keeping the KV cache

### Keeping the date

The extension puts today's date at the start of the prompt. The KV cache can be reused only as far as the prompt matches from the beginning, so when a single character of the date changes, the cache for the entire conversation after it becomes useless.

![Fig. 6](figures/prefill_fig6_date.png)

We considered three fixes.

| Option | Verdict |
|---|---|
| Set the container's clock to local time | The cache is still lost every day, just at midnight local time instead of midnight UTC (9 a.m. in Japan) |
| Leave the date out | The model would not know today's date, even in a new conversation |
| **Keep the date the conversation began with** | **Adopted.** New conversations get the new date |

The patch recognizes a conversation by its opening messages and remembers the date it began. In a conversation that runs past midnight, the model still sees the first day's date.

### Disk cache

The KV cache in memory disappears when the server restarts. The extension already has the answer to this: `--cache-disk` saves it to disk. Together with the date fix, a conversation picks up where it left off even when a restart and a date change happen at the same time.

| Situation | Conversation | Time to first token |
|---|---:|---:|
| Date changed (before) | 32K | 50.7 s |
| Date changed (after) | 32K | **0.25 s** |
| Server restarted | 128K | **0.6 s** |
| Server restarted | 512K | **1.9 s** |
| Server restarted and date changed | 512K | **2.1 s** |

A 512K conversation that took about 29 minutes to read continues in about 2 seconds, even if you start the server again the next day. In daily use, this matters far more than the 10% from kernel tuning.

A single 512K conversation took 6.9 GB on disk after three replies. The default limit is 8 GiB, so raise it if you work with long conversations. When the limit is reached, the oldest entries are removed first.

## 6. Power modes

The EVO-X2 has three power modes: Quiet (about 54 W), Balanced (about 85 W) and Performance (about 120 W). You switch them with the P-MODE button on the front, without stopping the server. We normally use Balanced.

If power limits the read, Performance should make it faster. We changed only the mode and measured.

![Fig. 7](figures/prefill_fig7_power.png)

| Item | Balanced | Performance | Change |
|---|---:|---:|---:|
| Reading 128K | 250.6 s | 225.3 s | −10% |
| Reading 254K | 614.6 s | 550.8 s | −10% |
| Generation speed | 32.3 tok/s | 32.5 tok/s | about the same |
| GPU clock while reading | 2.28 GHz | 2.55 GHz | +12% |
| Energy to read 128K once | 5.9 Wh | 7.5 Wh | +27% |
| Peak GPU temperature (128K) | 81 °C | 100 °C | |

Temperatures leave out the first 15 seconds of the read. With them included, the peak is 85 °C in Balanced and still 100 °C in Performance.

One press of a button gave about as much as our kernel tuning. But power went up by 41%, and the temperature kept creeping up for the 9 minutes it took to read 254K. A 512K read takes close to 30 minutes and would leave even less headroom.

Generation does not get faster because the clock already reaches 2.8 GHz in Balanced mode. We are staying with Balanced and see Performance as an option for reading one urgent document.

## 7. Concurrent use

The previous article also showed that generation in other sessions slows down considerably while one session reads a long input. This happens easily when you use subagents.

The extension splits a read into groups of layers and lets the other sessions generate one step between groups. The groups were 4 layers long. We changed the scheduling to groups of 2 layers, only while another session is generating, which doubles the chances to generate.

| Long input being read | Generation in other sessions (before → after) | Longest pause | Time to read the long input |
|---|---:|---:|---:|
| 128K (3 runs each) | 12.8 → **20.4 tok/s** | 0.50 → 0.35 s | 303 → 302 s |
| 254K (1 run each) | 9.2 → **18.6 tok/s** | 0.64 → 0.51 s | 701 → 687 s |

With a single session, the read time does not change. There is one cost: an input of about 1,500 tokens sent while another session is generating gets its first token about 0.5 s later. At about 430 and 800 tokens there was no difference.

We have proposed this change to the author of the extension in [issue #23](https://github.com/franzmoca/muse-glimmer-gufo-extension/issues/23).

We also measured two concurrent requests (c=2, roughly a main conversation plus one subagent), which was missing last time. Over 200 ShareGPT prompts, the unpatched extension reached 52.4 tok/s in total, 1.6x the 32.0 tok/s of llama.cpp HIP. Both used the drafter.

## 8. Setup and caveats

The result of the tuning is three patches in [`patches/`](patches/README.md), for extension 0.6.0. They are unofficial and not made by the author of the extension.

| Patch | What it does |
|---|---|
| 0001 | Speeds up the global attention kernel |
| 0002 | Lets other sessions generate twice as often while a long input is being read |
| 0003 | Keeps a conversation's KV cache valid when the date changes |

```bash
git clone https://github.com/nabe2030/muse-glimmer-1.5-ryzen-ai-max-395
git clone -b v0.6.0 https://github.com/franzmoca/muse-glimmer-gufo-extension
cd muse-glimmer-gufo-extension
git apply --index ../muse-glimmer-1.5-ryzen-ai-max-395/patches/*.patch
```

Keep `--index`: patch 0003 adds new files, and `nix build` ignores files that git does not track. We measured on 2b067a3. On v0.6.0, which has the same code, we checked that the patches apply cleanly but did not build or measure again.

The build is the same as in [the previous article](GUFO.md#6-setup-and-caveats). When starting the server, add a location and a size limit for the disk cache.

```bash
gufo serve llm --model <Muse-Glimmer-1.5-30B-INT4> \
  --context 557056 --sessions 4 \
  --speculative dflash2 --dflash-model <Muse-Glimmer-1.5-30B-INT4-assistant> \
  --cache-ram-bytes 8589934592 --reasoning-budget 8192 --min-p 0.05 \
  --cache-disk <DIR> --cache-disk-bytes 34359738368
```

- **What is on disk**: the cache directory holds data derived from your conversations. On a shared server, be careful where you put it and who can access it.
- **Reading the same document the next day**: a new conversation gets the new date, so the document is read from the beginning. Ask your question in the existing conversation to use the cache.
- **Everyday agent work**: in GembaBench, reading is 15% of the total time, and the longest input was about 210,000 tokens. We expect this tuning to change the total by less than 1%, so we did not run it again.

## 9. Conclusion

What we value most is what the failed variants taught us. Running more threads in parallel gained nothing, and that showed how much the power limit weighs. The clear gains came from no longer expanding the same KV over and over. On a mini PC with limited power, cutting needless work pays off more than keeping the GPU busy.

Keeping the KV cache takes that idea to its end. For a 512K conversation, kernel tuning saved about 3 minutes; keeping the cache made about 29 minutes unnecessary. Before making a computation faster, ask whether it is needed at all. It is not glamorous, but it changed daily use the most.

Reading 512K tokens for the first time with a dense 30B model still takes close to 30 minutes. But if you can keep using a document for days after reading it once, you only wait the first time. Until now we gave long documents to Qwen4 first. For a document we expect to work with for a while, that is worth reconsidering.
