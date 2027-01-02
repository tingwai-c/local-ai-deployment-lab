# P2.3 - Quantized model inference validation (initial and complete campaigns)

**Final status (2027-01-02): COMPLETE / PASS.** Following separate explicit authorization after background GPU load was reduced, a new independent campaign passed all 24 planned pilot requests (12 performance, 12 quality), including all three precisions and both backends. The previous partial campaign is retained unchanged and excluded from the new results. No formal benchmark or formal quality evaluation was executed. See the complete campaign below and [sanitized pilot manifest](../results/approved/quantized-inference-pilot.json).

## Historical first authorized campaign (preserved)

**Date:** 2027-01-02. **Status: INCOMPLETE / resource gate blocked.** Two of the 24 scheduled pilot requests were launched and passed. Twenty-two were not launched. No inference runtime failure was observed in the two launched requests; the next resource preflight failed. Do not treat this incomplete campaign as approval for formal performance or quality experiments.

## 1. Provenance and read-only prechecks

The [P2 methodology](quantization-methodology.md), [P2.2 accepted model manifest](../results/approved/quantization-models.json), [P1 methodology](benchmark-methodology.md) v1.1.1, pinned protocol config and FP16 baseline were used without changes. The original FP16 and all three accepted quantized files were SHA-256 checked before and after the campaign, and all matched. The three local variant configuration files passed the existing immutable section/provenance guard. Fresh GGUF metadata inspection confirmed tokenizer and chat template metadata equal to the FP16 source across all candidates. Runtime `b13368`, commit `7b923e60af99239b876f33c192b736623ab573cf`: CPU/CUDA CLI and completion version/required flag checks, executable and adjacent DLL inventory hashes match P1; both native tokenizer hashes match the FP16 reference. Actual loaded DLL enumeration remains NOT VERIFIED.

| Check | Q8_0 | Q5_K_M | Q4_K_M |
| --- | --- | --- | --- |
| Model SHA-256 and accepted artifact identity | PASS | PASS | PASS |
| Local protocol configuration and model provenance | PASS | PASS | PASS |
| Tokenizer/chat-template metadata equivalence | PASS | PASS | PASS |
| Native CPU and CUDA tokenizer input IDs; P128, P512 | PASS | PASS | PASS |
| CPU/CUDA runtime identity and flags | PASS | PASS | PASS |

All three independently prepared native prompt manifests match the frozen FP16 reference exactly in UTF-8 text SHA-256 and token IDs (128/512 incl. special token handling). Tokenizer-only preparation is not a model-generation request. The reference prompt manifest hash is `391de6e5bf355f7fd17d632e747221c0b11364c3fb2bff86e33fea7d3de81a69`. Variant config hashes: Q8_0 `ebc739396eac26c280a169d750fe8f54772404be29bcc77944d635ff561946ad`, Q5_K_M `eb607ae7b991455267e78f6b06cde3888d9f5f374c99ca87fd298440161c377e`, Q4_K_M `d7b0c07abe59b3c62e829848f1771b8e5cb9741c7a40e3cad17833fa69fcda29`.

## 2. Execution and failure policy

Campaign ID `20270102T100143Z-1.1.1-p2.3-pilot-campaign-e774470f`. The P2.3-only orchestrator `src/p2_pilot_validation.py` uses the existing harness functions for dry-run schedule/flags, runtime inspection, native tokenizer preparation and sequential pilot generation. It does not invoke the formal entry point. It retains separate model/track sessions, uses the precise P1 schedules and inserts the same >=15 s cooldown between sessions as within a session. It stops the campaign after any invalid session and records unlaunched sessions. A limited harness guard for non-FP16 pilots now stops on an invalid performance pilot as well as an invalid quality pilot and requires positive sampled device VRAM evidence in addition to native GPU offload logs. This implements P2's existing validation/failure requirements; it does not change P1 settings, scoring, metric definitions, reference data, schedule or protocol v1.1.1. The 28 existing tests passed before execution; no additional dependencies.

The two launched trials used raw `llama-completion.exe` (single stream, offline, 1024 ctx, 4 CPU/batch threads, 128 batch/microbatch, F16 KV, flash off, mmap, temperature 0, requested seed 42, normal internal warmup, ignore EOS, 128-token generation budget) and pinned CPU/GPU profiles. Full argv and native logs recorded per trial. No `llama-cli` quality request started. Objective wrong answers would be scored, not treated as runtime failures; the quality scoring/export workflow was not exercised in this campaign.

## 3. Validation matrix (not formal results)

| Precision | CPU P128-G128 | GPU P128-G128 | CPU P512-G128 | GPU P512-G128 | CPU quality objective/subjective | GPU quality objective/subjective |
| --- | --- | --- | --- | --- | --- | --- |
| Q8_0 | PASS | PASS | ABORTED (preflight) | ABORTED (not launched) | NOT VERIFIED (not launched) | NOT VERIFIED (not launched) |
| Q5_K_M | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED |
| Q4_K_M | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED |

Performance: 2/12 passed, 10 not launched. Quality: 0/12 launched. Overall: 2/24 passed, 22 not launched, zero observed native execution failures among launched trials. Whole campaign INCOMPLETE. All requested cells retained at session level through the fixed four-row trial ledger and the campaign's five remaining aborted session plans. Tokenizer checks are separate from these generation counts.

### Actual Q8_0 P128-G128 pilot observations

| Metric | Windows CPU | Windows GPU |
| --- | ---: | ---: |
| Actual evaluated input tokens | 128 | 128 |
| Actual generated/sampled tokens | 128 | 128 |
| Native eval runs (generation timing denominator) | 127 | 127 |
| Layers offloaded | 0/29 | 29/29 |
| Native prompt speed (tokens/s) | 147.86 | 1037.22 |
| Native generation speed (tokens/s) | 16.18 | 133.11 |
| Wall latency (ms) | 9515.788 | 2591.099 |
| Native completion load (ms) | 455.56 | 926.61 |
| Sampled peak process working set (MiB) | 1689.590 | 2272.152 |
| Sampled peak process private bytes (MiB) | 238.953 | 2818.359 |
| Peak device VRAM (MiB) | 1778 | 3542 |
| Device VRAM delta above idle median (MiB) | 138 | 1901 |
| Device GPU time-weighted power (W) | 19.975 | 46.006 |
| Device GPU observed energy (J) | 186.006 | 118.826 |
| Observed power interval (s) | 9.312 | 2.583 |
| Exit code / timeout / cleanup | 0 / false / PASS | 0 / false / PASS |

Native prompt listing matched frozen IDs; independent budget countdown and sampler evidence confirmed generation count, not merely output length. All required control checks passed including context, batch, microbatch, thread count, single stream, F16 KV type/device, temperature, flash off, internal warmup, mmap, raw mode, BOS handling, no listener and ignore-EOS bias. GPU native logs report 29/29 layers and CUDA0 model buffer, with positive device VRAM telemetry (no CPU fallback). CPU native logs report 0/29, CPU buffer and no CUDA model buffer. Device-wide GPU variation during CPU inference is not evidence of GPU offload. Successful native model loading/generation established only for Q8_0 at this workload on both backends. Raw responses retained in original stdout/native logs and JSONL, not quality-scored. TTFT, TTFV, response-only latency, CLI-style load-initialize duration, CPU/package and wall power NOT VERIFIED. These two single-observation pilots do not establish formal throughput, memory or quality comparisons; no group statistics or FP16 speedup are calculated.

## 4. Why the run stopped

After the GPU P128 request completed the next CPU P512 request waited the required cooldown and the existing 120 s resource-gate window. The final five-second observation showed:

| Preflight gate | Observed | Required | Status |
| --- | ---: | ---: | --- |
| Available RAM (GiB) | 17.252 | >=8 | PASS |
| Project disk free (GiB) | 794.813 | >=5 | PASS |
| Mean system CPU utilization (%) | 7.539 | <=15 | PASS |
| AC connected | yes | yes | PASS |
| Mean GPU utilization (%) | 40.765 | <=30 | FAIL |
| Final sampled GPU temperature (C) | 45 | <=65 | PASS |
| VRAM free (MiB, informational for CPU gate) | 6256 | >=5120 for GPU cells | PASS |

GPU device utilization gate applies to CPU trials too when device samples are accessible. The gate did not recover within the approved wait window, so neither P512 request was launched and all remaining sessions were blocked. No retry or system setting change. Final snapshot: free RAM 17.253 GiB, project disk 794.813 GiB, AC connected; GPU utilization 41%, temperature 45 C, used VRAM 1636 MiB, free VRAM 6256 MiB. No remaining llama-cli, llama-completion, llama-server or llama-tokenize process observed at final check. No full-system snapshot comparison or external write audit was performed; no intentional or observed external writes. All models rehashed unchanged.

## 5. Raw evidence and next decision

All new raw outputs are in ignored `benchmarks/raw/`:

- Campaign `20270102T100143Z-1.1.1-p2.3-pilot-campaign-e774470f/`: preflight, dry-run plans, summary (SHA-256 `c63b4e95f659b444d87aa00e20e7a21ef223bf9c420a175a4ef5da5711d588db`).
- Q8_0 performance `20270102T100148Z-1.1.1-pilot-performance-p2.3-Q8_0-907e3d5c/`: manifest, JSONL/CSV, raw stdout/stderr, runtime logs and telemetry. Trial ledger SHA-256 `33058e4c73aedbe2b42d29412744190e8e71092600ea1aeb755e9b488f11df21`.
- Tokenizer manifests: `20270102T100143Z-1.1.1-tokenizer-p2.3-Q8_0-e594acb2/`, `20270102T100145Z-1.1.1-tokenizer-p2.3-Q5_K_M-a9d6b555/`, `20270102T100146Z-1.1.1-tokenizer-p2.3-Q4_K_M-cd9264b1/`.

No approved formal result was created, no subjective scoring fabricated, no model/config/protocol modification, no installs or settings changes, no automatic commit/push. A new complete separately authorized pilot campaign after background GPU load stabilizes is required by the protocol; preserve these partial/aborted records and do not combine them with a new pilot campaign. P2.4/P2.5 remain unauthorized and unexecuted.

## 6. New complete authorized campaign

After the user reported reduced background GPU workload and explicitly authorized a fresh full P2.3 matrix, the existing campaign program was executed once without changes. A separate pre-campaign full GPU resource gate passed: available RAM 19.461 GiB, disk 794.813 GiB, mean CPU 3.314%, mean GPU 2.529%, GPU 44 C and 6551 MiB free VRAM, AC connected. Initial gate record: `benchmarks/raw/20270102T101534Z-1.1.1-p2.3-initial-resource-gate-bffc5f72/resource-gate.json`.

New campaign: `20270102T101545Z-1.1.1-p2.3-pilot-campaign-fbe8397b`. The same protocol v1.1.1, P2 design JSON, FP16 baseline, accepted quantized model hashes, backend versions/flags, DLL inventory and frozen prompt manifests were rechecked. Tokenizer metadata and native token IDs again matched on CPU and CUDA for all three models. No model, config, threshold, runtime parameter, parser or benchmark program was changed in this new session. The original campaign summary and trial ledger hashes were checked before and after; both match their documented values. No old rows are pooled with this campaign.

| Precision | CPU P128-G128 | GPU P128-G128 | CPU P512-G128 | GPU P512-G128 | CPU O01/S01 | GPU O01/S01 |
| --- | --- | --- | --- | --- | --- | --- |
| Q8_0 | PASS | PASS | PASS | PASS | PASS/PASS | PASS/PASS |
| Q5_K_M | PASS | PASS | PASS | PASS | PASS/PASS | PASS/PASS |
| Q4_K_M | PASS | PASS | PASS | PASS | PASS/PASS | PASS/PASS |

All 24 launched requests returned exit 0, completed cleanup, passed all required controls and produced native timing evidence. Every CPU request reported 0/29 offloaded layers and CPU model/KV evidence; every GPU request reported 29/29 layers, CUDA0 buffers and positive sampled device VRAM increase. No fallback. Every performance request independently confirmed the exact native prompt token IDs/count, BOS behavior, raw mode, ignore-EOS bias, 128 sampled tokens and 127 native generation eval runs. The requested seed remains 42; performance runtime logs report seed 4294967295 under greedy sampling, so effective RNG seed is NOT VERIFIED, consistent with FP16 limitation. No protocol changes or simulated data.

### Actual single-run performance pilot observations (not formal benchmark estimates)

| Precision | Backend | Workload | Input/output tokens | Prompt t/s | Generation t/s | Wall s | Peak process working set MiB | Device VRAM delta MiB |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Q8_0 | CPU | P128-G128 | 128/128 | 162.18 | 21.44 | 7.442 | 1689.5 | 27 |
| Q8_0 | GPU | P128-G128 | 128/128 | 1158.63 | 157.47 | 2.314 | 2272.4 | 1902 |
| Q8_0 | CPU | P512-G128 | 512/128 | 157.74 | 21.32 | 9.977 | 1689.6 | -22 |
| Q8_0 | GPU | P512-G128 | 512/128 | 3330.08 | 167.03 | 2.371 | 2282.2 | 1926 |
| Q5_K_M | CPU | P128-G128 | 128/128 | 278.54 | 37.97 | 4.440 | 1193.8 | 22 |
| Q5_K_M | GPU | P128-G128 | 128/128 | 1097.56 | 221.44 | 1.849 | 1784.8 | 1404 |
| Q5_K_M | CPU | P512-G128 | 512/128 | 276.21 | 36.55 | 5.971 | 1194.0 | 0 |
| Q5_K_M | GPU | P512-G128 | 512/128 | 3139.01 | 221.19 | 1.907 | 1794.9 | 1405 |
| Q4_K_M | CPU | P128-G128 | 128/128 | 357.59 | 33.12 | 5.061 | 1657.7 | -36 |
| Q4_K_M | GPU | P128-G128 | 128/128 | 1112.41 | 243.28 | 1.727 | 1652.0 | 1271 |
| Q4_K_M | CPU | P512-G128 | 512/128 | 342.71 | 32.50 | 6.268 | 1657.9 | 0 |
| Q4_K_M | GPU | P512-G128 | 512/128 | 3233.77 | 241.67 | 1.769 | 1662.2 | 1273 |

The sanitized manifest contains all row-specific measured metrics, null/unavailable fields, native counts and control checks. Device VRAM delta is not process-specific; negative/near-zero CPU deltas are device background variability. Single pilot observations cannot establish throughput superiority, memory trends, power efficiency or statistical significance. No FP16 speedup, aggregation across precisions, or formal performance claim is made.

### Quality workflow validation

All 12 quality requests used the frozen O01/S01 questions and built-in chat template with 44 evaluated input tokens. All ended with native EOS (`stop`), no cap truncation, and passed response-extraction and context checks. The objective workflow automatically returned 1/1 for each backend/precision (6/6 pilot items correct: repeated instance of the same objective question, not representative accuracy). The blind exports were checked one-to-one against the original extracted responses and rubrics, two subjective review cards per model, six total. No human subjective score was assigned, and no response is published here to avoid compromising the blind review workflow.

| Precision | CPU O01 generated | GPU O01 generated | CPU S01 generated | GPU S01 generated | EOS and blind export |
| --- | ---: | ---: | ---: | ---: | --- |
| Q8_0 | 3 | 3 | 50 | 32 | PASS |
| Q5_K_M | 3 | 3 | 56 | 54 | PASS |
| Q4_K_M | 3 | 3 | 35 | 49 | PASS |

### Resources and final checks

All 24 entry gate snapshots pass the original thresholds. Observed ranges: available RAM 19.272–19.545 GiB; disk 794.800–794.813 GiB; mean CPU utilization 2.660–5.090%; mean GPU utilization 2.000–4.824%; GPU 43–45 C; available VRAM 6553–6745 MiB; AC connected for all. Independently verified minimum gap from preceding process finish to next process start 20.114 s (required >=15 s); first launch to last finish 545.890 s. No auto retries or blocked/failed requests in this campaign. Final session snapshot 19.405 GiB available RAM, 794.799 GiB free disk, AC connected, GPU 2%, 43 C, 1150 MiB used/6742 MiB free. No remaining experiment processes observed. All four model hashes, baseline and protocol hashes unchanged.

| Validation | Status |
| --- | --- |
| All 24 planned pilot requests and 6 separate ledgers | PASS |
| Frozen input identity and runtime identity/required flags | PASS |
| CPU-only and full GPU offload evidence | PASS |
| Performance raw mode/ignore EOS, quality normal EOS/counts | PASS |
| Objective score and blind subjective export workflow | PASS |
| Resource thresholds, cooldown, exit/cleanup | PASS |
| Original failed session and FP16/quantized file hashes unchanged | PASS |
| Formal performance and formal quality results | NOT VERIFIED / not executed |

Evidence pointers: the campaign summary SHA-256 is `9fdd723a39d5769a6cbed06f27304cbac5d46ff171a665eeb29ee92c8632d5bd`. The [sanitized pilot manifest](../results/approved/quantized-inference-pilot.json) records all six native trial ledgers with SHA-256, all three newly frozen tokenizer manifest paths/hashes, 24 validated observations with controls/metrics, and previous aborted-session identity. Raw stdout/stderr, runtime and telemetry files and private quality exports remain in their ignored session directories. No unapproved raw output is tracked. TTFT, TTFV, response-only latency, CPU/package and whole-system power, actual loaded DLL enumeration and full-system snapshot comparison are still NOT VERIFIED. No system changes, packages, inference beyond these 24 requests, commit or push. No observed or intentional external writes. P2.3 COMPLETE; stop here. P2.4/P2.5 require fresh explicit authorization.
