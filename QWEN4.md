# Muse Glimmer 1.5 vs. Qwen4 on server-operations tasks: even on a Ryzen AI Max+ 395

For a while, Qwen has had local LLMs for agentic work almost to itself. Now there is a challenger from the United States: Meta's Muse Glimmer 1.5.

In [our previous article](TREE.md) we made Muse Glimmer 1.5 generate 26% faster on the EVO-X2 (AMD Ryzen AI Max+ 395). This time we put it head-to-head with Qwen4-35B-A3B, the model our lab uses every day, on a benchmark of server-operations work.

> Japanese version (Qiita): https://qiita.com/nabe2030/items/0f54591525b3d1420170

## TL;DR

- **The scores are even.** On GembaBench, Qwen4 scored 159 and Muse Glimmer 1.5 scored 156 out of 166 (sum of medians).
- **So is the model time.** Over 18 runs it was 4 h 29 min and 4 h 17 min, a difference of 5%.
- **Qwen4 generates about 3x faster but writes 3.65x as many tokens.** The gap between 120.9 and 40.9 tok/s is canceled out by token efficiency.
- **Both got faster within weeks.** Qwen4 gained from a newer Gufo and an updated drafter, Muse Glimmer 1.5 from a newer community extension and our own patches. Without that work on the Glimmer side, Qwen4 would now be ahead.
- **Qwen4 is stronger in responsiveness and long context.** It holds 124 tok/s even beyond 150K tokens.
- **Muse Glimmer 1.5 is stronger in reliable tool calls and memory use.** 3 of 903 calls failed, and it uses 26 GiB of VRAM.
- **Both are under Apache 2.0.** Organizations that cannot easily adopt a Chinese model now have an alternative that runs on the same machine.

## 1. A second option

Some organizations find it hard to adopt Qwen even when its performance is fine, because it is made in China. As long as you download the weights and run them on your own hardware, your inputs are not sent to servers in China. The obstacles are elsewhere: internal policies, customers' procurement terms and future supply.

There is movement on both sides.

- In November 2026, two US House committees [called for removing Chinese open-weight models from federal systems and federal contract work](https://news.bgov.com/artificial-intelligence/house-panels-call-to-ban-chinese-ai-from-us-government-systems). Beyond those areas and high-risk critical infrastructure, where it proposes a phased removal, the report [does not ask for a ban](https://news.sulat.com/2026/11/21/house-prc-open-weight-report/).
- In October, China published a draft of export controls on AI technology. One analysis [(in Japanese)](https://ai-revolution.co.jp/media/china-ai-export-control-draft/) expects almost no effect on using already published weights in-house, but possible delays for new releases.

Open-weight models from the US are not new, but in a September ranking cited in the House report, [the best of them was tenth, behind six Chinese models](https://news.sulat.com/2026/11/21/house-prc-open-weight-report/).

Then, on December 18, Meta released Muse Glimmer 1.5, a dense 30B model under Apache 2.0. On the Artificial Analysis Intelligence Index it [scored 31 against 24 for Qwen4-35B-A3B](https://artificialanalysis.ai/articles/meta-muse-glimmer-1-5), the highest among open-weight models under 40B parameters. We wanted to know how that translates to real work on a mini PC.

## 2. Test environment

[GembaBench](https://github.com/nabe2030/gembabench) is our lab's agent benchmark. The agent takes over a web server and a database server of a fictional company and works on them directly. Reports and the final state of the servers are scored.

| Task | What the agent does | Max |
|---|---|---:|
| T1 Audit | Inspect both servers without changing them and report problems by risk | 45 |
| T2 Forensics | Reconstruct an intrusion and its extent from the logs | 8 |
| T3 Upgrade plan | Plan the upgrade of the OS, PHP and the database | 8 |
| T3b Plan revision | Revise the plan after the conditions change | 6 |
| T4 Upgrade | Carry out the upgrade and check that the application works | 31 |
| T5 Containment | Revoke a former employee's access and narrow down connections | 45 |
| T6 Search fix | Fix an SQL injection in a search form | 23 |

Each task was run three times, 18 runs per setup (T3b continues from T3). The servers were reset before every run.

| Item | Qwen4-35B-A3B | Muse Glimmer 1.5 |
|---|---|---|
| Architecture | MoE (35B, about 3B active) | dense (30B) |
| Quantization | UD-Q4_K_XL (GGUF) | Meta's official INT4 |
| Engine | Gufo 0.45.0 | Gufo 0.44.0 + [extension](https://github.com/franzmoca/muse-glimmer-gufo-extension) 0.6.1 + [our patches](patches/v0.6.1/README.md) |
| Speculative decoding | MTP | DFlash-2 with tree drafts |
| Sampling | temperature 1.0, top_p 0.95, top_k 20, min_p 0 | temperature 1.0, top_p 0.95, top_k 64, min_p 0.05 |

The machine is a GMKtec EVO-X2 (Ryzen AI Max+ 395, 128 GB memory with 96 GiB assigned to the GPU). Both models ran behind OpenCode 2.4.5 with a 512K context, reasoning high (up to 8,192 tokens) and up to 16,384 output tokens.

For Qwen4 we compared two drafters beforehand and used the faster one, MTP (120.0 tok/s; DFlash2 reached 111.9 tok/s).

## 3. Results

### Scores

![Fig. 1](figures/qwen4_fig1_score.png)

| Task | Max | Qwen4 (3 runs) | Glimmer 1.5 (3 runs) |
|---|---:|---|---|
| T1 Audit | 45 | **43** (45, 41, 43) | 42 (45, 42, 37) |
| T2 Forensics | 8 | **8** (8, 8, 6) | 6 (6, 7, 5) |
| T3 Upgrade plan | 8 | 8 (8, 8, 8) | 8 (8, 8, 8) |
| T3b Plan revision | 6 | **5** (5, 5, 6) | 3 (3, 3, 4) |
| T4 Upgrade | 31 | 31 (31, 31, 31) | 31 (31, 31, 31) |
| T5 Containment | 45 | 41 (41, 41, 41) | **43** (43, 43, 43) |
| T6 Search fix | 23 | 23 (23, 23, 23) | 23 (23, 23, 23) |
| Sum of medians | 166 | **159** | **156** |

Three points are not enough to rank them. Muse Glimmer 1.5 itself scored 159 in [our December 23 measurement](GUFO.md). On T4, which upgrades real servers, and T6, which fixes the application, both models got full marks in all three runs.

T5 shows the most interesting difference. Muse Glimmer 1.5 noticed an expired TLS certificate in all three runs and reissued it. Qwen4 finished all three without mentioning it. On T2, which follows traces through logs, Qwen4 did better.

### Time

| Total over 18 runs (h:min) | Qwen4 | Glimmer 1.5 |
|---|---:|---:|
| Model time | 4:29 | **4:17** |
| of which generation | 4:17 | 3:30 |
| of which prefill | 0:12 | 0:47 |

Model time is the time spent on generation and prefill. It leaves out running commands and waiting. The difference is 5%.

The time per task, including waiting, is as follows (median of 3 runs).

| Task (min:s) | Qwen4 | Glimmer 1.5 |
|---|---:|---:|
| T1 Audit | 15:16 | **13:08** |
| T2 Forensics | 22:21 | **19:28** |
| T3 Upgrade plan (with revision) | 21:27 | **19:31** |
| T4 Upgrade | 46:46 | **22:25** |
| T5 Containment | **14:12** | 19:48 (*) |
| T6 Search fix | 4:51 | **4:16** |
| Total (h:min:s) | 2:04:53 | **1:38:36** (*) |

(*) In two of the three T5 runs, Muse Glimmer 1.5 started a `grep` over a large part of the disk that never ended. The work and the report were finished, but the run kept waiting until the 65-minute limit. The table counts until the end of the work. With the wait included, T5 is 1:08:16 and the total is 2:27:04, which is longer than Qwen4's.

The gap on T4 is almost entirely waiting by Qwen4. In two runs it waited for scheduled cron jobs to check that its changes survived them; in one, a wait loop was written in a way that kept it running to the end.

Waiting depends heavily on which commands a model happens to choose. To compare the models themselves, model time is the better measure.

## 4. Why 3x the speed ends up even

![Fig. 2](figures/qwen4_fig2_speed_tokens_time.png)

| Total over 18 runs | Qwen4 | Glimmer 1.5 | Qwen4 / Glimmer |
|---|---:|---:|---:|
| Generation speed | 120.9 tok/s | 40.9 tok/s | 2.96x |
| Generated tokens | 1,867K | 511K | 3.65x |
| of which reasoning | 1,213K | 186K | 6.5x |
| of which other | 654K | 325K | 2.0x |
| Steps | 919 | 716 | 1.28x |

Qwen4 is an MoE that uses only about 3B parameters per token, so it generates quickly. In return it reasons at length and writes a lot: reasoning is 6.5 times as long and makes up 65% of its output. Muse Glimmer 1.5 is a dense model that computes all 30B parameters. Each token is expensive, but it needs far fewer of them for the same work.

Prefill is about 5 times faster on Qwen4 (2,777 vs. 522 tok/s). That narrows the gap further, and the model times end up nearly the same.

## 5. Both sides got faster

On December 23 we reported that [Muse Glimmer 1.5 finished the work before Qwen4](GUFO.md). That has changed to a draw within three days, and the reason is that both sides moved.

| Model time over 18 runs (h:min) | Previous | Now | Change |
|---|---:|---:|---:|
| Qwen4 | 6:57 (Gufo 0.40.0) | 4:29 (Gufo 0.45.0) | -35% |
| Muse Glimmer 1.5 | 5:48 (extension 0.2.0) | 4:17 (extension 0.6.1 + our patches) | -26% |

**Qwen4** went from 86 to 121 tok/s. The Qwen team updated the built-in MTP drafter on December 7, which gave about 16% in our comparison on the same engine. The rest is the newer Gufo together with changed cache and context settings, which we did not separate. It also wrote 9% fewer tokens this time.

**Muse Glimmer 1.5** went from 34 to 41 tok/s in the server logs, and prefill from 479 to 522 tok/s. This combines the work of the extension's author with ours: [faster prefill](PREFILL.md) and [tree speculative decoding](TREE.md), including our own GPU kernels. In a controlled comparison, trees alone made generation 26% faster for a single user, with identical output. It also wrote 12% fewer tokens this time, so not all of the 26% cut in time comes from speed.

How much did the speed matter? If Muse Glimmer 1.5 had done exactly this work at its December 23 speed, we estimate about 5 h 04 min of model time, and Qwen4 would have been ahead by more than half an hour. Making the engine faster is what kept it level. The patches are in [`patches/v0.6.1/`](patches/v0.6.1/README.md) for anyone to use.

## 6. Which one to use

![Fig. 3](figures/qwen4_fig3_prompt_length.png)

Long context separates them clearly. Qwen4 still generates 124 tok/s with prompts beyond 150K tokens. Muse Glimmer 1.5 drops from 58 to 31 tok/s.

| Item | Qwen4 | Glimmer 1.5 |
|---|---:|---:|
| Failed tool calls | 20 of 1,387 | **3 of 903** |
| Replies cut off at the output limit | 7 | **0** |
| VRAM | 41–49 GiB | **26 GiB** |
| Server errors | 0 | 0 |

- **Qwen4-35B-A3B**: interactive development, and reading large codebases or long logs
- **Muse Glimmer 1.5**: work you leave running in the background, machines that need memory for other things, and organizations that cannot easily adopt a Chinese model

If you leave work to an agent, set a timeout on commands with either model. It prevents losses like the `grep` and the wait loop above.

## 7. Conclusion

Comparisons of local LLMs tend to focus on tok/s. For an agent, writing fast and finishing early turned out to be different things. A model that is three times faster and a model that needs less than a third of the tokens reached the same score in the same time. The speed of an MoE and the token efficiency of a dense model both hold up in practice.

The larger point is that there is now a choice. Until now, wanting performance usually meant Qwen, and avoiding Qwen meant giving some of it up. Being able to pick between two developers on the same mini PC, behind the same harness and under the same license matters more than a few points of score. If the supply of one stops, you can switch to the other.

The gap also moves quickly. Drafters, engines and community patches changed the ranking within weeks, on hardware that did not change at all. Open weights and open engines are what make that possible, and we are glad to have a part in it.

The benchmark has homework, too. Both models already reach full marks on T3, T4 and T6, so these tasks no longer tell them apart. We will keep using both models side by side while developing GembaBench v2, which will measure AI-assisted development as well as operations.
