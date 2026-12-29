"""Cross-platform one-command verification runner for Meirchat (Windows `py` & Linux/Codex `python3`).

Runs:
1. Python syntax compilation (`py_compile`) across all core modules
2. JavaScript syntax check (`node --check`) if Node.js is installed
3. Strict 0-secret security scan across tracked/source files
4. All 7 automated unit, HTTP & UI test suites in `tests/`
"""
import os
import py_compile
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))

PY_FILES = [
    "generation_params.py",
    "server.py",
    "lmstudio_bridge.py",
    "meirchat_v2_engine.py",
    "phone_os.py",
    "dating.py",
    "onlyfans.py",
    "uber.py",
    "hotsecret.py",
    "nightlife_apps.py",
    "meirair.py",
    "rota.py",
    "phone_credit.py",
    "lore_links.py",
    "story_location.py",
    "colab_bridge.py",
    "cloud_sync.py",
    "chat_transfer.py",
    "studio.py",
    "world.py",
    "aihorde_bridge.py",
    "groq_bridge.py",
    "openrouter_bridge.py",
    "nvidia_bridge.py",
    "oneai_bridge.py",
    "custom_openai_bridge.py",
]

JS_FILES = [
    os.path.join("meirchat", "lmstudio-ui.js"),
    os.path.join("meirchat", "meirchat-v2-phone.js"),
]

PY_TESTS = [
    "verify_psych_13axis_sync.py",
    "verify_anti_loop_and_events.py",
    "verify_phone_os.py",
    "verify_chat_transfer.py",
    "verify_studio_removed.py",
    "verify_deepseek_colab.py",
]

NODE_TESTS = [
    "verify_transfer_ui.cjs",
]

SECRET_PATTERNS = [
    re.compile(r"gsk_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-or-v1-[A-Za-z0-9]{20,}"),
    re.compile(r"nvapi-[A-Za-z0-9_\-]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"AIza[0-9A-Za-z_\-]{30,}"),
    re.compile(r"hf_[A-Za-z0-9]{20,}"),
    re.compile(r"inferway_live_[A-Za-z0-9_\-]{12,}"),
]


def run_step(label: str, cmd: list) -> None:
    print(f"\n==> {label}")
    res = subprocess.run(cmd, cwd=ROOT)
    if res.returncode != 0:
        print(f"FAIL: {label} (exit {res.returncode})")
        sys.exit(res.returncode)
    print(f"PASS: {label}")


def check_secrets() -> None:
    print("\n==> 0-secret security scan")
    hits = []
    skip_dirs = {".git", "__pycache__", "node_modules", "spicychat.ai", "uploads", "render-deploy", "_external"}
    is_personal_local_root = os.path.isdir(os.path.join(ROOT, "render-deploy"))
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in skip_dirs]
        for fn in filenames:
            if (is_personal_local_root and fn.startswith("local_data")) or fn.endswith((".zip", ".png", ".jpg", ".jpeg", ".webp", ".mp4", ".gguf")):
                continue
            if not (fn.endswith((".py", ".js", ".cjs", ".css", ".html", ".md", ".txt", ".yml", ".yaml", ".toml", ".json", ".ipynb")) or fn.startswith("Dockerfile")):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, ROOT)
            try:
                txt = open(full, "r", encoding="utf-8", errors="ignore").read()
            except Exception:
                continue
            for pat in SECRET_PATTERNS:
                if pat.search(txt):
                    hits.append(rel)
                    break
    if hits:
        print("FAIL: Potential secret detected in:", ", ".join(hits))
        sys.exit(1)
    print("PASS: 0-secret security scan (clean)")


def main() -> None:
    print("==> Python syntax check (py_compile)")
    for rel in PY_FILES:
        p = os.path.join(ROOT, rel)
        if os.path.isfile(p):
            py_compile.compile(p, doraise=True)
    print(f"PASS: py_compile ({len(PY_FILES)} modules)")

    node_bin = shutil.which("node")
    if node_bin:
        for rel in JS_FILES:
            p = os.path.join(ROOT, rel)
            if os.path.isfile(p):
                run_step(f"node --check {rel}", [node_bin, "--check", p])
    else:
        print("WARN: Node.js not found; skipping JS syntax & .cjs UI checks.")

    check_secrets()

    tests_dir = os.path.join(ROOT, "tests")
    for t in PY_TESTS:
        tp = os.path.join(tests_dir, t)
        if os.path.isfile(tp):
            run_step(f"pytest/unittest {t}", [sys.executable, tp])

    if node_bin:
        for t in NODE_TESTS:
            tp = os.path.join(tests_dir, t)
            if os.path.isfile(tp):
                run_step(f"node test {t}", [node_bin, tp])

    print("\nALL MEIRCHAT VERIFICATION CHECKS PASSED!")


if __name__ == "__main__":
    main()
