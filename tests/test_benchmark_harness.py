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

    def test_candidate(self):
        d=self.c["performance"]["prompt_definition"]
        self.assertEqual(i.candidate(d,0),d["prefix"])
        self.assertEqual(i.candidate(d,2),d["prefix"]+"the river")

    def test_score(self):
        item=self.c["quality"]["items"][0]
        self.assertEqual(h.objective_score(item," 45\n"),1)
        self.assertEqual(h.objective_score(item,"45."),0)
        self.assertEqual(h.objective_score(item,None),0)

    def test_external_path_denied(self):
        with self.assertRaises(ValueError):
            i.local("../outside.txt")

if __name__=="__main__":
    unittest.main(verbosity=2)

