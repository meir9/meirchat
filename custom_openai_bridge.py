"""Direct Local & Custom OpenAI-Compatible Bridge (LM Studio, Ollama, llama.cpp, vLLM, Custom API).

Allows running 100% local private models on the user's PC (RTX GPU / RAM) or any custom
OpenAI-compatible server without external cloud dependencies.
"""
from generation_params import sampling_report
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request


LOCAL_PRESETS = {
    "lmstudio": {
        "label": "LM Studio (Yerel)",
        "base_url": "http://127.0.0.1:1234/v1",
        "api_key": "lm-studio",
    },
    "ollama": {
        "label": "Ollama (Yerel)",
        "base_url": "http://127.0.0.1:11434/v1",
        "api_key": "ollama",
    },
    "llamacpp": {
        "label": "llama.cpp / KoboldCpp (Yerel)",
        "base_url": "http://127.0.0.1:8080/v1",
        "api_key": "",
    },
    "custom": {
        "label": "Özel OpenAI API",
        "base_url": "",
        "api_key": "",
    },
}

DEFAULT_CUSTOM_LOCAL_SETTINGS = {
    "preset": "lmstudio",
    "base_url": "http://127.0.0.1:1234/v1",
    "api_key": "lm-studio",
    "selected_model": "",
    "max_context_length": 16384,
    "max_tokens": 650,
    "timeout_seconds": 180,
    "local_privacy_mode": False,
}


def _normalize_openai_v1_url(raw: str) -> str:
    s = str(raw or "").strip().rstrip("/")
    if not s:
        return ""
    if not re.match(r"^https?://", s, re.I):
        s = "http://" + s
    s = re.sub(r"/(chat/completions|completions|models)$", "", s, flags=re.I).rstrip("/")
    if not s.lower().endswith("/v1"):
        s = s + "/v1"
    return s


class CustomOpenAIBridge:
    """Connects Meirchat directly to LM Studio, Ollama, llama.cpp, vLLM, or any OpenAI-compatible API."""

    def __init__(self, get_store_fn, save_store_fn, log_fn=None):
        self._get_store = get_store_fn
        self._save_store = save_store_fn
        self._external_log = log_fn
        self._lock = threading.RLock()
        self._models_cache = []
        self._models_cache_ts = 0.0
        self._connected = False
        self._last_error = ""
        self._last_used_model = ""

    def _log(self, msg: str, level: str = "info"):
        if self._external_log:
            try:
                self._external_log(f"[YerelAPI] {msg}", level)
                return
            except Exception:
                pass
        print(f"[YerelAPI:{level.upper()}] {msg}", flush=True)

    def get_settings(self) -> dict:
        store = self._get_store()
        saved = store.get("custom_local_settings")
        out = dict(DEFAULT_CUSTOM_LOCAL_SETTINGS)
        if isinstance(saved, dict):
            out.update({k: v for k, v in saved.items() if v is not None})
        env_url = str(os.environ.get("MEIRCHAT_LOCAL_API_URL") or "").strip()
        env_key = str(os.environ.get("MEIRCHAT_LOCAL_API_KEY") or "").strip()
        if not str(out.get("base_url") or "").strip() and env_url:
            out["base_url"] = env_url
        if not str(out.get("api_key") or "").strip() and env_key:
            out["api_key"] = env_key
        out["base_url"] = _normalize_openai_v1_url(out.get("base_url") or "")
        out["selected_model"] = str(out.get("selected_model") or "").strip()
        out["preset"] = str(out.get("preset") or "lmstudio").strip().lower()
        out["local_privacy_mode"] = bool(out.get("local_privacy_mode", False))
        return out

    def update_settings(self, patch: dict) -> dict:
        store = self._get_store()
        cur = self.get_settings()
        old_url = cur.get("base_url")
        if isinstance(patch, dict):
            if patch.get("preset") in LOCAL_PRESETS and not patch.get("base_url"):
                pr = LOCAL_PRESETS[patch["preset"]]
                if pr["base_url"]:
                    cur["base_url"] = pr["base_url"]
                if "api_key" not in patch:
                    cur["api_key"] = pr["api_key"]
            for k, v in patch.items():
                if k in DEFAULT_CUSTOM_LOCAL_SETTINGS and v is not None:
                    cur[k] = v
        cur["base_url"] = _normalize_openai_v1_url(cur.get("base_url") or "")
        cur["api_key"] = str(cur.get("api_key") or "").strip()
        cur["selected_model"] = str(cur.get("selected_model") or "").strip()
        cur["local_privacy_mode"] = bool(cur.get("local_privacy_mode", False))
        try:
            cur["max_context_length"] = max(2048, min(262144, int(cur.get("max_context_length") or 16384)))
        except Exception:
            cur["max_context_length"] = 16384
        try:
            cur["max_tokens"] = max(32, min(8192, int(cur.get("max_tokens") or 650)))
        except Exception:
            cur["max_tokens"] = 650
        try:
            cur["timeout_seconds"] = max(15, min(600, int(cur.get("timeout_seconds") or 180)))
        except Exception:
            cur["timeout_seconds"] = 180
        store["custom_local_settings"] = cur
        self._save_store()
        if cur["base_url"] != old_url:
            self._models_cache_ts = 0.0
        self._log(f"Ayarlar kaydedildi ({cur['preset']} | {cur['base_url'] or 'bos'}).")
        return cur

    def _headers(self, api_key: str = None) -> dict:
        key = api_key if api_key is not None else self.get_settings().get("api_key", "")
        h = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "Meirchat-LocalAPI/2.0",
        }
        if key:
            h["Authorization"] = f"Bearer {key}"
        return h

    def _http_json(self, path: str, method: str = "GET", payload: dict = None, timeout: float = 20.0):
        st = self.get_settings()
        base = st.get("base_url") or ""
        if not base:
            return False, {"error": {"message": "Yerel/Özel API adresi girilmemiş."}}, 0
        url = base + path
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(url, data=data, headers=self._headers(st.get("api_key")), method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                return True, (json.loads(raw) if raw.strip() else {}), resp.status
        except urllib.error.HTTPError as e:
            try:
                err_raw = e.read().decode("utf-8", errors="replace")
                err_obj = json.loads(err_raw) if err_raw.strip().startswith("{") else {"error": {"message": err_raw}}
            except Exception:
                err_obj = {"error": {"message": str(e)}}
            return False, err_obj, e.code
        except Exception as exc:
            return False, {"error": {"message": str(exc)}}, 0

    @staticmethod
    def _extract_error(data, code: int) -> str:
        if isinstance(data, dict):
            err = data.get("error")
            msg = (err.get("message") if isinstance(err, dict) else str(err)) if err else (data.get("detail") or data.get("message") or str(data))
        else:
            msg = str(data)
        return f"HTTP {code}: {msg}" if code else str(msg)

    @staticmethod
    def _strip_thinking(text: str, hide_thinking: bool = True) -> str:
        if not text:
            return ""
        s = str(text)
        if hide_thinking:
            s = re.sub(r"<think>.*?</think>", "", s, flags=re.S | re.I)
            s = re.sub(r"<thought>.*?</thought>", "", s, flags=re.S | re.I)
            if "</think>" in s.lower():
                s = re.split(r"</think>", s, maxsplit=1, flags=re.I)[-1]
            elif "<think>" in s.lower():
                before = re.split(r"<think>", s, maxsplit=1, flags=re.I)[0].strip()
                if len(before) >= 20:
                    s = before
        return s.strip()

    @staticmethod
    def is_vision_model(model_id: str = "") -> bool:
        ml = str(model_id or "").lower()
        return any(k in ml for k in ("vision", "-vl", "vl-", "llava", "pixtral", "gemma-3", "gemma-4", "qwen2.5-vl", "qwen3-vl", "minicpm-v"))

    @staticmethod
    def _clean_messages(messages: list, allow_vision: bool = False) -> list:
        raw = []
        for m in (messages or []):
            if not isinstance(m, dict):
                continue
            role = m.get("role") or "user"
            content = m.get("content")
            if isinstance(content, list):
                if allow_vision:
                    raw.append({"role": role, "content": content})
                else:
                    txt = "\n".join(str(p.get("text") or "") for p in content if isinstance(p, dict) and p.get("type") == "text").strip()
                    if role == "assistant" and txt == "<think>\n</think>":
                        continue
                    raw.append({"role": role, "content": txt})
            else:
                txt = str(content or "")
                if role == "assistant" and txt.strip() in ("<think></think>", "<think>\n</think>"):
                    continue
                raw.append({"role": role, "content": txt})
        out = []
        for m in raw:
            if out and out[-1]["role"] == m["role"] and isinstance(out[-1]["content"], str) and isinstance(m["content"], str):
                out[-1]["content"] = (out[-1]["content"] + "\n\n" + m["content"]).strip()
            else:
                out.append(m)
        if not out or out[-1]["role"] != "user":
            out.append({"role": "user", "content": "Devam et."})
        return out

    def fetch_models(self, force: bool = False) -> list:
        now = time.time()
        with self._lock:
            if not force and self._models_cache and (now - self._models_cache_ts) < 30.0:
                return list(self._models_cache)
        st = self.get_settings()
        if not st.get("base_url"):
            with self._lock:
                self._connected = False
                self._last_error = "Sunucu URL adresi girilmemiş."
            return []
        ok, data, code = self._http_json("/models", method="GET", timeout=8.0)
        if not ok or not isinstance(data, dict):
            err = self._extract_error(data, code)
            with self._lock:
                self._connected = False
                self._last_error = err
            return list(self._models_cache)
        raw_list = data.get("data") if isinstance(data.get("data"), list) else (data.get("models") if isinstance(data.get("models"), list) else [])
        models = []
        for item in raw_list:
            mid = str((item.get("id") if isinstance(item, dict) else item) or "").strip()
            if not mid:
                continue
            ctx_val = int((item.get("context_length") if isinstance(item, dict) else 0) or st.get("max_context_length") or 16384)
            models.append({
                "id": mid,
                "name": mid,
                "provider": "custom_local",
                "category": "llm",
                "is_chat": True,
                "vision": self.is_vision_model(mid),
                "context_length": ctx_val,
                "context_window": ctx_val,
            })
        with self._lock:
            self._models_cache = models
            self._models_cache_ts = now
            self._connected = True
            self._last_error = ""
        if models and not st.get("selected_model"):
            self.update_settings({"selected_model": models[0]["id"]})
        return list(models)

    def get_status(self, force_refresh: bool = False, cached_only: bool = False) -> dict:
        st = self.get_settings()
        if cached_only and not force_refresh:
            with self._lock:
                models = list(self._models_cache)
                conn = self._connected
                err = self._last_error
                last_m = self._last_used_model
        else:
            models = self.fetch_models(force=force_refresh) if st.get("base_url") else []
            with self._lock:
                conn = self._connected
                err = self._last_error
                last_m = self._last_used_model
        return {
            "ok": conn,
            "connected": conn,
            "provider": "custom_local",
            "preset": st.get("preset", "lmstudio"),
            "base_url": st.get("base_url", ""),
            "selected_model": st.get("selected_model") or (models[0]["id"] if models else ""),
            "last_used_model": last_m,
            "models": models,
            "presets": LOCAL_PRESETS,
            "local_privacy_mode": st.get("local_privacy_mode", False),
            "settings": {k: v for k, v in st.items() if k != "api_key"},
            "has_api_key": bool(st.get("api_key")),
            "error": err,
            "last_error": err,
        }

    def describe_image(self, data_url: str, prompt: str, max_tokens: int = 360) -> tuple:
        st = self.get_settings()
        mid = st.get("selected_model") or (self._models_cache[0]["id"] if self._models_cache else "")
        if not mid or not self.is_vision_model(mid):
            return False, ""
        msgs = [{"role": "user", "content": [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": data_url}}]}]
        res = self.complete_messages(msgs, requested_model=mid, max_tokens=max_tokens, temperature=0.25, hide_thinking=True)
        return (True, res.get("content", "")) if res.get("ok") else (False, "")

    def complete_messages(
        self,
        messages: list,
        requested_model: str = None,
        max_tokens: int = None,
        temperature: float = 0.78,
        top_p: float = 0.9,
        top_k: int = 40,
        repeat_penalty: float = None,
        stop_sequences: list = None,
        hide_thinking: bool = True,
    ) -> dict:
        st = self.get_settings()
        if not st.get("base_url"):
            return {"ok": False, "error": "Yerel/Özel API adresi girilmemiş (ör. http://127.0.0.1:1234/v1)."}
        mid = str(requested_model or "").strip()
        if mid.startswith("custom_local::"):
            mid = mid[len("custom_local::"):]
        if not mid or mid in ("default", "custom_local"):
            mid = st.get("selected_model") or ""
        if not mid:
            mods = self.fetch_models(force=True)
            mid = mods[0]["id"] if mods else "local-model"

        allow_vis = self.is_vision_model(mid)
        is_gemma = "gemma" in mid.lower()
        clean_msgs = self._clean_messages(messages, allow_vision=allow_vis)
        gen_max = max(32, min(int(max_tokens or st.get("max_tokens") or 650), 8192))
        stops = [s for s in (stop_sequences or []) if isinstance(s, str) and s][:4]
        timeout = float(st.get("timeout_seconds") or 180)

        eff_temp = float(max(0.0, min(2.0, temperature)))
        eff_top_p = float(max(0.05, min(1.0, top_p)))
        if is_gemma:
            if eff_temp > 0.82:
                eff_temp = min(0.84, round(0.82 + (eff_temp - 0.82) * 0.15, 2))
            eff_top_p = min(max(eff_top_p, 0.88), 0.92)

        payload = {
            "model": mid,
            "messages": clean_msgs,
            "max_tokens": gen_max,
            "temperature": eff_temp,
            "top_p": eff_top_p,
            "stream": False,
        }
        if stops:
            payload["stop"] = stops
        if top_k is not None:
            try:
                tk = int(top_k)
                if is_gemma:
                    tk = 64 if tk <= 0 else max(tk, 50)
                if tk > 0:
                    payload["top_k"] = tk
            except Exception:
                if is_gemma:
                    payload["top_k"] = 64
        elif is_gemma:
            payload["top_k"] = 64
        if repeat_penalty is not None:
            try:
                rp = float(repeat_penalty)
                if 1.0 < rp <= 2.0:
                    if is_gemma:
                        payload["repeat_penalty"] = round(max(1.01, min(rp, 1.04)), 2)
                    else:
                        payload["repeat_penalty"] = round(min(rp, 1.05), 2)
                        payload["frequency_penalty"] = round(min(0.20, (rp - 1.0) * 0.4), 2)
                        if rp >= 1.25:
                            payload["presence_penalty"] = round(min(0.20, (rp - 1.0) * 0.3), 2)
            except Exception:
                pass
        if hide_thinking:
            payload["chat_template_kwargs"] = {"enable_thinking": False}

        t0 = time.time()
        ok, data, code = self._http_json("/chat/completions", method="POST", payload=payload, timeout=timeout)
        if not ok and code in (400, 422):
            p2 = {
                k: v for k, v in payload.items()
                if k not in ("top_k", "repeat_penalty", "frequency_penalty", "presence_penalty", "chat_template_kwargs")
            }
            if allow_vis:
                p2["messages"] = self._clean_messages(messages, allow_vision=False)
            payload = p2
            ok, data, code = self._http_json("/chat/completions", method="POST", payload=p2, timeout=timeout)

        dt = time.time() - t0
        if not ok or not isinstance(data, dict):
            err = self._extract_error(data, code)
            self._log(f"Üretim hatası ({mid}): {err[:220]}", "error")
            return {"ok": False, "model": mid, "error": f"Yerel/Özel API hatası: {err}"}

        choices = data.get("choices") or []
        if not choices:
            return {"ok": False, "model": mid, "error": "Yerel/Özel API boş yanıt döndürdü."}
        msg_obj = choices[0].get("message") or {}
        raw_c = str(msg_obj.get("content") or "")
        cleaned = self._strip_thinking(raw_c, hide_thinking=hide_thinking)
        usage = data.get("usage") or {}
        ctok = int(usage.get("completion_tokens") or 0)
        tps = round(ctok / max(0.01, dt), 1) if ctok > 0 else 0
        used_m = str(data.get("model") or mid)
        with self._lock:
            self._connected = True
            self._last_used_model = used_m
            self._last_error = ""
        self._log(f"Yanıt üretildi: {used_m} | {ctok} tok | {dt:.2f}s" + (f" ({tps} tok/s)" if tps else ""))
        return {
            "ok": True,
            "content": cleaned,
            "sampling": sampling_report(payload),
            "model": used_m,
            "usage": usage,
            "latency_ms": int(dt * 1000),
            "tokens_per_sec": tps,
        }
