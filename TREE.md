# Muse Glimmer 1.5 on Gufo: 26% faster generation with tree speculative decoding

In [our previous article](PREFILL.md) we worked on the weak point of Muse Glimmer 1.5 (30B), reading long inputs. This time it is generation. We added tree speculative decoding to the inference engine Gufo on the EVO-X2 (AMD Ryzen AI Max+ 395).

> Japanese version (Qiita): https://qiita.com/nabe2030/items/0e73d129983135e2ab19

> Follow-up (December 26, 2026): how this build compares with the latest Qwen4 setup on server-operations tasks is in [QWEN4.md](QWEN4.md).

It started when we looked at what the drafter, the small model that guesses ahead, actually returns. It proposes many candidates every time, but only one path through them was ever used. If the rest could be used as well, the same amount of computation should take us further.

## TL;DR

- **Generation is 26% faster.** Across three topics (server operations, code and Japanese prose), it went from 37.5 to 47.2 tok/s for a single user (c=1).
- **The replies do not change.** With the same seed, every reply on the three topics and on ShareGPT was identical before and after. There is no coarser quantization and no looser acceptance.
- **The GPU time per step barely grows.** On the Ryzen AI Max+ 395, verifying 1 token takes 66.2 ms and verifying 16 takes 69.6 ms. We fill that nearly free room with the likeliest candidates.
- **The gain shrinks with concurrency.** On ShareGPT it is +29% at c=1, +16% at c=2 and +7% at c=4.
- **The patches are in [`patches/v0.6.1/`](patches/v0.6.1/README.md).** Apply them to the Gufo extension and build it to try them.

## 1. Test environment

| Item | Details |
|---|---|
| Hardware | GMKtec EVO-X2 (Ryzen AI Max+ 395, 128 GB memory with 96 GiB assigned to the GPU) |
| Power mode | Balanced (about 85 W) |
| Engine | Gufo 0.44.0 |
| Extension | [muse-glimmer-gufo-extension](https://github.com/franzmoca/muse-glimmer-gufo-extension) 0.6.1 with our seven patches |
| Model | Meta's official INT4 weights (safetensors) and the official DFlash-2 drafter |
| Sampling | temperature 1.0, top_p 0.95, top_k 64, min_p 0.05, reasoning high |

Both sides of every comparison are the same build. A startup option switches between trees and chains.

## 2. Speculative decoding

An LLM normally writes one token at a time, and reads all of its weights from memory for each one. For a dense 30B model, that memory transfer is the bottleneck rather than the arithmetic. In [our earlier measurement](GUFO.md), Gufo without speculative decoding reached 14.6 tok/s at c=1.

Speculative decoding makes use of that wait.

1. **Draft**: a small model, the drafter, guesses several tokens ahead.
2. **Verify**: the main model computes all the guessed tokens in one pass.
3. **Accept or reject**: guesses are kept as long as they match the tokens the main model selects. Everything after the first miss is dropped.

Only tokens selected by the main model end up in the reply, so a wrong guess never lowers its quality.

One pass reads the weights once, no matter how many tokens it verifies. On the EVO-X2, going from 1 to 16 verified tokens takes the main model from 66.2 to 69.6 ms, just 5% more. In other words, **up to 16 tokens, not verifying is the waste**.

## 3. From a chain to a tree

The question is what to put in those 16 places.

![Fig. 1](figures/tree_fig1_chain_vs_tree.png)

The extension used a **chain**, one candidate after another. A single miss wastes everything behind it. Since tokens far down the chain are unlikely to survive, it often stopped at 4 to 8 tokens.

A **tree** spends the same number of tokens on branches. If "was" is rejected but a branch for "today" is there, decoding continues along it.

Trees are not a new idea. They have been used in many studies since [SpecInfer](https://arxiv.org/abs/2305.09781). They also suit DFlash drafters: [DDTree](https://arxiv.org/abs/2604.12989) shows how to build a tree from a single DFlash pass, taking the most probable candidates first.

The reason is that a DFlash drafter predicts several positions at once instead of one token at a time. DFlash-2 returns 16 candidates for each of the next 15 positions. The chain picked one path through them and threw the rest away. **The material for a tree was there all along**, and the drafter does not have to run any more often.

Our implementation builds the tree like this:

- Starting from the last final token, it keeps adding the candidate most likely to be reached and accepted.
- It does not take the drafter's scores at face value. It keeps correcting them with the candidates that were actually accepted or rejected.
- It stops at the size with the most expected tokens per millisecond, with at most 16 tokens per request.

Building the tree runs on the CPU and takes 0.04 ms per step.

## 4. Tree attention

To verify a tree in one pass, each token must see only its own ancestors. This is called tree attention. "today" must not see "was", which is on another branch.

The usual way is to hide the other branches with a mask. That is correct in principle, but we added one more requirement: **the result must be bit-identical to generating one token at a time**.

The difficulty is floating-point addition. Adding the same numbers in a different order can change the last digits.

![Fig. 2](figures/tree_fig2_attention.png)

The GPU kernel processes K/V in blocks of 16, and the place within the block decides the order of the additions. In a tree, other branches sit between the ancestors. If they are only hidden, the ancestors stay at shifted places and are added in a different order.

So we wrote a kernel that gathers the K/V around the start of the tree at the positions they would normally have, and then computes as before. Values, positions and the order of additions are all the same as with one token at a time. Everything before the tree is shared by all of its tokens and is still computed together.

For 16 tokens, this adds 0.3 ms per pass at a depth of 2K tokens and 2.4 ms at 133K, including the time to build the tree and to move the K/V of the accepted path.

### Checking that the output is the same

Before measuring speed, we checked that nothing changes.

| Check | Amount | Differences |
|---|---:|---:|
| Logits of tree tokens, compared with one token at a time | 4,622 tokens | 0 |
| Logits with several requests in one pass | 2,481 tokens | 0 |
| Replies on the three topics | 69 replies, about 100,000 tokens | 0 |
| ShareGPT replies at c=1, 2 and 4 | 200 replies each | 0 |
| Continued, rewound, interrupted and restored sessions | 20 replies each | 0 |

The replies were compared between chain and tree with fixed seeds.

## 5. Results

### One request (c=1)

![Fig. 3](figures/tree_fig3_speed_c1.png)

| Topic (tok/s) | Chain | Tree | Change |
|---|---:|---:|---:|
| **All** | 37.5 | **47.2** | **+26%** |
| Server operations (53 replies) | 39.5 | 47.8 | +21% |
| Code (8 replies) | 37.2 | 48.1 | +29% |
| Japanese prose (8 replies) | 36.2 | 45.7 | +26% |

Every topic gained more than 20%, and it is clear where the gain comes from.

| Per step | Chain | Tree | Change |
|---|---:|---:|---:|
| Tokens generated | 3.05 | 4.01 | +31% |
| Time | 81.5 ms | 85.0 ms | +4% |

Each step takes 4% longer and advances 31% further. With trees, most steps verify the full 16 tokens. Power stays at about 85 W either way, so by calculation each token takes about 21% less energy.

At long context the gain is somewhat smaller. Generation after a 35K input went from 44.1 to 52.4 tok/s (+19%), and after a 133K input from 36.4 to 41.6 tok/s (+14%), because each step takes longer at depth. Reading the input takes the same time as before.

### Concurrent requests

![Fig. 4](figures/tree_fig4_concurrency.png)

| Concurrency | Typical use | Chain | Tree | Change |
|---|---|---:|---:|---:|
| c=1 | one user | 31.2 | **40.1** | **+29%** |
| c=2 | main agent + 1 subagent | 52.0 | 60.1 | +16% |
| c=4 | several subagents | 77.4 | 82.9 | +7% |

These are total tok/s over 200 ShareGPT prompts, including the time to read the prompts. The tree was not slower than the chain at any of these levels.

## 6. Why the gain shrinks with concurrency

The +7% at c=4 is half of what we had expected (about +15%). The reason lies in the nearly free room for verification.

![Fig. 5](figures/tree_fig5_verify_cost.png)

The time stays almost flat only up to 16 tokens. The 17th adds about 20 ms. And those 16 tokens are **the total of all requests** being processed together.

At c=1 a single request gets all 16. At c=4 they are shared by four. Going past 16 is possible, but it costs so much time that it is usually not worth it. In steps where all four requests were generating, 72% stopped at a total of 16, and each request got about 5 on average. That leaves little room to branch: more than half of the drafts were a single path, the same shape as a chain.

We had assumed 8 tokens per request. An estimate made for one request does not simply carry over to several, which was a useful lesson.

## 7. Conclusion

This speedup did not come from new computation but from picking up what was being thrown away. The drafter had been offering 16 candidates per position all along, and the GPU had room for 16 tokens per pass. The tree connects the two. In our work on prefill, too, what helped was removing wasted computation. On a mini PC with limited power and memory bandwidth, looking for what is not fully used seems to be the shortest way forward.

The effort went less into speed than into keeping the output unchanged. Allowing approximations would have made it much simpler. We insisted on bit-identical results because then there is no need to measure the quality of the replies again, and because any difference at all points to a bug. The requirement that protects quality doubled as a test.

A dense 30B model that ran at 14.6 tok/s without speculative decoding now exceeds 40 tok/s on a small mini PC. When you run an agent on your own machine, the speed at c=1 is the time you spend waiting, and that is where this change helps most.
