"""In-story Uber Eats & Uber Ride apps synced with MeirBank, Rulebook & world location."""
import hashlib
import json
import uuid
from pathlib import Path

import phone_os
import phone_credit

RESTAURANTS = [
    {
        "id": "bosphorus-burger",
        "name": "Bosphorus Burger Co.",
        "category": "Burger",
        "emoji": "🍔",
        "rating": 4.8,
        "eta": "20–30 dk",
        "delivery_try": 35.0,
        "accent": "#ea580c",
        "menu": [
            {"id": "bb-smash", "name": "Double Smash Burger", "desc": "Çift köfte, cheddar, karamelize soğan, brioche", "price_try": 340.0, "emoji": "🍔"},
            {"id": "bb-truffle", "name": "Trüflü Mantarlı Burger", "desc": "Sote mantar, trüf mayonez, füme peynir", "price_try": 380.0, "emoji": "🍄"},
            {"id": "bb-chicken", "name": "Çıtır Tavuk Burger", "desc": "Acı bal soslu çıtır tavuk, coleslaw", "price_try": 295.0, "emoji": "🍗"},
            {"id": "bb-fries", "name": "Baharatlı Patates & Sos", "desc": "Cajun patates, ranch ve cheddar sos", "price_try": 135.0, "emoji": "🍟"},
            {"id": "bb-shake", "name": "Çikolatalı Milkshake", "desc": "Belçika çikolatası, krema", "price_try": 150.0, "emoji": "🥤"},
        ],
    },
    {
        "id": "ocakbasi-34",
        "name": "Ocakbaşı 34",
        "category": "Kebap",
        "emoji": "🥙",
        "rating": 4.9,
        "eta": "25–35 dk",
        "delivery_try": 30.0,
        "accent": "#dc2626",
        "menu": [
            {"id": "o34-adana", "name": "Adana Kebap Dürüm", "desc": "Zırh kıyması, köz biber, sumaklı soğan", "price_try": 280.0, "emoji": "🌯"},
            {"id": "o34-urfa", "name": "Urfa Kebap Porsiyon", "desc": "Bulgur pilavı, köz domates, lavaş", "price_try": 390.0, "emoji": "🍖"},
            {"id": "o34-mix", "name": "Karışık Izgara (2 Kişilik)", "desc": "Adana, tavuk şiş, kuzu çöp şiş, mezeler", "price_try": 780.0, "emoji": "🔥"},
            {"id": "o34-lahmacun", "name": "Taş Fırın Lahmacun (2 Adet)", "desc": "Çıtır hamur, maydanoz ve limon ile", "price_try": 210.0, "emoji": "🫓"},
            {"id": "o34-ayran", "name": "Yayık Ayran", "desc": "Buz gibi köpüklü ayran", "price_try": 55.0, "emoji": "🥛"},
        ],
    },
    {
        "id": "napoli-firin",
        "name": "Napoli Taş Fırın",
        "category": "Pizza",
        "emoji": "🍕",
        "rating": 4.7,
        "eta": "25–35 dk",
        "delivery_try": 35.0,
        "accent": "#b91c1c",
        "menu": [
            {"id": "nf-marg", "name": "Pizza Margherita", "desc": "San Marzano domates, manda mozzarella, fesleğen", "price_try": 320.0, "emoji": "🍕"},
            {"id": "nf-pepp", "name": "Pepperoni & Jalapeño", "desc": "Dana pepperoni, acı biber, mozzarella", "price_try": 385.0, "emoji": "🌶️"},
            {"id": "nf-4cheese", "name": "Dört Peynirli Pizza", "desc": "Gorgonzola, parmesan, mozzarella, tulum", "price_try": 370.0, "emoji": "🧀"},
            {"id": "nf-garlic", "name": "Sarımsaklı Ekmek", "desc": "Tereyağlı, kekikli taş fırın ekmeği", "price_try": 140.0, "emoji": "🥖"},
            {"id": "nf-tira", "name": "Ev Yapımı Tiramisu", "desc": "Mascarpone, espresso, kakao", "price_try": 185.0, "emoji": "🍰"},
        ],
    },
    {
        "id": "sakura-sushi",
        "name": "Sakura Sushi Bar",
        "category": "Sushi & Asya",
        "emoji": "🍣",
        "rating": 4.8,
        "eta": "30–40 dk",
        "delivery_try": 45.0,
        "accent": "#db2777",
        "menu": [
            {"id": "ss-phila", "name": "Salmon Philadelphia Roll (8'li)", "desc": "Taze somon, avokado, krem peynir", "price_try": 395.0, "emoji": "🍣"},
            {"id": "ss-cali", "name": "California Roll (8'li)", "desc": "Yengeç surimi, salatalık, tobiko", "price_try": 350.0, "emoji": "🍙"},
            {"id": "ss-box", "name": "Karışık Sushi Box (16'lı)", "desc": "Somon nigiri, maki, crispy roll seçkisi", "price_try": 760.0, "emoji": "🍱"},
            {"id": "ss-noodle", "name": "Teriyaki Tavuklu Noodle", "desc": "Wok sebzeleri, susam, taze soğan", "price_try": 310.0, "emoji": "🍜"},
            {"id": "ss-eda", "name": "Deniz Tuzlu Edamame", "desc": "Buharda taze soya fasulyesi", "price_try": 165.0, "emoji": "🫛"},
        ],
    },
    {
        "id": "velvet-coffee",
        "name": "Velvet Coffee & Bakery",
        "category": "Kahve & Tatlı",
        "emoji": "☕",
        "rating": 4.9,
        "eta": "15–25 dk",
        "delivery_try": 25.0,
        "accent": "#7c3aed",
        "menu": [
            {"id": "vc-latte", "name": "Iced Caramel Latte", "desc": "Çift shot espresso, ev yapımı karamel", "price_try": 145.0, "emoji": "🧋"},
            {"id": "vc-flat", "name": "Flat White", "desc": "Kadifemsi süt köpüğü, özel harman", "price_try": 130.0, "emoji": "☕"},
            {"id": "vc-sanseb", "name": "San Sebastian Cheesecake", "desc": "Belçika çikolata sosu ile", "price_try": 240.0, "emoji": "🍰"},
            {"id": "vc-crois", "name": "Fıstıklı Kruvasan", "desc": "Tereyağlı kat kat hamur, Antep fıstığı kreması", "price_try": 175.0, "emoji": "🥐"},
            {"id": "vc-mag", "name": "Çilekli Magnolia", "desc": "Taze çilek, vanilyalı krema, bisküvi", "price_try": 180.0, "emoji": "🍓"},
        ],
    },
    {
        "id": "anadolu-sofrasi",
        "name": "Anadolu Sofrası",
        "category": "Ev Yemekleri",
        "emoji": "🍲",
        "rating": 4.7,
        "eta": "25–35 dk",
        "delivery_try": 25.0,
        "accent": "#059669",
        "menu": [
            {"id": "as-corba", "name": "Süzme Mercimek Çorbası", "desc": "Tereyağlı sos, kruton ve limon", "price_try": 115.0, "emoji": "🥣"},
            {"id": "as-manti", "name": "Kayseri Mantısı", "desc": "Sarımsaklı yoğurt, sumaklı tereyağı", "price_try": 275.0, "emoji": "🥟"},
            {"id": "as-kofte", "name": "Izgara Köfte & Pilav", "desc": "Kasap köfte, tereyağlı pirinç pilavı, piyaz", "price_try": 330.0, "emoji": "🍽️"},
            {"id": "as-tavuk", "name": "Kremalı Mantarlı Tavuk", "desc": "Penne makarna ve mevsim salatası ile", "price_try": 290.0, "emoji": "🍝"},
            {"id": "as-sutlac", "name": "Fırın Sütlaç", "desc": "Üzeri kızarmış, fındıklı", "price_try": 135.0, "emoji": "🍮"},
        ],
    },
    {
        "id": "midnight-taco",
        "name": "Midnight Taco & Wings",
        "category": "Gece Açık",
        "emoji": "🌮",
        "rating": 4.6,
        "eta": "20–30 dk",
        "delivery_try": 35.0,
        "accent": "#d97706",
        "menu": [
            {"id": "mt-wings", "name": "BBQ & Acılı Kanat (8'li)", "desc": "Çıtır tavuk kanat, mavi peynir sosu", "price_try": 310.0, "emoji": "🍗"},
            {"id": "mt-taco", "name": "Tiftik Etli Taco (3'lü)", "desc": "Salsa, kişniş, lime, avokado sos", "price_try": 335.0, "emoji": "🌮"},
            {"id": "mt-nachos", "name": "Loaded Nachos", "desc": "Eritilmiş cheddar, guacamole, jalapeño", "price_try": 245.0, "emoji": "🧀"},
            {"id": "mt-churros", "name": "Tarçınlı Churros", "desc": "Sıcak çikolata sosu ile", "price_try": 175.0, "emoji": "🥨"},
        ],
    },
    {
        "id": "meir-market",
        "name": "MeirMarket Express 7/24",
        "category": "Market",
        "emoji": "🛒",
        "rating": 4.8,
        "eta": "10–20 dk",
        "delivery_try": 20.0,
        "accent": "#0284c7",
        "menu": [
            {"id": "mm-snack", "name": "Film Gecesi Atıştırmalık Paketi", "desc": "2 cips, çikolata, kuruyemiş, 2 soğuk içecek", "price_try": 260.0, "emoji": "🍿"},
            {"id": "mm-wine", "name": "Şarap & Peynir Tabağı Seti", "desc": "Seçkin kırmızı şarap, 3 çeşit peynir, üzüm", "price_try": 690.0, "emoji": "🍷"},
            {"id": "mm-energy", "name": "Enerji İçeceği & Su Paketi", "desc": "2 soğuk enerji içeceği, 2 maden suyu", "price_try": 155.0, "emoji": "⚡"},
            {"id": "mm-ice", "name": "Belçika Çikolatalı Dondurma", "desc": "500 ml kova", "price_try": 220.0, "emoji": "🍨"},
        ],
    },
]

with Path(__file__).with_name("eats_menus.json").open(encoding="utf-8") as _menus:
    for restaurant in json.load(_menus):
        for dish in restaurant["menu"]:
            dish.update(emoji=restaurant["emoji"], desc=restaurant["category"])
        RESTAURANTS.append(restaurant)

RESTAURANT_BY_ID = {r["id"]: r for r in RESTAURANTS}

RIDE_CLASSES = [
    {
        "id": "uberx",
        "name": "UberX",
        "desc": "Ekonomik ve hızlı günlük araç",
        "seats": 4,
        "emoji": "🚗",
        "base_try": 95.0,
        "per_km_try": 26.0,
        "eta_add": 0,
        "cars": ("Toyota Corolla", "Renault Megane", "Hyundai Elantra", "Honda Civic"),
    },
    {
        "id": "comfort",
        "name": "Comfort",
        "desc": "Geniş diz mesafesi, yüksek puanlı sürücü",
        "seats": 4,
        "emoji": "🚘",
        "base_try": 135.0,
        "per_km_try": 35.0,
        "eta_add": 1,
        "cars": ("Volkswagen Passat", "Skoda Superb", "Audi A4", "Peugeot 508"),
    },
    {
        "id": "xl",
        "name": "UberXL",
        "desc": "6 kişiye kadar geniş aile / grup aracı",
        "seats": 6,
        "emoji": "🚐",
        "base_try": 175.0,
        "per_km_try": 42.0,
        "eta_add": 3,
        "cars": ("Mercedes-Benz Vito", "Volkswagen Caravelle", "Ford Tourneo Custom"),
    },
    {
        "id": "black",
        "name": "Uber Black",
        "desc": "Lüks siyah VIP sedan, özel şoför",
        "seats": 4,
        "emoji": "🖤",
        "base_try": 290.0,
        "per_km_try": 64.0,
        "eta_add": 4,
        "cars": ("Mercedes-Benz E 220d", "BMW 520i", "Mercedes-Benz S 400d", "Audi A6"),
    },
    {
        "id": "taxi",
        "name": "Sarı Taksi",
        "desc": "Standart taksimetre tahmini",
        "seats": 4,
        "emoji": "🚕",
        "base_try": 80.0,
        "per_km_try": 24.0,
        "eta_add": 0,
        "cars": ("Fiat Egea Taksi", "Renault Taliant Taksi", "Toyota Corolla Taksi"),
    },
]

RIDE_CLASS_BY_ID = {c["id"]: c for c in RIDE_CLASSES}

_DRIVERS = (
    ("Kemal Y.", 4.94),
    ("Serkan D.", 4.89),
    ("Burak A.", 4.96),
    ("Emre K.", 4.85),
    ("Hakan S.", 4.92),
    ("Murat T.", 4.88),
    ("Cem Ö.", 4.97),
    ("Oğuz B.", 4.84),
    ("Selim E.", 4.91),
    ("Tolga Ç.", 4.95),
)

_PLATE_LETTERS = ("ABC", "KLM", "DMR", "IST", "MNR", "BJK", "GZL", "VLP", "TYR", "SKY")

DESTINATION_PRESETS = [
    "Şehir Merkezi",
    "Sahil / Marina",
    "Alışveriş Merkezi (AVM)",
    "Havalimanı",
    "Lüks Restoran",
    "Gece Kulübü / Bar",
    "Otel",
    "Ev",
]


def _scale_price(try_amount: float, currency: str) -> float:
    scale = phone_os._currency_scale_from_try(currency)
    val = float(try_amount) * scale
    if currency == "₺":
        return float(max(5, int(round(val / 5.0) * 5)))
    return round(max(1.0, val), 2)


def _route_metrics(pickup: str, destination: str) -> tuple:
    p = str(pickup or "Konum").strip().lower()
    d = str(destination or "Merkez").strip().lower()
    digest = hashlib.sha256(f"uber:{p}->{d}".encode("utf-8")).digest()
    km = round(2.4 + (digest[0] / 255.0) * 16.6, 1)
    if any(k in d for k in ("havaliman", "airport", "terminal")):
        km = round(24.0 + (digest[1] / 255.0) * 18.0, 1)
    eta_pickup = 2 + (digest[2] % 6)
    trip_mins = max(6, int(round(km * 2.3 + (digest[3] % 7))))
    return km, eta_pickup, trip_mins, digest


def catalog_for(currency: str) -> list:
    out = []
    for r in RESTAURANTS:
        out.append({
            "id": r["id"],
            "name": r["name"],
            "category": r["category"],
            "emoji": r["emoji"],
            "rating": r["rating"],
            "eta": r["eta"],
            "delivery_fee": _scale_price(r["delivery_try"], currency),
            "accent": r["accent"],
            "menu": [
                {
                    "id": it["id"],
                    "name": it["name"],
                    "desc": it["desc"],
                    "price": _scale_price(it["price_try"], currency),
                    "emoji": it["emoji"],
                }
                for it in r["menu"]
            ],
        })
    return out


def estimate_rides(pickup: str, destination: str, currency: str) -> dict:
    km, eta_pickup, trip_mins, _ = _route_metrics(pickup, destination)
    options = []
    for cls in RIDE_CLASSES:
        raw_try = cls["base_try"] + km * cls["per_km_try"]
        options.append({
            "id": cls["id"],
            "name": cls["name"],
            "desc": cls["desc"],
            "seats": cls["seats"],
            "emoji": cls["emoji"],
            "fare": _scale_price(raw_try, currency),
            "eta_min": eta_pickup + cls["eta_add"],
            "trip_min": trip_mins,
        })
    return {
        "pickup": str(pickup or "").strip(),
        "destination": str(destination or "").strip(),
        "distance_km": km,
        "trip_min": trip_mins,
        "currency": currency,
        "options": options,
    }


def _ensure(phone: dict) -> dict:
    u = phone.setdefault("uber", {})
    u.setdefault("eats_orders", [])
    u.setdefault("rides", [])
    u.setdefault("active_ride", None)
    return u


def state(phone: dict, currency: str, current_location: str = "") -> dict:
    u = (phone or {}).get("uber") or {}
    return {
        "currency": currency,
        "restaurants": catalog_for(currency),
        "eats_orders": list(u.get("eats_orders") or [])[::-1][:25],
        "ride_classes": [
            {
                "id": c["id"],
                "name": c["name"],
                "desc": c["desc"],
                "seats": c["seats"],
                "emoji": c["emoji"],
                "sample_fare": _scale_price(c["base_try"] + 6.5 * c["per_km_try"], currency),
            }
            for c in RIDE_CLASSES
        ],
        "presets": list(DESTINATION_PRESETS),
        "default_pickup": str(current_location or "Ev").strip() or "Ev",
        "active_ride": dict(u["active_ride"]) if isinstance(u.get("active_ride"), dict) else None,
        "rides": list(u.get("rides") or [])[::-1][:25],
    }


def place_eats_order(store, conv, phone, norm, snap, world, mid, user_name: str, body: dict) -> dict:
    currency = phone_os.resolve_bank_state(phone, norm, snap)["currency"]
    rest_id = str(body.get("restaurant_id") or "").strip()
    rest = RESTAURANT_BY_ID.get(rest_id)
    if not rest:
        raise ValueError("Restoran bulunamadı.")
    raw_items = body.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        raise ValueError("Sepetin boş. En az bir ürün seç.")
    menu_by_id = {m["id"]: m for m in rest["menu"]}
    items = []
    subtotal = 0.0
    for row in raw_items[:20]:
        if not isinstance(row, dict):
            continue
        item_id = str(row.get("id") or "").strip()
        menu_item = menu_by_id.get(item_id)
        if not menu_item:
            raise ValueError("Menüde olmayan bir ürün seçildi.")
        try:
            raw_qty = row.get("qty", 1)
            qty = int(1 if raw_qty in (None, "") else raw_qty)
        except (TypeError, ValueError):
            raise ValueError("Geçersiz ürün adedi.")
        if not 1 <= qty <= 20:
            raise ValueError("Ürün adedi 1 ile 20 arasında olmalı.")
        unit = _scale_price(menu_item["price_try"], currency)
        line_total = round(unit * qty, 2)
        subtotal = round(subtotal + line_total, 2)
        items.append({
            "id": menu_item["id"],
            "name": menu_item["name"],
            "emoji": menu_item["emoji"],
            "qty": qty,
            "price": unit,
            "line_total": line_total,
        })
    if not items:
        raise ValueError("Sepetin boş.")

    delivery_fee = _scale_price(rest["delivery_try"], currency)
    total = round(subtotal + delivery_fee, 2)
    address = " ".join(str(body.get("address") or world.get("location") or "Ev").split())[:120] or "Ev"
    note = " ".join(str(body.get("note") or "").split())[:160]
    now = f"{world.get('date', '')} {world.get('time', '')}".strip()

    ok, tx, bank = phone_credit.purchase(
        store, conv, phone, norm, snap, body, total,
        f"Uber Eats: {rest['name']}",
        party=f"Uber Eats · {rest['name']}",
        date=phone_os.extract_rulebook_live_context(norm, snap, world)["story_date"],
        story_time=now, mid=mid,
    )
    if not ok:
        raise ValueError(tx)

    order = {
        "payment": body.get("payment", "cash"), "account": tx["account"], "purchase_id": tx["id"],
        "id": f"ue-{uuid.uuid4().hex[:8]}",
        "restaurant_id": rest["id"],
        "restaurant": rest["name"],
        "emoji": rest["emoji"],
        "items": items,
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "total": total,
        "currency": currency,
        "address": address,
        "note": note,
        "eta": rest["eta"],
        "status": "Yolda",
        "at": now,
    }
    u = _ensure(phone)
    u["eats_orders"].append(order)
    del u["eats_orders"][:-40]

    summary = ", ".join(f"{it['qty']}x {it['name']}" for it in items[:5])
    if len(items) > 5:
        summary += f" (+{len(items) - 5} ürün)"
    phone_os.append_story_memory(
        store,
        conv["conversation_id"],
        f"{now} · {user_name}, Uber Eats üzerinden {rest['name']} restoranından {summary} sipariş etti ({address} adresine, {total} {currency}).",
        owners=[user_name],
        private=False,
    )
    return {
        "ok": True,
        "order": order,
        "bank": bank,
        "transaction": tx,
        "target_message_id": bank.get("synced_message_id") or mid,
        "rulebook_snapshot": snap if bank.get("linked_rulebook") else None,
    }


def mark_eats_delivered(phone: dict, order_id: str) -> dict:
    u = _ensure(phone)
    oid = str(order_id or "").strip()
    target = next((o for o in u["eats_orders"] if o.get("id") == oid), None)
    if not target:
        raise ValueError("Sipariş bulunamadı.")
    target["status"] = "Teslim edildi"
    return {"ok": True, "order": dict(target)}


def request_ride(store, conv, phone, norm, snap, world, mid, user_name: str, body: dict) -> dict:
    u = _ensure(phone)
    if isinstance(u.get("active_ride"), dict):
        raise ValueError("Aktif bir Uber yolculuğun zaten var. Önce tamamla veya iptal et.")
    currency = phone_os.resolve_bank_state(phone, norm, snap)["currency"]
    pickup = " ".join(str(body.get("pickup") or world.get("location") or "Ev").split())[:100] or "Ev"
    destination = " ".join(str(body.get("destination") or "").split())[:100]
    if not destination:
        raise ValueError("Nereye gideceğini yaz.")
    if destination.lower() == pickup.lower():
        raise ValueError("Başlangıç ve varış konumu aynı olamaz.")
    class_id = str(body.get("class_id") or "uberx").strip().lower()
    cls = RIDE_CLASS_BY_ID.get(class_id)
    if not cls:
        raise ValueError("Geçersiz araç sınıfı.")

    km, eta_pickup, trip_mins, digest = _route_metrics(pickup, destination)
    fare = _scale_price(cls["base_try"] + km * cls["per_km_try"], currency)
    now = f"{world.get('date', '')} {world.get('time', '')}".strip()

    ok, tx, bank = phone_credit.purchase(
        store, conv, phone, norm, snap, body, fare,
        f"Uber {cls['name']}: {pickup} → {destination}",
        party=f"Uber · {cls['name']}",
        date=phone_os.extract_rulebook_live_context(norm, snap, world)["story_date"],
        story_time=now, mid=mid,
    )
    if not ok:
        raise ValueError(tx)

    drv_name, drv_rating = _DRIVERS[digest[4] % len(_DRIVERS)]
    car_model = cls["cars"][digest[5] % len(cls["cars"])]
    plate = f"34 {_PLATE_LETTERS[digest[6] % len(_PLATE_LETTERS)]} {100 + (digest[7] * 3) % 899}"
    ride = {
        "payment": body.get("payment", "cash"), "account": tx["account"], "purchase_id": tx["id"],
        "card_cycle": bank["credit"]["cycle"] if tx["kind"] == "credit_purchase" else None,
        "id": f"ub-{uuid.uuid4().hex[:8]}",
        "class_id": cls["id"],
        "class_name": cls["name"],
        "emoji": cls["emoji"],
        "pickup": pickup,
        "destination": destination,
        "distance_km": km,
        "eta_min": eta_pickup + cls["eta_add"],
        "trip_min": trip_mins,
        "fare": fare,
        "currency": currency,
        "driver": drv_name,
        "rating": drv_rating,
        "car": car_model,
        "plate": plate,
        "status": "Yolda",
        "at": now,
    }
    u["active_ride"] = ride
    phone_os.append_story_memory(
        store,
        conv["conversation_id"],
        f"{now} · {user_name}, {pickup} konumundan {destination} yönüne {cls['name']} çağırdı (Sürücü: {drv_name}, {car_model} {plate}, {fare} {currency}).",
        owners=[user_name],
        private=False,
    )
    return {
        "ok": True,
        "ride": ride,
        "bank": bank,
        "transaction": tx,
        "target_message_id": bank.get("synced_message_id") or mid,
        "rulebook_snapshot": snap if bank.get("linked_rulebook") else None,
    }


def complete_ride(store, conv, phone, norm, snap, world, mid, user_name: str) -> dict:
    u = _ensure(phone)
    ride = u.get("active_ride")
    if not isinstance(ride, dict):
        raise ValueError("Aktif yolculuk bulunamadı.")
    now = f"{world.get('date', '')} {world.get('time', '')}".strip()
    dest = ride["destination"]
    # Validate before changing the ride, so an invalid destination cannot complete the trip.
    rb_updated = phone_os.set_story_location(norm, snap, dest)
    ride["status"] = "Tamamlandı"
    ride["completed_at"] = now
    u["rides"].append(ride)
    del u["rides"][:-40]
    u["active_ride"] = None

    cid = conv["conversation_id"]
    store.setdefault("conversation_world", {}).setdefault(cid, {})["location"] = dest
    if rb_updated:
        phone_os._mirror_snapshot_to_conv(store, conv, snap, mid)
    active = phone_os.get_active_bot_message(conv, active_msg_id=mid)
    if active:
        if not isinstance(active.get("world_snapshot"), dict):
            active["world_snapshot"] = dict(world)
        active["world_snapshot"]["location"] = dest
    if conv.get("studio"):
        conv["studio"]["live"]["location"] = dest

    phone_os.append_story_memory(
        store,
        cid,
        f"{now} · {user_name}, Uber ({ride['class_name']}) yolculuğunu tamamlayarak {dest} konumuna ulaştı.",
        owners=[user_name],
        private=False,
    )
    return {
        "ok": True,
        "ride": ride,
        "location": dest,
        "target_message_id": mid,
        "rulebook_snapshot": snap if rb_updated else None,
    }


def cancel_ride(store, conv, phone, norm, snap, world, mid) -> dict:
    u = _ensure(phone)
    ride = u.get("active_ride")
    if not isinstance(ride, dict):
        raise ValueError("İptal edilecek aktif yolculuk yok.")
    now = f"{world.get('date', '')} {world.get('time', '')}".strip()
    fare = float(ride.get("fare") or 0)
    bank = None
    tx = None
    if fare > 0:
        ok, tx_or_err, bank = phone_credit.refund_ride(store, conv, phone, norm, snap, ride, now, mid)
        if not ok:
            raise ValueError(tx_or_err)
        tx = tx_or_err
    ride["status"] = "İptal edildi"
    ride["cancelled_at"] = now
    u["rides"].append(ride)
    del u["rides"][:-40]
    u["active_ride"] = None
    return {
        "ok": True,
        "ride": ride,
        "bank": bank,
        "transaction": tx,
        "target_message_id": (bank or {}).get("synced_message_id") or mid,
        "rulebook_snapshot": snap if (bank or {}).get("linked_rulebook") else None,
    }


def context(phone: dict) -> str:
    u = (phone or {}).get("uber")
    if not isinstance(u, dict):
        return ""
    lines = []
    active = u.get("active_ride")
    if isinstance(active, dict):
        lines.append(
            f"Active Uber {active['class_name']} ride: {active['pickup']} -> {active['destination']} "
            f"(Driver: {active['driver']}, {active['car']} {active['plate']}, ETA {active['eta_min']} min, "
            f"{active['fare']} {active['currency']} already paid)."
        )
    elif u.get("rides"):
        last_r = u["rides"][-1]
        lines.append(
            f"Last Uber {last_r['class_name']}: {last_r['pickup']} -> {last_r['destination']} ({last_r['status']}, {last_r.get('at', '')})."
        )
    if u.get("eats_orders"):
        last_o = u["eats_orders"][-1]
        items_txt = ", ".join(f"{it['qty']}x {it['name']}" for it in last_o.get("items", [])[:4])
        note_txt = f" | Note: {last_o['note']}" if last_o.get("note") else ""
        lines.append(
            f"Recent Uber Eats order from {last_o['restaurant']}: {items_txt} "
            f"to {last_o['address']} ({last_o['status']}, {last_o['total']} {last_o['currency']} already paid{note_txt})."
        )
    if not lines:
        return ""
    return "UBER & UBER EATS (already recorded in MeirBank — never charge again):\n" + "\n".join(lines)
