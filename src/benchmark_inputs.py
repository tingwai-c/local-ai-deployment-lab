"""P1.2 native prompt freezing (no inference). Standard library only."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def local(path):
    p = ROOT / path
    # Reject reparse points, including junctions, on all existing ancestors.
    for part in (p, *p.parents):
        if part == ROOT.parent:
            break
        if part.exists() and getattr(part.lstat(), "st_file_attributes", 0) & 1024:
            raise ValueError(f"reparse point: {part.name}")
    if not p.resolve().is_relative_to(ROOT):
        raise ValueError("outside repository")
    return p.resolve()


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def child_env():
    cache = local("cache/p1")
    tmp = local("cache/tmp")
    cache.mkdir(parents=True, exist_ok=True)
    tmp.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith("LLAMA_ARG_") and k.upper() not in
           ("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN", "LLAMA_API_KEY")}
    for key in ("TEMP", "TMP", "TMPDIR"):
        env[key] = str(tmp)
    for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "XDG_CACHE_HOME",
                "HF_HOME", "LLAMA_CACHE", "CUDA_CACHE_PATH"):
        env[key] = str(cache)
    env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", PYTHONDONTWRITEBYTECODE="1",
               CUDA_VISIBLE_DEVICES="0")
    return env


def model_file(config):
    m = config["model"]
    p = local(m["path"])
    if p.suffix.lower() != ".gguf" or p.stat().st_size != m["expected_size_bytes"]:
        raise ValueError("model size/type mismatch")
    if digest(p) != m["expected_sha256"]:
        raise ValueError("model SHA-256 mismatch")
    return p


def candidate(definition, n):
    cycle = definition["word_cycle"]
    return definition["prefix"] + definition["joiner"].join(cycle[i % len(cycle)] for i in range(n))


def tokenize(exe, model, prompt, env):
    result = subprocess.run([str(exe), "-m", str(model), "--offline", "--ids",
                             "--prompt", prompt], cwd=exe.parent, env=env,
                            stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
    text = result.stdout.decode("utf-8", errors="strict")
    matches = re.findall(r"(?m)^\s*(\[\s*(?:\d+\s*,\s*)*\d*\s*\])\s*$", text)
    if result.returncode or len(matches) != 1:
        raise RuntimeError("native tokenizer failed or emitted ambiguous IDs")
    ids = json.loads(matches[0])
    if not all(type(i) is int and i >= 0 for i in ids):
        raise ValueError("invalid token IDs")
    return ids, result.stderr.decode("utf-8", errors="replace")


def freeze(config, config_hash, out, workers=2):
    """Check every prefix, in ordered batches; select first exact match."""
    if not 1 <= workers <= 4:
        raise ValueError("workers outside bounded range")
    model = model_file(config)
    definition = config["performance"]["prompt_definition"]
    targets = {w["prompt_tokens"]: w["id"] for w in config["performance"]["prompt_workloads"]}
    exe = local(config["runtime"]["backend_profiles"][0]["path"]).with_name("llama-tokenize.exe")
    exe = local(exe.relative_to(ROOT))
    gpu_exe = local(config["runtime"]["backend_profiles"][1]["path"]).with_name("llama-tokenize.exe")
    gpu_exe = local(gpu_exe.relative_to(ROOT))
    env = child_env()
    # v1.1: the exhaustive v1.0 search is preserved. Recreate the two frozen
    # candidates from tracked generation logic; verify fresh native IDs on both
    # builds and the recorded exact-byte/ID hashes before writing a new manifest.
    if definition.get("frozen_inputs"):
        records = []
        for spec in definition["frozen_inputs"]:
            prompt = candidate(definition, spec["word_count"])
            ids, warning = tokenize(exe, model, prompt, env)
            other, other_warning = tokenize(gpu_exe, model, prompt, env)
            data = prompt.encode("utf-8")
            id_hash = hashlib.sha256(json.dumps(ids, separators=(",", ":")).encode()).hexdigest()
            if (ids != other or len(ids) != spec["prompt_tokens"] or targets.get(len(ids)) != spec["item_id"]
                    or hashlib.sha256(data).hexdigest() != spec["prompt_sha256"] or id_hash != spec["token_ids_sha256"]):
                raise ValueError("frozen prompt text/token identity mismatch")
            path = out / (spec["item_id"] + ".txt")
            with path.open("xb") as f:
                f.write(data)
            records.append({**spec, "token_ids": ids, "text_file": path.name,
                            "cpu_tokenizer_stderr": warning, "gpu_tokenizer_stderr": other_warning})
        if len(records) != len(targets) or {r["item_id"] for r in records} != set(targets.values()):
            raise ValueError("incomplete frozen inputs")
        manifest = {"config_hash": config_hash, "model_sha256": config["model"]["expected_sha256"],
                    "tokenizer_cpu_sha256": digest(exe), "tokenizer_gpu_sha256": digest(gpu_exe),
                    "scope": "recreated frozen v1.0 search results; fresh CPU/CUDA native token IDs validated; runtime evaluation separately verified",
                    "prompts": records}
        out.joinpath("prompts.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return manifest
    found = {}
    def one(n):
        prompt = candidate(definition, n)
        ids, warning = tokenize(exe, model, prompt, env)
        return n, prompt, ids, warning
    with out.joinpath("prefix-counts.jsonl").open("x", encoding="utf-8") as trace, \
         concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        for start in range(0, definition["max_words"] + 1, 8):
            for n, prompt, ids, warning in pool.map(one, range(start, min(start + 8, definition["max_words"] + 1))):
                trace.write(json.dumps({"words": n, "tokens": len(ids)}) + "\n")
                trace.flush()
                if len(ids) in targets and len(ids) not in found:
                    # Same model/tokenizer on GPU build; no GPU generation.
                    other, other_warning = tokenize(gpu_exe, model, prompt, env)
                    if other != ids:
                        raise ValueError("backend tokenizer mismatch")
                    item = targets[len(ids)]
                    data = prompt.encode("utf-8")
                    path = out / f"{item}.txt"
                    with path.open("xb") as f:
                        f.write(data)
                    found[len(ids)] = {"item_id": item, "word_count": n, "prompt_tokens": len(ids),
                        "token_ids": ids, "prompt_sha256": hashlib.sha256(data).hexdigest(),
                        "text_file": path.name, "cpu_tokenizer_stderr": warning,
                        "gpu_tokenizer_stderr": other_warning}
                if len(found) == len(targets):
                    break
            if len(found) == len(targets):
                break
    if set(found) != set(targets):
        raise ValueError("no exact candidate for all workloads")
    manifest = {"config_hash": config_hash, "model_sha256": config["model"]["expected_sha256"],
                "tokenizer_cpu_sha256": digest(exe), "tokenizer_gpu_sha256": digest(gpu_exe),
                "scope": "native tokenizer IDs only; actual CLI evaluated input count NOT VERIFIED",
                "prompts": list(found.values())}
    out.joinpath("prompts.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest

