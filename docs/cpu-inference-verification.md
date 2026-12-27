# P0.4 — First CPU inference verification

**Date:** 2026-12-27  
**Status: PASS — model verification and three local CPU inference smoke tests completed.**

The initial attempt was blocked because the model was absent. The user subsequently placed the official FP16 archive/file in `models/`. This report records the resumed run, not a formal benchmark.

## Model integrity and metadata

| Item | Verified value |
| --- | --- |
| Official publisher / model | Qwen / Qwen2.5-1.5B-Instruct-GGUF |
| Source | [Official model card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) |
| File metadata | [Official FP16 file](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/blob/main/qwen2.5-1.5b-instruct-fp16.gguf) |
| Published file revision | `main`; file upload commit `91cad51` (publisher-displayed short ID) |
| License | Apache-2.0 (official model card) |
| Local path | `models/qwen2.5-1.5b-instruct-fp16.gguf` |
| Local size | 3,560,416,288 bytes (3.56 GB decimal) |
| Expected and actual SHA-256 | `fc89e330deb3fd8fa560f1c0f35a1e2b8da96d59e13445559ed190307a6f5649` |
| GGUF | Magic GGUF; version 3; 339 tensors; 26 metadata entries |
| Local metadata | `general.architecture=qwen2`; `general.version=v0.1`; `general.name=qwen2.5-1.5b-instruct`; `general.file_type=1`; runtime reports F16 |
| Architecture metadata | 28 blocks, embedding 1536, feed-forward 8960, 12 attention heads and 2 KV heads |
| Local context metadata | 8192 tokens; test context explicitly 1024 |
| Local size label | `general.size_label=1.8B`; model card nominal parameter count 1.54B; exact tensor parameter total not independently summed |
| Git tracking | PASS; `/models/*` ignored, no tracked entry |

The source model card advertises a broader context than the local GGUF metadata; neither maximum context nor exact tensor parameter count was tested. SHA-256 matched the publisher exactly.

## Pre-run resource snapshot

| Metric | Observation |
| --- | --- |
| RAM available | 15,576,449,024 bytes (~14.51 GiB); above conservative 8 GiB preflight threshold |
| Project drive free | 869,154,279,424 bytes (~809.46 GiB) |
| System CPU utilization | 5.60% (one-second Windows GetSystemTimes sample) |
| GPU utilization / VRAM | NVIDIA RTX 5070 Laptop GPU: 19%; 1,980 / 8,151 MiB used (read-only NVIDIA-SMI) |

## Exact command arguments and runtime configuration

Runtime `b13368-7b923e60a`; verified installed CLI help before selecting flags. Each prompt was passed as a separate argv element to a fresh process from `tools/llama.cpp/cpu/`, with resolved absolute paths for executable and local model. Equivalent PowerShell commands from the repository root (the actual harness used absolute paths and no shell):

```powershell
$cli = (Resolve-Path 'tools/llama.cpp/cpu/llama-cli.exe').Path
$model = (Resolve-Path 'models/qwen2.5-1.5b-instruct-fp16.gguf').Path
$flags = @('-m', $model, '--device', 'none', '--gpu-layers', '0', '--no-kv-offload', '--no-op-offload', '--ctx-size', '1024', '--threads', '4', '--threads-batch', '4', '--n-predict', '64', '--temperature', '0', '--seed', '42', '--single-turn', '--simple-io', '--no-display-prompt', '--color', 'off', '--log-colors', 'off', '--perf', '--offline')
& $cli @flags --prompt 'What is 2 + 3?'
& $cli @flags --prompt 'Explain machine learning in one sentence.'
& $cli @flags --prompt 'Translate "Hello, world" into Chinese.'
```

The harness redirected child-process cache/profile/temp variables into `cache/` and `cache/tmp/`, removed inherited `LLAMA_ARG_*` variables, enabled offline flags and set a per-process 120-second timeout (kill and wait if exceeded). Default warmup was retained. Temperature 0 and fixed seed request deterministic sampling; repeatability was not separately tested. `--device none`, zero GPU layers, and disabled KV/operation offloading explicitly restrict inference to CPU. No network model identifier or GPU runtime used.

## Actual model responses (verbatim response portions of stdout)

### 1. What is 2 + 3?

```text
2 + 3 equals 5.
```

### 2. Explain machine learning in one sentence.

```text
Machine learning is a subfield of artificial intelligence that involves developing algorithms that enable computers to learn from and make predictions or decisions based on data.
```

### 3. Translate "Hello, world" into Chinese.

```text
"Hello, world" translates to "你好，世界" in Chinese.
```

All three responses were coherent and answered the respective prompt. These were not externally scored.

## Preliminary measurements

| Test | Total wall time (s) | Prompt (tokens/s) | Generation (tokens/s) | Peak working set sampled (MiB) | Peak sampled private memory (MiB) | CPU time (s) | Avg process CPU (% of 24 logical processors) | Exit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 3.047 | 97.8 | 10.6 | 3064.6 | 234.6 | 7.766 | 10.62% | 0 |
| 2 | 5.078 | 90.0 | 10.4 | 3065.0 | 234.9 | 14.578 | 11.96% | 0 |
| 3 | 3.859 | 94.4 | 10.4 | 3064.8 | 234.6 | 10.141 | 10.95% | 0 |

Mean reported generation speed: 10.47 tokens/s. Wall time includes startup, loading, warmup, generation, and exit; the 100 ms process polling interval contributes measurement granularity. Process memory is Windows GetProcessMemoryInfo, peak working set includes resident mapped model pages; private memory is sampled separately and is not total RAM used by model. CPU percentage is process CPU seconds divided by elapsed time and 24 logical processors. Prompt and generation rates are from CLI output. Separate model load duration is NOT VERIFIED because this CLI output did not expose it; no estimate substituted. First-run wrapper console rendering hit a CP1252 UnicodeEncodeError after the child had exited 0 and logged its output and numeric sample. The remaining tests used JSON-escaped console reporting, without rerunning test 1. All model stderr logs were empty; no model runtime warnings/errors observed in captured output. Raw stdout/stderr and metrics retained under ignored `cache/p04-smoke/`, with first-run metrics recovered from the original measured console result.

## Validation and limitations

| Check | Status |
| --- | --- |
| Model present, size, SHA-256 exact match, GGUF parse, Git exclusion | PASS |
| Available resource inspection | PASS |
| Installed CLI help and supported CPU-only settings | PASS |
| Local model loads; three prompts generate coherent output | PASS |
| Model runtime exit and no timeout (all three) | PASS |
| Prompt/generation rates, wall time, process CPU and sampled memory | PASS |
| Separate model load duration; deterministic repeatability | NOT VERIFIED |
| GPU inference, quantization, persistent API, formal benchmark | NOT VERIFIED; intentionally not attempted |

## System impact

No new software or dependency installations, system settings or PATH changes, other-project changes, model downloads by the assistant, external AI calls, GPU inference, quantization, or servers. Experiment subprocesses exited. Git ignores the model and raw smoke-test logs. No intentional external writes or observed external changes; no whole-system snapshot taken. No automated commit or push.
