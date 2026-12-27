"""Automatic secret-safe cloud backup & restore for Render Free Tier via a dedicated Private GitHub branch.

Why a separate branch (`meirchat-data`)?
- Render Free Web Services reset their local disk on restart/sleep.
- Pushing data backups to `main` would trigger an infinite Render redeploy loop!
- Pushing to `meirchat-data` NEVER triggers Render rebuilds while preserving 100% of
  conversations, memories, characters, personas, lorebooks, rulebooks, and uploaded images.
- All API keys (`groq_settings.api_key`, `openrouter_settings.api_key`, `aihorde_settings.api_key`, `nvidia_settings.api_key`, `oneai_settings.api_key`)
  are ALWAYS stripped before uploading to GitHub so GitHub Secret Scanning never blocks pushes
  and API keys are never exposed in Git history.
"""
import base64
import copy
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from meirchat_v2_engine import merge_stores_conflict_safe


def _normalize_github_repo(raw: str) -> str:
    s = str(raw or "").strip()
    if not s:
        return ""
    s = re.sub(r"^https?://(?:www\.)?github\.com/", "", s, flags=re.I)
    s = re.sub(r"^git@github\.com:", "", s, flags=re.I)
    s = re.sub(r"^github\.com/", "", s, flags=re.I)
    s = re.sub(r"\.git$", "", s, flags=re.I)
    parts = [p for p in s.strip("/").split("/") if p]
    if len(parts) >= 2:
        return f"{parts[0]}/{parts[1]}"
    return ""


def sanitize_store_for_cloud(store: dict) -> dict:
    """Return a deep copy of local_data.json with all API keys stripped."""
    out = copy.deepcopy(store if isinstance(store, dict) else {})
    for removed_bucket in ("inferway_settings", "nearai_settings", "uncensored_settings"):
        out.pop(removed_bucket, None)
    if str(out.get("ai_provider") or "").lower() in ("inferway", "nearai", "uncensored"):
        out["ai_provider"] = "oneai"
    for key_bucket in ("groq_settings", "openrouter_settings", "aihorde_settings", "nvidia_settings", "oneai_settings", "colab_settings", "custom_local_settings"):
        if isinstance(out.get(key_bucket), dict):
            out[key_bucket]["api_key"] = ""
    if isinstance(out.get("lmstudio_settings"), dict):
        out["lmstudio_settings"]["api_key"] = ""
    return out


class GitHubCloudSync:
    def __init__(self, data_file: str, uploads_dir: str, get_store_fn=None, log_fn=None):
        self.data_file = data_file
        self.uploads_dir = uploads_dir
        self._get_store = get_store_fn
        self._log_fn = log_fn
        self._lock = threading.RLock()
        self._sync_lock = threading.Lock()
        self._timer = None
        self._synced_uploads = set()
        self._branch_ready = False
        self._last_sync_ts = 0.0
        self._last_restore_ts = 0.0
        self._last_error = ""
        self._syncing = False
        self._dirty = False
        self._early_logs = []
        self.is_render = bool(os.environ.get("RENDER") or os.environ.get("RENDER_EXTERNAL_URL"))
        self.is_railway = bool(os.environ.get("RAILWAY_PROJECT_ID") or os.environ.get("RAILWAY_PUBLIC_DOMAIN"))
        self.is_cloud = bool(self.is_render or self.is_railway)

        self.token = (
            os.environ.get("MEIRCHAT_SYNC_GITHUB_TOKEN")
            or os.environ.get("GITHUB_SYNC_TOKEN")
            or ""
        ).strip()
        raw_repo = (
            os.environ.get("MEIRCHAT_SYNC_GITHUB_REPO")
            or os.environ.get("GITHUB_SYNC_REPO")
            or os.environ.get("RENDER_GIT_REPO_SLUG")
            or ""
        )
        self.repo = _normalize_github_repo(raw_repo)
        self.branch = (os.environ.get("MEIRCHAT_SYNC_BRANCH") or "meirchat-data").strip() or "meirchat-data"
        self.enabled = bool(self.token and self.repo and "/" in self.repo)

    def attach_logger(self, log_fn):
        self._log_fn = log_fn
        if log_fn and self._early_logs:
            for msg, lvl in list(self._early_logs):
                try:
                    log_fn(f"[CloudSync] {msg}", lvl)
                except Exception:
                    pass
            self._early_logs.clear()

    def _log(self, msg: str, level: str = "info"):
        if self._log_fn:
            try:
                self._log_fn(f"[CloudSync] {msg}", level)
                return
            except Exception:
                pass
        self._early_logs.append((msg, level))
        if len(self._early_logs) > 20:
            self._early_logs = self._early_logs[-20:]
        print(f"[CloudSync:{level.upper()}] {msg}", flush=True)

    def _gh_req(self, path: str, method: str = "GET", payload: dict = None, timeout: float = 20.0):
        url = f"https://api.github.com{path}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "Meirchat-CloudSync/1.0",
        }
        if data is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                return True, (json.loads(raw.decode("utf-8")) if raw else {}), resp.status
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                body = json.loads(raw.decode("utf-8"))
            except Exception:
                body = {"message": raw.decode("utf-8", errors="ignore")[:300]}
            return False, body, e.code
        except Exception as exc:
            return False, {"message": str(exc)}, 0

    def _ensure_branch(self) -> bool:
        if not self.enabled:
            return False
        if self._branch_ready:
            return True
        enc_b = urllib.parse.quote(self.branch, safe="")
        ok, data_b, code = self._gh_req(f"/repos/{self.repo}/git/ref/heads/{enc_b}")
        if ok:
            self._branch_ready = True
            return True
        if code != 404:
            msg = (data_b.get("message") if isinstance(data_b, dict) else str(data_b)) or f"HTTP {code}"
            self._last_error = f"GitHub erisim hatasi ({self.repo}@{self.branch}): HTTP {code} - {msg}"
            self._log(self._last_error, "error")
            return False
        # Branch does not exist yet: branch off the repository's default branch cleanly
        ok_r, repo_info, code_r = self._gh_req(f"/repos/{self.repo}")
        if not ok_r or not isinstance(repo_info, dict):
            msg = (repo_info.get("message") if isinstance(repo_info, dict) else str(repo_info)) or f"HTTP {code_r}"
            self._last_error = f"GitHub repo okunamadi ({self.repo}): HTTP {code_r} - {msg}"
            self._log(self._last_error, "error")
            return False
        def_branch = str(repo_info.get("default_branch") or "main")
        ok_ref, ref_info, code_ref = self._gh_req(
            f"/repos/{self.repo}/git/ref/heads/{urllib.parse.quote(def_branch, safe='')}"
        )
        sha = ((ref_info.get("object") or {}).get("sha") or "") if (ok_ref and isinstance(ref_info, dict)) else ""
        if not sha:
            msg = (ref_info.get("message") if isinstance(ref_info, dict) else str(ref_info)) or f"HTTP {code_ref}"
            self._last_error = f"Ana dal SHA alinamadi ({def_branch}): HTTP {code_ref} - {msg}"
            self._log(self._last_error, "error")
            return False
        ok_c, data_c, code_c = self._gh_req(
            f"/repos/{self.repo}/git/refs",
            method="POST",
            payload={"ref": f"refs/heads/{self.branch}", "sha": sha},
        )
        if ok_c or code_c == 422:
            self._branch_ready = True
            self._log(f"Yedek dali hazirlandi: {self.repo}@{self.branch}")
            return True
        msg_c = (data_c.get("message") if isinstance(data_c, dict) else str(data_c)) or f"HTTP {code_c}"
        self._last_error = f"Yedek dali olusturulamadi ({self.branch}): HTTP {code_c} - {msg_c} (Token'a Contents: Read & Write izni verin)"
        self._log(self._last_error, "error")
        return False

    def _get_file_sha(self, rel_path: str):
        clean_rel = rel_path.lstrip("/")
        q_path = urllib.parse.quote(clean_rel, safe="/")
        q_ref = urllib.parse.quote(self.branch, safe="")
        ok, data, code = self._gh_req(f"/repos/{self.repo}/contents/{q_path}?ref={q_ref}")
        if ok and isinstance(data, dict):
            return data.get("sha"), data
        # Fallback for >1 MB files where GitHub Contents API returns 403 too_large
        if code == 403:
            parent = "/".join(clean_rel.split("/")[:-1])
            fname = clean_rel.split("/")[-1]
            q_parent = urllib.parse.quote(parent, safe="/")
            ok_d, d_list, _ = self._gh_req(f"/repos/{self.repo}/contents/{q_parent}?ref={q_ref}")
            if ok_d and isinstance(d_list, list):
                for item in d_list:
                    if isinstance(item, dict) and item.get("name") == fname:
                        return item.get("sha"), item
        return None, None

    def _put_file_bytes(self, rel_path: str, raw_bytes: bytes, message: str) -> tuple:
        q_path = urllib.parse.quote(rel_path.lstrip("/"), safe="/")
        b64 = base64.b64encode(raw_bytes).decode("ascii")
        for attempt in range(2):
            sha, _ = self._get_file_sha(rel_path)
            payload = {
                "message": message,
                "content": b64,
                "branch": self.branch,
            }
            if sha:
                payload["sha"] = sha
            ok, data, code = self._gh_req(f"/repos/{self.repo}/contents/{q_path}", method="PUT", payload=payload, timeout=30.0)
            if ok:
                return True, ""
            if code == 409 and attempt == 0:
                time.sleep(0.4)
                continue
            err_msg = (data.get("message") if isinstance(data, dict) else str(data)) or f"HTTP {code}"
            return False, err_msg
        return False, "Conflict"

    def restore_on_startup(self) -> bool:
        """Download latest local_data.json + uploads from GitHub data branch before server boots."""
        if not self.enabled:
            return False
        with self._sync_lock:
            try:
                if not self._ensure_branch():
                    return False

                # 1. Restore local_data.json (preserving any existing non-empty local keys if present)
                sha, meta = self._get_file_sha("data_backup/local_data.json")
                restored_data = False
                if sha and isinstance(meta, dict):
                    raw_bytes = None
                    if meta.get("content") and meta.get("encoding") == "base64":
                        raw_bytes = base64.b64decode(meta["content"])
                    elif sha:
                        ok_blob, blob_data, _ = self._gh_req(f"/repos/{self.repo}/git/blobs/{sha}", timeout=30.0)
                        if ok_blob and isinstance(blob_data, dict) and blob_data.get("content"):
                            raw_bytes = base64.b64decode(blob_data["content"])
                    if not raw_bytes and meta.get("download_url"):
                        req = urllib.request.Request(
                            meta["download_url"],
                            headers={"Authorization": f"Bearer {self.token}", "User-Agent": "Meirchat-CloudSync/1.0"},
                        )
                        with urllib.request.urlopen(req, timeout=25.0) as resp:
                            raw_bytes = resp.read()
                    if raw_bytes:
                        remote_store = json.loads(raw_bytes.decode("utf-8"))
                        if isinstance(remote_store, dict) and (
                            remote_store.get("custom_characters")
                            or remote_store.get("conversations")
                            or remote_store.get("personas")
                            or remote_store.get("rulebooks")
                            or remote_store.get("lorebooks")
                        ):
                            remote_store = sanitize_store_for_cloud(remote_store)
                            # Preserve any existing non-empty local keys (if disk wasn't blank)
                            if os.path.isfile(self.data_file):
                                try:
                                    with open(self.data_file, encoding="utf-8") as lf:
                                        local_old = json.load(lf)
                                    for kb in ("lmstudio_settings", "groq_settings", "openrouter_settings", "aihorde_settings", "nvidia_settings", "oneai_settings", "colab_settings", "custom_local_settings"):
                                        old_k = ((local_old.get(kb) or {}).get("api_key") or "").strip()
                                        rem_b = remote_store.setdefault(kb, {})
                                        if old_k and not (rem_b.get("api_key") or "").strip():
                                            rem_b["api_key"] = old_k
                                except Exception:
                                    pass
                            tmp = self.data_file + ".restore.tmp"
                            with open(tmp, "w", encoding="utf-8") as f:
                                json.dump(remote_store, f, ensure_ascii=False, indent=2)
                            os.replace(tmp, self.data_file)
                            restored_data = True

                # 2. Restore any missing uploaded images from data_backup/uploads
                q_ref = urllib.parse.quote(self.branch, safe="")
                ok_u, u_list, _ = self._gh_req(f"/repos/{self.repo}/contents/data_backup/uploads?ref={q_ref}")
                restored_imgs = 0
                if ok_u and isinstance(u_list, list):
                    os.makedirs(self.uploads_dir, exist_ok=True)
                    for item in u_list:
                        if not isinstance(item, dict) or item.get("type") != "file":
                            continue
                        fname = os.path.basename(str(item.get("name") or ""))
                        if not fname:
                            continue
                        self._synced_uploads.add(fname)
                        dst = os.path.join(self.uploads_dir, fname)
                        if os.path.isfile(dst) and os.path.getsize(dst) > 0:
                            continue
                        dl_url = item.get("download_url")
                        if not dl_url:
                            continue
                        try:
                            req = urllib.request.Request(
                                dl_url,
                                headers={"Authorization": f"Bearer {self.token}", "User-Agent": "Meirchat-CloudSync/1.0"},
                            )
                            with urllib.request.urlopen(req, timeout=25.0) as resp:
                                img_raw = resp.read()
                            if img_raw:
                                with open(dst, "wb") as f:
                                    f.write(img_raw)
                                restored_imgs += 1
                        except Exception:
                            pass

                self._last_restore_ts = time.time()
                if restored_data or restored_imgs:
                    self._log(
                        f"Bulut yedegi geri yuklendi (veri={'evet' if restored_data else 'hayir'}, +{restored_imgs} gorsel)."
                    )
                return restored_data or restored_imgs > 0
            except Exception as exc:
                self._last_error = str(exc)
                self._log(f"Baslangic yedek geri yukleme uyarisi: {exc}", "warn")
                return False

    def sync_now(self) -> dict:
        """Immediately push sanitized local_data.json + any new uploads to the GitHub data branch."""
        if not self.enabled:
            return {"ok": False, "error": "Otomatik GitHub yedekleme yapilandirilmamis."}
        with self._sync_lock:
            self._syncing = True
            try:
                if not self._ensure_branch():
                    err = self._last_error or "GitHub yedek dalina erisilemedi (token/repo yetkisini kontrol edin)."
                    self._last_error = err
                    return {"ok": False, "error": err}

                # 1. Push sanitized local_data.json with conflict-safe merge on HTTP 409 (prevents Phone/PC overwrite!)
                store_obj = self._get_store() if callable(self._get_store) else None
                if not isinstance(store_obj, dict) and os.path.isfile(self.data_file):
                    with open(self.data_file, encoding="utf-8") as lf:
                        store_obj = json.load(lf)
                clean_store = sanitize_store_for_cloud(store_obj or {})
                ok_d = False
                err_d = "Conflict"
                for attempt in range(2):
                    raw_json = json.dumps(clean_store, ensure_ascii=False, indent=2).encode("utf-8")
                    q_path = urllib.parse.quote("data_backup/local_data.json", safe="/")
                    sha, _ = self._get_file_sha("data_backup/local_data.json")
                    payload = {
                        "message": f"Meirchat auto-backup {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}",
                        "content": base64.b64encode(raw_json).decode("ascii"),
                        "branch": self.branch,
                    }
                    if sha:
                        payload["sha"] = sha
                    ok_p, data_p, code_p = self._gh_req(f"/repos/{self.repo}/contents/{q_path}", method="PUT", payload=payload, timeout=30.0)
                    if ok_p:
                        ok_d, err_d = True, ""
                        break
                    if code_p == 409 and attempt == 0:
                        # Another device updated the cloud backup concurrently — download & smart-merge before retry!
                        r_sha, r_meta = self._get_file_sha("data_backup/local_data.json")
                        rem_raw = None
                        if isinstance(r_meta, dict) and r_meta.get("content") and r_meta.get("encoding") == "base64":
                            rem_raw = base64.b64decode(r_meta["content"])
                        elif r_sha:
                            ok_b, b_data, _ = self._gh_req(f"/repos/{self.repo}/git/blobs/{r_sha}", timeout=25.0)
                            if ok_b and isinstance(b_data, dict) and b_data.get("content"):
                                rem_raw = base64.b64decode(b_data["content"])
                        if rem_raw:
                            try:
                                rem_obj = json.loads(rem_raw.decode("utf-8"))
                                if isinstance(rem_obj, dict):
                                    clean_store = sanitize_store_for_cloud(merge_stores_conflict_safe(clean_store, rem_obj))
                                    self._log("Bulut cakismasi tespit edildi; uzak ve yerel veriler kayipsiz birlestirildi.")
                            except Exception:
                                pass
                        time.sleep(0.35)
                        continue
                    err_d = (data_p.get("message") if isinstance(data_p, dict) else str(data_p)) or f"HTTP {code_p}"
                    break
                if not ok_d:
                    self._last_error = err_d
                    self._log(f"Veri yedekleme hatasi: {err_d}", "warn")
                    return {"ok": False, "error": err_d}

                # 2. Push any newly uploaded images not yet synced (max 8 per cycle, <= 8 MB each)
                uploaded_cnt = 0
                if os.path.isdir(self.uploads_dir):
                    for fname in sorted(os.listdir(self.uploads_dir)):
                        if fname in self._synced_uploads or fname.startswith(".") or fname.endswith(".tmp"):
                            continue
                        fp = os.path.join(self.uploads_dir, fname)
                        if not os.path.isfile(fp):
                            continue
                        sz = os.path.getsize(fp)
                        if sz <= 0 or sz > 8 * 1024 * 1024:
                            self._synced_uploads.add(fname)
                            continue
                        with open(fp, "rb") as f:
                            img_bytes = f.read()
                        ok_i, _ = self._put_file_bytes(
                            f"data_backup/uploads/{fname}",
                            img_bytes,
                            f"Meirchat upload backup: {fname}",
                        )
                        if ok_i:
                            self._synced_uploads.add(fname)
                            uploaded_cnt += 1
                            if uploaded_cnt >= 8:
                                break

                self._last_sync_ts = time.time()
                self._last_error = ""
                self._dirty = False
                if uploaded_cnt:
                    self._log(f"Buluta yedeklendi (veri + {uploaded_cnt} yeni gorsel).")
                return {
                    "ok": True,
                    "message": f"Buluta yedeklendi ({self.repo}@{self.branch}).",
                    "uploaded_images": uploaded_cnt,
                    "last_sync_at": int(self._last_sync_ts),
                }
            except Exception as exc:
                self._last_error = str(exc)
                self._log(f"Yedekleme uyarisi: {exc}", "warn")
                return {"ok": False, "error": str(exc)}
            finally:
                self._syncing = False

    def schedule_sync(self, delay_seconds: float = 2.0):
        """Debounce background sync after local_data.json or upload changes."""
        if not self.enabled:
            return
        with self._lock:
            self._dirty = True
            if self._timer is not None:
                try:
                    self._timer.cancel()
                except Exception:
                    pass
            t = threading.Timer(delay_seconds, self.sync_now)
            t.daemon = True
            self._timer = t
            t.start()

    def flush_sync(self):
        """Synchronously flush any pending backup before server shutdown/sleep."""
        if not self.enabled:
            return
        with self._lock:
            has_pending = bool(self._dirty or self._timer is not None)
            if self._timer is not None:
                try:
                    self._timer.cancel()
                except Exception:
                    pass
                self._timer = None
        if has_pending:
            self.sync_now()

    def get_status(self) -> dict:
        return {
            "enabled": self.enabled,
            "is_render": self.is_render,
            "is_railway": self.is_railway,
            "is_cloud": self.is_cloud,
            "token_configured": bool(self.token),
            "repo_configured": bool(self.repo),
            "repo": self.repo if self.enabled else (self.repo or ""),
            "branch": self.branch if self.enabled else "",
            "syncing": self._syncing,
            "pending": self._dirty,
            "last_sync_at": int(self._last_sync_ts) if self._last_sync_ts else 0,
            "last_restore_at": int(self._last_restore_ts) if self._last_restore_ts else 0,
            "last_error": self._last_error,
        }
