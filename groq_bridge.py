from generation_params import sampling_report
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

DEFAULT_GROQ_SETTINGS = {
    "api_key": "",
    "base_url": "https://api.groq.com/openai/v1",
    "selected_model": "qwen/qwen3.8-27b",
    "max_context_length": 16384,
    "max_tokens": 600,
    "timeout_seconds": 60,
}


def _classify_groq_model(model_id: str) -> tuple:
    """Return (category, is_chat) for a Groq /v1/models entry."""
    ml = (model_id or "").lower()
    if any(k in ml for k in ("whisper", "orpheus", "playai", "tts", "stt", "audio")):
        if "whisper" in ml:
            return "stt", False
        return "tts", False
    if any(k in ml for k in ("prompt-guard", "llama-guard", "safeguard", "moderation")):
        return "guard", False
    return "llm", True


class GroqBridge:
    def __init__(self, get_store_fn, save_store_fn, log_fn=None):
        self._get_store = get_store_fn
        self._save_store = save_store_fn
        self._external_log = log_fn
        self._lock = threading.RLock()
        self._models_cache = []
        self._models_cache_ts = 0.0
        self._connected = False
        self._last_used_model = ""
        self._last_error = ""
        self._logs = []

        # Ensure initial Groq settings exist in local_data.json
        store = self._get_store()
        if "groq_settings" not in store:
            store["groq_settings"] = dict(DEFAULT_GROQ_SETTINGS)
            # First time Groq is added: set Console Groq as the active provider cleanly
            store["ai_provider"] = "groq"
            self._save_store()
        elif "ai_provider" not in store:
            store["ai_provider"] = "groq"
            self._save_store()

    def _log(self, msg: str, level: str = "info"):
        ts = time.strftime("%H:%M:%S")
        entry = {"time": ts, "level": level, "message": f"[Console Groq] {msg}"}
        with self._lock:
            self._logs.append(entry)
            if len(self._logs) > 50:
                self._logs = self._logs[-50:]
            if level == "error":
                self._last_error = str(msg)
        if self._external_log:
            try:
                self._external_log(f"[Console Groq] {msg}", level)
                return
            except Exception:
                pass
        print(f"[Groq:{level.upper()}] {msg}", flush=True)

    def get_settings(self) -> dict:
        store = self._get_store()
        saved = store.get("groq_settings")
        out = dict(DEFAULT_GROQ_SETTINGS)
        if isinstance(saved, dict):
            out.update({k: v for k, v in saved.items() if v is not None})
        out["base_url"] = str(out.get("base_url") or "https://api.groq.com/openai/v1").rstrip("/")
        out["api_key"] = str(out.get("api_key") or "").strip() or str(os.environ.get("GROQ_API_KEY") or "").strip()
        out["selected_model"] = str(out.get("selected_model") or "qwen/qwen3.8-27b").strip()
        return out

    def update_settings(self, patch: dict) -> dict:
        store = self._get_store()
        cur = self.get_settings()
        old_key = cur.get("api_key")
        if isinstance(patch, dict):
            for k, v in patch.items():
                if k in DEFAULT_GROQ_SETTINGS and v is not None:
                    cur[k] = v
        cur["base_url"] = str(cur.get("base_url") or "https://api.groq.com/openai/v1").rstrip("/")
        cur["api_key"] = str(cur.get("api_key") or "").strip()
        cur["selected_model"] = str(cur.get("selected_model") or "qwen/qwen3.8-27b").strip()
        try:
            cur["max_context_length"] = max(2048, min(131072, int(cur.get("max_context_length") or 16384)))
        except Exception:
            cur["max_context_length"] = 16384
        try:
            cur["max_tokens"] = max(32, min(8192, int(cur.get("max_tokens") or 600)))
        except Exception:
            cur["max_tokens"] = 600
        try:
            cur["timeout_seconds"] = max(10, min(180, int(cur.get("timeout_seconds") or 60)))
        except Exception:
            cur["timeout_seconds"] = 60
        store["groq_settings"] = cur
        self._save_store()
        if cur["api_key"] != old_key:
            self._models_cache_ts = 0.0
        self._log(f"Ayarlar kaydedildi (Model: {cur['selected_model']}).")
        return cur

    def _headers(self, api_key: str = None) -> dict:
        key = api_key if api_key is not None else self.get_settings()["api_key"]
        return {
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "Meirchat/1.0",
        }

    def _http_json(self, path: str, method: str = "GET", payload: dict = None, timeout: float = 25.0, api_key: str = None):
        settings = self.get_settings()
        url = settings["base_url"] + path
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(url, data=data, headers=self._headers(api_key), method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                return True, json.loads(raw) if raw.strip() else {}, resp.status
        except urllib.error.HTTPError as e:
            try:
                err_raw = e.read().decode("utf-8", errors="replace")
                try:
                    err_obj = json.loads(err_raw)
                except Exception:
                    err_obj = {"error": {"message": err_raw}}
            except Exception:
                err_obj = {"error": {"message": str(e)}}
            return False, err_obj, e.code
        except Exception as e:
            return False, {"error": {"message": str(e)}}, 0

    def _extract_error(self, data, code: int) -> str:
        if isinstance(data, dict):
            err = data.get("error")
            if isinstance(err, dict):
                msg = err.get("message") or str(err)
            elif err:
                msg = str(err)
            else:
                msg = data.get("message") or str(data)
        else:
            msg = str(data)
        return f"HTTP {code}: {msg}" if code else str(msg)

    def fetch_models(self, force: bool = False) -> list:
        now = time.time()
        with self._lock:
            if not force and self._models_cache and (now - self._models_cache_ts) < 60.0:
                return list(self._models_cache)

        settings = self.get_settings()
        if not settings.get("api_key"):
            with self._lock:
                self._connected = False
                self._last_error = "Groq API anahtari girilmemis."
            return list(self._models_cache)

        ok, data, code = self._http_json("/models", method="GET", timeout=15.0)
        if not ok or not isinstance(data, dict):
            err_msg = self._extract_error(data, code)
            with self._lock:
                self._connected = False
                self._last_error = err_msg
            self._log(f"Model listesi alinamadi: {err_msg}", "error")
            return list(self._models_cache)

        raw_items = data.get("data") or []
        models = []
        for item in raw_items:
            if not isinstance(item, dict):
                continue
            mid = str(item.get("id") or "").strip()
            if not mid:
                continue
            category, is_chat = _classify_groq_model(mid)
            ctx = int(item.get("context_window") or 8192)
            max_out = int(item.get("max_completion_tokens") or min(ctx, 8192))
            models.append({
                "id": mid,
                "owned_by": str(item.get("owned_by") or "Groq"),
                "active": bool(item.get("active", True)),
                "context_window": ctx,
                "max_completion_tokens": max_out,
                "category": category,
                "is_chat": is_chat,
            })

        sel_l = (settings.get("selected_model") or "").lower()
        models.sort(
            key=lambda x: (
                0 if x["id"].lower() == sel_l else 1,
                0 if x["is_chat"] else 1,
                0 if x["category"] == "guard" else 1,
                -x["context_window"],
                x["id"].lower(),
            )
        )

        with self._lock:
            self._models_cache = models
            self._models_cache_ts = time.time()
            self._connected = True
            self._last_error = ""
        return list(models)

    def get_status(self, force_refresh: bool = False, cached_only: bool = False) -> dict:
        settings = self.get_settings()
        if cached_only and not force_refresh:
            with self._lock:
                models = list(self._models_cache)
                connected = bool(self._connected)
        else:
            models = self.fetch_models(force=force_refresh)
            with self._lock:
                connected = bool(self._connected)

        sel = settings["selected_model"]
        sel_obj = next((m for m in models if m["id"].lower() == sel.lower()), None)
        chat_count = sum(1 for m in models if m.get("is_chat"))
        with self._lock:
            logs_copy = list(self._logs[-25:])
            last_used = self._last_used_model
            last_err = self._last_error

        return {
            "connected": connected,
            "selected_model": sel,
            "selected_model_status": sel_obj,
            "last_used_model": last_used,
            "chat_models_count": chat_count,
            "total_models_count": len(models),
            "models": models,
            "settings": settings,
            "last_error": last_err,
            "logs": logs_copy,
        }

    def is_vision_model(self, model_id: str) -> bool:
        ml = str(model_id or "").strip().lower()
        if not ml:
            return False
        return any(k in ml for k in ("qwen3.8", "llama-4-scout", "llama-4-maverick", "vision", "-vl", "/vl"))

    def _clean_messages(self, messages: list, allow_vision: bool = False) -> list:
        """Prepare clean OpenAI-compatible messages for Groq without synthetic <think> assistant prefills."""
        cleaned = []
        for m in (messages or []):
            if not isinstance(m, dict):
                continue
            role = str(m.get("role") or "user").strip()
            if role not in ("system", "user", "assistant"):
                role = "user"
            content = m.get("content")
            if isinstance(content, list):
                has_img = allow_vision and role == "user" and any(
                    isinstance(p, dict) and p.get("type") == "image_url" and (p.get("image_url") or {}).get("url")
                    for p in content
                )
                if has_img:
                    parts = []
                    for p in content:
                        if not isinstance(p, dict):
                            continue
                        if p.get("type") == "text":
                            t_val = str(p.get("text") or "").strip()
                            if t_val:
                                parts.append({"type": "text", "text": t_val})
                        elif p.get("type") == "image_url":
                            u_val = str((p.get("image_url") or {}).get("url") or "").strip()
                            if u_val:
                                parts.append({"type": "image_url", "image_url": {"url": u_val}})
                    if parts:
                        if not any(p.get("type") == "text" for p in parts):
                            parts.insert(0, {"type": "text", "text": "(Görsel eklendi)"})
                        if cleaned and cleaned[-1]["role"] == "user":
                            prev_c = cleaned[-1]["content"]
                            if isinstance(prev_c, str):
                                parts[0]["text"] = (prev_c + "\n\n" + parts[0]["text"]).strip()
                                cleaned[-1]["content"] = parts
                            elif isinstance(prev_c, list):
                                cleaned[-1]["content"] = prev_c + parts
                        else:
                            cleaned.append({"role": role, "content": parts})
                    continue
                txt = "\n".join(str(p.get("text") or "") for p in content if isinstance(p, dict) and p.get("type") == "text").strip()
            else:
                txt = str(content or "")
            if role == "assistant" and txt.strip() in ("<think>\n</think>", "<think></think>"):
                continue
            if not txt.strip():
                continue
            if cleaned and cleaned[-1]["role"] == role and role != "system":
                if isinstance(cleaned[-1]["content"], list):
                    cleaned[-1]["content"].append({"type": "text", "text": txt})
                else:
                    cleaned[-1]["content"] = (cleaned[-1]["content"] + "\n\n" + txt).strip()
            else:
                cleaned.append({"role": role, "content": txt})

        # Ensure there is at least one user turn at the end
        if not cleaned or cleaned[-1]["role"] != "user":
            cleaned.append({"role": "user", "content": "Devam et."})
        return cleaned

    def describe_image(self, data_url: str, prompt: str, max_tokens: int = 340) -> tuple:
        """Analyze an uploaded chat image using Groq's native vision model (e.g. qwen/qwen3.8-27b)."""
        settings = self.get_settings()
        if not settings.get("api_key") or not data_url:
            return False, ""
        sel = str(settings.get("selected_model") or "").strip()
        candidates = []
        if self.is_vision_model(sel):
            candidates.append(sel)
        for cand in ("qwen/qwen3.8-27b", "meta-llama/llama-4-scout-17b-16e-instruct", "meta-llama/llama-4-maverick-17b-128e-instruct"):
            if cand not in candidates:
                candidates.append(cand)
        for model_id in candidates:
            payload = {
                "model": model_id,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": data_url}},
                        ],
                    }
                ],
                "max_tokens": max(120, min(int(max_tokens or 340), 700)),
                "temperature": 0.2,
                "stream": False,
            }
            if "qwen3" in model_id.lower():
                payload["reasoning_effort"] = "none"
            ok, data, code = self._http_json("/chat/completions", method="POST", payload=payload, timeout=25.0)
            if not ok and code == 400 and "reasoning_effort" in payload:
                p2 = dict(payload)
                p2.pop("reasoning_effort", None)
                ok, data, code = self._http_json("/chat/completions", method="POST", payload=p2, timeout=25.0)
            if ok and isinstance(data, dict):
                choices = data.get("choices") or []
                if choices:
                    msg_obj = choices[0].get("message") or {}
                    txt = self._strip_thinking(str(msg_obj.get("content") or ""), hide_thinking=True)
                    if txt and len(txt) >= 12:
                        self._log(f"Gorsel analiz edildi ({model_id}, {len(txt)} karakter).")
                        return True, txt
        return False, ""

    def _strip_thinking(self, text: str, hide_thinking: bool = True) -> str:
        if not text:
            return ""
        out = str(text)
        if hide_thinking:
            out = re.sub(r"<think>.*?</think>", "", out, flags=re.S | re.I)
            if "<think>" in out.lower() and "</think>" not in out.lower():
                out = re.sub(r"<think>.*$", "", out, flags=re.S | re.I)
            if "</think>" in out.lower():
                out = out.rsplit("</think>", 1)[-1]
        return out.strip()

    def complete_messages(
        self,
        messages: list,
        requested_model: str = None,
        max_tokens: int = None,
        temperature: float = 0.78,
        top_p: float = 0.9,
        repeat_penalty: float = None,
        stop_sequences: list = None,
        hide_thinking: bool = True,
    ) -> dict:
        settings = self.get_settings()
        if not settings.get("api_key"):
            return {"ok": False, "error": "Console Groq API anahtari eksik."}

        model_id = (requested_model or "").strip()
        if model_id.startswith("groq::"):
            model_id = model_id[len("groq::"):]
        if not model_id or model_id in ("default", "groq"):
            model_id = settings["selected_model"]

        allow_vision = self.is_vision_model(model_id)
        clean_msgs = self._clean_messages(messages, allow_vision=allow_vision)
        gen_max = int(max_tokens or settings.get("max_tokens") or 600)
        gen_max = max(32, min(gen_max, 8192))

        payload = {
            "model": model_id,
            "messages": clean_msgs,
            "max_tokens": gen_max,
            "temperature": float(max(0.0, min(2.0, temperature))),
            "top_p": float(max(0.05, min(1.0, top_p))),
            "stream": False,
        }

        # Groq supports at most 4 stop sequences
        stops = [s for s in (stop_sequences or []) if isinstance(s, str) and s][:4]
        if stops:
            payload["stop"] = stops
        if repeat_penalty is not None:
            try:
                rp = float(repeat_penalty)
                if 1.0 < rp <= 2.0:
                    # Gentle Turkish-safe penalty aligned with nvidia_bridge.py
                    payload["frequency_penalty"] = round(min(0.20, (rp - 1.0) * 0.5), 2)
                    if rp >= 1.25:
                        payload["presence_penalty"] = round(min(0.20, (rp - 1.0) * 0.4), 2)
            except Exception:
                pass

        ml = model_id.lower()
        if hide_thinking:
            if "qwen3" in ml or "qwq" in ml:
                payload["reasoning_effort"] = "none"
            elif "gpt-oss" in ml:
                payload["reasoning_effort"] = "low"

        timeout = float(settings.get("timeout_seconds") or 60)
        t0 = time.time()
        ok, data, code = self._http_json("/chat/completions", method="POST", payload=payload, timeout=timeout)

        # Graceful retry if a specific model rejects multimodal content, reasoning_effort, or stop
        if not ok and code == 400 and isinstance(data, dict):
            err_s = self._extract_error(data, code).lower()
            retried = False
            if allow_vision and any(k in err_s for k in ("must be a string", "image_url", "multimodal", "vision", "image")):
                p2 = dict(payload)
                p2["messages"] = self._clean_messages(messages, allow_vision=False)
                payload = p2
                ok, data, code = self._http_json("/chat/completions", method="POST", payload=p2, timeout=timeout)
                retried = True
            if not ok and not retried and "reasoning_effort" in err_s and "reasoning_effort" in payload:
                p2 = dict(payload)
                if p2["reasoning_effort"] == "none" and "low" in err_s:
                    p2["reasoning_effort"] = "low"
                else:
                    p2.pop("reasoning_effort", None)
                payload = p2
                ok, data, code = self._http_json("/chat/completions", method="POST", payload=p2, timeout=timeout)
                retried = True
            if not ok and not retried and ("frequency_penalty" in payload or "presence_penalty" in payload) and any(k in err_s for k in ("frequency_penalty", "presence_penalty", "penalty", "unsupported", "unknown", "unrecognized")):
                p2 = dict(payload)
                p2.pop("frequency_penalty", None)
                p2.pop("presence_penalty", None)
                payload = p2
                ok, data, code = self._http_json("/chat/completions", method="POST", payload=p2, timeout=timeout)
                retried = True
            if not ok and not retried and "stop" in err_s and "stop" in payload:
                p2 = dict(payload)
                p2.pop("stop", None)
                payload = p2
                ok, data, code = self._http_json("/chat/completions", method="POST", payload=p2, timeout=timeout)

        dt = time.time() - t0
        if not ok:
            err_msg = self._extract_error(data, code)
            self._log(f"Uretim hatasi ({model_id}): {err_msg[:260]}", "error")
            return {"ok": False, "model": model_id, "error": f"Console Groq hatasi: {err_msg}"}

        choices = data.get("choices") or []
        if not choices:
            return {"ok": False, "model": model_id, "error": "Console Groq bos yanit dondurdu."}

        msg_obj = choices[0].get("message") or {}
        raw_content = str(msg_obj.get("content") or "")
        if not raw_content.strip() and not hide_thinking and msg_obj.get("reasoning"):
            raw_content = str(msg_obj.get("reasoning") or "")

        cleaned = self._strip_thinking(raw_content, hide_thinking=hide_thinking)
        used_model = str(data.get("model") or model_id)
        usage = data.get("usage") or {}
        ctok = int(usage.get("completion_tokens") or 0)
        tps = round(ctok / max(0.01, dt), 1) if ctok > 0 else 0

        with self._lock:
            self._connected = True
            self._last_used_model = used_model
            self._last_error = ""

        self._log(f"Yanit uretildi: {used_model} | {ctok} tok | {dt:.2f}s" + (f" ({tps} tok/s)" if tps else ""))
        return {
            "ok": True,
            "content": cleaned,
            "sampling": sampling_report(payload),
            "model": used_model,
            "usage": usage,
            "latency_ms": int(dt * 1000),
            "tokens_per_sec": tps,
        }

    def test_connection(self) -> dict:
        settings = self.get_settings()
        models = self.fetch_models(force=True)
        res = self.complete_messages(
            messages=[
                {"role": "system", "content": "Kisa ve net Turkce yanit ver."},
                {"role": "user", "content": "Merhaba! Baglanti testi icin tek kisa cumleyle kendini tanit."},
            ],
            requested_model=settings["selected_model"],
            max_tokens=80,
            temperature=0.4,
            hide_thinking=True,
        )
        if not res.get("ok"):
            return {
                "ok": False,
                "model": settings["selected_model"],
                "models_count": len(models),
                "error": res.get("error") or "Console Groq testi basarisiz.",
            }
        usage = res.get("usage") or {}
        return {
            "ok": True,
            "model": res.get("model") or settings["selected_model"],
            "reply": res.get("content") or "",
            "latency_ms": res.get("latency_ms", 0),
            "completion_tokens": int(usage.get("completion_tokens") or 0),
            "tokens_per_sec": res.get("tokens_per_sec", 0),
            "models_count": len(models),
        }
