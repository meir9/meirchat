"""SSRF-safe Web XCIPTV backend (Xtream Codes API, M3U/M3U8 parser, HLS/media proxy).

Credentials are NEVER stored on disk or logged by this module; they stay strictly in the user's browser.
"""
import json
import re
import urllib.error
import urllib.parse
import urllib.request

import phone_os

_UA_PROFILES = (
    "VLC/3.0.20 LibVLC/3.0.20",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1",
    "Dalvik/2.1.0 (Linux; U; Android 13; Pixel 7 Build/TQ3A.230805.001)",
)
_CHALLENGE_MARKERS = ("cf-turnstile", "challenge-platform", "g-recaptcha", "hcaptcha", "just a moment")
_ALLOWED_XTREAM_ACTIONS = {
    "",
    "get_live_categories",
    "get_live_streams",
    "get_vod_categories",
    "get_vod_streams",
    "get_series_categories",
    "get_series",
    "get_series_info",
}
_EXT_ATTR_RE = re.compile(r'([a-zA-Z0-9_-]+)="([^"]*)"')
_HLS_URI_ATTR_RE = re.compile(r'(URI=")([^"]+)(")')


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Re-validate every HTTP redirect target against SSRF rules."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        abs_url = urllib.parse.urljoin(req.full_url, newurl)
        ok, err_or_url = phone_os._is_safe_public_url(abs_url)
        if not ok:
            raise urllib.error.URLError(err_or_url)
        return super().redirect_request(req, fp, code, msg, headers, err_or_url)


_OPENER = None


def _get_opener():
    global _OPENER
    if _OPENER is None:
        _OPENER = urllib.request.build_opener(_SafeRedirectHandler())
    return _OPENER


def _is_bot_challenge(err: urllib.error.HTTPError) -> bool:
    try:
        snippet = (err.read(4096) or b"").decode("utf-8", "ignore").lower()
    except Exception:
        return False
    return any(m in snippet for m in _CHALLENGE_MARKERS)


def _safe_open(raw_url: str, headers: dict = None, timeout: int = 18):
    ok, safe_or_err = phone_os._is_safe_public_url(raw_url)
    if not ok:
        raise ValueError(safe_or_err)
    last_http_err = None
    for ua in _UA_PROFILES:
        req_headers = {
            "User-Agent": ua,
            "Accept": "*/*",
            "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
            "Connection": "keep-alive",
        }
        if headers:
            req_headers.update(headers)
        req = urllib.request.Request(safe_or_err, headers=req_headers)
        try:
            return _get_opener().open(req, timeout=timeout), safe_or_err
        except urllib.error.HTTPError as err:
            last_http_err = err
            if err.code != 403 or _is_bot_challenge(err):
                raise
    raise last_http_err


def _read_capped(resp, max_bytes: int) -> bytes:
    chunks = []
    total = 0
    while True:
        buf = resp.read(65536)
        if not buf:
            break
        total += len(buf)
        if total > max_bytes:
            raise ValueError("Sunucu yanıtı izin verilen boyutu aştı.")
        chunks.append(buf)
    return b"".join(chunks)


def normalize_server_base(raw_url: str) -> str:
    s = str(raw_url or "").strip()
    if not s:
        raise ValueError("Sunucu URL'si girin.")
    if not re.match(r"^https?://", s, re.I):
        s = "http://" + s
    u = urllib.parse.urlsplit(s)
    if u.scheme not in ("http", "https") or not u.hostname:
        raise ValueError("Geçerli bir http:// veya https:// sunucu adresi girin.")
    base_path = u.path.rstrip("/")
    for suffix in ("/player_api.php", "/get.php", "/panel_api.php"):
        if base_path.lower().endswith(suffix):
            base_path = base_path[:-len(suffix)]
            break
    return urllib.parse.urlunsplit((u.scheme, u.netloc, base_path, "", ""))


def xtream_request(body: dict) -> dict:
    raw_server = str(body.get("server_url") or "").strip()
    user = str(body.get("username") or "").strip()
    pwd = str(body.get("password") or "").strip()
    # Auto-extract credentials if user pasted a full get.php / player_api.php URL
    if "?" in raw_server and (not user or not pwd):
        qs = urllib.parse.parse_qs(urllib.parse.urlsplit(raw_server).query)
        user = user or str((qs.get("username") or [""])[0]).strip()
        pwd = pwd or str((qs.get("password") or [""])[0]).strip()
    base = normalize_server_base(raw_server)
    action = str(body.get("action") or "").strip()
    if not user or not pwd:
        raise ValueError("Kullanıcı adı ve şifre girin.")
    if action not in _ALLOWED_XTREAM_ACTIONS:
        raise ValueError("Geçersiz Xtream API işlemi.")

    params = {"username": user, "password": pwd}
    if action:
        params["action"] = action
    if action == "get_series_info":
        sid = str(body.get("series_id") or "").strip()
        if not sid:
            raise ValueError("Dizi kimliği eksik.")
        params["series_id"] = sid
    cat_id = str(body.get("category_id") or "").strip()
    if cat_id and action in ("get_live_streams", "get_vod_streams", "get_series"):
        params["category_id"] = cat_id

    url = f"{base}/player_api.php?{urllib.parse.urlencode(params)}"
    try:
        resp, _ = _safe_open(url, headers={"Accept": "application/json, text/plain, */*"}, timeout=20)
        with resp:
            raw = _read_capped(resp, 14 * 1024 * 1024)
    except ValueError:
        raise
    except urllib.error.HTTPError as e:
        if e.code == 403:
            raise ValueError(
                "IPTV sunucusu erişimi reddetti (HTTP 403). Sağlayıcın bulut/yurt dışı sunucu IP'lerini veya WAF erişimini engelliyor olabilir. "
                "M3U sekmesinden cihazındaki .m3u dosyasını yükleyebilir veya yerel PC sunucusundan deneyebilirsin."
            )
        raise ValueError(f"IPTV sunucusu HTTP {e.code} hatası döndürdü.")
    except Exception:
        raise ValueError("IPTV sunucusuna bağlanılamadı. URL, kullanıcı adı ve şifreyi kontrol edin.")

    try:
        payload = json.loads(raw.decode("utf-8", "ignore"))
    except Exception:
        raise ValueError("IPTV sunucusu geçerli Xtream JSON yanıtı vermedi.")

    if action == "":
        ui = payload.get("user_info") if isinstance(payload, dict) else None
        if not isinstance(ui, dict) or str(ui.get("auth", 0)) in ("0", "False", "false", ""):
            raise ValueError("Giriş başarısız. Kullanıcı adı, şifre veya hesap durumunu kontrol edin.")
        return {
            "ok": True,
            "server_base": base,
            "user_info": {
                "username": ui.get("username") or user,
                "status": ui.get("status") or "Active",
                "exp_date": ui.get("exp_date") or "",
                "active_cons": ui.get("active_cons") or "0",
                "max_connections": ui.get("max_connections") or "1",
            },
        }

    # Trim oversized responses safely so iPhone Safari stays snappy
    if isinstance(payload, list) and len(payload) > 4000:
        payload = payload[:4000]
    return {"ok": True, "server_base": base, "data": payload}


def parse_m3u_text(text: str) -> dict:
    lines = [ln.strip() for ln in str(text or "").splitlines() if ln.strip()]
    channels = []
    groups = {}
    cur_meta = None
    for ln in lines:
        if ln.upper().startswith("#EXTINF"):
            attrs = {k.lower(): v for k, v in _EXT_ATTR_RE.findall(ln)}
            title = ln.rsplit(",", 1)[-1].strip() if "," in ln else "Kanal"
            cur_meta = {
                "name": title or attrs.get("tvg-name") or "Kanal",
                "logo": attrs.get("tvg-logo") or "",
                "group": attrs.get("group-title") or "Genel",
            }
        elif ln.startswith("#"):
            continue
        elif re.match(r"^https?://", ln, re.I):
            meta = cur_meta or {"name": f"Kanal {len(channels) + 1}", "logo": "", "group": "Genel"}
            grp = meta["group"] or "Genel"
            groups[grp] = groups.get(grp, 0) + 1
            channels.append({
                "id": f"m3u-{len(channels) + 1}",
                "name": meta["name"][:120],
                "logo": meta["logo"][:400],
                "group": grp[:80],
                "url": ln,
            })
            cur_meta = None
            if len(channels) >= 4000:
                break
    if not channels:
        raise ValueError("M3U listesinde oynatılabilir yayın bağlantısı bulunamadı.")
    cat_list = [{"category_id": g, "category_name": f"{g} ({cnt})"} for g, cnt in sorted(groups.items())]
    return {"ok": True, "categories": cat_list, "channels": channels, "total": len(channels)}


def fetch_m3u(body: dict) -> dict:
    raw_text = str(body.get("m3u_text") or "").strip()
    if raw_text:
        return parse_m3u_text(raw_text)
    url = str(body.get("m3u_url") or "").strip()
    if not url:
        raise ValueError("M3U URL'si girin veya M3U içeriğini yapıştırın.")
    try:
        resp, _ = _safe_open(url, timeout=22)
        with resp:
            raw = _read_capped(resp, 14 * 1024 * 1024)
    except ValueError:
        raise
    except urllib.error.HTTPError as e:
        raise ValueError(f"M3U listesi indirilemedi (HTTP {e.code}).")
    except Exception:
        raise ValueError("M3U bağlantısına ulaşılamadı.")
    return parse_m3u_text(raw.decode("utf-8", "ignore"))


def rewrite_hls_manifest(manifest_text: str, base_url: str, proxy_prefix: str = "/__local_phone/iptv/stream?url=") -> str:
    def _wrap(uri: str) -> str:
        abs_u = urllib.parse.urljoin(base_url, uri.strip())
        return proxy_prefix + urllib.parse.quote(abs_u, safe="")

    out = []
    for raw_ln in manifest_text.splitlines():
        ln = raw_ln.strip()
        if not ln:
            out.append("")
        elif ln.startswith("#"):
            out.append(_HLS_URI_ATTR_RE.sub(lambda m: m.group(1) + _wrap(m.group(2)) + m.group(3), ln))
        else:
            out.append(_wrap(ln))
    return "\n".join(out) + "\n"


def stream_proxy(handler, raw_url: str) -> None:
    """SSRF-safe streaming proxy for HLS (.m3u8) manifests & video/TS segments."""
    if not raw_url:
        handler._send_json({"ok": False, "error": "Yayın URL'si eksik."}, 400)
        return
    req_headers = {}
    rng = handler.headers.get("Range")
    if rng:
        req_headers["Range"] = rng
    try:
        resp, final_url = _safe_open(raw_url, headers=req_headers, timeout=20)
    except ValueError as err:
        handler._send_json({"ok": False, "error": str(err)}, 400)
        return
    except urllib.error.HTTPError as err:
        handler._send_json({"ok": False, "error": f"Yayın sunucusu hatası (HTTP {err.code})."}, 502)
        return
    except Exception:
        handler._send_json({"ok": False, "error": "Yayın akışına bağlanılamadı."}, 502)
        return

    with resp:
        actual_url = getattr(resp, "url", None) or final_url
        ctype = (resp.headers.get("Content-Type") or "application/octet-stream").split(";")[0].strip().lower()
        is_hls = (
            ".m3u8" in urllib.parse.urlsplit(actual_url).path.lower()
            or ctype in ("application/vnd.apple.mpegurl", "application/x-mpegurl", "audio/mpegurl")
        )
        if is_hls:
            try:
                body = _read_capped(resp, 2 * 1024 * 1024)
            except ValueError as err:
                handler._send_json({"ok": False, "error": str(err)}, 502)
                return
            rewritten = rewrite_hls_manifest(body.decode("utf-8", "ignore"), actual_url).encode("utf-8")
            handler.send_response(200)
            handler.send_header("Content-Type", "application/vnd.apple.mpegurl; charset=utf-8")
            handler.send_header("Content-Length", str(len(rewritten)))
            handler.send_header("Cache-Control", "no-store")
            handler.end_headers()
            try:
                handler.wfile.write(rewritten)
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            return

        status = getattr(resp, "status", 200) or 200
        handler.send_response(status)
        handler.send_header("Content-Type", resp.headers.get("Content-Type") or "video/mp2t")
        for h in ("Content-Length", "Content-Range", "Accept-Ranges"):
            val = resp.headers.get(h)
            if val:
                handler.send_header(h, val)
        handler.send_header("Cache-Control", "no-store")
        handler.end_headers()
        try:
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                handler.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
