# P1.1 - Experimental Design: FP16 Baseline Benchmark

**Date:** 2027-01-01  
**Status:** DESIGN REVISED; formal benchmark execution and quantization NOT VERIFIED. See P1.2 automation report for pilot evidence.
**Protocol:** `ladl-fp16-baseline-v1`, version 1.1.1 (user-approved revision). Machine-readable source of truth: [configs/baseline-benchmark.json](../configs/baseline-benchmark.json).

## Revision history

| Version | Date (local) | Change |
| --- | --- | --- |
| 1.0.0 | 2027-01-01 | Original design used llama-cli for both tracks. P1.2 found the pinned CLI lacks `--no-conversation`; raw performance was blocked. Original quality pilots and parser-correction history are retained in the automation report and ignored raw records. |
| 1.1.0 | 2027-01-01 | User-approved explicit split: `llama-completion.exe` for fixed-length raw-text performance and `llama-cli.exe` for conversational quality. Performance uses `--no-conversation --ignore-eos --verbose-prompt --no-escape`; quality retains normal EOS and original chat-template behavior. Fixed model/build, backends, settings, workloads, repetitions and scoring unchanged. No formal execution authorized. |
| 1.1.1 | 2027-01-02 | User-authorized minor revision: score 0 requires a short justification; score 1 does not. Authorized after FP16 human scoring but before backend unblinding. Reduces clerical burden without changing any scores, criteria, data, or other requirements; identical rule for FP16 and all future quantized models. |

The version 1.1.0 configuration SHA-256 was `d85d72c14fabeae0fb4609117c5872637c9eb9b6ab1267a6d1ccc8a0e7f130e4` and methodology SHA-256 was `e7f98acfe32732d7fb7b91baca4ce8514b3c9da788c93c5b0efe5ec5b57a05cb`. Existing inference sessions remain attributed to v1.1.0; v1.1.1 changes only the manual justification requirement, not inference or scoring. Historical files remain in Git history.

The version 1.0.0 configuration SHA-256 was `ba944a877083a2a11a513467d0e4e5500163e25043891ccfe053878b4f65a200`. Git history retains the prior methodology and configuration. New sessions record v1.1 hashes; never overwrite or merge pilot data from v1.0. Both tracks use pinned executables in the same existing CPU/CUDA directories; performance timing and token-counter provenance are completion-specific, not interchangeable with conversational quality or synthetic llama-bench.

## 1. What and why

Establish the unquantized FP16 GGUF reference before P2 post-training quantization (PTQ). Ask two separate research questions:

1. Performance: under the same model and fixed request workload, how fast and resource-intensive is native Windows CPU versus GPU inference? Later, how does precision change those measurements on each backend?
2. Quality: how reliably does the model solve a frozen collection of objective and subjective tasks? Later, how does the same collection reveal quality changes after quantization?

A fixed-length performance workload intentionally forces generation and is not an accuracy test. Quality prompts permit natural stopping and evaluate actual task responses, not speed. A combined performance/quality score would confound these questions. P0 is feasibility evidence, not the reference statistical sample.

### P0 evidence reviewed

| Record | Relevant findings and limitations |
| --- | --- |
| [Environment audit](environment-audit.md) / README | Windows x86-64 build 26300; 24 logical processors and 24 physical cores reported, 31.43 GiB usable RAM, RTX 5070 Laptop GPU (8151 MiB VRAM) and driver 616.56. Resource values are old snapshots, not run-time guarantees. |
| [Portable runtime](llama-cpp-setup.md) | CPU b13368, commit `7b923e60af99239b876f33c192b736623ab573cf`; CLI and bench help/version started successfully, not formal benchmarks. |
| [Windows CPU](cpu-inference-verification.md) | Verified FP16 file and three smoke tests; mean generation 10.47 t/s, prompt 94.07 t/s. 4 threads, context 1024, seed 42, 64-token maximum. No verified separate model-load duration. |
| [Windows GPU](gpu-inference-verification.md) | Same model and build, CUDA 13.5 portable runtime; 29/29 reported layer offload, mean generation 80.20 t/s, prompt 452.00 t/s. CPU-mapped tensors remain; GPU sampling is device-wide; GPU logs and cache conditions differed from CPU. |
| [WSL2](wsl2-linux-deployment.md) | Manually reported CPU 10.90 and GPU 76.60 generation t/s; 6/6 responses correct in small smoke tests; first GPU exit code missing. |
| [Docker](docker-container-deployment.md) | Manually reported CPU 11.33 generation t/s, 3/3 responses correct, all exits zero; GPU container inference unverified. Final service shutdown was manually reported. |

Windows native CPU/GPU is the primary comparison because both were tested locally and avoid WSL/container differences. Do not start WSL or Docker for P1. Linux results may motivate separately controlled future experiments; do not pool P0 means into P1 or draw cross-platform performance claims.

## 2. Model, variables and controls

| Variable | Protocol setting / reason |
| --- | --- |
| Model and precision | Existing Qwen2.5-1.5B-Instruct FP16 GGUF at `models/qwen2.5-1.5b-instruct-fp16.gguf`. Historical verified size 3,560,416,288 bytes (3.56 GB or approximately 3.316 GiB), SHA-256 `fc89e330deb3fd8fa560f1c0f35a1e2b8da96d59e13445559ed190307a6f5649`. Recheck size/hash before execution. FP16 refers to this GGUF artifact, not a claim every tensor is F16. |
| Runtime | Windows portable llama.cpp b13368, same source commit above. CPU binary under `tools/llama.cpp/cpu/`; CUDA binary under `tools/llama.cpp/cuda/`. Record executable and loaded DLL hashes, runtime version, device and selected backend. Different CPU/GPU builds are part of the treatment, not identical binaries. |
| Independent variables | P1: backend (CPU vs GPU) and input length (128 vs 512 tokens) for performance; backend only for the fixed quality set. P2: add quantization precision (Q8_0, Q5_K_M, Q4_K_M) as an independent variable. |
| Dependent variables | Model file size, native prompt processing and generation throughput, first-token/response timing, load/initialize duration, RAM/VRAM, power/energy where measurable, and separate quality scores. |
| CPU profile | Device none, zero GPU layers, no KV/operation offload. Reject unintended GPU compute. |
| GPU profile | CUDA0, all layers, KV and operation offload enabled, automatic fit disabled. Require log evidence for actual 29/29 reported layer offload and device use. It does not imply all tensors reside on GPU. Reject CPU fallback or reduced offload. |
| Fixed computation | Context 1024; generation and batch threads 4; batch and microbatch 128 tokens; K/V cache F16; flash attention off; memory mapping on, memory locking off; fit off on both profiles where supported. Explicitly verify supported settings, actual effective values and any backend-specific differences. |
| Fixed sampling | Temperature 0, seed 42, one stream/request, no concurrency, fresh context/process each request, no prompt-cache reuse; deterministic intent, not guaranteed identical cross-backend floating-point outputs. |
| Fixed environment | Same physical computer, OS build, portable binaries, driver, original model, AC power, existing power mode, cooling conditions as practicable, sampling tools/cadence and log level. No changes to OS settings, GPU clocks/power, services or drivers. Record uncontrollable conditions and deviations. |
| Fixed instrumentation | Equivalent logging (verbosity 5 and timestamps, separate files), process/telemetry collection on both CPU and GPU; same monotonic timing and response parsing rules. UTF-8 capture, preserve original bytes when decoding fails. |

The chosen context and 4 threads preserve P0 continuity, while batch/microbatch 128 and flash attention off are newly chosen reproducible controls, not previously verified settings or necessarily optimal settings. The CPU and GPU profiles deliberately differ in offloading only where required by the backend; CPU remains involved in GPU processing. The configuration is declarative; exact argv and flag support must be confirmed against the installed b13368 help and untimed pilot before any measured trials. In particular, raw/no-conversation, ignore-EOS, batch, KV cache, fit and flash-attention settings, log markers and exact token-count reporting must be checked. Do not silently use defaults or change workloads if unsupported. Block and version the protocol before starting measured runs. Version 1.1 selects the pinned llama-completion executable for performance and the pinned llama-cli executable for quality. llama-bench can be a separate versioned diagnostic microbenchmark, not an interchangeable replacement for real-text end-to-end performance data.

## 3. Performance track (fixed lengths, not scoring quality)

### Workload matrix

| Workload | Input evaluated tokens | Generated tokens | Context | Repetitions per backend |
| --- | ---: | ---: | ---: | ---: |
| P128-G128 | 128 | 128 | 1024 | 5 |
| P512-G128 | 512 | 128 | 1024 | 5 |

20 measured trials total (2 backends × 2 workloads × 5) plus 4 external warm-up trials per complete session. Internal runtime warm-up is kept enabled on every fresh process. The lengths represent shorter and medium requests with a constant output budget, fit within 1024 tokens, and keep CPU execution practical. They do not establish long-context, batching or maximum-throughput behavior. Every run has a 180-second timeout; no process or persistent listener may remain after testing.

### Prompt preparation and token validation (future authorized step)

Use raw UTF-8 prompts, no conversation/chat template. Construct a deterministic plain-English text with the literal prefix and repeating word cycle specified in the JSON. The original v1.0 search tried increasing word counts from 0 through 4096: prefix + first n words of the cycle joined by one ASCII space (retain the literal prefix's trailing space; no extra trailing newline). For each target, choose the first candidate whose native effective input token count equals the target, including any BOS/special tokens inserted by the runtime. Freeze text, UTF-8 byte hash and actual token IDs/counts in a local manifest before measurement; identical frozen text and token sequence on both profiles and P2. Version 1.1 freezes the first matching word counts (120 and 504) and UTF-8 and token-ID SHA-256 hashes in the tracked JSON; reproduce them deterministically and verify fresh native IDs on both builds before each new manifest. Use the completion verbose prompt and runtime counters for actual evaluation; no chat template. Use native tokenizer facilities available in the verified build and check actual evaluated prompt token counts in the pilot and measured runs. Do not count words or characters as tokens, assume identical tokenization from file type, or pad/truncate blindly. If an exact match or authoritative counts cannot be established, block the primary track and revise the protocol prospectively.

Request precisely 128 generated tokens using `--n-predict 128 --ignore-eos` for performance only (the latter suppresses EOS by a native logit bias). Quality uses the normal EOS behavior and a cap of 128. Ensure single turn/no chat stopping or other stopping conditions do not permit premature termination. Validate actual generated token count using native token events or an unambiguous native emitted/sampled counter, not retokenizing visible text or blindly equating eval-run counts with output tokens. Preserve native prompt/eval counts and timing denominator separately. If actual counts differ or cannot be verified, the attempt is invalid for fixed-workload comparisons. The performance text is not scored even if nonsensical.

### Warm-up, repetition and run order

1. After explicit execution authorization, validate model identity, CLI help and pilot instrumentation; pilot results are never measured samples. Record pilot and chosen settings, then freeze the configuration hash and prompt manifest before the measured session.
2. Take a five-second resource snapshot. Protocol gates: RAM available at least 8 GiB, project free space at least 5 GiB, system CPU utilization at most 15%, device GPU utilization at most 30%, GPU temperature at most 65 °C, GPU-profile VRAM available at least 5120 MiB. These are conservative chosen entry gates, not verified safety limits. Use mean idle utilization over the snapshot and last observed temperature/free memory (RAM/disk as applicable). If GPU VRAM or required backend resource data cannot be verified, do not run that GPU cell. A missing GPU sensor may be explicitly marked unavailable for CPU-only runs; do not mislabel an unverified condition as matched. Record existing AC/power mode and environment; no settings changes. If gates fail, wait at most 120 seconds then abort the affected session; do not kill unrelated workloads or adjust settings.
3. Run one discarded external warm-up for each backend/workload in the JSON order, using the exact measured configuration, plus the normal internal warm-up. Store warm-up logs with warmup=true, rep=0. The discarded run conditions filesystem/driver caches. Use a fresh process on each trial; no model or KV cache reused across trials. No OS cache flushing; measurements are warm-cache fresh-process, not cold-start-from-disk or preloaded-server tests.
4. Use the five predeclared round orders in the JSON, each containing all four conditions once. This interleaves backends/lengths instead of timing all CPU runs first. Each round is the repetition index (1 through 5); run one request at a time. Between executions wait at least 15 seconds and recheck the gates. Record thermal/power/load drift. The same order is retained for P2; it reduces but does not eliminate time/order effects.
5. Do not mix warm-ups, pilots, failed samples, other sessions or P0 records with valid measured samples. If interrupted or conditions have changed, keep partial records, mark incomplete and use a separately authorized full session with new ID for a fresh comparison. Never replace an inconvenient result or reset clocks/settings to improve results.

The quality track is executed separately so unpredictable response length and rating work do not affect the performance trial timing. GPU inference used a transient CLI loopback listener in P0; confirm the quality CLI does not expose an external endpoint and both selected tools terminate with all child processes. Completion performance does not require a listener. No persistent server and no external networking or AI services.

## 4. Quality track (fixed dataset, natural response length)

The JSON embeds the full original, synthetic **ladl-quality-v1** dataset (24 fixed items; no downloads, copyrighted datasets, personal data or external API). It is intentionally small and reviewable. Do not edit questions, accepted answers or rubric after viewing responses; any change requires a new dataset version and a new baseline. Freeze dataset/config hash; retain the exact prompts and chat template/default system treatment and token IDs per request where available. Use the model's built-in chat template for single-turn instruction tasks; no additional system prompt beyond the frozen template defaults. Same model, backend controls, sampling, context and threads; maximum generation 128 tokens, normal EOS/stopping enabled. Enforce context capacity preflight; no truncation of input. Each item is run once per backend (48 quality requests total), alternating CPU/GPU order with item index, using fresh processes, the same gates, cooldown and internal warmup. Do not treat it as 5 repeated quality runs; five repetitions apply to fixed-length performance.

| Type | Category | IDs | Count |
| --- | --- | --- | ---: |
| Objective | Arithmetic | O01–O04 | 4 |
| Objective | Logic | O05–O08 | 4 |
| Objective | Reading/extraction | O09–O12 | 4 |
| Objective | Instruction / formatting | O13–O16 | 4 |
| Subjective | Explanation | S01–S02 | 2 |
| Subjective | Summarization | S03–S04 | 2 |
| Subjective | Translation | S05–S06 | 2 |
| Subjective | Practical instructions/writing | S07–S08 | 2 |

### Objective scoring

An objective answer has a predetermined accepted string. Apply Unicode NFC and strip leading/trailing whitespace only; comparison is case-sensitive exact match. No removal of explanations, punctuation, Markdown or internal spaces. The prompts explicitly request the format. Example O01: “What is 17 + 28? Return only the integer.” Accepted: `45`; `45.` is not an exact match. Thus the objective metric measures joint correctness and format-following, not pure mathematical reasoning. Keep original and normalized answer; 1 for an exact match, 0 otherwise. Objective accuracy = correct / 16 scheduled items per backend; missing/failed output is 0, with valid-only accuracy (correct / number of successful outputs) and coverage reported separately. Report each category count and overall count.

### Subjective scoring

Each subjective item has four task-specific binary criteria in the JSON. Award 1 only if the criterion is satisfied, else 0; no half points. The criteria specify key factual content, fidelity, readability and requested format as appropriate. Example S03 asks for a two-sentence library summary; its four checks are weekday hours extended by two hours, unchanged weekend hours, both increased visits and greater staff workload, and no invented facts with at most two sentences. This is a reference rubric rather than an exact reference sentence, so valid paraphrases can succeed. Preserve raw replies and all entered justifications. A score of 0 requires a short justification; a score of 1 does not require one (optional). Use the same requirement for FP16 and every future quantized model. The total is 0–4 per item; normalized aggregate = points / (8 × 4) × 100, failed/missing outputs score zero; separately report valid-only score and coverage. Do not combine subjective score with objective accuracy.

Use anonymized response IDs, hide model precision/backend and performance data, randomize presentation with recorded order, and keep each rating before revealing other outputs for the same item. Prefer two independent human reviewers with per-criterion agreement and adjudication of disagreements; if only one is available, label results single-rater and preserve that reviewer and rubric for P2 where possible. No external LLM judge. Preserve all raw ratings, final adjudicated scores and reasons. A response ending at the 128-token cap is flagged as truncated; score actual visible content with the same rubric, not an imagined continuation. Report failure/truncation counts. This is not a broad standardized capability benchmark and does not establish generalization beyond these tasks.

## 5. Metrics and collection definitions

Use a high-resolution monotonic clock for elapsed timing, UTC for timestamps. Capture process start at launch request and exit when observed, stdout/stderr/runtime logs separately, and telemetry with monotonic sample times. Record the exact actual argv (sanitized for private paths), timestamps, counter sources, raw log excerpts and sampling gaps. Response boundaries must distinguish prompt echoes, startup banners, and log text from output. Check reliable streaming/flush behavior during the pilot: if first actual generated-token events are inaccessible, TTFT is NOT VERIFIED; the first visible text metric is a separately named proxy. Never subtract throughput estimates to fabricate timestamps.

| Metric (unit) | Operational definition / source |
| --- | --- |
| Model size (bytes; optional GB/GiB) | Exact file length plus SHA-256 before session; GB = bytes/1e9, GiB = bytes/2^30. Not runtime memory. |
| Prompt processing speed (tokens/s) | Native prompt-eval evaluated tokens / native prompt-eval duration, or native reported t/s. Record counts, time, precision and units. |
| Generation speed (tokens/s) | Native generation/eval count divided by native generation time, or native reported t/s with denominator. Runtime eval-run count can differ from emitted count; verify requested output count separately. |
| TTFT (ms) | Launch to first verified emitted response-token event, includes startup/load and prefill. Only report if identifiable and timestamp resolution reliable; otherwise null. |
| TTFV (ms, proxy) | Launch to first observable nonempty response text after a validated boundary. May include buffering. Never label it exact TTFT. |
| Response latency (ms) | Launch to last identifiable actual response event; includes loading and generation. If no reliable boundary, null. |
| End-to-end wall latency (ms) | Launch to observed process exit, includes loading, warmup, response and cleanup. Available even if streaming timestamps are not. |
| Model loading/initialization time (ms) | Same native timestamped loading-start to loaded/initialized marker pair for both backends. Record exact markers and whether initialization/warmup included. If unavailable/inconsistent, null; not inferred pure disk I/O. |
| RAM (MiB) | Sample process working set/resident bytes and private bytes separately at target 200 ms using read-only Windows process APIs. Working set includes mapped pages; private bytes are commitments, not total resident memory. |
| VRAM (MiB) | Read-only NVIDIA-SMI device-wide used memory target 250 ms, pre-run 5s median baseline, sampled peak and peak-minus-baseline. Not per-process or true instantaneous peak. Record samples/gaps and actual cadence. |
| Power (W), energy (J) | Sample supported existing NVIDIA-SMI device power queries (same target 250 ms on both profiles); time-weighted mean = integrated energy / observed sample interval; energy = trapezoidal sum of consecutive power × time intervals. No extrapolation to unsampled launch/exit, record coverage. GPU power is device-wide even on CPU tests, not total laptop power. CPU/package or whole-system power only through an existing authorized non-admin sensor/meter, otherwise NOT VERIFIED. |
| Accuracy and subjective score | Quality track only, definitions above. Record counts and denominators; do not use relative throughput to infer quality. |

Log CPU utilization, GPU utilization, VRAM baseline, GPU temperature, available RAM, AC/power mode and background activity for interpretation where accessible. Avoid new sensor software, privilege elevation or settings changes. Any measurement inaccessible or invalid is null plus NOT_VERIFIED reason, not zero. Report sampled peak/time uncertainty, instrumentation overhead and logging effects; use identical sampling/logging on CPU and GPU. Telemetry outages invalidate the affected metric, not necessarily throughput, if required workload/backend verification still passes. A sensor gap must be logged; do not imply full interval energy coverage. Model load and true TTFT may remain unavailable given CLI buffering and runtime marker support.

## 6. Provenance, raw data and failure handling

Raw files go to the Git-ignored `benchmarks/raw/<session_id>/` (cache/temp under `cache/p1/` and `cache/tmp/`); only reviewed sanitized summary artifacts may be tracked under `results/approved/`. Do not write raw model files, downloads or results to any external location.

- Session ID: UTC timestamp `yyyyMMddTHHmmssZ` + protocol version + sequence number. Record protocol/config SHA-256, dataset/prompt hashes, full artifact provenance, sanitized software/hardware snapshot, actual tool versions/measurement methods and exact effective settings.
- Run ID: `<session_id>__<precision>__<backend>__<track>__<item_id>__rNN__aNN`. Tracks performance/quality; item IDs P128-G128, P512-G128, O01–O16, S01–S08. Repetition 00 for external warm-up, 01–05 for performance, 01 for quality; attempt 01 is planned. Pilot has separate session/track label and never enters summaries. Never overwrite existing identifiers.
- UTF-8 JSON manifest; JSONL attempts (one record each, null for missing metrics plus explicit status/reason); separate stdout, stderr, timestamped runtime log, resource CSV/JSONL (elapsed_ms, UTC, process working set/private bytes, CPU %, GPU utilization, VRAM, temperature and power; missing fields explicit); JSONL quality ratings (blinded response ID, item/criterion IDs, score, reason, reviewer pseudonym, adjudication and truncation); CSV/JSON summary with units and provenance. The JSON specifies required run fields.
- Use explicit project-local absolute resolved paths internally, no shell interpolation of prompts. Keep child cache/temp/profile paths inside repository; remove inherited LLAMA_ARG_* overrides; offline mode, no external services, no admin privileges, no persistent server. Redact account names, serial numbers, personal absolute paths, credentials and other potentially sensitive information before distributing summaries.
- Check model hash, runtime and resource conditions before testing. A mismatch or unsupported essential setting blocks execution. An attempted timeout, nonzero exit, inability to load, OOM, wrong token count, unexpected offload, parsing/metric failure, early stopping or externally interrupted trial is logged with raw evidence. Timeout: terminate only the experiment process and its children, wait, and confirm cleanup; stop if cleanup cannot be verified. Never terminate unrelated user processes.
- Performance attempt PASS requires successful execution and confirmed counts/backend; FAIL for known mismatch or error, NOT VERIFIED when essential evidence unavailable, ABORTED for a planned trial not completed. A missing optional metric does not become zero or alone invalidate a successful workload. Missing required performance evidence makes the trial ineligible for that comparison. Quality: unsuccessful/missing outputs count as zero in intent-to-test metrics; exclude from valid-only metrics with reason. Record truncation and score visible successful output.
- No automatic retries, outlier deletion or replacing failures. Keep all planned and attempted rows (including aborted/unattempted rows with reason). Any warm-up failure blocks that cell/session. For an explicitly authorized rerun, create a new complete session ID; retain and report incomplete prior session separately. No inferred exit codes or successful status from partial output.

## 7. Statistical summaries and comparisons

For each precision/backend/performance workload and metric report scheduled n=5, successful workload n, available measurement n, failures/aborts, mean, sample standard deviation (n-1 denominator; null if n < 2), median, min and max. No zero-fill or imputation. Keep all valid measurements including outliers; inspect deviations and describe possible causes without retrospective filtering. Cells with fewer than five valid trials are incomplete; descriptive statistics only, clearly labeled. Each metric's actual available n is reported even within a complete workload cell. Five repetitions are a pragmatic initial precision estimate, not adequate for robust tail latency or significance claims.

Compare CPU/GPU within same FP16 workload (same prompt/generation counts); compare P2 precision variants within the same backend/workload. For speed use candidate mean/reference mean, for latency use reference mean/candidate mean, for size/memory use candidate-reference absolute difference and percentage change relative to reference (only when reference nonzero). No ratio for null, zero denominator or incomplete comparison cells. Report raw means and n alongside any ratio. Separate accuracy/quality per category and backend, counts and coverage; for two reviewers document agreement and adjudication (e.g. fraction of identical binary ratings). Do not pool tasks into a throughput mean or claim significance/general performance from this small design.

## 8. P2 compatibility and scope

Future Q8_0, Q5_K_M and Q4_K_M artifacts will be derived from the verified FP16 source; record source SHA, quantization tool build/commit, exact command/settings, resulting file SHA and size, and metadata/tokenizer/template checks. No quantization now. Change only model artifact/precision; preserve backend, source lineage, fixed token payloads/IDs, context, threads, batch, KV cache, flash-attention, log/telemetry rules, prompt set/rubrics and trial order. If a quantized variant changes tokenization/template, cannot reach the specified GPU offload, or needs a settings change to fit hardware, mark non-comparable rather than silently changing the treatment. Explicitly version new protocol and establish matching FP16 reference if required. Do not confuse model-weight quantization with KV-cache precision or hardware offload.

## 9. Limitations and validation status

- This is a proposed reproducible protocol, not a measured benchmark. The selected workloads, batch settings, resource thresholds, timing instrumentation and scoring design require future authorized pilot validation. Native flags, token-count/event availability and exact prompt materialization are not asserted as verified now.
- Warm-cache fresh-process timing includes startup overhead; it is not cold disk load or a steady-state server request. Windows scheduler, mapped file pages, background graphics, GPU thermal/boost state and sampling overhead can vary. No system settings are changed to forcibly control them.
- The quality set is original and deliberately small; exact matching penalizes correct but incorrectly formatted answers, subjective scores involve judgment, and 128-token cap limits long outputs. Greedy decoding is not guaranteed bitwise identical across implementations; one quality response per item does not estimate output variance.
- This single machine, GPU backend, short contexts and single-stream inference are not representative of all edge devices. Device-level VRAM/power includes other activity; CPU/whole-system power and exact TTFT may be unavailable. No inference on Linux/Docker, no GPU container testing, no model quantization, no new dependencies.
- Only the two requested design files are written in this stage. No benchmarks, model loads, privileged operations, software changes or commit/push. No system-wide before/after snapshot.

| Design item | Status |
| --- | --- |
| P0 documentation review, fixed performance and quality protocols, predefined dataset, metrics, raw formats, failures, P2 reuse | PASS (design; no empirical results) |
| Windows native CPU/GPU benchmark execution and token/timing preflight | NOT VERIFIED |
| Actual performance, model quality, telemetry and power availability | NOT VERIFIED |
| P2 quantization and comparison | NOT VERIFIED (not authorized in P1.1) |

Next: authorize an implementation/preflight stage, build the project-local harness and frozen prompt manifest, verify supported flags/metric boundaries, then execute the full protocol only on explicit approval.
