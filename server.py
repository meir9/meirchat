import base64
import copy
import datetime
import glob
import hashlib
import hmac
import html as html_lib
import http.cookies
import http.server
import json
import math
import mimetypes
import os
import posixpath
import re
import shutil
import socketserver
import sys
import threading
import time
import urllib.parse
import uuid

try:
    import certifi as _certifi
    os.environ.setdefault("SSL_CERT_FILE", _certifi.where())
    os.environ.setdefault("REQUESTS_CA_BUNDLE", _certifi.where())
except Exception:
    pass

import chat_transfer
import phone_os
import lore_links
import dating
import onlyfans
import uber
import hotsecret
import nightlife_apps
import meirair
import rota
import phone_credit
import studio
studio.app = sys.modules[__name__]
import lmstudio_bridge
from aihorde_bridge import AIHordeBridge
from cloud_sync import GitHubCloudSync, sanitize_store_for_cloud
from colab_bridge import ColabLLMBridge
from custom_openai_bridge import CustomOpenAIBridge
from groq_bridge import GroqBridge
from lmstudio_bridge import LMStudioBridge
from meirchat_v2_engine import CharacterPsychEngine, MemoryV2Engine, PSYCH_AXES, WorldStateEngine
from nvidia_bridge import NvidiaBridge
from oneai_bridge import OneAIBridge
from openrouter_bridge import OpenRouterBridge

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SITE_DIR = os.path.join(BASE_DIR, "spicychat.ai")
EXT_DIR = os.path.join(BASE_DIR, "_external")
MEIRCHAT_DIR = os.path.join(BASE_DIR, "meirchat")


def _runtime_data_dir(env):
    if not env.get("RAILWAY_PROJECT_ID"):
        return (env.get("MEIRCHAT_DATA_DIR") or "").strip() or BASE_DIR
    # Never expose a private chat server or write chats to a disposable container.
    if not (env.get("MEIRCHAT_PASSWORD") or "").strip():
        raise RuntimeError("Set MEIRCHAT_PASSWORD in Railway service variables before deployment.")
    mount = (env.get("RAILWAY_VOLUME_MOUNT_PATH") or "").strip()
    if not os.path.isabs(mount) or not os.path.isdir(mount):
        raise RuntimeError("Attach a persistent Railway volume to this service, e.g. at /data.")
    return mount


DATA_DIR = _runtime_data_dir(os.environ)
os.makedirs(DATA_DIR, exist_ok=True)
UPLOADS_DIR = os.path.join(DATA_DIR, "uploads")
DATA_FILE = os.path.join(DATA_DIR, "local_data.json")
os.makedirs(UPLOADS_DIR, exist_ok=True)

# If a custom MEIRCHAT_DATA_DIR (e.g. Render Persistent Disk) starts empty, seed it once from BASE_DIR
if not os.environ.get("RAILWAY_PROJECT_ID") and os.path.abspath(DATA_DIR) != os.path.abspath(BASE_DIR):
    seed_data = os.path.join(BASE_DIR, "local_data.json")
    if not os.path.isfile(DATA_FILE) and os.path.isfile(seed_data):
        try:
            shutil.copy2(seed_data, DATA_FILE)
        except Exception:
            pass
    seed_uploads = os.path.join(BASE_DIR, "uploads")
    if os.path.isdir(seed_uploads):
        for _uf in os.listdir(seed_uploads):
            _src = os.path.join(seed_uploads, _uf)
            _dst = os.path.join(UPLOADS_DIR, _uf)
            if os.path.isfile(_src) and not os.path.isfile(_dst):
                try:
                    shutil.copy2(_src, _dst)
                except Exception:
                    pass

AUTH_PASSWORD = (os.environ.get("MEIRCHAT_PASSWORD") or "").strip()
AUTH_COOKIE_NAME = "meirchat_auth"
_BACKUP_CONFIRM_KEY = os.urandom(32)
AUTH_PUBLIC_PATHS = {
    "/__local_health",
    "/__local_login",
    "/__local_logout",
    "/__local_colab/autosync",
    "/__local_noop",
    "/__local_noop.js",
    "/sw.js",
    "/manifest.json",
    "/manifest.webmanifest",
    "/favicon.ico",
    "/meirchat/meirchat-icon.svg",
    "/meirchat/meirchat-icon-180.png",
    "/meirchat/meirchat-logo-dark.svg",
    "/meirchat/meirchat-logo-light.svg",
}


def _make_auth_token() -> str:
    if not AUTH_PASSWORD:
        return ""
    secret = (os.environ.get("MEIRCHAT_AUTH_SECRET") or AUTH_PASSWORD + "::meirchat-v1").encode("utf-8")
    return hmac.new(secret, b"meirchat-authenticated-session", hashlib.sha256).hexdigest()


def _render_login_html(error_msg: str = "") -> bytes:
    err_html = f'<div class="err">{html_lib.escape(error_msg)}</div>' if error_msg else ""
    page = f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Meirchat">
<link rel="apple-touch-icon" sizes="180x180" href="/meirchat/meirchat-icon-180.png">
<link rel="icon" href="/meirchat/meirchat-icon.svg">
<title>Meirchat · Giriş</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; min-height: 100vh; min-height: 100dvh;
    display: flex; align-items: center; justify-content: center; padding: 20px;
    background: radial-gradient(circle at top, #1b1e2e 0%, #0d0e14 68%);
    color: #f4f4f5; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }}
  .card {{
    width: 100%; max-width: 360px; padding: 28px 24px; border-radius: 18px;
    background: rgba(22, 24, 33, 0.94); border: 1px solid rgba(255,255,255,0.1);
    box-shadow: 0 20px 60px rgba(0,0,0,0.55); text-align: center;
  }}
  .logo {{ width: 64px; height: 64px; border-radius: 16px; margin-bottom: 14px; box-shadow: 0 8px 24px rgba(99,102,241,0.3); }}
  h1 {{ margin: 0 0 6px; font-size: 21px; font-weight: 800; letter-spacing: -0.02em; }}
  p {{ margin: 0 0 20px; font-size: 13px; color: #a1a1aa; }}
  input {{
    width: 100%; padding: 12px 14px; border-radius: 12px; font-size: 16px;
    border: 1px solid rgba(255,255,255,0.14); background: #0f1118; color: #fff;
    outline: none; margin-bottom: 12px;
  }}
  input:focus {{ border-color: #818cf8; box-shadow: 0 0 0 3px rgba(129,140,248,0.22); }}
  button {{
    width: 100%; padding: 12px; border-radius: 12px; border: none; cursor: pointer;
    background: linear-gradient(135deg, #6366f1, #8b5cf6); color: #fff;
    font-size: 15px; font-weight: 700; transition: opacity 0.15s;
  }}
  button:active {{ opacity: 0.85; }}
  .err {{
    margin-bottom: 12px; padding: 9px 12px; border-radius: 10px; font-size: 13px;
    background: rgba(239,68,68,0.16); border: 1px solid rgba(239,68,68,0.45); color: #fca5a5;
  }}
</style>
</head>
<body>
  <form class="card" method="POST" action="/__local_login">
    <img class="logo" src="/meirchat/meirchat-icon-180.png" alt="Meirchat">
    <h1>Meirchat</h1>
    <p>Kişisel erişim şifrenizi girin</p>
    {err_html}
    <input type="password" name="password" placeholder="Şifre" autocomplete="current-password" required autofocus>
    <button type="submit">Giriş Yap</button>
  </form>
</body>
</html>"""
    return page.encode("utf-8")

mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/javascript", ".mjs")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")
mimetypes.add_type("application/manifest+json", ".webmanifest")
mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("image/avif", ".avif")
mimetypes.add_type("font/woff2", ".woff2")


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def make_local_jwt(payload: dict) -> str:
    header = {"alg": "ES256", "typ": "JWT", "kid": "local-dev-key"}
    h = b64url(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p = b64url(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = b64url(b"local-spicychat-signature")
    return f"{h}.{p}.{sig}"


DEFAULT_TAGS = [
    "AI Assistant", "Action", "Adventure", "Age Play", "Anal", "Anime", "Anthro", "Bondage",
    "CNC", "Cheating", "Chubby", "Comedy", "Corruption", "Crossdressing", "Dominant", "Drama",
    "English", "Fantasy", "Fat", "Feet", "Female", "FemalePOV", "Femboy", "Fictional Media",
    "Flatulence", "Friend", "Furry", "Futanari", "Game", "Gentle Dom", "Giant", "Gothic",
    "Hero", "Historical", "Horror", "Impregnation", "Inanimate", "Inflation", "LGBTQ+", "Lactation",
    "Low Quality", "MILF", "MLM", "Magic", "Male", "MalePOV", "Married Partner", "Masochistic",
    "Mature", "Mind Control", "Monster", "Multiple Characters", "Muscle", "Mystery", "Mythological",
    "NSFW", "NTR", "Nature", "Non-Binary", "Non-English", "Omegaverse", "Oral", "Original Character",
    "Partner", "Pregnant", "RPG", "Real", "Romantic", "Roommate", "Sadistic", "Scenario", "Sci-Fi",
    "Servant", "Simulator", "Size Difference", "Slave", "Smell", "Submissive", "Supernatural",
    "Switch", "Tomboy", "Trans", "Transformation", "Tsundere", "Villain", "Vore", "WLW",
    "Watersport", "Wholesome", "Yandere",
]


def load_tags():
    tag_dir = os.path.join(SITE_DIR, "chatbot_tag")
    if not os.path.isdir(tag_dir):
        return list(DEFAULT_TAGS)
    found = sorted(
        os.path.splitext(f)[0]
        for f in os.listdir(tag_dir)
        if f.endswith(".html")
    )
    return found or list(DEFAULT_TAGS)


def parse_count(txt):
    t = txt.strip().lower().replace(",", "")
    m = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*([km]?)$", t)
    if not m:
        return 1200
    val = float(m.group(1))
    suf = m.group(2)
    if suf == "m":
        return int(val * 1_000_000)
    if suf == "k":
        return int(val * 1_000)
    return int(val)


def load_real_characters():
    """Extract real SpicyChat characters directly from downloaded pages/*.html."""
    pages_dir = os.path.join(SITE_DIR, "pages")
    if not os.path.isdir(pages_dir):
        return []

    nsfw_tag_set = {"NSFW", "Hentai", "Futanari", "Bondage", "CNC", "Anal", "BDSM", "Smut", "Erotic"}
    chars = {}

    for fname in sorted(os.listdir(pages_dir)):
        if not fname.endswith(".html"):
            continue
        slug = os.path.splitext(fname)[0]
        fp = os.path.join(pages_dir, fname)
        try:
            with open(fp, encoding="utf-8", errors="replace") as source:
                txt = source.read()
        except Exception:
            continue

        # Pattern A: Webflow spicy-grid explore cards
        for m in re.finditer(
            r'href="\.\./chat/([0-9a-f-]{36})\.html"\s+class="expore-card[^"]*">', txt
        ):
            cid = m.group(1)
            if cid in chars:
                continue
            chunk = txt[m.start():m.start() + 5500]
            img_m = re.search(
                r'src="\.\./\.\./_external/([^"]+\.(?:webp|jpeg|jpg|png|avif))"',
                chunk,
                re.I,
            )
            if not img_m:
                continue
            img_rel = "_external/" + img_m.group(1)
            if not os.path.isfile(os.path.join(BASE_DIR, img_rel.replace("/", os.sep))):
                continue

            name_m = re.search(r'class="ai-name"[^>]*>(.*?)</div>', chunk, re.S)
            if not name_m:
                continue
            name = html_lib.unescape(re.sub(r"<[^>]+>", "", name_m.group(1))).strip()
            if not name:
                continue

            creator_m = re.search(r'class="ai-id"[^>]*>(.*?)</a>', chunk, re.S)
            creator = ""
            if creator_m:
                creator = html_lib.unescape(re.sub(r"<[^>]+>", "", creator_m.group(1))).strip().lstrip("@")

            desc_m = re.search(r'class="spicy-card-desc"[^>]*>(.*?)</div>', chunk, re.S)
            desc = ""
            if desc_m:
                desc = html_lib.unescape(re.sub(r"<[^>]+>", "", desc_m.group(1))).strip()

            tags = [
                html_lib.unescape(re.sub(r"<[^>]+>", "", t)).strip()
                for t in re.findall(r'class="card-category"[^>]*>(.*?)</div>', chunk, re.S)
            ]
            tags = [t for t in tags if t]

            ratings = [
                html_lib.unescape(re.sub(r"<[^>]+>", "", r)).strip()
                for r in re.findall(r'class="rating-content"[^>]*>(.*?)</div>', chunk, re.S)
            ]
            rating_score = 88
            num_messages = 5400
            for r in ratings:
                if "%" in r:
                    rm = re.search(r"(\d+)", r)
                    if rm:
                        rating_score = int(rm.group(1))
                elif re.match(r"^[0-9]+(?:\.[0-9]+)?[kmKM]?$", r):
                    num_messages = parse_count(r)

            is_nsfw = any(t in nsfw_tag_set for t in tags)
            chars[cid] = {
                "id": cid,
                "character_id": cid,
                "name": name,
                "title": desc or f"Chat with {name}",
                "greeting": f"*{name} smiles as you arrive.* Hey there! {desc}" if desc else f"Hey! I'm {name}.",
                "persona": desc or f"{name} is a character on SpicyChat.",
                "avatar_url": "_local/" + img_rel,
                "avatar_is_nsfw": False,
                "is_nsfw": is_nsfw,
                "creator_username": creator or "spicychat",
                "creator_user_id": creator or "spicychat",
                "tags": tags or ["Anime"],
                "has_lorebooks": False,
                "definition_visible": True,
                "num_messages": num_messages,
                "num_messages_24h": max(100, num_messages // 10),
                "rating_score": round(rating_score / 100.0, 2),
                "token_count": 480,
                "createdAt": 1730000000 + len(chars) * 3600,
                "visibility": "public",
                "language": "en",
                "application_ids": ["spicychat"],
            }

        # Pattern B: spark-wrapped-card-3 cards
        for m in re.finditer(
            r'class="spark-wrapped-card[^"]*">\s*<a\s+href="\.\./chat/([0-9a-f-]{36})\.html"',
            txt,
        ):
            cid = m.group(1)
            if cid in chars:
                continue
            chunk = txt[m.start():m.start() + 2500]
            img_m = re.search(
                r'src="\.\./\.\./_external/([^"]+\.(?:webp|jpeg|jpg|png|avif))"',
                chunk,
                re.I,
            )
            if not img_m:
                continue
            img_rel = "_external/" + img_m.group(1)
            if not os.path.isfile(os.path.join(BASE_DIR, img_rel.replace("/", os.sep))):
                continue

            name_m = re.search(r'class="spark-bold-heading[^"]*"[^>]*>(.*?)</p>', chunk, re.S)
            if not name_m:
                continue
            name = html_lib.unescape(re.sub(r"<[^>]+>", "", name_m.group(1))).strip()
            if not name:
                continue

            desc_m = re.search(r'class="spark-small-sub-paragraph[^"]*"[^>]*>(.*?)</p>', chunk, re.S)
            desc = ""
            if desc_m:
                raw_desc = re.sub(r"<a\b[^>]*>.*?</a>", "", desc_m.group(1), flags=re.S)
                desc = html_lib.unescape(re.sub(r"<[^>]+>", "", raw_desc)).strip()
                desc = re.sub(r"\s*Start Chat\s*-+>\s*$", "", desc, flags=re.I).strip()

            inferred_tags = []
            if "anime" in slug:
                inferred_tags.append("Anime")
            if "roleplay" in slug:
                inferred_tags.append("Adventure")
            if "goth" in slug:
                inferred_tags.append("Gothic")
            if "gf" in slug or "girlfriend" in slug:
                inferred_tags.append("Female")
            if "bf" in slug or "boyfriend" in slug:
                inferred_tags.append("Male")
            if not inferred_tags:
                inferred_tags = ["Female", "Anime"]

            chars[cid] = {
                "id": cid,
                "character_id": cid,
                "name": name,
                "title": desc or f"Chat with {name}",
                "greeting": f"*{name} looks over at you.* {desc}" if desc else f"Hi! I'm {name}.",
                "persona": desc or f"{name} is a character on SpicyChat.",
                "avatar_url": "_local/" + img_rel,
                "avatar_is_nsfw": False,
                "is_nsfw": False,
                "creator_username": "spicychat",
                "creator_user_id": "spicychat",
                "tags": inferred_tags,
                "has_lorebooks": False,
                "definition_visible": True,
                "num_messages": 12400 - len(chars) * 95,
                "num_messages_24h": max(150, 950 - len(chars) * 8),
                "rating_score": 0.91,
                "token_count": 520,
                "createdAt": 1730000000 + len(chars) * 3600,
                "visibility": "public",
                "language": "en",
                "application_ids": ["spicychat"],
            }

    return list(chars.values())


# Complete list of all 96 sub-capabilities from Or in CheckoutV2-CIFwgT7P.js
ALL_SUB_CAPABILITIES = [
    "discover.filterDefinitionSize",
    "discover.filterFeatures",
    "discover.filterLanguage",
    "discover.filterGroups",
    "discover.blockCreators",
    "discoveryPage.rowContinueChatting",
    "discoveryPage.rowLorebookChatbots",
    "discoveryPage.rowGroupChats",
    "discoveryPage.rowCustomVoiceChatbots",
    "lorebook.manage",
    "lorebook.characterAttach",
    "lorebook.personaAttach",
    "lorebook.groupAttach",
    "lorebook.import",
    "lorebook.publicSharing",
    "lorebook.publicDiscovery",
    "lorebook.detail",
    "lorebook.shareLink",
    "rulebook.chatHud",
    "rulebook.manage",
    "rulebook.nativeEditor",
    "rulebook.characterAttach",
    "rulebook.personaAttach",
    "rulebook.conversationAttach",
    "rulebook.publicSharing",
    "rulebook.publicDiscovery",
    "tts.manageCustomVoice",
    "tts.characterAttach",
    "nsfw.image",
    "nsfw.chat",
    "nsfw.characterDiscovery",
    "nsfw.characterManage",
    "nsfw.userToggle",
    "groupChat.manage",
    "groupChat.content",
    "groupChat.autoResponse",
    "chat.generationSettings",
    "chat.generationSettingsAdvanced",
    "chat.generationChangeModel",
    "chat.modelTier",
    "chat.contextCap",
    "chat.storyMode",
    "chat.storyModeV2",
    "chat.memoryManager",
    "chat.memoryManagerV2",
    "chat.memoryAutoCreate",
    "chat.uploadImage",
    "chat.openaiModel",
    "chat.multilanguage",
    "chat.v2",
    "chat.appearance",
    "chat.saveToMemories",
    "chatImage.imageTraining",
    "chatImage.imageGeneration",
    "chatImage.imageGenerationSettings",
    "chatImage.openMediaDetails",
    "chatImage.glimpse",
    "conversationImage.maya",
    "conversationImage.astro",
    "character.manage",
    "character.createPublic",
    "character.uploadAvatar",
    "character.importCard",
    "character.shareLink",
    "character.translate",
    "character.favoriteCollections",
    "character.multipleGreetings",
    "persona.manage",
    "persona.uploadAvatar",
    "gallery.generateImage",
    "gallery.myGallery",
    "gallery.publicGallery",
    "gallery.mediaNavigation",
    "gallery.openMediaDetails",
    "gallery.uploadedImages",
    "gallery.showClips",
    "media.mediaPage",
    "media.download",
    "media.relatedEntity",
    "media.viewGenerationDetails",
    "media.keep",
    "media.unKeep",
    "media.makePublic",
    "media.delete",
    "media.createImagePage",
    "media.saveDraftToGallery",
    "site.multilanguage",
    "billing.quarterlyPlan",
    "billing.checkoutV2",
    "billing.checkoutV3",
    "billing.membershipV2",
    "onboarding.ftueModal",
    "onboarding.getStartedModal",
    "profile.uploadAvatar",
    "profile.marketingEmailConsent",
    "editor.markdownFields",
]

CAPABILITY_KEYS = [
    "discover",
    "discoveryPage",
    "lorebook",
    "rulebook",
    "tts",
    "nsfw",
    "groupChat",
    "chat",
    "chatImage",
    "conversationImage",
    "character",
    "persona",
    "site",
    "billing",
    "onboarding",
    "waitingRoom",
    "creatorAnalytics",
    "gallery",
    "media",
    "profile",
    "editor",
]


DISABLED_CAPABILITY_PARENTS = {"chatImage", "conversationImage", "gallery", "media"}


def build_capabilities_definition():
    caps = {}
    for k in CAPABILITY_KEYS:
        st = "disabled" if k in DISABLED_CAPABILITY_PARENTS else "enabled"
        caps[k] = {
            "rule": {"status": st},
            "unavailableBehavior": "hide",
            "subCapabilities": {},
        }
    for sub in ALL_SUB_CAPABILITIES:
        parent = sub.split(".", 1)[0]
        p_st = "disabled" if parent in DISABLED_CAPABILITY_PARENTS else "enabled"
        if parent not in caps:
            caps[parent] = {
                "rule": {"status": p_st},
                "unavailableBehavior": "hide",
                "subCapabilities": {},
            }
        caps[parent]["subCapabilities"][sub] = {
            "rule": {"status": p_st},
            "unavailableBehavior": "hide",
        }
    return caps


ALL_USER_PERMISSIONS = [
    "create_character",
    "delete_character",
    "report_character",
    "view_chats",
    "view_my_chat_bots",
    "view_help",
    "create_user_external",
    "skip_waiting_room",
    "4k_context",
    "8k_context",
    "16k_context",
    "32k_context",
    "priority_queue",
    "avatar_images_v2",
    "generation_settings",
    "model_70b",
    "model_mixtral",
    "memory_manager",
    "conversation_memory_auto",
    "character_translate_public",
    "character_translate_private",
]

LOCAL_USER_ID = "kp_local_user_001"
LOCAL_USER_PROFILE = {
    "id": LOCAL_USER_ID,
    "user_id": LOCAL_USER_ID,
    "name": "Meirchat",
    "username": "meirchat",
    "email": "user@meirchat.local",
    "avatar_url": "",
    "highlights": "",
    "default_persona_id": "local-persona-1",
    "is_age_verified": True,
    "age_verification": {"status": "verified"},
    "subscription": {
        "tier": "paid_premium",
        "status": "active",
        "platform": "web",
        "billingCycle": "monthly",
    },
    "roles": ["paid_premium"],
    "permissions": ALL_USER_PERMISSIONS,
}

ALL_TAGS = load_tags()
# Requirement 1: Remove all preloaded chatbots from home page (only user-created characters appear)
CHARACTERS = []
CHAR_BY_ID = {}

MEIRCHAT_LOGO_LIGHT = "/meirchat/meirchat-logo-light.svg"
MEIRCHAT_LOGO_DARK = "/meirchat/meirchat-logo-dark.svg"
MEIRCHAT_ICON = "/meirchat/meirchat-icon.svg"

LOCAL_IMAGE_FALLBACKS = {
    "/Assets/exploreLorebookCTA.png": os.path.join(
        EXT_DIR, "webflow-nd.b-cdn.net", "66e89ced2f2849d93586a504", "66f662b79e1847a2a866f18c_Adventure_Image-ddd71e.avif"
    ),
    "/images/female.png": os.path.join(
        EXT_DIR, "webflow-nd.b-cdn.net", "66e89ced2f2849d93586a504", "66f662b8596667e3b941794a_Anime.avif"
    ),
    "/images/male.png": os.path.join(
        EXT_DIR, "webflow-nd.b-cdn.net", "66e89ced2f2849d93586a504", "66f662b8311bc88f96415392_Male.avif"
    ),
    "/images/nonBinary.png": os.path.join(
        EXT_DIR, "webflow-nd.b-cdn.net", "66e89ced2f2849d93586a504", "66f662b81cb99747c3b1bc25_Dominant.avif"
    ),
    "/favicon.ico": os.path.join(MEIRCHAT_DIR, "meirchat-icon.svg"),
    "/Assets/siteicons/1.1.0/yellow/favicon.ico": os.path.join(MEIRCHAT_DIR, "meirchat-icon.svg"),
    "/Assets/mask.png": os.path.join(MEIRCHAT_DIR, "persona-mask.svg"),
    "/Assets/persona.svg": os.path.join(MEIRCHAT_DIR, "persona-mask.svg"),
    "/Assets/alternateArrow.png": os.path.join(MEIRCHAT_DIR, "swap-arrows.svg"),
    "/Assets/alternateArrowDark.png": os.path.join(MEIRCHAT_DIR, "swap-arrows-dark.svg"),
    "/Assets/fallback-avatar.png": os.path.join(MEIRCHAT_DIR, "fallback-avatar.svg"),
    "/Assets/spicychat.svg": os.path.join(MEIRCHAT_DIR, "meirchat-icon.svg"),
    "/Assets/spicychat_192x192.png": os.path.join(MEIRCHAT_DIR, "meirchat-icon.svg"),
    "/Assets/waitingQueue.svg": os.path.join(MEIRCHAT_DIR, "meirchat-icon.svg"),
    "/Assets/send.svg": os.path.join(MEIRCHAT_DIR, "icon-send.svg"),
    "/Assets/minimize.png": os.path.join(MEIRCHAT_DIR, "icon-minimize.svg"),
    "/Assets/restricted.png": os.path.join(MEIRCHAT_DIR, "icon-restricted.svg"),
    "/Assets/terminated.png": os.path.join(MEIRCHAT_DIR, "icon-restricted.svg"),
    "/Assets/nsfwBlur.jpg": os.path.join(MEIRCHAT_DIR, "icon-placeholder.svg"),
    "/Assets/nsfwPromptImage.webp": os.path.join(MEIRCHAT_DIR, "icon-placeholder.svg"),
    "/Assets/temp.png": os.path.join(MEIRCHAT_DIR, "icon-placeholder.svg"),
    "/Assets/trophy.svg": os.path.join(MEIRCHAT_DIR, "icon-trophy.svg"),
    "/Assets/prizeBadge.svg": os.path.join(MEIRCHAT_DIR, "icon-trophy.svg"),
    "/Assets/leaf.svg": os.path.join(MEIRCHAT_DIR, "icon-leaf.svg"),
}

APP_SETTINGS = {
    "id": "spicychat",
    "name": "Meirchat",
    "logoutDomain": "meirchat.local",
    "negativeWordsForSearch": {"filters": []},
    "inferenceModels": [
        {
            "id": "default",
            "name": "Default Model",
            "description": "Default Meirchat model",
            "isDefault": True,
            "isEnabled": True,
            "contextLength": 8192,
        }
    ],
    "avatarImageGeneration": {
        "models": [],
        "defaultModelId": "",
        "promptStyles": [],
        "defaultPromptStyleId": "",
        "editModelId": "",
    },
    "recombeeRecommendations": {
        "homepageScenarioName": "homepage",
        "homepageRecommendationsFetchCount": 24,
        "homepageRecommendationsDislikedAllowedToRemoveCount": 5,
        "recommendationspageFetchCount": 24,
        "recommendationspageDislikedAllowedToRemoveCount": 5,
        "navigateScenarioName": "navigate",
        "navigateCacheTimeoutMs": 60000,
    },
    "typesenseConfig": {
        "apiKey": "local-key",
        "apiKeyAllPublicCharacters": "local-key",
        "apiKeyPublicCharacters": "local-key",
        "apiKeyPublicLorebooks": "local-key",
        "apiKeyPublicRulebooks": "local-key",
        "apiKeyCreators": "local-key",
        "collectionName": "public_characters",
        "collectionNamePublicCharacter": "public_characters",
        "collectionNamePublicCharacters": "public_characters",
        "collectionNamePublicLorebooks": "public_lorebooks",
        "collectionNamePublicRulebooks": "public_rulebooks",
        "collectionNameCreators": "creators",
    },
    "branding": {
        "logoDesktopDark": MEIRCHAT_LOGO_DARK,
        "logoMobileDark": MEIRCHAT_LOGO_DARK,
        "logoDark": MEIRCHAT_ICON,
        "logoDesktopLight": MEIRCHAT_LOGO_LIGHT,
        "logoMobileLight": MEIRCHAT_LOGO_LIGHT,
        "logoLight": MEIRCHAT_ICON,
        "customerSupportUrl": "/support.html",
        "refundPolicyUrl": "/refund.html",
        "privacyPolicyUrl": "/privacy.html",
        "tcUrl": "/terms.html",
    },
    "mobileApplications": [],
    "growthbookConfig": {
        "status": 200,
        "features": {
            "growthbook_loaded": {"defaultValue": True},
            "NX-3655-chat_user_image_web": {"defaultValue": True},
            "chat_v2_web": {"defaultValue": True},
            "chat_appearance_web": {"defaultValue": True},
            "lorebook_import": {"defaultValue": True},
            "groupchat_web": {"defaultValue": True},
            "release_filter_language_web": {"defaultValue": True},
            "filter_definition_web": {"defaultValue": True},
        },
        "dateUpdated": "2026-12-05T00:00:00.000Z",
    },
    "localization": {
        "en": "timestamp=14",
        "tr": "timestamp=14",
        "de": "timestamp=14",
        "es": "timestamp=14",
        "fr": "timestamp=14",
        "pt": "timestamp=14",
        "ru": "timestamp=14",
        "ar": "timestamp=14",
        "hi": "timestamp=14",
        "ko": "timestamp=14",
    },
    "chatbotsTags": {
        "tags": ALL_TAGS,
        "nsfw_tags": ["NSFW", "Hentai", "Futanari", "Bondage", "CNC", "Anal"],
        "priority_tags": [
            "Anime",
            "Female",
            "Male",
            "Dominant",
            "Fantasy",
            "Adventure",
            "Romance",
            "Fictional Media",
            "Game",
            "Comedy",
            "Drama",
            "Action",
            "Gothic",
        ],
    },
    "lorebookTags": {
        "tags": ["Fantasy", "Sci-Fi", "Anime", "Modern", "Historical", "Romance", "Adventure", "Horror", "Mystery"],
        "nsfw_tags": ["NSFW"],
        "priority_tags": ["Fantasy", "Sci-Fi", "Anime", "Modern", "Adventure"],
    },
    "rulebookTags": {
        "tags": ["Roleplay", "Story", "Game", "Romance", "Fantasy", "RPG", "Simulation", "Survival", "Mystery"],
        "nsfw_tags": ["NSFW"],
        "priority_tags": ["Roleplay", "Story", "Game", "RPG", "Fantasy"],
        "tag_groups": [
            {
                "name": "Genre",
                "required": False,
                "tags": ["Roleplay", "Story", "Game", "RPG", "Fantasy", "Romance", "Simulation", "Survival", "Mystery"],
            }
        ],
    },
    "applicationDefinition": {
        "capabilities": build_capabilities_definition()
    },
}


def humanize_key(full_key: str) -> str:
    """Turn 'ns:someSection.someSubKey' into a clean readable fallback string."""
    parts = full_key.split(":", 1)[1].split(".")
    # Pick last meaningful segment (skip generic 'title'/'label'/'description' only if preceded by specific name)
    tail = parts[-1]
    if tail in ("title", "label", "placeholder", "description", "cta", "button", "text", "heading", "subtitle") and len(parts) >= 2:
        prev = parts[-2]
        if prev not in ("form", "field", "section", "modal", "page", "error", "toast"):
            tail = prev
    # Split camelCase & snake_case
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", tail)
    s = s.replace("_", " ").replace("-", " ").strip()
    if not s:
        return full_key
    return s[0].upper() + s[1:]


VALID_I18N_NAMESPACES = {
    "appFooter",
    "appInstall",
    "appMenu",
    "ageVerification",
    "anonymous",
    "auth",
    "chat",
    "chatbot",
    "chatbotCard",
    "chatbotFilters",
    "chats",
    "common",
    "conversation",
    "createGroup",
    "creator",
    "discover",
    "error",
    "errorBoundary",
    "gallery",
    "gf",
    "leaderboard",
    "lorebook",
    "mediaFile",
    "membership",
    "meta",
    "myCreation",
    "onboarding",
    "personas",
    "rulebook",
    "rulebookEditor",
    "search",
    "share",
    "subscription",
    "user",
    "voice",
}


def extract_all_i18n_base():
    """Scan assets/*.js once to extract all official inline defaults + every i18n key."""
    assets_dir = os.path.join(SITE_DIR, "assets")
    base = {}
    inline_defaults = {}
    all_keys = set()

    for fp in glob.glob(os.path.join(assets_dir, "**", "*.js"), recursive=True):
        try:
            with open(fp, encoding="utf-8", errors="replace") as source:
                txt = source.read()
        except Exception:
            continue
        for m in re.finditer(
            r'i18nKey:[`"\']([a-zA-Z0-9_-]+:[a-zA-Z0-9_.-]+)[`"\']\s*,\s*defaults:[`"\']([^`"\']+)[`"\']',
            txt,
        ):
            inline_defaults[m.group(1)] = m.group(2)
        for m in re.finditer(
            r'\([`"\']([a-zA-Z0-9_-]+:[a-zA-Z0-9_.-]+)[`"\']\s*,\s*\{[^}]*defaultValue:[`"\']([^`"\']+)[`"\']',
            txt,
        ):
            inline_defaults[m.group(1)] = m.group(2)
        for m in re.finditer(
            r'[`"\']([a-zA-Z][a-zA-Z0-9_-]{1,24}:[a-zA-Z0-9_.-]{2,90})[`"\']',
            txt,
        ):
            k = m.group(1)
            ns = k.split(":", 1)[0]
            if ns in VALID_I18N_NAMESPACES and not k.endswith(".") and ".." not in k:
                all_keys.add(k)

    for k in all_keys:
        if k in inline_defaults:
            base[k] = inline_defaults[k]
        else:
            base[k] = humanize_key(k)
    base.update(inline_defaults)
    return base


CURATED_EN = {
    # appMenu
    "appMenu:home": "Home",
    "appMenu:discovery": "Discover",
    "appMenu:chats": "Chats",
    "appMenu:gallery": "Gallery",
    "appMenu:myGallery": "My Gallery",
    "appMenu:myPersonas": "My Personas",
    "appMenu:help": "Help",
    "appMenu:subscribe": "Subscribe",
    "appMenu:badges.new": "NEW",
    "appMenu:badges.beta": "BETA",
    "appMenu:chatbots.create": "Create",
    "appMenu:chatbots.chatbot": "Character",
    "appMenu:chatbots.chatbots": "Characters",
    "appMenu:chatbots.group": "Group",
    "appMenu:chatbots.groups": "Groups",
    "appMenu:chatbots.lorebook": "Lorebook",
    "appMenu:chatbots.lorebooks": "Lorebooks",
    "appMenu:chatbots.rulebook": "Rulebook",
    "appMenu:chatbots.rulebooks": "Rulebooks",
    "appMenu:chatbots.voice": "Voice",
    "appMenu:chatbots.voices": "Voices",
    "appMenu:chatbots.image": "Image",
    "appMenu:chatbots.myCreations": "My Creations",
    "appMenu:chatbots.favorites": "Favorites",
    "appMenu:chatbots.recommendations": "Recommendations",
    "appMenu:chatbots.leaderboard": "Leaderboard",
    "appMenu:chatbots.blockedCreators": "Blocked Creators",
    "appMenu:footer.terms": "Terms",
    "appMenu:footer.privacy": "Privacy",
    "appMenu:footer.refunds": "Refunds",
    "appMenu:footer.reporting": "Report",
    "appMenu:footer.guidelines": "Guidelines",
    "appMenu:footer.support": "Support",
    "appMenu:footer.affiliates": "Affiliates",
    # appFooter
    "appFooter:resources.title": "Resources",
    "appFooter:resources.blog": "Blog",
    "appFooter:resources.complaints": "Complaints",
    "appFooter:resources.login": "Log In",
    "appFooter:resources.privacy": "Privacy Policy",
    "appFooter:resources.refund": "Refund Policy",
    "appFooter:resources.support": "Support",
    "appFooter:resources.terms": "Terms & Conditions",
    "appFooter:community.title": "Community",
    "appFooter:community.affiliate": "Affiliates",
    "appFooter:community.guidelines": "Community Guidelines",
    "appFooter:community.report": "Report Content",
    "appFooter:joinUs.title": "Join Us",
    "appFooter:legal.label": "Legal",
    # common
    "common:NSFW": "NSFW",
    "common:signIn": "Sign In",
    "common:login": "Log In",
    "common:createFreeAccount": "Create Free Account",
    "common:getPremiumLabel": "Get Premium",
    "common:all": "All",
    "common:search": "Search",
    "common:cancel": "Cancel",
    "common:close": "Close",
    "common:save": "Save",
    "common:create": "Create",
    "common:delete": "Delete",
    "common:edit": "Edit",
    "common:back": "Back",
    "common:next": "Next",
    "common:share": "Share",
    "common:report": "Report",
    "common:chatNow": "Chat Now",
    "common:loadMore": "Load More",
    "common:somethingWentWrong": "Something went wrong",
    "common:notFound.cta.backToHome": "Back to Home",
    "common:partnerNavigation.profile": "Profile",
    "common:public": "Public",
    "common:private": "Private",
    "common:unlisted": "Unlisted",
    "common:optional": "Optional",
    "common:required": "Required",
    "common:tags.all": "All",
    "common:tags.female": "Female",
    "common:tags.male": "Male",
    "common:tags.nonBinary": "Non-Binary",
    "common:tags.anime": "Anime",
    "common:tags.fantasy": "Fantasy",
    "common:tags.adventure": "Adventure",
    "common:tags.dominant": "Dominant",
    "common:tags.submissive": "Submissive",
    "common:tags.romantic": "Romantic",
    "common:tags.comedy": "Comedy",
    "common:tags.drama": "Drama",
    "common:tags.action": "Action",
    "common:tags.game": "Game",
    "common:tags.gothic": "Gothic",
    "common:tags.fictionalMedia": "Fictional Media",
    "common:tags.originalCharacter": "OC",
    "common:tags.nsfw": "NSFW",
    "common:tags.aiAssistant": "AI Assistant",
    "common:tags.sciFi": "Sci-Fi",
    "common:tags.horror": "Horror",
    "common:tags.mystery": "Mystery",
    "common:tags.historical": "Historical",
    "common:tags.supernatural": "Supernatural",
    "common:tags.wholesome": "Wholesome",
    "common:tags.tsundere": "Tsundere",
    "common:tags.yandere": "Yandere",
    "common:tags.villain": "Villain",
    "common:tags.hero": "Hero",
    "common:tags.friend": "Friend",
    "common:tags.partner": "Partner",
    "common:tags.roommate": "Roommate",
    "common:tags.rpg": "RPG",
    "common:tags.scenario": "Scenario",
    "common:tags.simulator": "Simulator",
    "common:tags.monster": "Monster",
    "common:tags.furry": "Furry",
    "common:tags.femboy": "Femboy",
    "common:tags.tomboy": "Tomboy",
    "common:tags.milf": "MILF",
    "common:tags.mature": "Mature",
    "common:tags.lgbtqPlus": "LGBTQ+",
    "common:tags.english": "English",
    "common:tags.nonEnglish": "Non-English",
    "common:tags.agePlay": "Age Play",
    "common:tags.anal": "Anal",
    "common:tags.anthro": "Anthro",
    "common:tags.bondage": "Bondage",
    "common:tags.cheating": "Cheating",
    "common:tags.chubby": "Chubby",
    "common:tags.cnc": "CNC",
    "common:tags.corruption": "Corruption",
    "common:tags.crossdressing": "Crossdressing",
    "common:tags.fat": "Fat",
    "common:tags.feet": "Feet",
    "common:tags.femalePov": "FemalePOV",
    "common:tags.flatulence": "Flatulence",
    "common:tags.futanari": "Futanari",
    "common:tags.gentleDom": "Gentle Dom",
    "common:tags.giant": "Giant",
    "common:tags.impregnation": "Impregnation",
    "common:tags.inanimate": "Inanimate",
    "common:tags.inflation": "Inflation",
    "common:tags.lactation": "Lactation",
    "common:tags.lowQuality": "Low Quality",
    "common:tags.magic": "Magic",
    "common:tags.malePov": "MalePOV",
    "common:tags.marriedPartner": "Married Partner",
    "common:tags.masochistic": "Masochistic",
    "common:tags.mindControl": "Mind Control",
    "common:tags.mlm": "MLM",
    "common:tags.multipleCharacters": "Multiple Characters",
    "common:tags.muscle": "Muscle",
    "common:tags.mythological": "Mythological",
    "common:tags.nature": "Nature",
    "common:tags.ntr": "NTR",
    "common:tags.omegaverse": "Omegaverse",
    "common:tags.oral": "Oral",
    "common:tags.pregnant": "Pregnant",
    "common:tags.real": "Real",
    "common:tags.sadistic": "Sadistic",
    "common:tags.servant": "Servant",
    "common:tags.sizeDifference": "Size Difference",
    "common:tags.slave": "Slave",
    "common:tags.smell": "Smell",
    "common:tags.specifiedPov": "SpecifiedPOV",
    "common:tags.stepFamily": "Step-Family",
    "common:tags.switch": "Switch",
    "common:tags.trans": "Trans",
    "common:tags.transformation": "Transformation",
    "common:tags.vore": "Vore",
    "common:tags.watersport": "Watersport",
    "common:tags.wlw": "WLW",
    # chatbotFilters
    "chatbotFilters:filterByTag.title": "Filter by Tag",
    "chatbotFilters:filterByTag.placeholder": "Search tags...",
    "chatbotFilters:filterByTag.excludedGroup": "Excluded Tags",
    "chatbotFilters:filterByLanguage.title": "Filter by Language",
    "chatbotFilters:filterByLanguage.placeholder": "Search languages...",
    "chatbotFilters:filterByLanguage.availableInPreferredLanguage": "Preferred Language",
    "chatbotFilters:filterByLanguage.availableInPreferredLanguageDescription": "Show characters matching your language",
    "chatbotFilters:filterByChatSize.title": "Filter by Chat Size",
    "chatbotFilters:filterByChatSize.sizes.small": "Small",
    "chatbotFilters:filterByChatSize.sizes.regular": "Regular",
    "chatbotFilters:filterByChatSize.sizes.medium": "Medium",
    "chatbotFilters:filterByChatSize.sizes.large": "Large",
    "chatbotFilters:filterByDefinitionSize.title": "Definition Size",
    "chatbotFilters:filterByDefinitionSize.sizes.minimal": "Minimal",
    "chatbotFilters:filterByDefinitionSize.sizes.low": "Low",
    "chatbotFilters:filterByDefinitionSize.sizes.mid": "Medium",
    "chatbotFilters:filterByDefinitionSize.sizes.high": "High",
    "chatbotFilters:filterByDefinitionSize.sizes.very": "Very High",
    "chatbotFilters:filterByChat.title": "Filter by Chat",
    "chatbotFilters:filterByChat.with": "With Chat",
    "chatbotFilters:filterByChat.none": "No Chat",
    "chatbotFilters:filterByFeatures.title": "Features",
    "chatbotFilters:filterByFeatures.options.lorebook.label": "Lorebook",
    "chatbotFilters:filterByFeatures.options.lorebook.subtitle": "Characters with attached lorebooks",
    "chatbotFilters:filterByFeatures.options.rulebook.label": "Rulebook",
    "chatbotFilters:filterByFeatures.options.rulebook.subtitle": "Characters with attached rulebooks",
    "chatbotFilters:filterByFeatures.options.voice.label": "Voice",
    "chatbotFilters:filterByFeatures.options.voice.subtitle": "Characters with voice enabled",
    "chatbotFilters:filterByFeatures.options.custom_voice.label": "Custom Voice",
    "chatbotFilters:filterByFeatures.options.custom_voice.subtitle": "Characters with custom voice",
    "chatbotFilters:appliedFilters.clearAll": "Clear All",
    "chatbotFilters:appliedFilters.removeFilter": "Remove Filter",
    "chatbotFilters:filterOption.include": "Include",
    "chatbotFilters:filterOption.exclude": "Exclude",
    "chatbotFilters:filterSearch.noResults": "No matching filters",
    "chatbotFilters:filterToggle.ariaLabel": "Toggle filters",
    "chatbotFilters:filterToggle.appliedCount": "{{count}} applied",
    # search
    "search:placeholder": "Search characters...",
    "search:sortBy.trending": "Trending",
    "search:sortBy.popular": "Most Popular",
    "search:sortBy.topRated": "Top Rated",
    "search:sortBy.latest": "Latest",
    "search:sortBy.oldest": "Oldest",
    "search:sortBy.name": "Name",
    "search:sortBy.entriesAmount": "Entries",
    "search:sortBy.mostAttachedCharacters": "Most Characters",
    "search:sortBy.mostAttachedPersonas": "Most Personas",
    "search:sortBy.mostRules": "Most Rules",
    "search:botContext.discover": "Discover",
    "search:botContext.favorites": "Favorites",
    "search:botContext.myChatbots": "My Characters",
    "search:chatbots.noResults.description": "No characters found matching your filters.",
    "search:chatbots.favorites.noResults.description": "You haven't favorited any characters yet.",
    "search:chatbots.favorites.noResults.cta.exploreChatbots": "Explore Characters",
    "search:lorebooks.noResults.description": "No lorebooks found.",
    "search:web.results.found": "{{count}} results found",
    # user / ftue
    "user:ftue.modal.title": "Who would you like to chat with?",
    "user:ftue.modal.cta.jumpIn": "Jump In",
    "user:ftue.modal.cta.startChatting": "Start Chatting",
    # lorebook
    "lorebook:exploreLorebook.title": "Explore Lorebooks",
    "lorebook:exploreLorebook.description": "Enhance your roleplay with community-made worlds, settings, and lore.",
    "lorebook:exploreLorebook.cta": "Explore Lorebooks",
    "lorebook:createLorebook.upperTitle": "Create Your Own",
    "lorebook:createLorebook.lowerTitle": "Lorebook",
    "lorebook:createLorebook.description": "Build rich worlds, characters, and background lore that dynamically enriches every chat.",
    "lorebook:createLorebook.feature.buildUniverse.title": "Build Your Universe",
    "lorebook:createLorebook.feature.buildUniverse.description": "Define locations, factions, history, and items triggered automatically in conversation.",
    "lorebook:createLorebook.feature.expandEase.title": "Expand With Ease",
    "lorebook:createLorebook.feature.expandEase.description": "Attach your lorebook to any character, persona, or group chat.",
    "lorebook:title.create": "Create Lorebook",
    "lorebook:title.edit": "Edit Lorebook",
    "lorebook:landing.action.startNew.title": "Start from Scratch",
    "lorebook:landing.action.startNew.subtitle": "Create a new lorebook and add entries manually.",
    "lorebook:landing.action.import.title": "Import Lorebook",
    "lorebook:landing.action.import.subtitle": "Import an existing lorebook JSON file.",
    # rulebook
    "rulebook:title.create": "Create Rulebook",
    "rulebook:title.edit": "Edit Rulebook",
    "rulebook:explore.title": "Explore Rulebooks",
    "rulebook:explore.createRulebook": "Create Rulebook",
    "rulebook:create.title": "Create a Rulebook",
    "rulebook:create.subtitle": "Choose how you want to start building your rulebook.",
    "rulebook:create.description": "Design structured RPG systems, stats, meters, and dynamic narrative rules.",
    "rulebook:create.scratch.title": "Start from Scratch",
    "rulebook:create.scratch.subtitle": "Open the Rulebook Editor and design meters, rules, and triggers yourself.",
    "rulebook:create.ai.title": "Generate with AI",
    "rulebook:create.ai.subtitle": "Describe your RPG system and generate a starting rulebook.",
    "rulebookEditor:modal.importHeading": "Import Rulebook",
    "rulebookEditor:modal.importHelp": "Import a rulebook JSON/YAML definition file.",
    "subscription:tier.paid_premium": "Premium",
    # chatbotCard
    "chatbotCard:badge.forYou": "For You",
    "chatbotCard:badge.recommended": "Recommended",
    "chatbotCard:badge.membersCount": "{{count}} members",
    "chatbotCard:dropdown.share": "Share",
    "chatbotCard:dropdown.report": "Report",
    "chatbotCard:dropdown.blockCreator": "Block Creator",
    "chatbotCard:dropdown.deleteChatbot": "Delete Character",
    "chatbotCard:dropdown.lessLikeThis": "Show less like this",
    "chatbotCard:dropdown.lessLikeThis.toast.success": "Preferences updated",
    "chatbotCard:tooltip.definitionVisible": "Definition visible",
    "chatbotCard:tooltip.definitionHidden": "Definition hidden",
    "chatbotCard:tooltip.hasChat": "Existing chat",
    "chatbotCard:tooltip.imageGen": "Image generation",
    "chatbotCard:tooltip.like": "Like",
    "chatbotCard:tooltip.unlike": "Unlike",
    "chatbotCard:tooltip.lorebookAttached": "Lorebook attached",
    "chatbotCard:tooltip.lorebookAttachedToast": "Lorebook attached",
    "chatbotCard:tooltip.moreActions": "More actions",
    # meta
    "meta:home.title": "SpicyChat.ai — AI Roleplay & Character Chat",
    "meta:home.description": "Chat with AI characters on SpicyChat.ai.",
    "meta:chats.title": "Chats | SpicyChat.ai",
    "meta:chat.title": "Chat | SpicyChat.ai",
    "meta:login.title": "Sign In | SpicyChat.ai",
    "meta:lorebookCreate.title": "Create Lorebook | SpicyChat.ai",
    "meta:lorebookEdit.title": "Edit Lorebook | SpicyChat.ai",
    "meta:myLorebooks.title": "My Lorebooks | SpicyChat.ai",
    "meta:myRulebooks.title": "My Rulebooks | SpicyChat.ai",
    "meta:createCharacter.title": "Create Character | SpicyChat.ai",
    "meta:createGroup.title": "Create Group | SpicyChat.ai",
    "meta:createPersona.title": "Create Persona | SpicyChat.ai",
    "meta:createVoice.title": "Create Voice | SpicyChat.ai",
    "meta:myCharacters.title": "My Characters | SpicyChat.ai",
    "meta:myGroups.title": "My Groups | SpicyChat.ai",
    "meta:myPersonas.title": "My Personas | SpicyChat.ai",
    "meta:myGallery.title": "My Gallery | SpicyChat.ai",
    "meta:myVoices.title": "My Voices | SpicyChat.ai",
    "meta:favorites.chatbots.title": "Favorites | SpicyChat.ai",
    "meta:recommendedBots.title": "Recommendations | SpicyChat.ai",
    "meta:creatorLeaderboard.title": "Leaderboard | SpicyChat.ai",
    "meta:userProfile.title": "Profile | SpicyChat.ai",
    # error
    "error:title.somethingWentWrong": "Something went wrong",
    "error:description.refreshOrTryLater": "Please refresh the page or try again later.",
    "error:cta.tryAgain": "Try Again",
    "error:fallbackError": "An unexpected error occurred.",
}

CURATED_TR = dict(CURATED_EN)
CURATED_TR.update({
    # Sol Menü (appMenu)
    "appMenu:home": "Ana Sayfa",
    "appMenu:discovery": "Keşfet",
    "appMenu:chats": "Sohbetler",
    "appMenu:gallery": "Galeri",
    "appMenu:myGallery": "Galerim",
    "appMenu:myPersonas": "Personalarım",
    "appMenu:help": "Yardım",
    "appMenu:subscribe": "Abone Ol",
    "appMenu:badges.new": "YENİ",
    "appMenu:badges.beta": "BETA",
    "appMenu:chatbots.create": "Oluştur",
    "appMenu:chatbots.chatbot": "Karakter",
    "appMenu:chatbots.chatbots": "Karakterler",
    "appMenu:chatbots.group": "Grup",
    "appMenu:chatbots.groups": "Gruplar",
    "appMenu:chatbots.lorebook": "Lorebook",
    "appMenu:chatbots.lorebooks": "Lorebook'lar",
    "appMenu:chatbots.rulebook": "Rulebook",
    "appMenu:chatbots.rulebooks": "Rulebook'lar",
    "appMenu:chatbots.voice": "Ses",
    "appMenu:chatbots.voices": "Sesler",
    "appMenu:chatbots.image": "Görsel",
    "appMenu:chatbots.myCreations": "Oluşturduklarım",
    "appMenu:chatbots.favorites": "Favoriler",
    "appMenu:chatbots.recommendations": "Öneriler",
    "appMenu:chatbots.leaderboard": "Liderlik Tablosu",
    "appMenu:chatbots.blockedCreators": "Engellenen Oluşturucular",
    "appMenu:footer.terms": "Koşullar",
    "appMenu:footer.privacy": "Gizlilik",
    "appMenu:footer.refunds": "İadeler",
    "appMenu:footer.reporting": "Bildir",
    "appMenu:footer.guidelines": "Kurallar",
    "appMenu:footer.support": "Destek",
    "appMenu:footer.affiliates": "Ortaklık",
    "appMenu:signOut": "Çıkış Yap",

    # Alt Bilgi Menüleri (appFooter)
    "appFooter:resources.title": "Kaynaklar",
    "appFooter:resources.blog": "Blog",
    "appFooter:resources.complaints": "Şikayetler",
    "appFooter:resources.login": "Giriş Yap",
    "appFooter:resources.privacy": "Gizlilik Politikası",
    "appFooter:resources.refund": "İade Politikası",
    "appFooter:resources.support": "Destek",
    "appFooter:resources.terms": "Kullanım Koşulları",
    "appFooter:community.title": "Topluluk",
    "appFooter:community.affiliate": "Ortaklık",
    "appFooter:community.guidelines": "Topluluk Kuralları",
    "appFooter:community.report": "İçerik Bildir",
    "appFooter:joinUs.title": "Bize Katıl",
    "appFooter:legal.label": "Yasal",

    # Genel UI (common)
    "common:NSFW": "NSFW",
    "common:signIn": "Giriş Yap",
    "common:signOut": "Çıkış Yap",
    "common:login": "Giriş Yap",
    "common:createFreeAccount": "Ücretsiz Hesap Oluştur",
    "common:getPremiumLabel": "Premium Al",
    "common:all": "Tümü",
    "common:active": "Aktif",
    "common:add": "Ekle",
    "common:search": "Ara",
    "common:cancel": "İptal",
    "common:close": "Kapat",
    "common:continue": "Devam Et",
    "common:save": "Kaydet",
    "common:create": "Oluştur",
    "common:generate": "Üret",
    "common:upload": "Yükle",
    "common:delete": "Sil",
    "common:edit": "Düzenle",
    "common:back": "Geri",
    "common:next": "İleri",
    "common:share": "Paylaş",
    "common:report": "Bildir",
    "common:chatNow": "Sohbete Başla",
    "common:loadMore": "Daha Fazla Yükle",
    "common:noResultsFound": "Sonuç Bulunamadı",
    "common:results.found": "{{count}} sonuç bulundu",
    "common:default": "Varsayılan",
    "common:retry": "Tekrar Dene",
    "common:dismiss": "Kapat",
    "common:chatbots": "Karakterler",
    "common:notFound.title": "Sayfa Bulunamadı",
    "common:notFound.description": "Aradığınız sayfa bulunamadı.",
    "common:notFound.cta.backToHome": "Ana Sayfaya Dön",
    "common:somethingWentWrong": "Bir şeyler ters gitti",
    "common:partnerNavigation.profile": "Profil",
    "common:public": "Herkese Açık",
    "common:private": "Özel",
    "common:unlisted": "Liste Dışı",
    "common:optional": "İsteğe Bağlı",
    "common:required": "Zorunlu",
    "common:actionRequired": "İşlem Gerekli",
    "common:accessDenied.title": "Erişim Reddedildi",
    "common:networkError.title": "Ağ Hatası",
    "common:modal.unsavedChanges.title": "Kaydedilmemiş Değişiklikler",
    "common:modal.unsavedChanges.message": "Kaydedilmemiş değişiklikleriniz var. Çıkmak istediğinize emin misiniz?",
    "common:languages.english": "İngilizce",
    "common:languages.turkish": "Türkçe",
    "common:languages.german": "Almanca",
    "common:languages.spanish": "İspanyolca",
    "common:languages.french": "Fransızca",
    "common:languages.portuguese": "Portekizce",
    "common:languages.russian": "Rusça",
    "common:languages.arabic": "Arapça",
    "common:languages.hindi": "Hintçe",
    "common:languages.korean": "Korece",
    "common:languages.japanese": "Japonca",
    "common:languages.chinese": "Çince",
    "common:languages.italian": "İtalyanca",
    "common:languages.polish": "Lehçe",
    "common:tags.all": "Tümü",
    "common:tags.female": "Kadın",
    "common:tags.male": "Erkek",
    "common:tags.nonBinary": "Non-Binary",
    "common:tags.action": "Aksiyon",
    "common:tags.adventure": "Macera",
    "common:tags.aiAssistant": "Yapay Zeka Asistanı",
    "common:tags.anime": "Anime",
    "common:tags.comedy": "Komedi",
    "common:tags.drama": "Dram",
    "common:tags.english": "İngilizce",
    "common:tags.fantasy": "Fantastik",
    "common:tags.fictionalMedia": "Kurgu Medya",
    "common:tags.friend": "Arkadaş",
    "common:tags.game": "Oyun",
    "common:tags.gothic": "Gotik",
    "common:tags.hero": "Kahraman",
    "common:tags.historical": "Tarihi",
    "common:tags.horror": "Korku",
    "common:tags.magic": "Büyü",
    "common:tags.mature": "Yetişkin",
    "common:tags.monster": "Canavar",
    "common:tags.mystery": "Gizem",
    "common:tags.mythological": "Mitolojik",
    "common:tags.nature": "Doğa",
    "common:tags.nonEnglish": "İngilizce Dışı",
    "common:tags.originalCharacter": "Özgün Karakter",
    "common:tags.partner": "Partner",
    "common:tags.real": "Gerçekçi",
    "common:tags.romantic": "Romantik",
    "common:tags.roommate": "Oda Arkadaşı",
    "common:tags.rpg": "RPG",
    "common:tags.scenario": "Senaryo",
    "common:tags.sciFi": "Bilim Kurgu",
    "common:tags.simulator": "Simülatör",
    "common:tags.supernatural": "Doğaüstü",
    "common:tags.villain": "Kötü Karakter",
    "common:tags.wholesome": "Samimi",

    # Filtre & Sıralama Menüleri (chatbotFilters & search)
    "chatbotFilters:filterByTag.title": "Etikete Göre Filtrele",
    "chatbotFilters:filterByTag.placeholder": "Etiket ara...",
    "chatbotFilters:filterByTag.excludedGroup": "Hariç Tutulan Etiketler",
    "chatbotFilters:filterByLanguage.title": "Dile Göre Filtrele",
    "chatbotFilters:filterByLanguage.placeholder": "Dil ara...",
    "chatbotFilters:filterByLanguage.availableInPreferredLanguage": "Tercih Edilen Dil",
    "chatbotFilters:filterByLanguage.availableInPreferredLanguageDescription": "Dilinize uygun karakterleri göster",
    "chatbotFilters:filterByLanguage.preferredLanguageLocked": "Tercih edilen dil kilitli",
    "chatbotFilters:filterByChatSize.title": "Sohbet Boyutuna Göre Filtrele",
    "chatbotFilters:filterByChatSize.sizes.small": "Küçük",
    "chatbotFilters:filterByChatSize.sizes.regular": "Normal",
    "chatbotFilters:filterByChatSize.sizes.medium": "Orta",
    "chatbotFilters:filterByChatSize.sizes.large": "Büyük",
    "chatbotFilters:filterByDefinitionSize.title": "Tanım Boyutuna Göre Filtrele",
    "chatbotFilters:filterByDefinitionSize.sizes.minimal": "Minimal",
    "chatbotFilters:filterByDefinitionSize.sizes.low": "Düşük",
    "chatbotFilters:filterByDefinitionSize.sizes.mid": "Orta",
    "chatbotFilters:filterByDefinitionSize.sizes.high": "Yüksek",
    "chatbotFilters:filterByDefinitionSize.sizes.very": "Çok Yüksek",
    "chatbotFilters:filterByChat.title": "Sohbete Göre Filtrele",
    "chatbotFilters:filterByChat.with": "Sohbeti Olanlar",
    "chatbotFilters:filterByChat.none": "Sohbeti Olmayanlar",
    "chatbotFilters:filterByFeatures.title": "Özellikler",
    "chatbotFilters:filterByFeatures.options.lorebook.label": "Lorebook",
    "chatbotFilters:filterByFeatures.options.lorebook.subtitle": "Lorebook bağlı karakterler",
    "chatbotFilters:filterByFeatures.options.rulebook.label": "Rulebook",
    "chatbotFilters:filterByFeatures.options.rulebook.subtitle": "Rulebook bağlı karakterler",
    "chatbotFilters:filterByFeatures.options.voice.label": "Ses",
    "chatbotFilters:filterByFeatures.options.voice.subtitle": "Ses destekli karakterler",
    "chatbotFilters:filterByFeatures.options.custom_voice.label": "Özel Ses",
    "chatbotFilters:filterByFeatures.options.custom_voice.subtitle": "Özel sesli karakterler",
    "chatbotFilters:appliedFilters.clearAll": "Tümünü Temizle",
    "chatbotFilters:appliedFilters.removeFilter": "Filtreyi Kaldır",
    "chatbotFilters:filterOption.include": "Dahil Et",
    "chatbotFilters:filterOption.exclude": "Hariç Tut",
    "chatbotFilters:filterSearch.noResults": "Eşleşen filtre yok",
    "chatbotFilters:filterToggle.ariaLabel": "Filtreleri aç/kapat",
    "chatbotFilters:filterToggle.appliedCount": "{{count}} filtre",
    "search:placeholder": "Karakter ara...",
    "search:sortBy.trending": "Trendler",
    "search:sortBy.popular": "En Popüler",
    "search:sortBy.topRated": "En Yüksek Puanlı",
    "search:sortBy.latest": "En Yeni",
    "search:sortBy.oldest": "En Eski",
    "search:sortBy.name": "İsim",
    "search:sortBy.entriesAmount": "Girdi Sayısı",
    "search:sortBy.mostAttachedCharacters": "En Çok Karakter",
    "search:sortBy.mostAttachedPersonas": "En Çok Persona",
    "search:sortBy.mostRules": "En Çok Kural",
    "search:botContext.discover": "Keşfet",
    "search:botContext.favorites": "Favoriler",
    "search:botContext.myChatbots": "Karakterlerim",
    "search:web.results.found": "{{count}} sonuç bulundu",
    "search:chatbots.noResults.description": "Henüz karakter bulunmuyor.",
    "search:chatbots.favorites.noResults.description": "Henüz favori karakteriniz yok.",
    "search:chatbots.favorites.noResults.cta.exploreChatbots": "Karakterleri Keşfet",
    "search:groups.favorites.noResults.description": "Henüz favori grubunuz yok.",
    "search:groups.favorites.noResults.cta.exploreGroups": "Grupları Keşfet",
    "search:lorebooks.favorites.noResults.description": "Henüz favori lorebook'unuz yok.",
    "search:lorebooks.favorites.noResults.cta.exploreLorebooks": "Lorebook'ları Keşfet",
    "search:lorebooks.noResults.description": "Henüz lorebook bulunmuyor.",

    # Oluşturduklarım (myCreation) — 1. Madde: Tüm boş durum butonları "Oluştur"
    "myCreation:page.title": "Oluşturduklarım",
    "myCreation:page.chatbots": "Karakterlerim",
    "myCreation:page.yourDrafts": "Taslaklarınız",
    "myCreation:page.draftsCount": "{{count}} taslak",
    "myCreation:page.yourGroupChatDrafts": "Grup Sohbeti Taslaklarınız",
    "myCreation:page.noGroupChatDrafts": "Grup Taslağı Yok",
    "myCreation:page.noGroupChatDraftsDescription": "Henüz kaydedilmiş grup sohbeti taslağınız yok.",
    "myCreation:tab.chatbots": "Karakterler",
    "myCreation:tab.lorebooks": "Lorebook'lar",
    "myCreation:tab.rulebooks": "Rulebook'lar",
    "myCreation:tab.groupchats": "Gruplar",
    "myCreation:tab.voices": "Sesler",
    "myCreation:emptyState.default.buttonText": "Oluştur",
    "myCreation:emptyState.default.description": "Henüz bir karakter oluşturmadınız.",
    "myCreation:emptyState.groupchat.buttonText": "Oluştur",
    "myCreation:emptyState.groupchat.description": "Henüz bir grup sohbeti oluşturmadınız.",
    "myCreation:emptyState.lorebook.buttonText": "Oluştur",
    "myCreation:emptyState.lorebook.description": "Henüz bir lorebook oluşturmadınız.",
    "myCreation:emptyState.voice.buttonText": "Oluştur",
    "myCreation:emptyState.voice.description": "Henüz bir ses oluşturmadınız.",
    "myCreation:emptyState.search.description": "Aramanızla eşleşen sonuç bulunamadı.",
    "myCreation:filter.all": "Tümü",
    "myCreation:filter.public": "Herkese Açık",
    "myCreation:filter.private": "Özel",
    "myCreation:filter.unlisted": "Liste Dışı",
    "myCreation:filter.underReview": "İncelemede",
    "myCreation:filter.actionRequired": "İşlem Gerekli",
    "myCreation:sort.latest": "En Yeni",
    "myCreation:sort.oldest": "En Eski",
    "myCreation:sort.name": "İsim",
    "myCreation:sort.recentlyUpdated": "Son Güncellenen",
    "myCreation:sort.topRated": "En Yüksek Puanlı",
    "myCreation:search.lorebooks": "Lorebook ara...",
    "myCreation:card.actions.edit": "Düzenle",
    "myCreation:card.actions.clone": "Klonla",
    "myCreation:card.actions.preview": "Önizle",
    "myCreation:card.actions.remove": "Kaldır",
    "myCreation:card.actions.report": "Bildir",
    "myCreation:card.groupDraft": "Grup Taslağı",
    "myCreation:card.untitledGroup": "İsimsiz Grup",
    "myCreation:card.statusBadge.public": "Herkese Açık",
    "myCreation:card.statusBadge.private": "Özel",
    "myCreation:card.statusBadge.unlisted": "Liste Dışı",
    "myCreation:card.statusBadge.draft": "Taslak",
    "myCreation:card.statusBadge.review": "İncelemede",
    "myCreation:card.statusBadge.needsReview": "İnceleme Gerekli",
    "myCreation:card.statusBadge.action": "İşlem Gerekli",
    "myCreation:card.label.actionRequired": "İşlem Gerekli",
    "myCreation:card.label.underReview": "İncelemede",
    "myCreation:card.label.underManualReview": "Manuel İncelemede",
    "myCreation:modal.removeChatbot.title": "Karakteri Sil",
    "myCreation:modal.removeChatbot.description": "Bu karakteri silmek istediğinize emin misiniz?",
    "myCreation:modal.removeGroup.title": "Grubu Sil",
    "myCreation:modal.removeLorebook.title": "Lorebook'u Sil",
    "myCreation:modal.removeLorebook.description": "Bu lorebook'u silmek istediğinize emin misiniz?",
    "myCreation:modal.removeVoice.title": "Sesi Sil",
    "chat:chatInput.menu.attachImage": "Görsel Ekle",
    "chat:chatInput.menu.webSearch": "Web Araması",
    "chat:chatInput.menu.command": "Komut (/cmd)",
    "chat:chatInput.menu.suggestReply": "Yanıt Öner",
    "chat:chatInput.menu.generateImage": "Görsel Üret",
    "chat:page.input.imageUpload.toast.error": "Görsel yüklenemedi",
    "myCreation:modal.removeVoice.description": "Bu sesi silmek istediğinize emin misiniz?",

    # Sohbetler Sayfası (chats)
    "chats:page.header.title": "Sohbetler",
    "chats:page.common.button.manage": "Yönet",
    "chats:page.common.button.removeSelected": "Seçilenleri Sil",
    "chats:page.common.search.placeholder": "Sohbetlerde ara...",
    "chats:page.common.view.more": "Daha Fazla Göster",
    "chats:page.common.view.less": "Daha Az Göster",
    "chats:page.common.conversationCount": "{{count}} sohbet",
    "chats:page.recent.button.exploreChatbots": "Karakterleri Keşfet",
    "chats:page.recent.emptyResult.title": "Henüz sohbet yok",
    "chats:page.recent.emptyResult.description": "Bir karakterle sohbet başlattığınızda burada görünecektir.",
    "chats:page.recent.noResultsFound.title": "Sonuç bulunamadı",
    "chats:page.recent.noResultsFound.description": "Aramanızla eşleşen sohbet bulunamadı.",
    "chats:page.saved.title": "Kaydedilen Sohbetler",
    "chats:page.saved.emptyResult.title": "Kaydedilen sohbet yok",
    "chats:page.saved.emptyResult.description": "Kaydettiğiniz sohbetler burada listelenir.",
    "chats:page.sort.ariaLabel": "Sırala",
    "chats:page.sort.recent": "En Son",
    "chats:page.sort.oldest": "En Eski",
    "chats:page.sort.mostMessages": "En Çok Mesaj",

    # Galeri (gallery)
    "gallery:emptyState.title": "Galeri Boş",
    "gallery:emptyState.description": "Ürettiğiniz veya yüklediğiniz görseller burada görünecektir.",
    "gallery:loadError.message": "Galeri yüklenemedi.",
    "gallery:grid.loading": "Yükleniyor...",
    "gallery:selection.select": "Seç",
    "gallery:selection.selectAll": "Tümünü Seç",
    "gallery:selection.cancel": "İptal",
    "gallery:selection.delete": "Sil",
    "gallery:selection.selectedCount": "{{count}} seçildi",
    "gallery:selection.deleteConfirmation.heading": "Görselleri Sil",
    "gallery:selection.deleteConfirmation.message": "Seçili görselleri silmek istediğinize emin misiniz?",
    "gallery:selection.deleteConfirmation.confirm": "Sil",
    "gallery:mediaFilePreview.open": "Aç",
    "gallery:mediaFilePreview.copyLink": "Bağlantıyı Kopyala",
    "gallery:mediaFilePreview.linkCopied": "Bağlantı kopyalandı",
    "gallery:mediaFilePreview.character": "Karakter",

    # Personalar (personas)
    "personas:page.title": "Personalarım",
    "personas:page.button.createNew": "Oluştur",
    "personas:page.button.goBack": "Geri Dön",
    "personas:page.createPersona.title": "Persona Oluştur",
    "personas:page.editPersona.title": "Persona Düzenle",
    "personas:form.name.label": "İsim",
    "personas:form.name.placeholder": "Persona adını girin",
    "personas:form.name.helperText": "Sohbetlerde kullanılacak isim.",
    "personas:form.highlight.label": "Özellikler / Tanım",
    "personas:form.highlight.placeholder": "Karakterlerin sizin hakkınızda bilmesini istediğiniz detaylar...",
    "personas:form.highlight.helperText": "Personanızın görünüşü ve kişiliği hakkında kısa bilgiler.",
    "personas:form.avatar.helperText": "Persona için bir profil görseli seçin.",
    "personas:form.setAsDefaultPersona": "Varsayılan persona olarak ayarla",
    "personas:form.button.create": "Oluştur",
    "personas:form.button.update": "Güncelle",
    "personas:personaCard.dropdown.makeDefault": "Varsayılan Yap",
    "personas:modal.deletePersona.title": "Personayı Sil",
    "personas:modal.deletePersona.description": "Bu personayı silmek istediğinize emin misiniz?",
    "personas:form.lorebook.picker.empty.title": "Lorebook Yok",
    "personas:form.lorebook.picker.empty.description": "Henüz bağlanacak bir lorebook oluşturmadınız.",
    "personas:form.lorebook.picker.action.newLorebook": "Yeni Lorebook Oluştur",

    # Favoriler & Koleksiyonlar (chatbot:page.favorites.*)
    "chatbot:page.favorites.title": "Favoriler",
    "chatbot:page.favorites.chatbots": "Favori Karakterler",
    "chatbot:favorites.title": "Favoriler",
    "chatbot:favorites.chatbots": "Karakterler",
    "chatbot:page.favorites.collections.emptyFavoritesTitle": "Favori Bulunmuyor",
    "chatbot:page.favorites.collections.emptyFavorites": "Henüz favorilere eklenmiş bir karakter yok.",
    "chatbot:page.favorites.collections.emptyCollectionTitle": "Koleksiyon Boş",
    "chatbot:page.favorites.collections.emptyCollection": "Bu koleksiyonda henüz karakter yok.",
    "chatbot:page.favorites.collections.newCollection": "Yeni Koleksiyon",
    "chatbot:page.favorites.collections.newShort": "Yeni",
    "chatbot:page.favorites.collections.menu.label": "Koleksiyon Menüsü",
    "chatbot:page.favorites.collections.menu.rename": "Yeniden Adlandır",
    "chatbot:page.favorites.collections.menu.delete": "Sil",
    "chatbot:page.favorites.collections.menu.selectBots": "Karakter Seç",

    # Karakter Oluştur / Düzenle Formu (chatbot)
    "chatbot:page.create.title": "Karakter Oluştur",
    "chatbot:page.create.creationGuide": "Oluşturma Rehberi",
    "chatbot:page.create.createButtonLabel": "Oluştur",
    "chatbot:page.create.draftButtonLabel.save": "Taslak Olarak Kaydet",
    "chatbot:page.create.draftButtonLabel.update": "Taslağı Güncelle",
    "chatbot:page.edit.saveButtonLabel": "Kaydet",
    "chatbot:editChatbot.title": "Karakter Düzenle",
    "chatbot:editChatbot.creationGuide": "Oluşturma Rehberi",
    "chatbot:form.label.name": "İsim",
    "chatbot:form.description.name": "Karakterin sohbetlerde görünecek adı.",
    "chatbot:form.placeholder.name": "Karakter adını girin",
    "chatbot:form.label.title": "Başlık / Kısa Açıklama",
    "chatbot:form.description.title": "Karakteri özetleyen kısa başlık veya açıklama.",
    "chatbot:form.placeholder.title": "Karakter hakkında kısa bir açıklama",
    "chatbot:form.label.persona": "Kişilik (Persona)",
    "chatbot:form.description.persona": "Karakterin kişiliği, geçmişi, konuşma tarzı ve kuralları.",
    "chatbot:form.placeholder.persona": "Karakterin kişiliğini, geçmişini ve davranışlarını tanımlayın...",
    "chatbot:form.label.greeting": "Karşılama Mesajı",
    "chatbot:form.description.greeting": "Yeni bir sohbet başladığında karakterin göndereceği ilk mesaj.",
    "chatbot:form.placeholder.greeting": "Karakterin sohbeti başlatacağı ilk mesaj...",
    "chatbot:form.label.scenario": "Senaryo",
    "chatbot:form.description.scenario": "Sohbetin geçtiği ortam, zaman ve bağlam.",
    "chatbot:form.placeholder.scenario": "Sohbetin geçtiği ortam ve durum...",
    "chatbot:form.label.dialogue": "Örnek Diyalog",
    "chatbot:form.description.dialogue": "Karakterin nasıl konuştuğunu gösteren örnek diyaloglar.",
    "chatbot:form.placeholder.dialogue": "Karakterin konuşma tarzını gösteren örnek mesajlar...",
    "chatbot:form.label.avatar": "Avatar Görseli",
    "chatbot:form.description.avatar": "Karakter için bir profil görseli oluşturun veya yükleyin.",
    "chatbot:form.label.tags": "Etiketler",
    "chatbot:form.description.tags": "Karakteri tanımlayan en fazla 12 etiket seçin.",
    "chatbot:form.placeholder.tags": "Etiket seçin...",
    "chatbot:form.label.visibility": "Görünürlük",
    "chatbot:visibility.button.public": "Herkese Açık",
    "chatbot:visibility.button.private": "Özel",
    "chatbot:visibility.button.hidden": "Liste Dışı",
    "chatbot:visibility.public": "Herkes bu karakteri görebilir ve sohbet edebilir.",
    "chatbot:visibility.private": "Sadece siz bu karakteri görebilir ve sohbet edebilirsiniz.",
    "chatbot:visibility.hidden": "Sadece bağlantıya sahip kişiler erişebilir.",
    "chatbot:form.label.definitionVisibility": "Tanım Görünürlüğü",
    "chatbot:form.description.definitionVisibility": "Diğer kullanıcıların karakter tanımını görebilmesine izin ver.",
    "chatbot:form.label.allowInGroups": "Grup Sohbetlerine İzin Ver",
    "chatbot:form.description.allowInGroups": "Bu karakterin grup sohbetlerine eklenmesine izin ver.",
    "chatbot:form.label.importCharacterCard": "Karakter Kartı İçe Aktar",
    "chatbot:form.description.importCharacterCard": "Mevcut bir JSON veya PNG karakter kartını içe aktarın.",
    "chatbot:form.label.importButton": "İçe Aktar",
    "chatbot:form.label.charactersCount": "{{count}}/{{max}} karakter",
    "chatbot:form.label.tokens": "{{count}} token",
    "chatbot:form.tokens": "Token",
    "chatbot:form.tokensMessage": "Karakter tanımının sohbet belleğinde kaplayacağı tahmini token sayısı.",
    "chatbot:form.guidelines.prefix": "Okudum ve kabul ediyorum:",
    "chatbot:form.guidelines.link": "Topluluk Kuralları",
    "chatbot:form.toast.chatbotSaved": "Taslak kaydedildi",
    "chatbot:form.validation.avatar": "Lütfen bir avatar görseli seçin.",
    "chatbot:form.validation.guidelines": "Devam etmek için topluluk kurallarını kabul etmelisiniz.",
    "chatbot:validation.field.required": "Bu alan zorunludur.",
    "chatbot:validation.field.minLength": "En az {{minLength}} karakter olmalıdır.",
    "chatbot:validation.tags.minLength": "Herkese açık karakterler için en az {{minLength}} etiket seçin.",
    "chatbot:form.advancedButton": "Gelişmiş Ayarlar",

    # Grup Oluştur / Düzenle Formu (createGroup)
    "createGroup:page.title": "Grup Oluştur",
    "createGroup:page.editTitle": "Grubu Düzenle",
    "createGroup:form.field.name.label": "Grup Adı",
    "createGroup:form.field.name.placeholder": "Grup adını girin",
    "createGroup:form.field.title.label": "Başlık",
    "createGroup:form.field.title.placeholder": "Grup hakkında kısa açıklama",
    "createGroup:form.field.scenario.label": "Senaryo",
    "createGroup:form.field.scenario.placeholder": "Grup sohbetinin geçtiği senaryo...",
    "createGroup:form.field.greeting.label": "Karşılama Mesajı",
    "createGroup:form.field.greeting.placeholder": "Sohbeti başlatan ilk mesaj...",
    "createGroup:form.field.firstMessage.label": "İlk Mesaj",
    "createGroup:form.field.coverImage.label": "Kapak Görseli",
    "createGroup:form.field.groupMembers.title": "Grup Üyeleri",
    "createGroup:form.field.members.label": "Üyeler",
    "createGroup:form.field.members.secondaryLabel.add": "Üye Ekle",
    "createGroup:form.field.members.secondaryLabel.edit": "Üyeleri Düzenle",
    "createGroup:form.field.members.secondaryLabel.addRemove": "Üye Ekle / Kaldır",
    "createGroup:form.field.tags.label": "Etiketler",
    "createGroup:form.field.visibility.label": "Görünürlük",
    "createGroup:form.field.visibility.public.label": "Herkese Açık",
    "createGroup:form.field.visibility.private.label": "Özel",
    "createGroup:form.field.visibility.unlisted.label": "Liste Dışı",
    "createGroup:form.button.createAndChat": "Oluştur ve Sohbet Et",
    "createGroup:form.button.saveAsDraft": "Taslak Olarak Kaydet",
    "createGroup:form.button.updateDraft": "Taslağı Güncelle",
    "createGroup:form.button.updateGroup": "Grubu Güncelle",
    "createGroup:form.button.saveMembers": "Üyeleri Kaydet",

    # Keşfet (discover)
    "discover:discover.seeAll": "Tümünü Gör",
    "discover:discover.createCharacter.title": "Kendi Karakterini Oluştur",
    "discover:discover.createCharacter.description": "Hayalindeki karakteri tasarla ve hemen sohbete başla.",
    "discover:discover.createCharacter.cta": "Oluştur",
    "discover:tagCloud.title": "Etiketlere Göre Keşfet",
    "discover:tagCloud.subtitle": "İlgi alanına göre kategorilere göz at",

    # Lorebook Menüleri ve Formu (lorebook)
    "lorebook:exploreLorebook.title": "Lorebook'ları Keşfet",
    "lorebook:exploreLorebook.description": "Topluluk tarafından oluşturulan dünyalar ve senaryolarla rol yapma deneyimini zenginleştir.",
    "lorebook:exploreLorebook.cta": "Lorebook'ları Keşfet",
    "lorebook:createLorebook.upperTitle": "Kendi Dünyanı Oluştur",
    "lorebook:createLorebook.lowerTitle": "Lorebook",
    "lorebook:createLorebook.description": "Sohbetlerini dinamik olarak zenginleştiren dünyalar, mekanlar ve hikayeler oluştur.",
    "lorebook:createLorebook.feature.buildUniverse.title": "Evrenini İnşa Et",
    "lorebook:createLorebook.feature.buildUniverse.description": "Sohbet sırasında otomatik tetiklenen mekanlar, gruplar ve arka plan bilgileri tanımla.",
    "lorebook:createLorebook.feature.expandEase.title": "Kolayca Genişlet",
    "lorebook:createLorebook.feature.expandEase.description": "Lorebook'unu istediğin karakter, persona veya grup sohbetine bağla.",
    "lorebook:title.create": "Lorebook Oluştur",
    "lorebook:title.edit": "Lorebook Düzenle",
    "lorebook:landing.action.startNew.title": "Sıfırdan Başla",
    "lorebook:landing.action.startNew.subtitle": "Yeni bir lorebook oluştur ve girdilerini elle ekle.",
    "lorebook:landing.action.import.title": "Lorebook İçe Aktar",
    "lorebook:landing.action.import.subtitle": "Mevcut bir lorebook JSON dosyasını içe aktar.",
    "lorebook:form.tab.details": "Detaylar",
    "lorebook:form.tab.entries": "Girdiler",
    "lorebook:form.field.name.label": "İsim",
    "lorebook:form.field.name.placeholder": "Lorebook adını girin",
    "lorebook:form.field.description.label": "Açıklama",
    "lorebook:form.field.description.placeholder": "Bu lorebook ne hakkında?",
    "lorebook:form.field.coverImage.label": "Kapak Görseli",
    "lorebook:form.field.tags.label": "Etiketler",
    "lorebook:form.field.tags.placeholder": "Etiket ekleyin...",
    "lorebook:form.field.visibility.label": "Görünürlük",
    "lorebook:form.field.visibility.public": "Herkese Açık",
    "lorebook:form.field.visibility.private": "Özel",
    "lorebook:form.field.visibility.unlisted": "Liste Dışı",
    "lorebook:form.button.addEntry": "Girdi Ekle",
    "lorebook:form.button.create": "Oluştur",
    "lorebook:form.button.createContinue": "Oluştur ve Devam Et",
    "lorebook:form.button.save": "Kaydet",
    "lorebook:form.button.review": "İncelemeye Gönder",
    "lorebook:entries.emptyState": "Henüz girdi eklenmedi.",
    "lorebook:entries.noResultsForSearch": "Eşleşen girdi bulunamadı.",
    "lorebook:entries.sort.latest": "En Yeni",
    "lorebook:entries.sort.oldest": "En Eski",
    "lorebook:entries.sort.name": "İsim",
    "lorebook:entries.sort.priority": "Öncelik",
    "lorebook:modal.onboarding.title": "Lorebook Rehberi",
    "lorebook:modal.action.attach": "Bağla",
    "lorebook:modal.action.cancel": "İptal",
    "lorebook:modal.action.replace": "Değiştir",
    "lorebook:modal.entry.title.add": "Girdi Ekle",
    "lorebook:modal.entry.title.edit": "Girdiyi Düzenle",
    "lorebook:modal.entry.title.view": "Girdiyi Görüntüle",
    "lorebook:modal.entry.field.name.label": "Girdi Adı",
    "lorebook:modal.entry.field.keywords.label": "Anahtar Kelimeler",
    "lorebook:modal.entry.field.content.label": "İçerik",
    "lorebook:modal.entry.action.save": "Kaydet",
    "lorebook:modal.entry.action.update": "Güncelle",

    # Rulebook Menüleri ve Editörü (rulebook & rulebookEditor)
    "rulebook:title.create": "Rulebook Oluştur",
    "rulebook:title.edit": "Rulebook Düzenle",
    "rulebook:explore.title": "Rulebook'lar",
    "rulebook:explore.createRulebook": "Oluştur",
    "rulebook:explore.tabExplore": "Keşfet",
    "rulebook:explore.tabMyRulebooks": "Rulebook'larım",
    "rulebook:list.searchPlaceholder": "Rulebook ara...",
    "rulebook:intro.title": "Rulebook Nedir?",
    "rulebook:intro.studioTitle": "Rulebook Nedir?",
    "rulebook:intro.emptyBody": "Henüz bir rulebook oluşturmadınız.",
    "rulebook:intro.myBody": "Oluşturduğunuz rulebook'ları burada yönetebilirsiniz.",
    "rulebook:intro.howItWorks": "Nasıl Çalışır?",
    "rulebook:intro.readGuide": "Rehberi Oku",
    "rulebook:card.noCover": "Kapak yok",
    "rulebook:card.addDescription": "Açıklama ekle",
    "rulebook:create.title": "Rulebook Oluştur",
    "rulebook:create.subtitle": "Rulebook oluşturmaya nasıl başlamak istediğini seç.",
    "rulebook:create.description": "Sayaçlar, istatistikler ve dinamik oyun kurallarıyla yapılandırılmış rol yapma sistemleri tasarla.",
    "rulebook:create.scratch.title": "Sıfırdan Başla",
    "rulebook:create.scratch.subtitle": "Rulebook Editörünü aç; sayaçları, kuralları ve tetikleyicileri kendin tasarla.",
    "rulebook:create.ai.title": "Yapay Zeka ile Oluştur",
    "rulebook:create.ai.subtitle": "Rol yapma sistemini tarif et ve başlangıç rulebook'u üret.",
    "rulebook:create.templates.title": "Şablonlar",
    "rulebook:create.templates.subtitle": "Hazır bir şablonla hızlıca başla",
    "rulebook:create.templates.use": "Şablonu Kullan",
    "rulebook:card.actions.attach": "Bağla",
    "rulebook:card.actions.more": "Daha Fazla",
    "rulebook:card.status.draft": "Taslak",
    "rulebook:card.status.inReview": "İncelemede",
    "rulebook:card.status.needsChanges": "Düzenleme Gerekli",
    "rulebook:card.untitled": "İsimsiz Rulebook",
    "rulebook:card.rules": "Kurallar",
    "rulebook:card.bots": "Karakterler",
    "rulebook:card.personas": "Personalar",
    "rulebook:attach.title": "Rulebook Bağla",
    "rulebook:attach.tab.characters": "Karakterler",
    "rulebook:attach.tab.personas": "Personalar",
    "rulebook:attach.action.attach": "Bağla",
    "rulebook:attach.action.replace": "Değiştir",
    "rulebook:attach.action.newRulebook": "Yeni Rulebook Oluştur",
    "rulebookEditor:modal.importHeading": "Rulebook İçe Aktar",
    "rulebookEditor:modal.importHelp": "Mevcut bir rulebook JSON/YAML dosyasını içe aktar.",
    "rulebookEditor:modal.importSubmit": "İçe Aktar",
    "rulebookEditor:tabs.properties": "Özellikler",
    "rulebookEditor:tabs.influence": "Etki",
    "rulebookEditor:meters.all": "Sayaçlar",
    "rulebookEditor:meters.add": "Sayaç Ekle",
    "rulebookEditor:meters.newMeter": "Yeni Sayaç",
    "rulebookEditor:meters.configure": "Yapılandır",
    "rulebookEditor:rules.add": "Kural Ekle",
    "rulebookEditor:rules.delete": "Sil",
    "rulebookEditor:meta.basics": "Temel Bilgiler",
    "rulebookEditor:meta.statusActive": "Aktif",
    "rulebookEditor:meta.statusLive": "Yayında",
    "rulebookEditor:visibility.title": "Görünürlük",
    "rulebookEditor:visibility.subtitle": "Bu rulebook'u kimlerin görebileceğini seçin",
    "rulebookEditor:editor.export": "Dışa Aktar",
    "rulebookEditor:editor.more": "Daha Fazla",
    "rulebookEditor:editor.about": "Hakkında",
    "rulebookEditor:editor.breadcrumbList": "Rulebook'larım",
    "rulebookEditor:common.optional": "İsteğe Bağlı",
    "rulebookEditor:card.deleteHeading": "Rulebook'u Sil",
    "rulebookEditor:card.deleteRulebook": "Sil",
    "rulebookEditor:fields.name": "İsim",
    "rulebookEditor:fields.type": "Tür",
    "rulebookEditor:fields.color": "Renk",
    "rulebookEditor:fields.icon": "İkon",
    "rulebookEditor:fields.min": "En Az",
    "rulebookEditor:fields.max": "En Çok",
    "rulebookEditor:fields.startsAt": "Başlangıç",
    "rulebookEditor:fields.unit": "Birim",
    "rulebookEditor:publish.discard": "Vazgeç",
    "rulebookEditor:publish.inReview": "İncelemede",
    "rulebookEditor:publish.published": "Yayınlandı",
    "rulebookEditor:publish.notPublished": "Taslak",

    # Kullanıcı / Profil / FTUE (user)
    "user:ftue.modal.title": "Kiminle sohbet etmek istersin?",
    "user:ftue.modal.cta.jumpIn": "Hemen Başla",
    "user:ftue.modal.cta.startChatting": "Sohbete Başla",
    "user:profile.title": "Profil",
    "user:profile.section.general": "Genel",
    "user:profile.form.name.label": "İsim",
    "user:profile.form.name.placeholder": "Görünen adınızı girin",
    "user:profile.form.name.helperText": "Profilinizde ve sohbetlerde görünecek isim.",
    "user:profile.form.username.label": "Kullanıcı Adı",
    "user:profile.form.username.placeholder": "Kullanıcı adınızı girin",
    "user:profile.form.username.helperText": "Diğer kullanıcıların sizi görebileceği benzersiz kullanıcı adı.",
    "user:profile.form.avatar.label": "Avatar",
    "user:profile.form.avatar.description": "Profil fotoğrafı oluşturun veya cihazınızdan yükleyin.",
    "user:profile.form.highlights.label": "Hakkında",
    "user:profile.form.highlights.placeholder": "Kendinizden kısaca bahsedin...",
    "user:profile.form.highlights.helperText": "Profilinizde görünecek kısa tanıtım metni.",
    "user:profile.form.button.save": "Kaydet",
    "user:profile.toast.saved": "Profil kaydedildi",
    "user:profile.settings.defaultModel.title": "Varsayılan Model",
    "user:profile.settings.defaultModel.subtitle": "Sohbetlerde varsayılan olarak kullanılacak yapay zeka modeli",
    "user:profile.settings.chatAppearance.title": "Sohbet Görünümü",
    "user:profile.settings.chatAppearance.subtitle": "Tema, renkler, metin ve sohbet balonları",
    "user:profile.settings.preferredChatLanguage.title": "Tercih Edilen Sohbet Dili",
    "user:profile.settings.preferredChatLanguage.subtitle": "Karakterlerin tercih edilen yanıt dili",
    "user:profile.settings.displayExplicitContent.title": "Yetişkin İçeriği Göster",
    "user:profile.settings.displayExplicitContent.subtitle": "Yetişkin (18+) içerikli karakterleri ve sohbetleri göster",
    "user:profile.settings.blurExplicitImages.title": "Yetişkin Görselleri Bulanıklaştır",
    "user:profile.settings.blurExplicitImages.subtitle": "Yetişkin içerikli görselleri varsayılan olarak bulanıklaştır",
    "user:profile.settings.marketingEmails.title": "Bilgilendirme E-postaları",
    "user:profile.settings.marketingEmails.subtitle": "Yeni özellikler ve güncellemeler hakkında e-posta al",
    "user:profile.modal.languageSelection.title": "Dil Seçimi",
    "user:profile.modal.unsavedChanges.title": "Kaydedilmemiş Değişiklikler",
    "user:profile.modal.unsavedChanges.message": "Kaydedilmemiş değişiklikleriniz var. Çıkmadan önce kaydetmek ister misiniz?",
    "user:profile.advanced.title": "Gelişmiş",
    "user:profile.advanced.removeAccount.title": "Hesabı Sil",
    "user:profile.advanced.removeAccount.description": "Hesabınızı ve tüm verilerinizi kalıcı olarak kaldırın.",
    "user:profile.footer.signout.title": "Çıkış Yap",
    "user:profile.footer.signout.description": "Mevcut oturumunuzu kapatın.",

    # Hatalar (error & errorBoundary)
    "error:title.somethingWentWrong": "Bir şeyler ters gitti",
    "error:description.refreshOrTryLater": "Lütfen sayfayı yenileyin veya daha sonra tekrar deneyin.",
    "error:cta.tryAgain": "Tekrar Dene",
    "error:fallbackError": "Beklenmeyen bir hata oluştu.",
    "errorBoundary:generic": "Beklenmeyen bir hata oluştu",
    "errorBoundary:reload": "Sayfayı Yenile",
    "errorBoundary:goBack": "Geri Dön",
    "errorBoundary:debugInfo": "Hata Bilgisi",
    "errorBoundary:detail": "Detay",

    # Sayfa Başlıkları (meta)
    "meta:home.title": "Meirchat — Yapay Zeka Karakter Sohbeti",
    "meta:home.description": "Meirchat üzerinde yapay zeka karakterleriyle sohbet edin.",
    "meta:chats.title": "Sohbetler | Meirchat",
    "meta:chat.title": "Sohbet | Meirchat",
    "meta:login.title": "Giriş Yap | Meirchat",
    "meta:lorebookCreate.title": "Lorebook Oluştur | Meirchat",
    "meta:lorebookEdit.title": "Lorebook Düzenle | Meirchat",
    "meta:myLorebooks.title": "Lorebook'larım | Meirchat",
    "meta:myRulebooks.title": "Rulebook'larım | Meirchat",
    "meta:createCharacter.title": "Karakter Oluştur | Meirchat",
    "meta:createGroup.title": "Grup Oluştur | Meirchat",
    "meta:createPersona.title": "Persona Oluştur | Meirchat",
    "meta:createVoice.title": "Ses Oluştur | Meirchat",
    "meta:myCharacters.title": "Karakterlerim | Meirchat",
    "meta:myGroups.title": "Gruplarım | Meirchat",
    "meta:myPersonas.title": "Personalarım | Meirchat",
    "meta:myGallery.title": "Galerim | Meirchat",
    "meta:myVoices.title": "Seslerim | Meirchat",
    "meta:favorites.chatbots.title": "Favoriler | Meirchat",
    "meta:favorites.groups.title": "Favori Gruplar | Meirchat",
    "meta:favorites.lorebooks.title": "Favori Lorebook'lar | Meirchat",
    "meta:recommendedBots.title": "Öneriler | Meirchat",
    "meta:userProfile.title": "Profil | Meirchat",

    # Kartlar (chatbotCard)
    "chatbotCard:badge.forYou": "Sana Özel",
    "chatbotCard:badge.recommended": "Önerilen",
    "chatbotCard:badge.membersCount": "{{count}} üye",
    "chatbotCard:dropdown.share": "Paylaş",
    "chatbotCard:dropdown.report": "Bildir",

    # Hafıza Yönetimi V1 & V2 + Mesajdan Hafızaya Kaydet (Tam Türkçe)
    "common:select": "Seç",
    "common:done": "Tamam",
    "common:selectAll": "Tümünü seç",
    "chat:page.header.dropdown.manageMemories.title": "Hafızaları Yönet",
    "chat:page.header.dropdown.toggleAutoMemory.enableMemory": "Oto-Hafızayı Aç",
    "chat:page.header.dropdown.toggleAutoMemory.disableMemory": "Oto-Hafızayı Kapat",
    "chat:page.header.dropdown.toggleAutoMemory.description": "Önemli olayları otomatik olarak hafızaya kaydet",
    "chat:modal.memories.title": "Hafızalar",
    "chat:modal.memories.loadingText": "Hafızalar yükleniyor...",
    "chat:modal.memories.noMemoriesText": "Bu sohbette henüz kayıtlı hafıza yok.",
    "chat:modal.memories.addMemoryInput.placeholder": "Karakterin hatırlamasını istediğin bilgiyi yaz...",
    "chat:modal.memories.cta.add": "Hafıza Ekle",
    "chat:modal.memories.cta.loadMore": "Daha fazla yükle",
    "chat:modal.memories.dropdown.addNew": "Yeni hafıza ekle",
    "chat:modal.memories.dropdown.closeManager": "Yöneticiyi kapat",
    "chat:modal.memories.dropdown.delete": "Sil",
    "chat:modal.memories.dropdown.deleteAll": "Tümünü sil",
    "chat:modal.memories.dropdown.edit": "Düzenle",
    "chat:modal.memories.dropdown.pin": "Sabitle",
    "chat:modal.memories.dropdown.unpin": "Sabitlemeyi kaldır",
    "chat:modal.memories.toast.loadMemoriesError": "Hafızalar yüklenemedi",
    "chat:modal.memories.validation.tooLong": "Hafıza metni çok uzun.",
    "chat:modal.memoriesV2.header.memoryToggle": "Oto-Hafıza",
    "chat:modal.memoriesV2.header.memoryOffNotice": "Otomatik hafıza kapalı. Sabitlenmiş ve manuel eklediğin hafızalar kullanılmaya devam eder.",
    "chat:modal.memoriesV2.header.refresh": "Yenile",
    "chat:modal.memoriesV2.header.dock": "Yan panele sabitle",
    "chat:modal.memoriesV2.header.undock": "Pencere olarak aç",
    "chat:modal.memoriesV2.search.placeholder": "Hafızalarda ara...",
    "chat:modal.memoriesV2.filters.tags": "Etiketler",
    "chat:modal.memoriesV2.filters.tagSearchPlaceholder": "Kişi veya etiket ara...",
    "chat:modal.memoriesV2.filters.pinned": "Sabit",
    "chat:modal.memoriesV2.filters.yours": "Senin",
    "chat:modal.memoriesV2.filters.auto": "Oto",
    "chat:modal.memoriesV2.filters.notRated": "Puanlanmamış",
    "chat:modal.memoriesV2.add.title": "Yeni hafıza ekle",
    "chat:modal.memoriesV2.card.charCount": "{{count}} / {{max}}",
    "chat:modal.memoriesV2.card.metaUser": "Senin · {{time}}",
    "chat:modal.memoriesV2.card.metaAuto": "Oto · {{time}}",
    "chat:modal.memoriesV2.card.edited": "düzenlendi",
    "chat:modal.memoriesV2.card.corrected": "düzeltildi",
    "chat:modal.memoriesV2.card.newBadge": "Yeni",
    "chat:modal.memoriesV2.card.accurate": "Doğru",
    "chat:modal.memoriesV2.card.notRight": "Hatalı",
    "chat:modal.memoriesV2.contextStrip.title": "Oto-Hafıza duraklatıldı",
    "chat:modal.memoriesV2.contextStrip.body": "Yalnızca sabitlenmiş hafızalar bağlama eklenir.",
    "chat:modal.memoriesV2.contextStrip.divider": "Sabitlenmemiş hafızalar",
    "chat:modal.memoriesV2.contextStrip.pinnedNote": "Sabitlenmiş hafızalar her zaman hatırlanır.",
    "chat:modal.memoriesV2.explainer.title": "Hafıza nasıl çalışır?",
    "chat:modal.memoriesV2.explainer.body": "Sabitlenmiş ve önemli olaylar her yanıtta karaktere hatırlatılır.",
    "chat:modal.memoriesV2.importNotice": "Eski hafızalar aktarılıyor...",
    "chat:modal.memoriesV2.errors.toggleAutoMemory": "Oto-hafıza ayarı değiştirilemedi.",
    "chat:modal.memoriesV2.select.selectedCount": "{{count}} seçildi",
    "chat:modal.memoriesV2.select.deleteAuto": "Oto-hafızaları sil",
    "chat:modal.memoriesV2.deleteAuto.message": "{{count}} otomatik hafıza silinecek. Sabitlenmiş ve elle eklediğin hafızalar korunur.",
    "chat:modal.memoriesV2.reasons.title": "Bu hafızada ne hatalı?",
    "chat:modal.memoriesV2.reasons.duplicate": "Tekrarlanan bilgi",
    "chat:modal.memoriesV2.reasons.neverHappened": "Hiç yaşanmadı",
    "chat:modal.memoriesV2.reasons.notImportant": "Önemli değil",
    "chat:modal.memoriesV2.reasons.outdated": "Artık geçersiz",
    "chat:modal.memoriesV2.reasons.wrongCharacter": "Yanlış karakter",
    "chat:modal.memoriesV2.reasons.fixInstead": "Bunun yerine düzenle",
    "chat:modal.memoriesV2.time.minutesAgo": "{{value}} dk önce",
    "chat:modal.memoriesV2.time.hoursAgo": "{{value}} sa önce",
    "chat:modal.memoriesV2.time.daysAgo": "{{value}} gün önce",
    "chat:modal.memoriesV2.time.weeksAgo": "{{value}} hf önce",
    "chat:modal.memoriesV2.time.monthsAgo": "{{value}} ay önce",
    "chat:modal.memoriesV2.time.yearsAgo": "{{value}} yıl önce",
    "chat:modal.memoriesV2.toast.deleted": "Hafıza silindi",
    "chat:modal.memoriesV2.toast.deletedCount": "{{count}} hafıza silindi",
    "chat:modal.memoriesV2.toast.undo": "Geri al",
    "chat:modal.memoriesV2.toast.ratedAccurate": "Doğru olarak işaretlendi",
    "chat:modal.memoriesV2.toast.correctionSent": "Geri bildirim kaydedildi",
    "chat:saveToMemories.title": "Hafızaya Kaydet",
    "chat:saveToMemories.subtitle": "Bu mesajdan saklanacak önemli bilgileri seç veya yaz.",
    "chat:saveToMemories.loading": "Önemli bilgiler çıkarılıyor...",
    "chat:saveToMemories.save": "Hafızaya Kaydet",
    "chat:saveToMemories.view": "Hafızaları Gör",
    "chat:saveToMemories.toastSaved": "Hafızaya kaydedildi",
    "chat:saveToMemories.nothingSelected": "Seçim yapılmadı",
    "chat:saveToMemories.nothingToRemember": "Kaydedilecek yeni bir bilgi bulunamadı.",
    "chat:saveToMemories.emptyBody": "Bu mesajda otomatik çıkarılacak yeni bir olay bulunamadı. Aşağıdan elle ekleyebilirsin.",
    "chat:saveToMemories.writeMemory": "Hafıza yaz",
    "chat:saveToMemories.writePlaceholder": "Hatırlanmasını istediğin bilgiyi yaz...",
    "chat:saveToMemories.editPlaceholder": "Hafıza metnini düzenle...",
    "chat:saveToMemories.alreadyInMemories": "Zaten hafızada kayıtlı",
    "chat:saveToMemories.clearAll": "Tümünü temizle",
    "chat:saveToMemories.conflictTitle": "Mevcut hafıza ile çakışıyor",
    "chat:saveToMemories.replaces": "Şunun yerine geçer",
    "chat:saveToMemories.keeps": "İkisini de koru",
    "chat:saveToMemories.willBeKept": "Korunacak",
    "chat:saveToMemories.willBeRemoved": "Güncellenecek",
    "chat:saveToMemories.reviewAgain": "Tekrar incele",
    "chat:saveToMemories.owner.addedByYou": "Senin eklediğin",
    "chat:saveToMemories.quoteFrom": "Alıntı",
    "chat:saveToMemories.error.generic": "Hafıza kaydedilemedi.",
    "chat:saveToMemories.error.invalidCandidates": "Geçersiz hafıza verisi.",
    "chat:saveToMemories.error.notSupported": "Bu sohbet desteklenmiyor.",
    "chat:saveToMemories.error.nothingToSave": "Kaydedilecek bir şey seçilmedi.",
    "chat:saveToMemories.error.offline": "Bağlantı kurulamadı.",
    "chat:saveToMemories.error.proposeUnavailable": "Otomatik öneri şu an kullanılamıyor.",
    "chat:saveToMemories.error.rateLimit": "Çok sık denendi, biraz bekle.",
    "chat:saveToMemories.error.saveUnavailable": "Hafıza kaydı şu an kullanılamıyor.",
    "chat:saveToMemories.error.textTooLong": "Metin izin verilen sınırı aşıyor.",
    "chatbotCard:dropdown.blockCreator": "Oluşturucuyu Engelle",
    "chatbotCard:dropdown.deleteChatbot": "Karakteri Sil",
    "chatbotCard:dropdown.lessLikeThis": "Bunun gibileri daha az göster",
    "chatbotCard:dropdown.lessLikeThis.toast.success": "Tercihler güncellendi",
    "chatbotCard:tooltip.definitionVisible": "Tanım görünür",
    "chatbotCard:tooltip.definitionHidden": "Tanım gizli",
    "chatbotCard:tooltip.hasChat": "Mevcut sohbet",
    "chatbotCard:tooltip.imageGen": "Görsel üretimi",
    "chatbotCard:tooltip.like": "Beğen",
    "chatbotCard:tooltip.unlike": "Beğeniyi kaldır",
    "chatbotCard:tooltip.lorebookAttached": "Lorebook ekli",
    "chatbotCard:tooltip.lorebookAttachedToast": "Lorebook ekli",
    "chatbotCard:tooltip.moreActions": "Daha fazla işlem",
    "subscription:tier.paid_premium": "Premium",
    "chat:page.header.dropdown.viewSavedChats.title": "Kayıtlı Sohbetleri Gör",
    "common:viewSavedChats": "Kayıtlı Sohbetleri Gör",
    "common:changeTitle": "Başlığı Değiştir",
    "common:removeConversation": "Sohbeti Sil",
    "common:cloneConversation": "Sohbeti Klonla",
    "chats:page.sort.recent": "En Yeni",
    "chats:page.sort.oldest": "En Eski",
    "chats:page.sort.mostMessages": "En Çok Mesaj",
    "chats:page.saved.emptyResult.title": "Kayıtlı sohbet yok",
    "chats:page.saved.emptyResult.description": "Bu karakterle henüz kayıtlı bir sohbetiniz yok.",
    "conversation:toast.success.titleChanged": "Sohbet başlığı güncellendi",
    "conversation:toast.success.removed_one": "Sohbet silindi",
    "conversation:toast.success.removed_other": "Sohbetler silindi",
    "conversation:toast.success.cloned": "Sohbet klonlandı",
})

def rebrand_to_meirchat(d: dict) -> dict:
    out = {}
    pat = re.compile(r"spicychat(?:\.ai)?", re.I)
    for k, v in d.items():
        out[k] = pat.sub("Meirchat", v) if isinstance(v, str) else v
    return out


AUTO_I18N_BASE = extract_all_i18n_base()
I18N_EN = dict(AUTO_I18N_BASE)
I18N_EN.update(CURATED_EN)
I18N_EN = rebrand_to_meirchat(I18N_EN)

I18N_TR = dict(AUTO_I18N_BASE)
I18N_TR.update(CURATED_TR)
I18N_TR = rebrand_to_meirchat(I18N_TR)


def load_local_store():
    default_store = {
        "user_persist": {
            "show_nsfw": True,
            "blur_nsfw": False,
            "chat_language": "tr",
            "selected_original_languages": [],
            "search_by_my_preferred_language": False,
        },
        "personas": [
            {
                "id": "local-persona-1",
                "name": "Meirchat",
                "description": "Varsayılan yerel persona.",
                "avatar_url": "",
                "is_default": True,
                "created_at": 1730000000,
            }
        ],
        "lorebooks": [],
        "rulebooks": [],
        "custom_characters": [],
        "conversations": {},
    }
    if os.path.isfile(DATA_FILE):
        try:
            with open(DATA_FILE, encoding="utf-8") as src:
                loaded = json.load(src)
            if not isinstance(loaded, dict):
                raise ValueError("local_data.json dict değil")
            default_store.update(loaded)
        except Exception as exc:
            stamp = time.strftime("%Y%m%d-%H%M%S")
            corrupt_path = f"{DATA_FILE}.corrupt-{stamp}.json"
            try:
                os.replace(DATA_FILE, corrupt_path)
            except OSError:
                pass
            recovered = _load_latest_valid_snapshot()
            if recovered is not None:
                print(f"[Meirchat] UYARI: local_data.json bozuk ({exc}); {corrupt_path} olarak saklandi, son saglam anliktan kurtarildi.", flush=True)
                default_store.update(recovered)
            else:
                raise ValueError("local_data.json okunamadı. Dosyayı yedekten kurtarın.") from exc
    return default_store


_BACKUPS_MAX = 8
_BACKUP_DEBOUNCE_SEC = 300.0
_LAST_AUTO_BACKUP_TS = 0.0
_SNAPSHOT_NAME_RE = re.compile(r"^local_data-\d{8}-\d{6}(?:-\d+)?\.json$")


def _backups_dir() -> str:
    return os.path.join(os.path.dirname(os.path.abspath(DATA_FILE)), "backups")


def _snapshot_sort_key(item: dict):
    m = re.fullmatch(r"local_data-(\d{8}-\d{6})(?:-(\d+))?\.json", item["name"])
    if not m:
        return ("", 0, item["ts"])
    return (m.group(1), int(m.group(2) or 0), item["ts"])


def _list_local_snapshots() -> list:
    bdir = _backups_dir()
    if not os.path.isdir(bdir):
        return []
    out = []
    for name in os.listdir(bdir):
        if not _SNAPSHOT_NAME_RE.fullmatch(name):
            continue
        fp = os.path.join(bdir, name)
        if not os.path.isfile(fp):
            continue
        try:
            st = os.stat(fp)
            conv_count = 0
            try:
                with open(fp, encoding="utf-8") as f:
                    d = json.load(f)
                if isinstance(d, dict) and isinstance(d.get("conversations"), dict):
                    conv_count = len(d["conversations"])
            except Exception:
                pass
            out.append({
                "name": name,
                "ts": int(st.st_mtime),
                "size_bytes": int(st.st_size),
                "conversations_count": conv_count,
            })
        except OSError:
            continue
    out.sort(key=_snapshot_sort_key, reverse=True)
    return out


def _load_latest_valid_snapshot():
    bdir = _backups_dir()
    for item in _list_local_snapshots():
        fp = os.path.join(bdir, item["name"])
        try:
            with open(fp, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except Exception:
            continue
    return None


def _write_local_snapshot_copy(force: bool = False) -> str:
    global _LAST_AUTO_BACKUP_TS
    if not os.path.isfile(DATA_FILE):
        return ""
    now = time.time()
    if not force and (now - _LAST_AUTO_BACKUP_TS) < _BACKUP_DEBOUNCE_SEC:
        return ""
    try:
        with open(DATA_FILE, encoding="utf-8") as src:
            raw = json.load(src)
        if not isinstance(raw, dict):
            return ""
        safe = sanitize_store_for_cloud(raw)
        bdir = _backups_dir()
        os.makedirs(bdir, exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(now))
        name = f"local_data-{stamp}.json"
        dest = os.path.join(bdir, name)
        seq = 1
        while os.path.exists(dest):
            name = f"local_data-{stamp}-{seq}.json"
            dest = os.path.join(bdir, name)
            seq += 1
        tmp = dest + ".tmp"
        with open(tmp, "w", encoding="utf-8") as out:
            json.dump(safe, out, ensure_ascii=False, indent=2)
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, dest)
        _LAST_AUTO_BACKUP_TS = now
        # Rotate keeping only newest _BACKUPS_MAX snapshots
        snaps = _list_local_snapshots()
        for old in snaps[_BACKUPS_MAX:]:
            try:
                os.remove(os.path.join(bdir, old["name"]))
            except OSError:
                pass
        return name
    except Exception:
        return ""


CLOUD_SYNC = GitHubCloudSync(DATA_FILE, UPLOADS_DIR)
if CLOUD_SYNC.enabled:
    CLOUD_SYNC.restore_on_startup()

LOCAL_STORE = load_local_store()
if isinstance(LOCAL_STORE.get("user_profile"), dict):
    LOCAL_USER_PROFILE.update(LOCAL_STORE["user_profile"])
LOCAL_USER_PROFILE["permissions"] = list(ALL_USER_PERMISSIONS)
if isinstance(LOCAL_STORE.get("user_profile"), dict):
    LOCAL_STORE["user_profile"]["permissions"] = list(ALL_USER_PERMISSIONS)

STORE_LOCK = threading.RLock()


def snapshot_local_store() -> dict:
    """Return a thread-safe deep snapshot of LOCAL_STORE (immune to concurrent dict mutation during serialization/sync)."""
    for _ in range(3):
        with STORE_LOCK:
            try:
                return copy.deepcopy(LOCAL_STORE)
            except RuntimeError:
                time.sleep(0.02)
    with STORE_LOCK:
        return json.loads(json.dumps(LOCAL_STORE, ensure_ascii=False, default=str))


def _ensure_conv_memories_list(conv_id: str) -> list:
    m_map = LOCAL_STORE.get("conversation_memories")
    if not isinstance(m_map, dict):
        m_map = {}
        LOCAL_STORE["conversation_memories"] = m_map
    arr = m_map.get(conv_id)
    if not isinstance(arr, list):
        arr = []
        m_map[conv_id] = arr
    return arr


def _ensure_conv_rulebook_dict(conv_id: str) -> dict:
    rb_map = LOCAL_STORE.get("conversation_rulebooks")
    if not isinstance(rb_map, dict):
        rb_map = {}
        LOCAL_STORE["conversation_rulebooks"] = rb_map
    cur = rb_map.get(conv_id)
    if not isinstance(cur, dict):
        cur = {}
        rb_map[conv_id] = cur
    return cur


CLOUD_SYNC._get_store = snapshot_local_store


def write_store_snapshot(snap: dict, force_backup: bool = False):
    """Atomically write a store snapshot to disk (preserves rotated 0-secret backups and retries brief Windows locks)."""
    _write_local_snapshot_copy(force=force_backup)
    tmp_file = DATA_FILE + ".tmp"
    with open(tmp_file, "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, indent=2)
    last_err = None
    for attempt in range(4):
        try:
            os.replace(tmp_file, DATA_FILE)
            return
        except OSError as exc:
            last_err = exc
            time.sleep(0.05 * (attempt + 1))
    raise last_err


def save_local_store():
    with STORE_LOCK:
        write_store_snapshot(snapshot_local_store())
    try:
        CLOUD_SYNC.schedule_sync()
    except Exception:
        pass


def sync_default_persona_from_profile(force: bool = False):
    """Keep the placeholder default persona synced with user_profile (name/highlights/avatar)."""
    personas = LOCAL_STORE.setdefault("personas", [])
    prof_name = str(LOCAL_USER_PROFILE.get("name") or "").strip()
    prof_hl = str(LOCAL_USER_PROFILE.get("highlights") or "").strip()
    prof_av = str(LOCAL_USER_PROFILE.get("avatar_url") or "").strip()
    if not prof_name:
        return False
    changed = False
    for p in personas:
        if not isinstance(p, dict):
            continue
        is_placeholder = (
            p.get("id") == "local-persona-1"
            and (p.get("name") in ("", "Meirchat") or p.get("description") == "Varsayılan yerel persona.")
        )
        if is_placeholder or (force and p.get("id") == LOCAL_USER_PROFILE.get("default_persona_id")):
            if prof_name and p.get("name") != prof_name:
                p["name"] = prof_name
                changed = True
            if prof_hl and p.get("highlights") != prof_hl:
                p["highlights"] = prof_hl
                p["description"] = prof_hl
                changed = True
            if prof_av and not p.get("avatar_url"):
                p["avatar_url"] = prof_av
                changed = True
    if changed:
        save_local_store()
    return changed


sync_default_persona_from_profile(force=False)
LMS_BRIDGE = LMStudioBridge(lambda: LOCAL_STORE, save_local_store, uploads_dir=UPLOADS_DIR)
HORDE_BRIDGE = AIHordeBridge(lambda: LOCAL_STORE, save_local_store, log_fn=LMS_BRIDGE._log)
GROQ_BRIDGE = GroqBridge(lambda: LOCAL_STORE, save_local_store, log_fn=LMS_BRIDGE._log)
OPENROUTER_BRIDGE = OpenRouterBridge(lambda: LOCAL_STORE, save_local_store, log_fn=LMS_BRIDGE._log)
NVIDIA_BRIDGE = NvidiaBridge(lambda: LOCAL_STORE, save_local_store, log_fn=LMS_BRIDGE._log)
ONEAI_BRIDGE = OneAIBridge(lambda: LOCAL_STORE, save_local_store, log_fn=LMS_BRIDGE._log)
COLAB_BRIDGE = ColabLLMBridge(lambda: LOCAL_STORE, save_local_store, log_fn=LMS_BRIDGE._log)
CUSTOM_LOCAL_BRIDGE = CustomOpenAIBridge(lambda: LOCAL_STORE, save_local_store, log_fn=LMS_BRIDGE._log)
LMS_BRIDGE.horde = HORDE_BRIDGE
LMS_BRIDGE.groq = GROQ_BRIDGE
LMS_BRIDGE.openrouter = OPENROUTER_BRIDGE
LMS_BRIDGE.nvidia = NVIDIA_BRIDGE
LMS_BRIDGE.oneai = ONEAI_BRIDGE
LMS_BRIDGE.colab = COLAB_BRIDGE
LMS_BRIDGE.custom_local = CUSTOM_LOCAL_BRIDGE
CLOUD_SYNC.attach_logger(LMS_BRIDGE._log)


def find_char(cid):
    return _find_char_global(cid)


def find_persona(pid=None):
    personas = LOCAL_STORE.get("personas") or []
    if pid:
        p_found = next((x for x in personas if x.get("id") == pid), None)
        if p_found:
            return enrich_persona(p_found)
    prof_def_id = LOCAL_USER_PROFILE.get("default_persona_id")
    if prof_def_id:
        p_prof = next((x for x in personas if x.get("id") == prof_def_id), None)
        if p_prof:
            return enrich_persona(p_prof)
    def_p = next((x for x in personas if x.get("is_default")), None) or (personas[0] if personas else None)
    return enrich_persona(def_p) if def_p else None


def resolve_active_rulebook(ch_obj, per_obj, conv_id_val, sub_ch_obj=None):
    conv_rb_store = LOCAL_STORE.get("conversation_rulebooks") or {}
    rb_atts_map = LOCAL_STORE.get("rulebook_attachments") or {}
    c_set = conv_rb_store.get(conv_id_val) if conv_id_val else None
    if isinstance(c_set, dict) and (c_set.get("enabled") is False or c_set.get("disabled") is True):
        return None, None, c_set
    per_id_v = per_obj.get("id") if isinstance(per_obj, dict) else None
    ch_id_v = (ch_obj.get("id") or ch_obj.get("character_id")) if isinstance(ch_obj, dict) else None
    sub_id_v = (sub_ch_obj.get("id") or sub_ch_obj.get("character_id")) if isinstance(sub_ch_obj, dict) else None
    rb_id = (
        (c_set.get("rulebook_id") if isinstance(c_set, dict) else None)
        or (rb_atts_map.get(f"conversation:{conv_id_val}") if conv_id_val else None)
        or (rb_atts_map.get(f"persona:{per_id_v}") if per_id_v else None)
        or (per_obj.get("rulebook_id") if isinstance(per_obj, dict) else None)
        or (rb_atts_map.get(f"character:{ch_id_v}") if ch_id_v else None)
        or (ch_obj.get("rulebook_id") if isinstance(ch_obj, dict) else None)
        or (rb_atts_map.get(f"character:{sub_id_v}") if sub_id_v else None)
        or (sub_ch_obj.get("rulebook_id") if isinstance(sub_ch_obj, dict) else None)
    )
    if not rb_id:
        return None, None, (c_set if isinstance(c_set, dict) else {})
    rbs = LOCAL_STORE.get("rulebooks") or []
    rb_raw = next((r for r in rbs if r.get("id") == rb_id or r.get("rulebook_id") == rb_id), None)
    if not rb_raw:
        return None, None, (c_set if isinstance(c_set, dict) else {})
    norm_rb = normalize_rulebook(rb_raw)
    hud = build_rulebook_hud(norm_rb)
    return norm_rb, hud, (c_set if isinstance(c_set, dict) else {})


def _resolve_live_rulebook_snapshot(conv, norm_rb, rb_hud, rb_set, active_msg_id: str = ""):
    """Single authoritative live Rulebook snapshot shared by Phone OS, V2 State & Undo.
    Prefer the displayed bot turn, then the conversation fallback and initial state.
    """
    if not isinstance(norm_rb, dict):
        return None, ""
    rb_id = norm_rb.get("id")
    snap = None
    target_mid = ""

    active_bot = phone_os.get_active_bot_message(conv, active_msg_id=active_msg_id)
    if active_bot:
        target_mid = str(active_bot.get("id") or "")
    for candidate in ((active_bot or {}).get("rulebook"), (rb_set or {}).get("snapshot"),
                      (rb_hud or {}).get("initial_state")):
        if isinstance(candidate, dict) and candidate.get("rulebook_id") == rb_id:
            snap = copy.deepcopy(candidate)
            break

    if isinstance(snap, dict) and isinstance(rb_hud, dict) and isinstance(rb_hud.get("initial_state"), dict):
        # Backfill any newly added meters from rulebook definition without overwriting live values
        init_m = rb_hud["initial_state"].get("meters") or {}
        cur_m = snap.setdefault("meters", {})
        for mk, mv in init_m.items():
            if mk not in cur_m:
                cur_m[mk] = copy.deepcopy(mv)
        if "clock" in rb_hud["initial_state"] and not isinstance(snap.get("clock"), dict):
            snap["clock"] = copy.deepcopy(rb_hud["initial_state"]["clock"])

    return snap, target_mid


def _world_view(world, norm_rb, snap):
    """Project the selected turn without advancing a clock or writing during GET."""
    view = dict(world or {})
    if not norm_rb or not snap:
        return view
    at = (snap.get("clock") or {}).get("at")
    if at:
        try:
            datetime.datetime.strptime(str(at)[:16], "%Y-%m-%dT%H:%M")
        except ValueError:
            pass
        else:
            projected = WorldStateEngine.sync_world_state(view, snap)
            for key in ("at", "time", "date", "weekday", "time_of_day", "season", "is_weekend"):
                view[key] = projected[key]
    location = phone_os.extract_rulebook_live_context(norm_rb, snap, view)["story_location"]
    if location:
        view["location"] = location
    return view


def _branch_location(world, active):
    # Free-text locations belong to the chosen answer even without a Rulebook.
    branch = (active or {}).get("world_snapshot") or {}
    if "location" in branch:
        return dict(world or {}, location=branch["location"])
    return world


def _phone_world(conv, norm, snap, mid=""):
    cid = (conv or {}).get("conversation_id")
    world = (LOCAL_STORE.get("conversation_world") or {}).get(cid)
    scene = (conv or {}).get("studio")
    if not scene and not phone_os.location_meter(norm):
        world = _branch_location(world, phone_os.get_active_bot_message(conv, active_msg_id=mid))
    if scene:
        live = scene["live"]
        world = WorldStateEngine.sync_world_state(world, {"clock": {"at": live["at"]}})
        world.update(location=live["location"], weather=studio.sim.weather(live),
                     manual_weather=bool(live.get("phone_weather")))
    elif not (world or {}).get("date") and not (snap or {}).get("clock") and cid:
        world = WorldStateEngine.sync_world_state(world or {})
    return _world_view(world, norm, snap)


def _sync_world_from_rulebook(conv_id: str, norm_rb: dict, rb_snap: dict):
    if conv_id and norm_rb and rb_snap:
        worlds = LOCAL_STORE.setdefault("conversation_world", {})
        worlds[conv_id] = _world_view(worlds.get(conv_id), norm_rb, rb_snap)
        worlds[conv_id]["updated_at"] = int(time.time() * 1000)


def _has_bot(conv, mid):
    return any(isinstance(m, dict) and m.get("role") == "bot" and str(m.get("id")) == str(mid)
               for m in (conv or {}).get("messages") or [])


def _conversation_snapshot(conv, mid):
    ch = enrich_character(find_char(conv.get("character_id")))
    per = find_persona(conv.get("user_persona_id"))
    norm, hud, settings = resolve_active_rulebook(ch or {}, per, conv["conversation_id"])
    snap, target = _resolve_live_rulebook_snapshot(conv, norm, hud, settings, mid)
    return norm, snap, target


def _archive_conv_to_trash(conv_id: str, conv_obj: dict):
    """Soft-delete snapshot of a conversation (with memories, summary, rulebook, psych & world) into trash (max 20)."""
    if not conv_id or not isinstance(conv_obj, dict):
        return
    trash = LOCAL_STORE.setdefault("trashed_conversations", [])
    if not isinstance(trash, list):
        trash = []
        LOCAL_STORE["trashed_conversations"] = trash
    ch = find_char(conv_obj.get("character_id"))
    entry = {
        "conversation_id": conv_id,
        "character_id": conv_obj.get("character_id") or "",
        "character_name": (ch or {}).get("name") or conv_obj.get("label") or "Sohbet",
        "message_count": len(conv_obj.get("messages") or []),
        "deleted_at": int(time.time() * 1000),
        "conversation": copy.deepcopy(conv_obj),
        "memories": copy.deepcopy((LOCAL_STORE.get("conversation_memories") or {}).get(conv_id) or []),
        "summary": str((LOCAL_STORE.get("conversation_summaries") or {}).get(conv_id) or ""),
        "rulebook": copy.deepcopy((LOCAL_STORE.get("conversation_rulebooks") or {}).get(conv_id) or {}),
        "psych": copy.deepcopy((LOCAL_STORE.get("conversation_psych") or {}).get(conv_id) or {}),
        "world": copy.deepcopy((LOCAL_STORE.get("conversation_world") or {}).get(conv_id) or {}),
        "rb_history": copy.deepcopy((LOCAL_STORE.get("conversation_rb_history") or {}).get(conv_id) or []),
        "phone": copy.deepcopy((LOCAL_STORE.get("conversation_phone") or {}).get(conv_id) or {}),
    }
    trash[:] = [t for t in trash if isinstance(t, dict) and t.get("conversation_id") != conv_id]
    trash.insert(0, entry)
    if len(trash) > 20:
        del trash[20:]


MIME_TO_EXT = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/webp": ".webp",
    "image/gif": ".gif",
    "image/avif": ".avif",
    "image/svg+xml": ".svg",
    "image/bmp": ".bmp",
}


def detect_image_ext(raw_bytes: bytes, mime_type: str = "") -> str:
    mt = (mime_type or "").split(";", 1)[0].strip().lower()
    if mt in MIME_TO_EXT:
        return MIME_TO_EXT[mt]
    if raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if raw_bytes.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WEBP":
        return ".webp"
    if raw_bytes.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    return ".png"


def decode_base64_image(data_str: str):
    if not data_str or not isinstance(data_str, str):
        return b"", ""
    mime = ""
    b64 = data_str.strip()
    if b64.startswith("data:"):
        header, _, payload = b64.partition(",")
        if ";" in header:
            mime = header[5:].split(";", 1)[0].strip()
        b64 = payload
    b64 = re.sub(r"\s+", "", b64)
    pad = len(b64) % 4
    if pad:
        b64 += "=" * (4 - pad)
    try:
        return base64.b64decode(b64), mime
    except Exception:
        return b"", mime


def count_rulebook_rules(meters, combined_rules):
    total = len(combined_rules) if isinstance(combined_rules, list) else 0
    if not isinstance(meters, list):
        return total
    for m in meters:
        if not isinstance(m, dict):
            continue
        for key in ("levels", "tod_levels", "day_levels"):
            arr = m.get(key)
            if isinstance(arr, list):
                total += sum(1 for x in arr if isinstance(x, dict) and isinstance(x.get("instruction"), str) and x["instruction"].strip())
        rules_arr = m.get("rules")
        if isinstance(rules_arr, list):
            total += sum(
                1 for x in rules_arr
                if isinstance(x, dict) and (
                    (isinstance((x.get("then") or {}).get("instruction"), str) and x["then"]["instruction"].strip())
                    or (isinstance(x.get("instruction"), str) and x["instruction"].strip())
                )
            )
        ai_cfg = m.get("ai")
        if isinstance(ai_cfg, dict) and ai_cfg.get("enabled") is True and ai_cfg.get("mode") != "extract":
            rows = ai_cfg.get("rows")
            if isinstance(rows, list):
                total += len(rows)
    return total


def build_rulebook_meter_chips(meters):
    chips = []
    if not isinstance(meters, list):
        return chips
    for m in meters:
        if not isinstance(m, dict):
            continue
        vis = m.get("visible")
        if vis in (True, "shown") and isinstance(m.get("label"), str) and isinstance(m.get("type"), str):
            chip = {"label": m["label"], "type": m["type"]}
            if m.get("icon") is not None:
                chip["icon"] = m["icon"]
            if m.get("color") is not None:
                chip["color"] = m["color"]
            chips.append(chip)
    return chips


def normalize_rulebook(rb: dict) -> dict:
    defn = rb.get("definition") if isinstance(rb.get("definition"), dict) else {}
    rid = rb.get("id") or rb.get("rulebook_id") or str(uuid.uuid4())
    meters = rb.get("meters") if isinstance(rb.get("meters"), list) else (defn.get("meters") if isinstance(defn.get("meters"), list) else [])
    combined_rules = rb.get("combined_rules") if isinstance(rb.get("combined_rules"), list) else (defn.get("combined_rules") if isinstance(defn.get("combined_rules"), list) else [])
    meter_triggers = rb.get("meter_triggers") if isinstance(rb.get("meter_triggers"), list) else (defn.get("meter_triggers") if isinstance(defn.get("meter_triggers"), list) else [])
    name = rb.get("name") or defn.get("name") or rb.get("title") or "Untitled Rulebook"
    desc = rb.get("description") if rb.get("description") is not None else (defn.get("description") or "")
    visibility = rb.get("visibility") or defn.get("visibility") or "private"
    tags = rb.get("tags") if isinstance(rb.get("tags"), list) else (defn.get("tags") if isinstance(defn.get("tags"), list) else [])
    cover_url = rb.get("cover_url") if rb.get("cover_url") is not None else (defn.get("cover_url") or "")
    definition_visible = bool(rb.get("definition_visible", defn.get("definition_visible", False)))
    is_nsfw = bool(rb.get("is_nsfw", defn.get("is_nsfw", False)))
    cover_is_nsfw = bool(rb.get("cover_is_nsfw", False))
    version = int(rb.get("version") or 1)
    status = rb.get("status") or "active"
    now_s = int(time.time())
    created_s = int(rb.get("created_at") or now_s)
    updated_s = int(rb.get("updated_at") or now_s)
    created_ms = int(rb.get("createdAt") or (created_s * 1000))
    updated_ms = int(rb.get("updatedAt") or (updated_s * 1000))

    atts = LOCAL_STORE.get("rulebook_attachments") or {}
    num_chars = sum(1 for k, v in atts.items() if v == rid and k.startswith("character:"))
    num_personas = sum(1 for k, v in atts.items() if v == rid and k.startswith("persona:"))
    num_hidden = sum(1 for m in meters if isinstance(m, dict) and m.get("visible") in (False, "hidden"))

    out = {
        "id": rid,
        "rulebook_id": rid,
        "name": name,
        "title": name,
        "description": desc,
        "meters": meters,
        "combined_rules": combined_rules,
        "meter_triggers": meter_triggers,
        "tags": tags,
        "cover_url": cover_url,
        "visibility": visibility,
        "definition_visible": definition_visible,
        "is_nsfw": is_nsfw,
        "cover_is_nsfw": cover_is_nsfw,
        "status": status,
        "version": version,
        "num_meters": len(meters),
        "num_rules": count_rulebook_rules(meters, combined_rules),
        "num_hidden_meters": num_hidden,
        "meter_chips": build_rulebook_meter_chips(meters),
        "num_attached_characters": num_chars,
        "num_attached_personas": num_personas,
        "creator_user_id": rb.get("creator_user_id") or LOCAL_USER_ID,
        "creator_username": rb.get("creator_username") or LOCAL_USER_PROFILE["username"],
        "created_at": created_s,
        "updated_at": updated_s,
        "createdAt": created_ms,
        "updatedAt": updated_ms,
    }
    if rb.get("test_version") is not None:
        out["test_version"] = rb["test_version"]
    return out


def make_rulebook_version_snapshot(norm_rb: dict, source: str = "publish") -> dict:
    return {
        "version": int(norm_rb.get("version") or 1),
        "created_at": int(norm_rb.get("updatedAt") or int(time.time() * 1000)),
        "source": source,
        "summary": {"total": 0},
        "content": {
            "name": norm_rb["name"],
            "description": norm_rb["description"],
            "meters": norm_rb["meters"],
            "combined_rules": norm_rb["combined_rules"],
            "meter_triggers": norm_rb["meter_triggers"],
            "tags": norm_rb["tags"],
            "cover_url": norm_rb["cover_url"],
            "visibility": norm_rb["visibility"],
            "definition_visible": norm_rb["definition_visible"],
        },
    }


def normalize_lorebook(lb: dict) -> dict:
    lid = lb.get("id") or lb.get("lorebook_id") or str(uuid.uuid4())
    entries = lore_links.entries_with_ids(lb["entries"] if isinstance(lb.get("entries"), list) else [], lid)
    now_s = int(time.time())
    created_s = int(lb.get("created_at") or now_s)
    updated_s = int(lb.get("updated_at") or now_s)
    tags = lb.get("tags") if isinstance(lb.get("tags"), list) else []
    is_nsfw = bool(lb.get("is_nsfw", False)) or any(str(t).upper() == "NSFW" for t in tags)
    return {
        "id": lid,
        "lorebook_id": lid,
        "name": lb.get("name") or "İsimsiz Lorebook",
        "description": lb.get("description") or "",
        "avatar_url": lb.get("avatar_url") or "",
        "visibility": lb.get("visibility") or "private",
        "status": "active",
        "tags": tags,
        "is_nsfw": is_nsfw,
        "avatar_is_nsfw": bool(lb.get("avatar_is_nsfw", False)),
        "entries": entries,
        "social_links": lore_links.clean_links(lb.get("social_links", []), entries),
        "num_entries": len(entries),
        "creator_user_id": lb.get("creator_user_id") or LOCAL_USER_ID,
        "creator_username": lb.get("creator_username") or LOCAL_USER_PROFILE["username"],
        "created_at": created_s,
        "updated_at": updated_s,
        "createdAt": int(lb.get("createdAt") or (created_s * 1000)),
        "updatedAt": int(lb.get("updatedAt") or (updated_s * 1000)),
    }


def _build_hud_levels(levels, start_fn):
    out = []
    if not isinstance(levels, list):
        return out
    for idx, lv in enumerate(levels):
        if not isinstance(lv, dict):
            continue
        is_rev = bool(lv.get("revealed", True))
        item = {
            "from": start_fn(idx),
            "to": lv.get("to"),
            "revealed": is_rev,
        }
        if is_rev:
            item["label"] = lv.get("label") or ""
            if lv.get("caption") is not None:
                item["caption"] = lv["caption"]
        out.append(item)
    return out


def _build_hud_meter(m: dict) -> dict:
    mtype = m.get("type") or "bar"
    vis = m.get("visible")
    out = {
        "id": m.get("id") or "",
        "type": mtype,
        "label": m.get("label") or m.get("id") or "",
        "tracks": m.get("tracks") or "chat",
        "levels": [],
    }
    if m.get("icon") is not None:
        out["icon"] = m["icon"]
    if m.get("color") is not None:
        out["color"] = m["color"]
    if m.get("tells_users") is not None:
        out["tells_users"] = m["tells_users"]
    if m.get("hud") == "panel" or vis == "panel":
        out["hud"] = "panel"
    if m.get("user_editable"):
        if mtype == "text":
            out["user_editable_text"] = True
        elif mtype in ("select", "collection", "journal"):
            out["user_editable_list"] = True
        else:
            out["user_editable"] = True

    if mtype == "clock":
        out["display"] = m.get("display") or "calendar"
        out["mode"] = m.get("mode") or "datetime"
        out["start"] = str(m.get("start") or "2026-01-01T09:00")
        tod = m.get("tod_levels") or []
        day = m.get("day_levels") or []
        out["tod_levels"] = _build_hud_levels(
            tod,
            lambda i: 0 if i == 0 else ((tod[i - 1].get("to") if isinstance(tod[i - 1], dict) and tod[i - 1].get("to") is not None else -1) + 1),
        )
        out["day_levels"] = _build_hud_levels(
            day,
            lambda i: 1 if i == 0 else ((day[i - 1].get("to") if isinstance(day[i - 1], dict) and day[i - 1].get("to") is not None else 0) + 1),
        )
    elif mtype == "number":
        if m.get("unit") is not None:
            out["unit"] = m["unit"]
        if m.get("decimals") is not None:
            out["decimals"] = m["decimals"]
        out["display"] = m.get("display") or "number"
        out["spendable"] = bool(m.get("spendable", False))
        lvs = m.get("levels") or []
        step = 10 ** (-int(m.get("decimals") or 0))
        out["levels"] = _build_hud_levels(
            lvs,
            lambda i: 0 if i == 0 else (
                (lvs[i - 1].get("to") + step)
                if isinstance(lvs[i - 1], dict) and isinstance(lvs[i - 1].get("to"), (int, float))
                else 0
            ),
        )
    elif mtype == "dice":
        sides = m.get("sides") or 20
        out["min"] = 1
        out["max"] = sides
        out["sides"] = sides
        lvs = m.get("levels") or []
        out["levels"] = _build_hud_levels(
            lvs,
            lambda i: 1 if i == 0 else ((lvs[i - 1].get("to") if isinstance(lvs[i - 1], dict) and lvs[i - 1].get("to") is not None else 0) + 1),
        )
    elif mtype in ("select", "collection"):
        items_out = []
        editable = bool(m.get("user_editable"))
        for it in (m.get("items") or []):
            if not isinstance(it, dict):
                continue
            rev = bool(it.get("revealed", True))
            ent = {"revealed": rev}
            if rev or editable:
                ent["id"] = it.get("id") or ""
            if rev:
                ent["label"] = it.get("label") or ""
                if it.get("icon") is not None:
                    ent["icon"] = it["icon"]
            if mtype == "collection" and it.get("kind") == "counted":
                ent["kind"] = "counted"
                ent["max"] = it.get("max") if it.get("max") is not None else 99
            items_out.append(ent)
        out["items"] = items_out
    elif mtype == "journal":
        out["journal"] = True
        out["visible"] = vis if isinstance(vis, str) else "shown"
        items_out = []
        for it in (m.get("items") or []):
            if not isinstance(it, dict):
                continue
            rev = bool(it.get("revealed", True))
            ent = {"revealed": rev}
            if rev:
                ent["id"] = it.get("id") or ""
                ent["label"] = it.get("label") or ""
                if it.get("icon") is not None:
                    ent["icon"] = it["icon"]
            items_out.append(ent)
        out["items"] = items_out
    elif mtype != "text":
        # bar / pips
        mn = m.get("min", 0)
        mx = m.get("max", 100)
        out["min"] = mn
        out["max"] = mx
        lvs = m.get("levels") or []
        out["levels"] = _build_hud_levels(
            lvs,
            lambda i: mn if i == 0 else ((lvs[i - 1].get("to") if isinstance(lvs[i - 1], dict) and lvs[i - 1].get("to") is not None else mn - 1) + 1),
        )
    return out


def build_rulebook_hud(norm_rb: dict) -> dict:
    raw_meters = norm_rb.get("meters") or []
    visible_hud = []
    hidden_count = 0
    snapshot_meters = {}
    clock_obj = None

    for m in raw_meters:
        if not isinstance(m, dict) or not m.get("id"):
            continue
        mid = m["id"]
        mtype = m.get("type") or "bar"
        vis = m.get("visible")
        if vis in (False, "hidden"):
            hidden_count += 1
        else:
            visible_hud.append(_build_hud_meter(m))

        if mtype == "clock":
            start_str = str(m.get("start") or "2026-01-01T09:00")
            start_dt = lmstudio_bridge._parse_clock_dt(start_str)
            snapshot_meters[mid] = {"value": 0}
            clock_obj = {
                "at": start_str,
                "day": 1,
                "minute_of_day": start_dt.hour * 60 + start_dt.minute,
                "label": start_str.replace("T", " · "),
            }
        elif mtype == "text":
            snapshot_meters[mid] = {"value": 0, "text": str(m.get("default") or "")}
        elif mtype == "select":
            default_sel = m.get("default")
            if not default_sel:
                at_start_item = next((it for it in (m.get("items") or []) if isinstance(it, dict) and it.get("at_start")), None)
                if at_start_item:
                    default_sel = at_start_item.get("id")
            entry = {"value": 1 if default_sel else 0}
            if default_sel:
                entry["selected"] = default_sel
            snapshot_meters[mid] = entry
        elif mtype in ("journal", "collection"):
            start_items = []
            seen_sids = set()
            for it in (m.get("items") or []):
                if not isinstance(it, dict) or not it.get("id"):
                    continue
                s_val = it.get("start")
                is_start = bool(it.get("at_start")) or (s_val is True) or (isinstance(s_val, (int, float)) and s_val > 0)
                if is_start:
                    cnt = int(s_val if isinstance(s_val, (int, float)) and not isinstance(s_val, bool) and s_val > 0 else (it.get("start_count", 1) or 1))
                    start_items.append({"id": it["id"], "count": cnt})
                    seen_sids.add(it["id"])
            for sit in (m.get("starting_items") or []):
                if isinstance(sit, dict) and sit.get("id") and sit["id"] not in seen_sids:
                    start_items.append({"id": sit["id"], "count": int(sit.get("count") or 1)})
                    seen_sids.add(sit["id"])
            snapshot_meters[mid] = {"value": len(start_items), "items": start_items}
        elif mtype == "dice":
            snapshot_meters[mid] = {"value": 0}
        else:
            val = m.get("default")
            if val is None:
                val = m.get("min", 0)
            snapshot_meters[mid] = {"value": val}

    ordered_hud_meters = [m for m in visible_hud if m.get("hud") != "panel"] + [m for m in visible_hud if m.get("hud") == "panel"]
    hud_rulebook = {
        "id": norm_rb["id"],
        "name": norm_rb["name"],
        "version": int(norm_rb.get("version") or 1),
        "creator_username": norm_rb.get("creator_username") or LOCAL_USER_PROFILE["username"],
        "meters": ordered_hud_meters,
    }
    if hidden_count > 0:
        hud_rulebook["has_hidden_meters"] = True
        hud_rulebook["num_hidden_meters"] = hidden_count

    initial_state = {
        "rulebook_id": norm_rb["id"],
        "version": int(norm_rb.get("version") or 1),
        "meters": snapshot_meters,
    }
    if clock_obj is not None:
        initial_state["clock"] = clock_obj

    return {
        "rulebook": hud_rulebook,
        "initial_state": initial_state,
        "creator_user_id": norm_rb.get("creator_user_id") or LOCAL_USER_ID,
        "is_test_version": False,
    }


def _resolve_attached_lorebook_ids(owner_key: str, raw_obj: dict = None) -> list:
    lb_atts = LOCAL_STORE.get("lorebook_attachments") or {}
    val = lb_atts.get(owner_key)
    ids = []
    if isinstance(val, list):
        ids.extend(str(x) for x in val if x)
    elif isinstance(val, str) and val:
        ids.append(val)
    if isinstance(raw_obj, dict):
        for k in ("lorebook_ids", "attached_lorebook_ids"):
            if isinstance(raw_obj.get(k), list):
                ids.extend(str(x) for x in raw_obj[k] if x)
        for k in ("lorebook_id", "attached_lorebook_id", "attachedLorebookId"):
            if isinstance(raw_obj.get(k), str) and raw_obj[k]:
                ids.append(raw_obj[k])
    out = []
    for i in ids:
        if i and i not in out:
            out.append(i)
    return out


def _normalize_char_mode(val) -> str:
    s = str(val or "").strip().lower()
    if s in ("multi", "multiple", "multi_character", "cok_karakterli", "çok karakterli"):
        return "multi"
    if s in ("single", "solo", "single_character", "tek_karakter", "tek karakter"):
        return "single"
    return ""


def _infer_char_mode(ch: dict) -> str:
    if not isinstance(ch, dict):
        return "single"
    explicit = _normalize_char_mode(ch.get("rp_character_mode") or ch.get("character_mode"))
    if explicit:
        return explicit
    if str(ch.get("type") or "").upper() == "META" or (isinstance(ch.get("sub_characters"), list) and ch.get("sub_characters")):
        return "multi"
    tags = [str(t).lower() for t in (ch.get("tags") or [])]
    if any(k in tags for k in ("simülatör", "simulator", "multiple characters", "rpg", "game")):
        return "multi"
    name_low = str(ch.get("name") or "").lower()
    title_low = str(ch.get("title") or "").lower()
    if any(k in name_low for k in ("life", "simül", "simul", "rpg", "world")) or any(k in title_low for k in ("world", "simül", "simul", "rpg")):
        return "multi"
    raw_p = str(ch.get("persona") or ch.get("description") or "")
    raw_p_low = raw_p.replace("İ", "i").replace("I", "ı").lower()
    if any(m in raw_p_low for m in ("tüm dünyayı kapsamaktadır", "gerçek dünyanın birebir aynısı", "hakkında temel bilgiler", "dünya simülatörü", "birden fazla karakter")):
        return "multi"
    if len(re.findall(r"(?m)^##\s*", raw_p)) >= 2 and "{{user}}" in raw_p:
        return "multi"
    return "single"


def _extract_sub_char_ids(raw_obj: dict) -> list:
    if not isinstance(raw_obj, dict):
        return []
    ids = []
    for k in ("sub_character_ids", "member_ids"):
        v = raw_obj.get(k)
        if isinstance(v, list):
            for item in v:
                if isinstance(item, dict):
                    sid = str(item.get("id") or item.get("character_id") or "").strip()
                else:
                    sid = str(item or "").strip()
                if sid and sid not in ids:
                    ids.append(sid)
    for k in ("sub_characters", "members"):
        v = raw_obj.get(k)
        if isinstance(v, list):
            for item in v:
                if isinstance(item, dict):
                    sid = str(item.get("id") or item.get("character_id") or "").strip()
                else:
                    sid = str(item or "").strip()
                if sid and sid not in ids:
                    ids.append(sid)
    return ids


def _hydrate_sub_characters(ch: dict, _depth: int = 0) -> tuple:
    """Resolve ALL group sub-characters from sub_character_ids / sub_characters / members into full enriched dicts."""
    if not isinstance(ch, dict) or _depth > 1:
        return [], []
    hydrated = []
    seen_ids = set()
    ordered_ids = []
    # 1. Start with explicit inline sub_characters / members dicts (preserve inline fields if char not in store)
    inline_by_id = {}
    raw_inline = []
    for k in ("sub_characters", "members"):
        arr = ch.get(k)
        if isinstance(arr, list):
            for item in arr:
                if isinstance(item, dict):
                    sid = str(item.get("id") or item.get("character_id") or "").strip()
                    if sid:
                        inline_by_id.setdefault(sid, item)
                    elif item.get("name"):
                        raw_inline.append(dict(item))
    all_ids = _extract_sub_char_ids(ch)
    for sid in all_ids:
        if sid in seen_ids:
            continue
        seen_ids.add(sid)
        ordered_ids.append(sid)
        base = _find_char_global(sid)
        inl = inline_by_id.get(sid)
        if isinstance(base, dict):
            merged = dict(base)
            if isinstance(inl, dict):
                for fk, fv in inl.items():
                    if fv and not merged.get(fk):
                        merged[fk] = fv
            hydrated.append(enrich_character(merged, _depth=_depth + 1))
        elif isinstance(inl, dict):
            hydrated.append(enrich_character(dict(inl), _depth=_depth + 1))
    for inl_only in raw_inline:
        hydrated.append(inl_only)
    return hydrated, ordered_ids


def enrich_character(ch: dict, _depth: int = 0) -> dict:
    if not isinstance(ch, dict):
        return ch
    out = dict(ch)
    if _depth == 0:
        hydrated_subs, sub_ids = _hydrate_sub_characters(out, _depth=0)
        if hydrated_subs or sub_ids:
            out["sub_characters"] = hydrated_subs
            out["sub_character_ids"] = sub_ids
            out["sub_characters_count"] = len(hydrated_subs)
            if not out.get("type") or str(out.get("type")).upper() == "STANDARD":
                out["type"] = "META"
    out["rp_character_mode"] = _infer_char_mode(out)
    cid = out.get("id") or out.get("character_id") or ""
    lbs = LOCAL_STORE.get("lorebooks") or []
    attached_lb_ids = _resolve_attached_lorebook_ids(f"character:{cid}", out)
    attached_lbs = []
    for lid in attached_lb_ids:
        lb_obj = next((l for l in lbs if l.get("id") == lid or l.get("lorebook_id") == lid), None)
        if lb_obj:
            attached_lbs.append(normalize_lorebook(lb_obj))
    out["lorebooks"] = attached_lbs
    out["has_lorebooks"] = len(attached_lbs) > 0
    out["attached_lorebook_id"] = attached_lbs[0]["id"] if attached_lbs else None
    out["attachedLorebookId"] = attached_lbs[0]["id"] if attached_lbs else None

    rb_atts = LOCAL_STORE.get("rulebook_attachments") or {}
    rbs = LOCAL_STORE.get("rulebooks") or []
    attached_rb_id = rb_atts.get(f"character:{cid}") or out.get("rulebook_id")
    features = list(out.get("features") or [])
    if attached_rb_id:
        rb_obj = next((r for r in rbs if r.get("id") == attached_rb_id or r.get("rulebook_id") == attached_rb_id), None)
        if rb_obj:
            norm_rb = normalize_rulebook(rb_obj)
            out["has_rulebook"] = True
            out["rulebook_id"] = norm_rb["id"]
            out["rulebook_attached"] = True
            out["rulebook"] = build_rulebook_hud(norm_rb)
            if "rulebook" not in features:
                features.append("rulebook")
        else:
            out["has_rulebook"] = False
            out["rulebook_id"] = None
    else:
        out["has_rulebook"] = False
        out["rulebook_id"] = None
    out["features"] = features
    return out


def enrich_persona(p_item: dict) -> dict:
    if not isinstance(p_item, dict):
        return p_item
    out = dict(p_item)
    pid = out.get("id") or ""
    lbs = LOCAL_STORE.get("lorebooks") or []
    attached_lb_ids = _resolve_attached_lorebook_ids(f"persona:{pid}", out)
    attached_lbs = []
    for lid in attached_lb_ids:
        lb_obj = next((l for l in lbs if l.get("id") == lid or l.get("lorebook_id") == lid), None)
        if lb_obj:
            attached_lbs.append(normalize_lorebook(lb_obj))
    out["lorebooks"] = attached_lbs
    out["has_lorebooks"] = len(attached_lbs) > 0
    out["attached_lorebook_id"] = attached_lbs[0]["id"] if attached_lbs else None
    rb_atts = LOCAL_STORE.get("rulebook_attachments") or {}
    rbs = LOCAL_STORE.get("rulebooks") or []
    attached_rb_id = rb_atts.get(f"persona:{pid}") or out.get("rulebook_id")
    if attached_rb_id:
        rb_obj = next((r for r in rbs if r.get("id") == attached_rb_id or r.get("rulebook_id") == attached_rb_id), None)
        if rb_obj:
            norm_rb = normalize_rulebook(rb_obj)
            out["has_rulebook"] = True
            out["rulebook_id"] = norm_rb["id"]
            out["rulebook_hud"] = build_rulebook_hud(norm_rb)
    return out


def save_phone_photo(value):
    if not value:
        return ""
    if not isinstance(value, str) or len(value) > 4_000_000 or not value.startswith("data:image/jpeg;base64,"):
        raise ValueError("Fotoğraf JPEG olmalı ve 3 MB altında kalmalı.")
    data = base64.b64decode(value.split(",", 1)[1], validate=True)
    if not data.startswith(b"\xff\xd8\xff") or not data.endswith(b"\xff\xd9") or len(data) < 100:
        raise ValueError("Geçersiz fotoğraf.")
    name, _ = save_uploaded_image(data, "image/jpeg")
    return "/uploads/" + name


def save_uploaded_image(raw_bytes: bytes, mime_type: str = "", filename: str = None):
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    if filename:
        safe = os.path.basename(filename)
        safe = re.sub(r"[^a-zA-Z0-9._-]", "_", safe)
        if not safe or safe.startswith("."):
            safe = uuid.uuid4().hex + detect_image_ext(raw_bytes, mime_type)
    else:
        ext = detect_image_ext(raw_bytes, mime_type)
        safe = f"{uuid.uuid4().hex}{ext}"
    out_path = os.path.join(UPLOADS_DIR, safe)
    if raw_bytes:
        with open(out_path, "wb") as f:
            f.write(raw_bytes)
        try:
            CLOUD_SYNC.schedule_sync()
        except Exception:
            pass
    return safe, f"_local/uploads/{safe}"


print(
    f"Loaded {len(CHARACTERS)} real characters, {len(ALL_TAGS)} tags, {len(I18N_TR)} i18n keys, {len(ALL_SUB_CAPABILITIES)} sub-capabilities.",
    flush=True,
)

RUNTIME_SHIM = rb"""<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Meirchat">
<meta name="theme-color" content="#0b0c10">
<link rel="apple-touch-icon" sizes="180x180" href="/meirchat/meirchat-icon-180.png">
<script>
(function(){
  function ensureViewportCover() {
    try {
      var vps = document.querySelectorAll('meta[name="viewport"]');
      if (vps.length) {
        var vp = vps[vps.length - 1];
        var c = vp.getAttribute("content") || "width=device-width, initial-scale=1";
        if (!/viewport-fit\s*=\s*cover/i.test(c)) vp.setAttribute("content", c + ", viewport-fit=cover");
      } else if (document.head) {
        var m = document.createElement("meta");
        m.name = "viewport";
        m.content = "width=device-width, initial-scale=1, viewport-fit=cover";
        document.head.appendChild(m);
      }
    } catch (e) {}
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", ensureViewportCover);
  } else {
    ensureViewportCover();
  }
})();
</script>
<style id="meirchat-ui-overrides">
  /* 2- Remove Sign In / Sign Out controls */
  [data-testid="LoginButton"],
  [data-testid="NavigationPinnedFooter"],
  [data-testid="Footer-LoginLink"] {
    display: none !important;
  }

  /* 3- Remove Get Premium / Subscribe / Promo bell / Premium tier label / Profile Current Plan */
  [data-testid="GetPremiumButton"],
  [data-testid="Navigation-SubscribeLink"],
  [data-testid="UserProfilePlanSection"],
  [data-testid="CurrentPlan"],
  [data-testid="UserAccountLink"] > :not(:first-child),
  button[aria-label="notifications"],
  :not(html):not(body)[class*="announcekit"],
  :not(html):not(body)[id*="announcekit"],
  .announcekit-widget,
  .announcekit-booster-bar,
  .announcekit-booster-modal,
  .announcekit-frame-wrapper {
    display: none !important;
  }
  body[class*="announcekit"] {
    padding-top: 0 !important;
    margin-top: 0 !important;
  }
  [data-testid="UserAccountLink"] {
    border: none !important;
    padding: 0 !important;
    gap: 0 !important;
  }

  /* Remove NEW / BETA badge pills from sidebar navigation menus */
  [data-testid="NavigationScrollArea"] .text-xs.rounded-sm.bg-blue-1,
  [data-testid="NavigationScrollArea"] .text-xs.rounded-sm.bg-yellow-2 {
    display: none !important;
  }

  /* 4- Remove Help menu */
  [data-testid="Navigation-HelpLink"] {
    display: none !important;
  }

  /* 5- Remove Leaderboard and Blocked Creators menus */
  [data-testid="Navigation-LeaderboardLink"],
  [data-testid="Navigation-BlockedCreatorsLink"] {
    display: none !important;
  }

  /* 6- Remove sidebar bottom block (socials, legal links, Web version) */
  [data-testid="NavigationListFooter"],
  [data-testid="Navigation"] .shrink-0:has([data-testid="NavigationListFooter"]),
  [data-testid="NavigationScrollArea"] .shrink-0:has([data-testid="NavigationListFooter"]) {
    display: none !important;
  }

  /* Hide empty sidebar section divider once Help + Subscribe are hidden */
  [data-testid="NavigationScrollArea"] > div > div:has([data-testid="Navigation-HelpLink"]):not(:has(a:not([data-testid="Navigation-HelpLink"]):not([data-testid="Navigation-SubscribeLink"]))) {
    display: none !important;
  }

  /* 7- Crisp sizing for modern Meirchat SVG logos */
  img[src*="/meirchat/meirchat-logo-"] {
    height: 26px !important;
    width: auto !important;
    max-width: 150px !important;
    object-fit: contain !important;
  }
  img[src*="/meirchat/meirchat-icon.svg"] {
    height: 30px !important;
    width: 30px !important;
    object-fit: contain !important;
  }
</style>
<script>
(function(){
  try {
    if (!localStorage.getItem("local_spicychat_logged_out") && !localStorage.getItem("refreshToken0")) {
      localStorage.setItem("refreshToken0", "local-spicychat-refresh-token");
    }
  } catch (e) {}

  function rewriteUrl(u){
    if (typeof u !== "string") return u;
    try {
      if (u.indexOf("https://prod.nd-api.com") === 0) {
        var pu = new URL(u);
        return window.location.origin + "/__local_api" + pu.pathname + pu.search;
      }
      if (u.indexOf("https://auth.spicychat.ai") === 0) {
        var au = new URL(u);
        return window.location.origin + "/__local_auth" + au.pathname + au.search;
      }
      if (u.indexOf("https://ts-") === 0 && u.indexOf(".nd-api.com") !== -1) {
        var tu = new URL(u);
        return window.location.origin + "/__local_ts" + tu.pathname + tu.search;
      }
      if (u.indexOf("https://") === 0 && u.indexOf(".recombee.com") !== -1) {
        var ru = new URL(u);
        return window.location.origin + "/__local_recombee" + ru.pathname + ru.search;
      }
      if (u.indexOf("https://cdn.nd-api.com/_local/") === 0) {
        var cu = new URL(u);
        return window.location.origin + "/" + cu.pathname.slice("/_local/".length);
      }
      if (u.indexOf("announcekit.co") !== -1 || u.indexOf("announcekit.app") !== -1 || u.indexOf("tapfiliate.com") !== -1 || u.indexOf("trackjs.com") !== -1) {
        return window.location.origin + "/__local_noop.js";
      }
    } catch (e) {}
    return u;
  }

  try {
    if (navigator.serviceWorker && navigator.serviceWorker.getRegistrations) {
      navigator.serviceWorker.getRegistrations().then(function(regs){
        for (var i = 0; i < regs.length; i++) {
          try { regs[i].unregister(); } catch (e) {}
        }
      }).catch(function(){});
    }
    if (window.caches && caches.keys) {
      caches.keys().then(function(keys){
        for (var i = 0; i < keys.length; i++) {
          if (/workbox|pages|images|assets|boot-critical/i.test(keys[i])) {
            try { caches.delete(keys[i]); } catch (e) {}
          }
        }
      }).catch(function(){});
    }
  } catch (e) {}

  var origOpen = XMLHttpRequest.prototype.open;
  XMLHttpRequest.prototype.open = function(method, url){
    var args = Array.prototype.slice.call(arguments);
    var rw = rewriteUrl(url);
    args[1] = rw;
    this._mcMethod = String(method || "GET").toUpperCase();
    this._mcUrl = String(rw || "");
    return origOpen.apply(this, args);
  };

  function maybeInjectCharMode(method, url, body){
    try {
      var m = String(method || "").toUpperCase();
      if (m !== "POST" && m !== "PATCH" && m !== "PUT") return body;
      var u = String(url || "");
      if (!/\/__local_api\/(?:v[12]\/)?(?:characters|chatbots)(?:\/[0-9a-f-]{36})?(?:\/)?(?:\?|$)/i.test(u)) return body;
      var mode = window.__meirchatCharMode;
      if (mode !== "single" && mode !== "multi") return body;
      if (typeof body !== "string" || !body.trim() || body.trim().charAt(0) !== "{") return body;
      var obj = JSON.parse(body);
      if (obj && typeof obj === "object" && !Array.isArray(obj)) {
        obj.rp_character_mode = mode;
        return JSON.stringify(obj);
      }
    } catch (e) {}
    return body;
  }

  var origSend = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.send = function(body){
    var patched = maybeInjectCharMode(this._mcMethod, this._mcUrl, body);
    return origSend.call(this, patched);
  };

  if (window.fetch) {
    var origFetch = window.fetch;
    window.fetch = function(input, init){
      var fUrl = "";
      var fMethod = (init && init.method) ? init.method : "GET";
      if (typeof input === "string") {
        input = rewriteUrl(input);
        fUrl = input;
      } else if (input && typeof input.url === "string") {
        var nu = rewriteUrl(input.url);
        fUrl = nu;
        fMethod = input.method || fMethod;
        if (nu !== input.url) {
          input = new Request(nu, input);
        }
      }
      if (init && typeof init.body === "string") {
        var nb = maybeInjectCharMode(fMethod, fUrl, init.body);
        if (nb !== init.body) {
          init = Object.assign({}, init, { body: nb });
        }
      }
      return origFetch.call(this, input, init);
    };
  }

  function rewriteSrcset(val){
    if (typeof val !== "string" || val.indexOf("https://cdn.nd-api.com/_local/") === -1) return val;
    return val.split(",").map(function(part){
      var trimmed = part.trim();
      if (!trimmed) return part;
      var sp = trimmed.indexOf(" ");
      if (sp === -1) return rewriteUrl(trimmed);
      return rewriteUrl(trimmed.slice(0, sp)) + trimmed.slice(sp);
    }).join(", ");
  }

  var imgDesc = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, "src");
  if (imgDesc && imgDesc.set) {
    Object.defineProperty(HTMLImageElement.prototype, "src", {
      get: function(){ return imgDesc.get.call(this); },
      set: function(v){ return imgDesc.set.call(this, rewriteUrl(v)); },
      configurable: true
    });
  }
  var imgSrcsetDesc = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, "srcset");
  if (imgSrcsetDesc && imgSrcsetDesc.set) {
    Object.defineProperty(HTMLImageElement.prototype, "srcset", {
      get: function(){ return imgSrcsetDesc.get.call(this); },
      set: function(v){ return imgSrcsetDesc.set.call(this, rewriteSrcset(v)); },
      configurable: true
    });
  }
  if (typeof HTMLSourceElement !== "undefined") {
    var srcSrcsetDesc = Object.getOwnPropertyDescriptor(HTMLSourceElement.prototype, "srcset");
    if (srcSrcsetDesc && srcSrcsetDesc.set) {
      Object.defineProperty(HTMLSourceElement.prototype, "srcset", {
        get: function(){ return srcSrcsetDesc.get.call(this); },
        set: function(v){ return srcSrcsetDesc.set.call(this, rewriteSrcset(v)); },
        configurable: true
      });
    }
  }
  if (typeof HTMLScriptElement !== "undefined") {
    var scriptSrcDesc = Object.getOwnPropertyDescriptor(HTMLScriptElement.prototype, "src");
    if (scriptSrcDesc && scriptSrcDesc.set) {
      Object.defineProperty(HTMLScriptElement.prototype, "src", {
        get: function(){ return scriptSrcDesc.get.call(this); },
        set: function(v){ return scriptSrcDesc.set.call(this, rewriteUrl(v)); },
        configurable: true
      });
    }
  }
  var origSetAttr = Element.prototype.setAttribute;
  Element.prototype.setAttribute = function(name, value){
    if (name === "src" && typeof value === "string") {
      value = rewriteUrl(value);
    } else if (name === "srcset" && typeof value === "string") {
      value = rewriteSrcset(value);
    }
    return origSetAttr.call(this, name, value);
  };

  /* 8- Rebrand any hardcoded SpicyChat text / title to Meirchat + translate hardcoded labels */
  var brandRe = /spicychat(?:\.ai)?/gi;
  var trExactMap = {
    "Creator Analytics": "Olu\u015fturucu \u0130statistikleri",
    "Chatbots": "Karakterler",
    "Dismiss": "Kapat"
  };
  function replaceBrandText(node){
    if (!node) return;
    if (node.nodeType === 3) {
      var val = node.nodeValue;
      if (!val) return;
      var trimmed = val.trim();
      if (trExactMap[trimmed]) {
        node.nodeValue = val.replace(trimmed, trExactMap[trimmed]);
        return;
      }
      if (brandRe.test(val)) {
        brandRe.lastIndex = 0;
        node.nodeValue = val.replace(brandRe, "Meirchat");
      }
      return;
    }
    if (node.nodeType === 1) {
      var tag = node.tagName;
      if (tag === "SCRIPT" || tag === "STYLE") return;
      ["alt", "title", "aria-label", "placeholder"].forEach(function(attr){
        var v = node.getAttribute(attr);
        if (v && brandRe.test(v)) {
          brandRe.lastIndex = 0;
          origSetAttr.call(node, attr, v.replace(brandRe, "Meirchat"));
        }
      });
      for (var c = node.firstChild; c; c = c.nextSibling) {
        replaceBrandText(c);
      }
    }
  }
  function syncTitle(){
    if (document.title && brandRe.test(document.title)) {
      brandRe.lastIndex = 0;
      document.title = document.title.replace(brandRe, "Meirchat");
    }
  }
  function startBrandObserver(){
    syncTitle();
    if (document.body) replaceBrandText(document.body);
    var obs = new MutationObserver(function(mutations){
      syncTitle();
      for (var i = 0; i < mutations.length; i++) {
        var m = mutations[i];
        if (m.type === "characterData") {
          replaceBrandText(m.target);
        } else if (m.addedNodes) {
          for (var j = 0; j < m.addedNodes.length; j++) {
            replaceBrandText(m.addedNodes[j]);
          }
        }
      }
    });
    obs.observe(document.documentElement, { childList: true, subtree: true, characterData: true });
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", startBrandObserver);
  } else {
    startBrandObserver();
  }
})();
</script>
<link rel="stylesheet" href="/meirchat/lmstudio-ui.css?v=45">
<link rel="stylesheet" href="/meirchat/meirchat-v2-phone.css?v=29">
<script defer src="/meirchat/lmstudio-ui.js?v=50"></script>
<script defer src="/meirchat/meirchat-v2-phone.js?v=37"></script>"""


def run_typesense_search(search_req):
    collection = search_req.get("collection") or "public_characters"
    q = (search_req.get("q") or "*").strip()
    filter_by = search_req.get("filter_by") or ""
    sort_by = search_req.get("sort_by") or "num_messages_24h:desc"
    page = max(1, int(search_req.get("page") or 1))
    per_page = max(1, min(100, int(search_req.get("per_page") or 24)))
    facet_by = [f.strip() for f in (search_req.get("facet_by") or "").split(",") if f.strip()]

    if "lorebook" in collection:
        items = [normalize_lorebook(l) for l in LOCAL_STORE.get("lorebooks", [])]
    elif "rulebook" in collection:
        items = [normalize_rulebook(r) for r in LOCAL_STORE.get("rulebooks", [])]
    elif "creator" in collection:
        seen = {}
        for c in CHARACTERS:
            u = c["creator_username"]
            if u not in seen:
                seen[u] = {
                    "id": u,
                    "user_id": u,
                    "username": u,
                    "name": u,
                    "avatar_url": c["avatar_url"],
                    "num_messages": c["num_messages"],
                    "num_characters": 1,
                }
            else:
                seen[u]["num_messages"] += c["num_messages"]
                seen[u]["num_characters"] += 1
        items = list(seen.values())
    else:
        items = [enrich_character(c) for c in (list(CHARACTERS) + list(LOCAL_STORE.get("custom_characters", [])))]

    if q and q != "*":
        ql = q.lower()
        items = [
            c for c in items
            if ql in str(c.get("name", "")).lower()
            or ql in str(c.get("title", "")).lower()
            or ql in str(c.get("description", "")).lower()
            or any(ql in str(t).lower() for t in (c.get("tags") or []))
            or ql in str(c.get("creator_username", "")).lower()
        ]

    # Filter by id:[...] or character_id:[...] (used by Favorites & Favorite Collections pages)
    id_groups = re.findall(r"(?:^|&&\s*)(?:id|character_id):=?\[([^\]]+)\]", filter_by)
    for grp in id_groups:
        wanted_ids = {w.strip().strip("'\"`") for w in grp.split(",") if w.strip()}
        if wanted_ids:
            items = [
                c for c in items
                if str(c.get("id") or "") in wanted_ids
                or str(c.get("character_id") or "") in wanted_ids
                or str(c.get("lorebook_id") or "") in wanted_ids
            ]

    if "type:=META" in filter_by or "type:='META'" in filter_by:
        items = [c for c in items if str(c.get("type", "STANDARD")).upper() == "META"]
    elif "type:!=META" in filter_by or "type:!='META'" in filter_by:
        items = [c for c in items if str(c.get("type", "STANDARD")).upper() != "META"]

    if "is_nsfw:=false" in filter_by:
        items = [c for c in items if not c.get("is_nsfw")]

    inc_tags = re.findall(r"tags:=\[([^\]]+)\]", filter_by)
    for grp in inc_tags:
        wanted = [w.strip().strip("'\"`") for w in grp.split(",") if w.strip()]
        if wanted:
            wanted_lower = {w.lower() for w in wanted}
            items = [c for c in items if any(str(t).lower() in wanted_lower for t in (c.get("tags") or []))]

    exc_tags = re.findall(r"tags:!=\[([^\]]+)\]", filter_by)
    for grp in exc_tags:
        banned = {w.strip().strip("'\"`").lower() for w in grp.split(",") if w.strip()}
        if banned:
            items = [c for c in items if not any(str(t).lower() in banned for t in (c.get("tags") or []))]

    if "rating_score:desc" in sort_by:
        items.sort(key=lambda c: c.get("rating_score", 0), reverse=True)
    elif "num_messages:desc" in sort_by:
        items.sort(key=lambda c: c.get("num_messages", 0), reverse=True)
    elif "createdAt:desc" in sort_by:
        items.sort(key=lambda c: c.get("createdAt", 0), reverse=True)
    else:
        items.sort(key=lambda c: c.get("num_messages_24h", c.get("num_messages", 0)), reverse=True)

    facet_counts = []
    for field in facet_by:
        counts = {}
        for c in items:
            val = c.get(field)
            if isinstance(val, list):
                for v in val:
                    counts[str(v)] = counts.get(str(v), 0) + 1
            elif val is not None:
                counts[str(val)] = counts.get(str(val), 0) + 1
        facet_counts.append({
            "counts": [
                {"count": cnt, "highlighted": k, "value": k}
                for k, cnt in sorted(counts.items(), key=lambda x: -x[1])[:40]
            ],
            "field_name": field,
            "sampled": False,
            "stats": {"total_values": len(counts)},
        })

    total = len(items)
    start = (page - 1) * per_page
    page_items = items[start:start + per_page]

    hits = [
        {
            "document": doc,
            "highlight": {},
            "highlights": [],
            "text_match": 1000,
        }
        for doc in page_items
    ]

    return {
        "facet_counts": facet_counts,
        "found": total,
        "hits": hits,
        "out_of": total,
        "page": page,
        "request_params": {
            "collection_name": collection,
            "per_page": per_page,
            "q": q,
        },
        "search_time_ms": 1,
    }


def make_auth_token_response():
    now = int(time.time())
    exp = now + 86400 * 30
    access_payload = {
        "sub": LOCAL_USER_ID,
        "iss": "https://auth.spicychat.ai",
        "aud": ["https://prod.nd-api.com"],
        "exp": exp,
        "iat": now,
        "org_code": "org_7d8efc10ab9",
        "permissions": ALL_USER_PERMISSIONS,
        "roles": [{"id": "paid_premium", "key": "paid_premium", "name": "Premium"}],
        "email": LOCAL_USER_PROFILE["email"],
        "given_name": "Local",
        "family_name": "User",
    }
    id_payload = {
        "sub": LOCAL_USER_ID,
        "iss": "https://auth.spicychat.ai",
        "exp": exp,
        "iat": now,
        "email": LOCAL_USER_PROFILE["email"],
        "given_name": "Local",
        "family_name": "User",
        "picture": "",
        "org_code": "org_7d8efc10ab9",
        "roles": [{"id": "paid_premium", "key": "paid_premium", "name": "Premium"}],
        "permissions": ALL_USER_PERMISSIONS,
    }
    return {
        "access_token": make_local_jwt(access_payload),
        "id_token": make_local_jwt(id_payload),
        "refresh_token": "local-spicychat-refresh-token",
        "token_type": "Bearer",
        "expires_in": 86400 * 30,
        "scope": "openid profile email offline",
    }


def _find_char_global(char_id):
    return CHAR_BY_ID.get(char_id) or next(
        (
            c
            for c in LOCAL_STORE.get("custom_characters", [])
            if c.get("id") == char_id or c.get("character_id") == char_id
        ),
        None,
    )


def _normalize_conv_messages(conv: dict):
    for m in conv.get("messages", []):
        if isinstance(m.get("created_at"), (int, float)):
            m["created_at"] = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())
        m.setdefault("prev_id", "")
        m.setdefault("is_last_id", False)
    if conv.get("messages"):
        conv["messages"][-1]["is_last_id"] = True


def get_conversation_by_id(conv_id: str):
    if not conv_id:
        return None
    convs = LOCAL_STORE.setdefault("conversations", {})
    if conv_id in convs:
        _normalize_conv_messages(convs[conv_id])
        return convs[conv_id]
    for cdata in convs.values():
        if isinstance(cdata, dict) and cdata.get("conversation_id") == conv_id:
            _normalize_conv_messages(cdata)
            return cdata
    return None


def create_new_conversation(char_id: str, user_persona_id: str = None, mode: str = "chat", custom_messages=None, persist=True):
    convs = LOCAL_STORE.setdefault("conversations", {})
    ch = _find_char_global(char_id)
    greeting = (ch or {}).get("greeting") or "Merhaba! Sohbete hazir misin?"
    conv_id = f"conv-{uuid.uuid4()}"
    now_ms = int(time.time() * 1000)
    now_iso = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())
    if isinstance(custom_messages, list) and custom_messages:
        msgs = []
        prev_id = ""
        for idx, cm in enumerate(custom_messages):
            mid = cm.get("id") or f"msg-{uuid.uuid4()}"
            m_out = {
                "id": mid,
                "conversation_id": conv_id,
                "character_id": cm.get("character_id") or char_id,
                "role": cm.get("role") or "bot",
                "content": cm.get("content") or "",
                "prev_id": cm.get("prev_id") if cm.get("prev_id") is not None else prev_id,
                "is_last_id": idx == len(custom_messages) - 1,
                "createdAt": cm.get("createdAt") or (now_ms + idx),
                "created_at": cm.get("created_at") or now_iso,
            }
            if isinstance(cm.get("rulebook"), dict):
                m_out["rulebook"] = copy.deepcopy(cm["rulebook"])
            if cm.get("image_url"):
                m_out["image_url"] = cm["image_url"]
            if cm.get("image_description"):
                m_out["image_description"] = cm["image_description"]
            msgs.append(m_out)
            prev_id = mid
    else:
        greet_char_id = (ch or {}).get("greeting_character_id") or char_id
        msgs = [
            {
                "id": f"msg-greeting-{uuid.uuid4()}",
                "conversation_id": conv_id,
                "character_id": greet_char_id,
                "role": "bot",
                "content": greeting,
                "prev_id": "",
                "is_last_id": True,
                "createdAt": now_ms,
                "created_at": now_iso,
            }
        ]
    conv = {
        "conversation_id": conv_id,
        "character_id": char_id,
        "user_persona_id": user_persona_id or "",
        "mode": mode or "chat",
        "label": (ch or {}).get("name") or "Sohbet",
        "createdAt": now_ms,
        "updatedAt": now_ms,
        "messages": msgs,
    }
    if persist:
        convs[conv_id] = conv
        LOCAL_STORE.setdefault("latest_conv_by_char", {})[char_id] = conv_id
        save_local_store()
    return conv


def has_chat_history(conv: dict) -> bool:
    if not isinstance(conv, dict):
        return False
    msgs = conv.get("messages") or []
    if len(msgs) > 1:
        return True
    return any(isinstance(m, dict) and m.get("role") == "user" for m in msgs)


def find_existing_conversation_for_char(char_id: str):
    """Return latest saved conversation for char_id that actually has chat history, else None."""
    if not char_id:
        return None
    latest_map = LOCAL_STORE.get("latest_conv_by_char") or {}
    if char_id in latest_map:
        latest_c = get_conversation_by_id(latest_map[char_id])
        if latest_c and has_chat_history(latest_c):
            return latest_c
    convs = LOCAL_STORE.get("conversations") or {}
    candidates = []
    for key_c, cdata in convs.items():
        if not isinstance(cdata, dict):
            continue
        if (cdata.get("character_id") == char_id or key_c == char_id) and has_chat_history(cdata):
            _normalize_conv_messages(cdata)
            candidates.append(cdata)
    if not candidates:
        return None
    candidates.sort(key=lambda x: x.get("updatedAt") or x.get("createdAt") or 0, reverse=True)
    return candidates[0]


def get_or_create_conversation(char_id, conv_id=None):
    if conv_id and conv_id != "new":
        found = get_conversation_by_id(conv_id)
        if found:
            return found
    convs = LOCAL_STORE.setdefault("conversations", {})
    latest_map = LOCAL_STORE.get("latest_conv_by_char") or {}
    if char_id in latest_map:
        latest_c = get_conversation_by_id(latest_map[char_id])
        if latest_c:
            return latest_c
    if char_id not in convs:
        ch = _find_char_global(char_id)
        greeting = (ch or {}).get("greeting") or "Hello! Ready to start our roleplay?"
        conv_id = f"conv-{char_id}"
        now_ms = int(time.time() * 1000)
        now_iso = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())
        def_pid = LOCAL_USER_PROFILE.get("default_persona_id") or ""
        convs[char_id] = {
            "conversation_id": conv_id,
            "character_id": char_id,
            "user_persona_id": def_pid,
            "mode": "chat",
            "createdAt": now_ms,
            "updatedAt": now_ms,
            "messages": [
                {
                    "id": f"msg-greeting-{char_id}",
                    "conversation_id": conv_id,
                    "character_id": char_id,
                    "role": "bot",
                    "content": greeting,
                    "prev_id": "",
                    "is_last_id": True,
                    "createdAt": now_ms,
                    "created_at": now_iso,
                }
            ],
        }
        save_local_store()
    else:
        _normalize_conv_messages(convs[char_id])
    return convs[char_id]


def build_linear_history(messages: list, stop_at_id: str = "", chosen_alt_id: str = "") -> list:
    """Resolve active linear branch from conversation messages (handling swipe alternatives)."""
    if not messages:
        return []
    ordered = sorted(messages, key=lambda x: x.get("createdAt") or 0)
    if stop_at_id:
        idx = next((i for i, m in enumerate(ordered) if m.get("id") == stop_at_id), None)
        if idx is not None:
            ordered = ordered[: idx + 1]

    # Group bot alternatives sharing the same prev_id and pick chosen_alt_id, active (!is_alternative), or latest
    siblings_by_prev = {}
    for m in ordered:
        if m.get("role") == "bot" and m.get("prev_id"):
            siblings_by_prev.setdefault(m["prev_id"], []).append(m)

    drop_ids = set()
    for prev_k, sibs in siblings_by_prev.items():
        if len(sibs) <= 1:
            continue
        winner = (
            next((s for s in sibs if chosen_alt_id and s.get("id") == chosen_alt_id), None)
            or next((s for s in reversed(sibs) if not s.get("is_alternative")), None)
            or sibs[-1]
        )
        for s in sibs:
            if s.get("id") != winner.get("id"):
                drop_ids.add(s.get("id"))

    return [m for m in ordered if m.get("id") not in drop_ids]


class SpicyChatHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=SITE_DIR, **kwargs)

    def _is_https(self) -> bool:
        xfp = str(self.headers.get("X-Forwarded-Proto") or "").split(",", 1)[0].strip().lower()
        if xfp == "https":
            return True
        if xfp == "http":
            return False
        return bool(
            os.environ.get("RENDER")
            or os.environ.get("RENDER_EXTERNAL_URL")
            or os.environ.get("RAILWAY_PROJECT_ID")
            or os.environ.get("RAILWAY_PUBLIC_DOMAIN")
        )

    def _public_origin(self) -> str:
        host = self.headers.get("Host") or "127.0.0.1:8090"
        proto = "https" if self._is_https() else "http"
        return f"{proto}://{host}"

    def _is_authenticated(self) -> bool:
        if not AUTH_PASSWORD:
            return True
        raw_cookie = self.headers.get("Cookie") or ""
        if not raw_cookie:
            return False
        try:
            c = http.cookies.SimpleCookie()
            c.load(raw_cookie)
            morsel = c.get(AUTH_COOKIE_NAME)
            if not morsel:
                return False
            return hmac.compare_digest(str(morsel.value or ""), _make_auth_token())
        except Exception:
            return False

    def _send_html(self, html_bytes: bytes, status: int = 200, extra_headers=None):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html_bytes)))
        for k, v in (extra_headers or []):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(html_bytes)

    def _send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if not self.path.startswith("/__local_lms/backup/"):
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self):
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return b""
        return self.rfile.read(length)

    def _read_json(self, raw_body):
        if not raw_body:
            return {}
        try:
            return json.loads(raw_body.decode("utf-8"))
        except Exception:
            return {}

    def _handle_backup(self, path, method, raw_body, query):
        if path == "/backup/status":
            self._send_json({**CLOUD_SYNC.get_status(), "auth_enabled": bool(AUTH_PASSWORD)})
            return
        if path == "/backup/sync" and method == "POST":
            self._send_json(CLOUD_SYNC.sync_now())
            return
        if path == "/backup/chats" and method == "GET":
            self._send_json({"chats": chat_transfer.catalog(snapshot_local_store())})
            return
        if path == "/backup/snapshots" and method == "GET":
            self._send_json({"ok": True, "snapshots": _list_local_snapshots()})
            return
        if path == "/backup/snapshots/restore" and method == "POST":
            body = self._read_json(raw_body)
            snap_name = str(body.get("name") or "").strip()
            if not _SNAPSHOT_NAME_RE.fullmatch(snap_name):
                self._send_json({"ok": False, "error": "Geçersiz anlık yedek adı."}, 400)
                return
            snap_path = os.path.join(_backups_dir(), snap_name)
            if not os.path.isfile(snap_path):
                self._send_json({"ok": False, "error": "Anlık yedek bulunamadı."}, 404)
                return
            try:
                with open(snap_path, encoding="utf-8") as sf:
                    snap_data = json.load(sf)
                if not isinstance(snap_data, dict):
                    raise ValueError("not dict")
                chat_transfer.validate_store(snap_data)
            except Exception:
                self._send_json({"ok": False, "error": "Anlık yedek dosyası geçersiz veya bozuk."}, 400)
                return
            preview = bool(body.get("preview"))
            with STORE_LOCK:
                cur_snap = snapshot_local_store()
                digest = hmac.new(_BACKUP_CONFIRM_KEY, snap_name.encode("utf-8"), hashlib.sha256)
                digest.update(json.dumps(cur_snap, sort_keys=True, ensure_ascii=False).encode())
                token = digest.hexdigest()
                if preview:
                    self._send_json({
                        "ok": True,
                        "preview": {
                            "name": snap_name,
                            "current_conversations": len(cur_snap.get("conversations") or {}),
                            "incoming_conversations": len(snap_data.get("conversations") or {}),
                        },
                        "confirmation": token,
                    })
                    return
                if self.headers.get("X-Meirchat-Confirm") != token:
                    self._send_json({"ok": False, "error": "Önizleme gerekli veya veriler değişti. Yeniden deneyin."}, 409)
                    return
                restored = sanitize_store_for_cloud(snap_data)
                for p_name in ("lmstudio", "groq", "openrouter", "aihorde", "nvidia", "oneai", "colab", "custom_local"):
                    bucket = p_name + "_settings"
                    cur_s = LOCAL_STORE.get(bucket) or {}
                    if bucket not in restored and not cur_s:
                        continue
                    target = restored.setdefault(bucket, {})
                    for key in ("base_url", "api_key"):
                        target.pop(key, None)
                        if key in cur_s:
                            target[key] = cur_s[key]
                if "user_profile" in restored:
                    restored["user_profile"]["permissions"] = list(ALL_USER_PERMISSIONS)
                write_store_snapshot(restored, force_backup=True)
                LOCAL_STORE.clear()
                LOCAL_STORE.update(restored)
                LOCAL_USER_PROFILE.update(restored.get("user_profile", {}))
            try:
                CLOUD_SYNC.schedule_sync()
            except Exception:
                pass
            self._send_json({"ok": True, "name": snap_name, "message": "Yerel anlık yedek geri yüklendi."})
            return
        if path in ("/backup/export", "/backup/chat") and method == "GET":
            snapshot = snapshot_local_store()
            stamp = time.strftime("%Y%m%d-%H%M%S")
            if path == "/backup/chat":
                cid = urllib.parse.parse_qs(query).get("id", [""])[0]
                payload = chat_transfer.export_chat(snapshot, cid, UPLOADS_DIR)
                name = f"meirchat-sohbet-{stamp}.json"
            else:
                payload = json.dumps(sanitize_store_for_cloud(snapshot), ensure_ascii=False, indent=2).encode()
                name = f"meirchat-yedek-{stamp}.json"
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Disposition", f'attachment; filename="{name}"')
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        if method != "POST" or path not in ("/backup/chat/preview", "/backup/chat/import",
                                            "/backup/preview", "/backup/import"):
            self._send_json({"error": "Geçersiz yedekleme işlemi."}, 405)
            return
        body = self._read_json(raw_body)
        preview = path.endswith("/preview")
        single = path.startswith("/backup/chat/")
        if not single:
            chat_transfer.validate_store(body)
        with STORE_LOCK:
            snap = snapshot_local_store()
            if single:
                info, additions, files = chat_transfer.plan_import(snap, body, UPLOADS_DIR)
            else:
                def counts(data):
                    return {key: len(data[key]) for key in (*chat_transfer.COLLECTIONS, "conversations")}
                info = {"current": counts(snap), "incoming": counts(body)}
            # Bind explicit confirmation to both the exact input and the state previewed.
            digest = hmac.new(_BACKUP_CONFIRM_KEY, raw_body, hashlib.sha256)
            digest.update(json.dumps(snap, sort_keys=True, ensure_ascii=False).encode())
            token = digest.hexdigest()
            if preview:
                result = {"ok": True, "preview": info, "confirmation": token}
            elif self.headers.get("X-Meirchat-Confirm") != token:
                result = None
            elif single:
                if additions:
                    chat_transfer.commit(LOCAL_STORE, snap, additions, files, write_store_snapshot)
                result = {"ok": True, "mode": info["mode"], "id": info["id"]}
            else:
                restored = sanitize_store_for_cloud(body)
                # Never pair a local key (including one supplied via environment)
                # with a provider address read from an imported file.
                for name in ("lmstudio", "groq", "openrouter", "aihorde", "nvidia", "oneai", "colab", "custom_local"):
                    bucket = name + "_settings"
                    settings = LOCAL_STORE.get(bucket) or {}
                    if bucket not in restored and not settings:
                        continue
                    target = restored.setdefault(bucket, {})
                    for key in ("base_url", "api_key"):
                        target.pop(key, None)
                        if key in settings:
                            target[key] = settings[key]
                if "user_profile" in restored:
                    restored["user_profile"]["permissions"] = list(ALL_USER_PERMISSIONS)
                write_store_snapshot(restored)
                LOCAL_STORE.clear()
                LOCAL_STORE.update(restored)
                LOCAL_USER_PROFILE.update(restored.get("user_profile", {}))
                result = {"ok": True, "message": "Tam yedek geri yüklendi."}
        if result is None:
            self._send_json({"error": "Önizleme gerekli veya veriler değişti. Dosyayı yeniden seçin."}, 409)
            return
        if not preview and result.get("mode") != "duplicate":
            try:
                CLOUD_SYNC.schedule_sync()
            except Exception:
                pass
        self._send_json(result)

    def _handle_local_api(self, method):
        parsed = urllib.parse.urlsplit(self.path)
        p = parsed.path
        if p == "/__local_studio":
            self._send_json({"error": "Meirchat Studyo sayfasi kaldirildi."}, 404)
            return True
        if p.startswith("/__local_lms/backup/"):
            origin = self.headers.get("Origin")
            if origin and origin.rstrip("/") != self._public_origin():
                self.close_connection = True
                self._send_json({"error": "Yedekleme için Meirchat sayfasını açın."}, 403)
                return True
            if AUTH_PASSWORD and not self._is_authenticated():
                self.close_connection = True
                self._send_json({"error": "Oturum gerekli. Lütfen giriş yapın."}, 401)
                return True
            if p.startswith("/__local_lms/backup/chat/"):
                length = self.headers.get("Content-Length", "0")
                if not length.isdecimal() or len(length) > 10 or int(length) > chat_transfer.MAX_BYTES:
                    self.close_connection = True
                    self._send_json({"error": "Sohbet dosyası 32 MB sınırını aşıyor."}, 413)
                    return True
        raw_body = self._read_body() if method in ("POST", "PUT", "PATCH", "DELETE") else b""

        if p == "/__local_health":
            self._send_json({"ok": True, "service": "meirchat", "auth_enabled": bool(AUTH_PASSWORD)})
            return True

        if p == "/__local_login":
            if method == "POST":
                pw = ""
                ctype = (self.headers.get("Content-Type") or "").lower()
                if "application/json" in ctype:
                    pw = str((self._read_json(raw_body) or {}).get("password") or "").strip()
                else:
                    qs_body = urllib.parse.parse_qs(raw_body.decode("utf-8", errors="ignore"))
                    pw = str((qs_body.get("password") or [""])[0]).strip()
                if not AUTH_PASSWORD or hmac.compare_digest(pw, AUTH_PASSWORD):
                    tok = _make_auth_token()
                    sec_flag = "; Secure" if self._is_https() else ""
                    cookie_val = f"{AUTH_COOKIE_NAME}={tok}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000{sec_flag}"
                    self.send_response(302)
                    self.send_header("Set-Cookie", cookie_val)
                    self.send_header("Location", "/")
                    self.end_headers()
                    return True
                self._send_html(_render_login_html("Şifre hatalı. Lütfen tekrar deneyin."), 401)
                return True
            if self._is_authenticated():
                self.send_response(302)
                self.send_header("Location", "/")
                self.end_headers()
                return True
            self._send_html(_render_login_html(), 200)
            return True

        if p == "/__local_logout":
            self.send_response(302)
            self.send_header("Set-Cookie", f"{AUTH_COOKIE_NAME}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0")
            self.send_header("Location", "/__local_login" if AUTH_PASSWORD else "/")
            self.end_headers()
            return True

        if AUTH_PASSWORD and p not in AUTH_PUBLIC_PATHS and not self._is_authenticated():
            if p.startswith("/__local_") or method != "GET":
                self._send_json({"error": "Oturum gerekli. Lutfen giris yapin."}, 401)
                return True
            self.send_response(302)
            self.send_header("Location", "/__local_login")
            self.end_headers()
            return True

        if p in ("/studio", "/studio/"):
            self._send_json({"error": "Meirchat Studyo sayfasi kaldirildi."}, 404)
            return True

        if p == "/__local_noop.js":
            js_b = b"/* meirchat noop */\n"
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(js_b)))
            self.end_headers()
            self.wfile.write(js_b)
            return True

        if p.startswith("/cdn-cgi/rum") or p.startswith("/__local_noop"):
            self.send_response(204)
            self.end_headers()
            return True

        # Embedded One AI API Key Management
        if p.startswith("/__local_oneai"):
            oap = p[len("/__local_oneai"):] or "/"
            if oap == "/status":
                self._send_json(ONEAI_BRIDGE.get_status(force_refresh=False))
                return True
            if oap == "/models/refresh":
                self._send_json(ONEAI_BRIDGE.get_status(force_refresh=True))
                return True
            if oap == "/settings":
                if method in ("POST", "PUT", "PATCH"):
                    body = self._read_json(raw_body)
                    saved = ONEAI_BRIDGE.update_settings(body)
                    act_res = None
                    if body.get("activate_provider"):
                        act_res = LMS_BRIDGE.activate_provider("oneai")
                    self._send_json({
                        "ok": True,
                        "settings": saved,
                        "activation": act_res,
                        "status": ONEAI_BRIDGE.get_status(force_refresh=True),
                    })
                    return True
                self._send_json(ONEAI_BRIDGE.get_settings())
                return True
            if oap == "/test" and method == "POST":
                self._send_json(ONEAI_BRIDGE.test_connection())
                return True
            self._send_json({"error": "Unknown One AI endpoint"}, 404)
            return True

        # Embedded NVIDIA NIM API Management
        if p.startswith("/__local_nvidia"):
            nvp = p[len("/__local_nvidia"):] or "/"
            if nvp == "/status":
                self._send_json(NVIDIA_BRIDGE.get_status(force_refresh=False))
                return True
            if nvp == "/models/refresh":
                self._send_json(NVIDIA_BRIDGE.get_status(force_refresh=True))
                return True
            if nvp == "/settings":
                if method in ("POST", "PUT", "PATCH"):
                    body = self._read_json(raw_body)
                    saved = NVIDIA_BRIDGE.update_settings(body)
                    act_res = None
                    if body.get("activate_provider"):
                        act_res = LMS_BRIDGE.activate_provider("nvidia")
                    self._send_json({
                        "ok": True,
                        "settings": saved,
                        "activation": act_res,
                        "status": NVIDIA_BRIDGE.get_status(force_refresh=True),
                    })
                    return True
                self._send_json(NVIDIA_BRIDGE.get_settings())
                return True
            if nvp == "/test" and method == "POST":
                self._send_json(NVIDIA_BRIDGE.test_connection())
                return True
            self._send_json({"error": "Unknown NVIDIA endpoint"}, 404)
            return True

        # Embedded OpenRouter API Management
        if p.startswith("/__local_openrouter"):
            orp = p[len("/__local_openrouter"):] or "/"
            if orp == "/status":
                self._send_json(OPENROUTER_BRIDGE.get_status(force_refresh=False))
                return True
            if orp == "/models/refresh":
                self._send_json(OPENROUTER_BRIDGE.get_status(force_refresh=True))
                return True
            if orp == "/settings":
                if method in ("POST", "PUT", "PATCH"):
                    body = self._read_json(raw_body)
                    saved = OPENROUTER_BRIDGE.update_settings(body)
                    act_res = None
                    if body.get("activate_provider"):
                        act_res = LMS_BRIDGE.activate_provider("openrouter")
                    self._send_json({
                        "ok": True,
                        "settings": saved,
                        "activation": act_res,
                        "status": OPENROUTER_BRIDGE.get_status(force_refresh=True),
                    })
                    return True
                self._send_json(OPENROUTER_BRIDGE.get_settings())
                return True
            if orp == "/test" and method == "POST":
                self._send_json(OPENROUTER_BRIDGE.test_connection())
                return True
            self._send_json({"error": "Unknown OpenRouter endpoint"}, 404)
            return True

        # Embedded Console Groq API Management
        if p.startswith("/__local_groq"):
            gp = p[len("/__local_groq"):] or "/"
            if gp == "/status":
                self._send_json(GROQ_BRIDGE.get_status(force_refresh=False))
                return True
            if gp == "/models/refresh":
                self._send_json(GROQ_BRIDGE.get_status(force_refresh=True))
                return True
            if gp == "/settings":
                if method in ("POST", "PUT", "PATCH"):
                    body = self._read_json(raw_body)
                    saved = GROQ_BRIDGE.update_settings(body)
                    act_res = None
                    if body.get("activate_provider"):
                        act_res = LMS_BRIDGE.activate_provider("groq")
                    self._send_json({
                        "ok": True,
                        "settings": saved,
                        "activation": act_res,
                        "status": GROQ_BRIDGE.get_status(force_refresh=True),
                    })
                    return True
                self._send_json(GROQ_BRIDGE.get_settings())
                return True
            if gp == "/test" and method == "POST":
                self._send_json(GROQ_BRIDGE.test_connection())
                return True
            self._send_json({"error": "Unknown Console Groq endpoint"}, 404)
            return True

        # Embedded AI Horde API Management
        if p.startswith("/__local_horde"):
            hp = p[len("/__local_horde"):] or "/"
            if hp == "/status":
                self._send_json(HORDE_BRIDGE.get_status(force_refresh=False))
                return True
            if hp == "/models/refresh":
                self._send_json(HORDE_BRIDGE.get_status(force_refresh=True))
                return True
            if hp == "/settings":
                if method in ("POST", "PUT", "PATCH"):
                    body = self._read_json(raw_body)
                    saved = HORDE_BRIDGE.update_settings(body)
                    act_res = None
                    if body.get("activate_provider"):
                        act_res = LMS_BRIDGE.activate_provider("aihorde")
                    self._send_json({
                        "ok": True,
                        "settings": saved,
                        "activation": act_res,
                        "status": HORDE_BRIDGE.get_status(force_refresh=True),
                    })
                    return True
                self._send_json(HORDE_BRIDGE.get_settings())
                return True
            if hp == "/test" and method == "POST":
                self._send_json(HORDE_BRIDGE.test_connection())
                return True
            self._send_json({"error": "Unknown AI Horde endpoint"}, 404)
            return True

        # Google Colab / Custom OpenAI-compatible Tunnel LLM Management
        if p.startswith("/__local_colab"):
            cp = p[len("/__local_colab"):] or "/"
            if cp == "/status":
                self._send_json(COLAB_BRIDGE.get_status(force_refresh=False))
                return True
            if cp == "/models/refresh":
                self._send_json(COLAB_BRIDGE.get_status(force_refresh=True))
                return True
            if cp == "/settings":
                if method in ("POST", "PUT", "PATCH"):
                    body = self._read_json(raw_body)
                    saved = COLAB_BRIDGE.update_settings(body)
                    act_res = None
                    if body.get("activate_provider"):
                        act_res = LMS_BRIDGE.activate_provider("colab")
                    self._send_json({
                        "ok": True,
                        "settings": saved,
                        "activation": act_res,
                        "status": COLAB_BRIDGE.get_status(force_refresh=(act_res is None and bool(saved.get("base_url")))),
                    })
                    return True
                self._send_json(COLAB_BRIDGE.get_settings())
                return True
            if cp == "/autosync" and method == "POST":
                body = self._read_json(raw_body)
                if AUTH_PASSWORD:
                    pw = str(
                        body.get("password")
                        or self.headers.get("X-Meirchat-Password")
                        or ""
                    ).strip()
                    if not pw or not hmac.compare_digest(pw, AUTH_PASSWORD):
                        self._send_json(
                            {"ok": False, "error": "Meirchat sifresi eksik veya hatali (MEIRCHAT_SIFRE / MEIRCHAT_PASSWORD)."},
                            401,
                        )
                        return True
                raw_url = str(body.get("base_url") or body.get("url") or "").strip()
                if not raw_url or not re.match(r"^https?://", raw_url, flags=re.I):
                    self._send_json({"ok": False, "error": "Gecerli bir https:// veya http:// tunel URL'si gerekli."}, 400)
                    return True
                patch = {"base_url": raw_url}
                if "api_key" in body and body.get("api_key") is not None:
                    patch["api_key"] = str(body.get("api_key") or "").strip()
                if body.get("max_context_length"):
                    patch["max_context_length"] = body.get("max_context_length")
                if body.get("selected_model"):
                    patch["selected_model"] = str(body.get("selected_model") or "").strip()
                saved = COLAB_BRIDGE.update_settings(patch)
                act_res = None
                if body.get("activate_provider", True):
                    act_res = LMS_BRIDGE.activate_provider("colab")
                st_cb = COLAB_BRIDGE.get_status(force_refresh=(act_res is None))
                self._send_json({
                    "ok": True,
                    "base_url": saved.get("base_url") or "",
                    "connected": bool(st_cb.get("connected")),
                    "selected_model": st_cb.get("selected_model") or "",
                    "activation": act_res,
                })
                return True
            if cp == "/test" and method == "POST":
                self._send_json(COLAB_BRIDGE.test_connection())
                return True
            if cp == "/notebook":
                nb_path = os.path.join(BASE_DIR, "Meirchat_Colab_LLM.ipynb")
                if os.path.isfile(nb_path):
                    with open(nb_path, "rb") as nf:
                        nb_bytes = nf.read()
                    self.send_response(200)
                    self.send_header("Content-Type", "application/x-ipynb+json; charset=utf-8")
                    self.send_header("Content-Disposition", 'attachment; filename="Meirchat_Colab_LLM.ipynb"')
                    self.send_header("Content-Length", str(len(nb_bytes)))
                    self.end_headers()
                    self.wfile.write(nb_bytes)
                    return True
                self._send_json({"error": "Colab notebook dosyasi bulunamadi."}, 404)
                return True
            self._send_json({"error": "Unknown Colab LLM endpoint"}, 404)
            return True

        # Direct Local & Custom OpenAI-Compatible Bridge (LM Studio / Ollama / llama.cpp / Custom API)
        if p.startswith("/__local_custom_local"):
            clp = p[len("/__local_custom_local"):] or "/"
            if clp == "/status":
                self._send_json(CUSTOM_LOCAL_BRIDGE.get_status(force_refresh=False))
                return True
            if clp in ("/models", "/models/refresh"):
                self._send_json(CUSTOM_LOCAL_BRIDGE.get_status(force_refresh=True))
                return True
            if clp == "/test" and method == "POST":
                result = CUSTOM_LOCAL_BRIDGE.complete_messages(
                    messages=[{"role": "user", "content": "Bağlantı testi. Tek cümleyle Türkçe selam ver."}],
                    max_tokens=96, temperature=0.4, hide_thinking=True)
                self._send_json({**result, "reply": result.get("content", "")})
                return True
            if clp == "/settings":
                if method in ("POST", "PUT", "PATCH"):
                    body = self._read_json(raw_body)
                    saved = CUSTOM_LOCAL_BRIDGE.update_settings(body)
                    act_res = None
                    if body.get("activate_provider"):
                        act_res = LMS_BRIDGE.activate_provider("custom_local")
                    self._send_json({
                        "ok": True,
                        "settings": {k: v for k, v in saved.items() if k != "api_key"},
                        "activation": act_res,
                        "status": CUSTOM_LOCAL_BRIDGE.get_status(force_refresh=bool(saved.get("base_url"))),
                    })
                    return True
                st_c = CUSTOM_LOCAL_BRIDGE.get_settings()
                self._send_json({k: v for k, v in st_c.items() if k != "api_key"})
                return True
            self._send_json({"error": "Unknown local/custom API endpoint"}, 404)
            return True

        # Meirchat iPhone OS API (SMS, Rulebook-Synced Bank, Shop, Inventory & Dual-Tab Chrome)
        if p.startswith("/__local_phone"):
            ph_path = p[len("/__local_phone"):] or "/"
            qs_ph = urllib.parse.parse_qs(parsed.query)
            body_ph = self._read_json(raw_body) if method in ("POST", "PUT", "PATCH") else {}
            req_cid = str(body_ph.get("conv_id") or (qs_ph.get("conv_id") or [""])[0] or "").strip()
            req_char_id = str(body_ph.get("char_id") or (qs_ph.get("char_id") or [""])[0] or "").strip()
            req_active_mid = str(body_ph.get("active_msg_id") or (qs_ph.get("active_msg_id") or [""])[0] or "").strip()

            if ph_path == "/wallpaper" and method == "POST":
                try:
                    value = body_ph.get("value")
                    if value not in ("dusk", "tide", "leaf", "night"):
                        value = save_phone_photo(value)
                    if not value:
                        raise ValueError("Duvar kâğıdı seç.")
                    LOCAL_STORE["phone_wallpaper"] = value
                    save_local_store()
                    self._send_json({"ok": True, "value": value})
                except ValueError:
                    self._send_json({"ok": False, "error": "Duvar kâğıdı kaydedilemedi."}, 400)
                return True

            if method == "GET" and ph_path == "/air/airports":
                self._send_json({"airports": meirair.search((qs_ph.get("q") or [""])[0])})
                return True

            if ph_path == "/air/status" and method == "GET" and req_cid:
                # Most chats have no bookings. Avoid loading contacts and psychology during sync.
                saved_phone = (LOCAL_STORE.get("conversation_phone") or {}).get(req_cid) or {}
                if not saved_phone.get("flights"):
                    self._send_json({"conversation_id": req_cid, "flights": []})
                    return True

            def _resolve_phone_ctx():
                convs_map = LOCAL_STORE.get("conversations") or {}
                conv_list = sorted(
                    [c for c in convs_map.values() if isinstance(c, dict) and c.get("conversation_id")],
                    key=lambda x: int(x.get("updatedAt") or x.get("createdAt") or 0),
                    reverse=True,
                )
                target_c = None
                if req_cid:
                    target_c = get_conversation_by_id(req_cid)
                elif req_char_id:
                    lcid = (LOCAL_STORE.get("latest_conv_by_char") or {}).get(req_char_id)
                    if lcid:
                        target_c = get_conversation_by_id(lcid)
                    if not target_c:
                        target_c = next((c for c in conv_list if c.get("character_id") == req_char_id), None)
                if not target_c and conv_list and not (req_cid or req_char_id):
                    target_c = conv_list[0]
                cid_x = target_c.get("conversation_id") if isinstance(target_c, dict) else ""
                ch_x = enrich_character(find_char(target_c.get("character_id"))) if isinstance(target_c, dict) else None
                per_x = find_persona(target_c.get("user_persona_id")) if isinstance(target_c, dict) else None
                norm_rb_x, rb_hud_x, rb_set_x = resolve_active_rulebook(ch_x or {}, per_x, cid_x) if cid_x else (None, None, None)
                rb_snap_x, active_mid_x = _resolve_live_rulebook_snapshot(
                    target_c, norm_rb_x, rb_hud_x, rb_set_x, active_msg_id=req_active_mid
                )
                # Collect attached lorebooks
                lbs_x = []
                seen_lb = set()
                all_lbs_s = LOCAL_STORE.get("lorebooks") or []
                sources = [ch_x, per_x] + list((ch_x or {}).get("sub_characters") or [])
                for src_lb in (lb for src in sources if isinstance(src, dict) for lb in src.get("lorebooks") or []):
                    if isinstance(src_lb, dict) and src_lb.get("id") and src_lb["id"] not in seen_lb:
                        seen_lb.add(src_lb["id"])
                        lbs_x.append(src_lb)
                if cid_x:
                    for clid in _resolve_attached_lorebook_ids(f"conversation:{cid_x}", target_c or {}):
                        cl_obj = next((l for l in all_lbs_s if l.get("id") == clid or l.get("lorebook_id") == clid), None)
                        if cl_obj and cl_obj.get("id") not in seen_lb:
                            seen_lb.add(cl_obj["id"])
                            lbs_x.append(normalize_lorebook(cl_obj))
                world_x = _phone_world(target_c, norm_rb_x, rb_snap_x, req_active_mid)
                raw_psych_x = (LOCAL_STORE.get("conversation_psych") or {}).get(cid_x) or {"characters": {}}
                live_ctx_x = phone_os.extract_rulebook_live_context(norm_rb_x, rb_snap_x, world_x)
                story_time_x = live_ctx_x["story_time"]
                money_entries = phone_os.find_all_money_meters(norm_rb_x) if norm_rb_x else []
                primary_mdef = money_entries[0]["meter"] if money_entries else None
                cur_sym = phone_os.detect_currency_from_meter(primary_mdef, norm_rb_x) if norm_rb_x else "₺"
                ph_x = phone_os.get_or_init_phone(LOCAL_STORE, cid_x, currency=cur_sym) if cid_x else None
                psych_x = raw_psych_x
                if cid_x:
                    mems_x = (LOCAL_STORE.get("conversation_memories") or {}).get(cid_x) or []
                    psych_x, _, psych_x_changed = CharacterPsychEngine.discover_and_sync_characters(
                        psych_state=raw_psych_x,
                        conv=target_c,
                        ch=ch_x,
                        lorebooks=lbs_x,
                        persona=per_x,
                        phone=ph_x,
                        memories=mems_x,
                    )
                    if psych_x_changed:
                        LOCAL_STORE.setdefault("conversation_psych", {})[cid_x] = psych_x
                        save_local_store()
                return target_c, cid_x, ch_x, per_x, norm_rb_x, rb_snap_x, active_mid_x, lbs_x, world_x, psych_x, live_ctx_x, story_time_x, ph_x

            target_c, cid_x, ch_x, per_x, norm_rb_x, rb_snap_x, active_mid_x, lbs_x, world_x, psych_x, live_ctx_x, story_time_x, ph_x = _resolve_phone_ctx()

            if ph_path == "/chrome/read" and method == "POST":
                self._send_json(phone_os.chrome_real_web_read(body_ph.get("url") or ""))
                return True

            if ph_path == "/hotsecret/catalog" and method == "GET":
                cur_hs = (
                    phone_os.resolve_bank_state(ph_x, norm_rb_x, rb_snap_x)["currency"]
                    if ph_x is not None
                    else "₺"
                )
                try:
                    pg_hs = int((qs_ph.get("page") or ["1"])[0] or "1")
                except ValueError:
                    pg_hs = 1
                try:
                    ps_hs = int((qs_ph.get("page_size") or ["24"])[0] or "24")
                except ValueError:
                    ps_hs = 24
                self._send_json(
                    hotsecret.query_catalog(
                        currency=cur_hs,
                        category=(qs_ph.get("category") or [""])[0],
                        gender=(qs_ph.get("gender") or [""])[0],
                        sub=(qs_ph.get("sub") or [""])[0],
                        q=(qs_ph.get("q") or [""])[0],
                        sort=(qs_ph.get("sort") or ["featured"])[0],
                        page=pg_hs,
                        page_size=ps_hs,
                    )
                )
                return True

            if not cid_x or not isinstance(target_c, dict) or ph_x is None:
                if ph_path == "/state":
                    self._send_json({"ok": True, "wallpaper": LOCAL_STORE.get("phone_wallpaper"), "conversation_id": "", "contacts": [], "threads": {}, "calls": {"active": None, "history": []}, "service_lines": [{k: v for k, v in s.items() if k in ("id", "name", "number", "role", "emoji", "is_emergency")} for s in phone_os.SERVICE_LINES], "bank": {"balance": 5000.0, "currency": "₺", "accounts": [], "transactions": []}, "shop": {"catalog": phone_os.scaled_catalog("₺"), "cart": [], "inventory": []}, "hotsecret": hotsecret.state(None, "₺"), "velvet": nightlife_apps.velvet_state(None, "₺"), "afterdark": nightlife_apps.afterdark_state(None, "₺"), "vault": nightlife_apps.vault_summary(None), "chrome": {"story_history": [], "web_history": []}, "unread_total": 0})
                    return True
                self._send_json({"ok": False, "error": "Aktif bir sohbet bulunamadı."}, 400)
                return True

            if method == "POST" and req_active_mid and not _has_bot(target_c, req_active_mid):
                self._send_json({"ok": False, "error": "Mesaj değişti. Telefonu yenileyin."}, 409)
                return True

            if ph_path == "/onlyfans/action" and method == "POST":
                if not req_cid or req_cid != cid_x:
                    self._send_json({"ok": False, "error": "Önce bir sohbet seç."}, 400)
                    return True
                try:
                    reply = ""
                    if body_ph.get("action") == "reply":
                        with STORE_LOCK:
                            account = ph_x.get("onlyfans") or onlyfans.empty()
                            if body_ph.get("rev") != account["rev"]:
                                raise ValueError("Mesajlar değişti. Yenileyip tekrar dene.")
                            prompt = onlyfans.reply_prompt(account, body_ph)
                        # Do not hold the store lock during inference.
                        reply = onlyfans.generate_reply(LMS_BRIDGE, prompt)
                    with STORE_LOCK:
                        ctx = _resolve_phone_ctx()
                        conv_now, cid_now, _, _, norm, snap, mid, _, world, _, _, _, phone = ctx
                        if cid_now != req_cid or (req_active_mid and not _has_bot(conv_now, req_active_mid)):
                            raise ValueError("Sohbet değişti. Telefonu yenile.")
                        result = onlyfans.apply(LOCAL_STORE, conv_now, phone, norm, snap, world,
                                                req_active_mid or mid, body_ph, reply)
                        save_local_store()
                except ValueError as err:
                    self._send_json({"ok": False, "error": str(err)}, 400)
                    return True
                self._send_json(result)
                return True

            if ph_path == "/dating/choose" and method == "POST":
                user = str((per_x or {}).get("name") or "Deniz").strip()
                contacts = phone_os.discover_contacts(ph_x, ch_x, lbs_x, psych_x, user_name=user, conv=target_c)
                stamp = f"{live_ctx_x['story_date']} {story_time_x}".strip()
                try:
                    if not req_cid:
                        raise ValueError("Önce bir sohbet seç.")
                    outcome = dating.choose(LOCAL_STORE, cid_x, ph_x, user, contacts,
                                            str(body_ph.get("id")), body_ph.get("action"), stamp)
                except ValueError as err:
                    self._send_json({"ok": False, "error": str(err)}, 400)
                    return True
                save_local_store()
                result = {"ok": True, "outcome": outcome}
                if outcome == "undo":
                    result["profile"] = dating.PROFILES[str(body_ph["id"])]
                self._send_json(result)
                return True

            if ph_path == "/dating/remember" and method == "POST":
                user = str((per_x or {}).get("name") or "Deniz").strip()
                try:
                    if not req_cid or req_cid != cid_x:
                        raise ValueError("Önce bir sohbet seç.")
                    dating.remember(LOCAL_STORE, cid_x, ph_x, user, str(body_ph.get("id")))
                except ValueError as err:
                    self._send_json({"ok": False, "error": str(err)}, 400)
                    return True
                save_local_store()
                self._send_json({"ok": True})
                return True

            if ph_path == "/dating/profile" and method == "POST":
                stamp = f"{live_ctx_x['story_date']} {story_time_x}".strip()
                try:
                    if not req_cid or req_cid != cid_x:
                        raise ValueError("Önce bir sohbet seç.")
                    payload = body_ph.get("profile") if isinstance(body_ph.get("profile"), dict) else body_ph
                    with STORE_LOCK:
                        saved = dating.save_profile(ph_x, payload, stamp)
                        save_local_store()
                except ValueError as err:
                    self._send_json({"ok": False, "error": str(err)}, 400)
                    return True
                self._send_json({"ok": True, "profile": saved})
                return True

            if ph_path == "/air/status" and method == "GET":
                self._send_json({"conversation_id": cid_x, "flights": meirair.state(ph_x, live_ctx_x)})
                return True

            if ph_path in ("/air/quote", "/air/book", "/air/seen") and method == "POST":
                try:
                    if not req_cid or req_cid != cid_x:
                        raise ValueError("Önce bir sohbet seç.")
                    result = meirair.action(ph_path, LOCAL_STORE, target_c, ph_x, norm_rb_x, rb_snap_x,
                                            live_ctx_x, req_active_mid or active_mid_x,
                                            str((per_x or {}).get("name") or "Deniz").strip(), body_ph)
                    if ph_path != "/air/quote":
                        save_local_store()
                    self._send_json(result)
                except ValueError as err:
                    self._send_json({"ok": False, "error": str(err)}, 400)
                return True

            if ph_path.startswith("/uber/") and method == "POST":
                user_u = str((per_x or {}).get("name") or "Deniz").strip()
                try:
                    if not req_cid or req_cid != cid_x:
                        raise ValueError("Önce bir sohbet seç.")
                    if ph_path == "/uber/ride/estimate":
                        cur_u = phone_os.resolve_bank_state(ph_x, norm_rb_x, rb_snap_x)["currency"]
                        est = uber.estimate_rides(
                            body_ph.get("pickup") or live_ctx_x["story_location"] or "Ev",
                            body_ph.get("destination") or "",
                            cur_u,
                        )
                        self._send_json({"ok": True, "estimate": est})
                        return True
                    with STORE_LOCK:
                        if ph_path == "/uber/eats/order":
                            res_u = uber.place_eats_order(LOCAL_STORE, target_c, ph_x, norm_rb_x, rb_snap_x,
                                                          world_x, req_active_mid or active_mid_x, user_u, body_ph)
                        elif ph_path == "/uber/eats/deliver":
                            res_u = uber.mark_eats_delivered(ph_x, body_ph.get("order_id") or "")
                        elif ph_path == "/uber/ride/request":
                            res_u = uber.request_ride(LOCAL_STORE, target_c, ph_x, norm_rb_x, rb_snap_x,
                                                      world_x, req_active_mid or active_mid_x, user_u, body_ph)
                        elif ph_path == "/uber/ride/complete":
                            res_u = uber.complete_ride(LOCAL_STORE, target_c, ph_x, norm_rb_x, rb_snap_x,
                                                       world_x, req_active_mid or active_mid_x, user_u)
                        elif ph_path == "/uber/ride/cancel":
                            res_u = uber.cancel_ride(LOCAL_STORE, target_c, ph_x, norm_rb_x, rb_snap_x,
                                                     world_x, req_active_mid or active_mid_x)
                        else:
                            raise ValueError("Geçersiz Uber işlemi.")
                        save_local_store()
                except ValueError as err:
                    self._send_json({"ok": False, "error": str(err)}, 400)
                    return True
                self._send_json(res_u)
                return True

            if ph_path.startswith("/hotsecret/") and method == "POST":
                user_hs = str((per_x or {}).get("name") or "Deniz").strip()
                try:
                    if not req_cid or req_cid != cid_x:
                        raise ValueError("Önce bir sohbet seç.")
                    with STORE_LOCK:
                        if ph_path == "/hotsecret/order":
                            res_hs = hotsecret.place_order(
                                LOCAL_STORE, target_c, ph_x, norm_rb_x, rb_snap_x,
                                world_x, req_active_mid or active_mid_x, user_hs, body_ph,
                            )
                        elif ph_path == "/hotsecret/deliver":
                            res_hs = hotsecret.mark_delivered(ph_x, body_ph.get("order_id") or "")
                        elif ph_path == "/hotsecret/equip":
                            res_hs = hotsecret.equip_item(
                                LOCAL_STORE, target_c, ph_x, norm_rb_x, rb_snap_x,
                                req_active_mid or active_mid_x, body_ph.get("inv_id") or "",
                            )
                        else:
                            raise ValueError("Geçersiz HotSecret işlemi.")
                        save_local_store()
                except ValueError as err:
                    self._send_json({"ok": False, "error": str(err)}, 400)
                    return True
                self._send_json(res_hs)
                return True

            if ph_path.startswith(("/velvet/", "/afterdark/", "/vault/")) and method == "POST":
                try:
                    if not req_cid or req_cid != cid_x:
                        raise ValueError("Önce bir sohbet seç.")
                    user_nl = str((per_x or {}).get("name") or "Deniz").strip()
                    with STORE_LOCK:
                        if ph_path == "/velvet/book":
                            res_nl = nightlife_apps.velvet_book(
                                LOCAL_STORE, target_c, ph_x, norm_rb_x, rb_snap_x,
                                live_ctx_x, req_active_mid or active_mid_x, user_nl, body_ph,
                            )
                        elif ph_path == "/velvet/status":
                            res_nl = nightlife_apps.velvet_status(
                                LOCAL_STORE, target_c, ph_x, norm_rb_x, rb_snap_x,
                                req_active_mid or active_mid_x, user_nl, body_ph,
                            )
                        elif ph_path == "/afterdark/book":
                            res_nl = nightlife_apps.afterdark_book(
                                LOCAL_STORE, target_c, ph_x, norm_rb_x, rb_snap_x,
                                live_ctx_x, req_active_mid or active_mid_x, user_nl, body_ph,
                            )
                        elif ph_path == "/afterdark/cancel":
                            res_nl = nightlife_apps.afterdark_cancel(ph_x, str(body_ph.get("reservation_id") or ""))
                        elif ph_path == "/vault/pin":
                            res_nl = nightlife_apps.vault_set_pin(ph_x, body_ph.get("pin") or "", body_ph.get("old_pin") or "")
                        elif ph_path == "/vault/reset":
                            res_nl = nightlife_apps.vault_reset_pin(ph_x)
                        elif ph_path == "/vault/unlock":
                            res_nl = nightlife_apps.vault_unlock(ph_x, body_ph.get("pin") or "")
                        elif ph_path == "/vault/add":
                            res_nl = nightlife_apps.vault_add(LOCAL_STORE, target_c, ph_x, user_nl, body_ph)
                        elif ph_path == "/vault/delete":
                            res_nl = nightlife_apps.vault_delete(ph_x, body_ph.get("pin") or "", str(body_ph.get("id") or ""))
                        else:
                            raise ValueError("Geçersiz işlem.")
                        save_local_store()
                except ValueError as err:
                    self._send_json({"ok": False, "error": str(err)}, 400)
                    return True
                self._send_json(res_nl)
                return True

            if method == "POST" and ph_path in ("/bank/close", "/bank/issue", "/bank/cancel", "/bank/pay"):
                try:
                    if not req_cid or req_cid != cid_x:
                        raise ValueError("Önce bir sohbet seç.")
                    state = phone_os.resolve_bank_state(ph_x, norm_rb_x, rb_snap_x)
                    target = req_active_mid or active_mid_x
                    if ph_path == "/bank/pay":
                        if not phone_credit.collect(LOCAL_STORE, target_c, ph_x, norm_rb_x, rb_snap_x,
                                                    live_ctx_x["story_date"], target, manual=True):
                            raise ValueError("Bakiyeyi, hesap para birimini ve kart borcunu kontrol et.")
                    else:
                        phone_credit.manage(ph_x, state, ph_path.split("/")[-1], body_ph)
                    save_local_store()
                    self._send_json({"ok": True, "target_message_id": target,
                                     "rulebook_snapshot": rb_snap_x if ph_path == "/bank/pay" else None})
                except ValueError as err:
                    self._send_json({"ok": False, "error": str(err)}, 400)
                return True

            if method == "POST" and ph_path in ("/bank/open", "/shop/product"):
                state = phone_os.resolve_bank_state(ph_x, norm_rb_x, rb_snap_x)
                try:
                    if ph_path == "/bank/open":
                        phone_os.open_account(ph_x, state, body_ph.get("label"), str(body_ph.get("kind")))
                    else:
                        phone_os.add_product(ph_x, body_ph, state["currency"])
                except ValueError as err:
                    self._send_json({"ok": False, "error": str(err)}, 400)
                    return True
                save_local_store()
                self._send_json({"ok": True})
                return True

            if ph_path == "/state":
                user_nm = str((per_x or {}).get("name") or "Deniz").strip()
                bank_st = phone_os.resolve_bank_state(ph_x, norm_rb_x, rb_snap_x)
                bank_st["market_open"] = phone_os.market_open(world_x)
                bank_st["account_types"] = phone_os.ACCOUNT_TYPES
                contacts_st = phone_os.discover_contacts(ph_x, ch_x, lbs_x, psych_x, user_name=user_nm, conv=target_c)
                filters = {k: qs_ph["dating_" + k][0] for k in ("country", "gender", "min", "max")
                           if "dating_" + k in qs_ph}
                try:
                    memories = (LOCAL_STORE.get("conversation_memories") or {}).get(cid_x) or []
                    dating_state = dating.state(ph_x, user_nm, contacts_st, cid_x, filters, memories)
                except ValueError as err:
                    self._send_json({"ok": False, "error": str(err)}, 400)
                    return True
                unread_tot = sum(c.get("unread", 0) for c in contacts_st)
                calls_st = ph_x.get("calls") or {"active": None, "history": []}
                agenda_ov = phone_os.agenda_overview(ph_x, live_ctx_x["story_date"], live_ctx_x["story_time"])
                self._send_json({
                    "ok": True,
                    "conversation_id": cid_x,
                    "active_message_id": active_mid_x,
                    "character_name": (ch_x or {}).get("name") or "",
                    "user_name": user_nm,
                    "story_time": live_ctx_x["story_time"],
                    "story_date": live_ctx_x["story_date"],
                    "story_weekday": live_ctx_x["story_weekday"],
                    "story_day": live_ctx_x["story_day"],
                    "story_location": live_ctx_x["story_location"],
                    "location_options": [
                        {"id": it["id"], "label": it.get("label") or it.get("name") or it["id"]}
                        for it in ((phone_os.location_meter(norm_rb_x) or {}).get("items") or [])
                        if isinstance(it, dict) and it.get("id")
                    ],
                    "story_outfit": live_ctx_x["story_outfit"],
                    "story_weather": live_ctx_x["weather"],
                    "wallpaper": LOCAL_STORE.get("phone_wallpaper"),
                    "photos": ph_x.get("photos", {}),
                    "contacts": contacts_st,
                    "dating": dating_state,
                    "onlyfans": onlyfans.state(ph_x, bank_st["currency"]),
                    "uber": uber.state(ph_x, bank_st["currency"], live_ctx_x["story_location"]),
                    "flights": meirair.state(ph_x, live_ctx_x),
                    "hotsecret": hotsecret.state(ph_x, bank_st["currency"]),
                    "velvet": nightlife_apps.velvet_state(ph_x, bank_st["currency"]),
                    "afterdark": nightlife_apps.afterdark_state(ph_x, bank_st["currency"]),
                    "vault": nightlife_apps.vault_summary(ph_x),
                    "agenda": agenda_ov["items"],
                    "agenda_due_count": agenda_ov["due_count"],
                    "threads": ph_x.get("threads") or {},
                    "unread_total": unread_tot,
                    "calls": {
                        "active": calls_st.get("active"),
                        "history": (calls_st.get("history") or [])[-25:],
                    },
                    "service_lines": [
                        {k: v for k, v in s.items() if k in ("id", "name", "number", "role", "emoji", "is_emergency")}
                        for s in phone_os.SERVICE_LINES
                    ],
                    "bank": bank_st,
                    "shop": {
                        "catalog": phone_os.catalog_for(ph_x, bank_st["currency"]),
                        "listings": phone_os.listings(bank_st["currency"]),
                        "cart": ph_x["shop"].get("cart") or [],
                        "inventory": ph_x["shop"].get("inventory") or [],
                    },
                    "chrome": {
                        "story_history": (ph_x["chrome"].get("story_history") or [])[-12:],
                        "web_history": (ph_x["chrome"].get("web_history") or [])[-12:],
                    },
                })
                return True

            if ph_path in ("/call/start", "/call/speak", "/sms/send"):
                if not LMS_BRIDGE.get_settings().get("enable_lorebook", True):
                    lbs_x = []
                elif target_c.get("studio"):
                    linked = target_c["studio"]["live"]["lbs"]
                    lbs_x = [normalize_lorebook(lb) for lb in LOCAL_STORE["lorebooks"] if lb.get("id") in linked]
                target_c = dict(target_c, messages=build_linear_history(
                    target_c.get("messages", []), chosen_alt_id=req_active_mid))

            if ph_path == "/call/start" and method == "POST":
                res_cs = phone_os.start_phone_call(
                    store=LOCAL_STORE,
                    conv=target_c,
                    phone=ph_x,
                    target_name=body_ph.get("contact") or "",
                    target_number=body_ph.get("number") or "",
                    ch=ch_x or {},
                    persona=per_x or {},
                    attached_lbs=lbs_x,
                    psych_state=psych_x,
                    world_state=world_x,
                    story_time=story_time_x,
                    lms_bridge=LMS_BRIDGE,
                )
                if res_cs.get("ok"):
                    save_local_store()
                    self._send_json(res_cs)
                else:
                    self._send_json(res_cs, 400)
                return True

            if ph_path == "/call/speak" and method == "POST":
                res_ct = phone_os.send_phone_call_turn(
                    attached_lbs=lbs_x,
                    store=LOCAL_STORE,
                    conv=target_c,
                    phone=ph_x,
                    text=body_ph.get("text") or "",
                    ch=ch_x or {},
                    persona=per_x or {},
                    psych_state=psych_x,
                    world_state=world_x,
                    story_time=story_time_x,
                    lms_bridge=LMS_BRIDGE,
                )
                if res_ct.get("ok"):
                    save_local_store()
                    self._send_json(res_ct)
                else:
                    self._send_json(res_ct, 400)
                return True

            if ph_path == "/call/end" and method == "POST":
                res_ce = phone_os.end_phone_call(
                    store=LOCAL_STORE,
                    conv=target_c,
                    phone=ph_x,
                    persona=per_x or {},
                    story_time=story_time_x,
                )
                if res_ce.get("ok"):
                    save_local_store()
                    self._send_json(res_ce)
                else:
                    self._send_json(res_ce, 400)
                return True

            if ph_path in ("/contacts/edit", "/photos/save") and method == "POST":
                try:
                    if not req_cid or req_cid != cid_x:
                        raise ValueError("Önce bir sohbet aç.")
                    if ph_path == "/contacts/edit":
                        name = str(body_ph.get("name") or "")
                        available = phone_os.discover_contacts(ph_x, ch_x, lbs_x, psych_x,
                                                               (per_x or {}).get("name", ""), target_c)
                        if not any(c["name"] == name for c in available):
                            raise ValueError("Kişi bulunamadı.")
                        changes = ph_x.setdefault("contact_updates", {})
                        if body_ph.get("remove") is True:
                            changes[name] = {"hidden": True}
                            ph_x["contacts"] = [c for c in ph_x["contacts"]
                                                if phone_os._tr_lower(c.get("name")) != phone_os._tr_lower(name)]
                        else:
                            changes[name] = {"photo": save_phone_photo(body_ph.get("value"))}
                    else:
                        key = body_ph.get("key")
                        if key not in ("dating", "onlyfans"):
                            raise ValueError("Profil bulunamadı.")
                        ph_x.setdefault("photos", {})[key] = save_phone_photo(body_ph.get("value"))
                    save_local_store()
                    self._send_json({"ok": True, "photos": ph_x.get("photos", {})})
                except ValueError:
                    self._send_json({"ok": False, "error": "Kişiyi ve fotoğrafı kontrol et."}, 400)
                return True

            if ph_path == "/contacts/add" and method == "POST":
                nm = str(body_ph.get("name") or "").strip()[:50]
                if not nm:
                    self._send_json({"ok": False, "error": "Kişi adı gerekli."}, 400)
                    return True
                role = str(body_ph.get("role") or "Kişi").strip()[:50]
                emoji = str(body_ph.get("emoji") or "👤").strip()[:4]
                bio = str(body_ph.get("bio") or "").strip()[:400]
                updates = ph_x.get("contact_updates") or {}
                saved_name = CharacterPsychEngine.resolve_canonical_name(nm, updates.keys())
                if updates.get(saved_name, {}).get("hidden"):
                    updates.pop(saved_name)
                existing_cs = ph_x.setdefault("contacts", [])
                if not any(phone_os._tr_lower(x.get("name", "")) == phone_os._tr_lower(nm) for x in existing_cs if isinstance(x, dict)):
                    existing_cs.append({"name": nm, "role": role, "emoji": emoji, "bio": bio, "custom": True})
                    # Immediately sync newly added contact into conversation psychology too!
                    if cid_x:
                        synced_p, _, _ = CharacterPsychEngine.discover_and_sync_characters(
                            psych_state=(LOCAL_STORE.get("conversation_psych") or {}).get(cid_x) or {"characters": {}},
                            conv=target_c,
                            ch=ch_x,
                            lorebooks=lbs_x,
                            persona=per_x,
                            phone=ph_x,
                            extra_npcs=[nm],
                            extra_profiles={nm: bio},
                        )
                        LOCAL_STORE.setdefault("conversation_psych", {})[cid_x] = synced_p
                    save_local_store()
                self._send_json({"ok": True, "name": nm})
                return True

            if ph_path == "/sms/read" and method == "POST":
                cnm = str(body_ph.get("contact") or "").strip()
                th = (ph_x.get("threads") or {}).get(cnm) or []
                changed = False
                # Only acknowledge messages actually displayed by the client.
                through = body_ph.get("through_id")
                if through:
                    end = next((i + 1 for i, m in enumerate(th) if m.get("id") == through), 0)
                    th = th[:end]
                for m_s in th:
                    if m_s.get("from") == "npc" and not m_s.get("read"):
                        m_s["read"] = True
                        changed = True
                if changed:
                    save_local_store()
                self._send_json({"ok": True})
                return True

            if ph_path == "/sms/send" and method == "POST":
                res_sms = phone_os.send_sms_message(
                    store=LOCAL_STORE,
                    conv=target_c,
                    phone=ph_x,
                    contact_name=body_ph.get("contact") or "",
                    text=body_ph.get("text") or "",
                    ch=ch_x or {},
                    persona=per_x or {},
                    attached_lbs=lbs_x,
                    psych_state=psych_x,
                    world_state=world_x,
                    story_time=story_time_x,
                    lms_bridge=LMS_BRIDGE,
                    active_msg_id=str(req_active_mid or active_mid_x or ""),
                )
                if res_sms.get("ok"):
                    save_local_store()
                    self._send_json(res_sms)
                else:
                    self._send_json(res_sms, 400)
                return True

            if ph_path == "/bank/transfer" and method == "POST":
                to_nm = str(body_ph.get("to") or "").strip()[:60]
                note = str(body_ph.get("note") or "").strip()[:90]
                src_mid = str(body_ph.get("meter_id") or "").strip()
                try:
                    amt = float(body_ph.get("amount") or 0)
                except (TypeError, ValueError):
                    amt = 0.0
                if not to_nm or amt <= 0:
                    self._send_json({"ok": False, "error": "Alıcı ve geçerli tutar girin."}, 400)
                    return True
                ok_m, tx_or_err, new_bank = phone_os.apply_money_change(
                    LOCAL_STORE, target_c, ph_x, norm_rb_x, rb_snap_x,
                    delta=-amt, title=f"Havale: {to_nm}" + (f" ({note})" if note else ""),
                    party=to_nm, kind="transfer", story_time=story_time_x, require_sufficient=True,
                    meter_id=src_mid, active_msg_id=req_active_mid or active_mid_x,
                )
                if not ok_m:
                    self._send_json({"ok": False, "error": tx_or_err, "bank": new_bank}, 400)
                    return True
                u_nm = str((per_x or {}).get("name") or "Deniz").strip()
                phone_os.append_story_memory(
                    LOCAL_STORE, cid_x,
                    f"{u_nm}, banka uygulamasından {to_nm} hesabına {amt:g} {new_bank['currency']} gönderdi" + (f" (Açıklama: {note})." if note else "."),
                    owners=[u_nm, to_nm], is_pinned=False, bank_tx_id=tx_or_err["id"],
                )
                save_local_store()
                self._send_json({
                    "ok": True,
                    "transaction": tx_or_err,
                    "bank": new_bank,
                    "rulebook_snapshot": copy.deepcopy(rb_snap_x) if new_bank.get("linked_rulebook") and isinstance(rb_snap_x, dict) else None,
                    "target_message_id": new_bank.get("synced_message_id") or active_mid_x,
                })
                return True

            if ph_path == "/bank/internal-transfer" and method == "POST":
                from_mid = str(body_ph.get("from_meter_id") or "").strip()
                to_mid = str(body_ph.get("to_meter_id") or "").strip()
                note = str(body_ph.get("note") or "").strip()[:90]
                try:
                    amt = float(body_ph.get("amount") or 0)
                except (TypeError, ValueError):
                    amt = 0.0
                ok_m, tx_or_err, new_bank = phone_os.apply_internal_transfer(
                    LOCAL_STORE, target_c, ph_x, norm_rb_x, rb_snap_x,
                    from_meter_id=from_mid, to_meter_id=to_mid, amount=amt,
                    note=note, story_time=story_time_x, active_msg_id=req_active_mid or active_mid_x,
                )
                if not ok_m:
                    self._send_json({"ok": False, "error": tx_or_err, "bank": new_bank}, 400)
                    return True
                u_nm = str((per_x or {}).get("name") or "Deniz").strip()
                phone_os.append_story_memory(
                    LOCAL_STORE, cid_x,
                    f"{u_nm}, banka uygulamasında {tx_or_err['title']} yaptı ({amt:g} {tx_or_err['currency']}).",
                    owners=[u_nm], is_pinned=False, bank_tx_id=tx_or_err["id"],
                )
                save_local_store()
                self._send_json({
                    "ok": True,
                    "transaction": tx_or_err,
                    "bank": new_bank,
                    "rulebook_snapshot": copy.deepcopy(rb_snap_x) if isinstance(rb_snap_x, dict) else None,
                    "target_message_id": new_bank.get("synced_message_id") or active_mid_x,
                })
                return True

            if ph_path == "/bank/deposit" and method == "POST":
                title_d = str(body_ph.get("title") or "Gelir / Nakit Yatırma").strip()[:80]
                dst_mid = str(body_ph.get("meter_id") or "").strip()
                try:
                    amt = float(body_ph.get("amount") or 0)
                except (TypeError, ValueError):
                    amt = 0.0
                if amt <= 0:
                    self._send_json({"ok": False, "error": "Geçerli bir tutar girin."}, 400)
                    return True
                ok_m, tx_or_err, new_bank = phone_os.apply_money_change(
                    LOCAL_STORE, target_c, ph_x, norm_rb_x, rb_snap_x,
                    delta=amt, title=title_d, party="Hesap", kind="credit", story_time=story_time_x, require_sufficient=False,
                    meter_id=dst_mid, active_msg_id=req_active_mid or active_mid_x,
                )
                if not ok_m:
                    self._send_json({"ok": False, "error": tx_or_err}, 400)
                    return True
                if phone_credit.collect(LOCAL_STORE, target_c, ph_x, norm_rb_x, rb_snap_x, live_ctx_x["story_date"],
                                        req_active_mid or active_mid_x):
                    new_bank = phone_os.resolve_bank_state(ph_x, norm_rb_x, rb_snap_x)
                save_local_store()
                self._send_json({
                    "ok": True,
                    "transaction": tx_or_err,
                    "bank": new_bank,
                    "rulebook_snapshot": copy.deepcopy(rb_snap_x) if new_bank.get("linked_rulebook") and isinstance(rb_snap_x, dict) else None,
                    "target_message_id": new_bank.get("synced_message_id") or active_mid_x,
                })
                return True

            if ph_path == "/rota" and method == "GET":
                try:
                    currency = phone_os.resolve_bank_state(ph_x, norm_rb_x, rb_snap_x)["currency"]
                    year = int((live_ctx_x["story_date"] or "2026")[:4])
                    result = rota.browse({k: v[0] for k, v in qs_ph.items()}, currency, year)
                    self._send_json({"ok": True, **result})
                except ValueError:
                    self._send_json({"ok": False, "error": "İlan veya konum bulunamadı."}, 400)
                return True

            if ph_path == "/shop/catalog" and method == "GET":
                shop_id = (qs_ph.get("store") or [""])[0]
                currency = phone_os.resolve_bank_state(ph_x, norm_rb_x, rb_snap_x)["currency"]
                self._send_json({"currency": currency, "items": [
                    phone_os.store_item(sku, currency) for sku, product in phone_os.PRODUCTS.items()
                    if product["store"] == shop_id]})
                return True

            if ph_path == "/shop/search" and method == "POST":
                bank_st = phone_os.resolve_bank_state(ph_x, norm_rb_x, rb_snap_x)
                items_found = phone_os.shop_search_or_generate(ph_x, body_ph.get("query") or "", bank_st["currency"], LMS_BRIDGE, body_ph)
                save_local_store()
                self._send_json({"ok": True, "items": items_found, "currency": bank_st["currency"]})
                return True

            # Catalogue purchases are priced from the story bank, never from a browser price.
            if method == "POST" and ph_path in ("/shop/cart", "/shop/checkout"):
                currency = phone_os.resolve_bank_state(ph_x, norm_rb_x, rb_snap_x)["currency"]
                item = body_ph.get("item")
                sku = str(item.get("id")) if isinstance(item, dict) else ""
                if sku.startswith("sku-"):
                    if sku not in phone_os.PRODUCTS:
                        self._send_json({"ok": False, "error": "Ürün bulunamadı."}, 400)
                        return True
                    body_ph["item"] = phone_os.store_item(sku, currency)

            if ph_path == "/shop/cart" and method == "POST":
                act = str(body_ph.get("action") or "add")
                cart = ph_x["shop"].setdefault("cart", [])
                if act == "clear":
                    cart.clear()
                elif act == "remove":
                    rid = str(body_ph.get("item_id") or "")
                    idx_r = next((i for i, x in enumerate(cart) if x.get("id") == rid), -1)
                    if idx_r >= 0:
                        cart.pop(idx_r)
                else:
                    item_obj = body_ph.get("item")
                    if isinstance(item_obj, dict) and item_obj.get("name"):
                        raw_p_val = item_obj.get("price")
                        if isinstance(raw_p_val, bool):
                            self._send_json({"ok": False, "error": "Geçerli bir fiyat girin."}, 400)
                            return True
                        try:
                            raw_price = float(0 if raw_p_val is None or raw_p_val == "" else raw_p_val)
                        except (TypeError, ValueError, OverflowError):
                            self._send_json({"ok": False, "error": "Geçerli bir fiyat girin."}, 400)
                            return True
                        if not math.isfinite(raw_price) or raw_price < 0 or raw_price > 1e12:
                            self._send_json({"ok": False, "error": "Geçerli bir fiyat girin."}, 400)
                            return True
                        cart.append({
                            "id": str(item_obj.get("id") or f"it-{uuid.uuid4().hex[:8]}"),
                            "name": str(item_obj["name"])[:110],
                            "currency": currency,
                            **phone_os.store_fields(item_obj),
                            "category": str(item_obj.get("category") or "Genel")[:24],
                            "price": raw_price,
                            "emoji": str(item_obj.get("emoji") or "🛍️")[:4],
                            "desc": str(item_obj.get("desc") or "")[:100],
                            "is_outfit": bool(item_obj.get("is_outfit")),
                        })
                save_local_store()
                self._send_json({"ok": True, "cart": cart})
                return True

            if ph_path == "/shop/checkout" and method == "POST":
                cart = ph_x["shop"].get("cart") or []
                direct_item = body_ph.get("item")
                if isinstance(direct_item, dict):
                    direct_item = {k: v for k, v in direct_item.items() if k != "listing_id"}
                listing = str(body_ph.get("listing_id") or "")
                if listing:
                    currency = phone_os.resolve_bank_state(ph_x, norm_rb_x, rb_snap_x)["currency"]
                    if listing.startswith(("home|", "car|")):
                        try:
                            year = int((live_ctx_x["story_date"] or "2026")[:4])
                            direct_item = rota.resolve(listing, body_ph.get("color"), currency, year)
                        except ValueError:
                            direct_item = None
                        if direct_item and (direct_item["price"] != body_ph.get("price") or
                                            currency != body_ph.get("currency")):
                            self._send_json({"ok": False, "error": "Fiyat değişti. İlanı yenile."}, 409)
                            return True
                    else:
                        direct_item = next((a for a in phone_os.listings(currency) if a["id"] == listing), None)
                    if not direct_item or any(a.get("listing_id") == direct_item["listing_id"] for a in ph_x["shop"]["inventory"]):
                        self._send_json({"ok": False, "error": "İlan artık satışta değil."}, 409)
                        return True
                buy_list = [direct_item] if (isinstance(direct_item, dict) and direct_item.get("name")) else list(cart)
                if not buy_list:
                    self._send_json({"ok": False, "error": "Sepet boş."}, 400)
                    return True
                if any(x.get("currency") and x["currency"] != currency for x in buy_list):
                    self._send_json({"ok": False, "error": "Sepet para birimi değişti. Ürünleri yeniden ekle."}, 400)
                    return True
                buy_list = [phone_os.store_item(x["id"], currency) if x.get("id") in phone_os.PRODUCTS
                            else x for x in buy_list]
                item_prices = []
                for x in buy_list:
                    xp_val = x.get("price")
                    if isinstance(xp_val, bool):
                        self._send_json({"ok": False, "error": "Geçerli bir fiyat girin."}, 400)
                        return True
                    try:
                        xp = float(0 if xp_val is None or xp_val == "" else xp_val)
                    except (TypeError, ValueError, OverflowError):
                        self._send_json({"ok": False, "error": "Geçerli bir fiyat girin."}, 400)
                        return True
                    if not math.isfinite(xp) or xp < 0 or xp > 1e12:
                        self._send_json({"ok": False, "error": "Geçerli bir fiyat girin."}, 400)
                        return True
                    item_prices.append(xp)
                total_cost = round(sum(item_prices), 2)
                names_joined = ", ".join(str(x.get("name") or "Ürün")[:40] for x in buy_list[:3])
                if len(buy_list) > 3:
                    names_joined += f" +{len(buy_list) - 3}"
                if listing and direct_item.get("country"):
                    names_joined = f"{direct_item['name']} ({direct_item['country']}, {direct_item['desc']})"
                pay_mid = str(body_ph.get("meter_id") or "").strip()
                if listing:
                    pay_mid = ""
                ok_m, tx_or_err, new_bank = phone_credit.purchase(
                    LOCAL_STORE, target_c, ph_x, norm_rb_x, rb_snap_x, body_ph, total_cost,
                    f"Alışveriş: {names_joined}",
                    party=phone_os.STORES.get(buy_list[0].get("store"), "MeirShop") if len(buy_list) == 1 else "Ortak sepet",
                    kind="shop", date=live_ctx_x["story_date"], story_time=story_time_x,
                    meter_id=pay_mid, mid=req_active_mid or active_mid_x, undoable=True,
                )
                if not ok_m:
                    self._send_json({"ok": False, "error": tx_or_err, "bank": new_bank}, 400)
                    return True
                inv = ph_x["shop"].setdefault("inventory", [])
                now_ms = int(time.time() * 1000)
                for it, it_price in zip(buy_list, item_prices):
                    inv.append({
                        "desc": str(it.get("desc") or "")[:100],
                        **({k: it[k] for k in ("country", "city", "age", "rooms", "area", "floor", "brand", "model",
                                                  "condition", "year", "km", "color", "image", "representative",
                                                  "local_price", "local_currency") if k in it} if listing else {}),
                        "listing_id": it.get("listing_id"),
                        "purchase_id": tx_or_err["id"],
                        "inv_id": f"inv-{uuid.uuid4().hex[:10]}",
                        "name": str(it.get("name") or "Ürün")[:110],
                        "sku": it.get("id"),
                        "category": str(it.get("category") or "Genel")[:24],
                        "price": it_price,
                        "currency": new_bank["currency"],
                        "emoji": str(it.get("emoji") or "🛍️")[:4],
                        "is_outfit": bool(it.get("is_outfit")),
                        "equipped": False,
                        "bought_at": now_ms,
                        "story_time": story_time_x,
                    })
                if not direct_item:
                    ph_x["shop"]["cart"] = []
                phone_os.sync_shop_items_to_rulebook_inventory(
                    LOCAL_STORE, target_c, norm_rb_x, rb_snap_x, buy_list, active_msg_id=req_active_mid or active_mid_x
                )
                u_nm = str((per_x or {}).get("name") or "Deniz").strip()
                phone_os.append_story_memory(
                    LOCAL_STORE, cid_x,
                    f"{u_nm}, {names_joined} satın aldı ({total_cost:g} {new_bank['currency']}).",
                    owners=[u_nm], is_pinned=False, bank_tx_id=tx_or_err["id"],
                )
                save_local_store()
                self._send_json({
                    "ok": True,
                    "transaction": tx_or_err,
                    "bank": new_bank,
                    "inventory": inv,
                    "cart": ph_x["shop"]["cart"],
                    "rulebook_snapshot": copy.deepcopy(rb_snap_x) if new_bank.get("linked_rulebook") and isinstance(rb_snap_x, dict) else None,
                    "target_message_id": new_bank.get("synced_message_id") or active_mid_x,
                })
                return True

            if ph_path == "/shop/equip" and method == "POST":
                inv_id = str(body_ph.get("inv_id") or "")
                inv = ph_x["shop"].get("inventory") or []
                target_it = next((x for x in inv if x.get("inv_id") == inv_id), None)
                if not target_it:
                    self._send_json({"ok": False, "error": "Ürün envanterde bulunamadı."}, 404)
                    return True
                for x in inv:
                    if x.get("is_outfit"):
                        x["equipped"] = (x.get("inv_id") == inv_id)
                synced_rb = phone_os.apply_outfit_to_rulebook(
                    LOCAL_STORE, target_c, norm_rb_x, rb_snap_x, target_it["name"], active_msg_id=req_active_mid or active_mid_x
                )
                save_local_store()
                self._send_json({
                    "ok": True,
                    "item": target_it,
                    "rulebook_synced": synced_rb,
                    "inventory": inv,
                    "rulebook_snapshot": copy.deepcopy(rb_snap_x) if synced_rb and isinstance(rb_snap_x, dict) else None,
                    "target_message_id": active_mid_x,
                })
                return True

            if ph_path == "/chrome/story" and method == "POST":
                res_cs = phone_os.chrome_story_search(
                    ph_x, body_ph.get("query") or "", ch_x or {}, world_x, story_time_x, lbs_x, LMS_BRIDGE
                )
                if res_cs.get("ok"):
                    save_local_store()
                    self._send_json(res_cs)
                else:
                    self._send_json(res_cs, 400)
                return True

            if ph_path == "/chrome/story/open" and method == "POST":
                res_page = phone_os.chrome_story_open_page(
                    body_ph.get("query") or "",
                    body_ph.get("title") or "",
                    body_ph.get("url") or "",
                    body_ph.get("snippet") or "",
                    ch_x or {}, world_x, story_time_x, LMS_BRIDGE,
                )
                self._send_json(res_page)
                return True

            if ph_path == "/chrome/web" and method == "POST":
                res_cw = phone_os.chrome_real_web_search(ph_x, body_ph.get("query") or "")
                if res_cw.get("ok"):
                    save_local_store()
                    self._send_json(res_cw)
                else:
                    self._send_json(res_cw, 400)
                return True

            if ph_path == "/agenda/add" and method == "POST":
                try:
                    ag_item = phone_os.add_agenda_item(
                        ph_x,
                        body_ph.get("title") or "",
                        body_ph.get("date") or live_ctx_x["story_date"],
                        body_ph.get("time") or "",
                        body_ph.get("people") or "",
                        body_ph.get("note") or "",
                    )
                except ValueError as err:
                    self._send_json({"ok": False, "error": str(err)}, 400)
                    return True
                save_local_store()
                ov = phone_os.agenda_overview(ph_x, live_ctx_x["story_date"], live_ctx_x["story_time"])
                self._send_json({"ok": True, "item": ag_item, "agenda": ov["items"], "agenda_due_count": ov["due_count"]})
                return True

            if ph_path == "/agenda/toggle" and method == "POST":
                try:
                    ag_item = phone_os.toggle_agenda_item(ph_x, str(body_ph.get("id") or ""))
                except ValueError as err:
                    self._send_json({"ok": False, "error": str(err)}, 404)
                    return True
                save_local_store()
                ov = phone_os.agenda_overview(ph_x, live_ctx_x["story_date"], live_ctx_x["story_time"])
                self._send_json({"ok": True, "item": ag_item, "agenda": ov["items"], "agenda_due_count": ov["due_count"]})
                return True

            if ph_path == "/agenda/delete" and method == "POST":
                removed = phone_os.delete_agenda_item(ph_x, str(body_ph.get("id") or ""))
                if not removed:
                    self._send_json({"ok": False, "error": "Ajanda kaydı bulunamadı."}, 404)
                    return True
                save_local_store()
                ov = phone_os.agenda_overview(ph_x, live_ctx_x["story_date"], live_ctx_x["story_time"])
                self._send_json({"ok": True, "agenda": ov["items"], "agenda_due_count": ov["due_count"]})
                return True

            self._send_json({"error": "Bilinmeyen telefon ucu."}, 404)
            return True

        # Unified AI Engine Management API (AI Horde · Console Groq · OpenRouter · NVIDIA · One AI · Colab LLM · Yerel/Ozel API)
        if p.startswith("/__local_lms"):
            lms_path = p[len("/__local_lms"):] or "/"
            # --- Meirchat 2.0 State, Psychology, World, Rulebook Undo, Trash & Single-Chat Export ---
            if lms_path.startswith("/v2/state"):
                qs_v2 = urllib.parse.parse_qs(parsed.query)
                req_cid = lms_path[len("/v2/state"):].strip("/") or (qs_v2.get("conv_id") or [""])[0]
                req_char_id = (qs_v2.get("char_id") or [""])[0].strip()
                convs_map = LOCAL_STORE.get("conversations") or {}
                conv_list = sorted(
                    [c for c in convs_map.values() if isinstance(c, dict) and c.get("conversation_id")],
                    key=lambda x: int(x.get("updatedAt") or x.get("createdAt") or 0),
                    reverse=True,
                )
                target_conv = None
                if req_cid:
                    target_conv = get_conversation_by_id(req_cid)
                elif req_char_id:
                    latest_cid = (LOCAL_STORE.get("latest_conv_by_char") or {}).get(req_char_id)
                    if latest_cid:
                        target_conv = get_conversation_by_id(latest_cid)
                    if not target_conv:
                        target_conv = next((c for c in conv_list if c.get("character_id") == req_char_id), None)
                if not target_conv and conv_list and not (req_cid or req_char_id):
                    target_conv = conv_list[0]
                req_active_mid_v2 = (qs_v2.get("active_msg_id") or [""])[0].strip()
                displayed = phone_os.get_active_bot_message(target_conv, active_msg_id=req_active_mid_v2) or {}
                report = displayed.get("lorebook_report")
                if (not isinstance(report, dict) or not isinstance(report.get("items", []), list)
                        or (req_active_mid_v2 and displayed.get("id") != req_active_mid_v2)):
                    report = {}
                cid_v2 = target_conv.get("conversation_id") if isinstance(target_conv, dict) else ""
                ch_v2 = enrich_character(find_char(target_conv.get("character_id"))) if isinstance(target_conv, dict) else None
                per_v2 = find_persona(target_conv.get("user_persona_id")) if isinstance(target_conv, dict) else None
                norm_rb_v2, rb_hud_v2, rb_set_v2 = resolve_active_rulebook(ch_v2 or {}, per_v2, cid_v2) if cid_v2 else (None, None, None)
                rb_snap_v2, _ = _resolve_live_rulebook_snapshot(
                    target_conv, norm_rb_v2, rb_hud_v2, rb_set_v2, active_msg_id=req_active_mid_v2
                )
                rb_meters_out = []
                if isinstance(norm_rb_v2, dict) and isinstance(rb_snap_v2, dict):
                    ms_v2 = rb_snap_v2.get("meters") or {}
                    for md in (norm_rb_v2.get("meters") or []):
                        if not isinstance(md, dict):
                            continue
                        mid = str(md.get("id") or "")
                        mv = dict(ms_v2.get(mid) or {})
                        if str(md.get("type") or "").lower() == "select" and mv.get("selected") and not mv.get("text"):
                            sel_item = next(
                                (it for it in (md.get("items") or []) if isinstance(it, dict) and str(it.get("id") or "") == str(mv["selected"])),
                                None,
                            )
                            if sel_item:
                                mv["selected_label"] = sel_item.get("label") or sel_item.get("name") or mv["selected"]
                        rb_meters_out.append({
                            "id": mid,
                            "label": md.get("label") or md.get("name") or mid,
                            "type": md.get("type") or "bar",
                            "unit": md.get("unit") or "",
                            "min": md.get("min"),
                            "max": md.get("max"),
                            "state": mv,
                        })
                mems_v2 = list((LOCAL_STORE.get("conversation_memories") or {}).get(cid_v2) or []) if cid_v2 else []
                for mm in mems_v2:
                    if isinstance(mm, dict) and not mm.get("category"):
                        mm["category"] = MemoryV2Engine.classify_category(mm.get("content") or "")
                mems_v2.sort(key=lambda x: (0 if (isinstance(x, dict) and x.get("is_pinned")) else 1, -(int((x or {}).get("createdAt") or 0))))

                # Sync & auto-discover all chat characters (canonical names + newly added + Libido axis!)
                psych_v2 = (LOCAL_STORE.get("conversation_psych") or {}).get(cid_v2) or {"characters": {}}
                if cid_v2:
                    lbs_v2 = []
                    seen_lb_v2 = set()
                    all_lbs_v2 = LOCAL_STORE.get("lorebooks") or []
                    for src_lb in list((ch_v2 or {}).get("lorebooks") or []) + list((per_v2 or {}).get("lorebooks") or []):
                        if isinstance(src_lb, dict) and src_lb.get("id") and src_lb["id"] not in seen_lb_v2:
                            seen_lb_v2.add(src_lb["id"])
                            lbs_v2.append(src_lb)
                    for clid in _resolve_attached_lorebook_ids(f"conversation:{cid_v2}", target_conv or {}):
                        cl_obj = next((l for l in all_lbs_v2 if l.get("id") == clid or l.get("lorebook_id") == clid), None)
                        if cl_obj and cl_obj.get("id") not in seen_lb_v2:
                            seen_lb_v2.add(cl_obj["id"])
                            lbs_v2.append(normalize_lorebook(cl_obj))
                    ph_v2 = (LOCAL_STORE.get("conversation_phone") or {}).get(cid_v2)
                    psych_v2, _, p_v2_changed = CharacterPsychEngine.discover_and_sync_characters(
                        psych_state=psych_v2,
                        conv=target_conv,
                        ch=ch_v2,
                        lorebooks=lbs_v2,
                        persona=per_v2,
                        phone=ph_v2,
                        memories=mems_v2,
                        extra_npcs=[p["name"] for p in (target_conv.get("studio") or {}).get("live",{}).get("people",[])],
                    )
                    if p_v2_changed:
                        LOCAL_STORE.setdefault("conversation_psych", {})[cid_v2] = psych_v2
                        save_local_store()

                self._send_json({
                    "ok": True,
                    "conversation_id": cid_v2,
                    "character_id": (target_conv.get("character_id") if isinstance(target_conv, dict) else ""),
                    "character_name": (ch_v2 or {}).get("name") or "",
                    "user_name": (per_v2 or {}).get("name") or "Deniz",
                    "psych": psych_v2,
                    "daily_choices": {k: CharacterPsychEngine.daily_choices(v, everyday=True) for k,v in
                                      (psych_v2.get("characters") or {}).items() if isinstance(v,dict)},
                    "world": _phone_world(target_conv, norm_rb_v2, rb_snap_v2, req_active_mid_v2),
                    "rulebook_clock": (rb_snap_v2 or {}).get("clock") if isinstance(rb_snap_v2, dict) else None,
                    "rulebook_meters": rb_meters_out,
                    "rb_history": list(((LOCAL_STORE.get("conversation_rb_history") or {}).get(cid_v2) or []))[-20:],
                    "memories": mems_v2,
                    "summary": (LOCAL_STORE.get("conversation_summaries") or {}).get(cid_v2) or "",
                    "telemetry": dict(LMS_BRIDGE._last_telemetry),
                    "lorebook_report": report,
                    "lorebook_trace": [x for x in (report.get("items") or []) if isinstance(x, dict) and x.get("coverage") != "name"],
                    "trash_count": len(LOCAL_STORE.get("trashed_conversations") or []),
                    "conversations": [
                        {
                            "conversation_id": c.get("conversation_id"),
                            "character_id": c.get("character_id") or "",
                            "label": c.get("label") or ((find_char(c.get("character_id")) or {}).get("name") or "Sohbet"),
                            "message_count": len(c.get("messages") or []),
                            "updatedAt": c.get("updatedAt") or 0,
                            "branch_from_conv_id": c.get("branch_from_conv_id") or "",
                            "branch_from_msg_id": c.get("branch_from_msg_id") or "",
                            "branch_created_at": int(c.get("branch_created_at") or 0),
                        }
                        for c in conv_list[:40]
                    ],
                })
                return True
            if lms_path.startswith("/v2/psych/") and method in ("POST", "PUT", "PATCH"):
                cid_p = urllib.parse.unquote(lms_path[len("/v2/psych/"):].strip("/"))
                body = self._read_json(raw_body)
                npc_nm_raw = str(body.get("name") or "").strip()
                if not cid_p or not npc_nm_raw:
                    self._send_json({"ok": False, "error": "conv_id ve karakter adi gerekli."}, 400)
                    return True
                conv_p = get_conversation_by_id(cid_p)
                selected_mid = str(body.get("active_msg_id") or "")
                if not conv_p or (selected_mid and not _has_bot(conv_p, selected_mid)):
                    self._send_json({"ok": False, "error": "Sohbet veya seçilen yanıt değişti."}, 409)
                    return True
                ps_map = LOCAL_STORE.setdefault("conversation_psych", {})
                cur_ps = ps_map.get(cid_p) if isinstance(ps_map.get(cid_p), dict) else {"characters": {}}
                chars_p = cur_ps.setdefault("characters", {})
                # Canonicalize name so editing "Valeria" updates "Valeria Akdova" without creating a duplicate!
                npc_nm = CharacterPsychEngine.resolve_canonical_name(npc_nm_raw, chars_p.keys()) or npc_nm_raw
                now_p_ms = max(int(time.time() * 1000), int(cur_ps.get("manual_updated_at") or 0) + 1)
                if body.get("reset"):
                    chars_p[npc_nm] = CharacterPsychEngine.seed_from_profile(npc_nm, "")
                    chars_p[npc_nm]["manual_axes"] = {}
                else:
                    ent = chars_p.get(npc_nm) if isinstance(chars_p.get(npc_nm), dict) else CharacterPsychEngine.seed_from_profile(npc_nm, "")
                    CharacterPsychEngine._ensure_all_axes(ent)
                    axes = ent.setdefault("axes", {})
                    manual_ax = ent.setdefault("manual_axes", {})
                    for ax, val in (body.get("axes") or {}).items():
                        if ax in PSYCH_AXES:
                            try:
                                axes[ax] = max(0, min(100, int(round(float(val)))))
                                manual_ax[ax] = now_p_ms
                            except Exception:
                                pass
                    ent["name"] = npc_nm
                    ent["mood"] = CharacterPsychEngine.summarize_mood(axes)
                    ent["updated_at"] = now_p_ms
                    CharacterPsychEngine.record_history(ent, axes, now_ms=now_p_ms, reason="manual")
                    chars_p[npc_nm] = ent
                cur_ps["updated_at"] = now_p_ms
                cur_ps["manual_updated_at"] = now_p_ms
                ps_map[cid_p] = cur_ps
                # Also mirror into latest active bot message so Regenerate keeps user's manual slider adjustments!
                act_b = phone_os.get_active_bot_message(conv_p, active_msg_id=selected_mid)
                if isinstance(act_b, dict):
                    act_b["psych_snapshot"] = copy.deepcopy(cur_ps)
                save_local_store()
                self._send_json({"ok": True, "name": npc_nm, "psych": cur_ps,
                                 "choices": CharacterPsychEngine.daily_choices(chars_p[npc_nm], everyday=True)})
                return True
            if lms_path.startswith("/v2/world/") and method in ("POST", "PUT", "PATCH"):
                cid_w = urllib.parse.unquote(lms_path[len("/v2/world/"):].strip("/"))
                body = self._read_json(raw_body)
                conv_w = get_conversation_by_id(cid_w)
                mid_w = str(body.get("active_msg_id") or "")
                if not conv_w or (mid_w and not _has_bot(conv_w, mid_w)):
                    self._send_json({"ok": False, "error": "Sohbet veya mesaj değişti."}, 409)
                    return True
                norm_w, snap_w, target_w = _conversation_snapshot(conv_w, mid_w)
                w_map = LOCAL_STORE.setdefault("conversation_world", {})
                cur_w = _phone_world(conv_w, norm_w, snap_w, mid_w)
                snapshot_changed = False
                location = str(body.get("location") or "").strip()
                if body.get("location") is not None and location != cur_w.get("location", ""):
                    try:
                        snapshot_changed = phone_os.set_story_location(norm_w, snap_w, location)
                    except ValueError as exc:
                        self._send_json({"ok": False, "error": str(exc)}, 400)
                        return True
                if "date" in body or "time" in body:
                    try:
                        dt = datetime.datetime.strptime(
                            f"{body.get('date', cur_w.get('date'))}T{body.get('time', cur_w.get('time'))}",
                            "%Y-%m-%dT%H:%M")
                        if not 1 < dt.year < 9999:
                            raise ValueError
                    except ValueError:
                        self._send_json({"ok": False, "error": "Tarih ve saati kontrol et."}, 400)
                        return True
                    at = dt.isoformat(timespec="minutes")
                    if snap_w and isinstance(snap_w.get("clock"), dict):
                        clock = snap_w["clock"]
                        if clock.get("at"):
                            old_day = lmstudio_bridge._parse_clock_dt(clock["at"]).date()
                            clock["day"] = max(1, int(clock.get("day") or 1) + (dt.date() - old_day).days)
                        clock.update(at=at, minute_of_day=dt.hour * 60 + dt.minute, label=at.replace("T", " · "))
                        for meter in norm_w.get("meters", []):
                            if meter.get("type") == "clock" and meter.get("start"):
                                start = lmstudio_bridge._parse_clock_dt(meter["start"])
                                elapsed = int((dt - start.replace(tzinfo=None)).total_seconds() // 60)
                                snap_w.setdefault("meters", {}).setdefault(meter["id"], {}).update(
                                    value=elapsed, _user_modified=True)
                        snapshot_changed = True
                    cur_w = WorldStateEngine.sync_world_state(cur_w, {"clock": {"at": at}})
                if "weather" in body:
                    cur_w["manual_weather"] = bool(body.get("manual_weather", True))
                for k_w in ("weather", "location"):
                    if k_w in body and body[k_w] is not None:
                        cur_w[k_w] = str(body[k_w]).strip()[:80]
                if snapshot_changed:
                    phone_os._mirror_snapshot_to_conv(LOCAL_STORE, conv_w, snap_w, target_w)
                cur_w = _world_view(cur_w, norm_w, snap_w)
                cur_w["updated_at"] = int(time.time() * 1000)
                w_map[cid_w] = cur_w
                if phone_credit.collect(LOCAL_STORE, conv_w, LOCAL_STORE.get("conversation_phone", {}).get(cid_w),
                                        norm_w, snap_w, cur_w.get("date"), target_w):
                    snapshot_changed = True
                if conv_w.get("studio"):
                    scene = conv_w["studio"]
                    live = scene["live"]
                    live.update(at=cur_w.get("at") or live["at"], location=cur_w.get("location", live["location"]),
                                phone_weather=cur_w.get("weather") if cur_w.get("manual_weather") else "")
                    scene["rev"] += 1
                    studio.capture(conv_w)
                active = phone_os.get_active_bot_message(conv_w, active_msg_id=mid_w)
                if active:
                    active["world_snapshot"] = copy.deepcopy(cur_w)
                save_local_store()
                self._send_json({"ok": True, "world": cur_w, "target_message_id": target_w,
                                 "rulebook_snapshot": snap_w if snapshot_changed else None})
                return True
            if lms_path.startswith("/v2/rulebook/undo/") and method == "POST":
                cid_u = urllib.parse.unquote(lms_path[len("/v2/rulebook/undo/"):].strip("/"))
                body_u = self._read_json(raw_body) if raw_body else {}
                req_mid_u = str(body_u.get("active_msg_id") or "").strip()
                hist_map = LOCAL_STORE.setdefault("conversation_rb_history", {})
                hist_arr = hist_map.get(cid_u) if isinstance(hist_map.get(cid_u), list) else []
                if not hist_arr:
                    self._send_json({"ok": False, "error": "Geri alınacak Rulebook işlemi yok."}, 400)
                    return True
                last_tx = hist_arr[-1]
                prev_snap = last_tx.get("prev_snapshot") or last_tx.get("before_snapshot")
                conv_u = get_conversation_by_id(cid_u)
                if not conv_u or not isinstance(prev_snap, dict) or (req_mid_u and not _has_bot(conv_u, req_mid_u)):
                    self._send_json({"ok": False, "error": "Geçerli bir geri alma kaydı bulunamadı."}, 409)
                    return True
                nrb_u, _, target_mid_u = _conversation_snapshot(conv_u, req_mid_u)
                if (not nrb_u or nrb_u["id"] != prev_snap.get("rulebook_id")
                        or last_tx.get("msg_id") not in (None, target_mid_u)):
                    self._send_json({"ok": False, "error": "Son işlem başka bir yanıta veya Rulebook’a ait."}, 409)
                    return True
                if last_tx.get("credit_before"):
                    old_card = last_tx["credit_before"]
                    current_card = LOCAL_STORE["conversation_phone"][cid_u]["bank"].get("credit")
                    expected = last_tx.get("credit_after")
                    if (not current_card or current_card["last4"] != old_card["last4"]
                            or (current_card != expected if expected else current_card["debt"])):
                        self._send_json({"ok": False, "error": "Kart değişti. Bu ödeme geri alınamaz."}, 409)
                        return True
                hist_arr.pop()
                phone_os._mirror_snapshot_to_conv(LOCAL_STORE, conv_u, prev_snap, target_mid_u)
                _sync_world_from_rulebook(cid_u, nrb_u, prev_snap)
                ph_u = (LOCAL_STORE.get("conversation_phone") or {}).get(cid_u)
                bank_after_u = None
                if isinstance(ph_u, dict):
                    tx_id = last_tx.get("bank_tx_id")
                    if tx_id:
                        for account in last_tx.get("local_before", []):
                            phone_os._set_balance(ph_u, prev_snap, account, account["balance"])
                        if last_tx.get("credit_before"):
                            ph_u["bank"]["credit"] = last_tx["credit_before"]
                        onlyfans.undo(ph_u, last_tx)
                        nightlife_apps.undo(ph_u, tx_id)
                        flights = ph_u.get("flights", [])
                        flights[:] = [t for t in flights if t.get("purchase_id") != tx_id]
                        inv = ph_u.get("shop", {}).get("inventory", [])
                        inv[:] = [i for i in inv if i.get("purchase_id") != tx_id]
                        uber_u = ph_u.get("uber")
                        if isinstance(uber_u, dict):
                            if isinstance(uber_u.get("active_ride"), dict) and uber_u["active_ride"].get("purchase_id") == tx_id:
                                uber_u["active_ride"] = None
                            if isinstance(uber_u.get("rides"), list):
                                uber_u["rides"][:] = [r for r in uber_u["rides"] if not isinstance(r, dict) or r.get("purchase_id") != tx_id]
                            if isinstance(uber_u.get("eats_orders"), list):
                                uber_u["eats_orders"][:] = [o for o in uber_u["eats_orders"] if not isinstance(o, dict) or o.get("purchase_id") != tx_id]
                        hs_u = ph_u.get("hotsecret")
                        if isinstance(hs_u, dict):
                            removed_oids = set()
                            if isinstance(hs_u.get("orders"), list):
                                removed_oids = {o.get("id") for o in hs_u["orders"] if isinstance(o, dict) and o.get("purchase_id") == tx_id and o.get("id")}
                                hs_u["orders"][:] = [o for o in hs_u["orders"] if not isinstance(o, dict) or o.get("purchase_id") != tx_id]
                            if isinstance(hs_u.get("inventory"), list):
                                hs_u["inventory"][:] = [
                                    i for i in hs_u["inventory"]
                                    if not isinstance(i, dict) or (i.get("purchase_id") != tx_id and i.get("order_id") not in removed_oids)
                                ]
                        mems = LOCAL_STORE.get("conversation_memories", {}).get(cid_u, [])
                        mems[:] = [m for m in mems if m.get("bank_tx_id") != tx_id]
                        txs_u = ph_u["bank"].get("transactions") or []
                        txs_u[:] = [tx for tx in txs_u if tx.get("id") != tx_id]
                    bank_after_u = phone_os.resolve_bank_state(ph_u, nrb_u, prev_snap)
                save_local_store()
                self._send_json({
                    "ok": True,
                    "snapshot": prev_snap,
                    "rulebook_snapshot": prev_snap,
                    "target_message_id": target_mid_u,
                    "bank": bank_after_u,
                    "remaining_history": len(hist_arr),
                })
                return True
            if lms_path == "/trash":
                if method == "GET":
                    t_list = [
                        {k: v for k, v in item.items() if k in ("conversation_id", "character_id", "character_name", "message_count", "deleted_at")}
                        for item in (LOCAL_STORE.get("trashed_conversations") or [])
                        if isinstance(item, dict)
                    ]
                    self._send_json({"ok": True, "items": t_list})
                    return True
                if method == "DELETE":
                    body = self._read_json(raw_body)
                    if body.get("all"):
                        LOCAL_STORE["trashed_conversations"] = []
                    elif body.get("conversation_id"):
                        tid = str(body["conversation_id"])
                        LOCAL_STORE["trashed_conversations"] = [
                            x for x in (LOCAL_STORE.get("trashed_conversations") or [])
                            if isinstance(x, dict) and x.get("conversation_id") != tid
                        ]
                    save_local_store()
                    self._send_json({"ok": True})
                    return True
            if lms_path == "/trash/restore" and method == "POST":
                body = self._read_json(raw_body)
                tid = str(body.get("conversation_id") or "").strip()
                t_list = LOCAL_STORE.get("trashed_conversations") or []
                found_t = next((x for x in t_list if isinstance(x, dict) and x.get("conversation_id") == tid), None)
                if not found_t or not isinstance(found_t.get("conversation"), dict):
                    self._send_json({"ok": False, "error": "Çöp kutusunda sohbet bulunamadı."}, 404)
                    return True
                LOCAL_STORE.setdefault("conversations", {})[tid] = copy.deepcopy(found_t["conversation"])
                if found_t.get("memories"):
                    LOCAL_STORE.setdefault("conversation_memories", {})[tid] = copy.deepcopy(found_t["memories"])
                if found_t.get("summary"):
                    LOCAL_STORE.setdefault("conversation_summaries", {})[tid] = str(found_t["summary"])
                if found_t.get("rulebook"):
                    LOCAL_STORE.setdefault("conversation_rulebooks", {})[tid] = copy.deepcopy(found_t["rulebook"])
                if found_t.get("psych"):
                    LOCAL_STORE.setdefault("conversation_psych", {})[tid] = copy.deepcopy(found_t["psych"])
                if found_t.get("world"):
                    LOCAL_STORE.setdefault("conversation_world", {})[tid] = copy.deepcopy(found_t["world"])
                if found_t.get("rb_history"):
                    LOCAL_STORE.setdefault("conversation_rb_history", {})[tid] = copy.deepcopy(found_t["rb_history"])
                if found_t.get("phone"):
                    LOCAL_STORE.setdefault("conversation_phone", {})[tid] = copy.deepcopy(found_t["phone"])
                if found_t.get("character_id"):
                    LOCAL_STORE.setdefault("latest_conv_by_char", {})[found_t["character_id"]] = tid
                LOCAL_STORE["trashed_conversations"] = [x for x in t_list if isinstance(x, dict) and x.get("conversation_id") != tid]
                save_local_store()
                self._send_json({"ok": True, "conversation_id": tid})
                return True
            m_exp_conv = re.match(r"^/conversations/([^/?]+)/export/?$", lms_path)
            if m_exp_conv and method == "GET":
                ecid = urllib.parse.unquote(m_exp_conv.group(1))
                econv = get_conversation_by_id(ecid)
                if not isinstance(econv, dict):
                    self._send_json({"ok": False, "error": "Sohbet bulunamadı."}, 404)
                    return True
                ech = find_char(econv.get("character_id"))
                bundle = {
                    "meirchat_export_version": "2.0",
                    "exported_at": int(time.time() * 1000),
                    "conversation": copy.deepcopy(econv),
                    "character": copy.deepcopy(ech) if isinstance(ech, dict) else None,
                    "memories": copy.deepcopy((LOCAL_STORE.get("conversation_memories") or {}).get(ecid) or []),
                    "summary": (LOCAL_STORE.get("conversation_summaries") or {}).get(ecid) or "",
                    "rulebook": copy.deepcopy((LOCAL_STORE.get("conversation_rulebooks") or {}).get(ecid) or {}),
                    "psych": copy.deepcopy((LOCAL_STORE.get("conversation_psych") or {}).get(ecid) or {}),
                    "world": copy.deepcopy((LOCAL_STORE.get("conversation_world") or {}).get(ecid) or {}),
                }
                pb = json.dumps(bundle, ensure_ascii=False, indent=2).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Disposition", f'attachment; filename="meirchat-sohbet-{ecid[:12]}.json"')
                self.send_header("Content-Length", str(len(pb)))
                self.end_headers()
                self.wfile.write(pb)
                return True
            if lms_path == "/provider" and method == "POST":
                body = self._read_json(raw_body)
                res = LMS_BRIDGE.activate_provider(body.get("provider") or "openrouter")
                self._send_json(res)
                return True
            if lms_path == "/favorite-model" and method == "POST":
                body = self._read_json(raw_body)
                res = LMS_BRIDGE.toggle_favorite_model(
                    body.get("provider") or "",
                    body.get("model") or "",
                    force_state=body.get("favorite") if "favorite" in body else None,
                )
                self._send_json(res, 200 if res.get("ok") else 400)
                return True
            if lms_path == "/status":
                st_out = LMS_BRIDGE.get_models_and_status(force_refresh=False)
                st_out["cloud_sync"] = CLOUD_SYNC.get_status()
                st_out["auth_enabled"] = bool(AUTH_PASSWORD)
                self._send_json(st_out)
                return True
            if lms_path.startswith("/backup/"):
                try:
                    self._handle_backup(lms_path, method, raw_body, parsed.query)
                except chat_transfer.Invalid as exc:
                    self._send_json({"error": str(exc)}, 400)
                except (ValueError, TypeError, KeyError, RecursionError, OverflowError, AttributeError):
                    self._send_json({"error": "Dosya okunamadı. Meirchat yedeğini kontrol edin."}, 400)
                except OSError:
                    self._send_json({"error": "Dosya okunamadı veya diske yazılamadı."}, 500)
                return True
            if lms_path == "/models/refresh":
                body = self._read_json(raw_body) if method in ("POST", "PUT", "PATCH") else {}
                target = str((body or {}).get("target") or "").strip().lower()
                if target in ("aihorde", "groq", "openrouter", "nvidia", "oneai", "colab", "custom_local"):
                    st_out = LMS_BRIDGE.get_models_and_status(force_refresh=False, refresh_target=target)
                else:
                    st_out = LMS_BRIDGE.get_models_and_status(force_refresh=True)
                st_out["cloud_sync"] = CLOUD_SYNC.get_status()
                st_out["auth_enabled"] = bool(AUTH_PASSWORD)
                self._send_json(st_out)
                return True
            if lms_path in ("/server/start", "/server/stop", "/models/load", "/models/unload", "/test"):
                self._send_json({"ok": False, "error": "LM Studio baglantisi uygulamadan kaldirildi."}, 410)
                return True
            if lms_path == "/settings":
                if method in ("POST", "PUT", "PATCH"):
                    body = self._read_json(raw_body)
                    self._send_json(LMS_BRIDGE.update_settings(body))
                    return True
                self._send_json(LMS_BRIDGE.get_settings())
                return True
            if lms_path in ("/rp-reset", "/rp/reset") and method == "POST":
                self._send_json(LMS_BRIDGE.reset_rp_defaults())
                return True
            self._send_json({"error": "Unknown AI engine endpoint"}, 404)
            return True

        # Local presigned PUT upload target (used by 2-step signed_url uploads)
        if p.startswith("/__local_upload/"):
            fname = urllib.parse.unquote(p[len("/__local_upload/"):])
            ctype = self.headers.get("Content-Type", "image/png")
            safe_name, key = save_uploaded_image(raw_body, ctype, filename=fname)
            origin = self._public_origin()
            self._send_json({
                "ok": True,
                "key": key,
                "url": f"{origin}/uploads/{safe_name}",
            })
            return True

        # Local Kinde OAuth / Auth endpoints
        if p.startswith("/__local_auth"):
            auth_path = p[len("/__local_auth"):]
            if auth_path.startswith("/oauth2/token"):
                self._send_json(make_auth_token_response())
                return True
            if auth_path.startswith("/oauth2/v2/user_profile") or auth_path.startswith("/oauth2/user_profile"):
                self._send_json({
                    "id": LOCAL_USER_ID,
                    "sub": LOCAL_USER_ID,
                    "email": LOCAL_USER_PROFILE["email"],
                    "given_name": "Local",
                    "family_name": "User",
                    "picture": "",
                })
                return True
            if auth_path.startswith("/account_api/v1/permissions"):
                self._send_json({
                    "org_code": "org_7d8efc10ab9",
                    "permissions": [{"key": k} for k in ALL_USER_PERMISSIONS],
                })
                return True
            self._send_json({"ok": True})
            return True

        # Typesense search
        if p.startswith("/__local_ts"):
            ts_path = p[len("/__local_ts"):]
            if ts_path.startswith(":443"):
                ts_path = ts_path[4:]
            if ts_path.startswith("/multi_search"):
                payload = self._read_json(raw_body)
                searches = payload.get("searches", [])
                results = [run_typesense_search(s) for s in (searches or [{}])]
                self._send_json({"results": results})
                return True
            self._send_json(run_typesense_search({}))
            return True

        # Recombee (no preloaded bots on home/recommendations)
        if p.startswith("/__local_recombee"):
            self._send_json({"recommId": "local-recomm", "recomms": []})
            return True

        if not p.startswith("/__local_api"):
            return False

        api_path = p[len("/__local_api"):]

        # App settings & banners & localization
        if api_path.startswith("/v2/applications/spicychat/banners") or api_path.startswith("/cms/banners"):
            self._send_json([])
            return True
        if api_path.startswith("/v2/applications/spicychat"):
            dyn_settings = dict(APP_SETTINGS)
            try:
                dyn_settings["inferenceModels"] = LMS_BRIDGE.build_inference_models_list()
            except Exception:
                pass
            self._send_json(dyn_settings)
            return True
        if api_path.startswith("/localization/"):
            lang = api_path.split("/localization/", 1)[1].split("/", 1)[0].lower()
            self._send_json(I18N_TR if lang == "tr" else I18N_EN)
            return True
        if api_path.startswith("/queue"):
            self._send_json({"status": "access", "position": 0, "estimatedWaitTime": 0})
            return True

        # User profile, settings, persist, moderation, blocked creators, voices, favorites & collections
        if api_path.startswith("/users/settings") or api_path.startswith("/v1/users/settings") or api_path.startswith("/v2/users/settings"):
            settings = LOCAL_STORE.setdefault("user_settings", {
                "blocked_users": [],
                "selected_tags": [],
                "selected_languages": [],
                "selected_chat_sizes": [],
                "selected_definitions": [],
                "auto_memory_enabled": True,
                "auto_response_enabled": False,
                "show_nsfw": True,
                "blur_nsfw": False,
                "nsfw_filter_enabled": False,
                "tts_include_narration": False,
                "chat_language": "tr",
                "chat_appearance": None,
                "marketing_email_subscribed": False,
            })
            if method in ("POST", "PUT", "PATCH"):
                patch = self._read_json(raw_body)
                favs = LOCAL_STORE.setdefault("favorites", {"characters": [], "lorebooks": []})
                fav_chars = favs.setdefault("characters", [])
                fav_lbs = favs.setdefault("lorebooks", [])
                if patch.get("likedBot"):
                    bid = str(patch["likedBot"])
                    if bid not in fav_chars:
                        fav_chars.append(bid)
                if patch.get("unlikedBot"):
                    bid = str(patch["unlikedBot"])
                    favs["characters"] = [x for x in fav_chars if x != bid]
                    for col in LOCAL_STORE.get("favorite_collections", []):
                        col["characterIds"] = [x for x in (col.get("characterIds") or []) if x != bid]
                        col["itemCount"] = len(col["characterIds"])
                if patch.get("likedLorebook"):
                    lid = str(patch["likedLorebook"])
                    if lid not in fav_lbs:
                        fav_lbs.append(lid)
                if patch.get("unlikedLorebook"):
                    lid = str(patch["unlikedLorebook"])
                    favs["lorebooks"] = [x for x in fav_lbs if x != lid]
                clean_patch = {
                    k: v for k, v in patch.items()
                    if k not in ("likedBot", "unlikedBot", "likedLorebook", "unlikedLorebook")
                }
                if "chatLanguage" in clean_patch and "chat_language" not in clean_patch and clean_patch["chatLanguage"]:
                    clean_patch["chat_language"] = clean_patch["chatLanguage"]
                elif "chat_language" in clean_patch and "chatLanguage" not in clean_patch and clean_patch["chat_language"]:
                    clean_patch["chatLanguage"] = clean_patch["chat_language"]
                settings.update(clean_patch)
                save_local_store()
            self._send_json(settings)
            return True

        # Persistent Favorites check, list, and bulk unfavorite
        m_fav_check = re.match(r"^/(?:v[12]/)?users/favorites/([^/?]+)/check/?$", api_path)
        if m_fav_check:
            list_key = "lorebooks" if "lorebook" in m_fav_check.group(1).lower() else "characters"
            favs = LOCAL_STORE.setdefault("favorites", {"characters": [], "lorebooks": []})
            fav_set = set(favs.get(list_key) or [])
            body = self._read_json(raw_body) if method in ("POST", "PUT", "PATCH") else {}
            req_ids = [str(x) for x in (body.get("ids") or [])]
            liked = [x for x in req_ids if x in fav_set] if req_ids else list(fav_set)
            self._send_json({"likedIds": liked})
            return True

        m_fav_list = re.match(r"^/(?:v[12]/)?users/favorites(?:/([^/?]+))?/?$", api_path)
        if m_fav_list:
            sub_list = (m_fav_list.group(1) or "").lower()
            favs = LOCAL_STORE.setdefault("favorites", {"characters": [], "lorebooks": []})
            if method == "DELETE":
                body = self._read_json(raw_body)
                to_rem = {str(x) for x in (body.get("characterIds") or body.get("ids") or [])}
                before = len(favs.get("characters") or [])
                favs["characters"] = [x for x in (favs.get("characters") or []) if x not in to_rem]
                for col in LOCAL_STORE.get("favorite_collections", []):
                    col["characterIds"] = [x for x in (col.get("characterIds") or []) if x not in to_rem]
                    col["itemCount"] = len(col["characterIds"])
                save_local_store()
                self._send_json({"removed": max(0, before - len(favs["characters"]))})
                return True
            list_key = "lorebooks" if "lorebook" in sub_list else "characters"
            self._send_json({"data": list(favs.get(list_key) or []), "lastKey": None})
            return True

        # Persistent Favorite Collections CRUD
        m_fav_col = re.match(r"^/(?:v[12]/)?users/favorite-collections(?:/([^/?]+))?(?:/(characters))?/?$", api_path)
        if m_fav_col:
            col_id = urllib.parse.unquote(m_fav_col.group(1)) if m_fav_col.group(1) else None
            col_sub = m_fav_col.group(2) or ""
            cols = LOCAL_STORE.setdefault("favorite_collections", [])
            favs = LOCAL_STORE.setdefault("favorites", {"characters": [], "lorebooks": []})
            fav_chars = favs.setdefault("characters", [])

            def _pub_col(c):
                cids = list(c.get("characterIds") or [])
                return {
                    "id": c["id"],
                    "name": c.get("name") or "Koleksiyon",
                    "itemCount": len(cids),
                    "createdAt": c.get("createdAt") or int(time.time() * 1000),
                    "updatedAt": c.get("updatedAt") or int(time.time() * 1000),
                }

            if col_id == "membership" and method == "POST":
                body = self._read_json(raw_body)
                req_ids = [str(x) for x in (body.get("characterIds") or [])]
                counts = {}
                for cid in req_ids:
                    counts[cid] = sum(1 for c in cols if cid in (c.get("characterIds") or []))
                self._send_json(counts)
                return True

            if not col_id:
                if method == "POST":
                    body = self._read_json(raw_body)
                    now_ms = int(time.time() * 1000)
                    cids = []
                    newly_fav = []
                    for x in (body.get("characterIds") or []):
                        sx = str(x)
                        if sx not in cids:
                            cids.append(sx)
                        if sx not in fav_chars:
                            fav_chars.append(sx)
                            newly_fav.append(sx)
                    new_col = {
                        "id": str(uuid.uuid4()),
                        "name": (body.get("name") or "Yeni Koleksiyon").strip(),
                        "characterIds": cids,
                        "itemCount": len(cids),
                        "createdAt": now_ms,
                        "updatedAt": now_ms,
                    }
                    cols.append(new_col)
                    save_local_store()
                    self._send_json({"collection": _pub_col(new_col), "favorited": newly_fav}, 201)
                    return True
                self._send_json([_pub_col(c) for c in cols])
                return True

            col_obj = next((c for c in cols if c.get("id") == col_id), None)
            if col_obj is None:
                self._send_json({"error": "Collection not found"}, 404)
                return True

            if col_sub == "characters":
                cids = col_obj.setdefault("characterIds", [])
                if method == "POST":
                    body = self._read_json(raw_body)
                    added = 0
                    already = 0
                    newly_fav = []
                    for x in (body.get("characterIds") or []):
                        sx = str(x)
                        if sx in cids:
                            already += 1
                        else:
                            cids.append(sx)
                            added += 1
                        if sx not in fav_chars:
                            fav_chars.append(sx)
                            newly_fav.append(sx)
                    col_obj["itemCount"] = len(cids)
                    col_obj["updatedAt"] = int(time.time() * 1000)
                    save_local_store()
                    self._send_json({"added": added, "alreadyIn": already, "favorited": newly_fav, "itemCount": len(cids)})
                    return True
                if method == "DELETE":
                    body = self._read_json(raw_body)
                    rem_set = {str(x) for x in (body.get("characterIds") or [])}
                    before = len(cids)
                    col_obj["characterIds"] = [x for x in cids if x not in rem_set]
                    col_obj["itemCount"] = len(col_obj["characterIds"])
                    col_obj["updatedAt"] = int(time.time() * 1000)
                    save_local_store()
                    self._send_json({"removed": max(0, before - len(col_obj["characterIds"])), "itemCount": col_obj["itemCount"]})
                    return True
                self._send_json({"characterIds": list(cids)})
                return True

            if method in ("PATCH", "PUT"):
                body = self._read_json(raw_body)
                if body.get("name"):
                    col_obj["name"] = str(body["name"]).strip()
                    col_obj["updatedAt"] = int(time.time() * 1000)
                    save_local_store()
                self._send_json(_pub_col(col_obj))
                return True
            if method == "DELETE":
                LOCAL_STORE["favorite_collections"] = [c for c in cols if c.get("id") != col_id]
                save_local_store()
                self._send_json({"deleted": True})
                return True
            self._send_json(_pub_col(col_obj))
            return True
        if api_path.startswith("/users/persist") or api_path.startswith("/v1/users/persist") or api_path.startswith("/v2/users/persist"):
            if method in ("POST", "PUT", "PATCH"):
                patch = self._read_json(raw_body)
                LOCAL_STORE["user_persist"].update(patch)
                save_local_store()
            self._send_json(LOCAL_STORE["user_persist"])
            return True
        if api_path.startswith("/v1/users/moderation") or api_path.startswith("/v2/users/moderation"):
            self._send_json({"restrictions": [], "status": "active"})
            return True
        if api_path.startswith("/v2/users/blocked-creators") or api_path.startswith("/v1/users/blocked-creators"):
            self._send_json({"data": [], "items": [], "blockedCreators": []})
            return True
        if api_path.startswith("/v1/users/voices") or api_path.startswith("/v2/users/voices"):
            self._send_json({"voices": [], "data": [], "items": []})
            return True
        # Image uploads (Profile, Persona, Character, Group, Lorebook, Rulebook, CreateImage, Chat)
        if re.match(r"^/(?:v[123]/)?save-image/?$", api_path):
            body = self._read_json(raw_body)
            img_data = body.get("imageData") or body.get("image_data") or body.get("base64") or ""
            img_type = body.get("image_type") or body.get("contentType") or "image/png"
            raw_img, detected_mime = decode_base64_image(img_data)
            safe_name, key = save_uploaded_image(raw_img, detected_mime or img_type)
            origin = self._public_origin()
            uid = os.path.splitext(safe_name)[0]
            self._send_json({
                "key": key,
                "url": f"{origin}/uploads/{safe_name}",
                "signed_url": f"{origin}/__local_upload/{safe_name}",
                "image_url": key,
                "imageId": uid,
                "imageKey": key,
                "mediaFileId": uid,
            })
            return True

        m_chat_img = re.match(r"^/(?:v[123]/)?chat/user-image(?:/([^/?]+))?/?$", api_path)
        if m_chat_img:
            if method == "DELETE":
                del_body = self._read_json(raw_body)
                del_key = del_body.get("imageKey") or del_body.get("image_key") or m_chat_img.group(1) or ""
                if del_key:
                    LMS_BRIDGE.clear_cached_chat_image(del_key)
                self._send_json({"deleted": True})
                return True
            body = self._read_json(raw_body)
            img_data = body.get("imageData") or body.get("image_data") or body.get("base64") or ""
            img_type = body.get("contentType") or body.get("image_type") or "image/png"
            raw_img, detected_mime = decode_base64_image(img_data)
            safe_name, key = save_uploaded_image(raw_img, detected_mime or img_type)
            # Pre-analyze the uploaded image asynchronously while user writes their message so sending has near-zero wait!
            user_lang = (LOCAL_STORE.get("user_settings") or {}).get("chat_language") or "tr"
            LMS_BRIDGE.pre_analyze_chat_image(key, language=user_lang)
            origin = self._public_origin()
            uid = os.path.splitext(safe_name)[0]
            self._send_json({
                "imageId": uid,
                "imageKey": key,
                "key": key,
                "mediaFileId": uid,
                "url": f"{origin}/uploads/{safe_name}",
            })
            return True

        if re.match(r"^/(?:v[12]/)?users/check-username/?$", api_path):
            self._send_json({"available": True})
            return True

        if api_path in ("/v1/users", "/v2/users", "/users", "/v1/users/me", "/v2/users/me"):
            if method in ("PATCH", "PUT", "POST"):
                patch = self._read_json(raw_body)
                LOCAL_USER_PROFILE.update({k: v for k, v in patch.items() if v is not None})
                LOCAL_STORE["user_profile"] = dict(LOCAL_USER_PROFILE)
                sync_default_persona_from_profile(force=False)
                save_local_store()
            resp = dict(LOCAL_USER_PROFILE)
            resp["user"] = LOCAL_USER_PROFILE
            self._send_json(resp)
            return True

        # Personas CRUD
        m_per = re.match(r"^/(?:v[12]/)?personas(?:/([^/?]+))?(?:/(.*))?$", api_path)
        if m_per:
            per_id = m_per.group(1)
            per_sub = m_per.group(2) or ""
            personas = LOCAL_STORE.setdefault("personas", [])
            if not per_id:
                if method == "POST":
                    body = self._read_json(raw_body)
                    is_def = bool(body.get("is_default", False)) or len(personas) == 0
                    if is_def:
                        for p_item in personas:
                            p_item["is_default"] = False
                    new_pid = str(uuid.uuid4())
                    item = {
                        "id": new_pid,
                        "name": body.get("name") or "New Persona",
                        "highlights": body.get("highlights") or body.get("description") or "",
                        "description": body.get("description") or body.get("highlights") or "",
                        "avatar_url": body.get("avatar_url") or "",
                        "is_default": is_def,
                        "created_at": int(time.time()),
                    }
                    personas.append(item)
                    if is_def:
                        LOCAL_USER_PROFILE["default_persona_id"] = new_pid
                        LOCAL_STORE["user_profile"] = dict(LOCAL_USER_PROFILE)
                    inline_lb = body.get("lorebook_id") or body.get("lorebookId") or body.get("attached_lorebook_id")
                    if inline_lb:
                        LOCAL_STORE.setdefault("lorebook_attachments", {})[f"persona:{new_pid}"] = inline_lb
                    inline_rb = body.get("rulebook_id") or body.get("rulebookId")
                    if inline_rb:
                        LOCAL_STORE.setdefault("rulebook_attachments", {})[f"persona:{new_pid}"] = inline_rb
                    save_local_store()
                    self._send_json(enrich_persona(item), 201)
                    return True
                self._send_json([enrich_persona(p_item) for p_item in personas])
                return True
            if per_id == "delete" and method == "POST":
                body = self._read_json(raw_body)
                ids_to_del = set(body.get("user_persona_ids") or [])
                LOCAL_STORE["personas"] = [p_item for p_item in personas if p_item.get("id") not in ids_to_del]
                save_local_store()
                self._send_json({"deleted": True})
                return True
            if per_id == "default" and method in ("PATCH", "PUT", "POST"):
                body = self._read_json(raw_body)
                target_id = body.get("user_persona_id")
                for p_item in personas:
                    p_item["is_default"] = (p_item.get("id") == target_id)
                if target_id:
                    LOCAL_USER_PROFILE["default_persona_id"] = target_id
                    LOCAL_STORE["user_profile"] = dict(LOCAL_USER_PROFILE)
                save_local_store()
                self._send_json({"ok": True, "default_persona_id": target_id})
                return True
            found = next((p_item for p_item in personas if p_item.get("id") == per_id), None)
            if per_sub.startswith("lorebook"):
                lb_atts = LOCAL_STORE.setdefault("lorebook_attachments", {})
                if per_sub.endswith("attach") and method == "POST":
                    body = self._read_json(raw_body)
                    lid = body.get("lorebookId") or body.get("lorebook_id")
                    if lid:
                        lb_atts[f"persona:{per_id}"] = lid
                        save_local_store()
                elif per_sub.endswith("detach") and method == "DELETE":
                    lb_atts.pop(f"persona:{per_id}", None)
                    save_local_store()
                self._send_json({"ok": True})
                return True
            if method in ("PATCH", "PUT", "POST"):
                body = self._read_json(raw_body)
                if found is not None:
                    if body.get("is_default"):
                        for p_item in personas:
                            p_item["is_default"] = False
                        LOCAL_USER_PROFILE["default_persona_id"] = per_id
                        LOCAL_STORE["user_profile"] = dict(LOCAL_USER_PROFILE)
                    found.update({k: v for k, v in body.items() if v is not None})
                    if "highlights" in body and body.get("highlights") is not None:
                        found["description"] = body["highlights"]
                    elif "description" in body and body.get("description") is not None:
                        found["highlights"] = body["description"]
                    inline_lb = body.get("lorebook_id") or body.get("lorebookId") or body.get("attached_lorebook_id")
                    if inline_lb:
                        LOCAL_STORE.setdefault("lorebook_attachments", {})[f"persona:{per_id}"] = inline_lb
                    if "rulebook_id" in body or "rulebookId" in body:
                        inline_rb = body.get("rulebook_id") or body.get("rulebookId")
                        if inline_rb:
                            LOCAL_STORE.setdefault("rulebook_attachments", {})[f"persona:{per_id}"] = inline_rb
                        else:
                            LOCAL_STORE.setdefault("rulebook_attachments", {}).pop(f"persona:{per_id}", None)
                    save_local_store()
                    self._send_json(enrich_persona(found))
                    return True
            if method == "DELETE":
                LOCAL_STORE["personas"] = [p_item for p_item in personas if p_item.get("id") != per_id]
                LOCAL_STORE.setdefault("lorebook_attachments", {}).pop(f"persona:{per_id}", None)
                LOCAL_STORE.setdefault("rulebook_attachments", {}).pop(f"persona:{per_id}", None)
                save_local_store()
                self._send_json({"deleted": True})
                return True
            self._send_json(enrich_persona(found) if found else (enrich_persona(personas[0]) if personas else {}))
            return True

        # Rulebooks CRUD (list, publish, update, test-version, versions, attachments, clone, delete)
        m_rb = re.match(r"^/(?:v[12]/)?rulebooks(?:/([^/?]+))?(?:/(.*))?$", api_path)
        if m_rb:
            rb_id = m_rb.group(1)
            sub = (m_rb.group(2) or "").strip("/")
            rbs = LOCAL_STORE.setdefault("rulebooks", [])
            rb_versions_map = LOCAL_STORE.setdefault("rulebook_versions", {})
            rb_atts = LOCAL_STORE.setdefault("rulebook_attachments", {})

            if not rb_id:
                if method == "POST":
                    body = self._read_json(raw_body)
                    new_id = str(uuid.uuid4())
                    now_s = int(time.time())
                    now_ms = int(time.time() * 1000)
                    raw_rb = dict(body)
                    raw_rb.update({
                        "id": new_id,
                        "rulebook_id": new_id,
                        "version": 1,
                        "status": "active",
                        "creator_user_id": LOCAL_USER_ID,
                        "creator_username": LOCAL_USER_PROFILE["username"],
                        "created_at": now_s,
                        "updated_at": now_s,
                        "createdAt": now_ms,
                        "updatedAt": now_ms,
                    })
                    norm_rb = normalize_rulebook(raw_rb)
                    rbs.append(norm_rb)
                    rb_versions_map[new_id] = [make_rulebook_version_snapshot(norm_rb, "publish")]
                    save_local_store()
                    self._send_json({"rulebook": norm_rb, "pending": False, "replayed": False}, 201)
                    return True
                norm_list = [normalize_rulebook(r) for r in rbs]
                self._send_json({"data": norm_list, "items": norm_list, "rulebooks": norm_list, "cursor": None})
                return True

            if rb_id == "attachments":
                qs = urllib.parse.parse_qs(parsed.query)
                otype = (qs.get("owner_type") or [""])[0]
                oid = (qs.get("owner_id") or [""])[0]
                attached_id = rb_atts.get(f"{otype}:{oid}")
                att_rb = next((normalize_rulebook(r) for r in rbs if r.get("id") == attached_id or r.get("rulebook_id") == attached_id), None) if attached_id else None
                self._send_json({"attachment": att_rb})
                return True

            if rb_id == "playtest":
                self._send_json({"ok": True})
                return True

            found_idx = next((idx for idx, r in enumerate(rbs) if r.get("id") == rb_id or r.get("rulebook_id") == rb_id), None)
            found = rbs[found_idx] if found_idx is not None else None

            # Versions sub-routes: /rulebooks/:id/versions, /versions/:v, /versions/:v/restore
            if sub == "versions" or sub.startswith("versions/"):
                if found is None:
                    self._send_json({"items": []})
                    return True
                norm_rb = normalize_rulebook(found)
                rbs[found_idx] = norm_rb
                snaps = rb_versions_map.setdefault(norm_rb["id"], [make_rulebook_version_snapshot(norm_rb, "publish")])
                if sub == "versions":
                    rows = [
                        {
                            "version": s["version"],
                            "created_at": s["created_at"],
                            "source": s.get("source", "publish"),
                            "summary": s.get("summary", {"total": 0}),
                        }
                        for s in sorted(snaps, key=lambda x: x["version"], reverse=True)
                    ]
                    self._send_json({"items": rows})
                    return True
                v_parts = sub.split("/")
                try:
                    ver_num = int(v_parts[1])
                except Exception:
                    ver_num = norm_rb["version"]
                snap = next((s for s in snaps if int(s["version"]) == ver_num), snaps[-1])
                if len(v_parts) >= 3 and v_parts[2] == "restore" and method == "POST":
                    content = snap.get("content") or {}
                    now_s = int(time.time())
                    now_ms = int(time.time() * 1000)
                    updated = dict(norm_rb)
                    updated.update(content)
                    updated["version"] = int(norm_rb.get("version") or 1) + 1
                    updated["updated_at"] = now_s
                    updated["updatedAt"] = now_ms
                    updated.pop("test_version", None)
                    updated = normalize_rulebook(updated)
                    rbs[found_idx] = updated
                    snaps.append(make_rulebook_version_snapshot(updated, "restore"))
                    save_local_store()
                    self._send_json({"rulebook": updated})
                    return True
                self._send_json(snap)
                return True

            # Test version sub-routes: /test-version/submit, /test-version
            if sub.startswith("test-version"):
                if found is None:
                    self._send_json({"error": "Not found"}, 404)
                    return True
                norm_rb = normalize_rulebook(found)
                if sub == "test-version/submit" and method == "POST":
                    tv = norm_rb.pop("test_version", None)
                    if isinstance(tv, dict):
                        norm_rb.update({k: v for k, v in tv.items() if k not in ("updated_at", "target")})
                    norm_rb["version"] = int(norm_rb.get("version") or 1) + 1
                    norm_rb["updated_at"] = int(time.time())
                    norm_rb["updatedAt"] = int(time.time() * 1000)
                    norm_rb = normalize_rulebook(norm_rb)
                    rbs[found_idx] = norm_rb
                    rb_versions_map.setdefault(norm_rb["id"], []).append(make_rulebook_version_snapshot(norm_rb, "publish"))
                    save_local_store()
                    self._send_json({"rulebook": norm_rb})
                    return True
                if method == "DELETE":
                    norm_rb.pop("test_version", None)
                    norm_rb = normalize_rulebook(norm_rb)
                    rbs[found_idx] = norm_rb
                    save_local_store()
                    self._send_json(norm_rb)
                    return True

            # Attach / detach sub-routes
            if sub == "attach" or sub.startswith("attach/"):
                if method == "POST":
                    body = self._read_json(raw_body)
                    otype = body.get("owner_type") or body.get("ownerType") or ""
                    oid = body.get("owner_id") or body.get("ownerId") or ""
                    if not otype:
                        if body.get("character_id") or body.get("characterId"):
                            otype, oid = "character", (body.get("character_id") or body.get("characterId"))
                        elif body.get("persona_id") or body.get("personaId"):
                            otype, oid = "persona", (body.get("persona_id") or body.get("personaId"))
                        elif body.get("conversation_id") or body.get("conversationId"):
                            otype, oid = "conversation", (body.get("conversation_id") or body.get("conversationId"))
                    if otype and oid:
                        rb_atts[f"{otype}:{oid}"] = rb_id
                        if otype == "conversation":
                            _crb_map = LOCAL_STORE.setdefault("conversation_rulebooks", {})
                            c_rb = _crb_map.get(oid)
                            if not isinstance(c_rb, dict):
                                c_rb = {}
                                _crb_map[oid] = c_rb
                            if c_rb.get("rulebook_id") != rb_id:
                                c_rb.pop("snapshot", None)
                            c_rb["rulebook_id"] = rb_id
                            c_rb["enabled"] = True
                        save_local_store()
                    att = normalize_rulebook(found) if found else None
                    self._send_json({"ok": True, "attachment": att})
                    return True
                if method == "DELETE":
                    a_parts = sub.split("/")
                    if len(a_parts) >= 3:
                        rb_atts.pop(f"{a_parts[1]}:{a_parts[2]}", None)
                        if a_parts[1] == "conversation":
                            LOCAL_STORE.setdefault("conversation_rulebooks", {}).pop(a_parts[2], None)
                        save_local_store()
                    self._send_json({"ok": True})
                    return True

            # Clone / report
            if sub == "clone" and method == "POST" and found is not None:
                norm_src = normalize_rulebook(found)
                clone_id = str(uuid.uuid4())
                now_s = int(time.time())
                now_ms = int(time.time() * 1000)
                cloned = dict(norm_src)
                cloned.update({
                    "id": clone_id,
                    "rulebook_id": clone_id,
                    "name": f"{norm_src['name']} (Kopya)",
                    "title": f"{norm_src['name']} (Kopya)",
                    "visibility": "private",
                    "version": 1,
                    "created_at": now_s,
                    "updated_at": now_s,
                    "createdAt": now_ms,
                    "updatedAt": now_ms,
                })
                cloned.pop("test_version", None)
                cloned = normalize_rulebook(cloned)
                rbs.append(cloned)
                rb_versions_map[clone_id] = [make_rulebook_version_snapshot(cloned, "publish")]
                save_local_store()
                self._send_json(cloned, 201)
                return True

            if sub == "report" and method == "POST":
                self._send_json({"ok": True})
                return True

            # Update / save test version on /rulebooks/:id
            if method in ("PUT", "PATCH", "POST"):
                body = self._read_json(raw_body)
                now_s = int(time.time())
                now_ms = int(time.time() * 1000)
                if found is not None:
                    norm_rb = normalize_rulebook(found)
                    if body.get("target") == "test":
                        tv = dict(body)
                        tv.pop("target", None)
                        tv["updated_at"] = now_ms
                        norm_rb["test_version"] = tv
                        rbs[found_idx] = norm_rb
                        save_local_store()
                        self._send_json({"rulebook": norm_rb})
                        return True
                    updated = dict(norm_rb)
                    src_def = body.get("definition") if isinstance(body.get("definition"), dict) else {}
                    for k in ("name", "description", "meters", "combined_rules", "meter_triggers", "tags", "cover_url", "visibility", "definition_visible", "is_nsfw", "cover_is_nsfw"):
                        if k in body:
                            updated[k] = body[k]
                        elif k in src_def:
                            updated[k] = src_def[k]
                    updated["version"] = int(norm_rb.get("version") or 1) + 1
                    updated["updated_at"] = now_s
                    updated["updatedAt"] = now_ms
                    updated.pop("test_version", None)
                    updated = normalize_rulebook(updated)
                    rbs[found_idx] = updated
                    rb_versions_map.setdefault(updated["id"], []).append(make_rulebook_version_snapshot(updated, "publish"))
                    save_local_store()
                    self._send_json({"rulebook": updated, "pending": False, "replayed": False})
                    return True
                raw_rb = dict(body)
                raw_rb.update({"id": rb_id, "rulebook_id": rb_id, "version": 1, "created_at": now_s, "updated_at": now_s, "createdAt": now_ms, "updatedAt": now_ms})
                norm_rb = normalize_rulebook(raw_rb)
                rbs.append(norm_rb)
                rb_versions_map[rb_id] = [make_rulebook_version_snapshot(norm_rb, "publish")]
                save_local_store()
                self._send_json({"rulebook": norm_rb, "pending": False, "replayed": False})
                return True

            if method == "DELETE":
                LOCAL_STORE["rulebooks"] = [r for r in rbs if r.get("id") != rb_id and r.get("rulebook_id") != rb_id]
                for k in list(rb_atts.keys()):
                    if rb_atts[k] == rb_id:
                        del rb_atts[k]
                conv_rbs = LOCAL_STORE.get("conversation_rulebooks") or {}
                for ck in list(conv_rbs.keys()):
                    cv = conv_rbs.get(ck)
                    if isinstance(cv, dict):
                        snap_rb_id = (cv.get("snapshot") or {}).get("rulebook_id") if isinstance(cv.get("snapshot"), dict) else None
                        if cv.get("rulebook_id") == rb_id or snap_rb_id == rb_id:
                            del conv_rbs[ck]
                rb_versions_map.pop(rb_id, None)
                save_local_store()
                self._send_json({"deleted": True})
                return True

            if found is None:
                self._send_json({"error": "Not found"}, 404)
                return True
            norm_rb = normalize_rulebook(found)
            rbs[found_idx] = norm_rb
            save_local_store()
            self._send_json(norm_rb)
            return True

        # Lorebooks CRUD (GET /lorebooks MUST return a plain array; attach/detach/entries/clone/import supported)
        m_lb = re.match(r"^/(?:v[12]/)?lorebooks(?:/([^/?]+))?(?:/(.*))?$", api_path)
        if m_lb:
            lb_id = m_lb.group(1)
            sub = (m_lb.group(2) or "").strip("/")
            lbs = LOCAL_STORE.setdefault("lorebooks", [])
            lb_atts = LOCAL_STORE.setdefault("lorebook_attachments", {})

            if not lb_id:
                if method == "POST":
                    body = self._read_json(raw_body)
                    new_id = str(uuid.uuid4())
                    now = int(time.time())
                    raw_lb = dict(body)
                    raw_lb.update({
                        "id": new_id,
                        "lorebook_id": new_id,
                        "creator_user_id": LOCAL_USER_ID,
                        "creator_username": LOCAL_USER_PROFILE["username"],
                        "created_at": now,
                        "updated_at": now,
                    })
                    norm_lb = normalize_lorebook(raw_lb)
                    lbs.append(norm_lb)
                    save_local_store()
                    self._send_json(norm_lb, 201)
                    return True
                self._send_json([normalize_lorebook(l) for l in lbs])
                return True

            if lb_id == "import" and method == "POST":
                body = self._read_json(raw_body)
                new_id = str(uuid.uuid4())
                now = int(time.time())
                entries = body.get("entries") if isinstance(body.get("entries"), list) else []
                for e in entries:
                    if isinstance(e, dict):
                        e.setdefault("id", str(uuid.uuid4()))
                raw_lb = dict(body)
                raw_lb.update({
                    "id": new_id,
                    "lorebook_id": new_id,
                    "entries": entries,
                    "creator_user_id": LOCAL_USER_ID,
                    "creator_username": LOCAL_USER_PROFILE["username"],
                    "created_at": now,
                    "updated_at": now,
                })
                norm_lb = normalize_lorebook(raw_lb)
                lbs.append(norm_lb)
                save_local_store()
                self._send_json(norm_lb, 201)
                return True

            if lb_id == "suggest_field" and method == "POST":
                self._send_json({"suggestion": ""})
                return True

            found_idx = next((idx for idx, l in enumerate(lbs) if l.get("id") == lb_id or l.get("lorebook_id") == lb_id), None)
            found = lbs[found_idx] if found_idx is not None else None

            if sub == "social-links" and method == "POST":
                body = self._read_json(raw_body)
                with STORE_LOCK:
                    current = next((l for l in LOCAL_STORE["lorebooks"] if (l.get("id") or l.get("lorebook_id")) == lb_id), None)
                    if not current:
                        self._send_json({"error": "Kitap bulunamadı."}, 404)
                        return True
                    book = normalize_lorebook(current)
                    if body.get("before") != book["social_links"]:
                        self._send_json({"error": "Bağlar başka bir ekranda değişti. Şemayı yeniden aç."}, 409)
                        return True
                    try:
                        links = lore_links.clean_links(body.get("links"), book["entries"], strict=True)
                    except ValueError as err:
                        self._send_json({"error": str(err)}, 400)
                        return True
                    current.update(entries=book["entries"], social_links=links, updated_at=int(time.time()))
                    save_local_store()
                    self._send_json(normalize_lorebook(current))
                return True

            # Attach / detach character, group, persona, or conversation (supports multiple Lorebooks)
            if sub == "attach" and method == "POST":
                body = self._read_json(raw_body)
                target_char_id = body.get("characterId") or body.get("character_id") or body.get("groupId") or body.get("group_id")
                target_per_id = body.get("personaId") or body.get("persona_id")
                target_conv_id = body.get("conversationId") or body.get("conversation_id")
                owner_key = (
                    f"character:{target_char_id}" if target_char_id
                    else (f"persona:{target_per_id}" if target_per_id
                    else (f"conversation:{target_conv_id}" if target_conv_id else ""))
                )
                if owner_key:
                    cur_v = lb_atts.get(owner_key)
                    if isinstance(cur_v, list):
                        if lb_id not in cur_v:
                            cur_v.append(lb_id)
                        lb_atts[owner_key] = cur_v
                    elif isinstance(cur_v, str) and cur_v and cur_v != lb_id:
                        lb_atts[owner_key] = [cur_v, lb_id]
                    else:
                        lb_atts[owner_key] = lb_id
                    save_local_store()
                self._send_json({"ok": True, "lorebook_id": lb_id, "character_id": target_char_id, "persona_id": target_per_id, "conversation_id": target_conv_id})
                return True

            if sub.startswith("detach") and method == "DELETE":
                d_parts = sub.split("/")
                if len(d_parts) >= 2:
                    target_id = d_parts[1]
                    for prefix in ("character:", "persona:", "conversation:"):
                        ok_key = f"{prefix}{target_id}"
                        cur_v = lb_atts.get(ok_key)
                        if cur_v == lb_id:
                            lb_atts.pop(ok_key, None)
                            save_local_store()
                        elif isinstance(cur_v, list) and lb_id in cur_v:
                            new_l = [x for x in cur_v if x != lb_id]
                            if new_l:
                                lb_atts[ok_key] = new_l[0] if len(new_l) == 1 else new_l
                            else:
                                lb_atts.pop(ok_key, None)
                            save_local_store()
                self._send_json({"ok": True})
                return True

            if sub == "clone" and method == "POST" and found is not None:
                norm_src = normalize_lorebook(found)
                clone_id = str(uuid.uuid4())
                now = int(time.time())
                cloned = dict(norm_src)
                cloned.update({
                    "id": clone_id,
                    "lorebook_id": clone_id,
                    "name": f"{norm_src['name']} (Kopya)",
                    "visibility": "private",
                    **lore_links.clone_entries(norm_src),
                    "created_at": now,
                    "updated_at": now,
                })
                cloned = normalize_lorebook(cloned)
                lbs.append(cloned)
                save_local_store()
                self._send_json(cloned, 201)
                return True

            if sub == "report" and method == "POST":
                self._send_json({"ok": True})
                return True

            # Entries CRUD: /lorebooks/:id/entries and /lorebooks/:id/entries/:entryId
            if (sub == "entries" or sub.startswith("entries/")) and found is not None:
                entries = found["entries"] = normalize_lorebook(found)["entries"]
                e_parts = sub.split("/")
                entry_id = e_parts[1] if len(e_parts) >= 2 else None
                if not entry_id:
                    if method == "POST":
                        entry = self._read_json(raw_body)
                        entry.setdefault("id", str(uuid.uuid4()))
                        entries.append(entry)
                        found["num_entries"] = len(entries)
                        found["updated_at"] = int(time.time())
                        save_local_store()
                        self._send_json(entry, 201)
                        return True
                    self._send_json(entries)
                    return True
                e_idx = next((idx for idx, e in enumerate(entries) if e.get("id") == entry_id), None)
                if method in ("PATCH", "PUT") and e_idx is not None:
                    patch = self._read_json(raw_body)
                    entries[e_idx].update({k: v for k, v in patch.items() if v is not None})
                    found["updated_at"] = int(time.time())
                    save_local_store()
                    self._send_json(entries[e_idx])
                    return True
                if method == "DELETE":
                    found["entries"] = [e for e in entries if e.get("id") != entry_id]
                    found["social_links"] = lore_links.clean_links(found.get("social_links", []), found["entries"])
                    found["num_entries"] = len(found["entries"])
                    found["updated_at"] = int(time.time())
                    save_local_store()
                    self._send_json({"deleted": True})
                    return True
                self._send_json(entries[e_idx] if e_idx is not None else {})
                return True

            if method in ("PUT", "PATCH") and not sub:
                body = self._read_json(raw_body)
                if found is not None:
                    # A stale book editor must not overwrite links saved in the separate map.
                    found.update({k: v for k, v in body.items() if v is not None and k != "social_links"})
                    found["updated_at"] = int(time.time())
                    norm_lb = normalize_lorebook(found)
                    lbs[found_idx] = norm_lb
                    save_local_store()
                    self._send_json(norm_lb)
                    return True

            if method == "DELETE" and not sub:
                LOCAL_STORE["lorebooks"] = [l for l in lbs if l.get("id") != lb_id and l.get("lorebook_id") != lb_id]
                for k in list(lb_atts.keys()):
                    v = lb_atts[k]
                    if v == lb_id:
                        del lb_atts[k]
                    elif isinstance(v, list) and lb_id in v:
                        nl = [x for x in v if x != lb_id]
                        if nl:
                            lb_atts[k] = nl[0] if len(nl) == 1 else nl
                        else:
                            del lb_atts[k]
                save_local_store()
                self._send_json({"deleted": True})
                return True

            if found is None:
                self._send_json({"error": "Not found"}, 404)
                return True
            norm_lb = normalize_lorebook(found)
            lbs[found_idx] = norm_lb
            self._send_json(norm_lb)
            return True

        # Main Chat Generation Endpoint (POST /v2/chat: AI Horde · Console Groq · OpenRouter)
        if re.match(r"^/(?:v[123]/)?chat/?$", api_path) and method == "POST":
            body = self._read_json(raw_body)
            char_id = body.get("character_id") or ""
            conv_id_req = body.get("conversation_id") or ""
            user_persona_id = (
                body.get("user_persona_id")
                or body.get("userPersonaId")
                or body.get("persona_id")
                or body.get("personaId")
                or ""
            )
            user_text = body.get("message") or ""
            autopilot = bool(body.get("autopilot", False))
            continue_chat = bool(body.get("continue_chat", False))
            story_mode = bool(body.get("story_mode", False))
            prev_id_req = body.get("prev_id") or ""
            regen_msg_id = body.get("regenerate_message_id") or ""
            regenerate_flag = bool(body.get("regenerate", False))
            alt_message_id = body.get("alt_message_id") or ""
            inference_model = body.get("inference_model") or "default"
            inference_settings = body.get("inference_settings") or {}
            language = body.get("language") or "tr"
            image_key = body.get("image_key") or ""
            sub_character_id = body.get("sub_character_id") or ""

            if conv_id_req and conv_id_req != "new":
                conv = get_conversation_by_id(conv_id_req) or get_or_create_conversation(char_id, conv_id_req)
            elif char_id and (not conv_id_req or conv_id_req == "new"):
                conv = create_new_conversation(char_id, user_persona_id=user_persona_id, mode="story" if story_mode else "chat")
            else:
                conv = get_or_create_conversation(char_id)

            if not char_id:
                char_id = conv.get("character_id") or ""
            ch = enrich_character(find_char(char_id)) or {"id": char_id, "name": "Karakter"}
            if user_persona_id:
                conv["user_persona_id"] = user_persona_id
            persona = find_persona(conv.get("user_persona_id") or user_persona_id)

            # Determine sub-character for group chats
            sub_char = None
            if sub_character_id and isinstance(ch.get("sub_characters"), list):
                sub_char = next((sc for sc in ch["sub_characters"] if isinstance(sc, dict) and sc.get("id") == sub_character_id), None)

            # Resolve prev_id from regenerate_message_id if frontend omitted prev_id
            if not prev_id_req and regen_msg_id:
                r_target = next((m for m in conv["messages"] if m.get("id") == regen_msg_id), None)
                if r_target and r_target.get("prev_id"):
                    prev_id_req = r_target["prev_id"]

            # Keep siblings intact until the selected reply has been generated successfully.
            if alt_message_id and not _has_bot(conv, alt_message_id):
                self._send_json({"error": "Seçilen yanıt artık yok."}, 409)
                return True

            # IMPORTANT: SpicyChat sends BOTH `continue_chat: true` AND `prev_id: <user_msg_id>` when regenerating a bot reply!
            # Explicit regeneration flags or a user parent take priority over continue_chat.
            if autopilot:
                chat_mode = "autopilot"
            elif (continue_chat and not user_text.strip() and not image_key and not regenerate_flag
                  and not regen_msg_id and prev_id_req and _has_bot(conv, prev_id_req)):
                # Some clients send the active bot ID on Continue. A user parent still denotes a swipe.
                chat_mode = "continue"
            elif (prev_id_req or regenerate_flag) and not user_text and not image_key:
                chat_mode = "regenerate"
                if not prev_id_req and conv.get("messages"):
                    last_bot = next((m for m in reversed(conv["messages"]) if m.get("role") == "bot"), None)
                    if last_bot and last_bot.get("prev_id"):
                        prev_id_req = last_bot["prev_id"]
            elif continue_chat and not user_text.strip() and not image_key:
                chat_mode = "continue"
            else:
                chat_mode = "normal"

            if chat_mode == "regenerate" and prev_id_req:
                history_msgs = build_linear_history(conv["messages"], stop_at_id=prev_id_req)
            else:
                history_msgs = build_linear_history(conv["messages"], chosen_alt_id=alt_message_id)

            if conv.get("studio") and chat_mode in ("normal", "continue"):
                try:
                    out = studio.dispatch({
                        "op": "send",
                        "mode": "continue" if chat_mode == "continue" else "chat",
                        "id": conv["conversation_id"],
                        "rev": conv["studio"]["rev"],
                        "message": user_text,
                        "image_key": image_key,
                    })
                    fresh = get_conversation_by_id(out["id"])
                    self._send_json({"message": fresh["messages"][-1], "capped_message_id": None})
                except studio.Problem as err:
                    self._send_json({"error": str(err), "message": str(err), "errorCode": "INFERENCE_REQUEST_ERROR_GENERATE_MESSAGE"}, 400)
                return True

            # Collect ALL attached Lorebooks (character + active/all group sub_characters + persona + conversation)
            attached_lbs = []
            seen_lb_ids = set()
            all_lbs_store = LOCAL_STORE.get("lorebooks") or []
            lb_sources = list(ch.get("lorebooks") or [])
            if isinstance(sub_char, dict):
                lb_sources.extend(sub_char.get("lorebooks") or [])
            for sc_item in (ch.get("sub_characters") or []):
                if isinstance(sc_item, dict):
                    lb_sources.extend(sc_item.get("lorebooks") or [])
            if isinstance(persona, dict):
                lb_sources.extend(persona.get("lorebooks") or [])
            conv_lb_ids = _resolve_attached_lorebook_ids(f"conversation:{conv['conversation_id']}", conv)
            for clid in conv_lb_ids:
                cl_obj = next((l for l in all_lbs_store if l.get("id") == clid or l.get("lorebook_id") == clid), None)
                if cl_obj:
                    lb_sources.append(normalize_lorebook(cl_obj))
            for src in lb_sources:
                if isinstance(src, dict) and src.get("id") and src.get("id") not in seen_lb_ids:
                    seen_lb_ids.add(src.get("id"))
                    attached_lbs.append(src)

            # Resolve active Rulebook and state snapshot (and merge any newly added/initialized meters)
            norm_rb, rb_hud, conv_rb_settings = resolve_active_rulebook(ch, persona, conv["conversation_id"], sub_ch_obj=sub_char)
            current_snap = None
            if norm_rb and rb_hud:
                init_state = rb_hud["initial_state"]
                # A regenerated answer starts at its parent. A committed swipe starts
                # at the selected answer, even when another swipe was edited last.
                tail = next((m for m in reversed(history_msgs) if m.get("role") == "bot"), {})
                current_snap, _ = _resolve_live_rulebook_snapshot(
                    {"messages": history_msgs}, norm_rb, rb_hud,
                    {} if chat_mode == "regenerate" else conv_rb_settings, tail.get("id", "")
                )
                # Sync version, prune removed meters, merge newly added meters, and backfill clock.minute_of_day
                current_snap["version"] = int(norm_rb.get("version") or 1)
                snap_meters = current_snap.setdefault("meters", {})
                init_meters = init_state.get("meters") or {}
                for stale_k in [k for k in list(snap_meters.keys()) if k not in init_meters]:
                    snap_meters.pop(stale_k, None)
                for mid_k, init_val in init_meters.items():
                    if mid_k not in snap_meters:
                        snap_meters[mid_k] = copy.deepcopy(init_val)
                    elif (
                        isinstance(init_val, dict)
                        and init_val.get("items")
                        and isinstance(snap_meters.get(mid_k), dict)
                        and not snap_meters[mid_k].get("items")
                        and not snap_meters[mid_k].get("_user_modified")
                        and int(current_snap.get("_turn_index") or 0) <= 2
                    ):
                        snap_meters[mid_k] = copy.deepcopy(init_val)
                if "clock" in init_state:
                    if "clock" not in current_snap or not isinstance(current_snap.get("clock"), dict):
                        current_snap["clock"] = copy.deepcopy(init_state["clock"])
                    elif "minute_of_day" not in current_snap["clock"]:
                        _cdt = lmstudio_bridge._parse_clock_dt(current_snap["clock"].get("at") or init_state["clock"].get("at"))
                        current_snap["clock"]["minute_of_day"] = _cdt.hour * 60 + _cdt.minute

            raw_conv_memories = (LOCAL_STORE.get("conversation_memories") or {}).get(conv["conversation_id"]) or []
            active_msg_ids = {str(m.get("id")) for m in (history_msgs or []) if isinstance(m, dict) and m.get("id")}
            all_conv_msg_ids = {str(m.get("id")) for m in (conv.get("messages") or []) if isinstance(m, dict) and m.get("id")}
            # Meirchat 2.0: filter out auto-memories tied to rejected swipe/alternative siblings!
            conv_memories = MemoryV2Engine.filter_active_branch_memories(
                raw_conv_memories, active_msg_ids=active_msg_ids, conv_all_msg_ids=all_conv_msg_ids
            )
            conv_summary = (LOCAL_STORE.get("conversation_summaries") or {}).get(conv["conversation_id"]) or ""
            scene_note = ""
            if conv.get("studio"):
                scene = conv["studio"]
                sw = scene["live"]
                history_msgs = [m for m in history_msgs if sw["speaker"] in m.get("witnesses", [sw["people"][0]["id"]])]
                scene_note, conv_memories = studio.context(sw, scene)
                if len(sw["people"]) > 1:
                    conv_summary = ""
                attached_lbs = [normalize_lorebook(x) for x in all_lbs_store if x.get("id") in sw["lbs"]]
                attached_lbs.append({"name": "Sahne defteri", "entries": studio.visible_lore(sw)})
            rb_is_frozen = bool(isinstance(conv_rb_settings, dict) and conv_rb_settings.get("frozen") is True)
            cur_psych_state = copy.deepcopy((LOCAL_STORE.get("conversation_psych") or {}).get(conv["conversation_id"]) or {})
            psych_edit_before = cur_psych_state.get("manual_updated_at")
            cur_world_state = copy.deepcopy((LOCAL_STORE.get("conversation_world") or {}).get(conv["conversation_id"]) or {})
            cur_rb_history = copy.deepcopy((LOCAL_STORE.get("conversation_rb_history") or {}).get(conv["conversation_id"]) or [])

            # If regenerating/swiping, restore psych & world snapshots from the parent linear history tail
            # UNLESS the user just manually adjusted psychology sliders in the iPhone!
            if chat_mode == "regenerate" and history_msgs:
                prior_psych = [m.get("psych_snapshot") for m in history_msgs if isinstance(m, dict) and m.get("role") == "bot" and isinstance(m.get("psych_snapshot"), dict)]
                if prior_psych:
                    man_ts = int(cur_psych_state.get("manual_updated_at") or 0)
                    prior_ts = int(prior_psych[-1].get("updated_at") or 0)
                    if man_ts <= prior_ts:
                        cur_psych_state = copy.deepcopy(prior_psych[-1])
                prior_world = [m.get("world_snapshot") for m in history_msgs if isinstance(m, dict) and m.get("role") == "bot" and isinstance(m.get("world_snapshot"), dict)]
                if prior_world:
                    cur_world_state = copy.deepcopy(prior_world[-1])

            if not conv.get("studio") and not phone_os.location_meter(norm_rb):
                tail = next((m for m in reversed(history_msgs) if m.get("role") == "bot"), None)
                cur_world_state = _branch_location(cur_world_state, tail)
            cur_world_state = _world_view(cur_world_state, norm_rb, current_snap)
            phone_call_ctx = phone_os.format_recent_calls_context(
                (LOCAL_STORE.get("conversation_phone") or {}).get(conv["conversation_id"])
            )

            current_phone = (LOCAL_STORE.get("conversation_phone") or {}).get(conv["conversation_id"])
            transactions_before = list((current_phone or {}).get("bank", {}).get("transactions", []))
            creator_before = ((current_phone or {}).get("onlyfans") or {}).get("rev")
            if creator_before:
                phone_call_ctx = (phone_call_ctx + "\n" + onlyfans.context(current_phone)).strip()
            dating_before = dating.context(current_phone, user_text, history_msgs)
            if dating_before:
                phone_call_ctx = (phone_call_ctx + "\n" + dating_before).strip()
            uber_before = uber.context(current_phone)
            if uber_before:
                phone_call_ctx = (phone_call_ctx + "\n" + uber_before).strip()
            air_before = meirair.context(current_phone)
            if air_before:
                phone_call_ctx = (phone_call_ctx + "\n" + air_before).strip()
            hotsecret_before = hotsecret.context(current_phone)
            if hotsecret_before:
                phone_call_ctx = (phone_call_ctx + "\n" + hotsecret_before).strip()
            nightlife_before = nightlife_apps.context(current_phone)
            if nightlife_before:
                phone_call_ctx = (phone_call_ctx + "\n" + nightlife_before).strip()
            assets_before = phone_os.story_assets(current_phone, norm_rb, current_snap)
            if assets_before:
                phone_call_ctx = (phone_call_ctx + "\n" + assets_before).strip()
            rb_clk_at = str((current_snap.get("clock") or {}).get("at") or "") if isinstance(current_snap, dict) else ""
            ag_date = (rb_clk_at[:10] if rb_clk_at else "") or str((cur_world_state or {}).get("date") or "")[:10]
            ag_time = (rb_clk_at[11:16] if "T" in rb_clk_at else "") or str((cur_world_state or {}).get("time") or "")[:5]
            agenda_before = phone_os.format_agenda_context(current_phone, ag_date, ag_time)
            if agenda_before:
                phone_call_ctx = (phone_call_ctx + "\n" + agenda_before).strip()

            # A phone or HUD edit can finish while the model is still generating.
            settings_before = copy.deepcopy(conv_rb_settings)
            world_before = copy.deepcopy((LOCAL_STORE.get("conversation_world") or {}).get(conv["conversation_id"]))
            gen = LMS_BRIDGE.generate_chat_reply(
                character=ch,
                persona=persona,
                history_messages=history_msgs,
                user_message=user_text,
                lorebooks=attached_lbs,
                rulebook_norm=norm_rb,
                rulebook_snapshot=current_snap,
                memories=conv_memories,
                rolling_summary=conv_summary,
                mode=chat_mode,
                story_mode=story_mode,
                language=language,
                inference_model=inference_model,
                inference_settings=inference_settings,
                image_key=image_key,
                sub_character=sub_char,
                rulebook_frozen=rb_is_frozen,
                psych_state=cur_psych_state,
                world_state=cur_world_state,
                rb_history=cur_rb_history,
                scene_context=scene_note,
                phone_context=phone_call_ctx,
            )

            if not gen.get("ok"):
                err_txt = gen.get("error") or "Yapay zeka yanit uretirken hata olustu."
                self._send_json(
                    {
                        "error": err_txt,
                        "message": err_txt,
                        "errorCode": "INFERENCE_REQUEST_ERROR_GENERATE_MESSAGE",
                    },
                    500,
                )
                return True

            now_ms = int(time.time() * 1000)
            now_iso = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())

            if chat_mode == "autopilot":
                self._send_json({
                    "message": {
                        "id": f"msg-auto-{uuid.uuid4()}",
                        "conversation_id": conv["conversation_id"],
                        "character_id": char_id,
                        "role": "user",
                        "content": gen["content"],
                        "createdAt": now_ms,
                        "created_at": now_iso,
                    }
                })
                return True

            latest_settings = (LOCAL_STORE.get("conversation_rulebooks") or {}).get(conv["conversation_id"]) or {}
            latest_world = (LOCAL_STORE.get("conversation_world") or {}).get(conv["conversation_id"])
            live_phone = (LOCAL_STORE.get("conversation_phone") or {}).get(conv["conversation_id"])
            if (latest_settings != (settings_before or {}) or latest_world != world_before
                    or (LOCAL_STORE.get("conversation_psych", {}).get(conv["conversation_id"]) or {}).get("manual_updated_at") != psych_edit_before
                    or ((live_phone or {}).get("onlyfans") or {}).get("rev") != creator_before
                    or dating.context(live_phone, user_text, history_msgs) != dating_before
                    or (live_phone or {}).get("bank", {}).get("transactions", []) != transactions_before):
                self._send_json({"error": "Yanıt hazırlanırken telefon, Rulebook veya dünya değişti. Tekrar deneyin.",
                                 "errorCode": "RULEBOOK_STATE_CHANGED"}, 409)
                return True

            # If user committed an alternative reply (sending a new message after swiping), prune superseded siblings
            if alt_message_id:
                chosen = next((m for m in conv["messages"] if m.get("id") == alt_message_id), None)
                if chosen and chosen.get("prev_id"):
                    cp = chosen["prev_id"]
                    chosen["is_alternative"] = False
                    conv["messages"] = [
                        m for m in conv["messages"]
                        if not (m.get("role") == "bot" and m.get("prev_id") == cp and m.get("id") != alt_message_id)
                    ]

            for m_old in conv["messages"]:
                m_old["is_last_id"] = False

            if chat_mode == "normal":
                parent_tail = history_msgs[-1]["id"] if history_msgs else ""
                user_msg_id = f"msg-{uuid.uuid4()}"
                user_msg = {
                    "id": user_msg_id,
                    "conversation_id": conv["conversation_id"],
                    "character_id": char_id,
                    "role": "user",
                    "content": user_text,
                    "prev_id": parent_tail,
                    "is_last_id": False,
                    "createdAt": now_ms,
                    "created_at": now_iso,
                }
                if image_key:
                    fname_img = os.path.basename(str(image_key).split("?", 1)[0])
                    user_msg["image_url"] = f"https://cdn.nd-api.com/_local/uploads/{fname_img}"
                    if gen.get("image_description"):
                        user_msg["image_description"] = gen["image_description"]
                conv["messages"].append(user_msg)
                parent_id = user_msg_id
            elif chat_mode == "regenerate":
                parent_id = prev_id_req or (history_msgs[-1]["id"] if history_msgs else "")
                # Mark previous sibling bot reply(ies) sharing parent_id as alternatives so SpicyChat collapses them into swipe (< 1/2 >)
                # and never stacks old messages above the new reply on reload!
                for m_sib in conv["messages"]:
                    if m_sib.get("role") == "bot" and parent_id and m_sib.get("prev_id") == parent_id:
                        m_sib["is_alternative"] = True
            else:
                parent_id = history_msgs[-1]["id"] if history_msgs else ""

            bot_msg = {
                "id": f"msg-{uuid.uuid4()}",
                "conversation_id": conv["conversation_id"],
                "character_id": sub_character_id or char_id,
                "role": "bot",
                "content": gen["content"],
                "prev_id": parent_id,
                "is_alternative": False,
                "is_last_id": True,
                "createdAt": now_ms + 1,
                "created_at": now_iso,
                "model": gen.get("model") or "",
            }
            if gen.get("lorebook_report"):
                bot_msg["lorebook_report"] = gen["lorebook_report"]
            if chat_mode in ("normal", "continue") and not conv.get("studio") and not rb_is_frozen:
                market_world = gen.get("world_state") or cur_world_state
                if phone_os.market_open(market_world) and (live_phone or phone_os.find_all_money_meters(norm_rb)):
                    portfolio = phone_os.get_or_init_phone(LOCAL_STORE, conv["conversation_id"])
                    phone_os.settle_market(portfolio, norm_rb, gen.get("rulebook_snapshot"), market_world, bot_msg["id"])
            if gen.get("rulebook_snapshot"):
                bot_msg["rulebook"] = gen["rulebook_snapshot"]
                conv_rb_store = LOCAL_STORE.setdefault("conversation_rulebooks", {})
                c_set = conv_rb_store.get(conv["conversation_id"])
                if not isinstance(c_set, dict):
                    c_set = {}
                    conv_rb_store[conv["conversation_id"]] = c_set
                c_set["snapshot"] = copy.deepcopy(gen["rulebook_snapshot"])
            if isinstance(gen.get("rb_history"), list) and gen.get("rb_history"):
                latest_tx = gen["rb_history"][-1]
                if latest_tx.get("id") and not any(tx.get("id") == latest_tx["id"] for tx in cur_rb_history):
                    latest_tx["msg_id"] = bot_msg["id"]
                LOCAL_STORE.setdefault("conversation_rb_history", {})[conv["conversation_id"]] = gen["rb_history"]
            if isinstance(gen.get("psych_state"), dict) and gen["psych_state"].get("characters"):
                bot_msg["psych_snapshot"] = copy.deepcopy(gen["psych_state"])
                LOCAL_STORE.setdefault("conversation_psych", {})[conv["conversation_id"]] = gen["psych_state"]
            if isinstance(gen.get("world_state"), dict) and gen["world_state"].get("time"):
                gen["world_state"] = _world_view(gen["world_state"], norm_rb, bot_msg.get("rulebook"))
                bot_msg["world_snapshot"] = copy.deepcopy(gen["world_state"])
                LOCAL_STORE.setdefault("conversation_world", {})[conv["conversation_id"]] = gen["world_state"]

            if conv.get("studio"):
                scene = conv["studio"]
                sw = scene["live"]
                bot_msg.update(witnesses=[sw["speaker"]], speaker=studio.npc(sw)["name"], scene_at=sw["at"])
                scene["rev"] += 1
                if sw.get("primary"):
                    bot_msg["rulebook"] = copy.deepcopy(sw["books"][sw["primary"]])
                studio.capture(conv, bot_msg["id"])
                studio.sync(LOCAL_STORE, conv)

            if chat_mode in ("normal", "continue") and live_phone and live_phone.get("onlyfans"):
                onlyfans.advance(live_phone, _phone_world(conv, norm_rb, bot_msg.get("rulebook")), bot_msg["id"])
            conv["messages"].append(bot_msg)
            if chat_mode in ("normal", "continue") and (live_phone or {}).get("bank", {}).get("credit") and not rb_is_frozen:
                card_snap = bot_msg.get("rulebook") or current_snap
                phone_credit.collect(LOCAL_STORE, conv, live_phone, norm_rb, card_snap,
                                     _phone_world(conv, norm_rb, card_snap).get("date"), bot_msg["id"])
            conv["updatedAt"] = now_ms + 1
            if char_id:
                LOCAL_STORE.setdefault("latest_conv_by_char", {})[char_id] = conv["conversation_id"]

            # Immediately persist any pivotal inline memories emitted by the LLM (<memory_add>) linked to bot_msg["id"]!
            if chat_mode in ("normal", "continue", "regenerate") and gen.get("new_memories"):
                convo_mems = _ensure_conv_memories_list(conv["conversation_id"])
                visible = list(conv_memories)
                added_inline = 0
                for im in gen["new_memories"]:
                    if not isinstance(im, dict):
                        continue
                    itxt = str(im.get("text") or "").strip()[:320]
                    if not itxt:
                        continue
                    if im.get("npc_name"):
                        if any(m.get("content") == itxt and m.get("npc_name") == im["npc_name"] for m in visible):
                            continue
                    elif LMS_BRIDGE._is_duplicate_memory(itxt, visible):
                        continue
                    iowners = [str(o).strip() for o in (im.get("owners") or []) if str(o).strip()]
                    if not iowners:
                        iowners = [x for x in [str((persona or {}).get("name") or "").strip(), str(ch.get("name") or "").strip()] if x]
                    stale_ids = set(MemoryV2Engine.find_contradicted_auto_memory_ids(
                        itxt, iowners, [m for m in visible if not m.get("npc_name")]))
                    if stale_ids:
                        convo_mems[:] = [cm for cm in convo_mems if cm.get("id") not in stale_ids]
                    cat_v2 = MemoryV2Engine.classify_category(itxt, im.get("category") or "")
                    convo_mems.append({
                        "id": f"mem-{uuid.uuid4()}",
                        "conversation_id": conv["conversation_id"],
                        "content": itxt,
                        "npc_name": im.get("npc_name", ""),
                        "category": cat_v2,
                        "known_by": list(iowners[:5]),
                        "source_message_id": bot_msg["id"],
                        "is_pinned": False,
                        "memory_type": "auto",
                        "owners": iowners[:5],
                        "rating": None,
                        "reason": None,
                        "corrected": False,
                        "createdAt": now_ms + 2 + added_inline,
                        "is_last_id": False,
                    })
                    visible.append(convo_mems[-1])
                    added_inline += 1
                if added_inline:
                    LMS_BRIDGE._log(f"Anlik otomatik hafiza: {added_inline} onemli olay kaydedildi ({conv['conversation_id'][:16]}).")

            raw_ch = find_char(char_id)
            if isinstance(raw_ch, dict):
                raw_ch["num_messages"] = int(raw_ch.get("num_messages") or 0) + 1
            save_local_store()

            # Trigger non-blocking background auto-memory extraction & rolling summary
            if chat_mode in ("normal", "continue"):
                try:
                    full_lin = build_linear_history(conv["messages"])
                    LMS_BRIDGE.schedule_auto_memory_and_summary(
                        conv_id=conv["conversation_id"],
                        char_name=ch.get("name") or "Karakter",
                        user_name=(persona or {}).get("name") or "Kullanici",
                        all_linear_messages=full_lin,
                        trimmed_messages=gen.get("trimmed_messages") or [],
                        language=language,
                    )
                except Exception:
                    pass

            self._send_json({"message": bot_msg, "capped_message_id": None})
            return True

        # Message get / edit / rating (GET/PATCH /messages/:id, POST /messages/:id/label)
        m_single_msg = re.match(r"^/(?:v[12]/)?messages/([^/?]+)(?:/(label))?/?$", api_path)
        if m_single_msg:
            msg_id = urllib.parse.unquote(m_single_msg.group(1))
            sub_act = m_single_msg.group(2) or ""
            target_msg = None
            for cdata in (LOCAL_STORE.get("conversations") or {}).values():
                if not isinstance(cdata, dict):
                    continue
                for m_item in (cdata.get("messages") or []):
                    if m_item.get("id") == msg_id:
                        target_msg = m_item
                        break
                if target_msg:
                    break
            if sub_act == "label" and method == "POST":
                body = self._read_json(raw_body)
                if target_msg is not None:
                    target_msg["rating"] = body.get("label")
                    save_local_store()
                self._send_json({"ok": True, "message_id": msg_id, "label": body.get("label")})
                return True
            if method in ("PATCH", "PUT"):
                body = self._read_json(raw_body)
                if target_msg is None:
                    self._send_json({"error": "Message not found", "errorCode": "MESSAGE_NOT_FOUND_UPDATE_MESSAGE"}, 404)
                    return True
                if "content" in body:
                    target_msg["content"] = body["content"]
                    target_msg["updatedAt"] = int(time.time() * 1000)
                    save_local_store()
                self._send_json(target_msg)
                return True
            if target_msg is not None:
                self._send_json(target_msg)
                return True
            self._send_json({"error": "Message not found"}, 404)
            return True

        def serialize_conversation_summary(cdata, ch_raw):
            ch_enr = enrich_character(ch_raw) if isinstance(ch_raw, dict) else None
            msgs = cdata.get("messages") or []
            last_msg = msgs[-1] if msgs else None
            updated_ms = int(
                (last_msg.get("createdAt") if isinstance(last_msg, dict) and last_msg.get("createdAt") else None)
                or cdata.get("updatedAt")
                or cdata.get("createdAt")
                or int(time.time() * 1000)
            )
            cid_val = cdata.get("character_id") or (ch_enr.get("id") if ch_enr else "")
            return {
                "id": cdata["conversation_id"],
                "conversation_id": cdata["conversation_id"],
                "character_id": cid_val,
                "character": ch_enr,
                "label": cdata.get("label") or (ch_enr.get("name") if ch_enr else "Sohbet"),
                "mode": cdata.get("mode") or "chat",
                "user_persona_id": cdata.get("user_persona_id") or "",
                "message_count": len(msgs),
                "num_messages": len(msgs),
                "last_message_id": last_msg.get("id") if isinstance(last_msg, dict) else "",
                "last_text_message": {
                    "id": last_msg.get("id") or "",
                    "content": last_msg.get("content") or "",
                    "createdAt": last_msg.get("createdAt") or updated_ms,
                    "role": last_msg.get("role") or "bot",
                } if isinstance(last_msg, dict) else None,
                "updated_at": updated_ms,
                "created_at": cdata.get("createdAt") or updated_ms,
                "is_last_id": False,
            }

        def sort_conversations(items, sort_param):
            sp = (sort_param or "latest").lower()
            if sp == "oldest":
                items.sort(key=lambda x: x.get("updated_at") or 0)
            elif sp in ("most_messages", "mostmessages"):
                items.sort(key=lambda x: (x.get("message_count") or 0, x.get("updated_at") or 0), reverse=True)
            else:
                items.sort(key=lambda x: x.get("updated_at") or 0, reverse=True)
            return items

        # Character conversations list (GET -> plain array for View Saved Chats) & create (POST)
        m_char_conv = re.match(r"^/(?:v[12]/)?characters/([0-9a-f-]{36})/conversations/?$", api_path)
        if m_char_conv:
            char_id = m_char_conv.group(1)
            ch = enrich_character(find_char(char_id))
            if method == "POST":
                body = self._read_json(raw_body)
                req_pid_nc = (
                    body.get("user_persona_id")
                    or body.get("userPersonaId")
                    or body.get("persona_id")
                    or body.get("personaId")
                )
                conv = create_new_conversation(
                    char_id,
                    user_persona_id=req_pid_nc,
                    mode=body.get("mode") or "chat",
                    custom_messages=body.get("messages"),
                )
                conv["started_new"] = True
                persona_nc = find_persona(conv.get("user_persona_id") or req_pid_nc)
                if not conv.get("user_persona_id") and isinstance(persona_nc, dict) and persona_nc.get("id"):
                    conv["user_persona_id"] = persona_nc["id"]
                norm_rb_nc, rb_hud_nc, _ = resolve_active_rulebook(ch, persona_nc, conv["conversation_id"])
                if norm_rb_nc and rb_hud_nc and conv.get("messages"):
                    first_m = conv["messages"][0]
                    if first_m.get("role") == "bot" and not isinstance(first_m.get("rulebook"), dict):
                        first_m["rulebook"] = copy.deepcopy(rb_hud_nc["initial_state"])
                save_local_store()
                resp_nc = {
                    "id": conv["conversation_id"],
                    "conversation_id": conv["conversation_id"],
                    "character_id": char_id,
                    "user_persona_id": conv.get("user_persona_id") or "",
                    "userPersona": persona_nc,
                    "character": ch,
                    "messages": conv["messages"],
                }
                if norm_rb_nc and rb_hud_nc:
                    resp_nc["rulebook"] = {"rulebook_id": norm_rb_nc["id"]}
                    resp_nc["rulebook_hud"] = rb_hud_nc
                self._send_json(resp_nc)
                return True
            qs = urllib.parse.parse_qs(parsed.query)
            if (qs.get("last_id") or [""])[0]:
                self._send_json([])
                return True
            char_convs = []
            seen_cids = set()
            for key_c, cdata in (LOCAL_STORE.get("conversations") or {}).items():
                if not isinstance(cdata, dict) or not (has_chat_history(cdata) or cdata.get("started_new")):
                    continue
                if cdata.get("character_id") == char_id or key_c == char_id:
                    cvid = cdata.get("conversation_id")
                    if cvid and cvid not in seen_cids:
                        seen_cids.add(cvid)
                        char_convs.append(serialize_conversation_summary(cdata, ch))
            sort_conversations(char_convs, (qs.get("sort") or ["latest"])[0])
            self._send_json(char_convs)
            return True

        # Character messages (chat open: prompt Choose Persona when chatbot has NO chat history!)
        m_msg = re.match(r"^/(?:v[12]/)?characters/([0-9a-f-]{36})/messages(?:/([^/?]+))?", api_path)
        if m_msg:
            char_id = m_msg.group(1)
            req_conv_id = urllib.parse.unquote(m_msg.group(2)) if m_msg.group(2) else None
            ch = enrich_character(find_char(char_id))
            conv = None
            if req_conv_id and req_conv_id != "new":
                conv = get_conversation_by_id(req_conv_id) or get_or_create_conversation(char_id, conv_id=req_conv_id)
            elif not req_conv_id:
                conv = find_existing_conversation_for_char(char_id)

            if req_conv_id == "new" or conv is None:
                now_ms = int(time.time() * 1000)
                persona_def = find_persona(None)
                resp_msg = {
                    "conversation_id": "",
                    "messages": [],
                    "character": ch,
                    "userPersona": None,
                    "mode": "chat",
                    "label": (ch or {}).get("name") or "Yeni Sohbet",
                    "createdAt": now_ms,
                    "num_messages": 0,
                    "semantic_memory": {"version": 2},
                }
                norm_rb, rb_hud, c_set = resolve_active_rulebook(ch, persona_def, "")
                if norm_rb and rb_hud:
                    resp_msg["rulebook"] = {"rulebook_id": norm_rb["id"]}
                    resp_msg["rulebook_hud"] = rb_hud
                self._send_json(resp_msg)
                return True

            persona = find_persona(conv.get("user_persona_id"))
            resp_msg = {
                "conversation_id": conv["conversation_id"],
                "messages": conv["messages"],
                "character": ch,
                "userPersona": persona,
                "mode": conv.get("mode") or "chat",
                "label": conv.get("label") or (ch.get("name") if isinstance(ch, dict) else ""),
                "createdAt": conv.get("createdAt") or int(time.time() * 1000),
                "num_messages": len(conv.get("messages") or []),
                "semantic_memory": {"version": 2},
            }
            norm_rb, rb_hud, c_set = resolve_active_rulebook(ch, persona, conv["conversation_id"])
            if norm_rb and rb_hud:
                # Ensure greeting message has initial snapshot and existing bot snapshots carry clock.minute_of_day
                msgs_list = conv.get("messages") or []
                if msgs_list and msgs_list[0].get("role") == "bot" and not isinstance(msgs_list[0].get("rulebook"), dict):
                    msgs_list[0]["rulebook"] = copy.deepcopy(rb_hud["initial_state"])
                for _mm in msgs_list:
                    _mrb = _mm.get("rulebook") if isinstance(_mm, dict) else None
                    if isinstance(_mrb, dict) and isinstance(_mrb.get("clock"), dict) and "minute_of_day" not in _mrb["clock"]:
                        _dt_fix = lmstudio_bridge._parse_clock_dt(_mrb["clock"].get("at"))
                        _mrb["clock"]["minute_of_day"] = _dt_fix.hour * 60 + _dt_fix.minute
                rb_meta = {k: v for k, v in (c_set or {}).items() if k != "snapshot"}
                rb_meta.setdefault("rulebook_id", norm_rb["id"])
                resp_msg["rulebook"] = rb_meta
                resp_msg["rulebook_hud"] = rb_hud
            self._send_json(resp_msg)
            return True

        # Character detail, update, delete & create
        m_bot = re.match(r"^/(?:v[12]/)?(?:chatbots|characters)/([0-9a-f-]{36})/?$", api_path)
        if m_bot:
            cid = m_bot.group(1)
            ch = find_char(cid)
            if method in ("PATCH", "PUT"):
                body = self._read_json(raw_body)
                if ch is not None:
                    ch.update({k: v for k, v in body.items() if v is not None})
                    if body.get("first_message") and not body.get("greeting"):
                        ch["greeting"] = body["first_message"]
                    if (body.get("description") or body.get("personality")) and not body.get("persona"):
                        ch["persona"] = body.get("description") or body.get("personality")
                    if body.get("example_dialogue") and not body.get("dialogue"):
                        ch["dialogue"] = body["example_dialogue"]
                    if any(k in body for k in ("sub_character_ids", "sub_characters", "members")):
                        s_ids = _extract_sub_char_ids(body)
                        ch["sub_character_ids"] = s_ids
                        if isinstance(body.get("sub_characters"), list):
                            ch["sub_characters"] = body["sub_characters"]
                        elif isinstance(body.get("members"), list):
                            ch["sub_characters"] = body["members"]
                        elif s_ids:
                            ch["sub_characters"] = [{"id": sid} for sid in s_ids]
                        else:
                            ch["sub_characters"] = []
                        if s_ids:
                            ch["type"] = "META"
                    req_cmode = _normalize_char_mode(body.get("rp_character_mode") or body.get("character_mode"))
                    if req_cmode:
                        ch["rp_character_mode"] = req_cmode
                    inline_lb = body.get("lorebook_id") or body.get("lorebookId") or body.get("attached_lorebook_id")
                    if inline_lb:
                        LOCAL_STORE.setdefault("lorebook_attachments", {})[f"character:{cid}"] = inline_lb
                    elif isinstance(body.get("lorebook_ids"), list) and body["lorebook_ids"]:
                        LOCAL_STORE.setdefault("lorebook_attachments", {})[f"character:{cid}"] = list(body["lorebook_ids"])
                    inline_rb = body.get("rulebook_id") or body.get("rulebookId")
                    if inline_rb:
                        LOCAL_STORE.setdefault("rulebook_attachments", {})[f"character:{cid}"] = inline_rb
                    ch["updatedAt"] = int(time.time())
                    save_local_store()
                    self._send_json(enrich_character(ch))
                    return True
            if method == "DELETE":
                LOCAL_STORE["custom_characters"] = [
                    c for c in LOCAL_STORE.get("custom_characters", [])
                    if c.get("id") != cid and c.get("character_id") != cid
                ]
                LOCAL_STORE.setdefault("lorebook_attachments", {}).pop(f"character:{cid}", None)
                LOCAL_STORE.setdefault("rulebook_attachments", {}).pop(f"character:{cid}", None)
                save_local_store()
                self._send_json({"deleted": True})
                return True
            if ch:
                self._send_json(enrich_character(ch))
                return True
        if re.match(r"^/(?:v[12]/)?(?:chatbots|characters)/?$", api_path):
            if method == "POST":
                body = self._read_json(raw_body)
                new_id = str(uuid.uuid4())
                now = int(time.time())
                sub_ids_in = _extract_sub_char_ids(body)
                raw_subs_in = body.get("sub_characters") or body.get("members") or ([{"id": sid} for sid in sub_ids_in] if sub_ids_in else [])
                char_type = body.get("type") or ("META" if (sub_ids_in or raw_subs_in) else "STANDARD")
                tags = body.get("tags") or []
                is_nsfw = bool(body.get("is_nsfw", False)) or any(
                    str(t).upper() == "NSFW" for t in tags
                )
                ch = {
                    "id": new_id,
                    "character_id": new_id,
                    "type": char_type,
                    "rp_character_mode": _normalize_char_mode(body.get("rp_character_mode") or body.get("character_mode"))
                    or ("multi" if (char_type == "META" or any(str(t).lower() in ("multiple characters", "simulator", "simülatör") for t in tags)) else "single"),
                    "name": body.get("name") or "Yeni Karakter",
                    "title": body.get("title") or "",
                    "greeting": body.get("greeting") or body.get("first_message") or "Merhaba!",
                    "persona": body.get("persona") or body.get("description") or body.get("personality") or "",
                    "scenario": body.get("scenario") or "",
                    "dialogue": body.get("dialogue") or body.get("example_dialogue") or "",
                    "avatar_url": body.get("avatar_url") or "",
                    "is_nsfw": is_nsfw,
                    "avatar_is_nsfw": False,
                    "visibility": body.get("visibility") or "private",
                    "definition_visible": bool(body.get("definition_visible", False)),
                    "group_addable": bool(body.get("group_addable", True)),
                    "voice_id": body.get("voice_id") or "",
                    "tags": tags,
                    "sub_character_ids": sub_ids_in,
                    "sub_characters": raw_subs_in,
                    "greeting_character_id": body.get("greeting_character_id") or "",
                    "creator_user_id": LOCAL_USER_ID,
                    "creator_username": LOCAL_USER_PROFILE["username"],
                    "status": "approved",
                    "moderation_status": "approved",
                    "num_messages": 0,
                    "num_messages_24h": 0,
                    "rating_score": 1.0,
                    "createdAt": now,
                    "updatedAt": now,
                    "language": body.get("language") or "tr",
                    "application_ids": ["spicychat"],
                }
                LOCAL_STORE.setdefault("custom_characters", []).append(ch)
                inline_lb = body.get("lorebook_id") or body.get("lorebookId") or body.get("attached_lorebook_id")
                if inline_lb:
                    LOCAL_STORE.setdefault("lorebook_attachments", {})[f"character:{new_id}"] = inline_lb
                elif isinstance(body.get("lorebook_ids"), list) and body["lorebook_ids"]:
                    LOCAL_STORE.setdefault("lorebook_attachments", {})[f"character:{new_id}"] = list(body["lorebook_ids"])
                inline_rb = body.get("rulebook_id") or body.get("rulebookId")
                if inline_rb:
                    LOCAL_STORE.setdefault("rulebook_attachments", {})[f"character:{new_id}"] = inline_rb
                save_local_store()
                self._send_json(enrich_character(ch), 201)
                return True
            self._send_json({"data": LOCAL_STORE.get("custom_characters", []), "items": LOCAL_STORE.get("custom_characters", [])})
            return True

        # Conversation rulebook settings & manual meter edits
        m_conv_rb = re.match(r"^/(?:v[12]/)?conversations/([^/?]+)/rulebook(?:/meters/([^/?]+))?/?$", api_path)
        if m_conv_rb:
            conv_id = urllib.parse.unquote(m_conv_rb.group(1))
            meter_id = urllib.parse.unquote(m_conv_rb.group(2)) if m_conv_rb.group(2) else None
            c_settings = _ensure_conv_rulebook_dict(conv_id)
            if meter_id and method in ("PUT", "PATCH", "POST"):
                body = self._read_json(raw_body)
                msg_id = body.get("message_id") or ""
                is_undo = bool(body.get("undo"))
                val = body.get("value")
                conv = get_conversation_by_id(conv_id)
                char_id = (conv.get("character_id") if isinstance(conv, dict) else None) or (conv_id[5:] if conv_id.startswith("conv-") else conv_id)
                ch = enrich_character(find_char(char_id))
                persona = find_persona(conv.get("user_persona_id") if isinstance(conv, dict) else None)
                norm_rb, rb_hud, _ = resolve_active_rulebook(ch or {}, persona, conv_id)
                if not conv or not norm_rb or (msg_id and not _has_bot(conv, msg_id)):
                    self._send_json({"error": "Sohbet, mesaj veya Rulebook değişti."}, 409)
                    return True
                snap, msg_id = _resolve_live_rulebook_snapshot(conv, norm_rb, rb_hud, c_settings, msg_id)
                meters_map = dict(snap.get("meters") or {})
                cur_m = dict(meters_map.get(meter_id) or {"value": 0})
                mdef = next((m for m in ((norm_rb or {}).get("meters") or []) if isinstance(m, dict) and m.get("id") == meter_id), {})
                mtype = mdef.get("type") or ""
                if is_undo:
                    prev_m = cur_m.get("_prev_state")
                    if isinstance(prev_m, dict):
                        cur_m = copy.deepcopy(prev_m)
                        if mtype == "clock" and isinstance(cur_m.get("_prev_clock"), dict):
                            snap["clock"] = copy.deepcopy(cur_m.pop("_prev_clock"))
                    else:
                        cur_m.pop("_user_modified", None)
                else:
                    prev_clean = {k: v for k, v in cur_m.items() if k not in ("_prev_state", "_prev_clock")}
                    if mtype == "clock" and isinstance(snap.get("clock"), dict):
                        prev_clean["_prev_clock"] = copy.deepcopy(snap["clock"])
                    if isinstance(val, dict):
                        cur_m.update(val)
                        if "at" in val or "day" in val or mtype == "clock":
                            clk_cur = dict(snap.get("clock") or {})
                            clk_cur.update({k: v for k, v in val.items() if k in ("at", "day", "label", "minute_of_day")})
                            if "at" in clk_cur:
                                _mdt = lmstudio_bridge._parse_clock_dt(clk_cur["at"])
                                clk_cur["minute_of_day"] = _mdt.hour * 60 + _mdt.minute
                                if "label" not in val:
                                    clk_cur["label"] = str(clk_cur["at"]).replace("T", " · ")
                            snap["clock"] = clk_cur
                    elif isinstance(val, list) and mtype in ("collection", "journal"):
                        cur_m["items"] = [
                            {"id": str(it["id"]), "count": int(it.get("count") or 1)}
                            if isinstance(it, dict) and it.get("id")
                            else {"id": str(it), "count": 1}
                            for it in val
                        ]
                        cur_m["value"] = len(cur_m["items"])
                    elif isinstance(val, str):
                        if mtype == "select":
                            cur_m.pop("text", None)
                            cur_m["selected"] = val
                            cur_m["value"] = 1
                        else:
                            cur_m["text"] = val
                    elif isinstance(val, (int, float)):
                        cur_m["value"] = val
                        if mtype == "clock":
                            start_dt = lmstudio_bridge._parse_clock_dt(mdef.get("start"))
                            new_dt = start_dt + datetime.timedelta(minutes=int(val))
                            new_at = new_dt.strftime("%Y-%m-%dT%H:%M")
                            day_diff = (new_dt.date() - start_dt.date()).days
                            snap["clock"] = {
                                "at": new_at,
                                "day": max(1, 1 + day_diff),
                                "minute_of_day": new_dt.hour * 60 + new_dt.minute,
                                "label": new_at.replace("T", " · "),
                            }
                    cur_m["_prev_state"] = prev_clean
                    cur_m["_user_modified"] = True
                meters_map[meter_id] = cur_m
                snap["meters"] = meters_map
                phone_os._mirror_snapshot_to_conv(LOCAL_STORE, conv, snap, msg_id)
                _sync_world_from_rulebook(conv_id, norm_rb, snap)
                if mdef is phone_os.location_meter(norm_rb):
                    location = LOCAL_STORE["conversation_world"][conv_id].get("location", "")
                    active = phone_os.get_active_bot_message(conv, active_msg_id=msg_id)
                    if active:
                        if not isinstance(active.get("world_snapshot"), dict):
                            active["world_snapshot"] = copy.deepcopy(LOCAL_STORE["conversation_world"][conv_id])
                        active["world_snapshot"]["location"] = location
                    if conv.get("studio"):
                        conv["studio"]["live"]["location"] = location
                        studio.capture(conv)
                if mtype == "clock":
                    phone_credit.collect(LOCAL_STORE, conv, LOCAL_STORE.get("conversation_phone", {}).get(conv_id),
                                         norm_rb, snap, _phone_world(conv, norm_rb, snap).get("date"), msg_id)
                save_local_store()
                self._send_json({"message_id": msg_id, "rulebook": snap})
                return True
            if method == "DELETE":
                conv_rb_store.pop(conv_id, None)
                save_local_store()
                self._send_json({"rulebook": {}})
                return True
            if method in ("PATCH", "PUT", "POST"):
                body = self._read_json(raw_body)
                prev_rb_id = c_settings.get("rulebook_id")
                c_settings.update({k: v for k, v in body.items() if v is not None})
                if body.get("rulebook_id") and body.get("rulebook_id") != prev_rb_id:
                    c_settings.pop("snapshot", None)
                save_local_store()
                hud_out = None
                if c_settings.get("rulebook_id"):
                    rbs = LOCAL_STORE.get("rulebooks") or []
                    rb_obj = next((r for r in rbs if r.get("id") == c_settings["rulebook_id"]), None)
                    if rb_obj:
                        hud_out = build_rulebook_hud(normalize_rulebook(rb_obj))
                self._send_json({"result": {"rulebook": c_settings}, "rulebook_hud": hud_out})
                return True
            self._send_json({"result": {"rulebook": c_settings}})
            return True

        # Memory Manager V1 & V2 (Propose from message, Save from message, CRUD, Pin, Rate, Bulk Delete)
        m_mem_prop = re.match(r"^/(?:v[12]/)?conversations/([^/?]+)/messages/([^/?]+)/memories/propose/?$", api_path)
        if m_mem_prop and method == "POST":
            conv_id = urllib.parse.unquote(m_mem_prop.group(1))
            msg_id = urllib.parse.unquote(m_mem_prop.group(2))
            conv = get_conversation_by_id(conv_id)
            body_p = self._read_json(raw_body) if raw_body else {}
            msg_obj = None
            if conv:
                msg_obj = next((m for m in (conv.get("messages") or []) if m.get("id") == msg_id), None)
            ch_id = conv.get("character_id") if conv else ""
            ch_obj = find_char(ch_id) if ch_id else None
            per_obj = find_persona(conv.get("user_persona_id") if conv else None)
            char_name = (ch_obj or {}).get("name") or "Karakter"
            user_name = (per_obj or {}).get("name") or "Kullanici"
            author_name = char_name if (msg_obj or {}).get("role") == "bot" else user_name
            existing = (LOCAL_STORE.get("conversation_memories") or {}).get(conv_id) or []
            cands = LMS_BRIDGE.propose_message_memories(
                message_content=(msg_obj or {}).get("content") or body_p.get("content") or "",
                author_name=author_name,
                char_name=char_name,
                user_name=user_name,
                existing_memories=existing,
                language="tr",
            )
            self._send_json({"candidates": cands})
            return True

        m_mem_from = re.match(r"^/(?:v[12]/)?conversations/([^/?]+)/memories/from-message/?$", api_path)
        if m_mem_from and method == "POST":
            conv_id = urllib.parse.unquote(m_mem_from.group(1))
            body = self._read_json(raw_body)
            cands = body.get("candidates") or []
            conv = get_conversation_by_id(conv_id)
            ch_obj = find_char(conv.get("character_id")) if conv else None
            per_obj = find_persona(conv.get("user_persona_id") if conv else None)
            default_owners = [
                x for x in [(per_obj or {}).get("name") or "Kullanici", (ch_obj or {}).get("name") or "Karakter"]
                if x
            ]
            mem_store = _ensure_conv_memories_list(conv_id)
            saved = []
            now_ms = int(time.time() * 1000)
            for idx, c in enumerate(cands):
                if not isinstance(c, dict):
                    continue
                txt = str(c.get("text") or "").strip()
                if not txt:
                    continue
                if c.get("replace") and c.get("replacesId"):
                    existing_m = next((m for m in mem_store if m.get("id") == c["replacesId"]), None)
                    if existing_m:
                        existing_m["content"] = txt[:400]
                        existing_m["corrected"] = True
                        existing_m["updatedAt"] = now_ms + idx
                        saved.append(existing_m)
                        continue
                raw_ow = c.get("knownBy") if isinstance(c.get("knownBy"), list) and c.get("knownBy") else (
                    c.get("owners") if isinstance(c.get("owners"), list) and c.get("owners") else default_owners
                )
                new_m = {
                    "id": f"mem-{uuid.uuid4()}",
                    "conversation_id": conv_id,
                    "content": txt[:400],
                    "is_pinned": False,
                    "memory_type": "user",
                    "owners": [str(o).strip() for o in raw_ow if str(o).strip()],
                    "rating": None,
                    "reason": None,
                    "corrected": False,
                    "createdAt": now_ms + idx,
                    "is_last_id": False,
                }
                mem_store.append(new_m)
                saved.append(new_m)
            save_local_store()
            self._send_json({"saved": saved})
            return True

        m_conv_mems = re.match(r"^/(?:v[12]/)?conversations/([^/?]+)/memories/?$", api_path)
        if m_conv_mems:
            conv_id = urllib.parse.unquote(m_conv_mems.group(1))
            mem_store = _ensure_conv_memories_list(conv_id)
            qs = urllib.parse.parse_qs(parsed.query)
            if method == "POST":
                body = self._read_json(raw_body)
                txt = str(body.get("content") or "").strip()
                if not txt:
                    self._send_json({"error": "Memory content required"}, 400)
                    return True
                conv = get_conversation_by_id(conv_id)
                ch_obj = enrich_character(find_char(conv.get("character_id"))) if conv else None
                per_obj = find_persona(conv.get("user_persona_id") if conv else None)
                u_nm = str((per_obj or {}).get("name") or "Kullanici").strip()
                c_nm = str((ch_obj or {}).get("name") or "Karakter").strip()
                if isinstance(body.get("owners"), list) and body.get("owners"):
                    owners = [str(o).strip() for o in body["owners"] if str(o).strip()]
                else:
                    matched_owners = []
                    txt_l = LMS_BRIDGE._tr_lower(txt)
                    if u_nm and LMS_BRIDGE._tr_lower(u_nm) in txt_l:
                        matched_owners.append(u_nm)
                    if c_nm and LMS_BRIDGE._tr_lower(c_nm) in txt_l:
                        matched_owners.append(c_nm)
                    # Check all attached Lorebooks (character + persona) with Turkish-safe matching
                    for lb_obj in ((ch_obj or {}).get("lorebooks") or []) + ((per_obj or {}).get("lorebooks") or []):
                        for ent in ((lb_obj or {}).get("entries") or []):
                            enm = str(ent.get("name") or "").strip()
                            first_w = enm.split()[0] if enm else ""
                            if enm and len(enm) >= 3 and (
                                LMS_BRIDGE._tr_lower(enm) in txt_l
                                or (len(first_w) >= 3 and LMS_BRIDGE._tr_lower(first_w) in txt_l)
                            ) and enm not in matched_owners:
                                matched_owners.append(enm)
                    # Also detect capitalized proper names (e.g. Arya) mentioned mid-sentence or with Turkish apostrophe
                    for m_pn in re.finditer(r"(?:(?<=\s)|(?<=,\s))([A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,18})(?=['’\s,.:;!?]|$)", txt):
                        pn = m_pn.group(1).strip()
                        if pn and not any(LMS_BRIDGE._tr_lower(pn) in LMS_BRIDGE._tr_lower(x) for x in matched_owners):
                            if pn.lower() not in ("ama", "fakat", "ancak", "çünkü", "sonra", "önce", "artık", "şimdi", "bugün", "yarın", "bir", "için"):
                                matched_owners.append(pn)
                    owners = (matched_owners or [x for x in [u_nm, c_nm] if x])[:5]
                new_m = {
                    "id": f"mem-{uuid.uuid4()}",
                    "conversation_id": conv_id,
                    "content": txt[:500],
                    "is_pinned": bool(body.get("is_pinned", False)),
                    "memory_type": "user",
                    "owners": owners,
                    "rating": None,
                    "reason": None,
                    "corrected": False,
                    "createdAt": int(time.time() * 1000),
                    "is_last_id": False,
                }
                mem_store.append(new_m)
                save_local_store()
                self._send_json(new_m, 201)
                return True
            if method == "DELETE":
                keep_pinned = (qs.get("keep_pinned_memories") or ["0"])[0] in ("1", "true", "True")
                keep_user = (qs.get("keep_user_memories") or ["0"])[0] in ("1", "true", "True")
                kept = []
                for m in mem_store:
                    if keep_pinned and m.get("is_pinned"):
                        kept.append(m)
                    elif keep_user and m.get("memory_type") == "user":
                        kept.append(m)
                LOCAL_STORE["conversation_memories"][conv_id] = kept
                if not keep_pinned and not keep_user:
                    LOCAL_STORE.setdefault("conversation_summaries", {}).pop(conv_id, None)
                    LOCAL_STORE.setdefault("conversation_memory_meta", {}).pop(conv_id, None)
                save_local_store()
                self._send_json({"deleted": True, "remaining": len(kept)})
                return True
            # GET memories
            include_status = (qs.get("include_import_status") or [""])[0].lower() == "true"
            last_id = (qs.get("last_id") or [""])[0]
            if last_id:
                page_mems = []
            else:
                page_mems = sorted(
                    mem_store,
                    key=lambda x: (0 if x.get("is_pinned") else 1, -(x.get("createdAt") or 0)),
                )
                for m in page_mems:
                    m["is_last_id"] = False
            if include_status:
                self._send_json({"memories": page_mems, "importStatus": "done"})
            else:
                self._send_json(page_mems)
            return True

        m_single_mem = re.match(r"^/(?:v[12]/)?memories/([^/?]+)(?:/(rate))?/?$", api_path)
        if m_single_mem:
            mem_id = urllib.parse.unquote(m_single_mem.group(1))
            mem_act = m_single_mem.group(2) or ""
            all_conv_mems = LOCAL_STORE.setdefault("conversation_memories", {})
            found_mem = None
            found_cid = None
            for cid_k, mlist in all_conv_mems.items():
                if not isinstance(mlist, list):
                    continue
                for m_item in mlist:
                    if m_item.get("id") == mem_id:
                        found_mem = m_item
                        found_cid = cid_k
                        break
                if found_mem:
                    break
            if found_mem is None:
                self._send_json({"error": "Memory not found"}, 404)
                return True
            if mem_act == "rate" and method == "POST":
                body = self._read_json(raw_body)
                found_mem["rating"] = body.get("rating")
                if "reason" in body:
                    found_mem["reason"] = body.get("reason")
                save_local_store()
                self._send_json(found_mem)
                return True
            if method in ("PATCH", "PUT"):
                body = self._read_json(raw_body)
                if "content" in body and body["content"] is not None:
                    found_mem["content"] = str(body["content"]).strip()[:500]
                    found_mem["corrected"] = True
                    found_mem["category"] = MemoryV2Engine.classify_category(found_mem["content"], body.get("category") or "")
                if "is_pinned" in body and body["is_pinned"] is not None:
                    found_mem["is_pinned"] = bool(body["is_pinned"])
                if "owners" in body and isinstance(body["owners"], list):
                    cleaned_owners = [str(o).strip() for o in body["owners"] if str(o).strip()]
                    if cleaned_owners:
                        found_mem["owners"] = cleaned_owners[:6]
                        found_mem["known_by"] = list(found_mem["owners"])
                if "category" in body and body["category"]:
                    found_mem["category"] = str(body["category"]).strip()
                if "correction" in body and body["correction"] is not None:
                    found_mem["correction"] = body["correction"]
                    found_mem["corrected"] = True
                save_local_store()
                self._send_json(found_mem)
                return True
            if method == "DELETE":
                all_conv_mems[found_cid] = [m for m in all_conv_mems[found_cid] if m.get("id") != mem_id]
                save_local_store()
                self._send_json({"deleted": True, "id": mem_id})
                return True
            self._send_json(found_mem)
            return True

        # Conversation messages delete / rewind (DELETE /conversations/:id/messages)
        m_conv_del_msgs = re.match(r"^/(?:v[12]/)?conversations/([^/?]+)/messages/?$", api_path)
        if m_conv_del_msgs and method == "DELETE":
            conv_id = urllib.parse.unquote(m_conv_del_msgs.group(1))
            body = self._read_json(raw_body)
            ids_to_del = {str(x) for x in (body.get("ids") or [])}
            conv = get_conversation_by_id(conv_id)
            deleted = []
            if conv is not None:
                kept = []
                for m_item in conv.get("messages") or []:
                    if str(m_item.get("id")) in ids_to_del:
                        deleted.append(str(m_item.get("id")))
                    else:
                        kept.append(m_item)
                if conv.get("studio"):
                    studio.restore(LOCAL_STORE, conv, kept)
                    _normalize_conv_messages(conv)
                else:
                    conv["messages"] = kept
                    _normalize_conv_messages(conv)
                    # Sync rulebook, memories, summary, psychology & world state back to remaining timeline!
                    conv_rb_store = LOCAL_STORE.get("conversation_rulebooks")
                    if isinstance(conv_rb_store, dict) and isinstance(conv_rb_store.get(conv_id), dict):
                        rem_snaps = [m.get("rulebook") for m in kept if m.get("role") == "bot" and isinstance(m.get("rulebook"), dict)]
                        if rem_snaps:
                            conv_rb_store[conv_id]["snapshot"] = rem_snaps[-1]
                        else:
                            conv_rb_store[conv_id].pop("snapshot", None)
                    # Meirchat 2.0: Rewind auto-memories created by or after the deleted messages!
                    cur_mems_del = (LOCAL_STORE.get("conversation_memories") or {}).get(conv_id)
                    if isinstance(cur_mems_del, list):
                        LOCAL_STORE["conversation_memories"][conv_id] = MemoryV2Engine.rewind_memories_on_delete(
                            cur_mems_del, deleted_ids=set(deleted) | ids_to_del, remaining_messages=kept
                        )
                    if deleted:
                        # Invalidate rolling summary & meta when history is rewound so future events don't linger in summary
                        LOCAL_STORE.setdefault("conversation_summaries", {}).pop(conv_id, None)
                        LOCAL_STORE.setdefault("conversation_memory_meta", {}).pop(conv_id, None)
                    # Rewind Psychology & World snapshots to latest remaining bot message
                    rem_psych = [m.get("psych_snapshot") for m in kept if m.get("role") == "bot" and isinstance(m.get("psych_snapshot"), dict)]
                    if rem_psych:
                        LOCAL_STORE.setdefault("conversation_psych", {})[conv_id] = copy.deepcopy(rem_psych[-1])
                    elif isinstance(LOCAL_STORE.get("conversation_psych"), dict):
                        LOCAL_STORE["conversation_psych"].pop(conv_id, None)
                    rem_world = [m.get("world_snapshot") for m in kept if m.get("role") == "bot" and isinstance(m.get("world_snapshot"), dict)]
                    if rem_world:
                        LOCAL_STORE.setdefault("conversation_world", {})[conv_id] = copy.deepcopy(rem_world[-1])
                    elif isinstance(LOCAL_STORE.get("conversation_world"), dict):
                        LOCAL_STORE["conversation_world"].pop(conv_id, None)
                    # Rewind Rulebook transaction history entries belonging to deleted/missing bot turns
                    cur_rb_hist = (LOCAL_STORE.get("conversation_rb_history") or {}).get(conv_id)
                    if isinstance(cur_rb_hist, list):
                        del_set = set(deleted) | ids_to_del
                        rem_bot_ids = {str(m.get("id") or "") for m in kept if isinstance(m, dict) and m.get("role") == "bot" and m.get("id")}
                        kept_rb_hist = [
                            h for h in cur_rb_hist
                            if isinstance(h, dict) and (
                                not h.get("msg_id")
                                or (str(h["msg_id"]) not in del_set and (not rem_bot_ids or str(h["msg_id"]) in rem_bot_ids))
                            )
                        ]
                        if kept_rb_hist:
                            LOCAL_STORE["conversation_rb_history"][conv_id] = kept_rb_hist
                        else:
                            LOCAL_STORE["conversation_rb_history"].pop(conv_id, None)
                save_local_store()
            self._send_json({"deleted_ids": deleted or list(ids_to_del), "failed_ids": []})
            return True

        # Conversation mode / label / clone / delete
        m_conv_op = re.match(r"^/(?:v[12]/)?conversations/([^/?]+)(?:/(mode|clone|label))?/?$", api_path)
        if m_conv_op and method in ("PATCH", "PUT", "POST", "DELETE"):
            conv_id = urllib.parse.unquote(m_conv_op.group(1))
            sub_op = m_conv_op.group(2) or ""
            conv = get_conversation_by_id(conv_id)
            if sub_op == "clone" and method == "POST" and conv is not None:
                body = self._read_json(raw_body)
                cloned_msgs = body.get("messages") or conv.get("messages")
                if conv.get("studio") and cloned_msgs and any(m.get("id") == cloned_msgs[-1].get("id") for m in conv["messages"]):
                    new_c = studio.branch(LOCAL_STORE, conv, cloned_msgs[-1]["id"], str(body.get("label") or "")[:100])
                    save_local_store()
                    self._send_json({"id": new_c["conversation_id"], "conversation_id": new_c["conversation_id"]})
                    return True
                cloned = create_new_conversation(
                    conv.get("character_id") or "",
                    user_persona_id=conv.get("user_persona_id"),
                    mode=conv.get("mode") or "chat",
                    custom_messages=cloned_msgs,
                )
                new_cid = cloned["conversation_id"]
                if body.get("label"):
                    cloned["label"] = body["label"]
                # Meirchat 2.0: Clone ONLY memories/state up to the cloned branch cutoff (NO future memory leak!)
                src_mems = (LOCAL_STORE.get("conversation_memories") or {}).get(conv_id)
                if isinstance(src_mems, list) and src_mems:
                    filtered_mems = MemoryV2Engine.filter_memories_for_clone(src_mems, cloned_msgs or [])
                    dst_mems = _ensure_conv_memories_list(new_cid)
                    for sm in filtered_mems:
                        if isinstance(sm, dict):
                            cm = copy.deepcopy(sm)
                            cm["id"] = f"mem-{uuid.uuid4()}"
                            cm["conversation_id"] = new_cid
                            dst_mems.append(cm)
                # Copy summary ONLY if cloning the full conversation (never carry future summary into a past branch!)
                is_full_clone = len(cloned_msgs or []) >= len(conv.get("messages") or [])
                src_sum = (LOCAL_STORE.get("conversation_summaries") or {}).get(conv_id)
                if is_full_clone and isinstance(src_sum, str) and src_sum.strip():
                    LOCAL_STORE.setdefault("conversation_summaries", {})[new_cid] = src_sum
                src_rb = (LOCAL_STORE.get("conversation_rulebooks") or {}).get(conv_id)
                if isinstance(src_rb, dict) and src_rb:
                    dst_rb = copy.deepcopy(src_rb)
                    c_bot_snaps = [
                        m.get("rulebook") for m in (cloned.get("messages") or [])
                        if isinstance(m, dict) and m.get("role") == "bot" and isinstance(m.get("rulebook"), dict)
                    ]
                    if c_bot_snaps:
                        dst_rb["snapshot"] = copy.deepcopy(c_bot_snaps[-1])
                    elif not is_full_clone:
                        dst_rb.pop("snapshot", None)
                    LOCAL_STORE.setdefault("conversation_rulebooks", {})[new_cid] = dst_rb
                c_psych = [m.get("psych_snapshot") for m in (cloned.get("messages") or []) if isinstance(m, dict) and m.get("role") == "bot" and isinstance(m.get("psych_snapshot"), dict)]
                if c_psych:
                    LOCAL_STORE.setdefault("conversation_psych", {})[new_cid] = copy.deepcopy(c_psych[-1])
                elif is_full_clone and isinstance((LOCAL_STORE.get("conversation_psych") or {}).get(conv_id), dict):
                    LOCAL_STORE.setdefault("conversation_psych", {})[new_cid] = copy.deepcopy(LOCAL_STORE["conversation_psych"][conv_id])
                c_world = [m.get("world_snapshot") for m in (cloned.get("messages") or []) if isinstance(m, dict) and m.get("role") == "bot" and isinstance(m.get("world_snapshot"), dict)]
                if c_world:
                    LOCAL_STORE.setdefault("conversation_world", {})[new_cid] = copy.deepcopy(c_world[-1])
                elif is_full_clone and isinstance((LOCAL_STORE.get("conversation_world") or {}).get(conv_id), dict):
                    LOCAL_STORE.setdefault("conversation_world", {})[new_cid] = copy.deepcopy(LOCAL_STORE["conversation_world"][conv_id])
                # Branch metadata & complete phone/rb_history state cloning (isolated deepcopy; no future leak on partial branch)
                cloned["branch_from_conv_id"] = conv_id
                cloned["branch_from_msg_id"] = str((cloned.get("messages") or [{}])[-1].get("id") or "") if (cloned.get("messages")) else ""
                cloned["branch_created_at"] = int(time.time() * 1000)
                def _norm_ms(val):
                    try:
                        n = int(val or 0)
                    except Exception:
                        return 0
                    return n * 1000 if 0 < n < 100_000_000_000 else n

                src_phone = (LOCAL_STORE.get("conversation_phone") or {}).get(conv_id)
                if isinstance(src_phone, dict):
                    ph_copy = copy.deepcopy(src_phone)
                    if not is_full_clone:
                        kept_mids = {str(m.get("id") or "") for m in (cloned.get("messages") or []) if isinstance(m, dict) and m.get("id")}
                        cutoff_ts = max(
                            (_norm_ms(m.get("createdAt") or m.get("timestamp")) for m in (cloned.get("messages") or []) if isinstance(m, dict)),
                            default=0,
                        )
                        if cutoff_ts > 0:
                            # Trim future SMS messages / transactions / calls / agenda stamped after the branch cutoff
                            for th_k, th_msgs in list((ph_copy.get("threads") or {}).items()):
                                if isinstance(th_msgs, list):
                                    ph_copy["threads"][th_k] = [
                                        tm for tm in th_msgs
                                        if not isinstance(tm, dict)
                                        or (tm.get("msg_id") and str(tm.get("msg_id")) in kept_mids)
                                        or (not tm.get("msg_id") and _norm_ms(tm.get("ts") or tm.get("created_at")) <= cutoff_ts)
                                    ]
                            bank_cp = ph_copy.get("bank")
                            if isinstance(bank_cp, dict) and isinstance(bank_cp.get("transactions"), list):
                                bank_cp["transactions"] = [
                                    tx for tx in bank_cp["transactions"]
                                    if not isinstance(tx, dict) or _norm_ms(tx.get("ts")) <= cutoff_ts
                                ]
                            calls_cp = ph_copy.get("calls")
                            if isinstance(calls_cp, dict) and isinstance(calls_cp.get("history"), list):
                                calls_cp["history"] = [
                                    cl for cl in calls_cp["history"]
                                    if not isinstance(cl, dict) or _norm_ms(cl.get("ended_at") or cl.get("started_at")) <= cutoff_ts
                                ]
                            if isinstance(ph_copy.get("agenda"), list):
                                ph_copy["agenda"] = [
                                    ag for ag in ph_copy["agenda"]
                                    if not isinstance(ag, dict) or _norm_ms(ag.get("created_at")) <= cutoff_ts
                                ]
                            if isinstance(ph_copy.get("velvet"), dict) and isinstance(ph_copy["velvet"].get("bookings"), list):
                                ph_copy["velvet"]["bookings"] = [
                                    bk for bk in ph_copy["velvet"]["bookings"]
                                    if not isinstance(bk, dict) or _norm_ms(bk.get("created_at")) <= cutoff_ts
                                ]
                            if isinstance(ph_copy.get("afterdark"), dict) and isinstance(ph_copy["afterdark"].get("reservations"), list):
                                ph_copy["afterdark"]["reservations"] = [
                                    rs for rs in ph_copy["afterdark"]["reservations"]
                                    if not isinstance(rs, dict) or _norm_ms(rs.get("created_at")) <= cutoff_ts
                                ]
                            if isinstance(ph_copy.get("vault"), dict) and isinstance(ph_copy["vault"].get("items"), list):
                                ph_copy["vault"]["items"] = [
                                    vi for vi in ph_copy["vault"]["items"]
                                    if not isinstance(vi, dict) or _norm_ms(vi.get("created_at")) <= cutoff_ts
                                ]
                    LOCAL_STORE.setdefault("conversation_phone", {})[new_cid] = ph_copy
                src_rb_hist = (LOCAL_STORE.get("conversation_rb_history") or {}).get(conv_id)
                if isinstance(src_rb_hist, list) and src_rb_hist:
                    if is_full_clone:
                        LOCAL_STORE.setdefault("conversation_rb_history", {})[new_cid] = copy.deepcopy(src_rb_hist)
                    else:
                        kept_mids = {str(m.get("id") or "") for m in (cloned.get("messages") or []) if isinstance(m, dict) and m.get("id")}
                        cutoff_ts = max(
                            (_norm_ms(m.get("createdAt") or m.get("timestamp")) for m in (cloned.get("messages") or []) if isinstance(m, dict)),
                            default=0,
                        )
                        filt_hist = [
                            copy.deepcopy(h) for h in src_rb_hist
                            if isinstance(h, dict) and (
                                (h.get("msg_id") and str(h.get("msg_id")) in kept_mids)
                                or (not h.get("msg_id") and cutoff_ts > 0 and _norm_ms(h.get("ts")) <= cutoff_ts)
                            )
                        ]
                        if filt_hist:
                            LOCAL_STORE.setdefault("conversation_rb_history", {})[new_cid] = filt_hist
                save_local_store()
                if len(cloned_msgs or []) < len(conv.get("messages") or []):
                    studio.legacy_cleanup(LOCAL_STORE, cloned)
                studio.remap(cloned, new_cid)
                save_local_store()
                self._send_json({"id": new_cid, "conversation_id": new_cid})
                return True
            if method == "DELETE":
                convs_map = LOCAL_STORE.get("conversations") or {}
                deleted_char_id = conv.get("character_id") if isinstance(conv, dict) else None
                if isinstance(conv, dict):
                    _archive_conv_to_trash(conv_id, conv)
                for k in list(convs_map.keys()):
                    if k == conv_id or (isinstance(convs_map[k], dict) and convs_map[k].get("conversation_id") == conv_id):
                        del convs_map[k]
                latest_map = LOCAL_STORE.setdefault("latest_conv_by_char", {})
                if deleted_char_id and latest_map.get(deleted_char_id) == conv_id:
                    remaining = [
                        c for c in convs_map.values()
                        if isinstance(c, dict) and c.get("character_id") == deleted_char_id
                    ]
                    remaining.sort(key=lambda x: x.get("updatedAt") or x.get("createdAt") or 0, reverse=True)
                    if remaining:
                        latest_map[deleted_char_id] = remaining[0].get("conversation_id")
                    else:
                        latest_map.pop(deleted_char_id, None)
                LOCAL_STORE.setdefault("conversation_memories", {}).pop(conv_id, None)
                LOCAL_STORE.setdefault("conversation_summaries", {}).pop(conv_id, None)
                LOCAL_STORE.setdefault("conversation_memory_meta", {}).pop(conv_id, None)
                LOCAL_STORE.setdefault("conversation_rulebooks", {}).pop(conv_id, None)
                LOCAL_STORE.setdefault("conversation_psych", {}).pop(conv_id, None)
                LOCAL_STORE.setdefault("conversation_world", {}).pop(conv_id, None)
                LOCAL_STORE.setdefault("conversation_rb_history", {}).pop(conv_id, None)
                LOCAL_STORE.setdefault("conversation_phone", {}).pop(conv_id, None)
                save_local_store()
                self._send_json({"deleted": True, "trashed": True})
                return True
            new_label = ""
            if conv is not None:
                body = self._read_json(raw_body)
                if sub_op == "mode" and body.get("mode"):
                    conv["mode"] = body["mode"]
                for _pk in ("user_persona_id", "userPersonaId", "persona_id", "personaId"):
                    if _pk in body and body.get(_pk) is not None:
                        conv["user_persona_id"] = str(body[_pk])
                        break
                if "label" in body and body.get("label") is not None:
                    new_label = str(body["label"]).strip()
                    conv["label"] = new_label
                save_local_store()
            upd_per = find_persona(conv.get("user_persona_id")) if isinstance(conv, dict) else None
            self._send_json({
                "ok": True,
                "id": conv_id,
                "label": new_label,
                "user_persona_id": (conv.get("user_persona_id") if isinstance(conv, dict) else ""),
                "userPersona": upd_per,
                "result": {"label": new_label},
            })
            return True

        # Conversations list & bulk delete (SpicyChat expects a plain array from GET /v2/conversations)
        if api_path.startswith("/v2/conversations") or api_path.startswith("/v1/conversations") or api_path.startswith("/conversations"):
            if method == "DELETE":
                body = self._read_json(raw_body)
                del_ids = {str(x) for x in (body.get("conversation_ids") or [])}
                convs_map = LOCAL_STORE.get("conversations") or {}
                affected_chars = set()
                for k in list(convs_map.keys()):
                    cobj = convs_map.get(k)
                    cvid = cobj.get("conversation_id") if isinstance(cobj, dict) else k
                    if k in del_ids or cvid in del_ids:
                        if isinstance(cobj, dict):
                            _archive_conv_to_trash(cvid, cobj)
                            if cobj.get("character_id"):
                                affected_chars.add(cobj.get("character_id"))
                        del convs_map[k]
                        LOCAL_STORE.setdefault("conversation_memories", {}).pop(cvid, None)
                        LOCAL_STORE.setdefault("conversation_summaries", {}).pop(cvid, None)
                        LOCAL_STORE.setdefault("conversation_memory_meta", {}).pop(cvid, None)
                        LOCAL_STORE.setdefault("conversation_rulebooks", {}).pop(cvid, None)
                        LOCAL_STORE.setdefault("conversation_psych", {}).pop(cvid, None)
                        LOCAL_STORE.setdefault("conversation_world", {}).pop(cvid, None)
                        LOCAL_STORE.setdefault("conversation_rb_history", {}).pop(cvid, None)
                        LOCAL_STORE.setdefault("conversation_phone", {}).pop(cvid, None)
                latest_map = LOCAL_STORE.setdefault("latest_conv_by_char", {})
                for ac_id in affected_chars:
                    if latest_map.get(ac_id) in del_ids:
                        rem = [
                            c for c in convs_map.values()
                            if isinstance(c, dict) and c.get("character_id") == ac_id
                        ]
                        rem.sort(key=lambda x: x.get("updatedAt") or x.get("createdAt") or 0, reverse=True)
                        if rem:
                            latest_map[ac_id] = rem[0].get("conversation_id")
                        else:
                            latest_map.pop(ac_id, None)
                save_local_store()
                self._send_json({"deleted": True})
                return True
            if api_path.rstrip("/").endswith("/characters"):
                self._send_json([])
                return True
            qs = urllib.parse.parse_qs(parsed.query)
            if (qs.get("last_id") or [""])[0]:
                self._send_json([])
                return True
            search_q = ((qs.get("search") or qs.get("q") or [""])[0] or "").strip().lower()
            latest_map = LOCAL_STORE.get("latest_conv_by_char") or {}
            by_char = {}
            seen_cids = set()
            for key_c, cdata in LOCAL_STORE.get("conversations", {}).items():
                if not isinstance(cdata, dict) or not (has_chat_history(cdata) or cdata.get("started_new")):
                    continue
                cvid = cdata.get("conversation_id")
                if not cvid or cvid in seen_cids:
                    continue
                cid = cdata.get("character_id") or key_c
                ch = find_char(cid)
                if not ch:
                    continue
                seen_cids.add(cvid)
                summary = serialize_conversation_summary(cdata, ch)
                is_active = (latest_map.get(cid) == cvid)
                prev = by_char.get(cid)
                if prev is None:
                    by_char[cid] = (is_active, summary)
                else:
                    prev_active, prev_sum = prev
                    # Always prefer the chatbot's latest/active conversation; older chats remain in View Saved Chats
                    if is_active and not prev_active:
                        by_char[cid] = (True, summary)
                    elif not prev_active and (summary.get("updated_at") or 0) > (prev_sum.get("updated_at") or 0):
                        by_char[cid] = (False, summary)
            convs = [pair[1] for pair in by_char.values()]
            if search_q:
                convs = [
                    c for c in convs
                    if search_q in str(c.get("label") or "").lower()
                    or search_q in str((c.get("character") or {}).get("name") or "").lower()
                    or search_q in str((c.get("last_text_message") or {}).get("content") or "").lower()
                ]
            sort_conversations(convs, (qs.get("sort") or ["latest"])[0])
            self._send_json(convs)
            return True

        # User created characters / groups list
        if re.match(r"^/(?:v[12]/)?users/characters", api_path):
            qs = urllib.parse.parse_qs(parsed.query)
            req_type = (qs.get("type") or [""])[0].upper()
            custom = [enrich_character(c) for c in LOCAL_STORE.get("custom_characters", [])]
            if req_type == "META":
                custom = [c for c in custom if str(c.get("type", "STANDARD")).upper() == "META"]
            elif req_type == "STANDARD":
                custom = [c for c in custom if str(c.get("type", "STANDARD")).upper() != "META"]
            self._send_json({"data": custom, "items": custom})
            return True

        # Gallery (matches /gallery/..., /v1/gallery/..., /v2/gallery/...)
        if re.match(r"^/(?:v[12]/)?gallery/keep-usage", api_path):
            self._send_json({"keptCount": 0, "kept_count": 0, "limit": 100, "used": 0, "remaining": 100})
            return True
        if re.match(r"^/(?:v[12]/)?gallery", api_path):
            self._send_json({"files": [], "items": [], "data": [], "hasMore": False, "nextCursor": None})
            return True

        # Analytics / events
        if api_path.startswith("/event") or api_path.startswith("/v1/event") or api_path.startswith("/v2/event"):
            self._send_json({"ok": True})
            return True

        # Favorites / Collections / Groups
        if "/favorites" in api_path or "/collections" in api_path or "/groups" in api_path:
            self._send_json({"data": [], "items": [], "collections": [], "favorites": [], "likedIds": []})
            return True

        print(f"[UNHANDLED_LOCAL_API] {method} {api_path}", flush=True)
        self._send_json({})
        return True

    def do_HEAD(self):
        parsed = urllib.parse.urlsplit(self.path)
        p = parsed.path
        if p == "/__local_health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if p in ("/", "/tr", "/en", "/index.html"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        super().do_HEAD()

    def do_OPTIONS(self):
        self.send_response(204)
        if not self.path.startswith("/__local_lms/backup/"):
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS")
        self.end_headers()

    def do_POST(self):
        # Serialize short ledger operations, including validation and persistence.
        # Model generation, network searches and phone calls never hold this lock.
        path = urllib.parse.urlsplit(self.path).path
        if path.startswith(("/__local_phone/bank/", "/__local_lms/v2/rulebook/undo/", "/__local_lms/v2/world/", "/__local_lms/v2/psych/")) or path in (
                "/__local_phone/dating/choose", "/__local_phone/dating/remember",
                "/__local_phone/air/book", "/__local_phone/air/seen",
                "/__local_phone/hotsecret/order", "/__local_phone/uber/eats/order",
                "/__local_phone/uber/ride/request", "/__local_phone/uber/ride/cancel",
                "/__local_phone/wallpaper", "/__local_phone/photos/save", "/__local_phone/contacts/add",
                "/__local_phone/contacts/edit", "/__local_phone/sms/read",
                "/__local_phone/shop/product", "/__local_phone/shop/checkout",
                "/__local_phone/shop/cart", "/__local_phone/shop/equip",
                "/__local_phone/agenda/add", "/__local_phone/agenda/toggle",
                "/__local_phone/agenda/delete"):
            with STORE_LOCK:
                if self._handle_local_api("POST"):
                    return
        elif self._handle_local_api("POST"):
            return
        self.send_response(204)
        self.end_headers()

    def do_PUT(self):
        if self._handle_local_api("PUT"):
            return
        self.send_response(204)
        self.end_headers()

    def do_PATCH(self):
        if self._handle_local_api("PATCH"):
            return
        self.send_response(204)
        self.end_headers()

    def do_DELETE(self):
        if self._handle_local_api("DELETE"):
            return
        self.send_response(204)
        self.end_headers()

    def do_GET(self):
        if self._handle_local_api("GET"):
            return

        parsed = urllib.parse.urlsplit(self.path)
        if parsed.path == "/sw.js":
            sw_kill = (
                b"self.addEventListener('install',function(){self.skipWaiting();});\n"
                b"self.addEventListener('activate',function(e){\n"
                b"  e.waitUntil((async function(){\n"
                b"    try{var ks=await caches.keys();await Promise.all(ks.map(function(k){return caches.delete(k);}));}catch(err){}\n"
                b"    try{await self.registration.unregister();}catch(err){}\n"
                b"  })());\n"
                b"});\n"
            )
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.send_header("Content-Length", str(len(sw_kill)))
            self.end_headers()
            self.wfile.write(sw_kill)
            return
        if parsed.path in ("/manifest.json", "/manifest.webmanifest"):
            mf_bytes = json.dumps({
                "name": "Meirchat",
                "short_name": "Meirchat",
                "description": "Meirchat Yapay Zeka Karakter Sohbeti",
                "start_url": "/tr",
                "scope": "/",
                "display": "standalone",
                "background_color": "#000000",
                "theme_color": "#000000",
                "icons": [
                    {"src": "/meirchat/meirchat-icon-180.png", "sizes": "180x180", "type": "image/png", "purpose": "any maskable"},
                    {"src": "/meirchat/meirchat-icon.svg", "sizes": "any", "type": "image/svg+xml"},
                ],
            }, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/manifest+json; charset=utf-8")
            self.send_header("Content-Length", str(len(mf_bytes)))
            self.end_headers()
            self.wfile.write(mf_bytes)
            return
        if re.match(r"^/(?:[a-z]{2}/)?(?:create-image|image-create|gallery|my-gallery|media)(?:/.*)?$", parsed.path, re.I):
            self.send_response(302)
            self.send_header("Location", "/")
            self.end_headers()
            return
        if parsed.path == "/assets/CheckoutV2-CIFwgT7P.js":
            chk_path = os.path.join(SITE_DIR, "assets", "CheckoutV2-CIFwgT7P.js")
            if os.path.isfile(chk_path):
                if not hasattr(self.__class__, "_patched_checkout_v2_js"):
                    with open(chk_path, "rb") as f:
                        js_bytes = f.read()
                    js_bytes = js_bytes.replace(
                        b"Ri={MAX_METERS:15,MAX_CLOCKS:1,MAX_VISIBLE_METERS:8,",
                        b"Ri={MAX_METERS:30,MAX_CLOCKS:1,MAX_VISIBLE_METERS:12,",
                        1,
                    )
                    js_bytes = js_bytes.replace(
                        b"MAX_AI_QUESTIONS:60,",
                        b"MAX_AI_QUESTIONS:150,",
                        1,
                    )
                    js_bytes = js_bytes.replace(
                        b"MAX_COMBINED_RULES:30,",
                        b"MAX_COMBINED_RULES:60,",
                        1,
                    )
                    js_bytes = js_bytes.replace(
                        b"MAX_INSTRUCTION_TOKENS:1200,MAX_INSTRUCTION_TOKENS_HARD:1800,",
                        b"MAX_INSTRUCTION_TOKENS:3000,MAX_INSTRUCTION_TOKENS_HARD:4500,",
                        1,
                    )
                    js_bytes = js_bytes.replace(
                        b"W1e={NAME:20,HIGHLIGHT:1e3}",
                        b"W1e={NAME:20,HIGHLIGHT:3e3}",
                        1,
                    )
                    self.__class__._patched_checkout_v2_js = js_bytes
                out_js = self.__class__._patched_checkout_v2_js
                self.send_response(200)
                self.send_header("Content-Type", "application/javascript; charset=utf-8")
                self.send_header("Content-Length", str(len(out_js)))
                self.end_headers()
                self.wfile.write(out_js)
                return

        if parsed.path == "/assets/gpt-token-BBGVRPF2.js":
            gpt_tok_js = (
                b"function encode(text){\n"
                b"  if(!text||typeof text!=='string')return{tokens:[]};\n"
                b"  const parts=text.match(/\\s+|[A-Za-z0-9\\u00C0-\\u024F\\u0400-\\u04FF]+|[^\\sA-Za-z0-9\\u00C0-\\u024F\\u0400-\\u04FF]/g)||[];\n"
                b"  const tokens=[];\n"
                b"  for(let i=0;i<parts.length;i++){\n"
                b"    const p=parts[i];\n"
                b"    if(p.length<=4){tokens.push(i);}else{for(let j=0;j<p.length;j+=4){tokens.push(i*100+j);}}\n"
                b"  }\n"
                b"  return{tokens};\n"
                b"}\n"
                b"export{encode};\n"
                b"export const t={encode};\n"
                b"export default{encode};\n"
            )
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(gpt_tok_js)))
            self.end_headers()
            self.wfile.write(gpt_tok_js)
            return

        if parsed.path in LOCAL_IMAGE_FALLBACKS and os.path.isfile(LOCAL_IMAGE_FALLBACKS[parsed.path]):
            fpath = LOCAL_IMAGE_FALLBACKS[parsed.path]
            ctype = mimetypes.guess_type(fpath)[0] or "application/octet-stream"
            with open(fpath, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        target = self.translate_path(self.path)
        if os.path.abspath(target) == os.path.abspath(os.path.join(SITE_DIR, "index.html")):
            with open(target, "rb") as f:
                html = f.read()
            marker = b"<head>"
            if marker in html:
                html = html.replace(marker, marker + b"\n" + RUNTIME_SHIM, 1)
            html = html.replace(
                b'content="width=device-width, initial-scale=1.0, interactive-widget=resizes-content"',
                b'content="width=device-width, initial-scale=1.0, maximum-scale=1.0, viewport-fit=cover, interactive-widget=resizes-content"',
                1,
            )
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return
        super().do_GET()

    def translate_path(self, path):
        parsed = urllib.parse.urlsplit(path)
        raw_path = urllib.parse.unquote(parsed.path)
        norm = posixpath.normpath(raw_path)

        if norm == "/meirchat" or norm.startswith("/meirchat/"):
            rel = norm[len("/meirchat/"):] if norm.startswith("/meirchat/") else ""
            return os.path.join(MEIRCHAT_DIR, *rel.split("/")) if rel else MEIRCHAT_DIR

        if norm == "/uploads" or norm.startswith("/uploads/"):
            rel = norm[len("/uploads/"):] if norm.startswith("/uploads/") else ""
            safe = os.path.basename(rel) if rel else ""
            return os.path.join(UPLOADS_DIR, safe) if safe else UPLOADS_DIR

        if norm == "/_external" or norm.startswith("/_external/"):
            rel = norm[len("/_external/"):] if norm.startswith("/_external/") else ""
            return os.path.join(EXT_DIR, *rel.split("/")) if rel else EXT_DIR

        if norm == "/spicychat.ai" or norm.startswith("/spicychat.ai/"):
            rel = norm[len("/spicychat.ai/"):] if norm.startswith("/spicychat.ai/") else ""
            candidate = os.path.join(SITE_DIR, *rel.split("/")) if rel else SITE_DIR
            if os.path.exists(candidate):
                return candidate

        rel = norm.lstrip("/")
        candidate = os.path.join(SITE_DIR, *rel.split("/")) if rel else SITE_DIR

        if os.path.isfile(candidate):
            return candidate
        if os.path.isdir(candidate):
            idx = os.path.join(candidate, "index.html")
            if os.path.isfile(idx):
                return idx
            return candidate

        if rel and not os.path.splitext(rel)[1]:
            html_candidate = candidate + ".html"
            if os.path.isfile(html_candidate) and os.path.getsize(html_candidate) > 12000:
                return html_candidate
            return os.path.join(SITE_DIR, "index.html")

        return candidate

    def end_headers(self):
        private = getattr(self, "path", "").startswith("/__local_lms/backup/")
        self.send_header("Cache-Control", "no-store" if private else "no-cache")
        super().end_headers()

    def copyfile(self, source, outputfile):
        try:
            super().copyfile(source, outputfile)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def handle_one_request(self):
        try:
            super().handle_one_request()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            self.close_connection = True


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main(on_ready=None):
    import atexit
    import signal

    port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", "8090"))
    default_host = "0.0.0.0" if (os.environ.get("RENDER") or os.environ.get("PORT")) else "127.0.0.1"
    host = (os.environ.get("MEIRCHAT_HOST") or default_host).strip()
    if os.environ.get("MEIRCHAT_WARMUP") == "1" or os.environ.get("RENDER") or os.environ.get("RAILWAY_PROJECT_ID"):
        LMS_BRIDGE.warmup_async()
    server = ThreadingHTTPServer((host, port), SpicyChatHandler)
    atexit.register(CLOUD_SYNC.flush_sync)

    def _handle_term(signum, frame):
        try:
            CLOUD_SYNC.flush_sync()
        except Exception:
            pass
        raise SystemExit(0)

    try:
        signal.signal(signal.SIGTERM, _handle_term)
    except Exception:
        pass

    auth_mode = "SIFRE KORUMALI" if AUTH_PASSWORD else "Yerel (Sifresiz)"
    sync_mode = f"GitHub ({CLOUD_SYNC.repo}@{CLOUD_SYNC.branch})" if CLOUD_SYNC.enabled else "Kapali"
    print(f"Serving Meirchat on http://{host}:{port}/ | Erisim: {auth_mode} | Bulut Yedek: {sync_mode}", flush=True)
    try:
        if on_ready:
            on_ready()
        server.serve_forever()
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        try:
            CLOUD_SYNC.flush_sync()
        except Exception:
            pass
        server.server_close()


if __name__ == "__main__":
    main()
