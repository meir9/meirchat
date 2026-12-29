import http.client
from generation_params import sampling_report
import json
import math
import os
import re
import socket
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_COLAB_SETTINGS = {
    "base_url": "",
    "api_key": "",
    "selected_model": "",
    "max_context_length": 32768,
    "max_tokens": 700,
    "timeout_seconds": 180,
}


def normalize_colab_base_url(raw: str) -> str:
    """Normalize a Colab tunnel / KoboldCpp / Ollama / LM Studio / OpenAI-compatible URL to .../v1."""
    s = str(raw or "").strip()
    if not s:
        return ""
    if not re.match(r"^https?://", s, flags=re.I):
        if re.match(r"^(localhost|127\.|10\.|192\.168\.|172\.(?:1[6-9]|2\d|3[01])\.)", s, flags=re.I):
            s = "http://" + s
        else:
            s = "https://" + s
    s = s.rstrip("/")
    for suffix in ("/chat/completions", "/completions", "/models"):
        if s.lower().endswith(suffix):
            s = s[: -len(suffix)].rstrip("/")
    if s.lower().endswith("/api/v1/model"):
        s = s[: -len("/api/v1/model")].rstrip("/")
    if not s.lower().endswith("/v1"):
        s = s + "/v1"
    return s


def _strip_v1_root(base_url: str) -> str:
    u = str(base_url or "").rstrip("/")
    if u.lower().endswith("/v1"):
        return u[:-3].rstrip("/")
    return u


def _clean_model_display(mid: str) -> str:
    s = str(mid or "").strip()
    if s.lower().startswith("koboldcpp/"):
        s = s[len("koboldcpp/"):]
    if "/" in s and s.lower().endswith(".gguf"):
        s = os.path.basename(s)
    if s.lower().endswith(".gguf"):
        s = s[:-5]
    return s or str(mid or "")


def _classify_colab_model(model_id: str) -> tuple:
    ml = (model_id or "").strip().lower()
    uncensored = any(
        k in ml
        for k in (
            "abliterated", "uncensored", "uncnr", "heretic", "cydonia", "rocinante", "unslop",
            "orion", "artemis", "rivermind", "qwen3.8", "rvn-q", "epigon", "skyfall",
            "valkyrie", "anubis", "euryale", "tiger", "fallen", "nemomix", "personality",
            "defiant", "writer", "darkidol", "wayfarer", "behemoth", "magnum",
            "dolphin", "lorablated", "nsfw", "rp",
        )
    )
    vision = any(k in ml for k in ("-vl", "/vl", "vlm", "vision", "llava", "pixtral", "mmproj"))
    return uncensored, vision


class ColabLLMBridge:
    """OpenAI-compatible bridge for Google Colab Pro (KoboldCpp/llama.cpp/Ollama via Cloudflare/ngrok/Tailscale tunnel) or any custom local/cloud server."""

    def __init__(self, get_store_fn, save_store_fn, log_fn=None):
        self._get_store = get_store_fn
        self._save_store = save_store_fn
        self._external_log = log_fn
        self._lock = threading.RLock()
        self._models_cache = []
        self._models_cache_ts = 0.0
        self._caps_cache = {}
        self._caps_cache_url = ""
        self._caps_cache_ts = 0.0
        self._connected = False
        self._last_used_model = ""
        self._last_error = ""
        self._logs = []

        store = self._get_store()
        if "colab_settings" not in store:
            store["colab_settings"] = dict(DEFAULT_COLAB_SETTINGS)
            self._save_store()

    def _log(self, msg: str, level: str = "info"):
        ts = time.strftime("%H:%M:%S")
        entry = {"time": ts, "level": level, "message": f"[Colab LLM] {msg}"}
        with self._lock:
            self._logs.append(entry)
            if len(self._logs) > 50:
                self._logs = self._logs[-50:]
            if level == "error":
                self._last_error = str(msg)
        if self._external_log:
            try:
                self._external_log(f"[Colab LLM] {msg}", level)
                return
            except Exception:
                pass
        print(f"[ColabLLM:{level.upper()}] {msg}", flush=True)

    def get_settings(self) -> dict:
        store = self._get_store()
        saved = store.get("colab_settings")
        out = dict(DEFAULT_COLAB_SETTINGS)
        if isinstance(saved, dict):
            out.update({k: v for k, v in saved.items() if v is not None})
        raw_url = str(out.get("base_url") or "").strip() or str(os.environ.get("COLAB_LLM_URL") or "").strip()
        out["base_url"] = normalize_colab_base_url(raw_url) if raw_url else ""
        out["api_key"] = str(out.get("api_key") or "").strip() or str(os.environ.get("COLAB_LLM_API_KEY") or "").strip()
        out["selected_model"] = str(out.get("selected_model") or "").strip()
        return out

    def update_settings(self, patch: dict) -> dict:
        store = self._get_store()
        cur = self.get_settings()
        old_url = cur.get("base_url")
        old_key = cur.get("api_key")
        if isinstance(patch, dict):
            for k, v in patch.items():
                if k in DEFAULT_COLAB_SETTINGS and v is not None:
                    cur[k] = v
        raw_url = str(cur.get("base_url") or "").strip()
        cur["base_url"] = normalize_colab_base_url(raw_url) if raw_url else ""
        cur["api_key"] = str(cur.get("api_key") or "").strip()
        cur["selected_model"] = str(cur.get("selected_model") or "").strip()
        try:
            cur["max_context_length"] = max(2048, min(262144, int(cur.get("max_context_length") or 32768)))
        except Exception:
            cur["max_context_length"] = 32768
        try:
            cur["max_tokens"] = max(32, min(8192, int(cur.get("max_tokens") or 700)))
        except Exception:
            cur["max_tokens"] = 700
        try:
            cur["timeout_seconds"] = max(20, min(300, int(cur.get("timeout_seconds") or 180)))
        except Exception:
            cur["timeout_seconds"] = 180
        store["colab_settings"] = cur
        self._save_store()
        if cur["base_url"] != old_url or cur["api_key"] != old_key:
            with self._lock:
                self._models_cache = []
                self._models_cache_ts = 0.0
                self._caps_cache = {}
                self._caps_cache_url = ""
                self._caps_cache_ts = 0.0
                self._connected = False
                self._last_error = ""
        self._log(f"Ayarlar kaydedildi (URL: {cur['base_url'] or 'bos'}, Model: {cur['selected_model'] or 'otomatik'}).")
        return cur

    def _headers(self, api_key: str = None, accept: str = "application/json") -> dict:
        key = api_key if api_key is not None else self.get_settings()["api_key"]
        h = {
            "Accept": accept or "application/json",
            "Content-Type": "application/json",
            "User-Agent": "Meirchat/1.0",
            "ngrok-skip-browser-warning": "true",
        }
        if key:
            h["Authorization"] = f"Bearer {key}"
            h["X-Api-Key"] = key
        return h

    def _consume_sse_or_json(self, resp, content_type: str = "") -> tuple:
        """Consume an OpenAI SSE stream incrementally (keeping Cloudflare tunnels alive) or parse plain JSON fallback."""
        ct = (content_type or "").lower()
        if "text/event-stream" not in ct:
            raw = resp.read().decode("utf-8", errors="replace")
            if raw.lstrip().startswith("data:"):
                lines = [ln.encode("utf-8") for ln in raw.splitlines(True)]
            else:
                try:
                    return True, json.loads(raw) if raw.strip() else {}
                except Exception:
                    return False, {"error": {"message": f"Gecersiz JSON yanit: {raw[:240]}"}}
        else:
            lines = None

        content_parts = []
        reasoning_parts = []
        model_name = ""
        usage = {}
        finish_reason = ""
        chunk_count = 0

        def _iter_lines():
            if lines is not None:
                for item in lines:
                    yield item
                return
            while True:
                ln = resp.readline()
                if not ln:
                    break
                yield ln

        for raw_ln in _iter_lines():
            s = raw_ln.decode("utf-8", errors="replace").strip()
            if not s or s.startswith(":"):
                continue
            if not s.startswith("data:"):
                continue
            data_s = s[5:].strip()
            if not data_s or data_s == "[DONE]":
                if data_s == "[DONE]":
                    break
                continue
            try:
                obj = json.loads(data_s)
            except Exception:
                continue
            if not isinstance(obj, dict):
                continue
            if obj.get("error"):
                return False, obj
            if obj.get("model"):
                model_name = str(obj["model"])
            if isinstance(obj.get("usage"), dict) and obj["usage"]:
                usage = obj["usage"]
            choices = obj.get("choices") or []
            if choices and isinstance(choices[0], dict):
                ch0 = choices[0]
                if ch0.get("finish_reason"):
                    finish_reason = str(ch0["finish_reason"])
                delta = ch0.get("delta")
                if isinstance(delta, dict):
                    c_val = delta.get("content")
                    if c_val:
                        content_parts.append(str(c_val))
                        chunk_count += 1
                    r_val = delta.get("reasoning_content") or delta.get("reasoning")
                    if r_val:
                        reasoning_parts.append(str(r_val))
                        chunk_count += 1
                elif isinstance(ch0.get("message"), dict):
                    msg_d = ch0["message"]
                    if msg_d.get("content"):
                        content_parts.append(str(msg_d["content"]))
                    r_val = msg_d.get("reasoning_content") or msg_d.get("reasoning")
                    if r_val:
                        reasoning_parts.append(str(r_val))

        if not usage and chunk_count > 0:
            usage = {"completion_tokens": chunk_count}

        return True, {
            "model": model_name,
            "usage": usage,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "".join(content_parts),
                        "reasoning_content": "".join(reasoning_parts),
                    },
                    "finish_reason": finish_reason or "stop",
                }
            ],
        }

    def _http_chat_stream_via_ip(self, url: str, ip: str, data: bytes, headers: dict, timeout: float):
        parsed = urllib.parse.urlsplit(url)
        host = parsed.hostname or ""
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query
        req_headers = dict(headers)
        req_headers["Host"] = parsed.netloc
        conn = None
        try:
            if parsed.scheme == "https":
                ctx = ssl.create_default_context()
                raw_sock = socket.create_connection((ip, port), timeout=timeout)
                tls_sock = ctx.wrap_socket(raw_sock, server_hostname=host)
                conn = http.client.HTTPSConnection(host, port=port, timeout=timeout, context=ctx)
                conn.sock = tls_sock
            else:
                conn = http.client.HTTPConnection(ip, port=port, timeout=timeout)
            conn.request("POST", path, body=data, headers=req_headers)
            resp = conn.getresponse()
            status = resp.status
            if 200 <= status < 300:
                ct = resp.getheader("Content-Type") or ""
                ok_s, obj = self._consume_sse_or_json(resp, ct)
                return ok_s, obj, status
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                err_obj = json.loads(raw)
            except Exception:
                err_obj = {"error": {"message": raw[:300]}}
            return False, err_obj, status
        except Exception as exc:
            return False, {"error": {"message": str(exc)}}, 0
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def _http_chat_stream(self, url: str, payload: dict, timeout: float = 180.0, api_key: str = None):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = self._headers(api_key, accept="text/event-stream, application/json")
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                ct = resp.headers.get("Content-Type") or ""
                ok_s, obj = self._consume_sse_or_json(resp, ct)
                return ok_s, obj, resp.status
        except urllib.error.HTTPError as e:
            try:
                err_raw = e.read().decode("utf-8", errors="replace")
                try:
                    err_obj = json.loads(err_raw)
                except Exception:
                    err_obj = {"error": {"message": err_raw[:300]}}
            except Exception:
                err_obj = {"error": {"message": str(e)}}
            return False, err_obj, e.code
        except Exception as e:
            err_s = str(e)
            if any(k in err_s.lower() for k in ("name or service not known", "getaddrinfo failed", "nodename nor servname", "temporary failure in name resolution")):
                host = urllib.parse.urlsplit(url).hostname or ""
                if host:
                    ip = self._doh_resolve_a(host)
                    if ip:
                        return self._http_chat_stream_via_ip(url, ip, data, headers, timeout)
            return False, {"error": {"message": err_s}}, 0

    def _doh_resolve_a(self, hostname: str) -> str:
        """Resolve hostname via Cloudflare 1.1.1.1 DoH when container DNS caches an early NXDOMAIN for fresh trycloudflare.com tunnels."""
        try:
            q = urllib.parse.urlencode({"name": hostname, "type": "A"})
            req = urllib.request.Request(
                f"https://1.1.1.1/dns-query?{q}",
                headers={"Accept": "application/dns-json", "User-Agent": "Meirchat/1.0"},
            )
            with urllib.request.urlopen(req, timeout=6.0) as resp:
                obj = json.loads(resp.read().decode("utf-8", errors="replace"))
            for ans in (obj.get("Answer") or []):
                if ans.get("type") == 1 and ans.get("data"):
                    return str(ans["data"]).strip()
        except Exception:
            pass
        return ""

    def _http_json_via_ip(self, url: str, ip: str, method: str, data: bytes, headers: dict, timeout: float):
        parsed = urllib.parse.urlsplit(url)
        host = parsed.hostname or ""
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query
        req_headers = dict(headers)
        req_headers["Host"] = parsed.netloc
        conn = None
        try:
            if parsed.scheme == "https":
                ctx = ssl.create_default_context()
                raw_sock = socket.create_connection((ip, port), timeout=timeout)
                tls_sock = ctx.wrap_socket(raw_sock, server_hostname=host)
                conn = http.client.HTTPSConnection(host, port=port, timeout=timeout, context=ctx)
                conn.sock = tls_sock
            else:
                conn = http.client.HTTPConnection(ip, port=port, timeout=timeout)
            conn.request(method, path, body=data, headers=req_headers)
            resp = conn.getresponse()
            raw = resp.read().decode("utf-8", errors="replace")
            status = resp.status
            if 200 <= status < 300:
                return True, json.loads(raw) if raw.strip() else {}, status
            try:
                err_obj = json.loads(raw)
            except Exception:
                err_obj = {"error": {"message": raw[:300]}}
            return False, err_obj, status
        except Exception as exc:
            return False, {"error": {"message": str(exc)}}, 0
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def _http_json(self, url: str, method: str = "GET", payload: dict = None, timeout: float = 25.0, api_key: str = None):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
        headers = self._headers(api_key)
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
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
                    err_obj = {"error": {"message": err_raw[:300]}}
            except Exception:
                err_obj = {"error": {"message": str(e)}}
            return False, err_obj, e.code
        except Exception as e:
            err_s = str(e)
            # If container DNS has a stale NXDOMAIN for a freshly created trycloudflare.com tunnel, resolve via 1.1.1.1 DoH!
            if any(k in err_s.lower() for k in ("name or service not known", "getaddrinfo failed", "nodename nor servname", "temporary failure in name resolution")):
                host = urllib.parse.urlsplit(url).hostname or ""
                if host:
                    ip = self._doh_resolve_a(host)
                    if ip:
                        return self._http_json_via_ip(url, ip, method, data, headers, timeout)
            return False, {"error": {"message": err_s}}, 0

    def _extract_error(self, data, code: int) -> str:
        if isinstance(data, dict):
            err = data.get("error")
            if isinstance(err, dict):
                msg = err.get("message") or err.get("detail") or str(err)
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
            if not force and self._models_cache and (now - self._models_cache_ts) < 60.0:
                return list(self._models_cache)

        settings = self.get_settings()
        base_url = settings.get("base_url") or ""
        if not base_url:
            with self._lock:
                self._connected = False
                self._models_cache = []
                self._last_error = "Colab tunel URL'si girilmemis. Notebook'u calistirip cikan adresi yapistirin."
            return []

        ok, data, code = self._http_json(base_url + "/models", method="GET", timeout=18.0)
        raw_items = []
        if ok and isinstance(data, dict):
            raw_items = data.get("data") or data.get("models") or []
        elif ok and isinstance(data, list):
            raw_items = data

        # KoboldCpp fallback: GET /api/v1/model
        if not raw_items:
            root_u = _strip_v1_root(base_url)
            ok_k, data_k, code_k = self._http_json(root_u + "/api/v1/model", method="GET", timeout=12.0)
            if ok_k and isinstance(data_k, dict) and data_k.get("result"):
                raw_items = [{"id": str(data_k["result"]), "owned_by": "KoboldCpp"}]
                ok = True
            elif not ok:
                err_msg = self._extract_error(data, code)
                with self._lock:
                    self._connected = False
                    self._last_error = err_msg
                self._log(f"Sunucuya baglanilamadi: {err_msg}", "error")
                return list(self._models_cache)

        # Also query KoboldCpp true max context length if available
        detected_ctx = int(settings.get("max_context_length") or 32768)
        try:
            root_u = _strip_v1_root(base_url)
            ok_c, data_c, _ = self._http_json(root_u + "/api/extra/true_max_context_length", method="GET", timeout=5.0)
            if ok_c and isinstance(data_c, dict) and int(data_c.get("value") or 0) >= 2048:
                detected_ctx = int(data_c["value"])
        except Exception:
            pass

        models = []
        seen = set()
        for item in raw_items:
            if isinstance(item, str):
                mid = item.strip()
                item_d = {}
            elif isinstance(item, dict):
                mid = str(item.get("id") or item.get("name") or item.get("model") or "").strip()
                item_d = item
            else:
                continue
            if not mid or mid.lower() in seen:
                continue
            seen.add(mid.lower())
            uncensored, vision = _classify_colab_model(mid)
            ctx = int(item_d.get("context_window") or item_d.get("context_length") or item_d.get("max_model_len") or detected_ctx)
            max_out = int(item_d.get("max_completion_tokens") or min(ctx, 8192))
            owner = str(item_d.get("owned_by") or "Colab GPU")
            models.append({
                "id": mid,
                "name": _clean_model_display(mid),
                "owned_by": owner,
                "context_window": ctx,
                "max_completion_tokens": max_out,
                "category": "llm",
                "is_chat": True,
                "is_free": True,
                "uncensored": uncensored,
                "vision": vision,
                "recommended": True,
            })

        # Auto-select the loaded model when switching GGUFs on Colab (single loaded model) or when none selected
        cur_sel = settings.get("selected_model") or ""
        if models and (not cur_sel or (len(models) == 1 and cur_sel.lower() != models[0]["id"].lower())):
            store = self._get_store()
            cs = store.setdefault("colab_settings", dict(DEFAULT_COLAB_SETTINGS))
            cs["selected_model"] = models[0]["id"]
            self._save_store()
            cur_sel = models[0]["id"]

        sel_l = cur_sel.lower()
        models.sort(key=lambda x: (0 if x["id"].lower() == sel_l else 1, x["name"].lower()))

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
                connected = bool(self._connected and settings.get("base_url"))
        else:
            models = self.fetch_models(force=force_refresh)
            with self._lock:
                connected = bool(self._connected)

        settings = self.get_settings()  # fetch_models may have switched the loaded GGUF.
        sel = settings.get("selected_model") or (models[0]["id"] if models else "")
        sel_obj = next((m for m in models if m["id"].lower() == sel.lower()), None)
        with self._lock:
            logs_copy = list(self._logs[-25:])
            last_used = self._last_used_model
            last_err = self._last_error

        return {
            "connected": connected,
            "base_url": settings.get("base_url") or "",
            "selected_model": sel,
            "selected_model_status": sel_obj,
            "last_used_model": last_used,
            "chat_models_count": len(models),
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
        _, vision = _classify_colab_model(mid)
        return vision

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
                            parts.insert(0, {"type": "text", "text": "(Gorsel eklendi)"})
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

    def _probe_server_caps(self, base_url: str, force: bool = False) -> dict:
        """Detect KoboldCpp server capabilities (especially whether --jinja is active and the model's embedded template style)."""
        now = time.time()
        with self._lock:
            if (
                not force
                and self._caps_cache_url == base_url
                and self._caps_cache
                and (now - self._caps_cache_ts) < 1800.0
            ):
                return dict(self._caps_cache)

        caps = {"is_kobold": False, "jinja": False, "tmpl_style": ""}
        root_u = _strip_v1_root(base_url)
        if root_u:
            try:
                ok_v, data_v, _ = self._http_json(root_u + "/api/extra/version", method="GET", timeout=5.0)
                if ok_v and isinstance(data_v, dict) and str(data_v.get("result") or "").lower() == "koboldcpp":
                    caps["is_kobold"] = True
                    caps["jinja"] = bool(data_v.get("jinja"))
            except Exception:
                pass
            if caps["is_kobold"] and not caps["jinja"]:
                try:
                    ok_p, data_p, _ = self._http_json(root_u + "/props", method="GET", timeout=5.0)
                    if ok_p and isinstance(data_p, dict):
                        ct = str(data_p.get("chat_template") or "")
                        if "Reasoning effort is set to " in ct:
                            caps["tmpl_style"] = "qwen4"
                        elif "<|channel>thought" in ct:
                            caps["tmpl_style"] = "gemma4"
                        elif "enable_thinking" in ct and "<think>" in ct:
                            caps["tmpl_style"] = "qwen3"
                except Exception:
                    pass

        with self._lock:
            self._caps_cache = dict(caps)
            self._caps_cache_url = base_url
            self._caps_cache_ts = now
        return caps

    def _detect_think_family(self, model_id: str, caps: dict = None) -> str:
        ts = str((caps or {}).get("tmpl_style") or "").lower()
        if ts in ("qwen4", "qwen3", "gemma4"):
            return ts
        ml = str(model_id or "").lower()
        if "qwen4" in ml or "qwen-4" in ml or "qwen_4" in ml:
            return "qwen4"
        if "gemma-4" in ml or "gemma4" in ml or "gemma_4" in ml:
            return "gemma4"
        if self._is_gemma_family(model_id, caps) and any(k in ml for k in ("orion-26b", "orion_26b", "artemis-31b", "artemis_31b")):
            return "gemma4"
        if "qwen3" in ml or "qwen-3" in ml or "qwen_3" in ml or "qwq" in ml:
            return "qwen3"
        return ""

    def _prepare_no_think_messages(self, clean_msgs: list, family: str) -> list:
        """For KoboldCpp running without --jinja, replicate the model's exact native no-think template tokens without triggering '(Reasoning budget exceeded)'."""
        msgs = [dict(m) for m in (clean_msgs or [])]
        if family == "qwen4":
            # Exact match to Qwen4 official Jinja template when effort='off':
            # 1) First system turn: 'Reasoning effort is set to off.'
            # 2) Prior assistant turns begin with '<think></think>'
            # 3) Open assistant continuation prefill: '<think></think>'
            has_effort_sys = any(
                m.get("role") == "system"
                and isinstance(m.get("content"), str)
                and "reasoning effort is set to " in m["content"].lower()
                for m in msgs[:2]
            )
            if not has_effort_sys:
                msgs.insert(0, {"role": "system", "content": "Reasoning effort is set to off."})
            for m in msgs:
                if m.get("role") == "assistant" and isinstance(m.get("content"), str):
                    c = m["content"].lstrip()
                    if not c.startswith("<think>"):
                        m["content"] = "<think></think>" + c
            msgs.append({"role": "assistant", "content": "<think></think>"})
            return msgs
        if family == "qwen3":
            msgs.append({"role": "assistant", "content": "<think>\n\n</think>\n\n"})
            return msgs
        if family == "gemma4":
            msgs.append({"role": "assistant", "content": "<|channel>thought\n<channel|>"})
            return msgs
        return msgs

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
            # Gemma 4 native thought channel tags: <|channel>thought ... <channel|>
            out = re.sub(r"<\|channel>thought.*?<channel\|>", "", out, flags=re.S | re.I)
            if "<|channel>thought" in out.lower() and "<channel|>" not in out.lower():
                out = re.sub(r"<\|channel>thought.*$", "", out, flags=re.S | re.I)
            if "<channel|>" in out.lower():
                out = out.rsplit("<channel|>", 1)[-1]
        return out.strip()

    def describe_image(self, data_url: str, prompt: str, max_tokens: int = 380) -> tuple:
        settings = self.get_settings()
        base_url = settings.get("base_url") or ""
        sel = settings.get("selected_model") or ""
        if not base_url or not data_url or not self.is_vision_model(sel):
            return False, ""
        payload = {
            "model": sel,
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
        is_gemma = self._is_gemma_family(sel)
        if is_gemma:
            payload["top_p"] = 0.90
            self._apply_sampling(payload, is_gemma=True, is_kobold=False)
        ok, data, code = self._http_json(base_url + "/chat/completions", method="POST", payload=payload, timeout=45.0)
        if not ok and code in (400, 422):
            p2 = self._compat_payload(payload, is_gemma, data)
            ok, data, _ = self._http_json(base_url + "/chat/completions", method="POST", payload=p2, timeout=45.0)
        if ok and isinstance(data, dict):
            choices = data.get("choices") or []
            if choices:
                msg_obj = choices[0].get("message") or {}
                txt = self._strip_thinking(str(msg_obj.get("content") or ""), hide_thinking=True)
                if txt and len(txt) >= 12:
                    self._log(f"Gorsel analiz edildi ({_clean_model_display(sel)}, {len(txt)} karakter).")
                    return True, txt
        return False, ""

    def _is_gemma_family(self, model_id: str, caps: dict = None) -> bool:
        ts = str((caps or {}).get("tmpl_style") or "").lower()
        if ts == "gemma4":
            return True
        ml = str(model_id or "").lower()
        return any(k in ml for k in ("gemma", "orion-26b", "orion_26b", "artemis-31b", "artemis_31b"))

    @staticmethod
    def _apply_sampling(payload, *, is_gemma, is_kobold, top_k=None, repeat_penalty=None, dry_boost=0.0):
        # Chat, utility and vision requests share the Gemma bounds, even at low temperature.
        temperature = payload["temperature"]
        top_p = payload["top_p"]
        try:
            raw_temp = float(temperature)
            if not math.isfinite(raw_temp):
                raw_temp = 0.72
        except (TypeError, ValueError, OverflowError):
            raw_temp = 0.72
        try:
            raw_top_p = float(top_p)
            if not math.isfinite(raw_top_p):
                raw_top_p = 0.90
        except (TypeError, ValueError, OverflowError):
            raw_top_p = 0.90
        eff_temp = float(max(0.0, min(2.0, raw_temp)))
        eff_top_p = float(max(0.05, min(1.0, raw_top_p)))
        # Gemma 4 / Q4_K_M Turkish coherence sweet spot: keep temperature smoothly bounded (<=0.84)
        # so 12B/26B MoE models stay expressive without hallucinating mangled Turkish suffixes or foreign tokens.
        if is_gemma and eff_temp > 0.82:
            eff_temp = min(0.84, round(0.82 + (eff_temp - 0.82) * 0.15, 2))
        elif is_kobold and eff_temp > 0.90:
            eff_temp = 0.90
        if is_gemma:
            eff_top_p = min(max(eff_top_p, 0.88), 0.92)

        payload.update(temperature=eff_temp, top_p=eff_top_p)
        try:
            tk = int(top_k) if top_k is not None else 0
        except (TypeError, ValueError, OverflowError):
            tk = 0
        if is_gemma:
            tk = 64 if tk <= 0 else max(tk, 50)
        elif is_kobold and tk <= 0:
            tk = 64
        if tk > 0:
            payload["top_k"] = tk

        # Turkish-morphology-safe anti-repetition stack for Colab (KoboldCpp / Gemma 4 / Qwen3+):
        # CRITICAL FOR TURKISH AGGLUTINATIVE SUFFIXES & 262K GEMMA VOCAB:
        # - min_p=0.10 on Gemma/Kobold prunes low-probability mangled/foreign subword tails cleanly
        # - dry_allowed_length=5 protects 3-4 subword Turkish agglutinative words & speaker prefixes (`Valeria:`)
        # - dry_sequence_breakers includes ".", ",", "!", "?" so Turkish punctuation/clauses never get penalized
        # - Gemma 4 keeps gentle DRY (0.30..0.75) + repeat_penalty (1.01..1.04) with ZERO stacked presence_penalty.
        # - Non-Gemma KoboldCpp models (e.g. Qwen3.8 / Mistral / Llama) keep DRY=0.0 on normal turns and
        #   repeat_penalty (1.00..1.03) so Turkish agglutinative suffixes stay intact; DRY activates gently on retry only.
        if is_gemma or eff_temp >= 0.45:
            payload["min_p"] = 0.10 if (is_kobold or is_gemma) else 0.08
            try:
                raw_boost = float(dry_boost) if dry_boost is not None else 0.0
                if not math.isfinite(raw_boost):
                    raw_boost = 0.0
            except (TypeError, ValueError, OverflowError):
                raw_boost = 0.0
            boost = max(0.0, min(0.5, raw_boost))
            if is_kobold or is_gemma:
                if is_gemma:
                    payload["dry_multiplier"] = round(min(0.75, 0.30 + boost * 1.15), 2)
                    payload["dry_allowed_length"] = 5
                    payload["rep_pen_range"] = 512
                else:
                    # Non-Gemma KoboldCpp (e.g. Qwen3.8 27B): disable DRY on normal turns so Turkish
                    # agglutinative suffixes never collapse into "inle"/"lele" loops; activate gently on retry only.
                    payload["dry_multiplier"] = round(min(0.45, boost * 0.90), 2) if boost > 0 else 0.0
                    payload["dry_allowed_length"] = 6
                    payload["rep_pen_range"] = 384
                payload["dry_base"] = 1.75
                payload["dry_penalty_last_n"] = 1024
                payload["dry_sequence_breakers"] = ["\n", ":", "\"", "*", ".", ",", "!", "?", "—", "…"]
            else:
                payload["presence_penalty"] = round(min(0.35, 0.12 + boost * 0.55), 2)

        try:
            rp = float(repeat_penalty)
            if not math.isfinite(rp):
                raise ValueError("non-finite repeat_penalty")
        except (TypeError, ValueError, OverflowError):
            rp = 1.01 if is_gemma else (1.02 if is_kobold else 0.0)
        if is_gemma or is_kobold or 1.0 <= rp <= 2.0:
            if is_gemma:
                rp = round(max(1.01, min(rp, 1.04)), 2)
            elif is_kobold:
                rp = round(max(1.00, min(rp if 1.0 <= rp <= 2.0 else 1.02, 1.03)), 2)
            elif rp >= 1.15 and "presence_penalty" not in payload:
                payload["presence_penalty"] = round(min(0.35, (rp - 1.0) * 0.7), 2)
            payload["repeat_penalty"] = rp

    @staticmethod
    def _compat_payload(payload, is_gemma, error):
        skip = {"reasoning_effort", "chat_template_kwargs", "continue_assistant_turn"}
        err_l = str(error).lower()
        # A template error does not mean the server rejected the sampling controls.
        # Keep sampling fields intact unless the server explicitly rejected them.
        if any(field in err_l for field in ("dry_", "min_p", "rep_pen_range")):
            skip.update(("min_p", "rep_pen_range", "presence_penalty", "frequency_penalty",
                         "dry_multiplier", "dry_base", "dry_allowed_length", "dry_penalty_last_n",
                         "dry_sequence_breakers"))
        if not is_gemma and any(field in err_l for field in ("top_k", "repeat_penalty")):
            skip.update(("top_k", "repeat_penalty"))
        return {k: v for k, v in payload.items() if k not in skip}

    def _single_completion(
        self,
        base_url: str,
        model_id: str,
        clean_msgs: list,
        gen_max: int,
        temperature: float,
        top_p: float,
        top_k,
        repeat_penalty,
        stops: list,
        timeout: float,
        hide_thinking: bool = True,
        use_stream: bool = True,
        caps: dict = None,
        force_prefill: bool = False,
        dry_boost: float = 0.0,
    ):
        caps = caps if isinstance(caps, dict) else self._probe_server_caps(base_url)
        is_kobold = bool(caps.get("is_kobold"))
        kcpp_jinja = bool(caps.get("jinja"))
        family = self._detect_think_family(model_id, caps)
        is_gemma = self._is_gemma_family(model_id, caps)

        send_msgs = clean_msgs
        used_native_prefill = False
        if hide_thinking and (force_prefill or (is_kobold and not kcpp_jinja and family)):
            # KoboldCpp without --jinja: replicate the model's exact official no-think template tokens
            # (e.g. Qwen4 'Reasoning effort is set to off.' + '<think></think>') so KoboldCpp does NOT
            # inject '(Reasoning budget exceeded)\nTime to respond now.' which makes Qwen4 leak planning text!
            use_fam = family or ("gemma4" if is_gemma else "qwen4")
            send_msgs = self._prepare_no_think_messages(clean_msgs, use_fam)
            used_native_prefill = True

        payload = {
            "model": model_id or "default",
            "messages": send_msgs,
            "max_tokens": gen_max,
            "temperature": temperature,
            "top_p": top_p,
            "stream": bool(use_stream),
        }
        if stops:
            payload["stop"] = stops[:4]
        self._apply_sampling(payload, is_gemma=is_gemma, is_kobold=is_kobold,
                             top_k=top_k, repeat_penalty=repeat_penalty, dry_boost=dry_boost)
        if hide_thinking:
            if used_native_prefill:
                # Keep the trailing '<think></think>' assistant message open on KoboldCpp AutoGuess
                payload["continue_assistant_turn"] = True
            elif kcpp_jinja or not is_kobold:
                # Native Jinja servers (KoboldCpp --jinja, llama-server, vLLM, Ollama):
                # send ONLY chat_template_kwargs.enable_thinking=False (never conflicting reasoning_effort="none",
                # which Qwen4's Jinja template rejects as unsupported/conflicting!).
                payload["chat_template_kwargs"] = {"enable_thinking": False}
            else:
                # Non-Qwen4/Qwen3/Gemma4 models on non-Jinja KoboldCpp: safe reasoning_effort="none" guard
                payload["reasoning_effort"] = "none"
                payload["chat_template_kwargs"] = {"enable_thinking": False}

        def _send(p_obj):
            if p_obj.get("stream"):
                return self._http_chat_stream(base_url + "/chat/completions", payload=p_obj, timeout=timeout)
            return self._http_json(base_url + "/chat/completions", method="POST", payload=p_obj, timeout=timeout)

        ok, data, code = _send(payload)
        last_payload = payload
        if not ok and code in (400, 422):
            p2 = self._compat_payload(payload, is_gemma, data)
            if len(p2) != len(payload):
                last_payload = p2
                ok, data, code = _send(p2)
        if not ok and use_stream and code in (400, 405, 422, 501):
            p3 = dict(last_payload)
            p3["stream"] = False
            last_payload = p3
            ok, data, code = self._http_json(base_url + "/chat/completions", method="POST", payload=p3, timeout=timeout)
        if ok and isinstance(data, dict):
            data["_meirchat_sampling"] = sampling_report(last_payload)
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
        dry_boost: float = 0.0,
    ) -> dict:
        settings = self.get_settings()
        base_url = settings.get("base_url") or ""
        if not base_url:
            return {"ok": False, "error": "Colab LLM tunel URL'si girilmemis. Notebook'u calistirip adresi kaydedin."}

        primary = (requested_model or "").strip()
        if primary.startswith("colab::"):
            primary = primary[len("colab::"):]
        if not primary or primary in ("default", "colab"):
            primary = settings.get("selected_model") or ""
        if not primary:
            loaded = self.fetch_models(force=False)
            if loaded:
                primary = loaded[0]["id"]

        cand_vision = self.is_vision_model(primary)
        clean_msgs_text = self._clean_messages(messages, allow_vision=False)
        cand_msgs = self._clean_messages(messages, allow_vision=True) if cand_vision else clean_msgs_text
        gen_max = max(32, min(int(max_tokens or settings.get("max_tokens") or 700), 8192))
        stops = [s for s in (stop_sequences or []) if isinstance(s, str) and s][:4]
        timeout = float(settings.get("timeout_seconds") or 180)

        t0 = time.time()
        caps = self._probe_server_caps(base_url)
        ok, data, code = self._single_completion(
            base_url, primary, cand_msgs, gen_max, temperature, top_p, top_k, repeat_penalty, stops, timeout,
            hide_thinking=hide_thinking, use_stream=True, caps=caps, dry_boost=dry_boost,
        )
        if not ok and cand_vision and code in (400, 404, 422):
            ok, data, code = self._single_completion(
                base_url, primary, clean_msgs_text, gen_max, temperature, top_p, top_k, repeat_penalty, stops, timeout,
                hide_thinking=hide_thinking, use_stream=True, caps=caps, dry_boost=dry_boost,
            )
        # If Colab restarted with a different model, refresh /models once and retry automatically
        if not ok and code in (400, 404):
            fresh = self.fetch_models(force=True)
            caps = self._probe_server_caps(base_url, force=True)
            if fresh and fresh[0]["id"].lower() != primary.lower():
                primary = fresh[0]["id"]
                ok, data, code = self._single_completion(
                    base_url, primary, clean_msgs_text, gen_max, temperature, top_p, top_k, repeat_penalty, stops, timeout,
                    hide_thinking=hide_thinking, use_stream=True, caps=caps, dry_boost=dry_boost,
                )

        def _extract_reply(resp_data):
            if not isinstance(resp_data, dict):
                return "", "", ""
            choices = resp_data.get("choices") or []
            if not choices:
                return "", "", ""
            msg_obj = choices[0].get("message") or {}
            raw_c = str(msg_obj.get("content") or "")
            raw_r = str(msg_obj.get("reasoning_content") or msg_obj.get("reasoning") or "")
            if not raw_c.strip() and not hide_thinking and raw_r.strip():
                raw_c = raw_r
            return raw_c, raw_r, self._strip_thinking(raw_c, hide_thinking=hide_thinking)

        if ok and isinstance(data, dict):
            raw_content, raw_reasoning, cleaned = _extract_reply(data)

            # Safety net: if an older server ignored chat_template_kwargs/reasoning_effort and spent
            # all max_tokens inside <think> / <|channel>thought / reasoning_content, retry once with native prefill!
            if not cleaned.strip() and hide_thinking and (
                "<think>" in raw_content.lower()
                or "<|channel>thought" in raw_content.lower()
                or raw_reasoning.strip()
            ):
                self._log(
                    f"Model dusunme blogunda token tuketti ({_clean_model_display(primary)}); dusunme atlanarak tekrar deneniyor...",
                    "warn",
                )
                ok2, data2, code2 = self._single_completion(
                    base_url, primary, clean_msgs_text, gen_max, temperature, top_p, top_k, repeat_penalty, stops, timeout,
                    hide_thinking=True, use_stream=True, caps=caps, force_prefill=True, dry_boost=dry_boost,
                )
                if ok2 and isinstance(data2, dict):
                    ok, data, code = ok2, data2, code2
                    raw_content, raw_reasoning, cleaned = _extract_reply(data)

            if cleaned.strip():
                dt = time.time() - t0
                used_model = str(data.get("model") or primary or "Colab LLM")
                usage = data.get("usage") or {}
                ctok = int(usage.get("completion_tokens") or 0)
                tps = round(ctok / max(0.01, dt), 1) if ctok > 0 else 0
                with self._lock:
                    self._connected = True
                    self._last_used_model = used_model
                    self._last_error = ""
                self._log(
                    f"Yanit uretildi: {_clean_model_display(used_model)} | {ctok} tok | {dt:.2f}s"
                    + (f" ({tps} tok/s)" if tps else "")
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
            if "<think>" in raw_content.lower() or raw_reasoning.strip():
                err_msg = "Model tum token limitini dusunme (thinking) blogunda tuketti. Ayarlardan 'Maks. Yanit Tokeni'ni artirin veya dusunmeyen bir model secin."
            else:
                err_msg = "Colab LLM bos yanit dondurdu."
        else:
            err_msg = self._extract_error(data, code)

        self._log(f"Uretim hatasi ({primary or 'default'}): {err_msg[:260]}", "error")
        return {"ok": False, "model": primary, "error": f"Colab LLM hatasi: {err_msg}"}

    def test_connection(self) -> dict:
        models = self.fetch_models(force=True)
        settings = self.get_settings()
        if not settings.get("base_url"):
            return {"ok": False, "error": "Once Colab tunel URL'sini girip kaydedin."}
        if not models and self._last_error:
            return {"ok": False, "error": f"Sunucuya erisilemedi: {self._last_error}"}
        target = settings.get("selected_model") or (models[0]["id"] if models else "default")
        res = self.complete_messages(
            messages=[
                {"role": "system", "content": "Kisa ve net Turkce yanit ver."},
                {"role": "user", "content": "Merhaba! Baglanti testi icin tek kisa cumleyle kendini tanit."},
            ],
            requested_model=target,
            max_tokens=120,
            temperature=0.4,
            hide_thinking=True,
        )
        if not res.get("ok"):
            return {
                "ok": False,
                "model": target,
                "chat_models_count": len(models),
                "total_models_count": len(models),
                "error": res.get("error") or "Colab LLM testi basarisiz.",
            }
        usage = res.get("usage") or {}
        return {
            "ok": True,
            "model": _clean_model_display(res.get("model") or target),
            "reply": res.get("content") or "",
            "latency_ms": res.get("latency_ms", 0),
            "completion_tokens": int(usage.get("completion_tokens") or 0),
            "tokens_per_sec": res.get("tokens_per_sec", 0),
            "chat_models_count": len(models),
            "total_models_count": len(models),
        }
