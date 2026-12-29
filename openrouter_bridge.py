from generation_params import sampling_report
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

DEFAULT_OPENROUTER_SETTINGS = {
    "api_key": "",
    "base_url": "https://openrouter.ai/api/v1",
    "selected_model": "nvidia/nemotron-3-ultra-550b-a55b:free",
    "auto_fallback": True,
    "fallback_models": [
        "nvidia/nemotron-3.5-super-vl:free",
        "nvidia/nemotron-3.5-lightning:free",
        "google/gemma-4-31b-it:free",
        "google/gemma-4-26b-a4b-it:free",
        "z-ai/glm-5.3:free",
        "openrouter/free",
    ],
    "max_context_length": 32768,
    "max_tokens": 650,
    "timeout_seconds": 90,
}


def _classify_openrouter_model(item: dict) -> tuple:
    """Return (category, is_chat, is_free, vision, price_label) for an OpenRouter /models item."""
    mid = str(item.get("id") or "").strip()
    ml = mid.lower()
    pr = item.get("pricing") or {}
    try:
        pp = float(pr.get("prompt") or 0.0)
        cp = float(pr.get("completion") or 0.0)
    except Exception:
        pp, cp = 1.0, 1.0

    is_free = (pp == 0.0 and cp == 0.0) or ml.endswith(":free") or ml == "openrouter/free"
    arch = item.get("architecture") or {}
    in_mods = [str(x).lower() for x in (arch.get("input_modalities") or ["text"])]
    out_mods = [str(x).lower() for x in (arch.get("output_modalities") or ["text"])]
    vision = "image" in in_mods

    if any(k in ml for k in ("lyria", "whisper", "tts", "embed", "moderation")) or ("text" not in out_mods) or ("audio" in out_mods and "lyria" in ml):
        category = "media"
        is_chat = False
    elif any(k in ml for k in ("guard", "safeguard", "shield")):
        category = "guard"
        is_chat = False
    else:
        category = "llm"
        is_chat = True

    if is_free:
        price_label = "Ucretsiz"
    else:
        p_m = pp * 1_000_000
        c_m = cp * 1_000_000
        price_label = f"${p_m:.2f}/${c_m:.2f} /1M"

    return category, is_chat, is_free, vision, price_label


class OpenRouterBridge:
    def __init__(self, get_store_fn, save_store_fn, log_fn=None):
        self._get_store = get_store_fn
        self._save_store = save_store_fn
        self._external_log = log_fn
        self._lock = threading.RLock()
        self._models_cache = []
        self._models_cache_ts = 0.0
        self._key_cache = None
        self._key_cache_ts = 0.0
        self._connected = False
        self._last_used_model = ""
        self._last_error = ""
        self._logs = []

        # Ensure initial OpenRouter settings exist and activate OpenRouter on first setup
        store = self._get_store()
        if "openrouter_settings" not in store:
            store["openrouter_settings"] = dict(DEFAULT_OPENROUTER_SETTINGS)
            store["ai_provider"] = "openrouter"
            self._save_store()
        elif "ai_provider" not in store:
            store["ai_provider"] = "openrouter"
            self._save_store()

    def _log(self, msg: str, level: str = "info"):
        ts = time.strftime("%H:%M:%S")
        entry = {"time": ts, "level": level, "message": f"[OpenRouter] {msg}"}
        with self._lock:
            self._logs.append(entry)
            if len(self._logs) > 50:
                self._logs = self._logs[-50:]
            if level == "error":
                self._last_error = str(msg)
        if self._external_log:
            try:
                self._external_log(f"[OpenRouter] {msg}", level)
                return
            except Exception:
                pass
        print(f"[OpenRouter:{level.upper()}] {msg}", flush=True)

    def get_settings(self) -> dict:
        store = self._get_store()
        saved = store.get("openrouter_settings")
        out = dict(DEFAULT_OPENROUTER_SETTINGS)
        if isinstance(saved, dict):
            out.update({k: v for k, v in saved.items() if v is not None})
        out["base_url"] = str(out.get("base_url") or "https://openrouter.ai/api/v1").rstrip("/")
        out["api_key"] = str(out.get("api_key") or "").strip() or str(os.environ.get("OPENROUTER_API_KEY") or "").strip()
        sel = str(out.get("selected_model") or "nvidia/nemotron-3-ultra-550b-a55b:free").strip()
        if sel.lower() != "openrouter/free" and not sel.lower().endswith(":free"):
            sel = "nvidia/nemotron-3-ultra-550b-a55b:free"
        out["selected_model"] = sel
        if not isinstance(out.get("fallback_models"), list):
            out["fallback_models"] = list(DEFAULT_OPENROUTER_SETTINGS["fallback_models"])
        return out

    def update_settings(self, patch: dict) -> dict:
        store = self._get_store()
        cur = self.get_settings()
        old_key = cur.get("api_key")
        if isinstance(patch, dict):
            for k, v in patch.items():
                if k in DEFAULT_OPENROUTER_SETTINGS and v is not None:
                    cur[k] = v
        cur["base_url"] = str(cur.get("base_url") or "https://openrouter.ai/api/v1").rstrip("/")
        cur["api_key"] = str(cur.get("api_key") or "").strip()
        cur["selected_model"] = str(cur.get("selected_model") or "nvidia/nemotron-3-ultra-550b-a55b:free").strip()
        try:
            cur["max_context_length"] = max(2048, min(1048576, int(cur.get("max_context_length") or 32768)))
        except Exception:
            cur["max_context_length"] = 32768
        try:
            cur["max_tokens"] = max(32, min(8192, int(cur.get("max_tokens") or 650)))
        except Exception:
            cur["max_tokens"] = 650
        try:
            cur["timeout_seconds"] = max(15, min(240, int(cur.get("timeout_seconds") or 90)))
        except Exception:
            cur["timeout_seconds"] = 90
        store["openrouter_settings"] = cur
        self._save_store()
        if cur["api_key"] != old_key:
            self._key_cache_ts = 0.0
            self._models_cache_ts = 0.0
        self._log(f"Ayarlar kaydedildi (Model: {cur['selected_model']}).")
        return cur

    def _headers(self, api_key: str = None) -> dict:
        key = api_key if api_key is not None else self.get_settings()["api_key"]
        railway_domain = (os.environ.get("RAILWAY_PUBLIC_DOMAIN") or "").strip()
        referer = (
            (os.environ.get("RENDER_EXTERNAL_URL") or "").strip()
            or (f"https://{railway_domain}" if railway_domain else "http://127.0.0.1:8090")
        )
        return {
            "Authorization": f"Bearer {key}",
            "HTTP-Referer": referer,
            "X-Title": "Meirchat",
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
                meta = err.get("metadata") or {}
                raw_m = meta.get("raw") if isinstance(meta, dict) else ""
                msg = err.get("message") or str(err)
                if raw_m and str(raw_m) not in msg:
                    msg = f"{msg} ({str(raw_m)[:180]})"
            elif err:
                msg = str(err)
            else:
                msg = data.get("message") or str(data)
        else:
            msg = str(data)
        return f"HTTP {code}: {msg}" if code else str(msg)

    def fetch_key_info(self, force: bool = False) -> dict:
        now = time.time()
        with self._lock:
            if not force and self._key_cache is not None and (now - self._key_cache_ts) < 60.0:
                return dict(self._key_cache)

        settings = self.get_settings()
        if not settings.get("api_key"):
            info = {"valid": False, "error": "OpenRouter API anahtari girilmemis."}
            with self._lock:
                self._key_cache = info
                self._key_cache_ts = now
                self._connected = False
            return dict(info)

        ok_k, dk, ck = self._http_json("/key", method="GET", timeout=12.0)
        ok_c, dc, _ = self._http_json("/credits", method="GET", timeout=12.0)

        if ok_k and isinstance(dk, dict) and isinstance(dk.get("data"), dict):
            kd = dk["data"]
            cd = (dc.get("data") if ok_c and isinstance(dc, dict) and isinstance(dc.get("data"), dict) else {})
            tot_cr = float(cd.get("total_credits") or 0.0)
            tot_us = float(cd.get("total_usage") or kd.get("usage") or 0.0)
            rem_cr = max(0.0, round(tot_cr - tot_us, 4))
            free_req = kd.get("free_model_daily_requests") or {}
            info = {
                "valid": True,
                "label": kd.get("label") or "",
                "is_free_tier": bool(kd.get("is_free_tier", rem_cr <= 0.0)),
                "total_credits": tot_cr,
                "total_usage": tot_us,
                "remaining_credits": rem_cr,
                "daily_free_used": int(free_req.get("used") or 0),
                "daily_free_limit": int(free_req.get("limit") or 50),
                "daily_free_remaining": int(free_req.get("remaining") or 0),
            }
            with self._lock:
                self._connected = True
                self._last_error = ""
        else:
            err = self._extract_error(dk, ck)
            info = {"valid": False, "is_free_tier": True, "remaining_credits": 0.0, "error": err}
            with self._lock:
                self._connected = False
                self._last_error = err

        with self._lock:
            self._key_cache = info
            self._key_cache_ts = time.time()
        return dict(info)

    def fetch_models(self, force: bool = False) -> list:
        now = time.time()
        with self._lock:
            if not force and self._models_cache and (now - self._models_cache_ts) < 120.0:
                return list(self._models_cache)

        ok, data, code = self._http_json("/models", method="GET", timeout=20.0)
        if not ok or not isinstance(data, dict):
            err_msg = self._extract_error(data, code)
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
            category, is_chat, is_free, vision, price_label = _classify_openrouter_model(item)
            if not is_free:
                continue
            ctx = int(item.get("context_length") or 8192)
            top_p = item.get("top_provider") or {}
            max_out = int(top_p.get("max_completion_tokens") or min(ctx, 16384))
            owner = mid.split("/", 1)[0] if "/" in mid else "OpenRouter"
            models.append({
                "id": mid,
                "name": str(item.get("name") or mid),
                "owned_by": owner,
                "context_window": ctx,
                "max_completion_tokens": max_out,
                "category": category,
                "is_chat": is_chat,
                "is_free": is_free,
                "vision": vision,
                "price_label": price_label,
            })

        settings = self.get_settings()
        sel_l = (settings.get("selected_model") or "").lower()
        models.sort(
            key=lambda x: (
                0 if x["id"].lower() == sel_l else 1,
                0 if (x["is_chat"] and x["is_free"]) else (1 if x["is_chat"] else 2),
                0 if x["id"] == "openrouter/free" else 1,
                -x["context_window"],
                x["id"].lower(),
            )
        )

        with self._lock:
            self._models_cache = models
            self._models_cache_ts = time.time()
            has_key = bool(str(settings.get("api_key") or "").strip())
            key_ok = bool(self._key_cache.get("valid")) if isinstance(self._key_cache, dict) else False
            self._connected = bool(has_key and key_ok)
        return list(models)

    def get_status(self, force_refresh: bool = False, cached_only: bool = False) -> dict:
        settings = self.get_settings()
        if cached_only and not force_refresh:
            with self._lock:
                key_info = dict(self._key_cache) if isinstance(self._key_cache, dict) else {"valid": False}
                models = list(self._models_cache)
                connected = bool(self._connected and key_info.get("valid"))
        else:
            key_info = self.fetch_key_info(force=force_refresh)
            models = self.fetch_models(force=force_refresh)
            with self._lock:
                has_key = bool(str(settings.get("api_key") or "").strip())
                connected = bool(has_key and key_info.get("valid"))
                self._connected = connected

        sel = settings["selected_model"]
        sel_obj = next((m for m in models if m["id"].lower() == sel.lower()), None)
        chat_models = [m for m in models if m.get("is_chat")]
        free_chat_count = sum(1 for m in chat_models if m.get("is_free"))
        with self._lock:
            logs_copy = list(self._logs[-25:])
            last_used = self._last_used_model
            last_err = self._last_error

        return {
            "connected": connected,
            "key_info": key_info,
            "selected_model": sel,
            "selected_model_status": sel_obj,
            "last_used_model": last_used,
            "free_models_count": free_chat_count,
            "chat_models_count": len(chat_models),
            "total_models_count": len(models),
            "models": models,
            "settings": settings,
            "last_error": last_err,
            "logs": logs_copy,
        }

    def is_vision_model(self, model_id: str) -> bool:
        mid = str(model_id or "").strip().lower()
        if not mid:
            return False
        with self._lock:
            for m in self._models_cache:
                if str(m.get("id") or "").lower() == mid:
                    return bool(m.get("vision"))
        return any(k in mid for k in ("-vl", "/vl", "vision", "gemma-4", "gemma-3", "particle-1", "omni", "gpt-4o", "gemini", "claude-3"))

    def _clean_messages(self, messages: list, allow_vision: bool = False) -> list:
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

        if not cleaned or cleaned[-1]["role"] != "user":
            cleaned.append({"role": "user", "content": "Devam et."})
        return cleaned

    def describe_image(self, data_url: str, prompt: str, max_tokens: int = 380) -> tuple:
        """Analyze an uploaded chat image using an OpenRouter vision-capable model."""
        settings = self.get_settings()
        if not settings.get("api_key") or not data_url:
            return False, ""
        sel = str(settings.get("selected_model") or "").strip()
        candidates = []
        if self.is_vision_model(sel):
            candidates.append(sel)
        for cand in (
            "google/gemma-4-26b-a4b-it:free",
            "google/gemma-4-31b-it:free",
            "particle-ai/particle-1:free",
            "nvidia/nemotron-3.5-super-vl:free",
            "openrouter/free",
        ):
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
                "max_tokens": max(180, min(int(max_tokens or 380), 800)),
                "temperature": 0.2,
                "stream": False,
                "reasoning": {"effort": "none"},
            }
            ok, data, code = self._http_json("/chat/completions", method="POST", payload=payload, timeout=30.0)
            if not ok and code == 400 and "reasoning" in payload:
                p2 = dict(payload)
                p2.pop("reasoning", None)
                ok, data, code = self._http_json("/chat/completions", method="POST", payload=p2, timeout=30.0)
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

    def _single_completion(self, model_id: str, clean_msgs: list, gen_max: int, temperature: float, top_p: float, stops: list, hide_thinking: bool, timeout: float, top_k=None, repeat_penalty=None):
        payload = {
            "model": model_id,
            "messages": clean_msgs,
            "max_tokens": gen_max,
            "temperature": float(max(0.0, min(2.0, temperature))),
            "top_p": float(max(0.05, min(1.0, top_p))),
            "stream": False,
        }
        is_gemma = "gemma" in (model_id or "").lower()
        if is_gemma:
            if payload["temperature"] > 0.82:
                payload["temperature"] = min(0.84, round(0.82 + (payload["temperature"] - 0.82) * 0.15, 2))
            payload["top_p"] = min(max(payload["top_p"], 0.88), 0.92)
        if stops:
            payload["stop"] = stops[:4]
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
                    # Keep Turkish agglutinative suffixes intact (Gemma 4 capped at 1.04, others 1.05).
                    payload["repetition_penalty"] = round(max(1.01, min(rp, 1.04)), 2) if is_gemma else round(min(rp, 1.05), 2)
                    if not is_gemma and rp >= 1.25:
                        payload["presence_penalty"] = round(min(0.20, (rp - 1.0) * 0.4), 2)
            except Exception:
                pass
        if hide_thinking:
            payload["reasoning"] = {"effort": "none"}

        ok, data, code = self._http_json("/chat/completions", method="POST", payload=payload, timeout=timeout)

        # Graceful retry if model does not support optional sampling/reasoning/stop params
        if not ok and code in (400, 422) and isinstance(data, dict):
            err_l = self._extract_error(data, code).lower()
            p2 = dict(payload)
            changed = False
            for opt_k in ("top_k", "repetition_penalty", "presence_penalty"):
                if opt_k in p2 and (opt_k in err_l or "penalty" in err_l or "extra" in err_l or "unknown" in err_l or "unsupported" in err_l):
                    p2.pop(opt_k, None)
                    changed = True
            if "reasoning" in err_l and "reasoning" in p2:
                p2.pop("reasoning", None)
                changed = True
            if "stop" in err_l and "stop" in p2:
                p2.pop("stop", None)
                changed = True
            if changed:
                payload = p2
                ok, data, code = self._http_json("/chat/completions", method="POST", payload=p2, timeout=timeout)

        if ok and isinstance(data, dict):
            data["_meirchat_sampling"] = sampling_report(payload)
        return ok, data, code

    def complete_messages(
        self,
        messages: list,
        requested_model: str = None,
        max_tokens: int = None,
        temperature: float = 0.78,
        top_p: float = 0.9,
        top_k: int = None,
        repeat_penalty: float = None,
        stop_sequences: list = None,
        hide_thinking: bool = True,
    ) -> dict:
        settings = self.get_settings()
        if not settings.get("api_key"):
            return {"ok": False, "error": "OpenRouter API anahtari eksik."}

        primary = (requested_model or "").strip()
        if primary.startswith("openrouter::"):
            primary = primary[len("openrouter::"):]
        if not primary or primary in ("default", "openrouter"):
            primary = settings["selected_model"]

        clean_msgs_text = self._clean_messages(messages, allow_vision=False)
        gen_max = int(max_tokens or settings.get("max_tokens") or 650)
        gen_max = max(32, min(gen_max, 8192))
        stops = [s for s in (stop_sequences or []) if isinstance(s, str) and s][:4]
        timeout = float(settings.get("timeout_seconds") or 90)

        # Build attempt sequence: primary first, plus free fallbacks if primary is free & auto_fallback enabled
        candidates = [primary]
        is_free_req = primary.endswith(":free") or primary == "openrouter/free"
        if settings.get("auto_fallback", True) and is_free_req:
            for fb in (settings.get("fallback_models") or []):
                fb_s = str(fb).strip()
                if fb_s and fb_s not in candidates:
                    candidates.append(fb_s)

        t0 = time.time()
        last_err = ""
        for idx, cand_id in enumerate(candidates):
            cand_vision = self.is_vision_model(cand_id)
            cand_msgs = self._clean_messages(messages, allow_vision=True) if cand_vision else clean_msgs_text
            ok, data, code = self._single_completion(
                cand_id, cand_msgs, gen_max, temperature, top_p, stops, hide_thinking, timeout,
                top_k=top_k, repeat_penalty=repeat_penalty,
            )
            if not ok and cand_vision and code in (400, 404, 422):
                err_l = self._extract_error(data, code).lower()
                if any(k in err_l for k in ("image", "vision", "multimodal", "string")):
                    ok, data, code = self._single_completion(
                        cand_id, clean_msgs_text, gen_max, temperature, top_p, stops, hide_thinking, timeout,
                        top_k=top_k, repeat_penalty=repeat_penalty,
                    )
            if ok and isinstance(data, dict):
                choices = data.get("choices") or []
                if choices:
                    msg_obj = choices[0].get("message") or {}
                    raw_content = str(msg_obj.get("content") or "")
                    if not raw_content.strip() and not hide_thinking and msg_obj.get("reasoning"):
                        raw_content = str(msg_obj.get("reasoning") or "")
                    cleaned = self._strip_thinking(raw_content, hide_thinking=hide_thinking)
                    if cleaned.strip():
                        dt = time.time() - t0
                        used_model = str(data.get("model") or cand_id)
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
                            + (" [yedek]" if idx > 0 else "")
                        )
                        return {
                            "ok": True,
                            "content": cleaned,
                            "sampling": data.get("_meirchat_sampling", {}),
                            "model": used_model,
                            "usage": usage,
                            "latency_ms": int(dt * 1000),
                            "tokens_per_sec": tps,
                        }
                last_err = f"OpenRouter bos yanit dondurdu ({cand_id})."
            else:
                last_err = self._extract_error(data, code)
                # If payment required (402) or invalid auth (401), do not waste retries on fallbacks
                if code in (401, 402):
                    if code == 402:
                        last_err = (
                            f"Bu model ({cand_id}) ucretli ve OpenRouter hesabinizda kredi yok (HTTP 402). "
                            "Ucretsiz (:free) bir model secin veya openrouter.ai uzerinden kredi ekleyin."
                        )
                    break
                if idx + 1 < len(candidates):
                    self._log(f"{cand_id} mesgul/hatali ({last_err[:120]}), yedek modele geciliyor: {candidates[idx + 1]}", "warn")

        self._log(f"Uretim hatasi ({primary}): {last_err[:260]}", "error")
        return {"ok": False, "model": primary, "error": f"OpenRouter hatasi: {last_err}"}

    def test_connection(self) -> dict:
        settings = self.get_settings()
        key_info = self.fetch_key_info(force=True)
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
        free_cnt = sum(1 for m in models if m.get("is_chat") and m.get("is_free"))
        if not res.get("ok"):
            return {
                "ok": False,
                "model": settings["selected_model"],
                "key_info": key_info,
                "free_models_count": free_cnt,
                "total_models_count": len(models),
                "error": res.get("error") or "OpenRouter testi basarisiz.",
            }
        usage = res.get("usage") or {}
        return {
            "ok": True,
            "model": res.get("model") or settings["selected_model"],
            "reply": res.get("content") or "",
            "latency_ms": res.get("latency_ms", 0),
            "completion_tokens": int(usage.get("completion_tokens") or 0),
            "tokens_per_sec": res.get("tokens_per_sec", 0),
            "key_info": key_info,
            "free_models_count": free_cnt,
            "total_models_count": len(models),
        }
