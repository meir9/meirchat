"""Meirchat iPhone OS Backend Engine (Faz 1)
Working In-Story iPhone with:
- Real LLM-powered SMS / iMessage with epistemic isolation & auto-discovered contacts
- Live Rulebook-synced Bank app (balance, virtual card, IBAN, transfers, transaction log)
- Working Shop app (curated + AI-generated products, currency-scaled pricing, checkout, inventory, outfit equip)
- Dual-Tab Chrome:
    1) Hikâye Ağı (In-universe AI search & generated articles/profiles)
    2) Gerçek Web (Live DuckDuckGo search + SSRF-hardened Reader View)
"""
import copy
import html as html_lib
import ipaddress
import json
import re
import socket
import time
import urllib.parse
import urllib.request
import uuid

from meirchat_v2_engine import MemoryV2Engine

_TR_LOWER_MAP = str.maketrans("IİÇĞÖŞÜ", "ıiçğöşü")


def _tr_lower(s: str) -> str:
    return str(s or "").translate(_TR_LOWER_MAP).lower()


def _extract_json_block(raw: str):
    if not raw or not isinstance(raw, str):
        return None
    txt = raw.strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", txt, re.I)
    if m:
        txt = m.group(1).strip()
    for opener, closer in (("{", "}"), ("[", "]")):
        s_idx = txt.find(opener)
        e_idx = txt.rfind(closer)
        if s_idx != -1 and e_idx > s_idx:
            try:
                return json.loads(txt[s_idx : e_idx + 1])
            except Exception:
                pass
    try:
        return json.loads(txt)
    except Exception:
        return None


_MONEY_KEYS = (
    "para", "bakiye", "banka", "nakit", "cuzdan", "cüzdan",
    "hesap", "wallet", "money", "cash", "balance", "bank", "butce", "bütçe",
)
_DEBT_KEYS = ("borc", "borç", "debt", "kredi", "loan")
_OUTFIT_KEYS = (
    "gorunum", "görünüm", "kiyafet", "kıyafet", "giyim", "giysi",
    "outfit", "clothes", "appearance", "stil",
)

# Curated base catalog priced in TRY (automatically scaled cleanly for EUR/USD/GBP!)
BASE_SHOP_CATALOG = [
    # Kıyafet
    {"id": "shop-k1", "name": "Siyah Deri Ceket", "category": "Kıyafet", "price_try": 3200, "emoji": "🧥", "desc": "Slim fit hakiki deri ceket", "is_outfit": True},
    {"id": "shop-k2", "name": "Beyaz Oversize Tişört & Jean", "category": "Kıyafet", "price_try": 1450, "emoji": "👕", "desc": "Günlük rahat kombin", "is_outfit": True},
    {"id": "shop-k3", "name": "Lacivert İtalyan Takım Elbise", "category": "Kıyafet", "price_try": 9800, "emoji": "🤵", "desc": "Özel dikim şık takım", "is_outfit": True},
    {"id": "shop-k4", "name": "Kırmızı Saten Gece Elbisesi", "category": "Kıyafet", "price_try": 4600, "emoji": "👗", "desc": "Zarif akşam daveti elbisesi", "is_outfit": True},
    {"id": "shop-k5", "name": "Spor Eşofman Takımı", "category": "Kıyafet", "price_try": 1950, "emoji": "🏃", "desc": "Antrenman ve günlük kullanım", "is_outfit": True},
    {"id": "shop-k6", "name": "Güneş Gözlüğü (Polarize)", "category": "Kıyafet", "price_try": 2400, "emoji": "🕶️", "desc": "Klasik siyah çerçeve", "is_outfit": True},
    # Hediye
    {"id": "shop-h1", "name": "21'li Kırmızı Gül Buketi", "category": "Hediye", "price_try": 1100, "emoji": "🌹", "desc": "Özel not kartlı taze güller", "is_outfit": False},
    {"id": "shop-h2", "name": "Niş Parfüm (100 ml)", "category": "Hediye", "price_try": 4200, "emoji": "🧴", "desc": "Odunsu & vanilya notaları", "is_outfit": False},
    {"id": "shop-h3", "name": "Altın Kaplama İnce Kolye", "category": "Hediye", "price_try": 3600, "emoji": "📿", "desc": "Kadife kutuda zarif hediye", "is_outfit": False},
    {"id": "shop-h4", "name": "Belçika Çikolatası Kutusu", "category": "Hediye", "price_try": 750, "emoji": "🍫", "desc": "El yapımı pralin seçkisi", "is_outfit": False},
    {"id": "shop-h5", "name": "Vintage Kırmızı Şarap", "category": "Hediye", "price_try": 1600, "emoji": "🍷", "desc": "Akşam yemeği için özel seçki", "is_outfit": False},
    # Teknoloji
    {"id": "shop-t1", "name": "Kablosuz Kulaklık Pro", "category": "Teknoloji", "price_try": 6900, "emoji": "🎧", "desc": "Aktif gürültü engelleme", "is_outfit": False},
    {"id": "shop-t2", "name": "Akıllı Saat Ultra", "category": "Teknoloji", "price_try": 14500, "emoji": "⌚", "desc": "Titanyum kasa & nabız takibi", "is_outfit": False},
    {"id": "shop-t3", "name": "Ultra İnce Dizüstü Bilgisayar", "category": "Teknoloji", "price_try": 42000, "emoji": "💻", "desc": "14 inç OLED ekran", "is_outfit": False},
    {"id": "shop-t4", "name": "Taşınabilir Hızlı Şarj (20000mAh)", "category": "Teknoloji", "price_try": 1350, "emoji": "🔋", "desc": "MagSafe destekli powerbank", "is_outfit": False},
    # Yemek & İçecek
    {"id": "shop-y1", "name": "İki Kişilik Suşi & Ramen Paketi", "category": "Yemek", "price_try": 1400, "emoji": "🍣", "desc": "Sıcak eve teslim menü", "is_outfit": False},
    {"id": "shop-y2", "name": "Buzlu Latte & Kruvasan", "category": "Yemek", "price_try": 320, "emoji": "☕", "desc": "Taze çekilmiş espresso", "is_outfit": False},
    {"id": "shop-y3", "name": "Haftalık Market Sepeti", "category": "Yemek", "price_try": 2600, "emoji": "🛒", "desc": "Taze meyve, sebze ve temel gıda", "is_outfit": False},
    {"id": "shop-y4", "name": "Artisan Pizza & İçecek", "category": "Yemek", "price_try": 620, "emoji": "🍕", "desc": "Taş fırından sıcak teslimat", "is_outfit": False},
    # Lüks & Yaşam
    {"id": "shop-l1", "name": "Butik Otel Hafta Sonu Rezervasyonu", "category": "Lüks", "price_try": 16500, "emoji": "🏨", "desc": "Deniz manzaralı süit, 2 gece", "is_outfit": False},
    {"id": "shop-l2", "name": "VIP Kulüp & Masa Rezervasyonu", "category": "Lüks", "price_try": 12000, "emoji": "🥂", "desc": "Özel loca + şişe servisi", "is_outfit": False},
    {"id": "shop-l3", "name": "Özel Şoförlü VIP Transfer", "category": "Lüks", "price_try": 4800, "emoji": "🚘", "desc": "Günlük siyah Mercedes Vito", "is_outfit": False},
    {"id": "shop-l4", "name": "İsviçre Mekanik Kol Saati", "category": "Lüks", "price_try": 85000, "emoji": "💎", "desc": "Safir cam, otomatik mekanizma", "is_outfit": True},
]


def detect_currency_from_meter(meter_def: dict) -> str:
    if not isinstance(meter_def, dict):
        return "₺"
    raw = f"{meter_def.get('unit') or ''} {meter_def.get('label') or ''} {meter_def.get('name') or ''}"
    if "€" in raw or re.search(r"\beur\b|\beuro\b", raw, re.I):
        return "€"
    if "$" in raw or re.search(r"\busd\b|\bdolar\b|\bdollar\b", raw, re.I):
        return "$"
    if "£" in raw or re.search(r"\bgbp\b|\bsterlin\b", raw, re.I):
        return "£"
    if "₺" in raw or re.search(r"\btl\b|\btry\b", raw, re.I):
        return "₺"
    return "₺"


def _currency_scale_from_try(currency: str) -> float:
    if currency == "€":
        return 1.0 / 38.0
    if currency == "$":
        return 1.0 / 35.0
    if currency == "£":
        return 1.0 / 44.0
    return 1.0


def _round_nice_price(val: float, currency: str) -> float:
    if currency == "₺":
        if val >= 1000:
            return float(round(val / 50.0) * 50)
        return float(max(10, round(val / 10.0) * 10))
    if val >= 500:
        return float(round(val / 10.0) * 10)
    if val >= 50:
        return float(round(val / 5.0) * 5)
    return float(max(2, round(val)))


def scaled_catalog(currency: str, custom_items: list = None) -> list:
    scale = _currency_scale_from_try(currency)
    out = []
    for item in BASE_SHOP_CATALOG:
        p = _round_nice_price(item["price_try"] * scale, currency)
        out.append({
            "id": item["id"],
            "name": item["name"],
            "category": item["category"],
            "price": p,
            "currency": currency,
            "emoji": item["emoji"],
            "desc": item["desc"],
            "is_outfit": bool(item.get("is_outfit")),
        })
    for ci in (custom_items or []):
        if isinstance(ci, dict) and ci.get("id") and ci.get("name"):
            c_copy = dict(ci)
            c_copy["currency"] = currency
            out.append(c_copy)
    return out


def find_rulebook_meter(norm_rb: dict, keywords: tuple, exclude_keywords: tuple = (), types: tuple = ()):
    if not isinstance(norm_rb, dict):
        return None
    meters = norm_rb.get("meters") or []
    best = None
    for m in meters:
        if not isinstance(m, dict):
            continue
        mtype = str(m.get("type") or "").lower()
        if types and mtype not in types:
            continue
        hay = _tr_lower(f"{m.get('id') or ''} {m.get('label') or ''} {m.get('name') or ''}")
        if any(ex in hay for ex in exclude_keywords):
            continue
        if any(k in hay for k in keywords):
            best = m
            break
    return best


def get_or_init_phone(store: dict, conv_id: str, currency: str = "₺") -> dict:
    bucket = store.setdefault("conversation_phone", {})
    ph = bucket.get(conv_id)
    if not isinstance(ph, dict):
        seed_num = abs(hash(conv_id or "meirchat")) % 9000 + 1000
        ph = {
            "contacts": [],
            "threads": {},
            "bank": {
                "balance": 5000.0 if currency == "₺" else _round_nice_price(5000.0 * _currency_scale_from_try(currency), currency),
                "currency": currency,
                "card_last4": str(seed_num),
                "iban": f"TR{10 + (seed_num % 89)} 0006 2000 0014 {seed_num} 0048 {seed_num % 90 + 10}",
                "transactions": [],
            },
            "shop": {
                "cart": [],
                "inventory": [],
                "custom_catalog": [],
            },
            "chrome": {
                "story_history": [],
                "web_history": [],
            },
        }
        bucket[conv_id] = ph
    # Backfill any missing keys defensively
    ph.setdefault("contacts", [])
    ph.setdefault("threads", {})
    bank = ph.setdefault("bank", {})
    bank.setdefault("balance", 5000.0)
    bank.setdefault("currency", currency or "₺")
    bank.setdefault("card_last4", "4829")
    bank.setdefault("iban", "TR42 0006 2000 0014 8290 0048 29")
    bank.setdefault("transactions", [])
    shop = ph.setdefault("shop", {})
    shop.setdefault("cart", [])
    shop.setdefault("inventory", [])
    shop.setdefault("custom_catalog", [])
    ch = ph.setdefault("chrome", {})
    ch.setdefault("story_history", [])
    ch.setdefault("web_history", [])
    return ph


def discover_contacts(phone: dict, ch: dict = None, attached_lbs: list = None, psych_state: dict = None, user_name: str = "") -> list:
    """Build deduplicated contact list from character, sub_characters, Lorebook, psychology, and custom contacts."""
    out = []
    seen = set()
    user_low = _tr_lower(user_name).strip()

    def _add(name, role="", avatar_url="", emoji="👤", bio="", custom=False):
        nm = str(name or "").strip()
        if not nm or len(nm) < 2:
            return
        low = _tr_lower(nm)
        if low == user_low or low in seen:
            return
        seen.add(low)
        threads = phone.get("threads") or {}
        msgs = threads.get(nm) or next((v for k, v in threads.items() if _tr_lower(k) == low), [])
        last_msg = msgs[-1] if msgs else None
        unread = sum(1 for m in msgs if m.get("from") == "npc" and not m.get("read"))
        out.append({
            "name": nm,
            "role": str(role or "")[:60],
            "avatar_url": str(avatar_url or ""),
            "emoji": emoji or "👤",
            "bio": str(bio or "")[:600],
            "custom": bool(custom),
            "unread": unread,
            "message_count": len(msgs),
            "last_text": (last_msg.get("text") or "")[:70] if isinstance(last_msg, dict) else "",
            "last_ts": (last_msg.get("ts") or 0) if isinstance(last_msg, dict) else 0,
        })

    # 1. Sub-characters first (multi-character / group bots)
    if isinstance(ch, dict):
        subs = ch.get("sub_characters") or []
        for sc in subs:
            if isinstance(sc, dict) and sc.get("name"):
                _add(
                    sc.get("name"),
                    role=sc.get("title") or "Hikâye Karakteri",
                    avatar_url=sc.get("avatar_url") or "",
                    emoji="💬",
                    bio=sc.get("persona") or sc.get("description") or "",
                )
        # Main character (if not purely a generic world/family hub, or if no sub_characters)
        main_nm = str(ch.get("name") or "").strip()
        if main_nm and (not subs or len(subs) == 0):
            _add(
                main_nm,
                role=ch.get("title") or "Ana Karakter",
                avatar_url=ch.get("avatar_url") or "",
                emoji="⭐",
                bio=ch.get("persona") or ch.get("description") or "",
            )

    # 2. NPCs already tracked in Meirchat 2.0 Psychology Engine
    if isinstance(psych_state, dict):
        for npc_nm, npc_obj in (psych_state.get("characters") or {}).items():
            mood = (npc_obj or {}).get("mood") or ""
            _add(npc_nm, role=f"Ruh hâli: {mood}" if mood else "Hikâye Karakteri", emoji="❤️")

    # 3. Lorebook character entries (heuristic: person entries with human-like names or relationship keywords)
    _NON_PERSON_HINTS = (
        "ev", "villa", "daire", "okul", "hastane", "restoran", "kafe", "kulup", "kulüp",
        "stadyum", "stad", "park", "araba", "bmw", "mercedes", "otel", "şehir", "sehir",
        "miami", "istanbul", "kural", "ekonomi", "banka", "şirket", "sirket", "takım", "takim",
    )
    for lb in (attached_lbs or []):
        for ent in ((lb or {}).get("entries") or []):
            if not isinstance(ent, dict):
                continue
            enm = str(ent.get("name") or "").strip()
            econt = str(ent.get("content") or "").strip()
            if not enm or len(enm) > 36 or len(enm.split()) > 3:
                continue
            enm_low = _tr_lower(enm)
            if any(np in enm_low for np in _NON_PERSON_HINTS):
                continue
            # Check if content describes a person (age, gender, kinship, physical traits)
            c_low = _tr_lower(econt[:300])
            if re.search(r"\b(yaş|yas|kadın|kadin|erkek|kız|kiz|anne|baba|kardeş|kardes|sevgili|arkadaş|arkadas|komşu|komsu|patron|doktor|hoca|oyuncu|saç|sac|göz|goz|kişilik|kisilik)\b", c_low):
                _add(enm, role="Lorebook Kişisi", emoji="📖", bio=econt[:600])

    # 4. User custom contacts & any existing thread keys
    for c_item in (phone.get("contacts") or []):
        if isinstance(c_item, dict) and c_item.get("name"):
            _add(
                c_item.get("name"),
                role=c_item.get("role") or "Kişi",
                emoji=c_item.get("emoji") or "👤",
                bio=c_item.get("bio") or "",
                custom=True,
            )
    for t_name in (phone.get("threads") or {}).keys():
        _add(t_name, role="Mesaj Geçmişi", emoji="💬")

    # Sort: contacts with recent messages first, then original discovery order
    out.sort(key=lambda x: (0 if x["last_ts"] else 1, -int(x["last_ts"] or 0)))
    return out


def resolve_bank_state(phone: dict, norm_rb: dict = None, rb_snap: dict = None) -> dict:
    """Read live balance & currency from active Rulebook if available, else local phone bank."""
    bank = phone["bank"]
    money_meter = find_rulebook_meter(
        norm_rb, _MONEY_KEYS, exclude_keywords=_DEBT_KEYS, types=("number", "bar", "currency", "")
    )
    debt_meter = find_rulebook_meter(norm_rb, _DEBT_KEYS, types=("number", "bar", "currency", ""))

    linked_rb = False
    currency = bank.get("currency") or "₺"
    balance = float(bank.get("balance") or 0.0)
    meter_id = ""
    meter_label = "Ana Hesap"
    debt = 0.0

    if isinstance(money_meter, dict) and isinstance(rb_snap, dict):
        mid = str(money_meter.get("id") or "")
        mstate = (rb_snap.get("meters") or {}).get(mid)
        if isinstance(mstate, dict) and mstate.get("value") is not None:
            try:
                balance = float(mstate["value"])
                currency = detect_currency_from_meter(money_meter)
                bank["currency"] = currency
                linked_rb = True
                meter_id = mid
                meter_label = str(money_meter.get("label") or money_meter.get("name") or "Bakiye")
            except (TypeError, ValueError):
                pass

    if isinstance(debt_meter, dict) and isinstance(rb_snap, dict):
        did = str(debt_meter.get("id") or "")
        dstate = (rb_snap.get("meters") or {}).get(did)
        if isinstance(dstate, dict) and dstate.get("value") is not None:
            try:
                debt = float(dstate["value"])
            except (TypeError, ValueError):
                pass

    return {
        "balance": round(balance, 2),
        "debt": round(debt, 2),
        "currency": currency,
        "linked_rulebook": linked_rb,
        "meter_id": meter_id,
        "meter_label": meter_label,
        "card_last4": bank.get("card_last4") or "4829",
        "iban": bank.get("iban") or "TR42 0006 2000 0014 8290 0048 29",
        "transactions": list(bank.get("transactions") or [])[-30:],
    }


def apply_money_change(
    store: dict,
    conv: dict,
    phone: dict,
    norm_rb: dict,
    rb_snap: dict,
    delta: float,
    title: str,
    party: str = "",
    kind: str = "debit",
    story_time: str = "",
    require_sufficient: bool = True,
) -> tuple:
    """Apply a debit/credit atomically to live Rulebook (if linked) or local phone bank."""
    b_state = resolve_bank_state(phone, norm_rb, rb_snap)
    cur_bal = float(b_state["balance"])
    currency = b_state["currency"]
    new_bal = round(cur_bal + float(delta), 2)

    if require_sufficient and delta < 0 and new_bal < 0:
        return False, f"Yetersiz bakiye! Mevcut: {cur_bal:,.2f} {currency}, gerekli: {abs(delta):,.2f} {currency}", b_state

    cid = conv.get("conversation_id") or ""
    if b_state["linked_rulebook"] and b_state["meter_id"] and isinstance(rb_snap, dict):
        mid = b_state["meter_id"]
        rb_snap.setdefault("meters", {}).setdefault(mid, {})["value"] = new_bal
        rb_store = store.setdefault("conversation_rulebooks", {}).setdefault(cid, {})
        rb_store["snapshot"] = copy.deepcopy(rb_snap)
        # Also mirror into latest bot message snapshot so classic HUD updates immediately on reload!
        for msg in reversed(conv.get("messages") or []):
            if isinstance(msg, dict) and msg.get("role") == "bot" and isinstance(msg.get("rulebook"), dict):
                if msg["rulebook"].get("rulebook_id") == rb_snap.get("rulebook_id"):
                    msg["rulebook"].setdefault("meters", {}).setdefault(mid, {})["value"] = new_bal
                    break
        # Record into Meirchat 2.0 Rulebook history so 1-click Undo also works
        hist = store.setdefault("conversation_rb_history", {}).setdefault(cid, [])
        hist.append({
            "ts": int(time.time() * 1000),
            "reason": f"iPhone: {title[:60]}",
            "before_snapshot": None,
            "changes": [{"meter": b_state["meter_label"], "before": cur_bal, "after": new_bal}],
        })
        if len(hist) > 40:
            del hist[:-40]
    else:
        phone["bank"]["balance"] = new_bal
        phone["bank"]["currency"] = currency

    tx = {
        "id": f"tx-{uuid.uuid4().hex[:10]}",
        "kind": kind,
        "title": str(title)[:90],
        "party": str(party)[:60],
        "amount": round(float(delta), 2),
        "currency": currency,
        "balance_after": new_bal,
        "ts": int(time.time() * 1000),
        "story_time": str(story_time or ""),
    }
    txs = phone["bank"].setdefault("transactions", [])
    txs.append(tx)
    if len(txs) > 60:
        del txs[:-60]

    return True, tx, resolve_bank_state(phone, norm_rb, rb_snap)


def apply_outfit_to_rulebook(store: dict, conv: dict, norm_rb: dict, rb_snap: dict, outfit_name: str) -> bool:
    """When user equips a bought outfit from Inventory, sync it to Rulebook outfit meter if present."""
    outfit_meter = find_rulebook_meter(norm_rb, _OUTFIT_KEYS, types=("text", "string", "select", ""))
    if not isinstance(outfit_meter, dict) or not isinstance(rb_snap, dict):
        return False
    mid = str(outfit_meter.get("id") or "")
    mtype = str(outfit_meter.get("type") or "text").lower()
    if mtype == "select":
        return False
    cid = conv.get("conversation_id") or ""
    rb_snap.setdefault("meters", {}).setdefault(mid, {})["text"] = str(outfit_name)[:180]
    rb_snap["meters"][mid]["_user_modified"] = True
    store.setdefault("conversation_rulebooks", {}).setdefault(cid, {})["snapshot"] = copy.deepcopy(rb_snap)
    for msg in reversed(conv.get("messages") or []):
        if isinstance(msg, dict) and msg.get("role") == "bot" and isinstance(msg.get("rulebook"), dict):
            if msg["rulebook"].get("rulebook_id") == rb_snap.get("rulebook_id"):
                msg["rulebook"].setdefault("meters", {}).setdefault(mid, {})["text"] = str(outfit_name)[:180]
                break
    return True


def append_story_memory(store: dict, conv_id: str, content: str, owners: list, is_pinned: bool = False):
    mems = store.setdefault("conversation_memories", {}).setdefault(conv_id, [])
    if not isinstance(mems, list):
        mems = []
        store["conversation_memories"][conv_id] = mems
    clean_owners = [str(o).strip() for o in (owners or []) if str(o).strip()][:5]
    mems.append({
        "id": f"mem-{uuid.uuid4()}",
        "conversation_id": conv_id,
        "content": str(content)[:420],
        "category": MemoryV2Engine.classify_category(content),
        "known_by": list(clean_owners),
        "owners": list(clean_owners),
        "is_pinned": bool(is_pinned),
        "memory_type": "auto",
        "rating": None,
        "reason": None,
        "corrected": False,
        "createdAt": int(time.time() * 1000),
        "is_last_id": False,
    })


def send_sms_message(
    store: dict,
    conv: dict,
    phone: dict,
    contact_name: str,
    text: str,
    ch: dict,
    persona: dict,
    attached_lbs: list,
    psych_state: dict,
    world_state: dict,
    story_time: str,
    lms_bridge,
) -> dict:
    """Send SMS to an in-story character and generate an authentic, epistemically isolated LLM reply."""
    cid = conv.get("conversation_id") or ""
    user_name = str((persona or {}).get("name") or "Deniz").strip()
    target = str(contact_name or "").strip()[:60]
    msg_txt = str(text or "").strip()[:800]
    if not target or not msg_txt:
        return {"ok": False, "error": "Kişi ve mesaj metni gerekli."}

    # Ensure contact bio is available
    contacts = discover_contacts(phone, ch, attached_lbs, psych_state, user_name=user_name)
    c_info = next((c for c in contacts if _tr_lower(c["name"]) == _tr_lower(target)), None)
    canonical_name = c_info["name"] if c_info else target
    npc_bio = (c_info or {}).get("bio") or ""

    threads = phone.setdefault("threads", {})
    thread = threads.setdefault(canonical_name, [])
    now_ms = int(time.time() * 1000)

    # Mark prior incoming messages as read
    for m in thread:
        if m.get("from") == "npc":
            m["read"] = True

    user_bubble = {
        "id": f"sms-{uuid.uuid4().hex[:10]}",
        "from": "user",
        "text": msg_txt,
        "ts": now_ms,
        "story_time": story_time,
        "read": True,
    }
    thread.append(user_bubble)

    # Build epistemically isolated context for this NPC ONLY!
    all_mems = (store.get("conversation_memories") or {}).get(cid) or []
    visible_mems, _ = MemoryV2Engine.apply_epistemic_isolation(
        all_mems, scene_npcs=[canonical_name], user_name=user_name, char_name=canonical_name
    )
    mem_lines = [f"- {m.get('content', '')}" for m in visible_mems[-10:] if isinstance(m, dict) and m.get("content")]

    npc_psych = ((psych_state or {}).get("characters") or {}).get(canonical_name) or {}
    psych_str = ""
    if isinstance(npc_psych, dict) and npc_psych.get("axes"):
        ax = npc_psych["axes"]
        psych_str = (
            f"Mood: {npc_psych.get('mood', 'dengeli')} | "
            f"Trust:{ax.get('trust', 50)} Love:{ax.get('love', 30)} Attraction:{ax.get('attraction', 30)} "
            f"Anger:{ax.get('anger', 5)} Jealousy:{ax.get('jealousy', 10)} Stress:{ax.get('stress', 20)}"
        )

    recent_chat = []
    for cm in (conv.get("messages") or [])[-4:]:
        if isinstance(cm, dict) and cm.get("content"):
            who = user_name if cm.get("role") == "user" else (ch or {}).get("name") or "Anlatıcı"
            recent_chat.append(f"{who}: {str(cm['content'])[:260]}")

    recent_sms = [
        f"{user_name if sm.get('from') == 'user' else canonical_name}: {sm.get('text', '')}"
        for sm in thread[-10:]
    ]

    w_loc = (world_state or {}).get("location") or ""
    w_weather = (world_state or {}).get("weather") or ""
    sys_p = (
        f"You are roleplaying strictly as **{canonical_name}** replying to a private SMS / WhatsApp text from **{user_name}**.\n"
        "OUTPUT RULES:\n"
        "- Write 100% natural, colloquial, realistic TURKISH phone text message (1 to 3 short sentences max).\n"
        "- Stay 100% faithful to the character's personality, mood, age, relationship, and boundaries (can refuse, tease, get annoyed, flirt, be busy, or be explicit/uncensored if the scene warrants it).\n"
        "- NEVER write narrator stage directions, asterisks, quotes around the whole message, or speaker prefix (just the exact SMS text!).\n"
        "- ONLY know what this character has witnessed, heard, or texted before — NEVER leak secrets they don't know.\n"
    )
    usr_p = (
        f"Character Profile ({canonical_name}): {npc_bio or 'Story character'}\n"
        f"User Profile ({user_name}): {str((persona or {}).get('description') or '')[:350]}\n"
        f"Current Story Time/Place: {story_time or 'Now'} | {w_loc} {w_weather}\n"
        + (f"Character Psychology: {psych_str}\n" if psych_str else "")
        + ("Known Memories:\n" + "\n".join(mem_lines) + "\n" if mem_lines else "")
        + ("Recent Story Scene:\n" + "\n".join(recent_chat) + "\n" if recent_chat else "")
        + "SMS Thread:\n" + "\n".join(recent_sms) + "\n\n"
        f"Write ONLY {canonical_name}'s immediate Turkish SMS reply:"
    )

    ok_llm, raw_reply = lms_bridge._complete_utility_llm(
        sys_p, usr_p, max_tokens=200, temperature=0.82, allow_horde=True, allow_colab=True
    )
    reply_txt = ""
    if ok_llm and raw_reply:
        reply_txt = str(raw_reply).strip()
        # Clean accidental prefix like "Valeria: ..." or wrapping quotes
        reply_txt = re.sub(rf"^{re.escape(canonical_name)}\s*[:\-]\s*", "", reply_txt, flags=re.I).strip()
        if len(reply_txt) >= 2 and reply_txt[0] in ('"', "“") and reply_txt[-1] in ('"', "”"):
            reply_txt = reply_txt[1:-1].strip()
        reply_txt = reply_txt[:600]

    if not reply_txt:
        reply_txt = "Şu an müsait değilim, birazdan döneceğim. (Aktif AI bağlantısı kapalıysa Bağlantı sekmesinden bir model seç.)"

    npc_bubble = {
        "id": f"sms-{uuid.uuid4().hex[:10]}",
        "from": "npc",
        "text": reply_txt,
        "ts": now_ms + 500,
        "story_time": story_time,
        "read": True,
        "ai_generated": bool(ok_llm),
    }
    thread.append(npc_bubble)
    if len(thread) > 80:
        del thread[:-80]

    # Save private SMS exchange into conversation memories with STRICT epistemic ownership [user_name, canonical_name]
    if ok_llm and len(msg_txt) >= 6:
        append_story_memory(
            store,
            cid,
            f"Gizli telefon mesajı ({user_name} ↔ {canonical_name}): {user_name} '{msg_txt[:110]}' yazdı, {canonical_name} '{reply_txt[:110]}' diye yanıt verdi.",
            owners=[user_name, canonical_name],
            is_pinned=False,
        )

    return {
        "ok": True,
        "contact": canonical_name,
        "user_message": user_bubble,
        "reply": npc_bubble,
        "thread": thread[-40:],
    }


def shop_search_or_generate(phone: dict, query: str, currency: str, lms_bridge) -> list:
    """Search curated catalog; if query has few matches, generate realistic priced items via LLM or fallback."""
    q = str(query or "").strip()
    cat = scaled_catalog(currency, phone["shop"].get("custom_catalog"))
    if not q:
        return cat
    ql = _tr_lower(q)
    matches = [
        it for it in cat
        if ql in _tr_lower(it.get("name", ""))
        or ql in _tr_lower(it.get("category", ""))
        or ql in _tr_lower(it.get("desc", ""))
    ]
    if len(matches) >= 2:
        return matches

    # Ask active LLM to invent 3 realistic priced items in the active currency!
    sys_p = (
        f"You are an e-commerce product generator for a realistic roleplay shopping app. Currency: {currency}.\n"
        "Generate 3 realistic Turkish products matching the user's search query with realistic market prices in the specified currency.\n"
        'Return ONLY a JSON array: [{"name": "...", "category": "Kıyafet|Hediye|Teknoloji|Yemek|Lüks|Genel", "price": 1200, "emoji": "🛍️", "desc": "short Turkish description", "is_outfit": false}]'
    )
    ok_llm, raw = lms_bridge._complete_utility_llm(
        sys_p, f"Search query: {q}\nCurrency: {currency}", max_tokens=320, temperature=0.5, allow_horde=True, allow_colab=True
    )
    generated = []
    parsed = _extract_json_block(raw) if ok_llm else None
    if isinstance(parsed, list):
        for obj in parsed[:3]:
            if not isinstance(obj, dict) or not obj.get("name"):
                continue
            try:
                pr = max(1.0, round(float(obj.get("price") or 100), 2))
            except (TypeError, ValueError):
                pr = _round_nice_price(1000 * _currency_scale_from_try(currency), currency)
            item = {
                "id": f"shop-ai-{uuid.uuid4().hex[:8]}",
                "name": str(obj["name"]).strip()[:70],
                "category": str(obj.get("category") or "Genel").strip()[:24],
                "price": pr,
                "currency": currency,
                "emoji": str(obj.get("emoji") or "🛍️")[:4],
                "desc": str(obj.get("desc") or "Özel mağaza ürünü").strip()[:100],
                "is_outfit": bool(obj.get("is_outfit")),
            }
            generated.append(item)

    if not generated:
        # Clean deterministic fallback so shopping works even offline!
        base_p = _round_nice_price(1500 * _currency_scale_from_try(currency), currency)
        is_out = any(w in ql for w in ("ceket", "elbise", "tişört", "tisort", "pantolon", "gömlek", "gomlek", "ayakkabı", "ayakkabi", "takım", "takim", "mont", "etek"))
        generated = [
            {
                "id": f"shop-c-{uuid.uuid4().hex[:8]}",
                "name": q.title()[:65],
                "category": "Kıyafet" if is_out else "Genel",
                "price": base_p,
                "currency": currency,
                "emoji": "👕" if is_out else "🛍️",
                "desc": "Standart mağaza ürünü — hızlı teslimat",
                "is_outfit": is_out,
            },
            {
                "id": f"shop-c-{uuid.uuid4().hex[:8]}",
                "name": f"{q.title()[:52]} (Premium)",
                "category": "Kıyafet" if is_out else "Lüks",
                "price": round(base_p * 2.4, 2),
                "currency": currency,
                "emoji": "✨",
                "desc": "Üst segment özel seri",
                "is_outfit": is_out,
            },
        ]

    custom_cat = phone["shop"].setdefault("custom_catalog", [])
    custom_cat.extend(generated)
    if len(custom_cat) > 30:
        del custom_cat[:-30]
    return generated + matches


def chrome_story_search(
    phone: dict,
    query: str,
    ch: dict,
    world_state: dict,
    story_time: str,
    attached_lbs: list,
    lms_bridge,
) -> dict:
    """Tab 1: In-Universe AI Internet search generating realistic Turkish web results for the story world."""
    q = str(query or "").strip()[:180]
    if not q:
        return {"ok": False, "error": "Arama kelimesi girin."}

    w_loc = (world_state or {}).get("location") or "Şehir"
    w_date = (world_state or {}).get("date") or ""
    w_weather = (world_state or {}).get("weather") or ""
    lb_names = [
        str(ent.get("name") or "")
        for lb in (attached_lbs or [])
        for ent in ((lb or {}).get("entries") or [])[:10]
        if isinstance(ent, dict) and ent.get("name")
    ][:12]

    sys_p = (
        "You are an in-universe search engine (Google/Chrome) inside a realistic Turkish roleplay world.\n"
        "Generate realistic Turkish search results consistent with the story's setting, date, location, and characters.\n"
        "Return ONLY valid JSON:\n"
        '{"featured_title":"...","featured_summary":"2-3 concise sentences in Turkish","results":[{"site":"haberler.com","url":"https://haberler.com/...","title":"...","snippet":"..."}]}'
    )
    usr_p = (
        f"Story World: {str((ch or {}).get('name') or 'Hikâye')} | Location: {w_loc} | Date/Time: {w_date} {story_time} | Weather: {w_weather}\n"
        + (f"World Entities: {', '.join(lb_names)}\n" if lb_names else "")
        + f"User Chrome Search Query: {q}\n"
        "Generate 4 realistic in-universe Turkish search results + 1 featured overview."
    )

    ok_llm, raw = lms_bridge._complete_utility_llm(
        sys_p, usr_p, max_tokens=520, temperature=0.65, allow_horde=True, allow_colab=True
    )
    parsed = _extract_json_block(raw) if ok_llm else None
    results = []
    featured_title = q
    featured_summary = ""
    if isinstance(parsed, dict):
        featured_title = str(parsed.get("featured_title") or q)[:100]
        featured_summary = str(parsed.get("featured_summary") or "")[:450]
        for r in (parsed.get("results") or [])[:5]:
            if isinstance(r, dict) and r.get("title"):
                results.append({
                    "site": str(r.get("site") or "meirweb.tr")[:50],
                    "url": str(r.get("url") or f"https://meirweb.tr/{urllib.parse.quote(q)}")[:180],
                    "title": str(r.get("title"))[:110],
                    "snippet": str(r.get("snippet") or "")[:240],
                })

    if not results:
        slug = re.sub(r"[^a-z0-9]+", "-", _tr_lower(q)).strip("-") or "arama"
        featured_summary = f"{w_loc} bölgesinde '{q}' araması için hikâye evreni sonuçları listelendi ({w_date or 'güncel'})."
        results = [
            {
                "site": "sehirrehberi.tr",
                "url": f"https://sehirrehberi.tr/{slug}",
                "title": f"{q} — {w_loc} Rehberi & Güncel Bilgiler",
                "snippet": f"{w_loc} çevresinde {q} ile ilgili öne çıkan adresler, kullanıcı yorumları ve çalışma saatleri.",
            },
            {
                "site": "gundemhaber.tr",
                "url": f"https://gundemhaber.tr/haber/{slug}",
                "title": f"{q} hakkında son gelişmeler",
                "snippet": "Yerel kaynaklardan derlenen en güncel haberler ve detaylar.",
            },
            {
                "site": "sosyalag.app",
                "url": f"https://sosyalag.app/ara/{slug}",
                "title": f"#{slug} — Sosyal Paylaşımlar",
                "snippet": f"{q} etiketiyle paylaşılan son gönderiler ve profiller.",
            },
        ]

    entry = {
        "id": f"cs-{uuid.uuid4().hex[:8]}",
        "query": q,
        "featured_title": featured_title,
        "featured_summary": featured_summary,
        "results": results,
        "ai_generated": bool(ok_llm and isinstance(parsed, dict)),
        "ts": int(time.time() * 1000),
    }
    hist = phone["chrome"].setdefault("story_history", [])
    hist.append(entry)
    if len(hist) > 20:
        del hist[:-20]
    return {"ok": True, "entry": entry}


def chrome_story_open_page(
    query: str,
    title: str,
    url: str,
    snippet: str,
    ch: dict,
    world_state: dict,
    story_time: str,
    lms_bridge,
) -> dict:
    """Open a full generated in-universe article/venue/profile page inside Tab 1 (Hikâye Ağı)."""
    sys_p = (
        "You are rendering a realistic Turkish webpage inside a roleplay iPhone Chrome browser.\n"
        "Write an authentic, concise Turkish webpage body (3-5 short paragraphs, natural journalism/review/profile style, no markdown code blocks)."
    )
    usr_p = (
        f"Story World: {str((ch or {}).get('name') or 'Hikâye')} | Location: {(world_state or {}).get('location') or ''} | Time: {story_time}\n"
        f"URL: {url}\nTitle: {title}\nSnippet: {snippet}\nSearch Query: {query}\n"
        "Write the Turkish webpage content:"
    )
    ok_llm, raw = lms_bridge._complete_utility_llm(
        sys_p, usr_p, max_tokens=420, temperature=0.7, allow_horde=True, allow_colab=True
    )
    body = str(raw or "").strip() if ok_llm else ""
    if not body:
        body = f"{snippet}\n\nBu sayfa hikâye evrenindeki '{title}' kaydının özet görünümüdür. Daha zengin hikâye sayfaları için aktif bir AI bağlantısı kullanabilirsin."
    return {"ok": True, "title": title, "url": url, "body": body[:2500]}


def _is_safe_public_url(raw_url: str) -> tuple:
    """Strict SSRF protection: allow ONLY public http/https URLs (block localhost/private/link-local IPs)."""
    try:
        u = urllib.parse.urlsplit(str(raw_url or "").strip())
    except Exception:
        return False, "Geçersiz URL."
    if u.scheme not in ("http", "https") or not u.hostname:
        return False, "Yalnızca http:// veya https:// adresleri açılabilir."
    host = u.hostname.lower().strip(".")
    if host in ("localhost", "localhost.localdomain") or host.endswith(".local") or host.endswith(".internal"):
        return False, "Yerel ağ adresleri güvenlik nedeniyle engellendi."
    try:
        infos = socket.getaddrinfo(host, u.port or (443 if u.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
    except OSError:
        return False, "Site adresi çözümlenemedi."
    if not infos:
        return False, "Site adresi bulunamadı."
    for info in infos:
        ip_str = info[4][0]
        try:
            ip = ipaddress.ip_address(ip_str)
        except ValueError:
            return False, "Geçersiz IP adresi."
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified:
            return False, "Özel/yerel IP adresleri güvenlik nedeniyle engellendi."
    return True, u.geturl()


def _strip_html_tags(s: str) -> str:
    txt = re.sub(r"<[^>]+>", " ", s or "")
    txt = html_lib.unescape(txt)
    return re.sub(r"\s+", " ", txt).strip()


def chrome_real_web_search(phone: dict, query: str) -> dict:
    """Tab 2: Real live web search via DuckDuckGo HTML/Instant API (zero CORS/X-Frame-Options issues)."""
    q = str(query or "").strip()[:180]
    if not q:
        return {"ok": False, "error": "Arama kelimesi girin."}

    results = []
    summary = ""
    err_note = ""
    ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"

    # 1. DuckDuckGo HTML endpoint (returns real live web search links & snippets)
    try:
        ddg_url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote_plus(q)
        req = urllib.request.Request(ddg_url, headers={"User-Agent": ua, "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.7"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            page = resp.read(300_000).decode("utf-8", errors="replace")
        # Extract result links and snippets
        blocks = re.findall(
            r'<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>([\s\S]*?)</a>[\s\S]*?(?:<a[^>]*class="result__snippet"[^>]*>([\s\S]*?)</a>|<div[^>]*class="result__snippet"[^>]*>([\s\S]*?)</div>)?',
            page,
            flags=re.I,
        )
        for href, raw_title, sn1, sn2 in blocks[:8]:
            real_url = html_lib.unescape(href)
            if "uddg=" in real_url:
                qs = urllib.parse.parse_qs(urllib.parse.urlsplit(real_url).query)
                if qs.get("uddg"):
                    real_url = qs["uddg"][0]
            if not real_url.startswith(("http://", "https://")):
                continue
            title = _strip_html_tags(raw_title)
            snippet = _strip_html_tags(sn1 or sn2 or "")
            host = urllib.parse.urlsplit(real_url).hostname or ""
            if title:
                results.append({
                    "site": host[:60],
                    "url": real_url[:400],
                    "title": title[:140],
                    "snippet": snippet[:260],
                })
    except Exception as exc:
        err_note = str(exc)[:120]

    # 2. Fallback / Supplement via DuckDuckGo Instant Answer JSON API
    if len(results) < 2:
        try:
            ia_url = "https://api.duckduckgo.com/?q=" + urllib.parse.quote_plus(q) + "&format=json&no_html=1&skip_disambig=1"
            req2 = urllib.request.Request(ia_url, headers={"User-Agent": ua})
            with urllib.request.urlopen(req2, timeout=6) as resp2:
                ia = json.loads(resp2.read(200_000).decode("utf-8", errors="replace"))
            if ia.get("AbstractText"):
                summary = str(ia["AbstractText"])[:450]
            if ia.get("AbstractURL") and ia.get("Heading"):
                results.insert(0, {
                    "site": urllib.parse.urlsplit(ia["AbstractURL"]).hostname or "web",
                    "url": ia["AbstractURL"],
                    "title": str(ia["Heading"])[:140],
                    "snippet": summary[:260],
                })
            for rt in (ia.get("RelatedTopics") or [])[:6]:
                if isinstance(rt, dict) and rt.get("FirstURL") and rt.get("Text"):
                    results.append({
                        "site": urllib.parse.urlsplit(rt["FirstURL"]).hostname or "web",
                        "url": rt["FirstURL"],
                        "title": str(rt["Text"]).split(" - ", 1)[0][:120],
                        "snippet": str(rt["Text"])[:240],
                    })
        except Exception:
            pass

    entry = {
        "id": f"cw-{uuid.uuid4().hex[:8]}",
        "query": q,
        "summary": summary,
        "results": results[:8],
        "error_note": err_note if not results else "",
        "ts": int(time.time() * 1000),
    }
    hist = phone["chrome"].setdefault("web_history", [])
    hist.append(entry)
    if len(hist) > 20:
        del hist[:-20]
    return {"ok": True, "entry": entry}


def chrome_real_web_read(raw_url: str) -> dict:
    """SSRF-safe Reader Mode for real public web URLs inside the iPhone Chrome screen."""
    ok, res = _is_safe_public_url(raw_url)
    if not ok:
        return {"ok": False, "error": res}
    safe_url = res
    ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
    try:
        req = urllib.request.Request(safe_url, headers={"User-Agent": ua, "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.7"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            ctype = str(resp.headers.get("Content-Type") or "").lower()
            if "text/html" not in ctype and "text/plain" not in ctype and "application/xhtml" not in ctype:
                return {"ok": False, "error": "Bu bağlantı metin sayfası değil; yeni sekmede açabilirsin."}
            raw_html = resp.read(400_000).decode("utf-8", errors="replace")
    except Exception as exc:
        return {"ok": False, "error": f"Sayfa yüklenemedi: {str(exc)[:120]}"}

    title_m = re.search(r"<title[^>]*>([\s\S]*?)</title>", raw_html, re.I)
    title = _strip_html_tags(title_m.group(1))[:140] if title_m else (urllib.parse.urlsplit(safe_url).hostname or safe_url)

    cleaned = re.sub(r"<(script|style|noscript|svg|nav|footer|header|aside|form|iframe)[^>]*>[\s\S]*?</\1>", " ", raw_html, flags=re.I)
    paras = []
    for m in re.finditer(r"<(?:p|h1|h2|h3|li|article)[^>]*>([\s\S]*?)</(?:p|h1|h2|h3|li|article)>", cleaned, flags=re.I):
        t = _strip_html_tags(m.group(1))
        if len(t) >= 35 and t not in paras:
            paras.append(t)
        if len(paras) >= 18:
            break
    if not paras:
        plain = _strip_html_tags(cleaned)[:2200]
        body = plain or "Sayfa içeriği çıkarılamadı; yeni sekmede açabilirsin."
    else:
        body = "\n\n".join(paras)[:3500]
    return {"ok": True, "title": title, "url": safe_url, "body": body}
