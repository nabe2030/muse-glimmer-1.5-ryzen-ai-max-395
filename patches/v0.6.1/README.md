# Patches for extension 0.6.1

Seven patches for [franzmoca/muse-glimmer-gufo-extension](https://github.com/franzmoca/muse-glimmer-gufo-extension) 0.6.1. The new part is tree speculative decoding, which makes generation about 26% faster for a single user without changing the output. The article is [TREE.md](../../TREE.md).

**These are unofficial patches.** They are not made or endorsed by the author of the extension. Please do not report problems with a patched build to the extension's repository.

| Patch | What it changes | Effect |
|---|---|---|
| [0001](0001-perf-muse-share-packed-K-V-tiles-among-32-prefill-ro.patch) | 4-bit K/V tiles are expanded once per 32 prompt rows | Faster reading of long prompts. As for 0.6.0 |
| [0002](0002-perf-muse-let-other-sessions-decode-after-every-seco.patch) | A prefill pass yields to generating sessions every 2 layers | Other sessions stay responsive during a long read. As for 0.6.0 |
| [0003](0003-fix-muse-keep-the-date-a-conversation-began-with.patch) | Each conversation keeps the date it began with | No full reread when the date changes. Reworked for 0.6.1 |
| [0004](0004-perf-muse-compute-only-the-last-rows-of-a-prefill-s.patch) | The last layer skips prompt rows whose output is not needed | With 0005: reading takes 2.3% less time at 32K, 3.6% less at 128K |
| [0005](0005-perf-muse-interleave-the-attention-weights-with-byte.patch) | Attention weights are interleaved with byte permutations | See 0004 |
| [0006](0006-perf-muse-evaluate-a-tree-of-drafts-with-the-bits-of.patch) | Kernels that verify a tree of drafts, bit-identical to one token at a time | Needed by 0007. Changes nothing by itself |
| [0007](0007-perf-muse-draft-trees-instead-of-one-chain.patch) | The drafter's candidates form a tree instead of a chain | 26% faster generation at c=1 |

None of them changes the numbers the model computes. The only change to its input is the date that 0003 keeps. The effects and costs of 0001 to 0003 are described in [the README for 0.6.0](../README.md).

## Results

Generation, chain vs. tree on the same build:

| Condition (tok/s) | Chain | Tree | Change |
|---|---:|---:|---:|
| Three topics, c=1 | 37.5 | 47.2 | +26% |
| 200 ShareGPT prompts, c=1 | 31.2 | 40.1 | +29% |
| 200 ShareGPT prompts, c=2 | 52.0 | 60.1 | +16% |
| 200 ShareGPT prompts, c=4 | 77.4 | 82.9 | +7% |

Reading a long prompt, without the tree patches:

| Input | 0.6.1 with 0001–0003 | with 0001–0005 | Change |
|---|---:|---:|---:|
| 32K (2 runs each) | 50.5, 50.6 s | 49.4, 49.4 s | −2.3% |
| 128K (2 runs each) | 250.5, 250.8 s | 241.8, 241.7 s | −3.6% |

A single 512K read took 1,610.8 s with 0001–0005. The three patches for 0.6.0 took 1,715.5 s, also in a single run.

## Limits

- Trees work with Meta's INT4 weights only. GGUF models keep using chains.
- We did not measure more than 4 concurrent requests.
- Image input was covered only by the extension's tests.

## Environment

GMKtec EVO-X2 (Ryzen AI Max+ 395, 128 GB memory, Balanced power mode), Gufo 0.44.0 (6162ae2), extension 0.6.1 (d130811), Muse Glimmer 1.5 30B with Meta's official INT4 weights and the DFlash-2 drafter. All 16 tests of the extension passed, including the ones the patches add.

## Applying the patches

```bash
git clone https://github.com/nabe2030/muse-glimmer-1.5-ryzen-ai-max-395
git clone -b v0.6.1 https://github.com/franzmoca/muse-glimmer-gufo-extension
cd muse-glimmer-gufo-extension
git apply --index ../muse-glimmer-1.5-ryzen-ai-max-395/patches/v0.6.1/*.patch
```

Do not combine them with the patches for 0.6.0 in the parent directory. Then build the extension as described in [its README](https://github.com/franzmoca/muse-glimmer-gufo-extension#readme). Keep `--index`: `nix build` ignores new files that git does not track.

Trees are on by default when the drafter is used. To go back to chains, start the server with `--draft-tree=false`. The replies are the same either way. The other server settings are in [the README for 0.6.0](../README.md#server-settings).

## Credits and license

- The extension is MIT licensed, Copyright (c) 2026 Francesco Moca. The patches contain parts of its code.
- 0004 and 0005 are adapted from `gfx1151-tail.patch` and `gfx1151-wave.patch` in [LeoStehlik/skeptikal-strata](https://github.com/LeoStehlik/skeptikal-strata) (tag `skeptikal-techie-v0.2.34-glimmer-1.5-gfx1151-r3`), MIT licensed, Copyright (c) 2026 Niko1221 and the Strata contributors.
- Building a draft tree from a block diffusion drafter, most probable candidates first, was described earlier in [DDTree](https://arxiv.org/abs/2604.12989). 0006 and 0007 do not use its code.

The patches are provided under the same MIT license; see [LICENSE](LICENSE). The Apache-2.0 license at the top of this repository does not apply to this directory.
