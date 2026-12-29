from generation_params import sampling_report
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

DEFAULT_HORDE_SETTINGS = {
    "api_key": "0000000000",
    "base_url": "https://aihorde.net/api/v2",
    "selected_model": "koboldcpp/gemma-4-31B-it-heretic",
    "auto_fallback": True,
    "fallback_models": [
        "Qwen/Qwen3.8-Flash-Next",
        "Qwen/Qwen4-35B-A3B",
        "koboldcpp/Qwen3.5-35B-A3B-heretic-v2",
        "koboldcpp/Rocinante-X-12B",
        "koboldcpp/gemma-4-E4B-it",
    ],
    "max_context_length": 8192,
    "max_length": 480,
    "trusted_workers": False,
    "slow_workers": True,
    "timeout_seconds": 120,
}


class AIHordeBridge:
    def __init__(self, get_store_fn, save_store_fn, log_fn=None):
        self._get_store = get_store_fn
        self._save_store = save_store_fn
        self._external_log = log_fn
        self._lock = threading.RLock()
        self._models_cache = []
        self._models_cache_ts = 0.0
        self._user_cache = None
        self._user_cache_ts = 0.0
        self._last_used_model = ""
        self._last_error = ""
        self._logs = []
        self._active_jobs = set()
        self._stop_epoch = 0

        # Ensure initial AI Horde settings exist cleanly (do not override active provider if already set)
        store = self._get_store()
        if "aihorde_settings" not in store:
            store["aihorde_settings"] = dict(DEFAULT_HORDE_SETTINGS)
            self._save_store()

    def _log(self, msg: str, level: str = "info"):
        ts = time.strftime("%H:%M:%S")
        entry = {"time": ts, "level": level, "message": f"[AI Horde] {msg}"}
        with self._lock:
            self._logs.append(entry)
            if len(self._logs) > 50:
                self._logs = self._logs[-50:]
            if level == "error":
                self._last_error = str(msg)
        if self._external_log:
            try:
                self._external_log(f"[AI Horde] {msg}", level)
                return
            except Exception:
                pass
        print(f"[AIHorde:{level.upper()}] {msg}", flush=True)

    def get_settings(self) -> dict:
        store = self._get_store()
        saved = store.get("aihorde_settings")
        out = dict(DEFAULT_HORDE_SETTINGS)
        if isinstance(saved, dict):
            out.update({k: v for k, v in saved.items() if v is not None})
        out["base_url"] = str(out.get("base_url") or "https://aihorde.net/api/v2").rstrip("/")
        saved_k = str(out.get("api_key") or "").strip()
        env_k = str(os.environ.get("AIHORDE_API_KEY") or "").strip()
        out["api_key"] = (saved_k if saved_k and saved_k != "0000000000" else env_k) or "0000000000"
        out["selected_model"] = str(out.get("selected_model") or "koboldcpp/gemma-4-31B-it-heretic").strip()
        if not isinstance(out.get("fallback_models"), list):
            out["fallback_models"] = list(DEFAULT_HORDE_SETTINGS["fallback_models"])
        return out

    def update_settings(self, patch: dict) -> dict:
        store = self._get_store()
        cur = self.get_settings()
        old_key = cur.get("api_key")
        if isinstance(patch, dict):
            for k, v in patch.items():
                if k in DEFAULT_HORDE_SETTINGS and v is not None:
                    cur[k] = v
        cur["base_url"] = str(cur.get("base_url") or "https://aihorde.net/api/v2").rstrip("/")
        cur["api_key"] = str(cur.get("api_key") or "").strip() or "0000000000"
        cur["selected_model"] = str(cur.get("selected_model") or "koboldcpp/gemma-4-31B-it-heretic").strip()
        try:
            cur["max_context_length"] = max(1024, min(131072, int(cur.get("max_context_length") or 8192)))
        except Exception:
            cur["max_context_length"] = 8192
        try:
            cur["max_length"] = max(32, min(1024, int(cur.get("max_length") or 480)))
        except Exception:
            cur["max_length"] = 480
        try:
            cur["timeout_seconds"] = max(20, min(300, int(cur.get("timeout_seconds") or 120)))
        except Exception:
            cur["timeout_seconds"] = 120
        store["aihorde_settings"] = cur
        self._save_store()
        if cur["api_key"] != old_key:
            self._user_cache_ts = 0.0
        self._log(f"Ayarlar kaydedildi (Model: {cur['selected_model']}).")
        return cur

    def _headers(self, api_key: str = None) -> dict:
        key = api_key if api_key is not None else self.get_settings()["api_key"]
        return {
            "apikey": key or "0000000000",
            "Client-Agent": "Meirchat:1.0:local",
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "Meirchat/1.0",
        }

    def _http_json(self, path: str, method: str = "GET", payload: dict = None, timeout: float = 20.0, api_key: str = None):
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
                    err_obj = {"message": err_raw}
            except Exception:
                err_obj = {"message": str(e)}
            return False, err_obj, e.code
        except Exception as e:
            return False, {"message": str(e)}, 0

    def fetch_user_info(self, force: bool = False) -> dict:
        now = time.time()
        with self._lock:
            if not force and self._user_cache is not None and (now - self._user_cache_ts) < 60.0:
                return dict(self._user_cache)
        settings = self.get_settings()
        if not settings["api_key"] or settings["api_key"] == "0000000000":
            info = {"valid": False, "anonymous": True, "username": "Anonim (0000000000)", "kudos": 0}
            with self._lock:
                self._user_cache = info
                self._user_cache_ts = now
            return dict(info)
        ok, data, code = self._http_json("/find_user", method="GET", timeout=10.0)
        if ok and isinstance(data, dict) and data.get("username"):
            info = {
                "valid": True,
                "anonymous": False,
                "id": data.get("id"),
                "username": data.get("username"),
                "kudos": float(data.get("kudos") or 0),
                "trusted": bool(data.get("trusted", False)),
            }
        else:
            msg = data.get("message") if isinstance(data, dict) else str(data)
            info = {"valid": False, "anonymous": False, "username": "", "kudos": 0, "error": f"HTTP {code}: {msg}"}
        with self._lock:
            self._user_cache = info
            self._user_cache_ts = time.time()
        return dict(info)

    def fetch_models(self, force: bool = False) -> list:
        now = time.time()
        with self._lock:
            if not force and self._models_cache and (now - self._models_cache_ts) < 40.0:
                return list(self._models_cache)

        ok_m, m_list, _ = self._http_json("/status/models?type=text&model_state=all", method="GET", timeout=12.0)
        ok_w, w_list, _ = self._http_json("/workers?type=text", method="GET", timeout=12.0)

        by_name = {}
        if ok_m and isinstance(m_list, list):
            for item in m_list:
                if not isinstance(item, dict):
                    continue
                name = str(item.get("name") or "").strip()
                if not name or name.endswith("/"):
                    continue
                by_name[name] = {
                    "name": name,
                    "workers": int(item.get("count") or 0),
                    "maint_workers": 0,
                    "queued": float(item.get("queued") or 0),
                    "eta": int(item.get("eta") or 0),
                    "performance": float(item.get("performance") or 0),
                    "max_context_length": 8192,
                    "max_length": 512,
                    "online": int(item.get("count") or 0) > 0,
                    "maintenance_only": False,
                }

        if ok_w and isinstance(w_list, list):
            for w in w_list:
                if not isinstance(w, dict):
                    continue
                w_ctx = int(w.get("max_context_length") or 8192)
                w_len = int(w.get("max_length") or 512)
                is_maint = bool(w.get("maintenance_mode")) or not bool(w.get("online", True))
                for raw_mn in (w.get("models") or []):
                    mn = str(raw_mn or "").strip()
                    if not mn or mn.endswith("/"):
                        continue
                    ent = by_name.get(mn)
                    if ent is None:
                        ent = {
                            "name": mn,
                            "workers": 0,
                            "maint_workers": 0,
                            "queued": 0.0,
                            "eta": 0,
                            "performance": 0.0,
                            "max_context_length": w_ctx,
                            "max_length": w_len,
                            "online": False,
                            "maintenance_only": True,
                        }
                        by_name[mn] = ent
                    else:
                        ent["max_context_length"] = max(ent["max_context_length"], w_ctx)
                        ent["max_length"] = max(ent["max_length"], w_len)
                    if is_maint:
                        ent["maint_workers"] += 1
                    elif ent["workers"] == 0:
                        ent["workers"] = 1
                        ent["online"] = True
                        ent["maintenance_only"] = False

        # Ensure selected_model is always visible in the list even if temporarily offline
        sel = self.get_settings()["selected_model"]
        if sel and sel not in by_name:
            by_name[sel] = {
                "name": sel,
                "workers": 0,
                "maint_workers": 0,
                "queued": 0.0,
                "eta": 0,
                "performance": 0.0,
                "max_context_length": 32768,
                "max_length": 2048,
                "online": False,
                "maintenance_only": False,
            }

        for ent in by_name.values():
            ent["online"] = ent["workers"] > 0
            ent["maintenance_only"] = (ent["workers"] == 0 and ent["maint_workers"] > 0)

        sel_l = (sel or "").lower()
        result = sorted(
            by_name.values(),
            key=lambda x: (
                0 if x["name"].lower() == sel_l else 1,
                0 if x["online"] else 1,
                -x["workers"],
                x["eta"],
                x["name"].lower(),
            ),
        )
        if result:
            with self._lock:
                self._models_cache = result
                self._models_cache_ts = time.time()
        return result

    def cancel_active_jobs(self):
        """Immediately cancel any in-flight AI Horde async generation jobs when switching away."""
        with self._lock:
            self._stop_epoch += 1
            jobs = list(self._active_jobs)
            self._active_jobs.clear()
        if jobs:
            self._log(f"AI Horde durduruldu ({len(jobs)} bekleyen is iptal ediliyor).")
            def _cancel_bg(jids):
                for jid in jids:
                    try:
                        self._http_json(f"/generate/text/status/{jid}", method="DELETE", timeout=5.0)
                    except Exception:
                        pass
            threading.Thread(target=_cancel_bg, args=(jobs,), daemon=True).start()

    def get_status(self, force_refresh: bool = False, cached_only: bool = False) -> dict:
        settings = self.get_settings()
        if cached_only and not force_refresh:
            with self._lock:
                user = dict(self._user_cache) if isinstance(self._user_cache, dict) else {"valid": False, "username": "", "kudos": 0}
                models = list(self._models_cache)
        else:
            user = self.fetch_user_info(force=force_refresh)
            models = self.fetch_models(force=force_refresh)
        sel = settings["selected_model"]
        sel_obj = next((m for m in models if m["name"].lower() == sel.lower()), None)
        online_count = sum(1 for m in models if m.get("online"))
        with self._lock:
            logs_copy = list(self._logs[-25:])
            last_used = self._last_used_model
            last_err = self._last_error
        return {
            "connected": bool(user.get("valid") or online_count > 0),
            "user": user,
            "selected_model": sel,
            "selected_model_status": sel_obj,
            "last_used_model": last_used,
            "online_models_count": online_count,
            "total_models_count": len(models),
            "models": models,
            "settings": settings,
            "last_error": last_err,
            "logs": logs_copy,
        }

    # ---------- Prompt Formatter for AI Horde Text Completion Workers ----------

    def _detect_template_family(self, model_name: str) -> str:
        ml = (model_name or "").lower()
        if "gemma" in ml:
            return "gemma"
        if any(k in ml for k in ("llama-3", "llama3", "l3-", "stheno")):
            return "llama3"
        if "mistral" in ml and "nemo" not in ml and "qwen" not in ml:
            return "mistral"
        return "chatml"

    def _is_thinking_horde_model(self, model_name: str) -> bool:
        ml = (model_name or "").lower()
        return any(k in ml for k in ("qwen3", "qwen4", "deepseek", "think", "-r1", "qwq"))

    def format_messages_to_prompt(self, messages: list, model_name: str, hide_thinking: bool = True):
        """Convert OpenAI-style messages into a raw prompt string + template stop sequences."""
        family = self._detect_template_family(model_name)
        is_think = self._is_thinking_horde_model(model_name)

        def _msg_text(c) -> str:
            if isinstance(c, str):
                return c
            if isinstance(c, list):
                return "\n".join(str(p.get("text") or "") for p in c if isinstance(p, dict) and p.get("type") == "text")
            return str(c or "")

        # Drop any trailing synthetic assistant prefill added by LM Studio helper; we add template prefill cleanly here
        clean_msgs = []
        for m in (messages or []):
            if not isinstance(m, dict):
                continue
            role = m.get("role") or "user"
            txt = _msg_text(m.get("content"))
            if role == "assistant" and txt.strip() == "<think>\n</think>":
                continue
            clean_msgs.append({"role": role, "content": txt})

        if family == "gemma":
            sys_txt = ""
            parts = []
            for m in clean_msgs:
                if m["role"] == "system":
                    sys_txt = (sys_txt + "\n\n" + m["content"]).strip() if sys_txt else m["content"].strip()
                elif m["role"] == "user":
                    body = (sys_txt + "\n\n" + m["content"]).strip() if (sys_txt and not parts) else m["content"]
                    parts.append(f"<start_of_turn>user\n{body}<end_of_turn>\n")
                    sys_txt = ""
                else:
                    parts.append(f"<start_of_turn>model\n{m['content']}<end_of_turn>\n")
            if sys_txt:
                parts.insert(0, f"<start_of_turn>user\n{sys_txt}<end_of_turn>\n")
            parts.append("<start_of_turn>model\n")
            return "".join(parts), ["<end_of_turn>", "<start_of_turn>"]

        if family == "llama3":
            parts = []
            for m in clean_msgs:
                r = m["role"]
                parts.append(f"<|start_header_id|>{r}<|end_header_id|>\n\n{m['content']}<|eot_id|>")
            parts.append("<|start_header_id|>assistant<|end_header_id|>\n\n")
            return "".join(parts), ["<|eot_id|>", "<|start_header_id|>"]

        if family == "mistral":
            sys_txt = ""
            parts = []
            for m in clean_msgs:
                if m["role"] == "system":
                    sys_txt = (sys_txt + "\n\n" + m["content"]).strip() if sys_txt else m["content"].strip()
                elif m["role"] == "user":
                    body = (sys_txt + "\n\n" + m["content"]).strip() if (sys_txt and not parts) else m["content"]
                    parts.append(f"[INST] {body} [/INST]")
                    sys_txt = ""
                else:
                    parts.append(f" {m['content']}</s>")
            if sys_txt:
                parts.insert(0, f"[INST] {sys_txt} [/INST]")
            elif not parts or not parts[-1].endswith("[/INST]"):
                parts.append("[INST] Devam et. [/INST]")
            return "".join(parts), ["</s>", "[INST]"]

        # Default: ChatML (works for Qwen3.8-27B, Qwen3.8-Flash-Next, Qwen3.6/3.5, Skyfall, Rocinante, etc.)
        parts = []
        for m in clean_msgs:
            r = m["role"]
            parts.append(f"<|im_start|>{r}\n{m['content']}<|im_end|>\n")
        if hide_thinking and is_think:
            parts.append("<|im_start|>assistant\n<think>\n</think>\n")
        else:
            parts.append("<|im_start|>assistant\n")
        return "".join(parts), ["<|im_end|>", "<|im_start|>"]

    def _resolve_model_candidates(self, requested_model: str = None) -> tuple:
        """Build priority list of AI Horde models to pass in `models: [...]`.
        Returns (models_list, primary_model, using_fallback_hint)."""
        settings = self.get_settings()
        primary = (requested_model or "").strip()
        if not primary or primary in ("default", "aihorde"):
            primary = settings["selected_model"]
        if primary.startswith("horde::"):
            primary = primary[len("horde::"):]

        online_models = self.fetch_models(force=False)
        online_set = {m["name"] for m in online_models if m.get("online")}

        # Case-insensitive exact match resolution against online models
        online_by_lower = {m["name"].lower(): m["name"] for m in online_models if m.get("online")}
        if primary.lower() in online_by_lower:
            primary = online_by_lower[primary.lower()]

        candidates = [primary]
        used_fallback = False
        if settings.get("auto_fallback", True) and primary not in online_set:
            used_fallback = True
            for fb in (settings.get("fallback_models") or []):
                fb_name = online_by_lower.get(str(fb).lower())
                if fb_name and fb_name not in candidates:
                    candidates.append(fb_name)
            # If none of configured fallbacks are online, append top 2 online Qwen/large RP models
            if len(candidates) == 1 and online_models:
                for m in online_models:
                    if m.get("online") and m["name"] not in candidates:
                        candidates.append(m["name"])
                        if len(candidates) >= 3:
                            break
        return candidates, primary, used_fallback

    def complete_messages(
        self,
        messages: list,
        requested_model: str = None,
        max_tokens: int = None,
        temperature: float = 0.75,
        top_p: float = 0.9,
        top_k: int = 40,
        rep_pen: float = 1.04,
        stop_sequences: list = None,
        hide_thinking: bool = True,
    ) -> dict:
        settings = self.get_settings()
        models_list, primary, fb_hint = self._resolve_model_candidates(requested_model)
        # Format prompt using the template of the first online candidate (or primary)
        tmpl_model = models_list[1] if (fb_hint and len(models_list) > 1) else primary
        prompt, tmpl_stops = self.format_messages_to_prompt(messages, tmpl_model, hide_thinking=hide_thinking)

        all_stops = list(tmpl_stops)
        for s in (stop_sequences or []):
            if s and s not in all_stops:
                all_stops.append(s)

        ctx_len = int(settings.get("max_context_length") or 8192)
        gen_len = int(max_tokens or settings.get("max_length") or 480)
        gen_len = max(32, min(gen_len, 1024))

        is_gemma = "gemma" in (tmpl_model or primary or "").lower()
        eff_temp = float(temperature)
        eff_top_p = float(top_p)
        eff_top_k = int(top_k) if top_k is not None else 0
        eff_rp = float(rep_pen)
        if is_gemma:
            if eff_temp > 0.82:
                eff_temp = min(0.84, round(0.82 + (eff_temp - 0.82) * 0.15, 2))
            eff_top_p = min(max(eff_top_p, 0.88), 0.92)
            eff_top_k = 64 if eff_top_k <= 0 else max(eff_top_k, 50)
            eff_rp = round(max(1.01, min(eff_rp, 1.04)), 2)

        payload = {
            "prompt": prompt,
            "models": models_list,
            "params": {
                "max_context_length": ctx_len,
                "max_length": gen_len,
                "temperature": eff_temp,
                "top_p": eff_top_p,
                "top_k": eff_top_k,
                "rep_pen": eff_rp,
                "stop_sequence": all_stops[:12],
            },
            "trusted_workers": bool(settings.get("trusted_workers", False)),
            "slow_workers": bool(settings.get("slow_workers", True)),
        }

        t0 = time.time()
        ok_sub, sub_data, code = self._http_json("/generate/text/async", method="POST", payload=payload, timeout=25.0)

        # Graceful step-down if kudos / context validation fails on a 0-kudos key
        if not ok_sub and code in (400, 403):
            err_s = str(sub_data)
            if any(k in err_s.lower() for k in ("kudos", "context", "max_length", "limit")):
                payload["params"]["max_context_length"] = min(ctx_len, 4096)
                payload["params"]["max_length"] = min(gen_len, 360)
                ok_sub, sub_data, code = self._http_json("/generate/text/async", method="POST", payload=payload, timeout=25.0)

        if not ok_sub or not isinstance(sub_data, dict) or not sub_data.get("id"):
            msg = sub_data.get("message") if isinstance(sub_data, dict) else str(sub_data)
            if code == 400 and "no workers" in str(msg).lower():
                err_txt = f"AI Horde uzerinde '{primary}' icin su an aktif worker yok (bakimda olabilir). Yedek model (Fallback) acik degilse acin veya baska model secin."
            else:
                err_txt = f"AI Horde istek hatasi (HTTP {code}): {msg}"
            self._log(err_txt, "error")
            return {"ok": False, "error": err_txt}

        job_id = sub_data["id"]
        with self._lock:
            my_epoch = self._stop_epoch
            self._active_jobs.add(job_id)
        timeout_s = float(settings.get("timeout_seconds") or 120)
        deadline = t0 + timeout_s

        try:
            while time.time() < deadline:
                with self._lock:
                    if my_epoch != self._stop_epoch:
                        return {"ok": False, "error": "AI Horde durduruldu (baska bir motor etkinlestirildi)."}
                time.sleep(1.3)
                with self._lock:
                    if my_epoch != self._stop_epoch:
                        return {"ok": False, "error": "AI Horde durduruldu (baska bir motor etkinlestirildi)."}
                ok_st, st, st_code = self._http_json(f"/generate/text/status/{job_id}", method="GET", timeout=15.0)
                if not ok_st or not isinstance(st, dict):
                    if st_code == 404:
                        return {"ok": False, "error": "AI Horde gorevi zaman asimina ugradi veya iptal edildi."}
                    continue
                if st.get("faulted"):
                    err_txt = "AI Horde worker uretim sirasinda hata verdi (faulted). Tekrar deneyin."
                    self._log(err_txt, "error")
                    return {"ok": False, "error": err_txt}
                if st.get("is_possible") is False:
                    err_txt = f"AI Horde uzerinde secilen model ({', '.join(models_list)}) icin su an uygun worker bulunamadi."
                    self._log(err_txt, "error")
                    return {"ok": False, "error": err_txt}
                if st.get("done"):
                    gens = st.get("generations") or []
                    if not gens:
                        return {"ok": False, "error": "AI Horde bos yanit dondurdu."}
                    g0 = gens[0]
                    text = str(g0.get("text") or "")
                    used_model = str(g0.get("model") or primary)
                    worker_name = str(g0.get("worker_name") or "")
                    # Strip any stray template end tokens & hidden reasoning blocks
                    for tok in ("<|im_end|>", "<|im_start|>", "<end_of_turn>", "<|eot_id|>"):
                        text = text.replace(tok, "")
                    if hide_thinking and text:
                        text = re.sub(r"<think>.*?</think>", "", text, flags=re.S | re.I)
                        text = re.sub(r"<thought>.*?</thought>", "", text, flags=re.S | re.I)
                        if "</think>" in text.lower():
                            text = re.split(r"</think>", text, maxsplit=1, flags=re.I)[-1]
                        elif "<think>" in text.lower():
                            before = re.split(r"<think>", text, maxsplit=1, flags=re.I)[0].strip()
                            if len(before) >= 20:
                                text = before
                    dt = time.time() - t0
                    with self._lock:
                        self._last_used_model = used_model
                    self._log(f"Yanit uretildi: {used_model} ({worker_name}) | {dt:.1f}s")
                    return {
                        "ok": True,
                        "content": text.strip(),
                        "sampling": sampling_report(payload["params"]),
                        "model": used_model,
                        "worker_name": worker_name,
                        "latency_ms": int(dt * 1000),
                        "kudos": st.get("kudos"),
                    }

            # Cancel timed-out job politely
            try:
                self._http_json(f"/generate/text/status/{job_id}", method="DELETE", timeout=5.0)
            except Exception:
                pass
            err_txt = f"AI Horde {int(timeout_s)} saniye icinde yanit veremedi (kuyruk yogun olabilir)."
            self._log(err_txt, "error")
            return {"ok": False, "error": err_txt}
        finally:
            with self._lock:
                self._active_jobs.discard(job_id)

    def test_connection(self) -> dict:
        t0 = time.time()
        user = self.fetch_user_info(force=True)
        models = self.fetch_models(force=True)
        res = self.complete_messages(
            messages=[
                {"role": "system", "content": "Kisa ve net Turkce yanit ver."},
                {"role": "user", "content": "Merhaba! Baglantinin calistigini tek kisa cumleyle onayla."},
            ],
            max_tokens=80,
            temperature=0.4,
            hide_thinking=True,
        )
        if not res.get("ok"):
            return {
                "ok": False,
                "user": user,
                "error": res.get("error") or "Test basarisiz.",
                "latency_ms": int((time.time() - t0) * 1000),
            }
        # Strip any residual <think>...</think>
        reply = re.sub(r"<think>.*?</think>", "", res.get("content") or "", flags=re.S | re.I).strip()
        return {
            "ok": True,
            "user": user,
            "model": res.get("model"),
            "worker_name": res.get("worker_name"),
            "reply": reply or "(Bos yanit)",
            "latency_ms": res.get("latency_ms"),
            "online_models": sum(1 for m in models if m.get("online")),
        }
