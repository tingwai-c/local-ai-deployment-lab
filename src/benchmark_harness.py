"""Windows native benchmark driver. P1.2 does not authorize formal execution."""
import argparse
import csv
import ctypes as ct
from ctypes import wintypes as wt
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys
import threading
import time
import unicodedata
import uuid

from benchmark_inputs import ROOT, local, digest, child_env, model_file, freeze

BASE = "configs/baseline-benchmark.json"
METHOD = "docs/benchmark-methodology.md"
NV_FIELDS = "index,name,driver_version,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu,power.draw"
TIMING = re.compile(r"(prompt eval time|(?<!prompt )eval time)\s*=\s*([\d.]+)\s*ms\s*/\s*(\d+)\s*(?:tokens|runs)\s*\([^\r\n]*?([\d.]+)\s+tokens per second\)")
FLAG_RE = re.compile(r"(?<![\w-])(--[\w-]+)(?![\w-])")


def utc():
    return datetime.now(timezone.utc).isoformat()


def read_config(path):
    path = local(path)
    c = json.loads(path.read_text(encoding="utf-8"))
    baseline = json.loads(local(BASE).read_text(encoding="utf-8"))
    for key in ("runtime", "common", "session", "performance", "quality", "telemetry", "metrics", "data", "p2"):
        if c[key] != baseline[key]:
            raise ValueError(f"protocol changed: {key}; explicit new version required")
    if c["model"]["precision"] == "FP16":
        if c["model"] != baseline["model"]:
            raise ValueError("FP16 model identity changed")
    else:
        m = c["model"]
        if m["precision"] not in baseline["p2"]["allowed_precisions"] or m.get("source_fp16_sha256") != baseline["model"]["expected_sha256"]:
            raise ValueError("P2 precision or lineage mismatch")
        if not m.get("quantization_provenance") or m["id"] != baseline["model"]["id"] or m["format"] != "GGUF":
            raise ValueError("P2 provenance required")
    for w in c["performance"]["prompt_workloads"]:
        if w["prompt_tokens"] + w["generation_tokens"] > c["common"]["context_tokens"]:
            raise ValueError("workload exceeds context")
    conditions = set(c["performance"]["external_warmup_order"])
    rounds = c["performance"]["measured_round_order"]
    if len(rounds) != 5 or len(conditions) != 4 or any(len(r) != 4 or set(r) != conditions for r in rounds):
        raise ValueError("schedule invalid")
    return c, digest(path)


def profiles(c):
    return {p["id"]: p for p in c["runtime"]["backend_profiles"]}


def schedule(c, track):
    if track == "performance":
        for cell in c["performance"]["external_warmup_order"]:
            b, item = cell.split("/")
            yield (b, item, 0, True)
        for rep, row in enumerate(c["performance"]["measured_round_order"], 1):
            for cell in row:
                b, item = cell.split("/")
                yield (b, item, rep, False)
    else:
        for n, item in enumerate(c["quality"]["items"]):
            for b in (("win-cpu", "win-gpu") if n % 2 == 0 else ("win-gpu", "win-cpu")):
                yield (b, item["id"], 1, False)


def flags(c, profile, track):
    x = c["common"]
    a = ["--device", profile["device"], "--gpu-layers", str(profile["gpu_layers"]),
         "--kv-offload" if profile["kv_offload"] else "--no-kv-offload",
         "--op-offload" if profile["op_offload"] else "--no-op-offload",
         "--fit", profile["fit"], "--ctx-size", str(x["context_tokens"]),
         "--threads", str(x["threads"]), "--threads-batch", str(x["batch_threads"]),
         "--batch-size", str(x["batch_tokens"]), "--ubatch-size", str(x["micro_batch_tokens"]),
         "--cache-type-k", x["kv_cache_type_k"], "--cache-type-v", x["kv_cache_type_v"],
         "--flash-attn", x["flash_attention"], "--load-mode", "mmap",
         "--parallel", "1", "--temperature", str(x["temperature"]), "--seed", str(x["seed"]),
         "--warmup", "--single-turn", "--simple-io", "--no-display-prompt", "--color", "off",
         "--log-colors", "off", "--perf", "--offline", "--verbosity", str(x["verbosity"]),
         "--log-timestamps", "--n-predict", str(c["performance"]["fixed_generation_tokens"]
            if track == "performance" else c["quality"]["max_generation_tokens"])]
    if track == "performance":
        a += ["--no-conversation", "--ignore-eos"]
    return a


def inspect(c):
    env = child_env()
    evidence = {}
    for b, profile in profiles(c).items():
        exe = local(profile["path"])
        info = {}
        for name in ("llama-cli.exe", "llama-completion.exe", "llama-bench.exe", "llama-tokenize.exe"):
            tool = local(exe.with_name(name).relative_to(ROOT))
            r = subprocess.run([str(tool), "--help"], cwd=tool.parent, env=env,
                               capture_output=True, timeout=20, stdin=subprocess.DEVNULL)
            helptext = (r.stdout + r.stderr).decode("utf-8", errors="replace")
            info[name] = {"exit": r.returncode, "flags": sorted(set(FLAG_RE.findall(helptext))),
                          "sha256": digest(tool), "help": helptext}
        r = subprocess.run([str(exe), "--version"], cwd=exe.parent, env=env,
                           capture_output=True, timeout=20, stdin=subprocess.DEVNULL)
        version = (r.stdout+r.stderr).decode("utf-8", errors="replace")
        info["version"] = version
        info["version_ok"] = r.returncode == 0 and "build 13368" in version and c["runtime"]["commit"][:9] in version
        available = set(info["llama-cli.exe"]["flags"])
        info["missing"] = {t: sorted(set(FLAG_RE.findall(" ".join(flags(c, profile, t)+["--model","--prompt","--log-file"]))) - available)
                           for t in ("performance","quality")}
        info["dll_inventory"] = {p.name: digest(local(p.relative_to(ROOT))) for p in exe.parent.glob("*.dll")}
        evidence[b] = info
    return evidence


def parse_native(log, stdout, prompt=None):
    result = {"prompt_tps": None, "generation_tps": None, "prompt_eval_count": None,
              "generation_eval_count": None, "actual_prompt_tokens": None,
              "actual_generated_tokens": None, "offloaded_layers": None,
              "load_initialize_ms": None, "response": None, "truncated": None}
    for match in TIMING.finditer(log):
        kind = "prompt" if match[1].startswith("prompt") else "generation"
        result[kind+"_tps"] = float(match[4])
        result[kind+"_eval_count"] = int(match[3])
        result[kind+"_eval_ms"] = float(match[2])
    m = re.findall(r"task\.n_tokens\s*=\s*(\d+)", log)
    if len(m) == 1:
        result["actual_prompt_tokens"] = int(m[0])
    # Accept only a labeled completion counter, not eval runs or retokenization.
    m = re.findall(r'"tokens_predicted"\s*:\s*(\d+)', log)
    if m and len(set(m)) == 1:
        result["actual_generated_tokens"] = int(m[0])
    m = re.findall(r"offloaded\s+(\d+)/(\d+)\s+layers\s+to GPU", log)
    if m:
        result["offloaded_layers"] = [int(k) for k in m[-1]]
    starts = re.findall(r"(?m)^(\d+\.\d+\.\d+\.\d+) .*srv\s+load_model: loading model ", log)
    ends = re.findall(r"(?m)^(\d+\.\d+\.\d+\.\d+) .*srv\s+server_run_i: model loaded\s*$", log)
    def tick(s):
        a,b,c,d = map(int,s.split("."))
        return a*60000+b*1000+c+d/1000
    if len(starts)==len(ends)==1 and tick(ends[0]) >= tick(starts[0]):
        result["load_initialize_ms"] = tick(ends[0])-tick(starts[0])
    m = re.search(r"(?m)^> "+re.escape(prompt or "")+r"\r?\n(.*?)\r?\n\s*\[ Prompt:\s*[\d.]+ t/s \| Generation:\s*[\d.]+ t/s \]\s*\r?\n\s*Exiting\.\.\.\s*$", stdout, re.S) if prompt is not None else None
    if m:
        result["response"] = m[1].strip()
    return result


def effective_controls(log, c, p):
    x = c["common"]
    settings = {"context": ("n_ctx", x["context_tokens"]), "batch": ("n_batch", x["batch_tokens"]),
                "microbatch": ("n_ubatch", x["micro_batch_tokens"]), "flash": ("flash_attn", x["flash_attention"])}
    checks = {}
    for key,(field,value) in settings.items():
        found = re.findall(r"(?m)llama_context:\s*"+field+r"\s*=\s*(\w+)", log)
        accepted={str(value)}
        if key=="flash" and value=="off": accepted.add("disabled")
        checks[key] = ("PASS" if all(v in accepted for v in found) else "FAIL") if found else "NOT_VERIFIED"
    m = re.findall(r"n_threads = (\d+) \(n_threads_batch = (\d+)\)", log)
    checks["threads"] = ("PASS" if all(tuple(map(int,v))==(x["threads"],x["batch_threads"]) for v in m) else "FAIL") if m else "NOT_VERIFIED"
    seq=re.findall(r"llama_context:\s*n_seq_max\s*=\s*(\d+)",log)
    checks["parallel"]=("PASS" if all(int(v)==x["streams"] for v in seq) else "FAIL") if seq else "NOT_VERIFIED"
    kv=re.findall(r"K \((\w+)\):[^\r\n]+V \((\w+)\):",log)
    checks["kv_types"]=("PASS" if all(v==(x["kv_cache_type_k"],x["kv_cache_type_v"]) for v in kv) else "FAIL") if kv else "NOT_VERIFIED"
    device=re.findall(r"(CPU|CUDA\d+) KV buffer size",log)
    checks["kv_device"]=("PASS" if all(v==("CUDA0" if p["kv_offload"] else "CPU") for v in device) else "FAIL") if device else "NOT_VERIFIED"
    temperature=re.findall(r"\btemp\s*=\s*([\d.]+)",log)
    checks["temperature"]=("PASS" if all(float(v)==x["temperature"] for v in temperature) else "FAIL") if temperature else "NOT_VERIFIED"
    checks["warmup"]="PASS" if "warming up the model with an empty run" in log else "NOT_VERIFIED"
    modes=re.findall(r"load_mode = (\w+)",log)
    checks["load_mode"]=("PASS" if set(modes)=={"mmap"} else "FAIL") if modes else "NOT_VERIFIED"
    listeners=re.findall(r"listening on (https?://[^\s]+)",log)
    checks["listener"]=("PASS" if all(re.match(r"https?://127\.0\.0\.1:\d+$",v) for v in listeners) else "FAIL") if listeners else "NOT_VERIFIED"
    return checks


def objective_score(item, response):
    if response is None:
        return 0
    norm = unicodedata.normalize("NFC",response).strip()
    return int(norm in [unicodedata.normalize("NFC",v).strip() for v in item["accepted_answers"]])


def gpu_sample(env):
    tool = shutil.which("nvidia-smi.exe")
    if not tool:
        return None
    try:
        r = subprocess.run([tool,"-i","0","--query-gpu="+NV_FIELDS,"--format=csv,noheader,nounits"],
                           env=env, cwd=ROOT, capture_output=True, timeout=3, stdin=subprocess.DEVNULL)
        if r.returncode:
            return None
        row = next(csv.reader(r.stdout.decode("utf-8").splitlines()))
        if len(row)!=9:
            return None
        def number(v):
            try: return float(v.strip())
            except ValueError: return None
        return dict(index=row[0].strip(), name=row[1].strip(), driver=row[2].strip(),
                    total=number(row[3]), used=number(row[4]), free=number(row[5]),
                    utilization=number(row[6]), temperature=number(row[7]), power=number(row[8]))
    except (OSError, subprocess.TimeoutExpired, StopIteration, UnicodeError):
        return None


class MemoryStatus(ct.Structure):
    _fields_ = [("length",wt.DWORD),("load",wt.DWORD)]+[(k,ct.c_ulonglong) for k in
        ("total_phys","avail_phys","total_page","avail_page","total_virtual","avail_virtual","avail_extended")]


class MemoryCounters(ct.Structure):
    _fields_ = [("cb",wt.DWORD),("faults",wt.DWORD)]+[(k,ct.c_size_t) for k in
        ("peak_working","working","quota_peak_paged","quota_paged","quota_peak_nonpaged",
         "quota_nonpaged","pagefile","peak_pagefile","private")]


class PowerStatus(ct.Structure):
    _fields_ = [("ac",ct.c_ubyte),("flag",ct.c_ubyte),("percent",ct.c_ubyte),("system",ct.c_ubyte),
                ("life",wt.DWORD),("full",wt.DWORD)]


def system_snapshot():
    k = ct.windll.kernel32
    m = MemoryStatus(); m.length=ct.sizeof(m)
    power = PowerStatus()
    ok = k.GlobalMemoryStatusEx(ct.byref(m))
    p = k.GetSystemPowerStatus(ct.byref(power))
    return {"ram_available_gib": m.avail_phys/2**30 if ok else None,
            "disk_free_gib": shutil.disk_usage(ROOT).free/2**30,
            "ac": int(power.ac) if p else None}


def cpu_ticks():
    f = [wt.FILETIME() for _ in range(3)]
    if not ct.windll.kernel32.GetSystemTimes(*(ct.byref(v) for v in f)):
        return None
    return [v.dwHighDateTime*2**32+v.dwLowDateTime for v in f]


def gate(c, b, env):
    g = c["session"]["preflight"]
    start = time.monotonic()
    last = None
    while time.monotonic()-start < g["wait_limit_seconds"]:
        a = cpu_ticks(); t = time.monotonic(); samples=[]
        while time.monotonic()-t < g["observation_window_seconds"]:
            s=gpu_sample(env)
            if s: samples.append(s)
            time.sleep(0.25)
        z=cpu_ticks(); snap=system_snapshot()
        if a and z and (total:=z[1]-a[1]+z[2]-a[2])>0:
            snap["cpu_utilization"]=100*(1-(z[0]-a[0])/total)
        else: snap["cpu_utilization"]=None
        snap["gpu_samples"]=samples
        def at_least(v, limit): return v is not None and v>=limit
        def at_most(v, limit): return v is not None and v<=limit
        ok=at_least(snap["ram_available_gib"],g["minimum_available_ram_gib"]) and at_least(snap["disk_free_gib"],g["minimum_project_disk_free_gib"]) and at_most(snap["cpu_utilization"],g["cpu_utilization_max_percent"]) and snap["ac"]==1
        if samples:
            values=[x["utilization"] for x in samples if x["utilization"] is not None]
            ok=ok and bool(values) and at_most(statistics.mean(values) if values else None,g["gpu_utilization_max_percent"]) and at_most(samples[-1]["temperature"],g["gpu_temperature_max_c"])
            if b=="win-gpu": ok=ok and at_least(samples[-1]["free"],g["minimum_available_gpu_vram_mib"])
        elif b=="win-gpu": ok=False
        last=snap
        if ok: return True,snap
    return False,last


def process_memory(proc):
    m=MemoryCounters(); m.cb=ct.sizeof(m)
    if ct.windll.psapi.GetProcessMemoryInfo(ct.c_void_p(int(proc._handle)),ct.byref(m),m.cb):
        return {"working_mib":m.working/2**20,"private_mib":m.private/2**20}
    return {}


class Job:
    """Own only the experiment's process tree. Fail closed if containment denied."""
    def __init__(self):
        self.k=ct.WinDLL("kernel32",use_last_error=True)
        self.k.CreateJobObjectW.restype=wt.HANDLE
        self.k.AssignProcessToJobObject.argtypes=[wt.HANDLE,wt.HANDLE]
        self.k.TerminateJobObject.argtypes=[wt.HANDLE,wt.UINT]
        self.k.CloseHandle.argtypes=[wt.HANDLE]
        self.k.QueryInformationJobObject.argtypes=[wt.HANDLE,ct.c_int,ct.c_void_p,wt.DWORD,ct.c_void_p]
        self.handle=self.k.CreateJobObjectW(None,None)
        if not self.handle: raise OSError(ct.get_last_error(),"CreateJobObject")
        class Basic(ct.Structure):
            _fields_=[("user",ct.c_longlong),("job",ct.c_longlong),("flags",wt.DWORD),
                      ("minimum",ct.c_size_t),("maximum",ct.c_size_t),("active",wt.DWORD),
                      ("affinity",ct.c_size_t),("priority",wt.DWORD),("scheduling",wt.DWORD)]
        class Extended(ct.Structure):
            _fields_=[("basic",Basic),("io",ct.c_ulonglong*6),("process_limit",ct.c_size_t),
                      ("job_limit",ct.c_size_t),("peak_process",ct.c_size_t),("peak_job",ct.c_size_t)]
        info=Extended(); info.basic.flags=0x2000  # KILL_ON_JOB_CLOSE
        self.k.SetInformationJobObject.argtypes=[wt.HANDLE,ct.c_int,ct.c_void_p,wt.DWORD]
        if not self.k.SetInformationJobObject(self.handle,9,ct.byref(info),ct.sizeof(info)):
            self.close(); raise OSError(ct.get_last_error(),"SetInformationJobObject")
    def assign(self,proc):
        if not self.k.AssignProcessToJobObject(self.handle,wt.HANDLE(int(proc._handle))):
            raise OSError(ct.get_last_error(),"AssignProcessToJobObject")
    def active(self):
        # JOBOBJECT_BASIC_ACCOUNTING_INFORMATION: 4 LARGE_INTEGER, 4 DWORD.
        data=(ct.c_byte*48)()
        if not self.k.QueryInformationJobObject(self.handle,1,ct.byref(data),ct.sizeof(data),None):
            raise OSError(ct.get_last_error(),"QueryInformationJobObject")
        return int.from_bytes(bytes(data[40:44]),"little")
    def kill(self):
        if not self.k.TerminateJobObject(self.handle,1):
            raise OSError(ct.get_last_error(),"TerminateJobObject")
    def close(self):
        self.k.CloseHandle(self.handle)


def capture(argv, out, env, c, baseline):
    start=time.perf_counter(); started=utc()
    samples=[]; stop=threading.Event(); timeout=False; job=Job()
    proc=None; threads=[]; cleanup=False
    def sample(kind, interval):
        while not stop.is_set():
            t=time.perf_counter()
            value=process_memory(proc) if kind=="ram" else gpu_sample(env)
            samples.append({"elapsed_ms":(t-start)*1000,"utc":utc(),"kind":kind,"value":value})
            stop.wait(max(0,interval-(time.perf_counter()-t)))
    try:
        with (out/"stdout.bin").open("xb") as stdout, (out/"stderr.bin").open("xb") as stderr:
            proc=subprocess.Popen(argv,cwd=Path(argv[0]).parent,env=env,stdin=subprocess.DEVNULL,
                                  stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
            try: job.assign(proc)
            except OSError:
                proc.kill(); proc.wait(timeout=10); raise
            for kind, key in (("ram","ram_sample_interval_ms"),("gpu","gpu_sample_interval_ms")):
                th=threading.Thread(target=sample,args=(kind,c["telemetry"][key]/1000),daemon=True)
                threads.append(th); th.start()
            try: proc.wait(timeout=c["common"]["timeout_seconds"])
            except subprocess.TimeoutExpired:
                timeout=True; job.kill(); proc.wait(timeout=10)
            wall=(time.perf_counter()-start)*1000
            finished=utc()
            if job.active(): job.kill()
            deadline=time.monotonic()+10
            while job.active() and time.monotonic()<deadline: time.sleep(.05)
            cleanup=job.active()==0
    finally:
        stop.set()
        for th in threads: th.join(5)
        try:
            if proc and proc.poll() is None:
                job.kill(); proc.wait(timeout=10)
        finally: job.close()
        with (out/"telemetry.jsonl").open("x",encoding="utf-8") as f:
            for s in sorted(samples,key=lambda s:s["elapsed_ms"]):
                f.write(json.dumps(s,ensure_ascii=False)+"\n")
    if not cleanup: raise RuntimeError("experiment process tree cleanup NOT VERIFIED")
    ram=[s["value"] for s in samples if s["kind"]=="ram" and s["value"]]
    gpu=[s for s in samples if s["kind"]=="gpu" and s["value"]]
    def maximum(xs): return max(xs) if xs else None
    used=[s["value"]["used"] for s in gpu if s["value"]["used"] is not None]
    idle=[x["used"] for x in baseline.get("gpu_samples",[]) if x["used"] is not None]
    power=[(s["elapsed_ms"],s["value"]["power"]) for s in gpu if s["value"]["power"] is not None]
    # Integrate only contiguous samples with supported numeric readings, no extrapolation.
    energy=duration=0.0
    for a,b in zip(power,power[1:]):
        dt=(b[0]-a[0])/1000
        if 0<dt<=2*c["telemetry"]["gpu_sample_interval_ms"]/1000:
            energy+=(a[1]+b[1])/2*dt; duration+=dt
    values={"wall_latency_ms":wall,"peak_working_set_mib":maximum([s["working_mib"] for s in ram]),
            "peak_private_bytes_mib":maximum([s["private_mib"] for s in ram]),
            "peak_vram_used_mib":maximum(used),"delta_vram_mib":max(used)-statistics.median(idle) if used and idle else None,
            "gpu_energy_j":energy if duration else None,"gpu_power_mean_w":energy/duration if duration else None,
            "power_observed_seconds":duration,"ttft_ms":None,"ttfv_ms":None,"response_latency_ms":None,
            "cpu_package_power_mean_w":None,"wall_power_mean_w":None}
    return proc.returncode,timeout,started,finished,values


def session_dir(c, suffix):
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    p=local(Path(c["data"]["raw_root"])/f"{stamp}-{c['schema_version']}-{suffix}-{uuid.uuid4().hex[:8]}")
    p.mkdir(parents=True,exist_ok=False)
    return p


def write_json(p,data):
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")


def run_trials(c, chash, evidence, track, plan, out, prompt_manifest=None, pilot=False):
    env=child_env(); model=model_file(c); model_sha=c["model"]["expected_sha256"]
    manifest={"status":"pilot" if pilot else "formal","config_hash":chash,"protocol_hash":digest(local(METHOD)),
              "model_sha256":model_sha,"model_size_bytes":model.stat().st_size,"precision":c["model"]["precision"],
              "runtime":evidence,"os":sys.getwindowsversion().build,"logical_processors":os.cpu_count(),
              "dataset_hash":hashlib.sha256(json.dumps(c["quality"]["items"],ensure_ascii=False,sort_keys=True).encode()).hexdigest()}
    write_json(out/"manifest.json",manifest)
    rows=[]; blocked=None
    quality={x["id"]:x for x in c["quality"]["items"]}
    prompts={}
    if prompt_manifest:
        pp=local(prompt_manifest); frozen=json.loads(pp.read_text(encoding="utf-8"))
        if frozen["config_hash"]!=chash or frozen["model_sha256"]!=model_sha: raise ValueError("prompt provenance changed")
        for x in frozen["prompts"]:
            f=local(pp.parent.joinpath(x["text_file"]).relative_to(ROOT))
            if digest(f)!=x["prompt_sha256"] or len(x["token_ids"])!=x["prompt_tokens"]: raise ValueError("prompt manifest mismatch")
            prompts[x["item_id"]]=(f.read_bytes().decode("utf-8"),x["prompt_tokens"])
    for b,item,rep,warmup in plan:
        p=profiles(c)[b]; e=evidence[b]
        title="pilot" if pilot else track
        rid=f"{out.name}__{c['model']['precision']}__{b}__{title}__{item}__r{rep:02}__a01"
        row={k:None for k in c["data"]["required_trial_fields"]}
        prompt,expected=prompts[item] if track=="performance" else (quality[item]["prompt"],None)
        row["prompt_sha256"]=hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        row["source_track"]=track
        row.update(session_id=out.name,run_id=rid,protocol_hash=manifest["protocol_hash"],config_hash=chash,
                   precision=c["model"]["precision"],model_sha256=model_sha,backend=b,
                   runtime_hash=e["llama-cli.exe"]["sha256"],track=title,item_id=item,rep=rep,attempt=1,
                   warmup=warmup,expected_prompt_tokens=expected,
                   expected_generated_tokens=c["performance"]["fixed_generation_tokens"] if track=="performance" else None,
                   status="ABORTED",metrics={},metric_status={},artifact_paths={})
        if not blocked and (not e["version_ok"] or e["missing"][track]): blocked="runtime flags/version incompatible: "+str(e["missing"][track])
        if not blocked:
            if rows: time.sleep(c["session"]["minimum_pause_seconds"])
            ok,snap=gate(c,b,env)
            row["preflight"]=snap
            if not ok: blocked="resource gate did not pass"
        if blocked:
            row["failure_reason"]=blocked
        else:
            attempt=out/rid; attempt.mkdir()
            log=attempt/"runtime.log"
            exe=local(p["path"])
            argv=[str(exe),"--model",str(model),*flags(c,p,track),"--log-file",str(log),"--prompt",prompt]
            row["actual_argv_sanitized"]=[v.replace(str(ROOT),"<repo>") for v in argv]
            row["artifact_paths"]={k:str((attempt/k).relative_to(ROOT)) for k in ("runtime.log","stdout.bin","stderr.bin","telemetry.jsonl")}
            try:
                ec,to,st,fin,measure=capture(argv,attempt,env,c,snap)
                row.update(exit_code=ec,timeout=to,started_at_utc=st,finished_at_utc=fin,cleanup_verified=True)
                raw=(attempt/"stdout.bin").read_bytes()
                try: stdout=raw.decode("utf-8",errors="strict")
                except UnicodeError: stdout=None
                text=log.read_text(encoding="utf-8",errors="replace") if log.exists() else ""
                native=parse_native(text,stdout or "",prompt)
                controls=effective_controls(text,c,p)
                row.update(actual_prompt_tokens=native["actual_prompt_tokens"],actual_generated_tokens=native["actual_generated_tokens"],
                           offloaded_layers=native["offloaded_layers"],controls=controls,response=native["response"],
                           native_counts={k:v for k,v in native.items() if k.endswith("_count") or k.endswith("_eval_ms")})
                measure.update({k:native[k] for k in ("prompt_tps","generation_tps","load_initialize_ms")})
                measure["model_size_bytes"]=model.stat().st_size
                row["metrics"]=measure
                row["metric_status"]={k:{"status":"PASS" if v is not None else "NOT_VERIFIED",
                                         "reason":None if v is not None else "no reliable measurement source"} for k,v in measure.items()}
                actual=native["offloaded_layers"]
                backend_ok=(actual==[p["expected_offloaded_layers"],p["expected_offloaded_layers"]] and "CUDA0" in text) if b=="win-gpu" else (not actual or actual[0]==0) and not re.search(r"CUDA\d+ model buffer size",text)
                if b=="win-cpu" and not re.search(r"CPU(?:_Mapped)? model buffer size",text): backend_ok=False
                fail=ec!=0 or to or not backend_ok or "FAIL" in controls.values()
                unknown="NOT_VERIFIED" in controls.values() or native["prompt_tps"] is None or native["generation_tps"] is None
                if track=="performance":
                    fail=fail or (native["actual_prompt_tokens"] is not None and native["actual_prompt_tokens"]!=expected) or (native["actual_generated_tokens"] is not None and native["actual_generated_tokens"]!=row["expected_generated_tokens"])
                    unknown=unknown or native["actual_prompt_tokens"] is None or native["actual_generated_tokens"] is None
                else:
                    unknown=unknown or native["response"] is None or native["actual_prompt_tokens"] is None
                row["status"]="FAIL" if fail else "NOT_VERIFIED" if unknown else "PASS"
                row["failure_reason"]=None if row["status"]=="PASS" else "exit/timeout/backend/controls/count mismatch or missing required evidence; see raw logs"
                if track=="quality" and quality[item]["type"]=="objective":
                    row["objective_score"]=objective_score(quality[item],native["response"] if row["status"]=="PASS" else None)
                if warmup and row["status"]!="PASS": blocked="warm-up invalid; session stopped"
            except (OSError,RuntimeError,subprocess.TimeoutExpired) as exc:
                row.update(status="FAIL",failure_reason=str(exc),cleanup_verified=False)
                blocked="process or cleanup failure; no further launches"
        rows.append(row)
        with (out/"trials.jsonl").open("a",encoding="utf-8") as f: f.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+"\n")
        print(json.dumps({"backend":b,"item":item,"status":row["status"],"reason":row["failure_reason"]},ensure_ascii=True),flush=True)
    with (out/"trials.csv").open("x",encoding="utf-8",newline="") as f:
        fields=["run_id","backend","item_id","rep","warmup","status","exit_code","actual_prompt_tokens","actual_generated_tokens","failure_reason"]+list({m["id"]:None for m in c["metrics"]})
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");writer.writeheader()
        for row in rows: writer.writerow({**row,**row["metrics"]})
    if not pilot and track=="performance":
        summary=[]
        for b,item in sorted({(r["backend"],r["item_id"]) for r in rows}):
            group=[r for r in rows if r["backend"]==b and r["item_id"]==item and not r["warmup"]]
            valid=[r for r in group if r["status"]=="PASS"]
            for m in c["metrics"]:
                key=m["id"]; vals=[r["metrics"][key] for r in valid if r["metrics"].get(key) is not None]
                summary.append({"backend":b,"item":item,"metric":key,"n_scheduled":len(group),"n_valid":len(valid),
                                "n_failed":len(group)-len(valid),"n_available":len(vals),"complete":len(valid)==5 and len(vals)==5,
                                "mean":statistics.mean(vals) if vals else None,"sample_sd_ddof1":statistics.stdev(vals) if len(vals)>1 else None,
                                "median":statistics.median(vals) if vals else None,"min":min(vals) if vals else None,"max":max(vals) if vals else None})
        write_json(out/"summary.json",summary)
        with (out/"summary.csv").open("x",encoding="utf-8",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=list(summary[0]));writer.writeheader();writer.writerows(summary)
    if not pilot and track=="quality":
        report=[]; blind=[]; mapping=[]
        for b in profiles(c):
            group=[r for r in rows if r["backend"]==b and quality[r["item_id"]]["type"]=="objective"]
            valid=[r for r in group if r["status"]=="PASS"]
            correct=sum(r.get("objective_score",0) for r in valid)
            report.append({"backend":b,"scheduled_count":len(group),"valid_count":len(valid),"correct_count":correct,
                           "intent_to_test_accuracy":correct/len(group) if group else None,
                           "valid_only_accuracy":correct/len(valid) if valid else None})
        for r in rows:
            item=quality[r["item_id"]]
            if item["type"]=="subjective" and r["status"]=="PASS":
                ident=uuid.uuid4().hex
                blind.append({"response_id":ident,"item_id":item["id"],"prompt":item["prompt"],"criteria":item["criteria"],"response":r["response"]})
                mapping.append({"response_id":ident,"run_id":r["run_id"]})
        import random
        random.Random(42).shuffle(blind)
        write_json(out/"objective-summary.json",report)
        write_json(out/"blind-review.json",blind)
        write_json(out/"blind-review-private-map.json",mapping)
    return rows


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=["dry-run","inspect","prepare","pilot","run"])
    parser.add_argument("--config",default=BASE);parser.add_argument("--track",choices=["performance","quality"],default="performance")
    parser.add_argument("--prompt-manifest");parser.add_argument("--reference-prompts",help="FP16 frozen manifest for P2 performance comparisons");parser.add_argument("--authorize-formal",action="store_true")
    parser.add_argument("--pilot-evidence",help="prior successful pilot trials.jsonl")
    args=parser.parse_args()
    if Path.cwd().resolve()!=ROOT: parser.error("run from authorized repository root")
    c,chash=read_config(args.config)
    if args.mode=="dry-run":
        plan=list(schedule(c,args.track))
        print(json.dumps({"track":args.track,"planned":len(plan),"warmups":sum(x[3] for x in plan),"plan":plan,
                          "launches":0,"flags":{b:flags(c,p,args.track) for b,p in profiles(c).items()}},indent=2));return
    if args.mode=="prepare":
        out=session_dir(c,"tokenizer");print(out.relative_to(ROOT),flush=True);freeze(c,chash,out,workers=2);return
    if args.mode in ("pilot","run") and args.track=="performance" and c["model"]["precision"]!="FP16":
        if not args.prompt_manifest or not args.reference_prompts: parser.error("P2 performance needs both frozen manifests")
        current=json.loads(local(args.prompt_manifest).read_text(encoding="utf-8"))
        reference=json.loads(local(args.reference_prompts).read_text(encoding="utf-8"))
        baseline=json.loads(local(BASE).read_text(encoding="utf-8"))
        def signature(data): return {x["item_id"]:(x["prompt_sha256"],x["token_ids"]) for x in data["prompts"]}
        if reference["model_sha256"]!=baseline["model"]["expected_sha256"] or signature(current)!=signature(reference):
            parser.error("P2 tokenization differs from FP16 reference")
    # Formal entry point is deliberately gated; an explicit flag alone is insufficient.
    if args.mode=="run" and (not args.authorize_formal or not args.pilot_evidence):
        parser.error("formal execution needs explicit future authorization and matching pilot evidence")
    e=inspect(c)
    if args.mode=="inspect":
        out=session_dir(c,"inspect");write_json(out/"compatibility.json",e)
        print(out.relative_to(ROOT))
        print(json.dumps({b:{"version_ok":x["version_ok"],"missing":x["missing"]} for b,x in e.items()}));return
    if args.mode=="pilot":
        if any(not x["version_ok"] or x["missing"][args.track] for x in e.values()):
            parser.error("selected pilot track incompatible with pinned CLI; do not substitute another tool")
        if args.track=="performance" and not args.prompt_manifest:
            parser.error("performance pilot requires verified prompt manifest")
        plan=[("win-cpu","O01",1,False),("win-gpu","O01",1,False)] if args.track=="quality" else [(*cell.split("/"),1,False) for cell in c["performance"]["external_warmup_order"]]
        out=session_dir(c,"pilot-"+args.track)
        print(out.relative_to(ROOT),flush=True)
        run_trials(c,chash,e,args.track,plan,out,args.prompt_manifest,pilot=True)
        return
    if any(not x["version_ok"] or x["missing"][args.track] for x in e.values()):
        parser.error("selected track incompatible with pinned CLI; no substitution")
    # Require session evidence from both backends, exact same immutable config.
    proof=[json.loads(line) for line in local(args.pilot_evidence).read_text(encoding="utf-8").splitlines()]
    if any(not any(r.get("backend")==b and r.get("track")=="pilot" and r.get("source_track")==args.track and r.get("status")=="PASS" and r.get("config_hash")==chash and r.get("cleanup_verified") and r.get("runtime_hash")==e[b]["llama-cli.exe"]["sha256"] for r in proof) for b in profiles(c)):
        parser.error("matching successful pilot evidence required")
    if args.track=="performance":
        if not args.prompt_manifest: parser.error("formal performance requires frozen prompt manifest")
        for cell in c["performance"]["external_warmup_order"]:
            b,item=cell.split("/")
            if not any(r.get("backend")==b and r.get("item_id")==item and r.get("status")=="PASS" and r.get("config_hash")==chash and r.get("cleanup_verified") and r.get("actual_generated_tokens")==128 and r.get("actual_prompt_tokens")==int(item.split("-")[0][1:]) for r in proof):
                parser.error("all four fixed-length pilot cells must pass")
    out=session_dir(c,"formal-"+args.track);run_trials(c,chash,e,args.track,list(schedule(c,args.track)),out,args.prompt_manifest)


if __name__=="__main__":
    main()
