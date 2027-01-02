# P1.5 - FP16 baseline analysis

**Date:** 2027-01-02 local. **Status: PASS.** FP16 performance and quality baselines are complete and reusable for matched P2 comparisons; actual quantized model compatibility/results remain NOT VERIFIED. No further inference or quantization was performed.

## 1. Provenance and completeness

Machine-readable, sanitized baseline: [`results/approved/fp16-baseline.json`](../results/approved/fp16-baseline.json), SHA-256 `fa2f30b11df75b868263179f480a640ed01fefe12c5d78b85a4486718481db85`. All summary values are sourced from the original or audited derived ledgers, not regenerated model outputs. Current analysis uses protocol v1.1.1; P1.3 and P1.4 inference used v1.1.0. The single authorized rule revision concerns score-0 justification only (score 1 optional), after human scoring but before unblinding. No inference setting, question, answer, criterion, score or denominator changed. Historical protocol/config hashes and source file SHA-256 values are in the JSON.

| Check | Result |
| --- | --- |
| Model file size and SHA-256 | PASS, independently rehashed local FP16 file |
| Runtime executable SHA-256 and recorded DLL inventory across formal sessions | PASS; actual dynamically loaded DLL list NOT VERIFIED |
| Frozen raw prompt text and tokenizer IDs hashes (128 and 512) | PASS |
| P1.3 schedule and resource gates | PASS: four external warm-ups, 20/20 formal valid; all excluded earlier aborted rows preserved |
| P1.3 actual prompt/output counts, layer offload, controls, exit codes/cleanup | PASS on all 24 launched trials |
| Existing performance summary JSON/CSV row count and all 76 original statistical entries | PASS: independent recomputation from valid formal rows; optional missing metrics remain null |
| P1.4 reviewed quality schedule and raw source log/stdout hashes | PASS: 48/48; original 42 PASS and six transport-parser FAIL preserved |
| Objective scores, frozen question dataset and rubric hash | PASS, independently re-scored exact NFC/trim comparison |
| Manual validation, 16 IDs/64 binary ratings, one-to-one unblinding and card SHA-256 | PASS; no changed ratings/reasons; 2 required zero-score reasons present |
| P2 protocol reuse | PASS (design and reference artifacts); actual Q8_0/Q5_K_M/Q4_K_M execution NOT VERIFIED |

The initial P1.3 interrupted session (2 warm-up passes, 22 aborted planned rows), prior pilot trials and all four warm-ups in the complete session are excluded from statistics. The formal quality CRLF correction used no model reruns. The 48 reviewed inference rows and 16 human-rated responses are complete; 47 native EOS stops and two responses reached the 128-token cap (one EOS at the cap and one length stop). No quality calculation uses performance observations.

## 2. Model and controlled conditions

Qwen2.5-1.5B-Instruct, GGUF FP16, exact size **3,560,416,288 bytes** (3.560416 GB, 3.315896 GiB). SHA-256 `fc89e330deb3fd8fa560f1c0f35a1e2b8da96d59e13445559ed190307a6f5649`. Native Windows CPU and CUDA RTX 5070 Laptop GPU; llama.cpp b13368 commit 7b923e60a. Context 1024, CPU threads/batch threads 4, batch/microbatch 128, F16 KV, flash off, temperature 0, requested seed 42, one stream, fresh process, mmap, internal warm-up, no persistent server. Performance raw `llama-completion`, ignore EOS, exactly 128 or 512 input tokens and 128 output tokens. Quality `llama-cli`, native chat template, normal EOS, cap 128, fixed 24 items each backend, 48 requests. CPU 0/29 and GPU 29/29 layer offload. Resource gates (CPU <=15%, GPU <=30%, temperature <=65 C, RAM >=8 GiB, GPU free VRAM >=5120 MiB, disk >=5 GiB, AC, 5 s observation, 120 s wait limit), >=15 s inter-run cooldown, 180 s inference timeout; all preserved. No measured run used a changed control.

## 3. Performance statistics (formal valid trials only)

Every group contains 5 scheduled and 5 valid trials, zero failures/aborts within this complete session. Every available metric has n=5; missing optional metrics have n=0, null statistics and NOT VERIFIED. SD is sample standard deviation (n-1). Values are rounded here, full precision in JSON. `power_observed_seconds` is also summarized from the original telemetry ledger; it is not a new measurement.

### Exact model file size (bytes)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 3,560,416,288 | 0 | 3,560,416,288 | 3,560,416,288 | 3,560,416,288 |
| CPU P512-G128 | 5 | 3,560,416,288 | 0 | 3,560,416,288 | 3,560,416,288 | 3,560,416,288 |
| GPU P128-G128 | 5 | 3,560,416,288 | 0 | 3,560,416,288 | 3,560,416,288 | 3,560,416,288 |
| GPU P512-G128 | 5 | 3,560,416,288 | 0 | 3,560,416,288 | 3,560,416,288 | 3,560,416,288 |

### Prompt processing (tokens/s)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 108.950 | 0.728 | 109.340 | 108.160 | 109.720 |
| CPU P512-G128 | 5 | 107.270 | 1.042 | 107.590 | 105.600 | 108.100 |
| GPU P128-G128 | 5 | 1045.632 | 30.208 | 1053.040 | 995.430 | 1074.620 |
| GPU P512-G128 | 5 | 2794.556 | 122.616 | 2835.540 | 2578.440 | 2876.400 |

### Generation (tokens/s)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 15.004 | 0.078 | 15.010 | 14.890 | 15.100 |
| CPU P512-G128 | 5 | 14.866 | 0.079 | 14.880 | 14.740 | 14.940 |
| GPU P128-G128 | 5 | 96.256 | 6.413 | 98.210 | 84.930 | 100.530 |
| GPU P512-G128 | 5 | 91.766 | 4.918 | 91.740 | 84.630 | 97.780 |

### End-to-end wall latency (ms)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 10938.894 | 38.248 | 10926.295 | 10891.894 | 10985.493 |
| CPU P512-G128 | 5 | 14612.573 | 51.460 | 14628.250 | 14554.324 | 14682.338 |
| GPU P128-G128 | 5 | 3645.126 | 92.837 | 3607.351 | 3583.491 | 3809.432 |
| GPU P512-G128 | 5 | 3792.656 | 96.543 | 3773.612 | 3711.756 | 3949.655 |

### Native completion load (ms)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 843.394 | 7.624 | 840.620 | 835.620 | 853.550 |
| CPU P512-G128 | 5 | 834.210 | 6.360 | 833.200 | 825.290 | 842.500 |
| GPU P128-G128 | 5 | 1487.828 | 2.757 | 1487.060 | 1485.790 | 1492.670 |
| GPU P512-G128 | 5 | 1506.238 | 20.360 | 1508.780 | 1486.000 | 1536.830 |

### Peak sampled process working set (MiB)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 3068.481 | 0.173 | 3068.445 | 3068.340 | 3068.777 |
| CPU P512-G128 | 5 | 3068.668 | 0.162 | 3068.648 | 3068.500 | 3068.930 |
| GPU P128-G128 | 5 | 3636.629 | 0.233 | 3636.629 | 3636.363 | 3636.988 |
| GPU P512-G128 | 5 | 3650.158 | 0.183 | 3650.203 | 3649.910 | 3650.371 |

### Peak sampled process private bytes (MiB)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 240.976 | 0.189 | 240.902 | 240.875 | 241.312 |
| CPU P512-G128 | 5 | 241.009 | 0.167 | 240.953 | 240.898 | 241.305 |
| GPU P128-G128 | 5 | 4157.090 | 1.105 | 4156.684 | 4156.156 | 4158.812 |
| GPU P512-G128 | 5 | 4178.595 | 0.632 | 4178.684 | 4177.859 | 4179.480 |

### Peak sampled GPU device VRAM (MiB)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 898.000 | 74.213 | 872.000 | 848.000 | 1029.000 |
| CPU P512-G128 | 5 | 957.800 | 78.966 | 989.000 | 871.000 | 1028.000 |
| GPU P128-G128 | 5 | 4192.800 | 92.972 | 4142.000 | 4116.000 | 4297.000 |
| GPU P512-G128 | 5 | 4176.600 | 67.976 | 4144.000 | 4144.000 | 4298.000 |

### GPU device VRAM above idle median (MiB)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 2.800 | 16.888 | 5.000 | -24.000 | 23.000 |
| CPU P512-G128 | 5 | 13.000 | 16.125 | 3.000 | 0.000 | 36.000 |
| GPU P128-G128 | 5 | 3259.800 | 13.084 | 3264.000 | 3246.000 | 3274.000 |
| GPU P512-G128 | 5 | 3275.800 | 10.780 | 3272.000 | 3266.000 | 3294.000 |

### Time-weighted GPU device power (W)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 7.777 | 0.120 | 7.795 | 7.628 | 7.899 |
| CPU P512-G128 | 5 | 8.556 | 0.740 | 8.256 | 8.036 | 9.861 |
| GPU P128-G128 | 5 | 32.192 | 6.806 | 35.067 | 20.124 | 36.170 |
| GPU P512-G128 | 5 | 31.237 | 4.857 | 33.081 | 22.727 | 34.270 |

### GPU device energy over observed interval (J)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 83.907 | 1.800 | 83.741 | 82.012 | 86.513 |
| CPU P512-G128 | 5 | 123.980 | 11.625 | 120.125 | 114.976 | 144.184 |
| GPU P128-G128 | 5 | 113.353 | 23.934 | 125.006 | 72.021 | 128.808 |
| GPU P512-G128 | 5 | 112.744 | 14.883 | 117.830 | 87.033 | 123.077 |

### Observed power interval (s)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 10.789 | 0.106 | 10.746 | 10.726 | 10.977 |
| CPU P512-G128 | 5 | 14.483 | 0.143 | 14.550 | 14.307 | 14.622 |
| GPU P128-G128 | 5 | 3.524 | 0.099 | 3.565 | 3.348 | 3.579 |
| GPU P512-G128 | 5 | 3.623 | 0.116 | 3.574 | 3.559 | 3.829 |

Unavailable in all four cells (n=0): TTFT, TTFV, response-only latency, CLI-style load-initialize duration, CPU package power and whole-system power. Process-specific power/energy not measured. Native completion load is a distinct available measure, not pure disk I/O. Wall latency includes process startup, loading, internal warm-up, generation and cleanup. Native generation rate reports 127 eval runs for 128 actual emitted samples; retain this denominator convention in P2. Working set includes mapped pages; private bytes measure committed private memory, not resident memory. GPU VRAM/power/energy are sampled device-wide values even during CPU workloads; energy uses observed interval only with no extrapolation. Negative/near-zero CPU VRAM delta reflects device/baseline changes, not negative model allocation.

## 4. CPU versus GPU (same FP16 workload)

Ratios calculated from unrounded means, not an average of run ratios. Compare identical token workloads; do not pool CPU and GPU or the two prompt lengths.

| Workload | Prompt speedup GPU/CPU | Generation speedup GPU/CPU | Wall latency speedup CPU/GPU | Wall latency reduction |
| --- | ---: | ---: | ---: | ---: |
| P128-G128 | 9.597x | 6.415x | 3.001x | 66.68% |
| P512-G128 | 26.052x | 6.173x | 3.853x | 74.05% |

GPU shows a greater prompt-processing advantage for P512, and roughly sixfold native generation throughput for both workloads. Despite higher native load duration, GPU wall time is lower. This advantage requires roughly 3.2 GiB additional sampled device VRAM above the idle median. Device GPU energy is not CPU or whole-system energy, so no claim of comparative total energy efficiency is supported. GPU generation sample variability is greater than CPU in this session; no samples removed, no causal attribution.

## 5. Quality baseline (separate from performance)

| Metric | CPU | GPU |
| --- | ---: | ---: |
| Objective accuracy (intent-to-test / valid-only) | 9/16 (56.25%) | 9/16 (56.25%) |
| Objective valid coverage | 16/16 | 16/16 |
| Subjective rubric score | 30/32 (93.75%) | 32/32 (100%) |
| Subjective valid-only coverage | 8/8 | 8/8 |

| Objective category | CPU | GPU |
| --- | ---: | ---: |
| arithmetic | 2/4 | 2/4 |
| logic | 2/4 | 2/4 |
| reading | 4/4 | 4/4 |
| instruction | 1/4 | 1/4 |

| Subjective category | CPU | GPU |
| --- | ---: | ---: |
| explanation | 8/8 | 8/8 |
| summarization | 7/8 | 8/8 |
| translation | 8/8 | 8/8 |
| instruction | 7/8 | 8/8 |

The exact per-item and per-criterion ratings are included in sanitized JSON, with no raw responses, human reasons, pseudonym or private map. CPU S03 C4 and S07 C4 were the two deductions; GPU subjective points are 6.25 percentage points higher for this sample. Identical objective aggregate accuracy and different subjective aggregate scores do not establish equivalent or causally different model capability. Format-sensitive exact matching and human criterion judgment measure distinct properties; never average them into one quality score or infer quality from throughput.

## 6. P2 comparison formulas

Let B be FP16 reference and C be the matched quantized candidate; use exact file size or unrounded group means, not displayed rounded numbers. For quality use normalized percentages (0-100), separately for objective and subjective scores. Positive reduction means the quantized candidate uses less; negative means an increase.

| Comparison | Formula | Interpretation |
| --- | --- | --- |
| Model size reduction (%) | 100 * (B - C) / B | Percent reduction relative to FP16 bytes |
| Compression ratio (x) | B / C | FP16 bytes divided by quantized bytes |
| Prompt/generation speedup (x) | C / B | Candidate tokens/s divided by FP16 tokens/s; separately for each speed |
| Latency speedup (x) | B / C | Separate wall latency ratio; use same timing boundary |
| Latency reduction (%) | 100 * (B - C) / B | Wall latency reduction relative to FP16 |
| RAM or VRAM reduction (%) | 100 * (B - C) / B | Same memory metric and unit; no mixing sampled working set, private bytes or device VRAM |
| Absolute resource reduction | B - C | Bytes, MiB or other corresponding units |
| Quality change (percentage points) | C_percent - B_percent | Positive improvement, negative loss; objective and subjective separate |

Match precision lineage, backend, workload, metric and unit, and retain planned/valid/available n. Ratios only for complete comparable cells with required available values and positive denominator; otherwise null/NOT VERIFIED, with descriptive data and reason if appropriate. Device VRAM delta may be zero/negative or noisy at idle; report absolute delta and avoid misleading ratios where the baseline is nonpositive or not a meaningful allocation comparison. No imputation. Never mix P0, pilot, warm-up, aborted sessions, or raw completion and chat latency in a single sample. Quality comparisons retain coverage and denominators; missing/failed output is zero in intent-to-test accuracy/score under the protocol, not imputed throughput.

## 7. P2 readiness and compatibility

The same baseline is a usable reference for Q8_0, Q5_K_M and Q4_K_M provided all of the following independently pass in future authorized stages:

- Quantized artifact derived from the exact verified FP16 SHA-256; document quantizer build, command, settings, metadata, resulting hash, size and format. Only precision/artifact changes; GGUF weight quantization is distinct from F16 KV cache.
- Same Windows CPU/GPU profiles, build, verified runtime hashes/inventory, token budgets, threads, context, batching, warm-ups, ordering, five repetitions, timeouts, resource gates and telemetry definitions. Verify environment deviations and offloading (0/29 and 29/29). Do not silently change settings to fit memory.
- Preserve native frozen text and token IDs using the FP16 reference prompt manifest linked in baseline provenance; use fresh matching tokenizer manifest and quality template/metadata verification. Match v1.1.1 dataset, rubric, grading, normal EOS for quality, ignore EOS for performance, and 0-only justification requirement. New variants need matching v1.1.1 pilot evidence and explicit formal authorization. Original v1.1.0 inference remains valid as reference because the rule change affected only rating documentation.
- Existing harness static guards enforce the immutable config (apart from model artifact/precision and provenance), allowed precision and FP16 lineage, token ID equivalence and formal pilot evidence. No new quantized artifact has been created; actual compatibility is NOT VERIFIED. A difference that breaks comparability requires explicit protocol versioning and matching rebaseline, not silent substitutions.

## 8. Limitations and safety

- Five repetitions per performance cell and 16 objective/8 subjective tasks per backend are small, descriptive samples; no statistical significance, stable tail-latency estimates or broad generalization. One machine, short contexts, one stream; cold disk, persistent serving, longer contexts and concurrent workloads untested. Background/thermal/boost and scheduler conditions may vary.
- Single human rater; user-reported translation assistance, extent and effects not independently verified. Potential rubric application inconsistencies, especially sentence/format judgment and contrast between exact-match and rubric-based evaluation. Identical-response conflicts were not found at validation, but no second rater, inter-rater reliability or adjudication. The 0-only justification rule was authorized after rating but before unblinding; positive judgments have less documentation. Keep same rater/rubric/translation approach where practicable. Do not retroactively alter scores. Capped outputs assessed only on visible text.
- Sampled process working set/private bytes and device-wide VRAM/power/energy are not instantaneous peaks, process-specific GPU allocations or system energy. TTFT, TTFV, response-only latency, CLI load-initialize time, CPU/package/whole-system measurements and effective RNG seed unavailable; exact loaded DLL enumeration and Windows power profile NOT VERIFIED. Hardware/runtime versions and inventory are recorded, not proof of unchanged future environment.
- No additional inference, quantization, installs, system or other-project modifications, admin operations, commit/push. Local model file and executables were read/hash-checked only. All outputs project-local; raw evidence remains ignored. No intentional or observed external project writes; full-system snapshot comparison NOT VERIFIED.

**Conclusion:** FP16 baseline consolidated, checked and ready for matched P2 comparisons. P1.5 complete; actual P2 experiments are not authorized or executed in this stage.
