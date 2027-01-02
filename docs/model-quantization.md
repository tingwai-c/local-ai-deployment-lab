# P2.2 - Model quantization (initial session and authorized continuation)

**Final status (2027-01-02): COMPLETE / PASS.** All three independent artifacts passed GGUF structural and byte-identity acceptance under the narrowly authorized trailing-singleton clarification. Q8_0 was revalidated without requantization; Q5_K_M and Q4_K_M each ran once in the continuation. The original failed acceptance and two blocked attempts remain intact. See the continuation below and the sanitized [artifact manifest](../results/approved/quantization-models.json). Inference remains NOT VERIFIED.

## Historical initial session (unchanged evidence)

**Date:** 2027-01-02. **Status: INCOMPLETE / FAIL at strict artifact acceptance.** P2.2 was authorized for one sequential conversion session; Q8_0 conversion returned exit 0, but its staged GGUF failed the exact tensor shape comparison. The subsequent Q5_K_M and Q4_K_M attempts were blocked, not launched, under the approved stop-on-first-failure rule. No model was promoted and no inference was run. Do not treat the diagnostic size as an approved benchmark artifact or silently adjust the integrity gate.

## 1. Provenance and execution setup

The unchanged [P2.1 design](quantization-methodology.md), [design JSON](../configs/quantization-experiment.json), [P1 protocol](benchmark-methodology.md) v1.1.1, and [approved FP16 baseline](../results/approved/fp16-baseline.json) were used. The baseline/config/methodology SHA-256 checks passed. Source FP16 was independently checked before the session, before and after Q8_0, and at session end: size 3,560,416,288 bytes, SHA-256 `fc89e330deb3fd8fa560f1c0f35a1e2b8da96d59e13445559ed190307a6f5649` at every checked point. GGUF V3, 339 tensors, 26 metadata fields. Source tensor storage: 198 F16 and 141 F32 tensors. Source remains unchanged.

The CPU runtime reported `1.2.0-dev (build 13368, commit 7b923e60a)`, Clang 22.1.8, Windows x86-64 via `llama-cli.exe --version` (version probe only). CPU `llama-quantize.exe` SHA-256 `0b70b898e1ec6da9f2b86de6c90826d5979e788d2d696f43e07954abd664b2bc`, matching P2.1; all adjacent CPU DLL inventory hashes matched P1 approved baseline. Actual loaded DLL enumeration NOT VERIFIED. Help listed all three exact format names and codes. The executable, adjacent DLLs and existing settings were unmodified.

Session: `20270102T093428Z-p2-quantization-9b8ce6f5`. Raw root (ignored): `benchmarks/raw/p2-quantization/20270102T093428Z-p2-quantization-9b8ce6f5/`.

The standard-library runner `src/quantization_runner.py` records unique attempts; uses repository-local environment, CPU executable, Job Object cleanup, 900 s conversion timeout, original stream capture and monitored disk/memory; exact shape acceptance remains as implemented. The 8 GiB available-RAM gate was also used as a conservative stop guard during execution; a 1 GiB overhead guard above 5 GiB disk reserve was used to stop before the reserve is breached. These conversion-only implementation decisions do not change P1 inference protocol. The initial complete-session disk budget was passed. The runner adds no dependencies.

## 2. Actual conversion and resource observations

The verified output paths were absent and ignored before launch. No requantization, imatrix, custom tensor overrides, GPU conversion, `--pure`, or added flags. The only executed quantization argv was:

```powershell
& .\tools\llama.cpp\cpu\llama-quantize.exe 'models/qwen2.5-1.5b-instruct-fp16.gguf' 'models/quantized/.staging/20270102T093428Z-p2-quantization-9b8ce6f5/qwen2.5-1.5b-instruct-q8_0.gguf' Q8_0 4
```

| Field | Q8_0 observed |
| --- | --- |
| Start (UTC) | 2027-01-02T09:34:35.233695Z |
| Finish (UTC) | 2027-01-02T09:34:40.529788Z |
| Wall time | 5.2970 s (process launch through cleanup) |
| Exit / timeout / owned tree cleanup | 0 / false / PASS |
| Preflight RAM / disk | 17.274 GiB / 798.818 GiB |
| Preflight CPU / GPU mean utilization | 7.206% / 17.882% |
| Preflight GPU temperature / free VRAM | 53 C / 6051 MiB |
| AC | connected |
| Preflight gate | PASS |
| Sample count | 17 |
| Peak sampled process working set / private bytes | 4438.184 / 1162.434 MiB |
| Minimum sampled system available RAM / disk free | 11.872 / 797.054 GiB |
| Peak sampled system CPU utilization | 29.443% (under active work, not entry gate) |
| Peak sampled GPU device utilization / used VRAM | 19% / 1841 MiB |
| Whole-system, CPU or process-specific power | NOT VERIFIED |

Telemetry is sampled and not an instantaneous peak; GPU readings are device-wide, not quantizer-specific. Conversion time is not inference latency or throughput. Native final diagnostics indicate model size 3389.80 MiB (16.0013 BPW) and quantized tensor payload 1801.09 MiB (8.5019 BPW), distinct from whole GGUF file size.

## 3. Structural acceptance failure and read-only diagnosis

The native quantizer produced a complete-looking staging file. The reader checked GGUF V3, bounded metadata and tensor descriptions, alignment, block divisibility, nonoverlapping in-range extents, and parsed all 339 descriptors. Strict exact shape comparison then failed, triggering the approved fail-closed behavior. No final model rename took place. Do not infer usable model status from the native exit code.

Subsequent **read-only** diagnosis (not a retry or a changed acceptance decision) found all 339 source and output tensor names match and all 339 shape discrepancies consist solely of trailing unit dimensions added to length four. Examples:

| Tensor | Source stored shape | Staged stored shape |
| --- | --- | --- |
| `blk.0.attn_v.weight` | `[1536, 256]` | `[1536, 256, 1, 1]` |
| `blk.4.attn_k.bias` | `[256]` | `[256, 1, 1, 1]` |
| `blk.25.ffn_up.weight` | `[1536, 8960]` | `[1536, 8960, 1, 1]` |

All 1,777,088,000 tensor elements are accounted for on each side, and dimensions are numerically equivalent if terminal unit padding is ignored. This is evidence of a serialization-rank difference, not proof of corruption or successful model loading. The sole metadata difference (by value/type digest, independent of serialization order) was `general.file_type` from 1 to 7. Architecture, context, tokenizer vocabulary/merges/special IDs and chat template metadata were byte-identical. No trailing file bytes were detected. The actual tensor composition matches the requested Q8_0 recipe:

| Tensor type | Count | Elements | Payload bytes |
| --- | ---: | ---: | ---: |
| Q8_0 | 198 | 1,776,943,104 | 1,888,002,048 |
| F32 | 141 | 144,896 | 579,584 |
| Total | 339 | 1,777,088,000 | 1,888,581,632 |

Payload effective bpw 8.501916087; whole-file bpw including overhead 8.528733244. All diagnostics (including exact shape differences, per-tensor descriptors and metadata hashes) are stored in `post-failure-diagnostic.json` alongside original stdout/stderr and telemetry. The original FAIL is retained in `attempts.jsonl` and `summary.json` and has not been reclassified.

## 4. Actual staged output size (not an accepted artifact)

| Precision | Bytes | GB (decimal) | GiB | Reduction vs FP16 | Compression ratio | Acceptance |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| FP16 reference | 3,560,416,288 | 3.560416288 | 3.315896064 | 0% | 1.0000x | PASS (P1) |
| Q8_0 staged only | 1,894,538,688 | 1.894538688 | 1.764426649 | 46.788843% | 1.879305x | FAIL (exact shape gate) |
| Q5_K_M | unavailable | unavailable | unavailable | unavailable | unavailable | BLOCKED |
| Q4_K_M | unavailable | unavailable | unavailable | unavailable | unavailable | BLOCKED |

The Q8_0 diagnostic SHA-256 is `8b1b72c20c081b8c18a13c8df51b847ac69bae50b0bc4ffabd4acb8f7c00cb34`. The actual staging file is still at its original path in the executed command. Formula: reduction = 100 * (FP16 bytes - candidate bytes) / FP16 bytes; compression ratio = FP16 bytes / candidate bytes. These values describe the observed staging file, not a validated P2 benchmark model. No result or hash is invented for either unexecuted candidate. No variant benchmark configuration was created.

## 5. Validation, safety and next decision

| Check | Result |
| --- | --- |
| Original model hash and size unchanged | PASS |
| Baseline/protocol, runtime identity and adjacent CPU DLL hashes | PASS |
| Initial disk/paths/Git protection and Q8_0 preflight | PASS |
| Q8_0 native process exited 0; owned process tree cleaned up | PASS |
| Q8_0 exact shape comparison | FAIL |
| Q8_0 promotion and accepted artifact integrity | NOT VERIFIED / not promoted |
| Q5_K_M, Q4_K_M conversion | NOT VERIFIED / BLOCKED |
| Final FP16 hash and generated model/raw log ignore rules | PASS |
| P2.3 inference validation / formal benchmark | NOT VERIFIED / not executed |

End-state snapshot: available RAM 16.330 GiB, free disk 797.054 GiB, AC connected, GPU temperature 54 C, device memory used 1862 MiB. No residual llama-quantize, llama-cli or llama-server process found at the final read-only process check. No system installation, elevation, system configuration, other-project change, commit or push. No intentional or observed writes outside the repository; no full-system comparison.

**Next decision (explicit authorization required):** propose accepting *only* trailing unit-dimension padding for tensor descriptor comparison, while checking identical tensor names, logical dimensions after removing trailing ones (never internal dimensions), exact element counts, byte bounds/alignment and all unchanged tokenizer/architecture metadata. This would be a documented artifact-validation clarification, not an inference protocol change. Review the existing Q8_0 staging artifact again without requantizing; if authorized and all acceptance checks pass, publish it and continue the remaining two independent operations in a separately identified authorized continuation, preserving the aborted session. Do not automatically retry, promote, change validation rules or execute P2.3. P2.2 remains incomplete.

## 6. Authorized continuation and validation correction

The user explicitly authorized the proposed narrow correction on 2027-01-02 before continuation, with the requirement to retain the original failure record, add regression tests, revalidate the existing Q8_0 without another conversion, and only then run the two unlaunched formats. This is an artifact-reader correction, **not** a revision to benchmark protocol v1.1.1 or the original P2.1 design. All pinned baseline, protocol-config, methodology and design hashes remain unchanged.

Verification basis: GGUF stores tensor rank and extents; the upstream [GGUF reader](https://github.com/ggml-org/llama.cpp/blob/master/ggml/src/gguf.cpp) initializes omitted trailing GGML extents to 1. This is upstream reference, not a separately verified source checkout of b13368. The actual local b13368 output independently demonstrated the behavior in every Tensor descriptor. For the supported ranks 1–4, `padded_shape` extends each stored shape to length four using only trailing ones. Equality of the resulting tuples plus exact element-count equality is required. Internal dimensions, order, non-unit appended extents, invalid rank, nonpositive dimensions, tensor names/count, metadata, recipe inventory, native diagnostics and all parser extent/alignment/block checks are not relaxed. No model bytes are altered by normalizing descriptors for comparison.

Added `tests/test_quantization_runner.py`: 15 deterministic regression cases, including exact shape, padding/removal, internal singleton, same-element reshape, non-unit append, invalid rank/dimensions, per-tensor/total count, name, metadata, recipe, file type, diagnostics and trailing-data rejection. The complete existing + new unit suite passed **28/28** without inference.

Continuation session `20270102T095007Z-p2-quantization-c4b8731f`. The runner's explicit `--resume-session` requires a matching previous FAIL exclusively for shape comparison, native exit 0, process cleanup, confirmed prior hashes/argv, and later candidates not launched. It records the new acceptance separately, links historical Q8_0 logs and conversion time, and hashes every original session file before and after the continuation; all hashes match. Original `attempts.jsonl` still records FAIL/BLOCKED/BLOCKED; new `attempts.jsonl` records PASS/PASS/PASS. Original stage file size and SHA-256 matched the diagnostic record before acceptance; Q8_0 was renamed, not converted or copied, then hashed again. No additional Q8_0 quantizer process was launched. New conversions used the original FP16 path, four CPU threads, unchanged timeout/gates/monitoring and cooldown. Only these two new conversion argv were executed:

```powershell
& .\tools\llama.cpp\cpu\llama-quantize.exe 'models/qwen2.5-1.5b-instruct-fp16.gguf' 'models/quantized/.staging/20270102T095007Z-p2-quantization-c4b8731f/qwen2.5-1.5b-instruct-q5_k_m.gguf' Q5_K_M 4
& .\tools\llama.cpp\cpu\llama-quantize.exe 'models/qwen2.5-1.5b-instruct-fp16.gguf' 'models/quantized/.staging/20270102T095007Z-p2-quantization-c4b8731f/qwen2.5-1.5b-instruct-q4_k_m.gguf' Q4_K_M 4
```

## 7. Final accepted artifacts (actual measurements)

| Precision | File bytes | GB | GiB | Reduction | Compression | Tensor payload bpw | Whole-file bpw |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FP16 | 3,560,416,288 | 3.560416288 | 3.315896 | 0% | 1.0000x | 16.0013 (native) | - |
| Q8_0 | 1,894,538,688 | 1.894538688 | 1.764427 | 46.788843% | 1.879305x | 8.501916 | 8.528733 |
| Q5_K_M | 1,285,500,864 | 1.285500864 | 1.197216 | 63.894647% | 2.769672x | 5.760182 | 5.786999 |
| Q4_K_M | 1,117,327,296 | 1.117327296 | 1.040592 | 68.618071% | 3.186547x | 5.003107 | 5.029924 |

All files now reside under `models/quantized/`. Actual, independently rehashed SHA-256:

| File basename | SHA-256 |
| --- | --- |
| `qwen2.5-1.5b-instruct-q8_0.gguf` | `8b1b72c20c081b8c18a13c8df51b847ac69bae50b0bc4ffabd4acb8f7c00cb34` |
| `qwen2.5-1.5b-instruct-q5_k_m.gguf` | `8095a20e1809ee6cf9056d76fc04e907d16348b98fe89ec5230779c8c7533b19` |
| `qwen2.5-1.5b-instruct-q4_k_m.gguf` | `1c317569216dd8b6169c5def536e18394b948468afb408b067e70c9840e53ad0` |

All three have GGUF v3, 339 tensors, 26 metadata keys, 1,777,088,000 tensor elements, 339 equivalent padding-only descriptor differences, and only `general.file_type` metadata changed (source 1, candidates 7/17/15). There is no claim about inference from this evidence.

| Tensor storage type | FP16 | Q8_0 | Q5_K_M | Q4_K_M |
| --- | ---: | ---: | ---: | ---: |
| F16 | 198 | 0 | 0 | 0 |
| F32 | 141 | 141 | 141 | 141 |
| Q8_0 | 0 | 198 | 0 | 0 |
| Q5_K | 0 | 0 | 169 | 0 |
| Q4_K | 0 | 0 | 0 | 169 |
| Q6_K | 0 | 0 | 29 | 29 |
| Total | 339 | 339 | 339 | 339 |

Both mixed recipes actually retained 29 Q6_K tensors, as well as 141 F32 tensors. The effective whole-tensor payload bpw is consequently greater than the nominal base block's 5.5/4.5 bpw. This is an observed property of this model and build, not a universal recipe or a measurement of model quality.

## 8. Conversion-only resource observations

| Metric | Q8_0 (historical conversion) | Q5_K_M | Q4_K_M |
| --- | ---: | ---: | ---: |
| Conversion start UTC | 09:34:35.233695 | 09:50:40.193643 | 09:51:23.561602 |
| Conversion wall seconds | 5.297 | 19.000 | 21.235 |
| Exit code / owned tree cleanup | 0 / PASS | 0 / PASS | 0 / PASS |
| Resource samples | 17 | 61 | 68 |
| Peak process working set MiB | 4438.184 | 4494.898 | 4495.262 |
| Peak process private bytes MiB | 1162.434 | 1108.688 | 1108.586 |
| Minimum available RAM GiB | 11.872 | 12.299 | 12.221 |
| Minimum disk free GiB | 797.054 | 795.855 | 794.747 |
| Peak sampled system CPU % | 29.443 | 34.799 | 30.661 |
| Peak sampled device GPU utilization % | 19 | 19 | 20 |
| Peak sampled device VRAM MiB | 1841 | 1873 | 1886 |

These are conversion observations, not comparable inference latency, throughput, process-specific GPU measurements or formal statistics. Raw continuation records include preflight snapshots, native stdout/stderr, telemetry, integrity descriptors and SHA-256. Q8_0's historical conversion telemetry remains only in the original session; its new acceptance row links that evidence rather than pretending another conversion occurred. Final session state: 16.677 GiB available RAM, 794.815 GiB free disk, AC connected, GPU 51 C and 1841 MiB used. All owned conversion processes terminated. Actual loaded DLL enumeration and full-system snapshot comparison NOT VERIFIED.

## 9. Final checks and handoff (not inference)

The original FP16 source hash, size, P1 baseline and protocol hash are unchanged. No final-file collision occurred; all three accepted model weights, staging paths, native logs and local benchmark configurations are ignored by Git. The actual accepted artifact manifest, `results/approved/quantization-models.json`, contains reviewed sanitized sizes, hashes, tensor inventories, conversion provenance and resource observations. `configs/local/p2-q8_0.json`, `p2-q5_k_m.json`, and `p2-q4_k_m.json` were created only after all acceptance checks; they inherit the unchanged P1 configuration and contain verified model size/hash/lineage/provenance. Static `read_config` validation passed for all three; no benchmark process was invoked. Original failed/blocked logs are retained without any byte change.

| Check | Final status |
| --- | --- |
| Regression tests (28/28) and narrowly corrected comparison | PASS |
| Q8_0 original artifact reused, no requantization | PASS |
| Q5_K_M and Q4_K_M one conversion each, sequential | PASS |
| All three GGUF artifact checks and published rehash | PASS |
| Original session evidence, FP16, P1 protocol and baseline unchanged | PASS |
| Git ignore, static config and process cleanup checks | PASS |
| P2.3 inference validation and all formal benchmark/quality runs | NOT VERIFIED / not executed |

No external project writes observed, no dependency installation, no admin operations, no system settings changes, and no commit/push. All new work was confined to the authorized repository. Stop after P2.2; inference validation requires separate authorization.
