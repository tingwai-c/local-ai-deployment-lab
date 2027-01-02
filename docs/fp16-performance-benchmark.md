# P1.3 - Formal FP16 Performance Benchmark (session incomplete)

**Date:** 2027-01-01 local (UTC session timestamp 2027-01-02). **Status: ABORTED / INCOMPLETE; formal measurements NOT VERIFIED.** One authorized formal performance session was attempted under protocol v1.1.0. The unchanged resource gate blocked the third external warm-up. No formal measured trial launched, no quality trial launched, and no automated retry occurred. This is an interruption report, not a formal FP16 baseline.

## Provenance and execution

- Session: `benchmarks/raw/20270102T041816Z-1.1.0-formal-performance-475d1adf/`.
- Protocol SHA-256: `e7f98acfe32732d7fb7b91baca4ce8514b3c9da788c93c5b0efe5ec5b57a05cb`; configuration SHA-256: `d85d72c14fabeae0fb4609117c5872637c9eb9b6ab1267a6d1ccc8a0e7f130e4` (unchanged).
- Qwen2.5-1.5B-Instruct FP16 GGUF, 3,560,416,288 bytes; checked by the harness against SHA-256 `fc89e330deb3fd8fa560f1c0f35a1e2b8da96d59e13445559ed190307a6f5649`. PASS.
- Existing Windows CPU and CUDA llama-completion b13368, commit `7b923e60a`; version checks and required flags PASS on both. The runtime inventory hashes and help/version evidence are retained in the session manifest; exact dynamically loaded DLL list was not independently measured.
- Matching successful four-cell pilot evidence and frozen prompt manifest were accepted. Original inputs and their native ID hashes were checked against the configuration. No protocol, source, dependency, model or runtime change.
- One stream, fresh process per request, context 1024, 4 generation/batch threads, batch and microbatch 128, F16 KV, flash disabled, temperature 0, requested seed 42, ignore-EOS for performance, fixed generation budget 128, timeout 180 s, existing runtime internal warm-up. CPU no offload; GPU full offload. Five-second resource observations, 120-second gate wait limit and minimum 15-second inter-run pause unchanged.

Exact harness command, from repository root (process-local temp and cache confinement):

```powershell
.\.venv\Scripts\python.exe -B src/benchmark_harness.py run --track performance --authorize-formal --prompt-manifest benchmarks/raw/20270102T035125Z-1.1.0-tokenizer-a93b46a6/prompts.json --pilot-evidence benchmarks/raw/20270102T040335Z-1.1.0-pilot-performance-6885b003/trials.jsonl
```

The harness returned exit code 0 after successfully recording the interruption and generating summaries. This is not a successful benchmark exit status. The ledger contains exactly 24 unique scheduled run IDs (four warm-ups, 20 measured rows) in the protocol order; all attempt indices are 1.

## Gate interruption and validation

| External warm-up | Status | Actual prompt / generated | Offloaded layers | Exit / cleanup |
| --- | --- | --- | --- | --- |
| CPU P128-G128 | PASS | 128 / 128 | 0/29 | 0 / PASS |
| GPU P128-G128 | PASS | 128 / 128 | 29/29 | 0 / PASS |
| CPU P512-G128 | ABORTED (gate) | NOT VERIFIED | NOT VERIFIED | Not launched |
| GPU P512-G128 | ABORTED (session stopped) | NOT VERIFIED | NOT VERIFIED | Not launched |

Both completed warm-ups passed all recorded runtime controls, native prompt ID matching and actual 128-token generation (127 native generation eval runs, 256 sampler accepts), exit and cleanup. No timeouts. The interval between their executions was 20.12 s including cooldown and the next gate. The third warm-up's final observation after the gate wait limit was CPU utilization 8.00%, mean GPU utilization **38.71%** (limit 30%), GPU temperature 47 C, free VRAM 6668 MiB, available RAM 16.87 GiB, disk 798.86 GiB, AC connected. Device utilization was the observed blocking condition; the cause of other GPU activity is not verified. The gate applies to both CPU and GPU profiles. Do not disable it, retry, or terminate unrelated processes. The 512-token GPU warm-up and all 20 formal requests were not launched; blocked rows have null process timestamps and exit codes. No false claim of 512-token execution in this session.

## Measured warm-up observations (excluded from formal statistics)

| Metric | CPU P128 | GPU P128 |
| --- | ---: | ---: |
| Prompt processing (tokens/s) | 105.89 | 924.29 |
| Generation (tokens/s, native 127 eval runs) | 11.23 | 85.91 |
| Wall latency (ms) | 13803.05 | 3910.91 |
| Native completion load time (ms) | 835.19 | 1575.18 |
| Peak sampled process working set (MiB) | 3068.40 | 3636.80 |
| Peak sampled process private bytes (MiB) | 240.88 | 4157.91 |
| Peak sampled device VRAM (MiB) | 1257 | 4521 |
| Device VRAM delta from idle median (MiB) | 34 | 3297 |
| Device mean GPU power (W) | 20.02 | 45.33 |
| Device GPU energy (J) | 272.72 | 165.33 |
| Observed power interval (s) | 13.63 | 3.65 |

GPU power/energy/VRAM are device-wide, not process-specific, CPU package, or whole-system quantities. Working set includes mapped pages; private bytes are commitment, not resident memory. All are sampled observations. Native completion load time is not a disk-only load time. TTFT, TTFV, response-only latency, CLI-style load-to-initialized interval, CPU package / process-specific / whole-system power and effective RNG seed remain NOT VERIFIED. No quality scores. These warm-up measurements must not enter baseline statistics or P2 comparisons.

## Formal statistical summaries

| Group | Scheduled | Valid | Aborted | Mean | Sample SD (n-1) | Median | Min | Max |
| --- | ---: | ---: | ---: | --- | --- | --- | --- | --- |
| CPU P128-G128 | 5 | 0 | 5 | null | null | null | null | null |
| GPU P128-G128 | 5 | 0 | 5 | null | null | null | null | null |
| CPU P512-G128 | 5 | 0 | 5 | null | null | null | null | null |
| GPU P512-G128 | 5 | 0 | 5 | null | null | null | null | null |

This applies to every formal metric. The generated `summary.json` and `summary.csv` have 76 metric/group entries, all with `n_valid=0`, `n_available=0`, `complete=false`, and null mean, sample SD, median, min and max. These are missing data, not zero throughput or zero latency. No speedup or comparisons of formal means are computable. No pilot, warm-up or P0 data was pooled or substituted.

## Raw files, final resources and protection

The ignored session includes `manifest.json`, `trials.jsonl`, `trials.csv`, `summary.json`, `summary.csv`, two complete warm-up artifact directories (runtime logs, stdout/stderr bytes, telemetry), and `final-resource-state.json` from a separate read-only five-second post-session observation. All 24 scheduled rows are preserved; CSV and JSONL counts match. Git excludes the raw ledger/summaries and model. No raw data was moved into approved results.

Final resource snapshot: available RAM 17.07 GiB, disk free 798.86 GiB, CPU mean utilization 7.78%, GPU mean utilization 39.53%, GPU last temperature 48 C, device VRAM 1218 MiB used / 6674 MiB reported free, AC connected. GPU utilization remained above the entry requirement; no more experiments were started. Current Windows power profile is NOT VERIFIED. Post-session check found zero residual llama processes and the harness exited. No administrator privileges, installation, quantization, driver or settings modification, WSL/Docker use, commit or push. No intentional or observed external project writes; full-system snapshot comparison NOT VERIFIED.

**Next step:** wait until background GPU activity is below the unmodified 30% gate and obtain separate explicit authorization for a new complete formal session (new ID, no resumption or selective retries). Prior partial records must remain separate; P1.3 remains incomplete and P1.4 was not executed.


---

# P1.3 - Completed formal FP16 performance benchmark (new authorized session)

**Date:** 2027-01-01 local (UTC session ID 2027-01-02). **Status: PASS.** This new complete session supersedes the incomplete *status*, not its preserved evidence above. User reported reduced background GPU activity; every actual preflight independently passed. No previous pilot, warm-up, or aborted-session measurements enter formal results.

Session: `benchmarks/raw/20270102T044037Z-1.1.0-formal-performance-bb89d3e6/`. Same pinned model, protocol and configuration SHA-256, exact command, token manifest, runtime and pilot evidence as the preceding attempt. Configuration and methodology hashes remain unchanged. The harness checked model hash and exact size (3,560,416,288 bytes), runtime b13368 commit 7b923e60a, flag compatibility and unchanged matching four-cell pilot. Runtime help/version and DLL inventory hashes are in the manifest; loaded DLL enumeration was not independently verified. Existing Windows native CPU and CUDA backends, raw llama-completion, context 1024, 4 generation/batch threads, batch/microbatch 128, F16 KV, flash off, mmap on, greedy temperature 0, requested seed 42, performance-only ignore-EOS, runtime internal warm-up, timeout 180 s, fresh processes and existing caches. No changes to controls.

## Execution and validation

Four external warm-ups and five formal rounds in the exact predeclared interleaved order completed. All 24 unique run IDs have attempt=1, exit code 0, timeout=false, cleanup=true, and all recorded controls PASS. Actual frozen prompt IDs/count, sampled generation count, native eval/accept counts, EOS bias and GPU layers passed. Sampled generation 128, native generation eval runs 127 (the final sampled token has no subsequent decode), sampler accepts 256 or 640. Both warm-up and formal files are retained; only the new 20 formal trials contribute to the following summaries. Harness exited 0; no automatic retry, outlier deletion or imputation.

| Group | Warm-ups | Formal valid/scheduled | Actual prompt | Actual generated | Offload | Status |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| CPU P128-G128 | 1 | 5/5 | 128 | 128 | 0/29 | PASS |
| GPU P128-G128 | 1 | 5/5 | 128 | 128 | 29/29 | PASS |
| CPU P512-G128 | 1 | 5/5 | 512 | 128 | 0/29 | PASS |
| GPU P512-G128 | 1 | 5/5 | 512 | 128 | 29/29 | PASS |

Inter-run finish-to-next-start gaps 20.11-20.19 s (minimum required 15 s, including preflight). Across all 24 entry snapshots CPU mean 2.30-5.74%, GPU mean 2.06-4.00%, last GPU temperature 43-47 C, last free VRAM 6864-7045 MiB, available RAM 20.96-21.71 GiB, disk free 798.85-798.86 GiB, AC connected. All resource gates passed unchanged, including the 30% GPU limit. Existing Windows power profile NOT VERIFIED. No changes to system power or clocks.

## Formal statistics (five trials per group)

All available metrics below have n=5 in each group. SD is sample standard deviation (ddof=1). The native metrics use runtime timing denominators; memory peaks are sampled, VRAM/power/energy are device-wide rather than process-specific. The complete JSON/CSV summaries retain full precision. Values shown rounded to three decimals except model size, which is exact and constant: 3,560,416,288 bytes (3.560 GB, 3.316 GiB), SD 0.

### Prompt processing (tokens/s)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 108.950 | 0.728 | 109.340 | 108.160 | 109.720 |
| GPU P128-G128 | 5 | 1045.632 | 30.208 | 1053.040 | 995.430 | 1074.620 |
| CPU P512-G128 | 5 | 107.270 | 1.042 | 107.590 | 105.600 | 108.100 |
| GPU P512-G128 | 5 | 2794.556 | 122.616 | 2835.540 | 2578.440 | 2876.400 |

### Generation (tokens/s)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 15.004 | 0.078 | 15.010 | 14.890 | 15.100 |
| GPU P128-G128 | 5 | 96.256 | 6.413 | 98.210 | 84.930 | 100.530 |
| CPU P512-G128 | 5 | 14.866 | 0.079 | 14.880 | 14.740 | 14.940 |
| GPU P512-G128 | 5 | 91.766 | 4.918 | 91.740 | 84.630 | 97.780 |

### Wall latency (ms)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 10938.894 | 38.248 | 10926.295 | 10891.894 | 10985.493 |
| GPU P128-G128 | 5 | 3645.126 | 92.837 | 3607.351 | 3583.491 | 3809.432 |
| CPU P512-G128 | 5 | 14612.573 | 51.460 | 14628.250 | 14554.324 | 14682.338 |
| GPU P512-G128 | 5 | 3792.656 | 96.543 | 3773.612 | 3711.756 | 3949.655 |

### Native completion load (ms)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 843.394 | 7.624 | 840.620 | 835.620 | 853.550 |
| GPU P128-G128 | 5 | 1487.828 | 2.757 | 1487.060 | 1485.790 | 1492.670 |
| CPU P512-G128 | 5 | 834.210 | 6.360 | 833.200 | 825.290 | 842.500 |
| GPU P512-G128 | 5 | 1506.238 | 20.360 | 1508.780 | 1486.000 | 1536.830 |

### Peak process working set (MiB)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 3068.481 | 0.173 | 3068.445 | 3068.340 | 3068.777 |
| GPU P128-G128 | 5 | 3636.629 | 0.233 | 3636.629 | 3636.363 | 3636.988 |
| CPU P512-G128 | 5 | 3068.668 | 0.162 | 3068.648 | 3068.500 | 3068.930 |
| GPU P512-G128 | 5 | 3650.158 | 0.183 | 3650.203 | 3649.910 | 3650.371 |

### Peak process private bytes (MiB)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 240.976 | 0.189 | 240.902 | 240.875 | 241.312 |
| GPU P128-G128 | 5 | 4157.090 | 1.105 | 4156.684 | 4156.156 | 4158.812 |
| CPU P512-G128 | 5 | 241.009 | 0.167 | 240.953 | 240.898 | 241.305 |
| GPU P512-G128 | 5 | 4178.595 | 0.632 | 4178.684 | 4177.859 | 4179.480 |

### Peak device VRAM (MiB)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 898.000 | 74.213 | 872.000 | 848.000 | 1029.000 |
| GPU P128-G128 | 5 | 4192.800 | 92.972 | 4142.000 | 4116.000 | 4297.000 |
| CPU P512-G128 | 5 | 957.800 | 78.966 | 989.000 | 871.000 | 1028.000 |
| GPU P512-G128 | 5 | 4176.600 | 67.976 | 4144.000 | 4144.000 | 4298.000 |

### Device VRAM delta (MiB)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 2.800 | 16.888 | 5.000 | -24.000 | 23.000 |
| GPU P128-G128 | 5 | 3259.800 | 13.084 | 3264.000 | 3246.000 | 3274.000 |
| CPU P512-G128 | 5 | 13.000 | 16.125 | 3.000 | 0.000 | 36.000 |
| GPU P512-G128 | 5 | 3275.800 | 10.780 | 3272.000 | 3266.000 | 3294.000 |

### Device GPU mean power (W)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 7.777 | 0.120 | 7.795 | 7.628 | 7.899 |
| GPU P128-G128 | 5 | 32.192 | 6.806 | 35.067 | 20.124 | 36.170 |
| CPU P512-G128 | 5 | 8.556 | 0.740 | 8.256 | 8.036 | 9.861 |
| GPU P512-G128 | 5 | 31.237 | 4.857 | 33.081 | 22.727 | 34.270 |

### Device GPU energy (J)

| Group | n | Mean | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 83.907 | 1.800 | 83.741 | 82.012 | 86.513 |
| GPU P128-G128 | 5 | 113.353 | 23.934 | 125.006 | 72.021 | 128.808 |
| CPU P512-G128 | 5 | 123.980 | 11.625 | 120.125 | 114.976 | 144.184 |
| GPU P512-G128 | 5 | 112.744 | 14.883 | 117.830 | 87.033 | 123.077 |

Model size is identical for all groups, n=5; mean/median/min/max 3,560,416,288 bytes; sample SD 0. The observed power intervals (seconds) are retained in each raw trial; energy is not extrapolated.

| Group | n | Mean interval | Sample SD | Median | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU P128-G128 | 5 | 10.789 | 0.106 | 10.746 | 10.726 | 10.977 |
| GPU P128-G128 | 5 | 3.524 | 0.099 | 3.565 | 3.348 | 3.579 |
| CPU P512-G128 | 5 | 14.483 | 0.143 | 14.550 | 14.307 | 14.622 |
| GPU P512-G128 | 5 | 3.623 | 0.116 | 3.574 | 3.559 | 3.829 |

## FP16 CPU vs GPU comparison

Ratios are calculated from full-precision means, not averaged per-run ratios.

| Workload | Prompt throughput GPU/CPU | Generation throughput GPU/CPU | Wall latency CPU/GPU | Wall latency reduction |
| --- | ---: | ---: | ---: | ---: |
| P128-G128 | 9.597x | 6.415x | 3.001x | 66.68% |
| P512-G128 | 26.052x | 6.173x | 3.853x | 74.05% |

GPU throughput advantage is larger for P512 prompt processing, while fixed-output generation speedup is about sixfold for both workloads. GPU fresh-process native load time is higher, yet total wall time is lower. Mean extra device VRAM above idle is about 3.18-3.20 GiB on GPU. Negative CPU VRAM delta in some samples reflects baseline/device variation, not negative allocation. GPU power sampled during CPU tests remains GPU device power, not CPU power; no process-specific/whole-system efficiency claim. P128 GPU generation varies more than CPU in these samples; all valid observations remain in statistics. Do not infer causal reasons for variability or generalize to other models, hardware, operating systems, longer contexts, batching, or parallel workloads.

## Unsupported metrics and limitations

`ttft_ms`, `ttfv_ms`, response-only latency, CLI-style load-to-initialized duration, CPU package power, process-specific power, and whole-system power: NOT VERIFIED; null, n=0 where applicable. Native completion load duration is separately available and is not pure disk read time. Effective RNG seed is NOT VERIFIED (requested seed passed but greedy sampling/runtime seed logging does not verify effective seed). Quality objective/subjective scores not executed; no inference quality or quantization conclusions. Five repetitions give descriptive statistics, not robust tail latency or significance. Wall latency includes model load/internal warm-up and cleanup; warm-cache fresh process, not persistent server or cold disk. Sampling intervals and GPU device activity include other applications, and telemetry is not instantaneous or continuous; exact total energy unavailable. Lower background load than the prior aborted attempt is observed, but no controlled attribution of differences in P0/pilot vs formal speeds is supported.

## Data audit and final resource state

`manifest.json`, `trials.jsonl`, `trials.csv`, `summary.json`, `summary.csv`, 24 native log/stdout/stderr/telemetry directories and a separate `final-resource-state.json` are preserved within the ignored session directory. 24 ledger rows, 24 distinct IDs, 76 summary rows (including unavailable metrics and quality placeholders); independently recomputed each numeric statistic from formal valid rows and checked all missing values remain null. All native artifact paths exist. Schedule, flags, prompt/generated counts, offload, exit codes and cleanup verified. No raw data promoted into approved results. Older partial-session records remain separate.

Final read-only five-second snapshot: available RAM 20.84 GiB, drive free 798.85 GiB, CPU mean 4.53%, GPU mean 2.82%, GPU temperature 44 C, device VRAM used 859 MiB, reported free 7033 MiB, AC connected. Zero residual llama processes. No model quantization, new software, driver/OS/system settings changes, administrator operations, other-project changes, WSL/Docker execution, commit or push. No intentional/observed external project writes; full-system snapshot comparison NOT VERIFIED.

**Conclusion: P1.3 PASS**, complete FP16 performance baseline on the native Windows CPU and GPU under this protocol. P1.4 remains NOT EXECUTED and requires separate matching quality pilot evidence and authorization. P2 remains NOT EXECUTED. Preserve the full-precision formal ledger and protocol for subsequent precision comparisons.
