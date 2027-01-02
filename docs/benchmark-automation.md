# P1.2 - Benchmark automation and runtime preflight

**Date:** 2027-01-01 (local; raw session IDs use UTC)  
**Status:** PARTIAL / BLOCKED for formal performance execution. Automation, tokenizer preparation, static tests, dry-run and two minimal quality pilots completed; no formal P1 benchmark or quantization.  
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
