import ast
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from colab_bridge import ColabLLMBridge


class DeepSeekColabTest(unittest.TestCase):
    def test_deepseek_catalog_and_bridge(self):
        notebook = json.loads((ROOT / "Meirchat_Colab_LLM.ipynb").read_text(encoding="utf-8"))
        code_cells = ["".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code"]
        self.assertGreaterEqual(len(code_cells), 2)

        c1, c2 = code_cells[0], code_cells[1]
        models = None
        options = None
        selected = None
        for stmt in ast.parse(c1).body:
            if not isinstance(stmt, ast.Assign) or not isinstance(stmt.targets[0], ast.Name):
                continue
            if stmt.targets[0].id == "MODELS":
                models = ast.literal_eval(stmt.value)
            elif stmt.targets[0].id == "MODEL_SECIMI":
                selected = ast.literal_eval(stmt.value)
                options = json.loads(c1.splitlines()[stmt.lineno - 1].split("#@param ")[1])

        self.assertIsInstance(models, dict)
        self.assertEqual(len(models), 33)
        self.assertIn(selected, options)
        self.assertIn("DeepSeek V4 Pro", selected)
        self.assertCountEqual(options, models)

        labels = [k for k in options if "DeepSeek V4 Pro" in k]
        self.assertEqual(len(labels), 1)
        repo, fname, rev, length, digest, ctx_limit, arch = models[labels[0]]
        self.assertEqual(repo, "mradermacher/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic-GGUF")
        self.assertEqual(fname, "DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic.Q4_K_M.gguf")
        self.assertEqual(rev, "29319295d35ed1c3f995f92979cccbda79ac6253")
        self.assertEqual(length, 5780092768)
        self.assertEqual(digest, "b4363b5710a29a03cab49bc10df92ca688f891eba1a63cae912e4d96f3fd7a65")
        self.assertGreaterEqual(ctx_limit, 32768)
        self.assertEqual(arch, "qwen35")

        # Execute cell 1 helpers and cell 2 self_test() offline
        ns = {}
        exec(compile(c1, "cell1", "exec"), ns)
        c2_tree = ast.parse(c2)
        st_mod = ast.Module(
            body=[n for n in c2_tree.body if isinstance(n, ast.FunctionDef) and n.name == "self_test"],
            type_ignores=[],
        )
        exec(compile(st_mod, "cell2", "exec"), ns)
        ns["self_test"]()

        # Verify MEIRCHAT_URL origin guard accepts HTTPS origins and rejects HTTP or paths
        self.assertEqual(
            ns["meirchat_origin"]("https://meirchat-production.up.railway.app/"),
            "https://meirchat-production.up.railway.app",
        )
        for bad in ("http://insecure.example", "https://example.com/tr", "https://u:p@example.com"):
            with self.assertRaises(ValueError):
                ns["meirchat_origin"](bad)

        # Verify every model in catalog maps cleanly to ColabLLMBridge family detection
        bridge = ColabLLMBridge(dict, lambda: None)
        fam_prefix = {"gemma4": "gemma-4", "qwen35": "qwen3.5", "qwen35moe": "qwen3.5"}
        for label, entry in models.items():
            _, m_file, m_rev, m_len, m_sha, m_ctx, m_arch = entry
            self.assertTrue(m_file.endswith(".gguf"), label)
            self.assertGreater(m_len, 0, label)
            self.assertGreaterEqual(m_ctx, 8192, label)
            self.assertRegex(m_rev, r"^[0-9a-f]{40}$", label)
            self.assertRegex(m_sha, r"^[0-9a-f]{64}$", label)
            pref = fam_prefix.get(m_arch)
            eff = f"{pref}-{m_file}" if (pref and pref not in m_file.lower()) else m_file
            model_id = "koboldcpp/" + Path(eff).stem
            if m_arch.startswith("gemma"):
                self.assertTrue(bridge._is_gemma_family(model_id), label)
            else:
                self.assertFalse(bridge._is_gemma_family(model_id), label)
            if m_arch.startswith("qwen3"):
                self.assertEqual(bridge._detect_think_family(model_id), "qwen3", label)


if __name__ == "__main__":
    unittest.main()
