# P0.4-B — GPU inference verification

**Date:** 2026-12-27  
**Status: PASS — actual CUDA GPU inference verified for three FP16 smoke tests.**

## Portable CUDA runtime and integrity

Windows x86-64 CUDA 13.5 build `b13368`, commit `7b923e60af99239b876f33c192b736623ab573cf`, runtime reports `1.2.0-dev (build 13368, commit 7b923e60a)`. Official [build](https://github.com/ggml-org/llama.cpp/releases/tag/b13368) and [attestation](https://github.com/ggml-org/llama.cpp/attestations/82175942). Both user-supplied archive SHA-256 values matched the expected values exactly:

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| `llama-b13368-bin-win-cuda-13.5-x64.zip` | 229,711,961 | `587ec596e095bfdfa796197e47a8cd7116e580bf654d853f46fa5dd6e4efe70e` |
| `cudart-llama-bin-win-cuda-13.5-x64.zip` | 426,314,199 | `c2bf4cc202bfbaaa7a0b75f5082457c3811326947bb216059b72839d844e9cba` |

53 llama.cpp files and 3 CUDA runtime DLLs (56 files, 845,203,565 extracted bytes). All ZIP members inspected for safe paths, duplicates/case conflicts, special/reparse/encrypted entries, AMD64 PE architecture and CRC; both archives fully checked before extraction. No conflicting paths; extracted files match ZIP size/hash, retained original layout in `tools/llama.cpp/cuda/`; `cublas64_13.dll`, `cublasLt64_13.dll`, `cudart64_13.dll` and `ggml-cuda.dll` co-located. CPU runtime 52 file hashes unchanged after extraction and after inference. The FP16 model SHA-256 was rechecked and matched `fc89e330deb3fd8fa560f1c0f35a1e2b8da96d59e13445559ed190307a6f5649`.

## Driver and GPU compatibility

NVIDIA GeForce RTX 5070 Laptop GPU, driver 616.56, compute capability 12.0, NVIDIA-SMI 8151 MiB total (CUDA backend reports 8123 MiB), driver reports CUDA UMD 13.4. Pre-run snapshot: 6138 MiB free VRAM, 1754 MiB used, 18% utilization, 16,000,233,472 bytes available RAM; 867,652,820,992 bytes free disk. NVIDIA's [minor version compatibility guide](https://docs.nvidia.com/deploy/cuda-compatibility/latest/minor-version-compatibility.html) and [CUDA release notes](https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/index.html) state CUDA 13.x minor compatibility starts at driver branch 580, with feature limitations. Actual CLI `--list-devices` listed CUDA0 and bench `--version` loaded local `ggml-cuda.dll`, reported compute capability 12.0 and VMM support; CLI help/version and server version returned 0. Quantize help printed usage with exit 1 as CPU build did. No driver/Toolkit installation or update; compatibility PASS for tested operations, not every CUDA 13.5 feature.

## Runtime settings and exact arguments

Same FP16 model, prompts, 1024 context, 4 generation and batch threads, max 64 tokens, temperature 0, seed 42, single-turn, simple I/O, offline mode and default warmup as CPU P0.4-A. GPU `--device CUDA0 --gpu-layers all --kv-offload --op-offload --fit off` enables full requested offload and prevents automatic adjustment. Fresh process per prompt; 120 s timeout, child process cache/profile/temp variables local, `CUDA_CACHE_PATH=cache/p04b-gpu/cuda-cache`, CUDA_VISIBLE_DEVICES=0, offline environment flags, inherited LLAMA_ARG_* removed. Actual commands used resolved absolute paths and CUDA directory as cwd, no shell. Equivalent PowerShell from repo root:

```powershell
$cli = (Resolve-Path 'tools/llama.cpp/cuda/llama-cli.exe').Path
$model = (Resolve-Path 'models/qwen2.5-1.5b-instruct-fp16.gguf').Path
$flags = @('-m',$model,'--device','CUDA0','--gpu-layers','all','--kv-offload','--op-offload','--fit','off','--ctx-size','1024','--threads','4','--threads-batch','4','--n-predict','64','--temperature','0','--seed','42','--single-turn','--simple-io','--no-display-prompt','--color','off','--log-colors','off','--perf','--offline','--verbosity','5','--log-timestamps')
& $cli @flags --log-file 'cache/p04b-gpu/verified/1.runtime.log' --prompt 'What is 2 + 3?'
& $cli @flags --log-file 'cache/p04b-gpu/verified/2.runtime.log' --prompt 'Explain machine learning in one sentence.'
& $cli @flags --log-file 'cache/p04b-gpu/verified/3.runtime.log' --prompt 'Translate "Hello, world" into Chinese.'
```

For reproduction use new log filenames; the actual harness used absolute log paths, captured stdout/stderr, and enforced timeout. CLI internally used a transient loopback HTTP listener and exited; no persistent server was launched. Warning: no API key and CORS allows all origins for that transient listener. The model also warned that control-looking token 128247 `</s>` had its type overridden; no CUDA error, OOM, or failed model load observed. First exploratory inference at verbosity 3 returned correct output and VRAM increase, but layer logs were absent; a verbosity-5 diagnostic and three separately measured verbosity-5 runs followed. Only the three verified runs enter comparison; exploratory logs retained.

## Actual GPU offloading evidence

All three verified runtime logs report `offloaded 29/29 layers to GPU` (llama.cpp's layer count, including output entry; model card describes 28 transformer blocks). CUDA0 assigned layers 0–28 and all KV layers. `CUDA0 model buffer size = 2944.68 MiB`, `CUDA0 KV buffer size = 28.00 MiB`, `CUDA0 compute buffer size = 65.51 MiB`. `CPU_Mapped model buffer size = 445.12 MiB`; debug log says F16 `token_embd.weight` cannot use preferred CUDA_Host buffer and uses CPU instead. Host compute buffer 13.02 MiB and host output buffer 0.58 MiB; CPU also orchestrates inference. Thus full reported layer offload is NOT all tensors GPU-resident, but not CPU fallback. Runtime metadata reports 1,777,088,000 parameters (as counted by runtime; nominal model card 1.54B); not independently summed. GPU VRAM samples grew from 1757 MiB to 5024 MiB on every verified run and returned to 1757 MiB afterward.

## Actual responses (unmodified response text)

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

All responses identical to the CPU smoke test; no general accuracy claim.

## Preliminary measurements

| Test | Wall time (s) | Load/initialize interval (s) | Prompt t/s | Generation t/s | Peak process working set (MiB) | Peak sampled private memory (MiB) | Avg CPU (% of 24 LPs) | GPU utilization avg / peak | Peak VRAM used MiB (increase vs baseline) | Exit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 3.125 | 1.875 | 456.8 | 80.7 | 3576.8 | 4110.8 | 3.77% | 22.7% / 37% | 5024 (+3267) | 0 |
| 2 | 3.312 | 1.829 | 448.0 | 85.6 | 3576.8 | 4110.8 | 3.44% | 32.7% / 97% | 5024 (+3267) | 0 |
| 3 | 3.219 | 1.834 | 451.2 | 74.3 | 3576.6 | 4110.8 | 3.62% | 25.9% / 42% | 5024 (+3267) | 0 |

Load/initialize time is the interval between log loading-model and model-loaded timestamps, includes initialization/warmup, not pure disk load. Wall time includes process startup/load/warmup/response/exit. CPU time normalized by 24 logical processors; sampled Windows working set includes mapped model pages, private bytes measure a different allocation metric. GPU data is device-wide NVIDIA-SMI sampled during each process (~0.2–0.25 s cadence, 14 samples per run), includes unrelated desktop workloads; cannot isolate per-process VRAM or instantaneous true peak. GPU average and peak are sampled, not time-weighted. No GPU power/clock changes. No timeout. Exact raw data stays ignored under `cache/p04b-gpu/verified/`.

## Preliminary CPU versus GPU comparison

| Test | CPU wall s | GPU wall s | CPU prompt t/s | GPU prompt t/s | CPU generation t/s | GPU generation t/s | Generation ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 3.047 | 3.125 | 97.8 | 456.8 | 10.6 | 80.7 | 7.61x |
| 2 | 5.078 | 3.312 | 90.0 | 448.0 | 10.4 | 85.6 | 8.23x |
| 3 | 3.859 | 3.219 | 94.4 | 451.2 | 10.4 | 74.3 | 7.14x |

Mean generation 10.47 vs 80.20 tokens/s (7.66x); mean prompt 94.07 vs 452.00 t/s (4.81x); mean end-to-end wall 3.995 vs 3.219 s. These are smoke-test observations, not formal benchmark conclusions: separate sessions, CPU/GPU different backend, KV/operation offload, GPU verbosity-5 file logging and NVIDIA-SMI sampling (CPU no such instrumentation), prior exploratory GPU runs may warm filesystem/driver caches, background load and thermal conditions uncontrolled, only one measured run per prompt. CPU load duration unavailable. No repeated deterministic evaluation.

## Validation/system impact

| Check | Status |
| --- | --- |
| Archive SHA-256/path/CRC/conflicts/architecture/extracted hashes | PASS |
| CPU runtime unchanged (52 hashes) | PASS |
| CUDA driver and required startup DLLs; device detection | PASS for tested workload |
| Actual offloading, GPU telemetry, 3 response tests | PASS |
| All 3 model processes exit 0; no persistent server | PASS |
| Model and downloaded tools/raw output excluded from Git (60 paths) | PASS |
| Exact per-process GPU utilization/VRAM and complete CUDA feature/driver coverage | NOT VERIFIED |
| Quantization/formal benchmarks | NOT VERIFIED (out of scope) |

No software installation, driver/Toolkit updates, global env or settings modifications, GPU power/clock changes, model download, quantization, other project modifications, persistent server, external AI service calls, automated commit or push. No intentional or observed project-external writes; no full system snapshot. Raw logs and CUDA cache are project-local.
