"""Nightlife & Private Vault iPhone OS apps for Meirchat (strictly fictional 18+ RP).

Includes three cohesive, fully synchronized virtual apps:
1. Velvet (`velvet`): VIP adult (21+) companion & escort/refakat booking service with both
   female and male fictional profiles, city/gender/search filtering, discreet MeirBank cash
   or credit card checkout, Agenda sync, SMS/Telefon contact sync, Rulebook Undo (`purchase_id`),
   and epistemically isolated private story memories.
2. AfterDark (`afterdark`): VIP nightlife, rooftop, speakeasy & lounge reservation service with
   guest list / table / VIP booth booking, dress code info, MeirBank/credit checkout, Agenda sync,
   Uber Ride handoff, Rulebook Undo (`purchase_id`), and private story context.
3. Kasa (`vault`): 4-digit PIN-locked private vault for secrets, alibis, discreet expense notes,
   and private journal entries with strict epistemic isolation (never auto-leaked to NPCs).
"""
import hashlib
import re
import time
import uuid

import phone_credit
import phone_os

# Strictly fictional 21+ adult companion catalog (female & male). Tasteful, non-explicit RP metadata.
VELVET_PROFILES = [
    {"id": "vlv-f01", "name": "Aylin Karadağ", "gender": "female", "age": 25, "city": "İstanbul", "district": "Nişantaşı",
     "languages": ["TR", "EN", "FR"], "style": "Zarif & Sofistike", "rate_try": 8500, "rating": 4.9,
     "available": True, "palette": ["#9f1239", "#4c0519"],
     "bio": "Sanat tarihi mezunu, gala ve özel akşam yemeklerinde sıcak sohbetiyle öne çıkan zarif eşlikçi."},
    {"id": "vlv-f02", "name": "Selin Erdem", "gender": "female", "age": 24, "city": "İstanbul", "district": "Bebek",
     "languages": ["TR", "EN"], "style": "Enerjik & Gece Hayatı", "rate_try": 7500, "rating": 4.8,
     "available": True, "palette": ["#be185d", "#3b0764"],
     "bio": "Kokteyl barlar, Boğaz geceleri ve yüksek enerjili davetler için neşeli ve rahat eşlikçi."},
    {"id": "vlv-f03", "name": "Dilara Soylu", "gender": "female", "age": 28, "city": "İstanbul", "district": "Zorlu / Beşiktaş",
     "languages": ["TR", "EN", "IT"], "style": "Lüks & İş Davetleri", "rate_try": 12000, "rating": 5.0,
     "available": True, "palette": ["#7e22ce", "#1e1b4b"],
     "bio": "Protokol ve iş yemeklerinde kusursuz uyum sağlayan, yüksek gizlilik odaklı VIP refakatçi."},
    {"id": "vlv-f04", "name": "Elina Morozova", "gender": "female", "age": 26, "city": "İstanbul", "district": "Kuruçeşme",
     "languages": ["EN", "RU", "TR"], "style": "Moda & Kokteyl", "rate_try": 11000, "rating": 4.9,
     "available": True, "palette": ["#b45309", "#451a03"],
     "bio": "Moda çekimleri ve özel davetlere alışık, esprili ve özgüvenli akşam eşlikçisi."},
    {"id": "vlv-f05", "name": "Camille Laurent", "gender": "female", "age": 29, "city": "Paris", "district": "8e / Champs-Élysées",
     "languages": ["FR", "EN"], "style": "Klasik & Romantik", "rate_try": 16500, "rating": 4.9,
     "available": True, "palette": ["#881337", "#1f2937"],
     "bio": "Paris fine-dining geceleri ve hafta sonu kaçamakları için kültürlü, şık eşlikçi."},
    {"id": "vlv-f06", "name": "Sofia Conti", "gender": "female", "age": 27, "city": "Milano", "district": "Brera",
     "languages": ["IT", "EN"], "style": "Defile & Aperitivo", "rate_try": 14500, "rating": 4.8,
     "available": True, "palette": ["#9d174d", "#18181b"],
     "bio": "Milano moda haftaları ve seçkin restoran buluşmalarında doğal enerjisiyle bilinir."},
    {"id": "vlv-f07", "name": "Yasmin Al-Mansoor", "gender": "female", "age": 26, "city": "Dubai", "district": "Downtown",
     "languages": ["EN", "AR", "FR"], "style": "Ultra-VIP & Yat", "rate_try": 22000, "rating": 5.0,
     "available": True, "palette": ["#a16207", "#0f172a"],
     "bio": "Yat geceleri, rooftop lounge ve özel seyahat organizasyonlarında üst düzey refakatçi."},
    {"id": "vlv-f08", "name": "Lara Demirtaş", "gender": "female", "age": 23, "city": "Bodrum", "district": "Yalıkavak",
     "languages": ["TR", "EN"], "style": "Sahil & Yaz Gecesi", "rate_try": 9500, "rating": 4.7,
     "available": True, "palette": ["#0f766e", "#164e63"],
     "bio": "Marina akşamları, gün batımı yemekleri ve yaz partilerinde samimi, eğlenceli eşlikçi."},
    {"id": "vlv-m01", "name": "Emre Aksoy", "gender": "male", "age": 28, "city": "İstanbul", "district": "Bebek",
     "languages": ["TR", "EN"], "style": "Centilmen & Atletik", "rate_try": 8000, "rating": 4.9,
     "available": True, "palette": ["#1d4ed8", "#0f172a"],
     "bio": "Smokinli galalar, özel akşam yemekleri ve şehir turları için bakımlı, dikkatli eşlikçi."},
    {"id": "vlv-m02", "name": "Kaan Yıldırım", "gender": "male", "age": 31, "city": "İstanbul", "district": "Nişantaşı",
     "languages": ["TR", "EN", "DE"], "style": "Klasik & Güven Verici", "rate_try": 10500, "rating": 5.0,
     "available": True, "palette": ["#334155", "#020617"],
     "bio": "İş davetleri ve sakin akşam buluşmalarında güçlü iletişimi ve gizliliğiyle tercih edilir."},
    {"id": "vlv-m03", "name": "Mert Çelik", "gender": "male", "age": 26, "city": "İstanbul", "district": "Karaköy",
     "languages": ["TR", "EN"], "style": "Karizmatik & Gece Hayatı", "rate_try": 7000, "rating": 4.8,
     "available": True, "palette": ["#4338ca", "#1e1b4b"],
     "bio": "Konser, kulüp ve spontane gece planlarında enerjik ve uyumlu refakatçi."},
    {"id": "vlv-m04", "name": "Arda Yılmaz", "gender": "male", "age": 29, "city": "Bodrum", "district": "Türkbükü",
     "languages": ["TR", "EN", "ES"], "style": "Yazlık & Sportif", "rate_try": 9000, "rating": 4.8,
     "available": True, "palette": ["#0369a1", "#0c4a6e"],
     "bio": "Tekne turları, beach club davetleri ve sahil akşamları için keyifli yol arkadaşı."},
    {"id": "vlv-m05", "name": "Lorenzo Ricci", "gender": "male", "age": 30, "city": "Milano", "district": "Quadrilatero",
     "languages": ["IT", "EN", "FR"], "style": "İtalyan Şıklık", "rate_try": 14000, "rating": 4.9,
     "available": True, "palette": ["#7c2d12", "#1c1917"],
     "bio": "Opera, gala ve özel hafta sonu seyahatleri için zarif ve esprili İtalyan eşlikçi."},
    {"id": "vlv-m06", "name": "Julian Mercer", "gender": "male", "age": 33, "city": "Londra", "district": "Mayfair",
     "languages": ["EN", "FR"], "style": "Modern Aristokrat", "rate_try": 17500, "rating": 5.0,
     "available": True, "palette": ["#1e3a8a", "#0f172a"],
     "bio": "Mayfair özel kulüpleri ve uluslararası seyahatler için kusursuz gizliliğe sahip eşlikçi."},
    {"id": "vlv-m07", "name": "Tariq Haddad", "gender": "male", "age": 32, "city": "Dubai", "district": "DIFC",
     "languages": ["EN", "AR"], "style": "Lüks & Özel Davet", "rate_try": 19000, "rating": 4.9,
     "available": True, "palette": ["#3f6212", "#0f172a"],
     "bio": "Özel lounge ve çöl/yat etkinliklerinde saygılı, seçkin ve yüksek profilli refakatçi."},
    {"id": "vlv-m08", "name": "Niklas Weber", "gender": "male", "age": 27, "city": "Paris", "district": "Le Marais",
     "languages": ["DE", "EN", "FR"], "style": "Sanat & Minimalist", "rate_try": 13500, "rating": 4.8,
     "available": True, "palette": ["#6b21a8", "#18181b"],
     "bio": "Sergi açılışları, şarap tadımları ve Paris akşamları için dingin ve entelektüel eşlikçi."},
]

VELVET_PACKAGES = [
    {"id": "dinner", "label": "Akşam Yemeği Eşliği", "hours": 2, "mult": 1.0, "emoji": "🍷"},
    {"id": "lounge", "label": "Gece Turu / VIP Lounge", "hours": 3, "mult": 1.35, "emoji": "🌙"},
    {"id": "private", "label": "Özel Akşam Buluşması", "hours": 3, "mult": 1.5, "emoji": "🕯️"},
    {"id": "gala", "label": "Gala & Davet Refakati", "hours": 4, "mult": 1.75, "emoji": "🥂"},
    {"id": "weekend", "label": "Hafta Sonu Seyahat", "hours": 24, "mult": 5.0, "emoji": "✈️"},
]

VELVET_PROFILE_MAP = {p["id"]: p for p in VELVET_PROFILES}
VELVET_PACKAGE_MAP = {p["id"]: p for p in VELVET_PACKAGES}

AFTERDARK_VENUES = [
    {"id": "ad-01", "name": "Nocturne Rooftop", "city": "İstanbul", "district": "Karaköy", "type": "Rooftop Lounge",
     "dress_code": "Smart Casual / Şık", "hours": "19:00–03:00", "rating": 4.9, "base_try": 3200, "emoji": "🌃"},
    {"id": "ad-02", "name": "Velvet Room 1928", "city": "İstanbul", "district": "Nişantaşı", "type": "Speakeasy",
     "dress_code": "Kokteyl / Siyah Tercihli", "hours": "21:00–04:00", "rating": 5.0, "base_try": 4500, "emoji": "🗝️"},
    {"id": "ad-03", "name": "Bosphorus Noir", "city": "İstanbul", "district": "Kuruçeşme", "type": "VIP Club",
     "dress_code": "Gece Şıklığı", "hours": "22:30–05:00", "rating": 4.8, "base_try": 6000, "emoji": "🍾"},
    {"id": "ad-04", "name": "Onyx Jazz Bar", "city": "İstanbul", "district": "Bebek", "type": "Jazz & Cocktail",
     "dress_code": "Smart Casual", "hours": "20:00–02:30", "rating": 4.9, "base_try": 2800, "emoji": "🎷"},
    {"id": "ad-05", "name": "Kırmızı Kadife Kabare", "city": "İstanbul", "district": "Beyoğlu", "type": "Cabaret Lounge",
     "dress_code": "Şık Akşam", "hours": "21:30–03:30", "rating": 4.7, "base_try": 3800, "emoji": "🎭"},
    {"id": "ad-06", "name": "L'Éclipse Club", "city": "Paris", "district": "8e", "type": "VIP Club",
     "dress_code": "Cocktail / Evening", "hours": "23:00–05:30", "rating": 4.9, "base_try": 9500, "emoji": "🥂"},
    {"id": "ad-07", "name": "The Gilded Key", "city": "Londra", "district": "Mayfair", "type": "Speakeasy",
     "dress_code": "Blazer / Dress", "hours": "20:00–03:30", "rating": 5.0, "base_try": 8800, "emoji": "🥃"},
    {"id": "ad-08", "name": "Mirage Sky Penthouse", "city": "Dubai", "district": "Downtown", "type": "Rooftop Lounge",
     "dress_code": "Luxury Chic", "hours": "20:00–04:00", "rating": 4.9, "base_try": 11500, "emoji": "✨"},
    {"id": "ad-09", "name": "Salotto Notturno", "city": "Milano", "district": "Brera", "type": "Cocktail Lounge",
     "dress_code": "Italian Smart", "hours": "19:30–03:00", "rating": 4.8, "base_try": 5600, "emoji": "🍸"},
    {"id": "ad-10", "name": "Marina Afterglow", "city": "Bodrum", "district": "Yalıkavak", "type": "Beach & Night",
     "dress_code": "Resort Chic", "hours": "20:00–04:00", "rating": 4.8, "base_try": 6400, "emoji": "🌊"},
]

AFTERDARK_TIERS = [
    {"id": "guestlist", "label": "Misafir Listesi (Kişi Başı)", "mult": 0.45, "per_guest": True},
    {"id": "bar_table", "label": "Kokteyl Bar Masası", "mult": 1.0, "per_guest": False},
    {"id": "vip_booth", "label": "VIP Loca + Şişe Servisi", "mult": 2.4, "per_guest": False},
    {"id": "private_salon", "label": "Özel Salon (Tam Gizlilik)", "mult": 4.2, "per_guest": False},
]

AFTERDARK_VENUE_MAP = {v["id"]: v for v in AFTERDARK_VENUES}
AFTERDARK_TIER_MAP = {t["id"]: t for t in AFTERDARK_TIERS}

VAULT_CATEGORIES = ["Sır / Özel Not", "Alibi / Mazeret", "Gizli Harcama", "Günlük / Anı"]


def _scale_price(try_amount: float, currency: str) -> float:
    return phone_os._round_nice_price(float(try_amount) * phone_os._currency_scale_from_try(currency), currency)


def _hash_pin(pin: str) -> str:
    return hashlib.sha256(f"meirchat-vault:{pin}".encode("utf-8")).hexdigest()


def _ensure_velvet(phone: dict) -> dict:
    v = phone.setdefault("velvet", {})
    v.setdefault("bookings", [])
    return v


def _ensure_afterdark(phone: dict) -> dict:
    a = phone.setdefault("afterdark", {})
    a.setdefault("reservations", [])
    return a


def _ensure_vault(phone: dict) -> dict:
    kv = phone.setdefault("vault", {})
    kv.setdefault("pin_hash", "")
    kv.setdefault("items", [])
    return kv


def velvet_state(phone: dict, currency: str = "₺") -> dict:
    cur = currency or "₺"
    v = _ensure_velvet(phone) if isinstance(phone, dict) else {"bookings": []}
    profiles = []
    for p in VELVET_PROFILES:
        row = dict(p)
        row["hourly_price"] = _scale_price(p["rate_try"], cur)
        row["currency"] = cur
        profiles.append(row)
    bookings = list(v.get("bookings") or [])[::-1][:25]
    active_count = sum(1 for b in bookings if b.get("status") == "Onaylandı")
    return {
        "currency": cur,
        "profiles": profiles,
        "packages": list(VELVET_PACKAGES),
        "cities": sorted({p["city"] for p in VELVET_PROFILES}),
        "bookings": bookings,
        "active_count": active_count,
    }


def velvet_book(store, conv, phone, norm, snap, ctx, mid, user, body) -> dict:
    profile = VELVET_PROFILE_MAP.get(str(body.get("profile_id") or "").strip())
    if not profile:
        raise ValueError("Geçerli bir Velvet profili seç.")
    pkg = VELVET_PACKAGE_MAP.get(str(body.get("package_id") or "dinner").strip())
    if not pkg:
        raise ValueError("Geçerli bir paket seç.")
    date_s = str(body.get("date") or (ctx or {}).get("story_date") or "").strip()[:10]
    time_s = str(body.get("time") or (ctx or {}).get("story_time") or "21:00").strip()[:5]
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_s):
        raise ValueError("Geçerli bir tarih seç (YYYY-AA-GG).")
    if not re.match(r"^\d{2}:\d{2}$", time_s):
        raise ValueError("Geçerli bir saat seç (SS:DD).")
    meeting_place = str(body.get("location") or (ctx or {}).get("story_location") or f"{profile['city']} · {profile['district']}").strip()[:100]
    note = str(body.get("note") or "").strip()[:240]
    discreet = bool(body.get("discreet", True))

    bank_cur = phone_os.resolve_bank_state(phone, norm, snap)["currency"]
    price = _scale_price(profile["rate_try"] * pkg["mult"], bank_cur)
    tx_title = "Velvet Danışmanlık Hizmeti" if discreet else f"Velvet · {profile['name']} ({pkg['label']})"
    party = "Velvet Concierge" if discreet else "Velvet"
    story_dt = f"{date_s} {time_s}"

    ok, tx, bank = phone_credit.purchase(
        store, conv, phone, norm, snap, body, price, tx_title,
        party=party, date=(ctx or {}).get("story_date") or date_s,
        story_time=(ctx or {}).get("story_time") or time_s, mid=mid, undoable=True,
    )
    if not ok:
        raise ValueError(tx)

    bid = f"vlv-{uuid.uuid4().hex[:8]}"
    now_ms = int(time.time() * 1000)
    card_now = (phone.get("bank") or {}).get("credit") or {}
    booking = {
        "id": bid,
        "profile_id": profile["id"],
        "name": profile["name"],
        "gender": profile["gender"],
        "age": profile["age"],
        "city": profile["city"],
        "package_id": pkg["id"],
        "package_label": pkg["label"],
        "hours": pkg["hours"],
        "date": date_s,
        "time": time_s,
        "location": meeting_place,
        "note": note,
        "price": price,
        "currency": bank_cur,
        "discreet": discreet,
        "payment": body.get("payment", "cash"),
        "card_cycle": card_now.get("cycle") if body.get("payment") == "credit" else None,
        "account": tx["account"],
        "purchase_id": tx["id"],
        "status": "Onaylandı",
        "created_at": now_ms,
    }
    v = _ensure_velvet(phone)
    v["bookings"].append(booking)
    del v["bookings"][:-40]

    # Sync with Agenda (linked by purchase_id so Rulebook Undo removes it too)
    ag_id = f"ag-vlv-{bid}"
    phone.setdefault("agenda", []).append({
        "id": ag_id,
        "title": f"Velvet: {profile['name']} · {pkg['label']}",
        "date": date_s,
        "time": time_s,
        "people": profile["name"],
        "note": meeting_place + (f" · {note}" if note else ""),
        "done": False,
        "created_at": now_ms,
        "purchase_id": tx["id"],
        "velvet_id": bid,
    })

    # Add discreet SMS/Telefon contact card so player can text/call the booked companion
    contacts = phone.setdefault("contacts", [])
    if not any(isinstance(c, dict) and c.get("velvet_id") == profile["id"] for c in contacts):
        contacts.append({
            "name": profile["name"],
            "role": f"Velvet Eşlikçi ({'Kadın' if profile['gender'] == 'female' else 'Erkek'}, {profile['age']})",
            "emoji": "🖤",
            "bio": f"{profile['city']} · {profile['style']}. {profile['bio']}",
            "velvet_id": profile["id"],
        })

    # Epistemically isolated private memory (only user knows unless revealed in story)
    phone_os.append_story_memory(
        store, conv["conversation_id"],
        f"{user}, Velvet üzerinden {profile['name']} ile {story_dt} için '{pkg['label']}' randevusu aldı ({meeting_place}).",
        owners=[user], private=True, is_pinned=False, bank_tx_id=tx["id"],
    )
    return {
        "ok": True,
        "booking": booking,
        "bank": bank,
        "target_message_id": bank.get("synced_message_id") or mid,
        "rulebook_snapshot": snap if bank.get("linked_rulebook") else None,
    }


def velvet_status(store, conv, phone, norm, snap, mid, user, body) -> dict:
    bid = str(body.get("booking_id") or "").strip()
    new_st = str(body.get("status") or "").strip()
    if new_st not in ("Tamamlandı", "İptal Edildi"):
        raise ValueError("Geçersiz durum.")
    v = _ensure_velvet(phone)
    target = next((b for b in v["bookings"] if b.get("id") == bid), None)
    if not target:
        raise ValueError("Rezervasyon bulunamadı.")
    if target.get("status") != "Onaylandı":
        raise ValueError("Bu rezervasyon zaten sonuçlandırılmış.")
    target["status"] = new_st
    for ag in (phone.get("agenda") or []):
        if isinstance(ag, dict) and ag.get("velvet_id") == bid:
            ag["done"] = True
            if new_st == "İptal Edildi":
                ag["title"] = f"[İptal] {ag.get('title', '')}"[:80]

    bank = None
    rb_snap_out = None
    synced_mid = mid
    if new_st == "İptal Edildi":
        amt = float(target.get("price") or 0)
        b_cur = phone_os.resolve_bank_state(phone, norm, snap)
        if amt > 0 and target.get("currency", b_cur["currency"]) == b_cur["currency"]:
            if target.get("payment") == "credit":
                card = (phone.get("bank") or {}).get("credit")
                if isinstance(card, dict) and card.get("cycle") and target.get("card_cycle") == card.get("cycle") and card.get("debt", 0) >= amt:
                    phone_credit._post_card(phone, norm, snap, -amt, "Velvet İptal İadesi", "Velvet", target.get("date") or "", b_cur["balance"])
                else:
                    ok_r, _, b_after = phone_os.apply_money_change(
                        store, conv, phone, norm, snap, amt, "Velvet İptal İadesi",
                        party="Velvet", kind="credit", story_time=target.get("time") or "", active_msg_id=mid,
                    )
                    if ok_r:
                        rb_snap_out = snap if b_after.get("linked_rulebook") else None
                        synced_mid = b_after.get("synced_message_id") or mid
            else:
                ok_r, _, b_after = phone_os.apply_money_change(
                    store, conv, phone, norm, snap, amt, "Velvet İptal İadesi",
                    party="Velvet", kind="credit", story_time=target.get("time") or "", active_msg_id=mid,
                )
                if ok_r:
                    rb_snap_out = snap if b_after.get("linked_rulebook") else None
                    synced_mid = b_after.get("synced_message_id") or mid
        bank = phone_os.resolve_bank_state(phone, norm, snap)
    return {"ok": True, "booking": target, "bank": bank, "rulebook_snapshot": rb_snap_out, "target_message_id": synced_mid}


def afterdark_state(phone: dict, currency: str = "₺") -> dict:
    cur = currency or "₺"
    ad = _ensure_afterdark(phone) if isinstance(phone, dict) else {"reservations": []}
    venues = []
    for v in AFTERDARK_VENUES:
        row = dict(v)
        row["base_price"] = _scale_price(v["base_try"], cur)
        row["currency"] = cur
        venues.append(row)
    res_list = list(ad.get("reservations") or [])[::-1][:25]
    return {
        "currency": cur,
        "venues": venues,
        "tiers": list(AFTERDARK_TIERS),
        "cities": sorted({v["city"] for v in AFTERDARK_VENUES}),
        "reservations": res_list,
        "active_count": sum(1 for r in res_list if r.get("status") == "Rezerve Edildi"),
    }


def afterdark_book(store, conv, phone, norm, snap, ctx, mid, user, body) -> dict:
    venue = AFTERDARK_VENUE_MAP.get(str(body.get("venue_id") or "").strip())
    if not venue:
        raise ValueError("Geçerli bir mekân seç.")
    tier = AFTERDARK_TIER_MAP.get(str(body.get("tier_id") or "bar_table").strip())
    if not tier:
        raise ValueError("Geçerli bir rezervasyon tipi seç.")
    try:
        guests = max(1, min(8, int(body.get("guests") or 2)))
    except Exception:
        guests = 2
    date_s = str(body.get("date") or (ctx or {}).get("story_date") or "").strip()[:10]
    time_s = str(body.get("time") or "22:30").strip()[:5]
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_s):
        raise ValueError("Geçerli bir tarih seç (YYYY-AA-GG).")
    if not re.match(r"^\d{2}:\d{2}$", time_s):
        raise ValueError("Geçerli bir saat seç (SS:DD).")
    people = str(body.get("people") or "").strip()[:60]

    bank_cur = phone_os.resolve_bank_state(phone, norm, snap)["currency"]
    raw_try = venue["base_try"] * tier["mult"] * (guests if tier["per_guest"] else 1)
    price = _scale_price(raw_try, bank_cur)

    ok, tx, bank = phone_credit.purchase(
        store, conv, phone, norm, snap, body, price,
        f"AfterDark · {venue['name']} ({tier['label']})",
        party=venue["name"], date=(ctx or {}).get("story_date") or date_s,
        story_time=(ctx or {}).get("story_time") or time_s, mid=mid, undoable=True,
    )
    if not ok:
        raise ValueError(tx)

    rid = f"ad-{uuid.uuid4().hex[:8]}"
    now_ms = int(time.time() * 1000)
    res_obj = {
        "id": rid,
        "venue_id": venue["id"],
        "venue_name": venue["name"],
        "city": venue["city"],
        "district": venue["district"],
        "venue_type": venue["type"],
        "dress_code": venue["dress_code"],
        "tier_id": tier["id"],
        "tier_label": tier["label"],
        "guests": guests,
        "date": date_s,
        "time": time_s,
        "people": people,
        "price": price,
        "currency": bank_cur,
        "payment": body.get("payment", "cash"),
        "account": tx["account"],
        "purchase_id": tx["id"],
        "status": "Rezerve Edildi",
        "created_at": now_ms,
    }
    ad = _ensure_afterdark(phone)
    ad["reservations"].append(res_obj)
    del ad["reservations"][:-40]

    phone.setdefault("agenda", []).append({
        "id": f"ag-ad-{rid}",
        "title": f"AfterDark: {venue['name']} ({tier['label']})",
        "date": date_s,
        "time": time_s,
        "people": people,
        "note": f"{guests} kişi · Dress code: {venue['dress_code']}",
        "done": False,
        "created_at": now_ms,
        "purchase_id": tx["id"],
        "afterdark_id": rid,
    })

    phone_os.append_story_memory(
        store, conv["conversation_id"],
        f"{user}, AfterDark üzerinden {venue['name']} ({venue['city']}) için {date_s} {time_s} tarihli '{tier['label']}' ({guests} kişi) rezervasyonu yaptı.",
        owners=[user], private=True, is_pinned=False, bank_tx_id=tx["id"],
    )
    return {
        "ok": True,
        "reservation": res_obj,
        "bank": bank,
        "target_message_id": bank.get("synced_message_id") or mid,
        "rulebook_snapshot": snap if bank.get("linked_rulebook") else None,
    }


def afterdark_cancel(phone: dict, reservation_id: str) -> dict:
    ad = _ensure_afterdark(phone)
    target = next((r for r in ad["reservations"] if r.get("id") == reservation_id), None)
    if not target:
        raise ValueError("Rezervasyon bulunamadı.")
    target["status"] = "İptal Edildi"
    for ag in (phone.get("agenda") or []):
        if isinstance(ag, dict) and ag.get("afterdark_id") == reservation_id:
            ag["done"] = True
            ag["title"] = f"[İptal] {ag.get('title', '')}"[:80]
    return {"ok": True, "reservation": target}


def vault_summary(phone: dict) -> dict:
    kv = _ensure_vault(phone) if isinstance(phone, dict) else {"pin_hash": "", "items": []}
    return {
        "has_pin": bool(kv.get("pin_hash")),
        "count": len(kv.get("items") or []),
        "categories": list(VAULT_CATEGORIES),
    }


def vault_set_pin(phone: dict, pin: str, old_pin: str = "") -> dict:
    pin_s = str(pin or "").strip()
    if not re.match(r"^\d{4}$", pin_s):
        raise ValueError("PIN tam 4 rakam olmalı.")
    kv = _ensure_vault(phone)
    if kv.get("pin_hash") and _hash_pin(str(old_pin or "").strip()) != kv["pin_hash"]:
        raise ValueError("Mevcut PIN hatalı.")
    kv["pin_hash"] = _hash_pin(pin_s)
    return {"ok": True, "has_pin": True}


def vault_reset_pin(phone: dict) -> dict:
    kv = _ensure_vault(phone)
    kv["pin_hash"] = ""
    return {"ok": True, "has_pin": False}


def vault_unlock(phone: dict, pin: str) -> dict:
    kv = _ensure_vault(phone)
    if not kv.get("pin_hash"):
        return {"ok": True, "items": list(kv.get("items") or [])[::-1]}
    if _hash_pin(str(pin or "").strip()) != kv["pin_hash"]:
        raise ValueError("Hatalı PIN.")
    return {"ok": True, "items": list(kv.get("items") or [])[::-1]}


def vault_add(store, conv, phone, user, body) -> dict:
    kv = _ensure_vault(phone)
    if kv.get("pin_hash") and _hash_pin(str(body.get("pin") or "").strip()) != kv["pin_hash"]:
        raise ValueError("Kasa kilitli. Önce PIN ile aç.")
    title = str(body.get("title") or "").strip()[:80]
    text = str(body.get("text") or "").strip()[:1000]
    cat = str(body.get("category") or VAULT_CATEGORIES[0]).strip()
    if cat not in VAULT_CATEGORIES:
        cat = VAULT_CATEGORIES[0]
    if not title or not text:
        raise ValueError("Başlık ve içerik gerekli.")
    item = {
        "id": f"vlt-{uuid.uuid4().hex[:8]}",
        "title": title,
        "text": text,
        "category": cat,
        "created_at": int(time.time() * 1000),
        "story_date": str(body.get("story_date") or "")[:16],
        "pinned_memory": bool(body.get("pin_to_memory")),
    }
    kv["items"].append(item)
    del kv["items"][:-80]
    if item["pinned_memory"]:
        phone_os.append_story_memory(
            store, conv["conversation_id"],
            f"[Gizli Kasa · {cat}] {title}: {text[:240]}",
            owners=[user], private=True, is_pinned=False,
        )
    return {"ok": True, "item": item, "items": list(kv["items"])[::-1]}


def vault_delete(phone: dict, pin: str, item_id: str) -> dict:
    kv = _ensure_vault(phone)
    if kv.get("pin_hash") and _hash_pin(str(pin or "").strip()) != kv["pin_hash"]:
        raise ValueError("Kasa kilitli. Önce PIN ile aç.")
    kv["items"] = [x for x in (kv.get("items") or []) if not isinstance(x, dict) or x.get("id") != item_id]
    return {"ok": True, "items": list(kv["items"])[::-1]}


def undo(phone: dict, tx_id: str) -> None:
    """Clean up Velvet bookings, AfterDark reservations, and linked Agenda rows on Rulebook Undo."""
    if not isinstance(phone, dict) or not tx_id:
        return
    v = phone.get("velvet")
    if isinstance(v, dict) and isinstance(v.get("bookings"), list):
        v["bookings"][:] = [b for b in v["bookings"] if not isinstance(b, dict) or b.get("purchase_id") != tx_id]
    ad = phone.get("afterdark")
    if isinstance(ad, dict) and isinstance(ad.get("reservations"), list):
        ad["reservations"][:] = [r for r in ad["reservations"] if not isinstance(r, dict) or r.get("purchase_id") != tx_id]
    ag = phone.get("agenda")
    if isinstance(ag, list):
        ag[:] = [it for it in ag if not isinstance(it, dict) or it.get("purchase_id") != tx_id]


def context(phone: dict) -> str:
    """Private player-only summary injected into story prompts (Vault note contents never auto-leak)."""
    if not isinstance(phone, dict):
        return ""
    lines = []
    v_active = [b for b in ((phone.get("velvet") or {}).get("bookings") or []) if isinstance(b, dict) and b.get("status") == "Onaylandı"]
    if v_active:
        for b in v_active[-3:]:
            lines.append(
                f"  * [Velvet · private booking] {b['name']} ({b['package_label']}) on {b['date']} {b['time']} at {b['location']}."
            )
    ad_active = [r for r in ((phone.get("afterdark") or {}).get("reservations") or []) if isinstance(r, dict) and r.get("status") == "Rezerve Edildi"]
    if ad_active:
        for r in ad_active[-3:]:
            lines.append(
                f"  * [AfterDark · VIP reservation] {r['venue_name']} ({r['tier_label']}, {r['guests']} guests) on {r['date']} {r['time']} — dress code: {r['dress_code']}."
            )
    if not lines:
        return ""
    return "[Nightlife & Private Bookings — known only to user unless revealed in story]\n" + "\n".join(lines)
