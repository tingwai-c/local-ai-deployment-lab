# P1.2 - Benchmark automation and runtime preflight

**Date:** 2027-01-01 (local; raw session IDs use UTC)  
**Historical v1.0 status:** PARTIAL / BLOCKED for formal performance execution. Automation, tokenizer preparation, static tests, dry-run and two minimal quality pilots completed; no formal P1 benchmark or quantization.
Protocol unchanged: [P1.1 methodology](benchmark-methodology.md), [baseline JSON](../configs/baseline-benchmark.json).

## Architecture

- `src/benchmark_inputs.py`: repository-contained paths (reject reparse points and escapes), child-only offline/cache environment, model size and SHA-256 validation, native tokenizer invocation and deterministic prompt freezing.
- `src/benchmark_harness.py`: configuration loading, backend profiles, flag validation, workload schedules, warm-up and cooldown, Windows resource gates, subprocess isolation/timeout and cleanup, native timing parsing, response extraction, sampled process RAM and NVIDIA-SMI telemetry, unique attempt identifiers, JSONL/CSV raw outputs, performance summaries, objective scoring and separate blinded subjective response export. P2 accepts a separately supplied configuration with declared quantization provenance and FP16 lineage; performance compares frozen token IDs against FP16. No quantizer invocation.
- `tests/test_benchmark_harness.py`: offline unit tests against synthetic timing logs, missing counters, controls, exact scoring and schedules. Nine tests passed; no model subprocess launched by unit tests.
- Raw artifacts are in the existing Git-ignored `benchmarks/raw/`; process caches/temp under `cache/p1/` and `cache/tmp/`. No new ignore rule is required.

The performance plan contains 4 warm-ups and 20 formal trials; quality plan contains 48 requests. Dry-run displays schedules and argv flags without launching anything. Launches require the existing model hash/size, pinned runtime version, flag compatibility, resource gates and separate pilot evidence. Formal entry requires explicit authorization and matching successful pilot records; performance also needs both prompt manifests for P2 and all four fixed workload pilot cells to pass. Do not use this entry until a later authorized stage. Failed attempts are retained, no automatic retries. Timeouts use an experiment-owned Windows Job Object; if containment fails, terminate the started process and block further launches. The final code also sets kill-on-job-close (empty job creation was tested after the live pilots). Unexpected process failures stop the session. Abrupt interruption of Python itself may leave an incomplete ledger; preserve it and do not treat it as a completed session.

## Runtime compatibility

Both CPU and CUDA `llama-cli --version` reported 1.2.0-dev build 13368 commit 7b923e60a. Both help outputs support context, threads/batch threads, batch/microbatch, GPU layers/device, KV/operation offload, fit, explicit load mode, F16 KV, Flash Attention, temperature/seed, single-turn, warmup, logging, parallel sequences and token prediction cap. `--load-mode mmap` is the local spelling of the P1.1 mmap/no-mlock choice. No global installs or settings changes.

**Blocker:** both pinned `llama-cli` help outputs lack `--no-conversation`. `llama-completion.exe` supports `--no-conversation`, but substituting it would change the primary executable and measurement boundary. `llama-bench.exe` supports synthetic prompt/gen token workloads and repetitions; its synthetic throughput is not real-text end-to-end CLI latency or quality. Neither tool was used for inference here. The harness rejects raw-performance pilot/formal requests on this build; it does not silently select a chat template, remove the flag, substitute completion/bench, or change the protocol. A prospective protocol revision and matched pilot would be needed to use another executable.

## Native prompt preparation

The original FP16 GGUF matched its expected byte count (3,560,416,288) and SHA-256 before tokenizer preparation and quality pilot. The installed CPU tokenizer was run over every prefix length from 0 through 504 in ordered batches (505 recorded counts). The first exact matches were:

| Workload | Cycle words (plus fixed prefix) | Native token IDs/count | UTF-8 bytes | SHA-256 |
| --- | ---: | ---: | ---: | --- |
| P128-G128 | 120 | 128 | 627 | `1467a6ea4855d68c76d1130d8654d915a9a7f7b6bf92191332ff0a22ffedf729` |
| P512-G128 | 504 | 512 | 2483 | `9a0e6daa50900cffbbbd66852c77de3489b7b5b2e4294f2c337e654ceeb94ec4` |

Both exact selected strings were also tokenized by the CUDA build's native tokenizer with identical IDs. The tool applies its normal special-token handling (no explicit no-BOS override); this is raw tokenizer evidence, NOT actual evaluated CLI input evidence. The frozen UTF-8 prompts, token IDs, checksums and prefix count trace are stored in ignored `benchmarks/raw/p1.2-tokenizer-c442a62988/`. No chat template is added to these texts. The quality pilot applied the native chat template: 44 actual evaluated input tokens on each backend for O01, showing why raw tokenizer length and templated request length must not be conflated.

Requested fixed generated length 128: NOT VERIFIED. The quality pilot set the cap to 128 but stopped naturally; its native generation eval count was 3 on each backend. An eval count is not an authoritative emitted token count. No forced-generation performance pilot was permitted by the CLI compatibility gate, and generated count remains null. The parser accepts a separately identified native completion counter when available; this source has not been validated in a fixed-length live pilot.

## Minimal quality pilots (not P1 formal results)

One existing objective question per backend: O01, “What is 17 + 28? Return only the integer.” Both actual responses: `45`. Both exited 0, no timeout, Job Object active process count zero after completion. Final read-only process inspection found no matching llama-cli/tokenize/bench/completion/server processes. Resource gates and 15-second inter-process cooldown applied. No quality accuracy aggregate was measured.

| Observation | Windows CPU | Windows GPU |
| --- | ---: | ---: |
| Requested context / batch / microbatch | 1024 / 128 / 128 | 1024 / 128 / 128 |
| Effective threads / batch threads | 4 / 4 | 4 / 4 |
| Actual offloaded layers | 0/29 | 29/29 |
| Actual evaluated prompt tokens | 44 | 44 |
| Native generation eval count | 3 | 3 |
| Actual emitted token count | NOT VERIFIED | NOT VERIFIED |
| Prompt processing tokens/s | 100.83 | 296.71 |
| Generation tokens/s | 10.90 | 69.56 |
| End-to-end wall ms | 2256.94 | 2508.24 |
| Load/initialize ms (timestamped marker interval) | 953.50 | 1560.82 |
| Peak sampled working set MiB | 3063.95 | 3646.00 |
| Peak sampled private bytes MiB | 182.65 | 4105.45 |
| Peak sampled device VRAM MiB | 1183 | 4290 |
| Increase vs idle median MiB | 0 | 3107 |
| Device power mean W (sampled interval) | 18.59 | 22.22 |
| Device energy J (covered interval) | 38.09 | 51.03 |
| Power interval coverage s | 2.05 | 2.30 |
| Exit code / cleanup | 0 / PASS | 0 / PASS |

Runtime logs confirm F16 K/V, CPU KV buffer or CUDA0 KV buffer as appropriate, temperature 0, one sequence, mmap, internal warm-up, flash attention disabled and a loopback-only transient listener. The seed 42, no-op/op offload, fit off and generation cap were supplied as accepted arguments; not every internal setting has an independent effective-value log. GPU had CUDA0 model/KV/compute buffers with CPU-mapped components remaining. The log printed flash attention as `disabled`, not `off`. The initial automated rows were marked FAIL because of a parser alias bug despite successful inference; original rows are retained unchanged. After correcting parsing and adding more control evidence checks, an offline review of the same raw logs confirmed all 12 checked controls on both backends. See `offline-parser-review.json` in the pilot directory `benchmarks/raw/20270102T034303Z-1.0.0-pilot-e7b7f4fb/`. This was not a second inference run, and it does not retroactively provide a fresh PASS pilot ledger for the formal execution gate.

Raw records, stdout/stderr binary captures, runtime logs, preflight snapshots, telemetry, manifest and CSV remain ignored. Runtime file hashes were recorded for all shipped DLLs, not an independently enumerated loaded-module inventory. The two pilot measurements are illustrative observations only, not comparable estimates of formal speed or latency.

## Measurement limitations

- TTFT is NOT VERIFIED: no trustworthy first emitted token-event timestamp was established. TTFV and last visible-response latency are also null because the file-based capture did not establish streaming flush timing; wall-clock latency is directly measured from process launch request to observed exit. Load/initialize is the log timestamp interval from server loading model to model loaded, includes initialization/warmup, not pure disk-read duration.
- CPU RAM data comes from Windows process working set and private bytes. GPU VRAM and power are device-wide NVIDIA-SMI readings (even during CPU trials), not per-process or whole-system measurements. Sampled peak is not instantaneous peak. GPU energy/mean power integrate numeric adjacent readings only over covered intervals; sample timestamps are host observation times, not hardware sensor clocks. CPU package/wall power is NOT VERIFIED. No new measurement software installed.
- Explicit protocol controls, quality objective scoring, blind-review export and performance statistics are implemented; only the parser/dry-run and two minimal quality requests have been tested. Manual subjective ratings, matched P2 runs, full formal scheduling, comparative summaries and robust interruption/recovery remain unvalidated. Human subjective rating aggregation and a tokenizer/template equivalence check for P2 quality remain future implementation/validation work. No claim of fully qualified formal automation.
- No independent proof of emitted fixed 128 tokens, raw-mode evaluated token counts, or cross-backend bitwise determinism. Reference prompt data is raw tokenizer preparation evidence only.
- Potential transient WSL/Windows internal writes were not audited via a full-system snapshot; no intentional or observed external writes, no WSL/Docker activation, no admin, no installations, no driver or power configuration modifications. No commit or push.

## Read-only/static commands and execution boundary

From the authorized repository root:

```powershell
.\.venv\Scripts\python.exe -I -B tests/test_benchmark_harness.py
.\.venv\Scripts\python.exe -B src/benchmark_harness.py dry-run --track performance
.\.venv\Scripts\python.exe -B src/benchmark_harness.py dry-run --track quality
```

`inspect` launches only help/version tools and writes ignored compatibility evidence. `prepare` rechecks model identity and materializes native prompts (tokenization only) in a new ignored session. `pilot --track quality` is a two-request diagnostic, not a formal benchmark. Do not run further pilots or `run` without explicit authorization. The existing P1.1 protocol is unchanged. Recommended next decision: approve a versioned method change to use the raw completion executable, or revise the workload to account explicitly for the native chat template, followed by new matched preflight. Neither alternative has been selected.

## Validation summary

| Check | Status |
| --- | --- |
| Project-local harness, config loading, unit tests, dry-run schedules | PASS |
| Pinned versions and quality flags | PASS |
| P1.1 raw CLI flag compatibility | FAIL (missing --no-conversation) |
| Native 128/512 tokenizer IDs and frozen text hashes | PASS |
| Actual evaluated 128/512 raw performance input and 128 generated tokens | NOT VERIFIED |
| Two minimal quality pilot inference/exit/offloading | PASS (manual log review; original parser FAIL preserved) |
| Final corrected parser offline control review | PASS |
| Full formal execution, P2 model variants, actual TTFT, CPU/wall power | NOT VERIFIED |
| Cleanup, ignored raw artifacts, repository path restrictions | PASS for observed session |

P1.2 is not an unconditional PASS. Formal performance remains blocked pending a documented protocol decision.

## P1.2 continuation — protocol v1.1.0, raw completion pilot (2027-01-01 local)

**Current status: PARTIAL PASS / resource-gated.** The original v1.0.0 compatibility blocker is resolved by the explicit user-approved protocol revision. The four-cell v1.1 pilot session was initiated but stopped at the resource gate before either 512-token inference process launched. No full P1.3/P1.4 experiment, formal repetition, quantization, software installation, or system setting change occurred.

### Approved revision and implementation

- Performance uses Windows native `llama-completion.exe` from the existing b13368 CPU/CUDA directories. Quality continues to use `llama-cli.exe` with the original conversational configuration, normal EOS and 128-token cap; no new quality model requests were executed in this continuation.
- Updated [methodology](benchmark-methodology.md) and [JSON](../configs/baseline-benchmark.json) to v1.1.0 with explicit revision history. The FP16 artifact, original model lineage, b13368 commit, backends, 128/512 input lengths, 128 generation length, five repetitions, four warm-ups, 48 quality requests, all original control settings, resource gates, and scoring remain unchanged. The performance executable now explicitly receives `--no-conversation --ignore-eos --verbose-prompt --no-escape` (literal text and native token listing; ignore EOS only on the performance track). A separate `llama-bench` synthetic workload remains outside this protocol.
- Both selected completion/CLI executables on each backend reported the pinned build/version and supported their respective exact flags. Read-only help and version evidence is in `benchmarks/raw/20270102T035128Z-1.1.0-inspect-b1587226/`.
- `benchmark_harness.py` now routes executable, version check, artifact hash, flags, parser and pilot evidence separately by track. The completion parser checks native prompt IDs/count against the frozen IDs, the native prompt-eval count, complete generation-budget countdown, sequential n_past progression, native sampler accept count, separately reported generation eval count and negative EOG logit biases. No generated count is inferred from requested cap or re-tokenized text. The formal gate requires all four valid matching pilot cells. Offline review mode writes a new derived ledger with source hashes and original status preserved; no model launches or overwrite. Unit tests include wrong IDs, incomplete countdown, missing EOS evidence and cross-track flag checks.
- `benchmark_inputs.py` reproduces the original first-match text from version-controlled prefix/cycle and word counts, validates its exact byte SHA-256 and canonical JSON token-ID SHA-256 using both installed native tokenizers, and writes a new manifest. The previous exhaustive search and files are unchanged. New manifest: `benchmarks/raw/20270102T035125Z-1.1.0-tokenizer-a93b46a6/prompts.json`. Both 128 and 512 raw tokenizer counts and CPU/CUDA ID equality PASS. Reproduction does not itself establish the 512 actual runtime evaluated count.

### Revised performance pilot evidence

Session: `benchmarks/raw/20270102T035154Z-1.1.0-pilot-performance-d0d62b1d/`. The original `trials.jsonl` and `trials.csv` preserve the initial NOT_VERIFIED statuses produced before completion-specific interpretation was implemented. `reviewed-trials-140264be.jsonl` records a separate offline parser review of the same raw logs, retaining original status and source hashes. No pilot was repeated for the parser correction. Previous v1.0 quality pilot FAIL rows and `offline-parser-review.json` remain unchanged.

| Backend | Workload | Actual evaluated prompt tokens | Actual sampled/generated tokens | Native generation eval runs | Layer offload | Exit / cleanup | Reviewed status |
| --- | --- | ---: | ---: | ---: | --- | --- | --- |
| Windows CPU | P128-G128 | 128 | 128 | 127 | 0/29 | 0 / PASS | PASS |
| Windows GPU | P128-G128 | 128 | 128 | 127 | 29/29 | 0 / PASS | PASS |
| Windows CPU | P512-G128 | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | Not launched | ABORTED |
| Windows GPU | P512-G128 | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | Not launched | ABORTED |

For each completed run, the native verbose prompt lists exactly the 128 frozen IDs in order and reports 128 prompt-eval tokens. Model metadata and runtime log show automatic BOS disabled (add_bos: 0); no chat-template tokens were inserted. Native `n_remain` records each decrement from 127 through 0 and the corresponding `n_past` values progress from 128 through 255. The native sampler accept count is 256 (= 128 prompt + 128 sampled tokens); the native prompt/generation eval counts are 128 and 127. The final sampled token has no subsequent decoding step, so 127 eval runs is not a 127-token output. All six runtime-listed EOG tokens (including the model EOS) have negative infinity logit bias. The complete native countdown and independent counters establish 128 generated tokens, without retokenizing visible text. Both processes exited 0 with verified job cleanup. Native context, batch, microbatch, flash attention disabled, 4/4 threads, single sequence, F16 KV and correct KV device, temperature 0, warm-up, and mmap were verified. Seed 42 was passed; the native sampler log prints 4294967295 and a greedy sampler chain, not seed 42 as an effective random seed; temperature-zero greedy behavior is verified, effective RNG seed is NOT VERIFIED. No listener line was present in the completion logs; no residual processes were found.

### Timing and resource observations (pilot only)

| Metric | CPU P128-G128 | GPU P128-G128 |
| --- | ---: | ---: |
| Prompt processing (tokens/s) | 105.59 | 837.42 |
| Generation (tokens/s, native 127 eval runs) | 11.23 | 82.06 |
| Wall time (ms) | 13791.55 | 3977.66 |
| Native completion load time (ms) | 833.03 | 1554.79 |
| Peak sampled working set (MiB) | 3068.71 | 3636.86 |
| Peak sampled private bytes (MiB) | 241.30 | 4157.55 |
| Peak GPU device VRAM used (MiB) | 1198 | 4504 |
| Increase vs idle median (MiB) | 0 | 3306 |
| GPU device mean power (W, sampled interval) | 19.36 | 45.76 |
| GPU device energy (J, covered interval) | 264.21 | 177.84 |
| Covered power interval (s) | 13.65 | 3.89 |

Native completion load time is its own reported metric; the v1.0 CLI loading-to-initialized marker interval is not available in completion and remains NOT VERIFIED. Native throughput uses its own eval denominator, not generated sample count divided by wall time. True TTFT, TTFV, last-visible-response latency, CPU package power, process-specific power and whole-system power remain NOT VERIFIED. GPU device readings during CPU inference are not CPU or process power; power integration covers only usable sampled intervals. All observations are pilot evidence, not formal benchmarks.

### Resource gate interruption

The 512-token CPU preflight exceeded the unchanged 30% mean GPU-utilization entry gate (last five-second observation 40.65%; CPU 6.28%, available RAM 17.07 GiB, GPU 47 C, free VRAM 6694 MiB, on AC). The wait limit was reached. Per the protocol the session stopped; the 512-token GPU row was also aborted without starting. No gate adjustment, unrelated process termination, OS/driver modification or automatic retry. Both 512 native tokenizer counts remain verified, but actual evaluation, generation, offload, timing and cleanup of an inference process cannot be claimed for unlaunched trials. A new complete pilot session with separate ID requires explicit authorization after the host is idle; retain this session as partial evidence and do not pool or fill its missing rows.

### Current validation

| Check | Status |
| --- | --- |
| Explicit protocol/tool revision and flags | PASS |
| Native reconstruction and IDs (both raw lengths, both tokenizers) | PASS |
| 128-token actual input/output counts, BOS/EOS, CPU/GPU backend and cleanup | PASS (offline review of two completed pilots) |
| 512-token actual runtime pilot (both backends) | NOT VERIFIED (both aborted before launch) |
| Resource gate protection | PASS (blocked as designed) |
| Automated tests (11), dry-run schedules, pilot/formal separation | PASS |
| Exact TTFT/TTFV, CPU/process/whole-system power | NOT VERIFIED |
| Formal P1.3/P1.4, P2 quantization | NOT VERIFIED (not executed) |

The performance track remains blocked from formal execution by incomplete four-cell pilot validation. The previous quality pilot history remains valid as historical evidence, but v1.1 formal quality entry still requires matching v1.1 quality pilot evidence. No software or dependency changes, settings changes, administrator access, other-project changes, commits/push, or intentional/observed external writes; no full-system snapshot comparison. All new raw artifacts remain Git-ignored.


## P1.2 final performance pilot validation - protocol v1.1.0 (2027-01-01 local)

**PASS: all four performance pilot cells completed in one newly authorized session.** This section supersedes the preceding partial status for performance validation only; the earlier failed and blocked records remain intact. No formal performance or quality requests were launched, and no pilot from a prior session was pooled into these results.

Session: `benchmarks/raw/20270102T040335Z-1.1.0-pilot-performance-6885b003/` (UTC-stamped ID). Harness exit code: 0. Exact command from the repository root:

```powershell
.\.venv\Scripts\python.exe -B src/benchmark_harness.py pilot --track performance --prompt-manifest benchmarks/raw/20270102T035125Z-1.1.0-tokenizer-a93b46a6/prompts.json
```

Configuration SHA-256: `d85d72c14fabeae0fb4609117c5872637c9eb9b6ab1267a6d1ccc8a0e7f130e4`. Frozen prompt manifest file SHA-256: `391de6e5bf355f7fd17d632e747221c0b11364c3fb2bff86e33fea7d3de81a69`. The FP16 model SHA-256 matched `fc89e330deb3fd8fa560f1c0f35a1e2b8da96d59e13445559ed190307a6f5649`; size 3,560,416,288 bytes. Both backends used the pinned b13368 runtime and unchanged controls. Each pilot row is repetition 1, attempt 1, warmup false; the runtime warm-up control passed. The formal five-repetition schedule is unchanged and was not run.

| Backend | Workload | Actual prompt | Actual generated | Native eval runs | Sampler accepts | Offloaded layers | Exit | Cleanup | Status |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | --- | --- |
| CPU | P128-G128 | 128 | 128 | 127 | 256 | 0/29 | 0 | PASS | PASS |
| GPU | P128-G128 | 128 | 128 | 127 | 256 | 29/29 | 0 | PASS | PASS |
| CPU | P512-G128 | 512 | 128 | 127 | 640 | 0/29 | 0 | PASS | PASS |
| GPU | P512-G128 | 512 | 128 | 127 | 640 | 29/29 | 0 | PASS | PASS |

All recorded controls passed; no timeout. Native prompt IDs matched the frozen text, BOS addition was disabled, and there was no conversation/template overhead. Generation budget countdown 127 through 0, sampler counts, native n_past and EOG negative biases confirm the actual 128 sampled tokens in each trial. The 127 generation eval runs exclude the final sampled token's subsequent decode; they are the denominator of native generation throughput. Temperature-zero greedy sampling passed; the effective RNG seed remains NOT VERIFIED (the requested seed 42 was passed, but native logs report 4294967295).

| Pilot observation | CPU P128 | GPU P128 | CPU P512 | GPU P512 |
| --- | ---: | ---: | ---: | ---: |
| Prompt processing (tokens/s) | 105.25 | 992.10 | 105.14 | 2648.23 |
| Generation (tokens/s) | 11.29 | 84.05 | 11.12 | 84.93 |
| Wall time (ms) | 13763.71 | 3869.53 | 17568.16 | 3929.40 |
| Native completion load (ms) | 846.41 | 1543.09 | 825.01 | 1523.26 |
| Peak sampled process working set (MiB) | 3068.46 | 3636.57 | 3068.92 | 3649.80 |
| Peak sampled device VRAM (MiB) | 1221 | 4490 | 1249 | 4485 |
| Device VRAM delta from idle median (MiB) | -1 | 3230 | 34 | 3271 |
| Entry mean CPU utilization (%) | 6.23 | 4.89 | 5.81 | 4.94 |
| Entry mean GPU utilization (%) | 18.47 | 17.94 | 24.24 | 18.00 |
| Entry maximum GPU temperature (C) | 51 | 53 | 45 | 52 |
| Entry minimum free VRAM (MiB) | 6670 | 6632 | 6677 | 6678 |
| Entry available RAM (GiB) | 17.12 | 17.02 | 17.12 | 17.22 |

All four resource gates accepted on AC power with approximately 798.86 GiB free disk. The interval from each prior trial finish to the next start was 20.11, 85.87 and 20.12 seconds respectively (includes cooldown and resource checks; minimum required cooldown 15 seconds). No threshold was reduced. No inference retries were performed. GPU VRAM measurements are device-level, not per-process allocations; the small negative CPU delta reflects sampling and idle-device variation. Sampled GPU power and covered-interval energy are retained in the raw ledger and must only be interpreted as device-level measurements. True TTFT/TTFV, response-only latency, CLI-style load-to-initialized timing, CPU package, process-specific and whole-system power remain NOT VERIFIED. These single-repetition observations are not formal benchmark statistics or a quality evaluation.

Raw `trials.jsonl`, `trials.csv`, manifest, runtime logs, stdout/stderr and telemetry are separate from formal data and ignored by Git. Each of the four trial ledgers has cleanup verified; post-session process inspection found zero residual llama CLI, completion, server, bench, tokenizer or quantizer processes. The model remains Git-ignored. No new dependencies, quantization, system/driver settings changes, administrator access, commit/push, or intentional/observed external project writes; no full-system snapshot comparison was undertaken.

**Validation conclusion:** four-cell v1.1.0 performance pilot PASS; the P1.2 authorized performance validation is complete. Formal P1.3/P1.4 results are NOT VERIFIED (not executed). Matching v1.1.0 quality pilot evidence remains a separate prerequisite for formal quality entry; the earlier quality pilot is historical evidence only. No P2 model was created or tested.
