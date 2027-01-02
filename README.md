# Local AI Deployment Lab

A local research and engineering sandbox for studying large language model (LLM) quantization, inference benchmarking, and resource-efficient edge deployment.

## Research objectives

- Compare model precision and quantization methods with reproducible experiments.
- Measure model size, RAM/VRAM use, latency, throughput and output quality under controlled conditions.
- Investigate CPU/GPU inference trade-offs and deployment constraints on resource-limited devices.
- Document experiment configurations, measurements, limitations and repeatability.

## Initial scope and planned technologies

The initial focus is small open-weight LLMs, local inference, quantization formats (such as GGUF), and controlled comparisons of hardware/resource usage. Model selection, benchmarks, evaluation datasets and runtime installations will be defined in later phases.

Planned technologies (not installed or validated by project initialization): Python 3.12, PyTorch, CUDA Toolkit, llama.cpp, Ollama, CMake and C/C++; WSL2 was subsequently validated in P0.5 and Docker CPU container deployment in P0.6 (manual reported evidence); GPU container inference remains unverified. No model weights or research packages have been downloaded or installed during this phase.

## Current development status

- P0.1 Environment Audit: previously passed; available findings rechecked and recorded in [docs/environment-audit.md](docs/environment-audit.md).
- P0.1-A Workspace Permission Check: previously passed; write access demonstrated by repository initialization.
- Project initialization: folder structure, isolated Python 3.12.10 environment, Git protections and documentation established. No experimental functionality implemented.
- P0.3 Portable llama.cpp CPU runtime: PASS. Official stable v1.2.0 / matching b13368 binary installed locally under `tools/llama.cpp/cpu/`; archive SHA-256, safe extraction, x86-64 executable/DLL architecture and four requested executable startup checks verified. CPU/GPU model inference, actual quantization, benchmarking workloads and API serving remain unverified. See [docs/llama-cpp-setup.md](docs/llama-cpp-setup.md).
- P0.4 First CPU inference: PASS. Official Qwen2.5-1.5B-Instruct FP16 GGUF SHA-256 verified; three CPU-only local inference smoke tests passed at 1024 context, 4 threads and 64-token limit. See [docs/cpu-inference-verification.md](docs/cpu-inference-verification.md). Quantization and formal benchmarking remain unverified.
- P0.4-B GPU inference: PASS. Portable CUDA 13.5 build b13368 successfully used RTX 5070 Laptop GPU with driver 616.56; three FP16 smoke tests verified 29/29 layer offload. See [docs/gpu-inference-verification.md](docs/gpu-inference-verification.md).
- P0.5 WSL2 / Linux deployment validation: PASS (manual reported evidence). Ubuntu 24.04.5 LTS on WSL2, llama.cpp b13368 and verified Qwen2.5 FP16 model; Linux CPU and GPU smoke tests returned 6/6 correct responses, with mean generation speeds of 10.90 and 76.60 tokens/s respectively (7.03x), and GPU offload of 29/29 layers in all three GPU tests. See [docs/wsl2-linux-deployment.md](docs/wsl2-linux-deployment.md) for troubleshooting, safety checks and limitations. Formal benchmarking and independent reproduction remain unverified.
- P0.6 Docker container deployment: PASS (manual reported evidence). Docker Engine 29.1.3, Ubuntu 24.04 CPU image and llama.cpp b13368; three CPU inference smoke tests returned 3/3 correct answers with exit codes 0, 0, 0 and mean generation speed of 11.33 tokens/s (mean prompt processing: 89.53 tokens/s). Reported security controls were applied at container runtime; GPU container inference is deferred and NOT VERIFIED. Final reported service state: docker.service, docker.socket, containerd.service and ubuntu-fan.service inactive and disabled after authorized manual shutdown; Docker installation and images retained. See [docs/docker-container-deployment.md](docs/docker-container-deployment.md) and [docker/cpu/Dockerfile](docker/cpu/Dockerfile).

- P1.3 Formal FP16 performance benchmark: PASS (new complete session under protocol v1.1.0). All four warm-ups and 20 formal trials passed; CPU/GPU generation means were 15.00/96.26 tokens/s (P128-G128) and 14.87/91.77 tokens/s (P512-G128). Prior aborted session retained; quality and quantization not executed. See [docs/fp16-performance-benchmark.md](docs/fp16-performance-benchmark.md).

- P1.4 FP16 model quality evaluation: COMPLETE / PASS. All 48 formal inference requests validated (six original CRLF parser failures preserved); objective accuracy 9/16 (56.25%) on both CPU/GPU; single-rater subjective scores CPU 30/32 (93.75%), GPU 32/32 (100%). Protocol v1.1.1 changes only justification documentation, authorized after scoring and before unblinding; original v1.1.0 inference preserved. See [docs/fp16-quality-evaluation.md](docs/fp16-quality-evaluation.md).

- P1.5 FP16 baseline analysis: COMPLETE / PASS. Formal performance and quality evidence independently validated, consolidated into [docs/fp16-baseline-analysis.md](docs/fp16-baseline-analysis.md) and [results/approved/fp16-baseline.json](results/approved/fp16-baseline.json). Protocol v1.1.1 reference ready for matched Q8_0/Q5_K_M/Q4_K_M comparisons; actual P2 quantization/inference not executed.

- P2.1 PTQ experimental design: COMPLETE / PASS. Three independent conversions from the verified original FP16 using portable CPU llama.cpp b13368, with unchanged benchmark controls. See [docs/quantization-methodology.md](docs/quantization-methodology.md) and [configs/quantization-experiment.json](configs/quantization-experiment.json).

- P2.2 Model quantization: COMPLETE / PASS. Following user-authorized trailing-singleton GGUF shape validation correction (28/28 unit tests passed), the original Q8_0 artifact was revalidated without requantization; Q5_K_M and Q4_K_M were independently converted from the unchanged FP16 source in one sequential continuation. Actual file sizes: Q8_0 1.895 GB (46.79% smaller), Q5_K_M 1.286 GB (63.89% smaller), Q4_K_M 1.117 GB (68.62% smaller). All three passed structural and SHA-256 acceptance; original FAIL/BLOCKED records preserved. See [docs/model-quantization.md](docs/model-quantization.md) and [results/approved/quantization-models.json](results/approved/quantization-models.json). P2.3 inference and formal benchmarks remain NOT VERIFIED and unexecuted.

- P2.3 Quantized model inference validation: COMPLETE / PASS (new independently authorized campaign). All 24 pilot requests passed across Q8_0, Q5_K_M and Q4_K_M (12 performance, 12 quality); exact input/output counts, normal/ignore EOS behavior by track, 0/29 CPU and 29/29 GPU offload, objective scoring and blind review exports, resource gates and cleanup verified. The prior aborted campaign is preserved and excluded. See [docs/quantized-inference-validation.md](docs/quantized-inference-validation.md) and [results/approved/quantized-inference-pilot.json](results/approved/quantized-inference-pilot.json). P2.4/P2.5 formal experiments remain NOT VERIFIED and unexecuted.

| Directory | Purpose |
| --- | --- |
| `configs/` | Versioned configuration templates |
| `scripts/` | Setup, validation and experiment scripts |
| `src/` | Research implementation |
| `benchmarks/` | Benchmark definitions and harnesses |
| `datasets/` | Local data; only reviewed small fixtures in `curated/` |
| `models/` | Local model weights and assets (ignored) |
| `tools/` | Local downloaded tools (ignored) |
| `cache/` | Local caches and temporary files (ignored) |
| `results/` | Generated output; sanitized, approved results in `approved/` |
| `tests/` | Automated checks |
| `docker/` | Versioned container build recipes (runtime archives and image exports ignored) |
| `docs/` | Audit notes, methodology and research documentation |

## Verified development hardware

| Component | Specification |
| --- | --- |
| OS / architecture | Windows, build 26300; AMD64 (x86-64) |
| CPU | Intel (exact marketing model not verified); 24 physical cores / 24 logical processors reported by OS |
| RAM | 31.43 GiB usable; 15.75 GiB available at audit |
| GPU | NVIDIA GeForce RTX 5070 Laptop GPU; 8151 MiB VRAM reported by NVIDIA-SMI |
| NVIDIA driver | 616.56; CUDA UMD version 13.4 reported by NVIDIA-SMI |
| Project drive free space | Approximately 813 GiB at audit |

The CUDA Toolkit installation is not verified; CUDA runtime inference was validated in P0.4-B, and Linux GPU inference was subsequently reported in P0.5. Available memory and drive space vary over time. See the audit for verification limitations.

## Local Python environment

Use the repository-specific `.venv`, created from an existing standalone Python 3.12.10 installation. Do not use another project's environment or the default `python` launcher. From the repository root:

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip --version
```

No activation or system PATH changes are necessary. The virtual environment is ignored by Git, and contains only the bootstrapped pip at initialization.

## Project isolation and system protection

[AGENTS.md](AGENTS.md) is the mandatory operational policy. All project writes must stay inside the authorized repository, including environments, downloaded assets, caches and temporary files. No global installations, other-project changes, system configuration changes, administrator operations, or system-level software installations are permitted without the required explicit approval. Stop before any external write or elevation; never bypass the sandbox. Do not publish personal identifiers, full machine-specific paths, credentials, raw sensitive data or unapproved artifacts. Do not automatically commit or push.
