# P2.1 — Post-Training Quantization (PTQ) experimental design

**Date:** 2027-01-02. **Design status: PASS; execution: NOT VERIFIED / not authorized in P2.1.** This is an extension of the immutable P1 protocol v1.1.1, not a protocol revision. The machine-readable plan is [`configs/quantization-experiment.json`](../configs/quantization-experiment.json). No output model or inference was created/run in this stage.

## 1. Research question and verified starting point

What changes in model size, memory, inference speed, latency and task quality when the same Qwen2.5-1.5B-Instruct weights are post-training quantized, with everything else held fixed? PTQ converts already-trained weights without retraining or updating the original weights. This design uses the stock quantizer without an external importance matrix or calibration corpus; it is weight quantization, not training, activation quantization as an experimental variable, or KV-cache quantization.

| Verification | Observed in P2.1 |
| --- | --- |
| Source | `models/qwen2.5-1.5b-instruct-fp16.gguf` |
| Size | 3,560,416,288 bytes (3.560416 GB; 3.315896 GiB) |
| SHA-256 | `fc89e330deb3fd8fa560f1c0f35a1e2b8da96d59e13445559ed190307a6f5649` — matches both P1 config and approved baseline, PASS |
| GGUF header | `GGUF`, version 3, 339 tensors, 26 metadata entries — PASS (header only) |
| Provenance | Qwen official GGUF repository, [source](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF), reported revision `91cad51` (P1 record) |
| Approved FP16 baseline | `results/approved/fp16-baseline.json`, SHA-256 `fa2f30b11df75b868263179f480a640ed01fefe12c5d78b85a4486718481db85` |
| P1 config | `configs/baseline-benchmark.json`, SHA-256 `749aae02b8884d8be5901d66ae8f593494bae960d61cb2980d09c7f93cd17c7b` |
| P1 methodology | `docs/benchmark-methodology.md`, SHA-256 `ce6fba93a3332f965ae77b653b249e1aff4a75970cd18eb9b21747799cbc3a2b` |

The latter two hashes match the approved baseline's analysis provenance. FP16 inference used v1.1.0; the v1.1.1 change only makes rationale optional for a score of 1 (still required for 0). It did not change inference or scores. FP16 remains the reference, not a new experiment.

## 2. Runtime inspection (read-only)

The existing P0/P1 runtime record pins llama.cpp `b13368`, commit `7b923e60af99239b876f33c192b736623ab573cf`. Both installed quantizer launchers are 10,240 bytes with SHA-256 `0b70b898e1ec6da9f2b86de6c90826d5979e788d2d696f43e07954abd664b2bc` (identical launcher hashes alone do not establish identical DLLs). From the repository root, both `tools/llama.cpp/cpu/llama-quantize.exe --help` and `tools/llama.cpp/cuda/llama-quantize.exe --help` produced usage and supported types, with exit code 1 on the help path. This is a successful help inspection, not a successful quantization or new independent build identity test. The usage is `model-f32.gguf [model-quant.gguf] type [nthreads]`; help also explicitly refers to 16-bit source input. The following exact names and type codes were present in both:

| Format | Type code | Supported by both help outputs |
| --- | ---: | --- |
| Q8_0 | 7 | PASS |
| Q5_K_M | 17 | PASS |
| Q4_K_M | 15 | PASS |

Help also lists `--allow-requantize`, `--pure`, `--imatrix`, tensor overrides, `--dry-run`, and target-size/target-bpw options. None will be used. Help's example sizes/perplexity changes refer to **Llama-3-8B**, not this Qwen model; they are not experimental predictions. No model-related command, including quantizer dry-run, was executed. CPU runtime is selected for all conversions to avoid a backend confound; CUDA remains an inference backend only. The portable adjacent DLLs stay in place. Recheck help, pinned release provenance and executable/DLL inventory hashes before the authorized conversion; actual dynamically loaded DLL enumeration is NOT VERIFIED.

## 3. Quantization formats and theoretical trade-offs

Weights are stored as lower-bit codes with shared scaling information; kernels reconstruct approximate values or compute directly from the codes. A scale maps the integer code to a weight magnitude; an offset/minimum allows an asymmetric range. A group shares these parameters, saving space relative to storing each as FP16, at the cost of approximation error. In a K-quant superblock, subblock scales and minima themselves are compactly encoded.

| Base tensor type | Block structure | Bytes per block | Effective base bits/weight | Pure payload / FP16 payload |
| --- | --- | ---: | ---: | ---: |
| FP16 | 1 weight, 16-bit float | 2 | 16 | 100% |
| Q8_0 | 32 signed 8-bit codes + one FP16 scale | 34 | 8.5 | 53.125% |
| Q5_K | 256 weights (8 groups of 32); 128-byte low bits + 32-byte high bits + 12-byte packed 6-bit scales/mins + two FP16 superblock factors | 176 | 5.5 | 34.375% |
| Q4_K | 256 weights (8 groups of 32); 128-byte codes + 12-byte packed 6-bit scales/mins + two FP16 superblock factors | 144 | 4.5 | 28.125% |

Effective bits/weight = block bytes × 8 / weights per block. Q8_0 approximates a weight with scale × signed code. Q4_K/Q5_K use group scale and minimum reconstructed from superblock factors (conceptually scale × code − minimum). `Q5_K_M` and `Q4_K_M` are **mixed** recipes, not uniform Q5_K/Q4_K for every tensor: the quantizer may select higher-precision types (e.g. Q6_K) for sensitive tensors and leave some tensors unquantized. Exact tensor selection depends on architecture and build; inspect the actual type inventory rather than assume a particular mix. The table describes base blocks, not effective whole-model bpw or actual output GGUF file size. Metadata, alignment, higher-precision weights and tokenizer data change the realized size. Compute tensor-weighted payload bpw = 8 × summed tensor storage bytes / summed tensor element counts; separately report whole-file bytes (and if desired whole-file bits/element including overhead, clearly labeled). Never divide by an approximate marketing parameter count for exact bpw.

- Q8_0 hypothesis: smallest approximation error among these three choices, comparatively modest compression, potential bandwidth gains.
- Q5_K_M hypothesis: middle ground in size and potential quality retention.
- Q4_K_M hypothesis: strongest compression and greatest potential quantization error. Smaller weights may improve throughput when bandwidth-bound, but dequantization/kernel performance, CPU vector instructions, GPU architecture, mapping and transfer overhead may reverse expected speed ordering. F16 KV and compute buffers do not automatically shrink with weight quantization. None of the hypotheses is a measured result; no accuracy, speed or exact file size is predicted.

Technical references: [GGML block definitions](https://github.com/ggml-org/ggml/blob/master/src/ggml-common.h), [llama.cpp quantization documentation](https://github.com/ggml-org/llama.cpp/blob/master/tools/quantize/README.md). These upstream master references explain the formats/concepts; the pinned commit's source was not accessible during inspection, so build-specific recipe behavior must be established from derived artifacts. Local help is authoritative for supported CLI syntax in this build.

## 4. Future conversion design — not executed

Use three independent conversions, sequentially in descending nominal precision Q8_0 → Q5_K_M → Q4_K_M. Each reads **the same immutable FP16 path**; never feed a quantized output back into the quantizer. Four CPU threads are explicitly requested for conversion only, chosen to keep resource use bounded; conversion duration is a separately logged operational observation, not inference throughput. No `--allow-requantize`, `--pure`, `--imatrix`, custom tensor overrides, target size/bpw, or GPU conversion. Do not alter metadata manually.

The following PowerShell commands are templates for a future explicitly authorized session. They assume a unique validated session ID in `$session` and a newly created empty staging directory under the repository. Do not run them now. Capture stdout/stderr and timeout via a future project-local subprocess runner rather than launching unattended shell commands.

```powershell
& .\tools\llama.cpp\cpu\llama-quantize.exe 'models/qwen2.5-1.5b-instruct-fp16.gguf' "models/quantized/.staging/$session/qwen2.5-1.5b-instruct-q8_0.gguf" Q8_0 4
& .\tools\llama.cpp\cpu\llama-quantize.exe 'models/qwen2.5-1.5b-instruct-fp16.gguf' "models/quantized/.staging/$session/qwen2.5-1.5b-instruct-q5_k_m.gguf" Q5_K_M 4
& .\tools\llama.cpp\cpu\llama-quantize.exe 'models/qwen2.5-1.5b-instruct-fp16.gguf' "models/quantized/.staging/$session/qwen2.5-1.5b-instruct-q4_k_m.gguf" Q4_K_M 4
```

After validation only, publish each staged file to `models/quantized/` with its unchanged basename. Never overwrite an existing final or staging path; stop for manual disposition if there is a conflict. Resolve paths and reject external junctions/reparse paths. Use explicit repo-local interpreter, TEMP/TMP/TMPDIR/cache paths under `cache/`, offline operation, no installs/elevation, no persistent settings. Set subprocess cwd to repository root, preserve adjacent DLLs, remove inherited `LLAMA_ARG_*` and reuse the harness environment policy. All three model outputs, stages and raw logs are Git-ignored.

### Resource gates, disk and failure policy

Retain P1 resource gates before every conversion as well as inference where applicable: 8 GiB available RAM, 5 GiB project disk free reserve, CPU utilization ≤15%, AC power and the same GPU/device checks (when GPU samples are accessible, utilization ≤30% and temperature ≤65°C on both CPU and GPU runs; GPU runs additionally require available telemetry and 5120 MiB free VRAM), 5-second observation and 120-second wait limit, ≥15-second cooldown. Record GPU state during CPU conversion; do not use GPU to convert. Conversion is additionally subject to a conservative **planning reservation**, not an estimate of actual output size: allow up to three source-sized output allowances (10,681,248,864 bytes), 1 GiB log/staging overhead, plus 5 GiB free reserve = 17,123,699,808 bytes (~15.95 GiB) before starting a complete session. Recheck remaining allowances + overhead + reserve before each conversion and monitor disk/RAM during the process; stop if free reserve would be breached or memory pressure makes continuation unsafe. Initial observed D: free space was 857,724,829,696 bytes (798.82 GiB), PASS for this budget at inspection only; future availability/resource gates must be rechecked. The source is already present; rename the verified staging file on the same volume without duplicate copy. Do not rely on pure-block compression ratios for disk safety. This is a budget, not a proven bound on arbitrary runtime artifacts.

Proposed conversion-only timeout: 900 seconds per conversion, monotonic; not the P1 inference timeout (180 seconds). On timeout, nonzero exit, source mutation, resource gate failure, invalid structure, unexpected tensor mix or output collision: stop further conversions, terminate only owned process/process tree, verify cleanup, retain partial file in ignored staging and logs, mark FAILED/BLOCKED with reason. No automatic retry or deletion; do not promote failed files. New session requires explicit authorization. If external writes, dependency or system changes are needed, stop under AGENTS.md.

### Raw logging and identity

Session ID `UTC timestamp-p2-quantization-random suffix`; per precision unique attempt ID, source hash before each operation and after each operation, command argv (sanitized), tool/DLL hashes, UTC times, monotonic duration, exit/timeout, resource snapshots, stdout/stderr (original bytes if decoding fails), native tensor/quantization diagnostics, output size and SHA-256, status and reason, cleanup verification. Use `benchmarks/raw/p2-quantization/<session>/` with `manifest.json`, `attempts.jsonl`, individual `stdout.log`, `stderr.log`, `integrity.json`, optional telemetry. Keep failed/blocked rows, stages and prior sessions intact. Output SHA-256 values are unknown until generation; compute after completion, independently rehash after publish and before later use, and record in a reviewed manifest. SHA equality verifies byte identity, not semantic quality. Verify FP16 hash and size again after the complete session.

## 5. Artifact and inference acceptance gates (future authorization required)

1. Inspect output GGUF header, version, metadata and all tensor descriptors without inference; reject truncation, impossible sizes, unknown/unexpected tensor codes, invalid block divisibility, overlapping/out-of-range tensor payloads, invalid alignment or missing tensors. Compare architecture, dimensions/shapes, names, count, vocabulary/token IDs, special tokens, chat template/context metadata to source; preserve source structure (expect 339 tensors; explain any discrepancy before continuing). Allow only expected quantization metadata/type/payload/offset changes, and record actual differences, tensor count/element count by storage type, file bytes and effective bpw. A name suffix or `general.file_type` alone is insufficient; require quantizer diagnostics and inventory consistent with requested recipe. Use existing compatible read-only inspection utilities or a bounded standard-library GGUF reader if needed; no new dependencies. Stop if integrity cannot be established.
2. Copy the baseline config into a new ignored `configs/local/p2-<precision>.json` only after artifact verification. Preserve all immutable sections; set `model.precision`, `path`, actual `expected_sha256`, actual `expected_size_bytes`, `source_fp16_sha256`, and `quantization_provenance` (session, command, build/hash and artifact verification). Keep `model.id`, `format`, revision and source heritage. Do not enable quantization in the P1 config. Existing `src/benchmark_harness.py` guards immutable sections; P2 design JSON is not itself a runnable benchmark config.
3. For each variant, use the existing harness `dry-run`, `inspect`, `prepare` in authorized validation, compare generated prompt manifest with FP16 reference `benchmarks/raw/20270102T035125Z-1.1.0-tokenizer-a93b46a6/prompts.json` (verified digest from baseline `source_sha256`). Match exact UTF-8 prompt SHA and token IDs, inclusive of special/BOS, and verify chat template/tokenizer equivalence. For performance pass both `--prompt-manifest` and `--reference-prompts`. Any drift blocks comparison; do not regenerate different text to force a match. `prepare` loads tokenizer metadata and is deferred, as are model-loading pilots.
4. Minimal performance pilot per candidate: CPU/GPU × P128-G128/P512-G128 (four inference requests). Use completion raw mode, ignore EOS, exact native 128 or 512 prompt tokens and 128 generated samples; native timing denominator may be 127 eval runs, not inferred emission count. Require correct mode/settings, native layer evidence CPU 0/29 and CUDA0 GPU 29/29, no fallback, exit 0, model load successful, process cleanup and telemetry/metric status. Keep pilot separate and require all four checks pass before formal performance. Verify VRAM using sampled device readings alongside logs, not merely a successful exit.
5. Quality pilot per candidate: one objective and one subjective item on each backend (four requests per existing harness plan). `llama-cli` built-in chat template, no extra system prompt, normal EOS, cap 128; check extraction, exact-match scoring and blind export without modifying questions/rubrics. Require actual backend offloading, valid termination, cleanup. Answers need not equal FP16 for a valid quality test; an incorrect but valid answer is scored under the protocol, not silently retried.
6. Require all relevant pilots PASS and separate explicit authorization for each formal stage. Retain all failures, incomplete attempts and gate evidence; no automatic retry, no outlier deletion. Unsupported optional metrics are null/NOT VERIFIED; missing required evidence blocks the trial. A change in runtime, tokenization, offload, conditions or protocol breaks matched comparison; stop, document and seek approval, not silently adapt.

## 6. Experiment matrix and controls

| Precision | Conversion | Perf pilot | Warm-ups | Formal perf (CPU/GPU × 2 workloads × 5) | Quality pilot | Formal quality (24 × 2) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| FP16 (existing) | — | existing | 4 | 20 | existing | 48 |
| Q8_0 | 1 | 4 | 4 | 20 | 4 | 48 |
| Q5_K_M | 1 | 4 | 4 | 20 | 4 | 48 |
| Q4_K_M | 1 | 4 | 4 | 20 | 4 | 48 |
| **New P2 planned** | **3** | **12** | **12** | **60** | **12** | **144** |

Formal comparisons use four performance groups per precision (five repetitions each), not pooled across backends/workloads. Per candidate quality includes 32 objective and 16 subjective responses; across P2 this is 96 objective and 48 subjective responses (192 binary rubric ratings). Existing FP16 baseline is not rerun. Use precision order above, separate sessions for each precision and track; within each session use the exact P1 warmup and measured round order and quality alternating-backend order. Precision order is an operational choice, not randomized or counterbalanced across variants; time/thermal/drift may confound cross-precision comparisons. Record actual environment and match gates, never change power settings.

All P1 controlled variables remain unchanged: 1024 context; 4 CPU/batch threads; batch/microbatch 128; F16 K/V caches; flash attention off; mmap on, mlock off; temperature 0, requested seed 42; one stream/request, fresh process, internal warmup; offline; 180 s timeout; 15 s minimum cooldown; identical preflight thresholds, frozen raw prompt text/IDs and 24 frozen quality questions; no speculative settings or persistent server. The authoritative definitions and schedule are in the pinned JSON rather than duplicated or reinterpreted here. Same reviewer/rubrics/translation approach where practicable; hide precision, backend, timings and other outputs until ratings saved; score 0 requires short justification (score 1 optional); preserve all human scores/reasons. Report intent-to-test and valid-only objective accuracy and subjective rubric score separately, with coverage/category/criteria. Do not use external scoring services.

## 7. Comparison and reporting

Use approved FP16 full-precision statistics from P1.5. For orientation its mean native generation speeds (CPU P128, CPU P512, GPU P128, GPU P512) are 15.004, 14.866, 96.256, 91.766 t/s; objective accuracy = 9/16 each backend; subjective CPU = 30/32, GPU = 32/32. These are existing measured FP16 values, not P2 outcomes. For each matched group keep all native metrics, n scheduled/valid/failed/available, mean, sample SD (n−1), median, min, max. Preserve JSONL, CSV/native logs, separate warmups/pilots and formal rows. Use the existing P1 measurement definitions, including sampled process RAM and device-wide VRAM, power and observed-interval energy; never substitute GPU device power for CPU, process-specific, or whole-system power. TTFT/TTFV/response-only latency not available in FP16; do not manufacture values or ratios. Native completion load and full wall latency distinct. No imputation.

Let B be FP16 and C candidate, matched by backend, workload, metric and comparable conditions. Size/memory/latency reduction = 100 × (B−C)/B; compression = B/C (file bytes); throughput speedup = C/B; latency speedup = B/C; quality change in percentage points = C_percent−B_percent, separately for objective and subjective. Absolute resource reduction B−C. Use exact file bytes and unrounded group means. For missing, invalid or nonpositive denominator, null/NOT VERIFIED; incomplete cells descriptive only. Avoid ratios of noisy/near-zero CPU VRAM deltas. Report baseline and candidate denominators and coverage. Follow [`P1.5 analysis`](fp16-baseline-analysis.md) and approved comparison formulas. Only reviewed sanitized summaries belong in `results/approved/`.

## 8. Limitations and status

Small sample, one machine/runtime/model family, short prompts/context, no formal statistical significance or generalization; single rater, translation assistance, potential rubric inconsistency, no independent agreement, post-score pre-unblinding rationale revision; device-level sampled rather than process-specific telemetry, unavailable TTFT and CPU/system power, and no full-system snapshot. No calibration/evaluation corpus beyond the existing frozen task set; the experimental quality results will not establish general language-model quality. Mixed-tensor allocation, actual compression, actual inference compatibility/speed/quality and real conversion resource usage remain NOT VERIFIED.

| Check | Status |
| --- | --- |
| FP16 model identity, size, SHA and GGUF header | PASS |
| P1.5 baseline/config/methodology hash consistency | PASS |
| Both quantizer help paths list all three target formats | PASS |
| Independent conversion, storage, validation, benchmark and comparison design | PASS |
| Git exclusions for proposed models, logs and local configs | PASS |
| Disk space against planning budget at inspection | PASS |
| Actual conversion, output integrity/hashes/type mix, CPU/GPU inference and measurements | NOT VERIFIED (deferred) |
| Full-system external-write audit | NOT VERIFIED; no observed or intentional external writes |

Stop at P2.1. No quantization, inference, dependency installation, system changes, model modification, commit or push is authorized by this design. Future work requires explicit authorization.
