# Patches for the Glimmer 1.5 extension for Gufo

> **Using extension 0.6.1?** Take the seven patches in [v0.6.1/](v0.6.1/README.md) instead. They include updated versions of the three below and add tree speculative decoding. The patches on this page are for 0.6.0.

Three patches for [franzmoca/muse-glimmer-gufo-extension](https://github.com/franzmoca/muse-glimmer-gufo-extension) 0.6.0. They shorten the first read of a long prompt, keep other sessions responsive during that read, and stop a conversation from being reread when the date changes.

**These are unofficial patches.** They are not made or endorsed by the author of the extension. Please do not report problems with a patched build to the extension's repository. The idea behind 0002 is proposed there in [issue #23](https://github.com/franzmoca/muse-glimmer-gufo-extension/issues/23); 0001 and 0003 have not been proposed.

| Patch | What it changes | Effect | Cost |
|---|---|---|---|
| [0001](0001-perf-muse-share-packed-K-V-tiles-among-32-prefill-ro.patch) | Attention kernel: 4-bit K/V tiles are expanded once per 32 prompt rows instead of once per 8 | Reading 512K tokens takes 10% less time | None found. The output is bit-identical |
| [0002](0002-perf-muse-let-other-sessions-decode-after-every-seco.patch) | While other sessions are generating, a full prefill pass yields to them every 2 layers instead of every 4 | Other sessions generate 1.6x faster while a 128K prompt is read | A 1,554-token prompt sent while another session generates starts its answer after 3.98 s instead of 3.46 s |
| [0003](0003-fix-muse-keep-the-date-a-conversation-began-with.patch) | Each conversation keeps the date it began with | No full reread when the date changes | In a conversation that runs past midnight, the model still sees the date of the first day |

How we got here, including the variants that did not work, is described in [PREFILL.md](../PREFILL.md).

## Results

### Reading a long prompt

| Input | Before | After | Change |
|---|---:|---:|---:|
| 32K | 50.8 s | 50.4, 51.0, 51.0 s | none |
| 128K | 261.9 s | 251.3, 251.3, 251.4 s | −4% |
| 254K | 662.2 s | 614.6 s | −7% |
| 512K | 1,909.2 s | 1,715.5 s | −10% |

"After" has all three patches. It was run three times at 32K and 128K, and once at 254K and 512K. Each "before" value is a single run: 32K and 128K on the unpatched 2b067a3, 254K and 512K on extension 0.2.0. At 32K and 128K those two versions took the same time. All three passkeys were found in every run. We did not measure 1M.

### Other sessions during a long read

Three short requests were sent one after another while a long prompt was being read. Only 0002 differs between the rows; the attention kernel is the original one in both.

| Long prompt | Patch 0002 | Generation of the short requests | Longest pause | Time to read the long prompt |
|---|---|---:|---:|---:|
| 128K (3 runs each) | without | 12.8 tok/s | 0.50 s | 303.0 s |
| | with | 20.4 tok/s | 0.35 s | 301.7 s |
| 254K (1 run each) | without | 9.2 tok/s | 0.64 s | 701.2 s |
| | with | 18.6 tok/s | 0.51 s | 687.0 s |

With no other session generating, the read time does not change. For prompts of 429 and 804 tokens, the time to first token did not change either.

### Continuing a conversation

| Situation | Conversation | Time to first token | Tokens reused |
|---|---|---:|---:|
| Date changed, without 0003 | 32K | 50.7 s | 0 |
| Date changed, with 0003 | 32K | 0.25 s | 31,283 |
| Server restarted | 128K | 0.64 s | 127,372 |
| Server restarted and date changed | 128K | 0.68 s | 127,372 |
| Server restarted | 512K | 1.88 s | 511,947 |
| Server restarted and date changed | 512K | 2.11 s | 511,947 |

The restart rows use `--cache-disk` (see below). This table and the previous one were measured on a build with the same changes plus runtime switches for testing. The date was changed with one of those switches, not by changing the system clock.

## Environment

| Item | Details |
|---|---|
| Hardware | GMKtec EVO-X2 (Ryzen AI Max+ 395, 128 GB memory) |
| Engine | Gufo 0.44.0 (6162ae2) |
| Extension | Commit 2b067a3. Release 0.6.0 has the same code; only documentation, benchmark records and the version number differ |
| Model | Muse Glimmer 1.5 30B, Meta's official INT4 weights, with the DFlash-2 drafter |

All 16 tests of the extension passed with the patches on 2b067a3, including the ones the patches add. On v0.6.0 we checked that the patches apply cleanly, but did not build or measure again.

## Applying the patches

```bash
git clone https://github.com/nabe2030/muse-glimmer-1.5-ryzen-ai-max-395
git clone -b v0.6.0 https://github.com/franzmoca/muse-glimmer-gufo-extension
cd muse-glimmer-gufo-extension
git apply --index ../muse-glimmer-1.5-ryzen-ai-max-395/patches/*.patch
```

Then build it as described in the [extension's README](https://github.com/franzmoca/muse-glimmer-gufo-extension#readme). Keep `--index`: patch 0003 adds new files, and `nix build` ignores files that git does not track.

## Server settings

To continue conversations after a restart, the server needs a disk cache. Add these two options:

```bash
gufo serve llm --model <Muse-Glimmer-1.5-30B-INT4> \
  --context 557056 --sessions 4 \
  --speculative dflash2 --dflash-model <Muse-Glimmer-1.5-30B-INT4-assistant> \
  --cache-ram-bytes 8589934592 --reasoning-budget 8192 --min-p 0.05 \
  --cache-disk <DIR> --cache-disk-bytes 34359738368
```

- **`--cache-disk DIR`** keeps the prompt cache on disk. Patch 0003 also stores the conversation dates there, in `muse-glimmer-dates.txt`. Without this option, both are lost when the server stops.
- **`--cache-disk-bytes`** raises the size limit. The default of 8 GiB is too small for long conversations: one 512K conversation took 6.92 GB after three replies. The example allows 32 GiB. When the limit is reached, the oldest entries are removed.
- **The directory holds data derived from your conversations.** On a shared server, restrict access to it.

Patch 0003 recognizes a conversation by its messages up to the first user message. A new conversation gets the current date, so giving the same document to a new conversation on another day still means a full read. If a new conversation starts with exactly the same messages as an older one, the older one takes the new date and is reread once when you return to it.

## License

The extension is MIT licensed, Copyright (c) 2026 Francesco Moca. The patches contain parts of its code and are provided under the same license; see [LICENSE](LICENSE). The Apache-2.0 license at the top of this repository does not apply to this directory.
