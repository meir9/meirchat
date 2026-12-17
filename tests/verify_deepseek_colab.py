import ast
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from colab_bridge import ColabLLMBridge


class DeepSeekColabTest(unittest.TestCase):
    def test_deepseek_catalog_and_bridge(self):
        notebook = json.loads((ROOT / "Meirchat_Colab_LLM.ipynb").read_text(encoding="utf-8"))
        catalogs = []
        for cell in notebook["cells"]:
            if cell["cell_type"] != "code":
                continue
            code = "".join(cell["source"])
            for stmt in ast.parse(code).body:
                if not isinstance(stmt, ast.Assign) or not isinstance(stmt.targets[0], ast.Name):
                    continue
                if stmt.targets[0].id == "MODELS":
                    catalogs.append(ast.literal_eval(stmt.value))
                if stmt.targets[0].id == "MODEL_SECIMI":
                    options = json.loads(code.splitlines()[stmt.lineno - 1].split("#@param ")[1])
                    self.assertIn(ast.literal_eval(stmt.value), options)
        self.assertEqual(len(catalogs), 2)
        self.assertEqual(catalogs[0], catalogs[1])
        self.assertCountEqual(options, catalogs[0])
        labels = [k for k in options if "DeepSeek V4 Pro" in k]
        self.assertEqual(len(labels), 1)
        url, minimum = catalogs[0][labels[0]]
        self.assertLessEqual(minimum, 15)
        self.assertEqual(url, "https://huggingface.co/mradermacher/"
                         "DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic-GGUF/"
                         "resolve/29319295d35ed1c3f995f92979cccbda79ac6253/"
                         "DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic.Q4_K_M.gguf")
        model = "koboldcpp/" + Path(url).stem
        bridge = ColabLLMBridge(dict, lambda: None)
        self.assertEqual(bridge._detect_think_family(model), "qwen3")
        self.assertFalse(bridge._is_gemma_family(model))


if __name__ == "__main__":
    unittest.main()

