# Environment Audit

**Audit date:** 2026-12-27 (project initialization recheck)

P0.1 and P0.1-A were reported passed before this phase. This document records observations independently available in the current session; it is not a reconstruction of the original audit transcript. Absolute machine-specific paths, account identifiers, serial numbers and remote URLs are intentionally omitted.

## Repository and workspace

| Check | Observation | Status |
| --- | --- | --- |
| Repository root / working directory | Both resolve to the authorized Local AI Deployment Lab repository | PASS |
| Git version | 2.55.0.windows.5 | PASS |
| Branch / remote | `main`, tracking `origin/main`; fetch and push remote configured | PASS |
| Starting working tree | Clean; initial commit `d6e31f7` | PASS |
| Starting tracked files | `README.md`, `.gitignore` | PASS |
| Write access | Repository folders and initial files successfully created | PASS |

## Hardware and operating system

| Item | Verified observation | Method / status |
| --- | --- | --- |
| OS | Windows build 26300 (NT 10.0.26300), AMD64 | Runtime OS description / PASS |
| CPU identity | Intel64 Family 6 Model 198 Stepping 2; exact marketing model unavailable | Process environment / NOT VERIFIED for exact model |
| Physical cores | 24, as reported by OS | Windows `GetLogicalProcessorInformationEx` / PASS |
| Logical processors | 24 | Process environment and .NET / PASS |
| RAM | 31.43 GiB usable; 15.75 GiB available | Windows `GlobalMemoryStatusEx` / PASS |
| GPU | NVIDIA GeForce RTX 5070 Laptop GPU | NVIDIA-SMI / PASS |
| VRAM | 8151 MiB (~7.96 GiB), reported by NVIDIA-SMI | NVIDIA-SMI / PASS |
| NVIDIA driver | 616.56 | NVIDIA-SMI / PASS |
| CUDA driver-side report | CUDA UMD version 13.4; not proof of a Toolkit installation | NVIDIA-SMI / PASS for driver report only |
| CUDA Toolkit / compute | `nvcc` not resolved through command lookup; no CUDA workload executed | NOT VERIFIED |
| Project drive free space | 872,828,624,896 bytes (~813 GiB) at audit | PowerShell `Get-PSDrive` / PASS |

Memory and free space are snapshots, not guaranteed future availability. CIM hardware queries and Python registry enumeration were denied by the restricted environment; the exact CPU marketing model and any fields not independently measured remain unverified.

## Software and isolated environment

| Component | Observation | Status |
| --- | --- | --- |
| Standalone Python 3.12.10 | Explicit AMD64 interpreter executed successfully; not the Cinema in Data environment | PASS |
| Default Python command | WindowsApps alias inaccessible; other resolved Python is 3.14.7 | PASS (discovery only; not used for project) |
| `py` launcher | WindowsApps alias inaccessible in sandbox | NOT VERIFIED |
| Project virtual environment | `.venv/Scripts/python.exe`, Python 3.12.10; `sys.prefix` distinct from `sys.base_prefix`; system site-packages disabled | PASS |
| pip | 25.0.1, loaded from project `.venv`; local package list contained only pip | PASS |
| WSL | Windows `wsl.exe` command present; distro and WSL2 readiness not tested | NOT VERIFIED |
| Docker, CMake, Ollama | Not resolved through command lookup; installation status not established | NOT VERIFIED |
| PyTorch, llama.cpp and other research dependencies | No research packages installed for this phase | NOT VERIFIED for future runtime availability |

The virtual environment was bootstrapped using the existing Python interpreter and its bundled pip, with process-local temporary paths inside `cache/tmp/`, pip cache inside `cache/`, and pip network access/index/version checks disabled. No research dependencies were installed. No driver changes or system-level installations were performed.

## Protection and limitations

- No repository commit or push performed during project initialization.
- No intentional writes outside the repository, administrator operations, or Windows settings changes. No external filesystem snapshot was taken, so absence of all incidental external changes cannot be independently proven.
- No model weights, experimental code or benchmark results have been produced.
- Future runtime checks and installations must follow [AGENTS.md](../AGENTS.md).
