"""P2.3 authorized-only campaign: existing pinned harness, no formal runs/retries."""
import argparse
import hashlib
import json
from pathlib import Path
import time

import benchmark_harness as h
from benchmark_inputs import ROOT, local, digest, model_file, freeze
from quantization_runner import inspect_gguf


def read(path):
    return json.loads(local(path).read_text(encoding='utf-8'))


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate_quality(c, rows, out):
    """Use same gates as formal quality entry point, without invoking it."""
    check(len(rows)==4 and all(r['status']=='PASS' and r['cleanup_verified'] and r['exit_code']==0 and all(v=='PASS' for v in r['controls'].values()) for r in rows),'quality pilot rows incomplete or invalid')
    check(all(any(r.get('native_eos') for r in rows if r['backend']==b) for b in h.profiles(c)),'normal EOS not observed on both backends')
    items={x['id']:x for x in c['quality']['items']}
    expected={r['run_id']:r for r in rows if items[r['item_id']]['type']=='subjective'}
    blind=read(out/'blind-review.json'); mapping=read(out/'blind-review-private-map.json')
    check(len(blind)==len(mapping)==len(expected)==2 and {x['run_id'] for x in mapping}==set(expected) and {x['response_id'] for x in mapping}=={x['response_id'] for x in blind},'blind export incomplete')
    for x in blind:
        r=expected[next(m['run_id'] for m in mapping if m['response_id']==x['response_id'])]; item=items[r['item_id']]
        check(set(x)=={'response_id','item_id','prompt','criteria','response','truncated'} and x['item_id']==item['id'] and x['prompt']==item['prompt'] and x['criteria']==item['criteria'] and x['response']==r['response'] and x['truncated']==r['truncated'],'blind export mismatch')
    for r in rows:
        item=items[r['item_id']]
        if item['type']=='objective': check(r['objective_score']==h.objective_score(item,r['response']),'objective scoring mismatch')
    return {'normal_eos_both_backends':True,'objective_scoring_verified':True,'blind_exports_verified':True,'subjective_scores_assigned':False}


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--authorize-p2.3',dest='authorized',action='store_true'); args=ap.parse_args()
    check(args.authorized and Path.cwd().resolve()==ROOT,'explicit P2.3 authorization and repo cwd required')
    design=read('configs/quantization-experiment.json'); b=design['baseline']; base=read(b['path']); approved=read('results/approved/quantization-models.json'); original=read(b['config_path'])
    for path,sha in [(b['path'],b['sha256']),(b['config_path'],b['config_sha256']),(b['methodology_path'],b['methodology_sha256']),(b['reference_prompt_manifest'],base['source_sha256'][b['reference_prompt_manifest']])]: check(digest(local(path))==sha,f'pinned artifact changed: {path}')
    check(approved['status']=='PASS' and approved['protocol_version']==original['schema_version']=='1.1.1' and approved['protocol_config_sha256']==b['config_sha256'] and approved['baseline_sha256']==b['sha256'],'approved artifact baseline mismatch')
    check([m['precision'] for m in approved['models']]==design['conversion']['execution_order'],'approved precision order mismatch')
    model_file(original); src_info=inspect_gguf(original['model']['path']); reference=read(b['reference_prompt_manifest'])
    check(reference['model_sha256']==original['model']['expected_sha256'],'reference model mismatch')
    specs={x['item_id']:x for x in original['performance']['prompt_definition']['frozen_inputs']}
    for x in reference['prompts']:
        spec=specs[x['item_id']]; f=local(Path(b['reference_prompt_manifest']).parent/x['text_file'])
        check(digest(f)==spec['prompt_sha256']==x['prompt_sha256'] and len(x['token_ids'])==spec['prompt_tokens'] and hashlib.sha256(json.dumps(x['token_ids'],separators=(',',':')).encode()).hexdigest()==spec['token_ids_sha256'],'reference frozen prompt mismatch')
    check({x['item_id'] for x in reference['prompts']}==set(specs),'reference workload set mismatch')
    configs={}; validated={}
    for m,v in zip(approved['models'],design['conversion']['variants']):
        precision=m['precision']; c,chash=h.read_config(v['benchmark_config_path']); model=model_file(c)
        check(c['model']['precision']==precision and c['model']['path']==m['path']==v['final_path'] and c['model']['expected_sha256']==m['sha256'] and c['model']['expected_size_bytes']==m['size_bytes'] and c['model']['quantization_provenance']==m['provenance'],'variant configuration/provenance mismatch')
        info=inspect_gguf(model); check(info['tensor_count']==m['tensor_count'] and info['elements']==m['element_count'],'accepted model structure mismatch')
        check({k:v for k,v in info['metadata'].items() if k.startswith('tokenizer.') }=={k:v for k,v in src_info['metadata'].items() if k.startswith('tokenizer.')},'tokenizer/chat template metadata differs')
        configs[precision]=(c,chash); validated[precision]={'model_sha256':m['sha256'],'config_sha256':chash,'tokenizer_chat_metadata_match':True}
    ev=h.inspect(original)
    for backend,info in ev.items():
        pinned=base['conditions']['runtime_artifact_provenance'][backend]
        check(info['dll_inventory']==pinned['dll_inventory_sha256'],f'{backend} DLL inventory changed')
        for track in ('performance','quality'):
            exe=pinned['executables'][track]
            check(info[exe['filename']]['sha256']==exe['sha256'] and info['version_ok'][track] and not info['missing'][track],f'{backend} {track} runtime mismatch')
        check(info['llama-tokenize.exe']['sha256']==reference['tokenizer_cpu_sha256' if backend=='win-cpu' else 'tokenizer_gpu_sha256'],f'{backend} tokenizer hash changed')
    campaign=h.session_dir(original,'p2.3-pilot-campaign'); print('CAMPAIGN',campaign.relative_to(ROOT),flush=True)
    h.write_json(campaign/'preflight.json',{'status':'PASS','baseline_sha256':b['sha256'],'approved_models_sha256':digest(local('results/approved/quantization-models.json')),'protocol_config_sha256':b['config_sha256'],'protocol_methodology_sha256':b['methodology_sha256'],'reference_manifest_sha256':digest(local(b['reference_prompt_manifest'])),'variants':validated,'runtime':ev,'harness_sha256':digest(local('src/benchmark_harness.py'))})
    manifest_paths={}; sessions=[]; stopped=None
    def signature(x): return {v['item_id']:(v['prompt_sha256'],v['token_ids']) for v in x['prompts']}
    # Prepare and compare all native token manifests before generation.
    try:
        for precision,(c,chash) in configs.items():
            dry={t:{'formal_plan_count':len(list(h.schedule(c,t))),'pilot_plan':h.quality_pilot_plan(c) if t=='quality' else [(*x.split('/'),1,False) for x in c['performance']['external_warmup_order']], 'launches':0,'flags':{be:h.flags(c,p,t) for be,p in h.profiles(c).items()}} for t in ('performance','quality')}
            check(len(dry['performance']['pilot_plan'])==len(dry['quality']['pilot_plan'])==4,'unexpected pilot schedule')
            h.write_json(campaign/f'{precision}-dry-run.json',dry)
            out=h.session_dir(c,f'tokenizer-p2.3-{precision}'); frozen=freeze(c,chash,out,workers=2)
            check(signature(frozen)==signature(reference),'candidate native token IDs differ from FP16')
            manifest_paths[precision]=str((out/'prompts.json').relative_to(ROOT)); print('TOKENIZER PASS',precision,flush=True)
        for precision,(c,chash) in configs.items():
            for track in ('performance','quality'):
                if stopped: break
                if sessions: time.sleep(c['session']['minimum_pause_seconds'])
                plan=h.quality_pilot_plan(c) if track=='quality' else [(*x.split('/'),1,False) for x in c['performance']['external_warmup_order']]
                out=h.session_dir(c,f'pilot-{track}-p2.3-{precision}'); print('PILOT',precision,track,out.relative_to(ROOT),flush=True)
                s={'precision':precision,'track':track,'path':str(out.relative_to(ROOT)),'status':'FAIL','planned':4}; sessions.append(s)
                rows=h.run_trials(c,chash,ev,track,plan,out,manifest_paths[precision] if track=='performance' else None,pilot=True)
                check(len(rows)==4 and all(r['status']=='PASS' for r in rows),f'{precision} {track}: incomplete/invalid pilot; no retry')
                if track=='quality': s['quality_checks']=validate_quality(c,rows,out)
                check(digest(local(c['model']['path']))==c['model']['expected_sha256'],f'{precision} model changed after pilot')
                s.update(status='PASS',trials_sha256=digest(out/'trials.jsonl')); print('SESSION PASS',precision,track,flush=True)
    except Exception as exc:
        stopped=str(exc); print('STOP',stopped,flush=True)
    finally:
        # Preserve all scheduled but unlaunched cells at campaign level.
        existing={(s['precision'],s['track']) for s in sessions}
        for precision in configs:
            for track in ('performance','quality'):
                if (precision,track) not in existing: sessions.append({'precision':precision,'track':track,'status':'ABORTED','planned':4,'reason':stopped,'path':None})
        final_hashes={name:digest(local(c['model']['path'])) for name,(c,_) in configs.items()}; final_hashes['FP16']=digest(local(original['model']['path']))
        unchanged=all(final_hashes[name]==c['model']['expected_sha256'] for name,(c,_) in configs.items()) and final_hashes['FP16']==original['model']['expected_sha256']
        h.write_json(campaign/'summary.json',{'status':'PASS' if not stopped and unchanged and all(s['status']=='PASS' for s in sessions) else 'INCOMPLETE','sessions':sessions,'prompt_manifests':manifest_paths,'failure_reason':stopped,'model_hashes_after':final_hashes,'model_hashes_unchanged':unchanged,'final_resources':h.system_snapshot(),'final_gpu':h.gpu_sample(h.child_env()),'formal_runs':0})
    return 1 if stopped or not unchanged else 0


if __name__=='__main__':
    raise SystemExit(main())
