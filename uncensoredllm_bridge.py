import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

DEFAULT_UNCENSORED_SETTINGS = {
    "api_key": "",
    "base_url": "https://api.uncensoredllmapi.com/v1",
    "selected_model": "uncensored",
    "max_context_length": 32768,
    "max_tokens": 650,
    "timeout_seconds": 60,
}


class UncensoredLLMBridge:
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

        store = self._get_store()
        if "uncensored_settings" not in store:
            store["uncensored_settings"] = dict(DEFAULT_UNCENSORED_SETTINGS)
            self._save_store()

    def _log(self, msg: str, level: str = "info"):
        ts = time.strftime("%H:%M:%S")
        entry = {"time": ts, "level": level, "message": f"[Uncensored] {msg}"}
        with self._lock:
            self._logs.append(entry)
            if len(self._logs) > 50:
                self._logs = self._logs[-50:]
            if level == "error":
                self._last_error = str(msg)
        if self._external_log:
            try:
                self._external_log(f"[Uncensored] {msg}", level)
                return
            except Exception:
                pass
        print(f"[UncensoredLLM:{level.upper()}] {msg}", flush=True)

    def get_settings(self) -> dict:
        store = self._get_store()
        saved = store.get("uncensored_settings")
        out = dict(DEFAULT_UNCENSORED_SETTINGS)
        if isinstance(saved, dict):
            out.update({k: v for k, v in saved.items() if v is not None})
        out["base_url"] = str(out.get("base_url") or "https://api.uncensoredllmapi.com/v1").rstrip("/")
        out["api_key"] = str(out.get("api_key") or "").strip() or str(os.environ.get("UNCENSOREDLLM_API_KEY") or "").strip()
        out["selected_model"] = str(out.get("selected_model") or "uncensored").strip()
        return out

    def update_settings(self, patch: dict) -> dict:
        store = self._get_store()
        cur = self.get_settings()
        old_key = cur.get("api_key")
        if isinstance(patch, dict):
            for k, v in patch.items():
                if k in DEFAULT_UNCENSORED_SETTINGS and v is not None:
                    cur[k] = v
        cur["base_url"] = str(cur.get("base_url") or "https://api.uncensoredllmapi.com/v1").rstrip("/")
        cur["api_key"] = str(cur.get("api_key") or "").strip()
        cur["selected_model"] = str(cur.get("selected_model") or "uncensored").strip()
        try:
            cur["max_context_length"] = max(2048, min(100000, int(cur.get("max_context_length") or 32768)))
        except Exception:
            cur["max_context_length"] = 32768
        try:
            cur["max_tokens"] = max(32, min(8192, int(cur.get("max_tokens") or 650)))
        except Exception:
            cur["max_tokens"] = 650
        try:
            cur["timeout_seconds"] = max(15, min(240, int(cur.get("timeout_seconds") or 60)))
        except Exception:
            cur["timeout_seconds"] = 60
        store["uncensored_settings"] = cur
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
                msg = err.get("message") or err.get("detail") or str(err)
                etype = str(err.get("type") or "")
                if code == 402 or "no_credit" in etype or "no credit" in str(msg).lower():
                    return (
                        "Uncensored LLM API hesabinda henuz kredi yok (HTTP 402). "
                        "https://uncensoredllmapi.com/get-api-key/ adresinden tek tikla ucretsiz $0.50 deneme kredisini alip ayni anahtarla hemen kullanabilirsiniz."
                    )
            elif err:
                msg = str(err)
            else:
                msg = data.get("detail") or data.get("message") or str(data)
        else:
            msg = str(data)
        return f"HTTP {code}: {msg}" if code else str(msg)

    def fetch_models(self, force: bool = False) -> list:
        now = time.time()
        with self._lock:
            if not force and self._models_cache and (now - self._models_cache_ts) < 120.0:
                return list(self._models_cache)

        settings = self.get_settings()
        if not settings.get("api_key"):
            with self._lock:
                self._connected = False
                self._last_error = "Uncensored LLM API anahtari girilmemis."
            return list(self._models_cache)

        ok, data, code = self._http_json("/models", method="GET", timeout=20.0)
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
            ctx = int(item.get("context_length") or item.get("context_window") or 100000)
            models.append({
                "id": mid,
                "name": "Uncensored LLM (100K · 300 RPM)" if mid == "uncensored" else str(item.get("name") or mid),
                "owned_by": str(item.get("owned_by") or "uncensoredllmapi.com"),
                "context_window": ctx,
                "category": "llm",
                "is_chat": True,
                "vision": False,
                "uncensored": True,
                "price_label": "$0.15/$0.50 /1M",
                "recommended": True,
            })

        if not models:
            models.append({
                "id": "uncensored",
                "name": "Uncensored LLM (100K · 300 RPM)",
                "owned_by": "uncensoredllmapi.com",
                "context_window": 100000,
                "category": "llm",
                "is_chat": True,
                "vision": False,
                "uncensored": True,
                "price_label": "$0.15/$0.50 /1M",
                "recommended": True,
            })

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
        chat_models = [m for m in models if m.get("is_chat")]
        with self._lock:
            logs_copy = list(self._logs[-25:])
            last_used = self._last_used_model
            last_err = self._last_error

        return {
            "connected": connected,
            "selected_model": sel,
            "selected_model_status": sel_obj,
            "last_used_model": last_used,
            "chat_models_count": len(chat_models),
            "uncensored_models_count": len(chat_models),
            "total_models_count": len(models),
            "models": models,
            "settings": settings,
            "last_error": last_err,
            "logs": logs_copy,
        }

    def is_vision_model(self, model_id: str) -> bool:
        return False

    def _clean_messages(self, messages: list) -> list:
        cleaned = []
        for m in (messages or []):
            if not isinstance(m, dict):
                continue
            role = str(m.get("role") or "user").strip()
            if role not in ("system", "user", "assistant"):
                role = "user"
            content = m.get("content")
            if isinstance(content, list):
                txt = "\n".join(str(p.get("text") or "") for p in content if isinstance(p, dict) and p.get("type") == "text").strip()
            else:
                txt = str(content or "")
            if role == "assistant" and txt.strip() in ("<think>\n</think>", "<think></think>"):
                continue
            if not txt.strip():
                continue
            if cleaned and cleaned[-1]["role"] == role and role != "system":
                cleaned[-1]["content"] = (cleaned[-1]["content"] + "\n\n" + txt).strip()
            else:
                cleaned.append({"role": role, "content": txt})

        if not cleaned or cleaned[-1]["role"] != "user":
            cleaned.append({"role": "user", "content": "Devam et."})
        return cleaned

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
        stop_sequences: list = None,
        hide_thinking: bool = True,
    ) -> dict:
        settings = self.get_settings()
        if not settings.get("api_key"):
            return {"ok": False, "error": "Uncensored LLM API anahtari eksik."}

        model_id = (requested_model or "").strip()
        if model_id.startswith("uncensored::"):
            model_id = model_id[len("uncensored::"):]
        if not model_id or model_id in ("default", "uncensored_llm"):
            model_id = settings["selected_model"] or "uncensored"

        clean_msgs = self._clean_messages(messages)
        gen_max = max(32, min(int(max_tokens or settings.get("max_tokens") or 650), 8192))
        stops = [s for s in (stop_sequences or []) if isinstance(s, str) and s][:4]
        timeout = float(settings.get("timeout_seconds") or 60)

        payload = {
            "model": model_id,
            "messages": clean_msgs,
            "max_tokens": gen_max,
            "temperature": float(max(0.0, min(2.0, temperature))),
            "top_p": float(max(0.05, min(1.0, top_p))),
            "stream": False,
        }
        if stops:
            payload["stop"] = stops

        t0 = time.time()
        ok, data, code = self._http_json("/chat/completions", method="POST", payload=payload, timeout=timeout)
        if not ok and code in (400, 422) and "stop" in payload:
            p2 = dict(payload)
            p2.pop("stop", None)
            ok, data, code = self._http_json("/chat/completions", method="POST", payload=p2, timeout=timeout)

        if ok and isinstance(data, dict):
            choices = data.get("choices") or []
            if choices:
                msg_obj = choices[0].get("message") or {}
                raw_content = str(msg_obj.get("content") or "")
                cleaned = self._strip_thinking(raw_content, hide_thinking=hide_thinking)
                if cleaned.strip():
                    dt = time.time() - t0
                    used_model = str(data.get("model") or model_id)
                    usage = data.get("usage") or {}
                    ctok = int(usage.get("completion_tokens") or 0)
                    tps = round(ctok / max(0.01, dt), 1) if ctok > 0 else 0
                    with self._lock:
                        self._connected = True
                        self._last_used_model = used_model
                        self._last_error = ""
                    self._log(
                        f"Yanit uretildi: {used_model} | {ctok} tok | {dt:.2f}s"
                        + (f" ({tps} tok/s)" if tps else "")
                    )
                    return {
                        "ok": True,
                        "content": cleaned,
                        "model": used_model,
                        "usage": usage,
                        "latency_ms": int(dt * 1000),
                        "tokens_per_sec": tps,
                    }
            err_msg = f"Uncensored LLM bos yanit dondurdu ({model_id})."
        else:
            err_msg = self._extract_error(data, code)

        self._log(f"Uretim hatasi ({model_id}): {err_msg[:260]}", "error")
        return {"ok": False, "model": model_id, "error": f"Uncensored LLM hatasi: {err_msg}"}

    def test_connection(self) -> dict:
        settings = self.get_settings()
        models = self.fetch_models(force=True)
        res = self.complete_messages(
            messages=[
                {"role": "system", "content": "Kisa ve net Turkce yanit ver."},
                {"role": "user", "content": "Merhaba! Baglanti testi icin tek kisa cumleyle kendini tanit."},
            ],
            requested_model=settings["selected_model"],
            max_tokens=90,
            temperature=0.4,
            hide_thinking=True,
        )
        chat_cnt = sum(1 for m in models if m.get("is_chat"))
        if not res.get("ok"):
            return {
                "ok": False,
                "model": settings["selected_model"],
                "chat_models_count": chat_cnt,
                "total_models_count": len(models),
                "error": res.get("error") or "Uncensored LLM testi basarisiz.",
            }
        usage = res.get("usage") or {}
        return {
            "ok": True,
            "model": res.get("model") or settings["selected_model"],
            "reply": res.get("content") or "",
            "latency_ms": res.get("latency_ms", 0),
            "completion_tokens": int(usage.get("completion_tokens") or 0),
            "tokens_per_sec": res.get("tokens_per_sec", 0),
            "chat_models_count": chat_cnt,
            "total_models_count": len(models),
        }
