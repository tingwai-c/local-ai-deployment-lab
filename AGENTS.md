# AGENTS.md — Mandatory project isolation and system protection

These rules apply to all work on **大语言模型量化与边缘部署 / Local AI Deployment Lab**. Treat them as mandatory, not optional recommendations. Follow higher-priority sandbox and system instructions; approval does not override a sandbox denial.

## Authorized workspace

- Restrict all project-related file creation, modification and deletion to the repository root identified by `git rev-parse --show-toplevel` and its descendants, currently the user-authorized Local AI Deployment Lab workspace.
- Verify the working directory before any write. For deletion or moving, verify resolved targets remain within the authorized repository; do not follow a symlink or junction outside it.
- Do not modify other repositories, projects or Python environments, including Cinema in Data.
- Use only the repository-local `.venv` and its explicit interpreter path. Do not install packages globally or change the standalone/base interpreter.
- Keep models, downloaded tools, datasets, benchmark artifacts, caches and temporary files within the repository. Use `cache/` and `cache/tmp/`; redirect process-local `TEMP`, `TMP`, `TMPDIR` and tool-specific cache variables as appropriate before running a tool that can write. Do not persist environment changes or modify system PATH. Disable external caches and update checks where practical; if a tool cannot be confined, stop and request approval.
- Do not download model weights, install research dependencies, or start experiments until authorized for the corresponding research phase.

## System protection and approval

- Do not modify Windows settings, system PATH, registry, BIOS, GPU drivers or security settings. Do not install system-level software (including WSL2 or Docker) without explicit user approval.
- If an operation requires administrator privileges or writes outside the project directory, stop before executing it. Explain the purpose, necessity, affected paths/software, impact, risks and recovery/rollback procedure, and request explicit user approval.
- Never bypass sandbox restrictions, permissions, or access denials. If approval is not available, report the blocker and leave that action undone.
- Report any observed changes outside the repository, including unexpected ones; clearly distinguish verified facts from changes that cannot be independently checked.

## Git, privacy and validation

- Keep source code, documentation, configuration templates and approved research results trackable. Store raw/generated artifacts in ignored locations. Do not publish credentials, personal identifiers, full machine-specific paths or unapproved data/artifacts. Version only sanitized, reviewed results in `results/approved/` and small reviewed datasets in `datasets/curated/`.
- Do not automatically commit or push. Do not modify Git configuration or history unless specifically authorized.
- Validate work with the smallest appropriate local checks. Report each required check as PASS, FAIL or NOT VERIFIED, and disclose remaining limitations and system impact.
