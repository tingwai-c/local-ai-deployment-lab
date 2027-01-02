"""Offline, synthetic tests for P1.2. No model subprocesses."""
import importlib
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
h=importlib.import_module("benchmark_harness")
i=importlib.import_module("benchmark_inputs")


class HarnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c,cls.sha=h.read_config(h.BASE)

    def test_schedule(self):
        rows=list(h.schedule(self.c,"performance"))
        self.assertEqual(len(rows),24)
        self.assertEqual(sum(r[3] for r in rows),4)
        self.assertEqual(len(set(rows)),24)
        self.assertEqual(len(list(h.schedule(self.c,"quality"))),48)

    def test_flags_separate(self):
        p=h.profiles(self.c)["win-cpu"]
        a=h.flags(self.c,p,"performance")
        q=h.flags(self.c,p,"quality")
        self.assertIn("--no-conversation",a)
        self.assertIn("--ignore-eos",a)
        self.assertNotIn("--ignore-eos",q)
        self.assertNotIn("--no-conversation",q)
        self.assertIn("--verbose-prompt",a)
        self.assertIn("--no-escape",a)
        self.assertEqual(h.executable(self.c,p,"performance").name,"llama-completion.exe")
        self.assertEqual(h.executable(self.c,p,"quality").name,"llama-cli.exe")
        self.assertIn("--no-kv-offload",a)
        self.assertEqual(a[a.index("--batch-size")+1],"128")
        self.assertEqual(a[a.index("--ubatch-size")+1],"128")
        self.assertEqual(a[a.index("--n-predict")+1],"128")
        g=h.flags(self.c,h.profiles(self.c)["win-gpu"],"performance")
        self.assertEqual(g[g.index("--gpu-layers")+1],"all")

    def test_native_counters_are_separate(self):
        log=("0.00.100.000 I srv    load_model: loading model local\n"
             "0.02.100.000 I srv  server_run_i: model loaded\n"
             "load_tensors: offloaded 29/29 layers to GPU\n"
             "task.n_tokens = 128\n"
             "prompt eval time = 100.00 ms / 128 tokens (0.78 ms per token, 1280.00 tokens per second)\n"
             "eval time = 200.00 ms / 127 tokens (1.57 ms per token, 635.00 tokens per second)\n")
        parsed=h.parse_native(log,"")
        self.assertEqual(parsed["prompt_tps"],1280)
        self.assertEqual(parsed["generation_tps"],635)
        self.assertEqual(parsed["offloaded_layers"],[29,29])
        self.assertEqual(parsed["actual_prompt_tokens"],128)
        self.assertEqual(parsed["generation_eval_count"],127)
        self.assertIsNone(parsed["actual_generated_tokens"])
        self.assertEqual(parsed["load_initialize_ms"],2000)

    def test_extract_response(self):
        prompt="What is 17 + 28?"
        text="banner\n> "+prompt+"\n45\n\n[ Prompt: 90.0 t/s | Generation: 10.0 t/s ]\n\nExiting...\n"
        self.assertEqual(h.parse_native("",text,prompt)["response"],"45")
        self.assertIsNone(h.parse_native("",text,"other")["response"])

    def test_disabled_flash(self):
        log="llama_context: flash_attn = disabled\nllama_context: n_ctx = 1024\n"
        result=h.effective_controls(log,self.c,h.profiles(self.c)["win-cpu"])
        self.assertEqual(result["flash"],"PASS")
        self.assertEqual(result["context"],"PASS")

    def test_missing_measurement(self):
        parsed=h.parse_native("unrecognized", "")
        self.assertIsNone(parsed["actual_prompt_tokens"])
        self.assertIsNone(parsed["generation_tps"])
        self.assertIsNone(parsed["offloaded_layers"])

    def test_completion_countdown_not_eval_count(self):
        ids=[10,20]; log=("0.00.001.001 D n_ctx: 1024, add_bos: 0\n"
            "0.00.002.001 I llama_completion: number of tokens in prompt = 2\n"
            "0.00.002.002 I 10 -> 'a'\n0.00.002.003 I 20 -> 'b'\n"
            "0.00.003.001 I generate: n_ctx = 1024, n_batch = 128, n_predict = 3\n"
            "0.00.005.001 D n_past = 2\n0.00.005.002 D n_remain: 2\n"
            "x0.00.006.001 D n_past = 3\n0.00.006.002 D n_remain: 1\n"
            "y0.00.007.001 D n_past = 4\n0.00.007.002 D n_remain: 0\n"
            "0.00.007.003 I common_perf_print: samplers time = 1.00 ms / 5 tokens\n"
            "prompt eval time = 2.00 ms / 2 tokens (1 ms per token, 1000.00 tokens per second)\n"
            "eval time = 2.00 ms / 2 runs (1 ms per token, 1000.00 tokens per second)\n"
            "print_info: EOG token = 123 '<end>'\ncommon_init_: added <end> logit bias = -inf\n")
        parsed=h.parse_completion(log,"xyz",ids,3)
        self.assertEqual(parsed["actual_prompt_tokens"],2)
        self.assertEqual(parsed["actual_generated_tokens"],3)
        self.assertEqual(parsed["generation_eval_count"],2)
        self.assertTrue(all(v=="PASS" for v in parsed["completion_checks"].values()))
        early=h.parse_completion(log.replace("D n_remain: 0","D n_remain: 1"),"xy",ids,3)
        self.assertIsNone(early["actual_generated_tokens"])
        self.assertEqual(early["completion_checks"]["generated_count"],"FAIL")
        wrong=h.parse_completion(log,"xyz",[20,10],3)
        self.assertIsNone(wrong["actual_prompt_tokens"])
        self.assertEqual(wrong["completion_checks"]["prompt_ids"],"FAIL")
        bias=h.parse_completion(log.replace("logit bias = -inf","logit bias = 0"),"xyz",ids,3)
        self.assertEqual(bias["completion_checks"]["ignore_eos"],"NOT_VERIFIED")

    def test_frozen_input_reconstruction(self):
        import hashlib
        d=self.c["performance"]["prompt_definition"]
        self.assertEqual({s["prompt_tokens"] for s in d["frozen_inputs"]},{128,512})
        for spec in d["frozen_inputs"]:
            prompt=i.candidate(d,spec["word_count"])
            self.assertEqual(hashlib.sha256(prompt.encode()).hexdigest(),spec["prompt_sha256"])
        self.assertEqual(self.c["schema_version"],"1.1.1")
        self.assertEqual(self.c["quality"]["subjective_scoring"]["justification_required_for_scores"],[0])

    def test_candidate(self):
        d=self.c["performance"]["prompt_definition"]
        self.assertEqual(i.candidate(d,0),d["prefix"])
        self.assertEqual(i.candidate(d,2),d["prefix"]+"the river")

    def test_score(self):
        item=self.c["quality"]["items"][0]
        self.assertEqual(h.objective_score(item," 45\n"),1)
        self.assertEqual(h.objective_score(item,"45."),0)
        self.assertEqual(h.objective_score(item,None),0)

    def test_quality_pilot_plan_and_context(self):
        plan=h.quality_pilot_plan(self.c)
        self.assertEqual(len(plan),4)
        self.assertEqual({(b,i) for b,i,_,_ in plan},{(b,i) for b in ('win-cpu','win-gpu') for i in ('O01','S01')})
        self.assertTrue(all(h.quality_prompt_bound(self.c,x['prompt']) for x in self.c['quality']['items']))
        self.assertFalse(h.quality_prompt_bound(self.c,'x'*1024))

    def test_quality_native_eos_and_stream(self):
        prompt='Question?'
        stdout=f'banner\n> {prompt}\n 45 \n\n[ Prompt: 90.0 t/s | Generation: 10.0 t/s ]\n\nExiting...\n'
        chunks=[{'choices':[{'finish_reason':None,'delta':{'content':' 45 '}}]},{'choices':[{'finish_reason':'stop','delta':{}}]}]
        log=('tokenizer.chat_template\nchat template, example_format:\ncommon_sampler_init: prefill token: 1 = assistant\n'
             'task.n_tokens = 20\nprint_info: EOG token = 99 \'end\'\n'
             'slot process_toke: n_gen = 1, n_remaining = 127, next token: 45\n'
             'slot process_toke: stopped by EOS\nslot process_toke: n_gen = 2, n_remaining = 126, next token: 99\n'
             'slot release: stop processing: n_tokens = 21, truncated = 0\n'
             'prompt eval time = 20.00 ms / 20 tokens (1 ms per token, 1000.00 tokens per second)\n'
             'eval time = 2.00 ms / 2 tokens (1 ms per token, 1000.00 tokens per second)\n'
             +'\n'.join('data: '+json.dumps(c) for c in chunks))
        p=h.parse_quality(log,stdout,prompt,128,1024)
        self.assertTrue(all(x=='PASS' for x in p['quality_checks'].values()))
        self.assertEqual(p['response'],' 45 ')
        self.assertTrue(p['native_eos']); self.assertFalse(p['truncated'])
        self.assertEqual(p['actual_generated_tokens'],2)
        self.assertEqual(h.parse_quality(log,stdout.replace('45','46'),prompt,128,1024)['quality_checks']['response_extraction'],'FAIL')
        # Compare LF native stream against Windows CRLF console without
        # altering the canonical native response used for scoring.
        multiline=log.replace(json.dumps(chunks[0]),json.dumps({'choices':[{'finish_reason':None,'delta':{'content':'A\nB'}}]}))
        p=h.parse_quality(multiline,stdout.replace(' 45 ','A\r\nB'),prompt,128,1024)
        self.assertEqual(p['quality_checks']['response_extraction'],'PASS')
        self.assertEqual(p['response'],'A\nB')
        caplog=log.replace('n_remaining = 127','n_remaining = 1').replace('n_remaining = 126','n_remaining = 0')
        self.assertTrue(h.parse_quality(caplog,stdout,prompt,2,1024)['truncated'])

    def test_external_path_denied(self):
        with self.assertRaises(ValueError):
            i.local("../outside.txt")

if __name__=="__main__":
    unittest.main(verbosity=2)

