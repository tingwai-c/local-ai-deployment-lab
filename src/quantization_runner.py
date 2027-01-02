"""P2.2 local, sequential PTQ runner. No inference or dependency installation."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import struct
import subprocess
import time
import uuid

from benchmark_inputs import ROOT, local, digest, child_env
from benchmark_harness import Job, cpu_ticks, gate, gpu_sample, process_memory, system_snapshot

PLAN = 'configs/quantization-experiment.json'
BLOCKS = {0: ('F32', 1, 4), 1: ('F16', 1, 2), 2: ('Q4_0', 32, 18),
          6: ('Q5_0', 32, 22), 8: ('Q8_0', 32, 34), 12: ('Q4_K', 256, 144),
          13: ('Q5_K', 256, 176), 14: ('Q6_K', 256, 210)}
SCALARS = {0:'B', 1:'b', 2:'H', 3:'h', 4:'I', 5:'i', 6:'f', 7:'?', 10:'Q', 11:'q', 12:'d'}
MAX_HEADER = 128 * 2**20
SHAPE_RULE = 'gguf-v3-trailing-singletons-v1'


def require(value, message):
    if not value:
        raise ValueError(message)


def utc():
    return datetime.now(timezone.utc).isoformat()


def json_read(path):
    return json.loads(local(path).read_text(encoding='utf-8'))


def write_json(path, value):
    with local(path).open('x', encoding='utf-8') as f:
        json.dump(value, f, indent=2, ensure_ascii=True, allow_nan=False)
        f.write('\n')


def append_json(path, value):
    with local(path).open('a', encoding='utf-8') as f:
        f.write(json.dumps(value, ensure_ascii=True, allow_nan=False)+'\n')
        f.flush()


def rel(path):
    return local(path).relative_to(ROOT).as_posix()


def inspect_gguf(path):
    """Bounded GGUF v3 metadata and tensor directory reader; no tensor loading."""
    path = local(path)
    size = path.stat().st_size
    with path.open('rb') as f:
        def read(n):
            require(0 <= n <= MAX_HEADER and f.tell()+n <= min(size, MAX_HEADER), 'GGUF header bounds')
            b = f.read(n)
            require(len(b)==n, 'truncated GGUF header')
            return b
        def num(fmt):
            return struct.unpack('<'+fmt, read(struct.calcsize('<'+fmt)))[0]
        def string():
            n = num('Q')
            require(n <= 16*2**20, 'GGUF string limit')
            return read(n).decode('utf-8', errors='strict')
        def val(t, nested=False):
            if t in SCALARS:
                x=num(SCALARS[t]); require(not isinstance(x,float) or math.isfinite(x), 'nonfinite metadata'); return x
            if t==8:
                return string()
            if t==9 and not nested:
                subtype,n=num('I'),num('Q')
                require(n<=10_000_000 and (subtype in SCALARS or subtype==8), 'unsupported metadata array')
                if subtype in SCALARS:
                    read(n*struct.calcsize('<'+SCALARS[subtype]))
                else:
                    for _ in range(n): string()
                return {'array_type':subtype,'length':n}
            raise ValueError(f'unsupported metadata type {t}')
        require(read(4)==b'GGUF' and num('I')==3, 'not GGUF v3')
        nt,nm=num('Q'),num('Q')
        require(0<nt<=100000 and 0<nm<=100000, 'invalid header counts')
        meta={}
        for _ in range(nm):
            key=string(); require(key not in meta,'duplicate metadata key'); start=f.tell()
            typ=num('I'); value=val(typ); end=f.tell(); f.seek(start)
            sig=hashlib.sha256(read(end-start)).hexdigest()
            meta[key]={'type':typ,'value':value,'sha256':sig}
        alignment=meta.get('general.alignment',{}).get('value',32)
        require(type(alignment)==int and 0<alignment<=65536 and alignment&(alignment-1)==0,'invalid alignment')
        tensors={}; inventory=defaultdict(lambda:{'count':0,'elements':0,'payload_bytes':0})
        for _ in range(nt):
            name=string(); nd=num('I'); require(name not in tensors and 1<=nd<=4,'invalid tensor descriptor')
            dims=[num('Q') for _ in range(nd)]; t=num('I'); offset=num('Q')
            require(t in BLOCKS and all(0<d<=2**40 for d in dims),'unknown tensor type or shape')
            label,block,bytes_per=BLOCKS[t]; n=math.prod(dims)
            require(dims[0]%block==0 and offset%alignment==0,'invalid block divisibility or tensor alignment')
            length=n//block*bytes_per
            tensors[name]={'shape':dims,'type':label,'offset':offset,'elements':n,'payload_bytes':length}
            item=inventory[label]; item['count']+=1; item['elements']+=n; item['payload_bytes']+=length
        data_start=(f.tell()+alignment-1)//alignment*alignment
        require(data_start<=size,'tensor data start beyond file')
        last=0
        for t in sorted(tensors.values(),key=lambda t:t['offset']):
            require(t['offset']>=last,'overlapping tensors'); last=t['offset']+t['payload_bytes']
            require(data_start+last<=size,'tensor extent beyond EOF')
        elements=sum(x['elements'] for x in inventory.values()); payload=sum(x['payload_bytes'] for x in inventory.values())
        return {'version':3,'tensor_count':nt,'metadata_count':nm,'alignment':alignment,'data_start':data_start,
                'size_bytes':size,'metadata':meta,'tensors':tensors,'tensor_type_inventory':dict(inventory),
                'elements':elements,'tensor_payload_bytes':payload,'tensor_payload_bpw':8*payload/elements,
                'whole_file_bpw_including_overhead':8*size/elements,'file_overhead_bytes':size-payload,
                'trailing_bytes':size-data_start-last}


def padded_shape(shape):
    """GGML represents omitted trailing dimensions as 1 up to rank four."""
    require(1<=len(shape)<=4 and all(type(d)==int and d>0 for d in shape),'invalid stored tensor shape')
    return tuple(shape)+(1,)*(4-len(shape))


def validate_candidate(source, out, variant, log):
    require(source['tensor_count']==out['tensor_count']==339,'tensor count differs')
    st,ot=source['tensors'],out['tensors']
    require(st.keys()==ot.keys() and len(st)==len(ot)==339,'tensor names differ')
    different=[]
    for name, before in st.items():
        after=ot[name]
        require(padded_shape(before['shape'])==padded_shape(after['shape']),f'tensor logical shapes differ: {name}')
        require(before['elements']==after['elements']==math.prod(before['shape'])==math.prod(after['shape']),f'tensor element counts differ: {name}')
        if before['shape']!=after['shape']:
            different.append({'name':name,'source':before['shape'],'output':after['shape']})
    require(source['elements']==out['elements']==sum(t['elements'] for t in st.values()),'total tensor element counts differ')
    allowed_metadata={'general.file_type','general.quantization_version'}
    sm,om=source['metadata'],out['metadata']
    changed=sorted(k for k in sm.keys()|om.keys() if sm.get(k)!=om.get(k))
    require(set(changed)<=allowed_metadata, f'unexpected metadata differences: {changed}')
    require(om.get('general.file_type',{}).get('value')==variant['type_code'],'GGUF file type mismatch')
    require(type(om.get('general.quantization_version',{}).get('value'))==int,'missing quantization version')
    types=out['tensor_type_inventory']; base=variant['base_tensor_type']
    allowed={'F32','F16','Q8_0'} if base=='Q8_0' else {'F32','F16','Q8_0','Q6_K',base,'Q5_0' if base=='Q5_K' else 'Q4_0'}
    require(set(types)<=allowed and base in types and types[base]['elements']>out['elements']/2,'unexpected quantized tensor mix')
    require('quantiz' in log.lower() and base.lower() in log.lower(),'native quantization diagnostics missing')
    require(out['trailing_bytes']<out['alignment'],'unexpected trailing file data')
    return {'status':'PASS','metadata_changes':changed,'unchanged_metadata_keys':sorted(set(sm)-set(changed)),
            'shape_validation_rule':SHAPE_RULE,'source_and_output_names_shapes_match':True,
            'exact_stored_shapes_match':not different,'equivalent_trailing_singleton_differences':different,
            'element_counts_match':True,'recipe_inventory_consistent':True,'native_diagnostics_present':True}


def capture(argv, folder, env, config, timeout, reserve):
    """Job-contained process; original streams and sampled resource evidence."""
    proc=None; job=Job(); start=time.monotonic(); started=utc(); prior=cpu_ticks(); samples=[]; reason=None; cleanup=False
    with (folder/'stdout.log').open('xb') as out, (folder/'stderr.log').open('xb') as err:
        try:
            proc=subprocess.Popen(argv,cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW)
            try: job.assign(proc)
            except OSError:
                proc.kill(); proc.wait(timeout=10); raise
            while proc.poll() is None:
                snap=system_snapshot(); ticks=cpu_ticks(); cpu=None
                if prior and ticks and (total:=ticks[1]-prior[1]+ticks[2]-prior[2])>0:
                    cpu=100*(1-(ticks[0]-prior[0])/total)
                prior=ticks
                sample={'elapsed_seconds':time.monotonic()-start,'utc':utc(),'system':snap,'system_cpu_percent':cpu,
                        'process_memory':process_memory(proc),'gpu_device':gpu_sample(env)}
                samples.append(sample); append_json(folder/'telemetry.jsonl',sample)
                # Keep 1 GiB additional overhead guard ahead of 5 GiB minimum reserve.
                if snap['disk_free_gib']*2**30 < reserve: reason='disk guard breached'
                elif snap['ram_available_gib'] is None or snap['ram_available_gib'] < config['session']['preflight']['minimum_available_ram_gib']: reason='available RAM below 8 GiB guard'
                elif snap['ac']!=1: reason='AC power no longer verified'
                elif time.monotonic()-start>=timeout: reason='timeout'
                if reason:
                    job.kill(); break
                time.sleep(.25)
            proc.wait(timeout=10)
        finally:
            if proc and proc.poll() is None:
                job.kill(); proc.wait(timeout=10)
            if job.active(): job.kill()
            deadline=time.monotonic()+10
            while job.active() and time.monotonic()<deadline: time.sleep(.05)
            cleanup=job.active()==0
            job.close()
    return {'started_at_utc':started,'finished_at_utc':utc(),'wall_seconds':time.monotonic()-start,
            'exit_code':proc.returncode,'timeout':reason=='timeout','cleanup_verified':cleanup,'failure_reason':reason,
            'resource_observations':{'samples':len(samples),'min_available_ram_gib':min((s['system']['ram_available_gib'] for s in samples if s['system']['ram_available_gib'] is not None),default=None),
                'min_disk_free_gib':min((s['system']['disk_free_gib'] for s in samples),default=None),
                'peak_process_working_mib':max((s['process_memory']['working_mib'] for s in samples if 'working_mib' in s['process_memory']),default=None),
                'peak_process_private_mib':max((s['process_memory']['private_mib'] for s in samples if 'private_mib' in s['process_memory']),default=None),
                'peak_system_cpu_percent':max((s['system_cpu_percent'] for s in samples if s['system_cpu_percent'] is not None),default=None),
                'peak_gpu_device_utilization_percent':max((s['gpu_device']['utilization'] for s in samples if s['gpu_device'] and s['gpu_device']['utilization'] is not None),default=None),
                'peak_gpu_device_vram_mib':max((s['gpu_device']['used'] for s in samples if s['gpu_device'] and s['gpu_device']['used'] is not None),default=None)}}


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--authorize-p2.2',dest='authorized',action='store_true'); ap.add_argument('--resume-session'); args=ap.parse_args()
    require(args.authorized and Path.cwd().resolve()==ROOT,'explicit P2.2 authorization and repository cwd required')
    p=json_read(PLAN); b=p['baseline']; c=json_read(b['config_path']); baseline=json_read(b['path']); conversion=p['conversion']; source=p['source_model']; runtime=p['runtime']
    for path,key in ((b['path'],'sha256'),(b['config_path'],'config_sha256'),(b['methodology_path'],'methodology_sha256')):
        require(digest(local(path))==b[key],f'pinned input hash changed: {path}')
    require(c['schema_version']=='1.1.1' and source['sha256']==baseline['model']['sha256']==c['model']['expected_sha256'],'baseline identity mismatch')
    require(conversion['execution_order']==['Q8_0','Q5_K_M','Q4_K_M'] and conversion['threads']==4 and conversion['additional_flags']==[],'conversion settings changed')
    src=local(source['path']); exe=local(runtime['conversion_executable']); env=child_env()
    def source_hash():
        require(src.stat().st_size==source['size_bytes'],'FP16 size changed'); result=digest(src); require(result==source['sha256'],'FP16 hash changed'); return result
    source_hash(); source_info=inspect_gguf(src); require(source_info['tensor_count']==339 and source_info['metadata_count']==26,'source header changed')
    exe_hash=digest(exe); require(exe_hash==runtime['help_inspections'][0]['sha256'],'quantizer changed')
    dlls={d.name:digest(local(d)) for d in exe.parent.glob('*.dll')}; require(dlls==baseline['conditions']['runtime_artifact_provenance']['win-cpu']['dll_inventory_sha256'],'CPU DLL inventory differs from baseline')
    version=subprocess.run([str(local(exe.parent/'llama-cli.exe')),'--version'],cwd=ROOT,env=env,capture_output=True,timeout=20,stdin=subprocess.DEVNULL)
    ver=(version.stdout+version.stderr).decode('utf-8',errors='replace'); require(version.returncode==0 and 'build 13368' in ver and runtime['commit'][:9] in ver,'runtime version mismatch')
    help_result=subprocess.run([str(exe),'--help'],cwd=ROOT,env=env,capture_output=True,timeout=20,stdin=subprocess.DEVNULL)
    helptext=(help_result.stdout+help_result.stderr).decode('utf-8',errors='replace')
    require(all(re.search(r'\b'+str(v['type_code'])+r'\s+or\s+'+v['precision']+r'\s*:',helptext) for v in conversion['variants']),'quantizer type help mismatch')
    old=None; old_hashes={}; old_folder=None; old_raw=None; diagnostic=None
    if args.resume_session:
        require(re.fullmatch(r'\d{8}T\d{6}Z-p2-quantization-[0-9a-f]{8}',args.resume_session),'invalid prior session id')
        old_raw=local(conversion['raw_root_template'].format(session_id=args.resume_session))
        old_manifest=json_read(old_raw/'manifest.json'); old_summary=json_read(old_raw/'summary.json')
        previous=[json.loads(line) for line in (old_raw/'attempts.jsonl').read_text(encoding='utf-8').splitlines()]
        require(previous==old_summary['attempts'] and old_summary['status']=='INCOMPLETE' and [r['status'] for r in previous]==['FAIL','BLOCKED','BLOCKED'],'prior ledger is not the required incomplete session')
        require([r['precision'] for r in previous]==conversion['execution_order'] and all(r['session_id']==args.resume_session for r in previous),'prior attempt order or identity mismatch')
        old=previous[0]
        require(old['failure_reason']=='tensor names/shapes differ' and old['exit_code']==0 and old['cleanup_verified'] and not old['timeout'],'prior failure was not exclusively shape validation after successful conversion')
        require(all(r['exit_code'] is None and not local(r['stage_path']).exists() for r in previous[1:]),'later conversion already attempted')
        require(old_manifest['plan_sha256']==digest(local(PLAN)) and old_manifest['config_sha256']==b['config_sha256'] and old_manifest['baseline_sha256']==b['sha256'],'prior protocol identity mismatch')
        require(old['source_sha256_before']==old['source_sha256_after']==old_summary['source_final_sha256']==source['sha256'],'prior source mismatch')
        require(old['quantizer_sha256']==exe_hash and old['dll_inventory_sha256']==dlls and old['runtime_version']==ver,'prior runtime mismatch')
        expected_stage=conversion['variants'][0]['staged_path_template'].format(session_id=args.resume_session)
        require(old['stage_path']==expected_stage and old['final_path']==conversion['variants'][0]['final_path'],'prior model path mismatch')
        require(old['argv_sanitized']==[conversion['argv_template'][0],source['path'],expected_stage,'Q8_0',str(conversion['threads'])],'prior command mismatch')
        old_folder=local(old_raw/old['attempt_id']); require(rel(old_folder)==old['artifact_paths'],'prior artifact path mismatch')
        diagnostic=json_read(old_folder/'post-failure-diagnostic.json')
        require(diagnostic['all_exact_shape_differences_are_trailing_unit_dimension_padding'],'prior diagnostic does not establish padding-only difference')
        for f in old_raw.rglob('*'):
            if f.is_file(): old_hashes[rel(f)]=digest(local(f))
    session=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-p2-quantization-'+uuid.uuid4().hex[:8]
    raw=local(conversion['raw_root_template'].format(session_id=session)); stage=local(conversion['stage_root_template'].format(session_id=session))
    for v in conversion['variants']:
        for path in (v['final_path'],v['staged_path_template'].format(session_id=session),v['benchmark_config_path']):
            require(not local(path).exists(),f'output collision: {path}')
            require(subprocess.run(['git','check-ignore','-q','--',path],cwd=ROOT,env=env).returncode==0,f'not ignored: {path}')
    require(subprocess.run(['git','check-ignore','-q','--',rel(raw/'manifest.json')],cwd=ROOT,env=env).returncode==0,'raw logs not ignored')
    budget=conversion['disk_budget']; require(shutil.disk_usage(ROOT).free>=budget['minimum_free_before_complete_session_bytes'],'initial disk budget unavailable')
    raw.mkdir(parents=True,exist_ok=False); stage.mkdir(parents=True,exist_ok=False)
    (raw/'help.stdout.log').write_bytes(help_result.stdout); (raw/'help.stderr.log').write_bytes(help_result.stderr); (raw/'version.stdout.log').write_bytes(version.stdout); (raw/'version.stderr.log').write_bytes(version.stderr)
    write_json(raw/'source-integrity.json',source_info)
    write_json(raw/'manifest.json',{'session_id':session,'plan_sha256':digest(local(PLAN)),'baseline_sha256':b['sha256'],'config_sha256':b['config_sha256'],'runtime_version':ver,'quantizer_sha256':exe_hash,'dll_inventory_sha256':dlls,'actual_loaded_dlls':'NOT VERIFIED','source_sha256':source['sha256'],'initial_resources':system_snapshot(),'authorization':'P2.2 only','shape_validation_rule':SHAPE_RULE,'resumed_from':args.resume_session,'prior_artifact_hashes':old_hashes,'monitoring':'sampled process memory, system CPU/RAM/disk/AC, GPU device telemetry; no process GPU/CPU power attribution'})
    print('SESSION',rel(raw),flush=True)
    records=[]; failed=False
    for i,v in enumerate(conversion['variants']):
        precision=v['precision']; aid=session+'__'+precision+'__a01'; folder=local(raw/aid); folder.mkdir(exist_ok=False)
        staged=local(v['staged_path_template'].format(session_id=session)); final=local(v['final_path'])
        argv=[conversion['argv_template'][0],source['path'],rel(staged),precision,str(conversion['threads'])]
        revalidate=bool(old and i==0)
        if revalidate:
            staged=local(old['stage_path']); argv=old['argv_sanitized']
        row={'session_id':session,'attempt_id':aid,'precision':precision,'source_path':source['path'],'source_size_bytes':source['size_bytes'],'runtime_build':runtime['build'],'runtime_commit':runtime['commit'],'runtime_version':ver,'quantizer_sha256':exe_hash,'dll_inventory_sha256':dlls,'argv_sanitized':argv,'stage_path':rel(staged),'final_path':rel(final),'status':'BLOCKED','failure_reason':None,'integrity_status':'NOT VERIFIED','output_sha256':None,'output_size_bytes':None,'cleanup_verified':None,'exit_code':None,'timeout':False,'artifact_paths':rel(folder)}
        try:
            if failed: raise RuntimeError('prior attempt failed or blocked; not launched')
            if i: time.sleep(c['session']['minimum_pause_seconds'])
            row['source_sha256_before']=source_hash()
            require((staged.is_file() if revalidate else not staged.exists()) and not final.exists(),'staging missing or output collision')
            needed=(3-i)*budget['output_allowance_each_bytes']+budget['logs_and_staging_overhead_allowance_bytes']+budget['minimum_free_reserve_bytes']
            require(shutil.disk_usage(ROOT).free>=needed,'remaining disk budget unavailable')
            ok,snapshot=gate(c,'win-cpu',env); row['preflight']=snapshot; require(ok,'120-second resource gate failed')
            require(shutil.disk_usage(ROOT).free>=needed,'disk budget changed during preflight')
            row['status']='FAIL'
            if revalidate:
                print('REVALIDATE',precision,'without requantization',flush=True)
                row.update({'operation':'revalidation_only','original_attempt_id':old['attempt_id'],
                            'original_artifact_paths':old['artifact_paths'],'revalidation_started_at_utc':utc(),
                            'conversion_process_launched':False,**{k:old[k] for k in ('started_at_utc','finished_at_utc','wall_seconds','exit_code','timeout','cleanup_verified','resource_observations')}})
                require(staged.stat().st_size==diagnostic['output_size_bytes'] and digest(staged)==diagnostic['output_sha256'],'staged Q8_0 identity differs from original diagnostic')
                logfolder=old_folder
            else:
                print('START',precision,'RAM',snapshot['ram_available_gib'],'CPU',snapshot['cpu_utilization'],flush=True)
                row.update({'operation':'conversion','conversion_process_launched':True})
                row.update(capture(argv,folder,env,c,conversion['conversion_timeout_seconds'],budget['minimum_free_reserve_bytes']+budget['logs_and_staging_overhead_allowance_bytes']))
                logfolder=folder
            row['source_sha256_after']=source_hash()
            require(row['exit_code']==0 and row['cleanup_verified'] and not row['failure_reason'],'conversion failed, timed out or cleanup unverified')
            candidate=inspect_gguf(staged)
            log=((logfolder/'stdout.log').read_bytes()+(logfolder/'stderr.log').read_bytes()).decode('utf-8',errors='replace')
            integrity=validate_candidate(source_info,candidate,v,log)
            row['output_sha256']=digest(staged); row['output_size_bytes']=candidate['size_bytes']; row['tensor_type_inventory']=candidate['tensor_type_inventory']
            row['output_size_gb']=candidate['size_bytes']/1e9; row['output_size_gib']=candidate['size_bytes']/2**30
            row['size_reduction_percent']=100*(source['size_bytes']-candidate['size_bytes'])/source['size_bytes']; row['compression_ratio']=source['size_bytes']/candidate['size_bytes']
            row['tensor_payload_bpw']=candidate['tensor_payload_bpw']; row['whole_file_bpw_including_overhead']=candidate['whole_file_bpw_including_overhead']
            write_json(folder/'integrity.json',{'validation':integrity,'output':candidate,'sha256':row['output_sha256']})
            require(not final.exists(),'final output collision'); staged.rename(final)  # Windows rename never replaces existing path
            require(digest(final)==row['output_sha256'] and final.stat().st_size==row['output_size_bytes'],'published file identity mismatch')
            row['integrity_status']='PASS'; row['status']='PASS'; row['failure_reason']=None
            if revalidate: row['revalidation_finished_at_utc']=utc()
            print('PASS',precision,row['output_size_bytes'],row['output_sha256'],flush=True)
        except Exception as e:
            row['failure_reason']=str(e) if not row['failure_reason'] else row['failure_reason']+'; '+str(e); failed=True
            print(row['status'],precision,row['failure_reason'],flush=True)
        append_json(raw/'attempts.jsonl',row); records.append(row)
    final_source=source_hash()
    require(all(digest(local(path))==sha for path,sha in old_hashes.items()),'original session evidence changed')
    write_json(raw/'summary.json',{'session_id':session,'status':'PASS' if all(r['status']=='PASS' for r in records) else 'INCOMPLETE','source_final_sha256':final_source,'final_resources':system_snapshot(),'final_gpu':gpu_sample(env),'resumed_from':args.resume_session,'original_session_evidence_unchanged':bool(old),'attempts':records})
    print('DONE',rel(raw),'PASS',sum(r['status']=='PASS' for r in records),flush=True)
    return 1 if failed else 0


if __name__=='__main__':
    raise SystemExit(main())
