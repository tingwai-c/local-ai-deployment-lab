# P0.5 — WSL2 / Linux Deployment Validation

**Report date:** 2026-12-31  
**Phase status:** PASS — manual WSL2/Linux deployment and inference smoke tests completed.

## Evidence and scope

The installation, Linux environment preparation, dependency troubleshooting, inference runs and final safety checks were performed manually before this documentation update. The environment details and measurements below are the user's supplied, reported evidence; they are not independently reproduced or revalidated by this documentation session. This phase establishes that the FP16 model reportedly runs on both CPU and GPU under WSL2. It is not a formal benchmark, a model-quantization experiment or a claim that every Linux/CUDA operation is supported.

## Environment and model

| Item | Reported result |
| --- | --- |
| WSL software version | 3.0.5.0 |
| WSL generation | WSL2 |
| Linux distribution | Ubuntu 24.04.5 LTS |
| Linux kernel | `6.18.58.1-microsoft-standard-WSL2` |
| Linux Python | 3.12.3 |
| llama.cpp | Build `b13368`, commit `7b923e60a` |
| Model | Qwen2.5-1.5B-Instruct FP16 GGUF |
| Model SHA-256 integrity check | PASS (reported; digest not recomputed in this documentation session) |
| GPU runtime | Portable CUDA 13.5 runtime |

WSL software version and the WSL generation are different fields: WSL 3.0.5.0 is the installed WSL software version, while WSL2 identifies the virtualization architecture used by the distribution. The Linux Python version belongs to the Ubuntu environment, not the Windows project virtual environment.

## Dependency troubleshooting

| Step | Reported issue and resolution |
| --- | --- |
| 1 | The Linux runtime could not start because `libgomp.so.1` was missing. This is a GNU OpenMP runtime dependency. |
| 2 | An outdated APT package index caused HTTP 404 errors during dependency retrieval; the index no longer matched the available package files. |
| 3 | The user explicitly approved and manually ran `sudo apt update` to refresh package indexes. This updated APT metadata in Ubuntu; it did not itself globally install the missing library. |
| 4 | The `libgomp1` package was extracted portably, supplying the required library without a global installation of that package. |
| 5 | Portable CUDA 13.5 runtime libraries were configured for the Linux runtime, rather than installing a system-wide CUDA Toolkit. |
| 6 | A temporary `LD_LIBRARY_PATH` was configured so the dynamic loader could find the portable libraries. A persistent system-wide library-path change was not reported. |

`LD_LIBRARY_PATH` affects the Linux dynamic loader's library search path during the process environment that uses it. Exact package versions, extraction paths, library-path values and inference commands were not supplied for this report; none are reconstructed or invented. All troubleshooting above is historical, not a new instruction to run privileged commands.

## Linux CPU and GPU smoke-test observations

Values below are as reported, in test order. The three GPU tests each reported 29/29 layers offloaded. All six Linux responses were reported correct; verbatim response text was not supplied for this report.

| Test | CPU generation (tokens/s) | GPU generation (tokens/s) | GPU layer offload |
| --- | ---: | ---: | --- |
| 1 | 11.1 | 78.1 | 29/29 |
| 2 | 10.4 | 82.7 | 29/29 |
| 3 | 11.2 | 69.0 | 29/29 |
| Mean | 10.90 | 76.60 | 29/29 in every GPU test |

| Summary metric | Linux CPU | Linux GPU |
| --- | ---: | ---: |
| Mean prompt processing speed (tokens/s) | 87.00 | 382.13 |
| Mean token generation speed (tokens/s) | 10.90 | 76.60 |
| Correct responses | 3/3 | 3/3 |

The reported mean GPU token-generation acceleration is **7.03x** compared with the Linux CPU mean (76.60 / 10.90, rounded). This ratio describes token-generation throughput, not end-to-end response latency. The reported layer offload is evidence of GPU execution, not just successful CPU fallback; it does not establish that every tensor or operation resided on the GPU. Total response time, individual prompt-processing rates, exact power use and inference-time peak RAM/VRAM were not supplied and remain NOT VERIFIED. No missing measurements have been inferred.

## Final safety checks and storage

| Check | Manually reported result | Status |
| --- | --- | --- |
| Residual `llama-cli` or `llama-server` processes | None found | PASS |
| Ubuntu available RAM | 14 GiB | PASS (snapshot) |
| Swap usage | 0 B | PASS (snapshot) |
| Final GPU temperature | 48 C | PASS (snapshot) |
| Final GPU memory usage | 2021 MiB | PASS (snapshot) |
| Ubuntu VHDX size | 7,696,547,840 bytes | PASS (reported file metadata) |
| VHDX location | `tools/wsl/ubuntu-24.04/ext4.vhdx` | PASS |
| VHDX ignored by Git | Matched `/tools/*` | PASS |
| WSL files tracked by Git | None | PASS |
| Windows repository working tree | Clean before documentation changes | PASS |

These resource observations were taken at the end of testing, not during inference, and do not establish peak utilization or temperature. The VHDX is located inside the project and is excluded from version control. This does not imply that all WSL system components or system-managed files are project-local.

During this documentation session, separate read-only Git checks also confirmed a clean initial working tree, a `/tools/*` ignore match for the expected VHDX path and no tracked entries under `tools/wsl/`. Those checks verify Git rules/tracking only, not the physical VHDX size, Linux software state, process state or performance results. The report and README are intentional subsequent documentation changes.

## Validation summary

| Validation item | Status | Evidence basis |
| --- | --- | --- |
| WSL2 and Ubuntu environment preparation | PASS | Manual report |
| Model integrity | PASS | Manual report |
| Linux CPU inference (3 tests) | PASS | Manual report |
| Linux GPU inference and 29/29 layer offload (3 tests) | PASS | Manual report |
| Response correctness (6/6) | PASS | Manual report |
| Preliminary throughput measurements | PASS | Manual report |
| First GPU test exit code | NOT VERIFIED | Exit code was not preserved |
| Final process/resource checks | PASS | Manual report |
| Project-local VHDX location and size | PASS | Manual report |
| Git exclusion and WSL tracking | PASS | Manual report and read-only Git checks |
| Formal benchmark repeatability, independent inference reproduction | NOT VERIFIED | Not performed in this session |
| Full-system snapshot comparison | NOT VERIFIED | Not performed |

## Limitations and project protection

- These results are smoke tests, not formal benchmark conclusions. The number of trials is small, and controlled repeated measurements are deferred to a later phase.
- The first GPU test exit code was not preserved. The reported response, speed and offload evidence remain distinct from a verified exit code.
- WSL2 is not a complete security sandbox. Windows filesystem access and host integration may allow processes to access resources outside the Ubuntu virtual disk; system-managed WSL components and backing files may exist outside the repository.
- No full-system before/after snapshot comparison was performed. Absence of every incidental external system write cannot be independently established.
- This documentation session did not launch WSL, reinstall software, perform inference, modify system settings or WSL configuration, alter other projects, or commit/push. The earlier user-approved APT refresh and manual WSL installation are historical system/environment changes, not operations performed during this session.

## Next steps

Proceed to the planned controlled baseline and quantization experiments only when authorized. Establish consistent experimental settings, repeated trials, preserved process exit codes, and standardized performance/resource measurements before drawing CPU/GPU or quantization conclusions. Maintain the isolation and Git protection rules in [AGENTS.md](../AGENTS.md).
