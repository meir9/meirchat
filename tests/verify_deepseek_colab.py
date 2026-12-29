import ast
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from colab_bridge import ColabLLMBridge


class DeepSeekColabTest(unittest.TestCase):
    def test_v3_colab_catalog_and_bridge(self):
        notebook = json.loads((ROOT / "Meirchat_Colab_LLM.ipynb").read_text(encoding="utf-8"))
        code_cells = ["".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code"]
        self.assertEqual(len(code_cells), 1)
        c1 = code_cells[0]
        tree = ast.parse(c1)

        models = None
        options = None
        selected = None
        for stmt in tree.body:
            if not isinstance(stmt, ast.Assign) or not isinstance(stmt.targets[0], ast.Name):
                continue
            if stmt.targets[0].id == "MODELS":
                models = ast.literal_eval(stmt.value)
            elif stmt.targets[0].id == "MODEL_SECIMI":
                selected = ast.literal_eval(stmt.value)
                options = json.loads(c1.splitlines()[stmt.lineno - 1].split("#@param ")[1])

        self.assertIsInstance(models, dict)
        self.assertEqual(len(models), 19)
        self.assertIn(selected, options)
        self.assertIn("Gemma 4 12B Heretic QAT", selected)
        self.assertCountEqual(options, models)

        # Ensure zero low-quant IQ4_XS and zero broken Plato pruned MoE models
        for label, m_entry in models.items():
            self.assertNotIn("IQ4_XS", m_entry[1].upper())
            self.assertNotIn("PLATO", label.upper())
        for needle in (
            "Gemma 4 12B Heretic QAT",
            "Gemma 4 Turkish 26B-A4B Pruned",
            "Gemma 4 E4B Ultra-Heretic",
            "Gemma 4 26B-A4B Heretic QAT MoE",
            "Gemma 4 31B Ortenzya Creative RP Heretic",
            "Gemma 4 31B ARA Heretic",
            "Gemma 4 31B Uncensored Heretic v2",
            "TheDrummer Orion 26B-A4B v1.1 MoE",
            "Qwen3.8 27B Heretic RVN Multilingual",
            "Gemma 4 12B Heretic v2 QAT-Aligned",
            "Gemma 4 12B Epigon Delphinus RP",
            "Qwen3.8 9B Distill Heretic",
        ):
            self.assertTrue(any(needle in k for k in models), f"Missing model: {needle}")
        self.assertIn("v1.127.1", c1)
        self.assertIn("2026.12.2", c1)
        self.assertIn("--nommap", c1)
        self.assertIn("iq4_xs|basalt|plato", c1)
        self.assertNotIn('["iq4_xs"', c1)
        self.assertIn('"dry_allowed_length": 5', c1)

        # Execute definitions & self_test() offline (skip final `if ARSIV == "Kapalı": ...`)
        safe_body = [n for n in tree.body if not isinstance(n, ast.If)]
        ns = {}
        exec(compile(ast.Module(body=safe_body, type_ignores=[]), "cell1", "exec"), ns)
        ns["self_test"]()

        # Verify MEIRCHAT_URL guard
        self.assertEqual(
            ns["meirchat_origin"]("https://meirchat-production.up.railway.app/"),
            "https://meirchat-production.up.railway.app",
        )
        for bad in ("http://insecure.example", "https://example.com/tr", "https://u:p@example.com"):
            with self.assertRaises(ValueError):
                ns["meirchat_origin"](bad)

        # Verify every model maps cleanly to ColabLLMBridge family detection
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
