# llama.cpp portable CPU runtime setup

**Date:** 2026-12-27

**P0.3 status: PASS — portable runtime integrity, extraction and executable startup validated.** CPU/GPU model inference, actual quantization, benchmark execution and HTTP serving are not verified and were deliberately not attempted.

## Purpose and pinned release

llama.cpp is a C/C++ runtime for local LLM inference. The CPU-only precompiled runtime is the baseline for later inference, quantization and benchmarking, without installing CUDA, a compiler or global dependencies.

| Item | Verified value |
| --- | --- |
| Stable release | `v1.2.0` (published 2026-12-16) |
| Official corresponding binary build | `b13368` (the binary tag is labeled Pre-release; the stable release explicitly links it and both tags use the same commit) |
| Commit | `7b923e60af99239b876f33c192b736623ab573cf` |
| Archive | `llama-b13368-bin-win-cpu-x64.zip` |
| Platform | Windows x86-64 CPU |
| Official download | <https://github.com/ggml-org/llama.cpp/releases/download/b13368/llama-b13368-bin-win-cpu-x64.zip> |
| Archive size | 27,446,602 bytes (26.18 MiB) |
| Published SHA-256 | `6ddc1b22f4d41c191097cb1474e6ccc64d76f006c2b178cb04c61e64cddc103f` |
| Local SHA-256 | `6ddc1b22f4d41c191097cb1474e6ccc64d76f006c2b178cb04c61e64cddc103f` |
| Integrity | PASS: exact digest match against official build attestation; independent attestation signature verification not performed |
| Runtime-reported version | `1.2.0-dev (build 13368, commit 7b923e60a)` |
| Build compiler / target | Clang 22.1.8 / Windows x86_64 (runtime-reported; compiler not installed by this phase) |

Official sources: [release list](https://github.com/ggml-org/llama.cpp/releases), [stable v1.2.0](https://github.com/ggml-org/llama.cpp/releases/tag/v1.2.0), [binary build b13368](https://github.com/ggml-org/llama.cpp/releases/tag/b13368), [build attestation and subject digest](https://github.com/ggml-org/llama.cpp/attestations/82175942). The version string uses the dev suffix because this is the officially linked binary build, rather than a different source commit.

## Download, inspection and extraction

The original local `curl.exe` download failed with exit code 6 (GitHub hostname resolution failure). The user subsequently provided the official archive in `tools/`; the resumed phase used that local file and did not attempt to change network settings or download anything else.

- Verified SHA-256 using PowerShell `Get-FileHash`, then independently rehashed the same open ZIP file in the repository-local Python 3.12.10 interpreter before extraction.
- Inspected all 52 ZIP members before writing: no absolute/drive/UNC paths, traversal, Windows-invalid or reserved filenames, alternate data streams, duplicate/case-colliding members, symlinks, reparse or special file attributes, or encrypted entries. Verified every destination resolves within the new runtime directory.
- Checked all ZIP CRCs, verified available disk space and checked the AMD64 PE machine type of all 51 executables/DLLs.
- Extracted all 52 files with exclusive file creation, retaining the shipped flat directory layout, and compared each extracted file's size and SHA-256 against its corresponding ZIP member.
- Inventory: 22 EXEs, 29 DLLs, 1 OpenMP license; 71,961,885 bytes (68.63 MiB) extracted. Archive and runtime together occupy 99,408,487 bytes before filesystem allocation overhead.

```text
tools/
  llama-b13368-bin-win-cpu-x64.zip
  llama.cpp/
    cpu/
      llama-cli.exe
      llama-quantize.exe
      llama-bench.exe
      llama-server.exe
      llama.dll
      ggml.dll
      ggml-base.dll
      ggml-cpu-alderlake.dll
      libomp.dll
      LICENSE-LLVM-OpenMP
      [other shipped EXEs and DLLs in the same directory]
```

All supplied DLLs remain beside the executables. The package also contains other CPU backend variants, RPC components and tool implementation DLLs. No DLL was downloaded separately or globally registered.

## Executable startup verification

All commands ran with a 20-second per-process timeout and captured output, with runtime directory as working directory and child-process-only cache/temp/profile variables redirected inside the repository. No model arguments, network/server start commands, model downloads or benchmarking workloads were used.

| Executable path | Purpose | Command | Result |
| --- | --- | --- | --- |
| `tools/llama.cpp/cpu/llama-cli.exe` | Command-line inference | `--help`, `--version` | PASS; exit 0 for both; 47,463 stdout bytes for help; correct version |
| `tools/llama.cpp/cpu/llama-quantize.exe` | Model precision/quantization conversion | `--help` | PASS for startup/usage output; exit 1, 7,028 stdout bytes, 0 stderr bytes, 112 lines of valid usage/quantization options |
| `tools/llama.cpp/cpu/llama-bench.exe` | Inference performance benchmark | `--help`, `--version` | PASS; exit 0 for both; 4,540 stdout bytes for help; loaded RPC and CPU backend DLLs |
| `tools/llama.cpp/cpu/llama-server.exe` | Local inference API | `--help`, `--version` | PASS; exit 0 for both; 65,307 stdout bytes for help; correct version; no service started |

The quantize help check initially stopped a strict exit-zero test. The executable demonstrably started and emitted its full usage and quantization options without stderr or Windows loader errors; its observed exit 1 is not a successful exit code and is explicitly retained here. Upstream [quantize source on master](https://github.com/ggml-org/llama.cpp/blob/master/tools/quantize/quantize.cpp) also exits 1 after printing its usage. The exact pinned source page was not accessible for separate source verification, so this startup result rests on the observed binary behavior, not a claim of successful quantization. The other two requested executables were then tested separately.

`llama-bench` reported successful loading of the project-local `ggml-rpc.dll` and `ggml-cpu-alderlake.dll`. No missing DLL or incompatibility was observed in the tested commands. This is not an exhaustive check of every optional/delay-loaded DLL or future model workload. No matching runtime processes remained after the checks.

## Validation summary

| Check | Status |
| --- | --- |
| Stable release / build / commit / official asset source | PASS |
| Archive present in the project (user-provided after failed automated download) | PASS |
| Archive size and exact official SHA-256 comparison | PASS |
| ZIP path/entry safety, CRCs, AMD64 architecture, extraction and content verification | PASS |
| Four requested executables can start and display help | PASS (quantize exit 1 noted above) |
| Runtime version confirmation for CLI, bench and server | PASS |
| DLL presence and compatibility for tested startup paths | PASS |
| Full optional dependency coverage / independent attestation signature verification | NOT VERIFIED |
| Actual model inference on CPU or GPU, actual quantization and benchmark workloads, HTTP serving | NOT VERIFIED (out of scope) |
| All 53 archive/extracted paths ignored by Git | PASS |
| Documentation trackable / Git diff check | PASS |

## Reproduction and removal

Read `AGENTS.md` before any write. Verify the working directory and resolved paths, and ensure existing directories are not external reparse points. Use project-local temporary/cache paths and never change global PATH.

Download the exact official asset to `tools/` when authorized access is available, or supply the archive directly within the project. Before extraction, check:

```powershell
$archive = 'tools/llama-b13368-bin-win-cpu-x64.zip'
Get-Item -LiteralPath $archive | Select-Object Name,Length
$actual = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
$expected = '6ddc1b22f4d41c191097cb1474e6ccc64d76f006c2b178cb04c61e64cddc103f'
if ($actual -ne $expected) { throw 'SHA-256 mismatch; do not extract or execute' }
.\.venv\Scripts\python.exe -I -B -m zipfile -l $archive
```

Inspect all members for the same path safety, file type, CRC, and architecture checks described above before extracting into a new empty `tools/llama.cpp/cpu/` directory. Do not overwrite an existing runtime. Preserve all original DLLs. For startup checks, use child-process-local temporary and cache/profile variables pointing to `cache/` and `cache/tmp/` and enforce a timeout; below are the verified executable commands (quantize help exit 1 is documented):

```powershell
.\tools\llama.cpp\cpu\llama-cli.exe --help
.\tools\llama.cpp\cpu\llama-cli.exe --version
.\tools\llama.cpp\cpu\llama-quantize.exe --help
.\tools\llama.cpp\cpu\llama-bench.exe --help
.\tools\llama.cpp\cpu\llama-bench.exe --version
.\tools\llama.cpp\cpu\llama-server.exe --help
.\tools\llama.cpp\cpu\llama-server.exe --version
```

For removal, first verify no active runtime processes and that the resolved archive and runtime directory are contained in the authorized repository with no external reparse points. Remove only the archive and the `tools/llama.cpp/cpu/` tree, retaining documentation, unrelated tools and other projects. No system uninstall is necessary.

## System impact and Git

Existing `.gitignore` excludes the archive and all 52 extracted files; no ignore-rule change was necessary. The setup document and README remain trackable. No model weights or research dependencies were installed, no Python environment modified, no Windows settings or PATH changed, no administrator operations, no persistent server, no intentional external writes, no commit and no push. No whole-system before/after snapshot was taken, so incidental external changes cannot be independently ruled out.
