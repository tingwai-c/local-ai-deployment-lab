# P0.6 - Docker Container Deployment

**Report date:** 2026-12-31  
**Phase status:** PASS - manual CPU container deployment and inference smoke tests completed. GPU container inference is NOT VERIFIED.

## Evidence and scope

All installation, image building, container inference and final Docker storage checks below were manually performed and reported by the user before this documentation session. The reported versions, identifiers, checksums, security settings and measurements were not independently reproduced here. This phase establishes reported CPU inference inside a Docker container on the previously prepared WSL2/Ubuntu environment; it does not establish GPU container support, formal benchmark results or absolute isolation.

## Environment

| Component | Reported version |
| --- | --- |
| Docker Engine | 29.1.3 |
| containerd | 2.2.1 |
| runc | 1.3.4 |
| Ubuntu base image | 24.04 |
| llama.cpp | b13368, commit `7b923e60a` |
| Model | Qwen2.5-1.5B-Instruct FP16 GGUF |

## Installation and system impact (historical)

| Item | Reported result |
| --- | --- |
| New Ubuntu packages | 16 |
| Upgraded packages | 0 |
| Removed packages | 0 |
| Download size | 74.8 MB |
| Estimated installed size | 283 MB |
| Docker group | Created; user was not added |
| Hello World container test | PASS |

These are historical changes to the Ubuntu environment, not actions performed in this documentation session. The reported installed size was an estimate, not a measured disk delta. Final service states were subsequently supplied by the user and are recorded below. The exact package list, daemon data directory and full-system changes remain NOT VERIFIED. Membership in the Docker group can grant root-equivalent control over the host; creating the group does not mean the user was added to it.

## Tested custom CPU image

| Item | Reported result |
| --- | --- |
| Image tag | `local-ai-deployment-lab:cpu-b13368` |
| Image ID | `sha256:d5608f056455c4a6e011363fc78fde2f40cde94f3e8a8fef902bbc8bbf3f53f7` |
| Ubuntu base image digest | `sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09` |
| Image disk usage | 255 MB |
| Content size | 79.5 MB |
| llama.cpp archive SHA-256 verification | PASS (reported) |

The tested base image was selected by the mutable `ubuntu:24.04` tag, not pinned to the recorded digest. The recorded digest and image ID identify the reported artifacts but do not guarantee byte-identical future builds; the base tag and APT package versions may change. Image size and content size are reported Docker metrics, not model size or inference memory.

## Dockerfile and build context preparation

The tested recipe is reproduced without modification in [docker/cpu/Dockerfile](../docker/cpu/Dockerfile). It starts from Ubuntu 24.04, installs the build's three runtime dependencies (`libgomp1`, `libssl3t64`, `libstdc++6`), verifies the official llama.cpp Linux runtime archive, extracts it, removes the copied archive in the extraction step, and exposes the llama-cli executable as the entrypoint. Docker image layers may retain content copied by earlier instructions even if it is removed later. No model is copied into the image by this recipe.

Use the verified official release archive:

- Release: llama.cpp b13368 (commit `7b923e60a`), [official release listing](https://github.com/ggml-org/llama.cpp/releases).
- Filename: `llama-b13368-bin-ubuntu-x64.tar.gz`.
- Expected SHA-256: `20bc773e5520fd593df1cd7f51d9845f4b7e565296fbda940db739727358ba83`.

The following is a proposed reproduction procedure, not a command log of the manual test. The exact original build-context path and build command were not supplied. No binary archive was downloaded, copied or committed during this documentation session.

1. Use the already downloaded, verified official archive; do not substitute an unrelated archive or model.
2. For a later authorized build, prepare a dedicated ignored context under the authorized project, for example `cache/docker/cpu-build/`. Stage only the exact archive at the root of that context (with its original filename). Do not use the whole repository as the build context or include model weights, WSL disks, credentials or unrelated files.
3. From the project root in Ubuntu, verify the staged archive before building. Use the version-controlled Dockerfile outside the context with `-f`:

```bash
cd cache/docker/cpu-build
printf '%s  %s\n' \
  '20bc773e5520fd593df1cd7f51d9845f4b7e565296fbda940db739727358ba83' \
  'llama-b13368-bin-ubuntu-x64.tar.gz' | sha256sum -c -
```

Stop if the checksum fails. Return to the project root before the illustrative build command:

```bash
docker build -f docker/cpu/Dockerfile \
  -t local-ai-deployment-lab:cpu-b13368 cache/docker/cpu-build
```

Docker checks the same checksum again inside the build. Build access to APT repositories and the base image may require networking; the reported inference containers were offline, not necessarily the image build. Do not execute the build unless authorized: a build can download layers and packages, write to the daemon's storage (whose location has not been verified), and require elevated Docker access. If elevation or external writes are required, stop and obtain explicit approval following [AGENTS.md](../AGENTS.md). No daemon configuration or group changes are assumed or proposed here.

## CPU container inference

Model: Qwen2.5-1.5B-Instruct FP16 GGUF, supplied to the container through a reported read-only bind mount.

| Test | Generation speed (tokens/s) | Response correct | Exit code |
| --- | ---: | --- | ---: |
| 1 | 11.4 | Yes | 0 |
| 2 | 11.3 | Yes | 0 |
| 3 | 11.3 | Yes | 0 |
| Mean | 11.33 | 3/3 correct | All zero |

Reported mean prompt processing speed: **89.53 tokens/s**.

These are CPU smoke-test observations. The individual prompt-processing speeds, exact invocation and runtime parameters, verbatim responses, latency, inference RAM, CPU usage and power measurements were not supplied and are NOT VERIFIED here. No missing measurements or command logs have been reconstructed.

## Container security controls

The following controls were reported for the manual inference runs. The options in the table are standard illustrative ways to express the controls at container runtime, not verified verbatim flags from the original runs.

| Reported control | Typical Docker runtime setting |
| --- | --- |
| No external container networking | `--network none` |
| Read-only root filesystem | `--read-only` |
| Read-only model bind mount | Bind mount with `readonly` |
| Non-root container user | `--user` with a non-root UID/GID |
| All extra Linux capabilities dropped | `--cap-drop ALL` |
| No-new-privileges | `--security-opt no-new-privileges` |
| Automatic container removal | `--rm` |
| Temporary tmpfs | `--tmpfs` |
| No published ports | Omit port publishing |

The tested Dockerfile deliberately remains unchanged: it has no `USER` instruction, so the reported non-root execution is a runtime control, not a property enforced by the image. These controls reduce exposure but must be applied to future runs; Docker does not provide absolute security isolation, and the runtime shares the Linux kernel with other processes in its host environment. The exact user ID, tmpfs settings and mount paths were not supplied. Do not mount the Docker socket, publish ports, or expand privileges without separate authorization.

## Final Docker storage

| Item | Reported result |
| --- | --- |
| Images | 3, 257.3 MB total |
| Containers | 0 |
| Local volumes | 0 |
| Build cache | 0 |

This is a final reported storage snapshot, not an independent query of current Docker state. No residual container was reported. Docker installation and images were retained after the services were stopped and disabled.

## Final service state

All four services were manually stopped and disabled with explicit user authorization after testing. The following states were reported by the user; no service inspection or configuration change was performed during documentation.

| Unit | Active state | Enablement state | Evidence |
| --- | --- | --- | --- |
| `docker.service` | inactive | disabled | Manual report |
| `docker.socket` | inactive | disabled | Manual report |
| `containerd.service` | inactive | disabled | Manual report |
| `ubuntu-fan.service` | inactive | disabled | Manual report |

Docker and its images remain installed. Disabling these units is distinct from uninstalling Docker or deleting image data. The report does not imply that other WSL services or WSL itself were stopped, or that these units cannot be started manually or through another activation mechanism. The historical service changes were user-authorized; no additional service change is authorized or performed by this document update.

## Git and project protection

Keep model weights, runtime archives, image exports and WSL virtual disks ignored and outside the versioned build recipe. Store any approved future image exports inside an ignored project directory such as `tools/docker/` or `cache/docker/`. The repository's ignore rules cover these directories, model weight formats, ZIP/TAR archives, compressed TAR exports and VHD/VHDX files. The Dockerfile and this document remain trackable.

Read-only repository checks in this session confirmed that representative model, runtime archive, image export (including compressed TAR) and virtual disk paths are ignored, and that no matching binary artifacts are tracked by Git. The Dockerfile and report are not ignored. The working tree was clean before these documentation changes.

This documentation session performs read-only Git checks; it does not run Docker, WSL, package managers or model inference, use elevated permissions, change system settings, alter other projects, or stage/commit/push files. No full-system snapshot comparison was performed.

## Validation summary

| Validation item | Status | Evidence basis |
| --- | --- | --- |
| Docker Engine and dependencies | PASS | Manual report |
| Hello World container | PASS | Manual report |
| Custom image build and archive checksum | PASS | Manual report |
| CPU container inference | PASS | Manual report (3/3 correct, all exits 0) |
| Inference security controls | PASS | Manual report |
| Final Docker storage | PASS | Manual report |
| NVIDIA container runtime registration | NOT VERIFIED for GPU use | Reported not registered |
| GPU container inference | NOT VERIFIED | Deferred |
| Git artifact exclusion and document trackability | PASS | Read-only repository checks |
| Formal benchmarking and independent reproduction | NOT VERIFIED | Not performed |
| Final service shutdown and disablement (4 units) | PASS | Manual report; not independently queried |
| Other system changes and daemon storage location | NOT VERIFIED | Not supplied |

## Limitations and next steps

- The CPU results are smoke tests, not formal benchmarks or a demonstration of repeatability.
- The NVIDIA container runtime was not registered; GPU container inference is deferred and NOT VERIFIED. No runtime installation or GPU configuration change is attempted here.
- The recorded Ubuntu base image digest was not pinned in the tested Dockerfile; a reproducible future variant may pin dependencies after separate validation.
- Docker does not provide absolute security isolation.
- No fresh Docker inspection, archive checksum calculation, inference run, or system-wide comparison was performed in this documentation session.

P0.6 completes the reported CPU container deployment milestone. A future controlled baseline and quantization study should preserve exact commands, individual measurements, repeated trials, resource metrics and exit codes. GPU container testing remains a separate, unverified task.
