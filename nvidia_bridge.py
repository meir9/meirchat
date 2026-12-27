from generation_params import sampling_report
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

DEFAULT_NVIDIA_SETTINGS = {
    "api_key": "",
    "base_url": "https://integrate.api.nvidia.com/v1",
    "selected_model": "nvidia/nemotron-3.5-super-vl-120b-a12b",
    "auto_fallback": True,
    "fallback_models": [
        "nvidia/nemotron-3.5-super-vl-120b-a12b",
        "nvidia/nemotron-3-ultra-550b-a55b",
        "nvidia/nemotron-3.5-lightning-30b-a3b",
        "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
        "poolside/laguna-xs-2.1",
        "nvidia/nemotron-3.5-bolt-e4b",
    ],
    "max_context_length": 32768,
    "max_tokens": 650,
    "timeout_seconds": 60,
}

# All verified live free text-to-text chat models prioritized by speed & reliability
VERIFIED_NVIDIA_CHAT_MODELS = (
    "nvidia/nemotron-3.5-super-vl-120b-a12b",
    "nvidia/nemotron-3-ultra-550b-a55b",
    "nvidia/nemotron-3.5-lightning-30b-a3b",
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
    "nvidia/nemotron-3.5-bolt-e4b",
    "qwen/qwen4-35b-a3b",
    "poolside/laguna-xs-2.1",
    "nvidia/ising-calibration-1.5-31b",
    "thinkingmachines/inkling-2-small",
    "thinkingmachines/inkling-2-mini",
    "minimaxai/minimax-m3.1-flash",
    "stepfun-ai/step-5-preview",
    "mistralai/mistral-large-4-1t-a52b",
    "moonshotai/kimi-k3.1-pro",
    "z-ai/glm-5.3-flash",
)

# Official build.nvidia.com catalog specs for known live free text-to-text models
# (vision, context_window, recommended, forced_reasoning)
NVIDIA_MODEL_SPECS = {
    "nvidia/nemotron-3.5-super-vl-120b-a12b": (True, 1048576, True, False),
    "nvidia/nemotron-3-ultra-550b-a55b": (False, 1048576, True, False),
    "nvidia/nemotron-3.5-lightning-30b-a3b": (False, 1048576, True, False),
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning": (True, 262144, True, False),
    "nvidia/nemotron-3.5-bolt-e4b": (False, 65536, True, False),
    "qwen/qwen4-35b-a3b": (False, 262144, True, False),
    "poolside/laguna-xs-2.1": (False, 262144, True, False),
    "nvidia/ising-calibration-1.5-31b": (True, 262144, True, False),
    "thinkingmachines/inkling-2-small": (True, 1048576, True, True),
    "thinkingmachines/inkling-2-mini": (True, 262144, False, True),
    "minimaxai/minimax-m3.1-flash": (True, 1048576, True, False),
    "stepfun-ai/step-5-preview": (True, 1048576, True, True),
    "mistralai/mistral-large-4-1t-a52b": (True, 1048576, False, True),
    "moonshotai/kimi-k3.1-pro": (True, 1048576, False, True),
    "z-ai/glm-5.3-flash": (True, 1048576, False, True),
}

# Models still echoed by /v1/models whose NVCF functions are retired (HTTP 404 Not Found for account)
RETIRED_NVIDIA_MODELS = {
    "google/gemma-3-12b-it",
    "google/gemma-3-4b-it",
}


def _is_forced_reasoning_model(model_id: str) -> bool:
    ml = (model_id or "").strip().lower()
    spec = NVIDIA_MODEL_SPECS.get(ml)
    if spec is not None:
        return bool(spec[3])
    return any(k in ml for k in ("step-5", "mistral-large-4", "kimi-k3", "inkling-2", "glm-5", "deepseek-r1"))


def _classify_nvidia_model(model_id: str) -> tuple:
    """Return (category, is_chat, vision, est_ctx, recommended) for an NVIDIA NIM /v1/models entry."""
    ml = (model_id or "").strip().lower()
    if ml in RETIRED_NVIDIA_MODELS:
        return "retired", False, False, 8192, False
    if any(k in ml for k in ("embed", "nvclip", "rerank", "retriever")):
        return "embed", False, False, 8192, False
    if any(k in ml for k in ("guard", "safety", "pii", "detector", "decider", "decision", "moderation", "shield", "topic-control")):
        return "guard", False, False, 8192, False
    if any(k in ml for k in (
        "translate", "starcoder", "whisper", "tts", "asr", "parakeet", "riva-",
        "cosmos-", "cosmos3-", "parse", "ocr", "flux", "stable-diffusion", "wan2",
        "evo2", "openfold", "boltz", "diffdock", "rfdiffusion", "protein", "molmim",
        "genmol", "cuopt", "fourcastnet", "bevformer", "sparsedrive", "streampetr",
        "trellis", "kumo-", "paligemma", "lipsync", "eyecontact", "relighting",
        "studiovoice", "body-pose",
    )):
        return "other", False, False, 16384, False

    spec = NVIDIA_MODEL_SPECS.get(ml)
    if spec is not None:
        vision, est_ctx, recommended, _ = spec
        return "llm", True, vision, est_ctx, recommended

    vision = any(k in ml for k in ("-vl", "/vl", "vlm", "omni", "vision", "gemma-3", "gemma-4", "llama-4"))
    if any(k in ml for k in ("nemotron-3.5", "nemotron-3-", "mistral-large-4", "kimi-k3", "minimax-m3", "glm-5", "step-5", "deepseek")):
        est_ctx = 131072
    elif any(k in ml for k in ("laguna", "inkling", "gemma-3", "gemma-4", "qwen")):
        est_ctx = 65536
    else:
        est_ctx = 32768
    return "llm", True, vision, est_ctx, False


class NvidiaBridge:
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

        # Ensure initial NVIDIA settings exist without hijacking existing active provider
        store = self._get_store()
        if "nvidia_settings" not in store:
            store["nvidia_settings"] = dict(DEFAULT_NVIDIA_SETTINGS)
            self._save_store()

    def _log(self, msg: str, level: str = "info"):
        ts = time.strftime("%H:%M:%S")
        entry = {"time": ts, "level": level, "message": f"[NVIDIA] {msg}"}
        with self._lock:
            self._logs.append(entry)
            if len(self._logs) > 50:
                self._logs = self._logs[-50:]
            if level == "error":
                self._last_error = str(msg)
        if self._external_log:
            try:
                self._external_log(f"[NVIDIA] {msg}", level)
                return
            except Exception:
                pass
        print(f"[NVIDIA:{level.upper()}] {msg}", flush=True)

    def get_settings(self) -> dict:
        store = self._get_store()
        saved = store.get("nvidia_settings")
        out = dict(DEFAULT_NVIDIA_SETTINGS)
        if isinstance(saved, dict):
            out.update({k: v for k, v in saved.items() if v is not None})
        out["base_url"] = str(out.get("base_url") or "https://integrate.api.nvidia.com/v1").rstrip("/")
        out["api_key"] = str(out.get("api_key") or "").strip() or str(os.environ.get("NVIDIA_API_KEY") or "").strip()
        out["selected_model"] = str(out.get("selected_model") or "nvidia/nemotron-3.5-super-vl-120b-a12b").strip()
        if out["selected_model"].lower() in RETIRED_NVIDIA_MODELS:
            out["selected_model"] = "nvidia/nemotron-3.5-super-vl-120b-a12b"
        if not isinstance(out.get("fallback_models"), list):
            out["fallback_models"] = list(DEFAULT_NVIDIA_SETTINGS["fallback_models"])
        return out

    def update_settings(self, patch: dict) -> dict:
        store = self._get_store()
        cur = self.get_settings()
        old_key = cur.get("api_key")
        if isinstance(patch, dict):
            for k, v in patch.items():
                if k in DEFAULT_NVIDIA_SETTINGS and v is not None:
                    cur[k] = v
        cur["base_url"] = str(cur.get("base_url") or "https://integrate.api.nvidia.com/v1").rstrip("/")
        cur["api_key"] = str(cur.get("api_key") or "").strip()
        cur["selected_model"] = str(cur.get("selected_model") or "nvidia/nemotron-3.5-super-vl-120b-a12b").strip()
        cur["auto_fallback"] = bool(cur.get("auto_fallback", True))
        if not isinstance(cur.get("fallback_models"), list):
            cur["fallback_models"] = list(DEFAULT_NVIDIA_SETTINGS["fallback_models"])
        try:
            cur["max_context_length"] = max(2048, min(262144, int(cur.get("max_context_length") or 32768)))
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
        store["nvidia_settings"] = cur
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
            elif err:
                msg = str(err)
            else:
                msg = data.get("detail") or data.get("title") or data.get("message") or str(data)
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
                self._last_error = "NVIDIA API anahtari girilmemis."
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
        verified_rank = {m.lower(): idx for idx, m in enumerate(VERIFIED_NVIDIA_CHAT_MODELS)}
        models = []
        seen_ids = set()
        for item in raw_items:
            if not isinstance(item, dict):
                continue
            mid = str(item.get("id") or "").strip()
            if not mid or mid.lower() in seen_ids:
                continue
            category, is_chat, vision, est_ctx, is_rec = _classify_nvidia_model(mid)
            if not is_chat:
                continue
            seen_ids.add(mid.lower())
            api_ctx = int(item.get("context_window") or item.get("context_length") or 0)
            ctx = max(api_ctx, est_ctx)
            max_out = int(item.get("max_completion_tokens") or min(ctx, 16384))
            owner = str(item.get("owned_by") or (mid.split("/", 1)[0] if "/" in mid else "NVIDIA"))
            models.append({
                "id": mid,
                "name": str(item.get("name") or mid),
                "owned_by": owner,
                "context_window": ctx,
                "max_completion_tokens": max_out,
                "category": category,
                "is_chat": True,
                "is_free": True,
                "vision": vision,
                "recommended": bool(is_rec),
            })

        sel_l = (settings.get("selected_model") or "").lower()
        models.sort(
            key=lambda x: (
                0 if x["id"].lower() == sel_l else 1,
                verified_rank.get(x["id"].lower(), 99),
                0 if x["recommended"] else 1,
                0 if x["vision"] else 1,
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
        vision_count = sum(1 for m in models if m.get("is_chat") and m.get("vision"))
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
            "vision_models_count": vision_count,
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
        _, is_chat, vision, _, _ = _classify_nvidia_model(mid)
        return bool(is_chat and vision)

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

    def describe_image(self, data_url: str, prompt: str, max_tokens: int = 380) -> tuple:
        """Analyze an uploaded chat image using NVIDIA NIM's native vision models."""
        settings = self.get_settings()
        if not settings.get("api_key") or not data_url:
            return False, ""
        sel = str(settings.get("selected_model") or "").strip()
        candidates = []
        if self.is_vision_model(sel):
            candidates.append(sel)
        for cand in (
            "nvidia/nemotron-3.5-super-vl-120b-a12b",
            "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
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
                "chat_template_kwargs": {"enable_thinking": False},
            }
            ok, data, code = self._http_json("/chat/completions", method="POST", payload=payload, timeout=30.0)
            if not ok and code in (400, 422) and "chat_template_kwargs" in payload:
                p2 = dict(payload)
                p2.pop("chat_template_kwargs", None)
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

    def _single_completion(self, model_id: str, clean_msgs: list, gen_max: int, temperature: float, top_p: float, stops: list, hide_thinking: bool, timeout: float, repeat_penalty=None):
        payload = {
            "model": model_id,
            "messages": clean_msgs,
            "max_tokens": gen_max,
            "temperature": float(max(0.0, min(2.0, temperature))),
            "top_p": float(max(0.05, min(1.0, top_p))),
            "stream": False,
        }
        if stops:
            payload["stop"] = stops[:4]
        if repeat_penalty is not None:
            try:
                rp = float(repeat_penalty)
                if 1.0 < rp <= 2.0:
                    # Gentle Turkish-safe penalty: high frequency_penalty corrupts suffixes like -le/-la/-ma.
                    payload["frequency_penalty"] = round(min(0.20, (rp - 1.0) * 0.5), 2)
                    if rp >= 1.25:
                        payload["presence_penalty"] = round(min(0.20, (rp - 1.0) * 0.4), 2)
            except Exception:
                pass
        if hide_thinking:
            payload["chat_template_kwargs"] = {"enable_thinking": False}

        ok, data, code = self._http_json("/chat/completions", method="POST", payload=payload, timeout=timeout)

        if not ok and code in (400, 422) and isinstance(data, dict):
            err_l = self._extract_error(data, code).lower()
            p2 = dict(payload)
            changed = False
            if ("frequency_penalty" in p2 or "presence_penalty" in p2) and any(k in err_l for k in ("frequency_penalty", "presence_penalty", "penalty", "extra", "unknown", "unrecognized", "unexpected")):
                p2.pop("frequency_penalty", None)
                p2.pop("presence_penalty", None)
                changed = True
            if "chat_template_kwargs" in p2 and any(k in err_l for k in ("chat_template", "enable_thinking", "extra", "unknown", "unrecognized", "unexpected")):
                p2.pop("chat_template_kwargs", None)
                changed = True
            if "stop" in p2 and "stop" in err_l:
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
        repeat_penalty: float = None,
        stop_sequences: list = None,
        hide_thinking: bool = True,
    ) -> dict:
        settings = self.get_settings()
        if not settings.get("api_key"):
            return {"ok": False, "error": "NVIDIA API anahtari eksik."}

        primary = (requested_model or "").strip()
        if primary.startswith("nvidia::"):
            primary = primary[len("nvidia::"):]
        if not primary or primary in ("default", "nvidia"):
            primary = settings["selected_model"]

        clean_msgs_text = self._clean_messages(messages, allow_vision=False)
        gen_max = int(max_tokens or settings.get("max_tokens") or 650)
        gen_max = max(32, min(gen_max, 8192))
        stops = [s for s in (stop_sequences or []) if isinstance(s, str) and s][:4]
        timeout = float(settings.get("timeout_seconds") or 60)

        candidates = [primary]
        if settings.get("auto_fallback", True):
            for fb in (settings.get("fallback_models") or []):
                fb_s = str(fb).strip()
                if fb_s and fb_s not in candidates:
                    candidates.append(fb_s)

        t0 = time.time()
        last_err = ""
        for idx, cand_id in enumerate(candidates):
            cand_vision = self.is_vision_model(cand_id)
            cand_msgs = self._clean_messages(messages, allow_vision=True) if cand_vision else clean_msgs_text
            req_max = min(8192, max(gen_max + 512, 1024)) if _is_forced_reasoning_model(cand_id) else gen_max
            ok, data, code = self._single_completion(
                cand_id, cand_msgs, req_max, temperature, top_p, stops, hide_thinking, timeout, repeat_penalty=repeat_penalty
            )
            if not ok and cand_vision and code in (400, 404, 422):
                err_l = self._extract_error(data, code).lower()
                if any(k in err_l for k in ("image", "vision", "multimodal", "string", "content")):
                    ok, data, code = self._single_completion(
                        cand_id, clean_msgs_text, req_max, temperature, top_p, stops, hide_thinking, timeout, repeat_penalty=repeat_penalty
                    )
            # If a reasoning model spent its entire token budget in reasoning_content, retry once with larger headroom
            if ok and isinstance(data, dict):
                ch0 = (data.get("choices") or [{}])[0]
                m0 = ch0.get("message") or {}
                c0 = self._strip_thinking(str(m0.get("content") or ""), hide_thinking=hide_thinking)
                rc0 = str(m0.get("reasoning_content") or m0.get("reasoning") or "").strip()
                if not c0 and rc0 and req_max < 2048:
                    boost_max = min(8192, max(req_max * 2, 1600))
                    ok2, data2, code2 = self._single_completion(
                        cand_id, cand_msgs, boost_max, temperature, top_p, stops, hide_thinking, timeout
                    )
                    if ok2 and isinstance(data2, dict):
                        ok, data, code = ok2, data2, code2
            if ok and isinstance(data, dict):
                choices = data.get("choices") or []
                if choices:
                    msg_obj = choices[0].get("message") or {}
                    raw_content = str(msg_obj.get("content") or "")
                    if not raw_content.strip() and not hide_thinking and (msg_obj.get("reasoning_content") or msg_obj.get("reasoning")):
                        raw_content = str(msg_obj.get("reasoning_content") or msg_obj.get("reasoning") or "")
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
                last_err = f"NVIDIA bos yanit dondurdu ({cand_id})."
            else:
                last_err = self._extract_error(data, code)
                if code in (401, 403):
                    break
                if idx + 1 < len(candidates):
                    self._log(f"{cand_id} mesgul/hatali ({last_err[:120]}), yedek modele geciliyor: {candidates[idx + 1]}", "warn")

        self._log(f"Uretim hatasi ({primary}): {last_err[:260]}", "error")
        return {"ok": False, "model": primary, "error": f"NVIDIA hatasi: {last_err}"}

    def test_connection(self) -> dict:
        settings = self.get_settings()
        models = self.fetch_models(force=True)
        test_max_tok = 600 if _is_forced_reasoning_model(settings["selected_model"]) else 160
        res = self.complete_messages(
            messages=[
                {"role": "system", "content": "Kisa ve net Turkce yanit ver."},
                {"role": "user", "content": "Merhaba! Baglanti testi icin tek kisa cumleyle kendini tanit."},
            ],
            requested_model=settings["selected_model"],
            max_tokens=test_max_tok,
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
                "error": res.get("error") or "NVIDIA testi basarisiz.",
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
