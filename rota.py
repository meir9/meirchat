"""Rota. Prices and item details are calculated on the server in story currency."""
import csv
import hashlib
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

BASE = Path(__file__).with_name("rota_data")
REGIONS = json.loads((BASE / "regions.json").read_text(encoding="utf-8"))
PHOTOS = json.loads((BASE / "homes.json").read_text(encoding="utf-8"))
with (BASE / "cars.csv").open(encoding="utf-8", newline="") as f:
    CARS = {r["id"]: r for r in csv.DictReader(f)}
BRANDS = sorted({r["brand"] for r in CARS.values()})
COLORS = ["İnci beyazı", "Gece siyahı", "Grafit gri", "Metalik gümüş", "Lacivert", "Kırmızı", "Zümrüt yeşili"]
RATES = {row[1]: row[2] for row in REGIONS.values()}
RATES.update({symbol: RATES[iso] for symbol, iso in zip("₺$€£", ["TRY", "USD", "EUR", "GBP"])})
HOMES = [
    ("Şehir stüdyosu", "1+0", 38, (0, 1, 2, 5, 31)),
    ("Balkonlu daire", "2+1", 87, (3, 4, 7, 23, 24)),
    ("Aile dairesi", "3+1", 127, (1, 6, 8, 32)),
    ("Çatı dubleksi", "4+1", 182, (7, 6, 31, 4)),
    ("Bahçeli müstakil ev", "3+1", 155, (9, 10, 19, 20, 21)),
    ("Havuzlu villa", "5+2", 330, (12, 13, 14, 16, 17)),
    ("Ahşap ev", "2+1", 94, (26, 27, 28)),
    ("Rezidans", "1+1", 65, (4, 5, 8, 23, 24)),
    ("Modern villa", "6+2", 470, (11, 15, 18, 22)),
    ("Teraslı loft", "2+1", 110, (0, 1, 6, 31, 32)),
]


def fold(text):
    s = unicodedata.normalize("NFKD", str(text).lower().replace("ı", "i"))
    return re.sub("[^a-z0-9]", "", s)


def seed(key):
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "big")


@lru_cache(maxsize=1)
def cities():
    return json.loads((BASE / "cities.json").read_text(encoding="utf-8"))


def clean(text):
    value = " ".join(str(text or "").split())
    if not 1 <= len(value) <= 90 or any(x in value for x in "|:<>[]{}"):
        raise ValueError("Şehir, marka veya model geçersiz.")
    return value


CITY_NAMES = {"GB": {"londra": "London"}, "IT": {"roma": "Rome", "milano": "Milan", "venedik": "Venice"},
              "DE": {"munih": "Munich"}, "US": {"newyork": "New York City"}, "AT": {"viyana": "Vienna"},
              "AZ": {"baku": "Baku"}, "RU": {"moskova": "Moscow"}, "JP": {"tokyo": "Tokyo"},
              "GR": {"atina": "Athens"}, "CN": {"pekin": "Beijing"}, "ES": {"barselona": "Barcelona"}}


def city_for(code, value):
    city = clean(value or REGIONS[code][3])
    city = CITY_NAMES.get(code, {}).get(fold(city), city)
    if city in cities()[code]:
        return city
    key = fold(city)
    return next((c for c in cities()[code] if key and fold(c) == key), city)


def home(city, code, index):
    if index not in range(len(HOMES)):
        raise ValueError("Ev bulunamadı.")
    kind, rooms, area, photos = HOMES[index]
    key = f"home|{code}|{city}|{index}"
    n = seed(key)
    area += n % 15 - 6
    age = (n // 17) % (12 if index in (5, 7, 8) else 42)
    floor = "Müstakil" if index in (4, 5, 6, 8) else f"{1 + (n // 41) % 12}. kat"
    factor = {"TR": 1450, "US": 3500, "GB": 4800, "FR": 3700, "DE": 4100, "JP": 3600,
              "AE": 3900, "CH": 8400, "SG": 9700, "HK": 12200, "IN": 1050}.get(code, 1100 + seed(code) % 2700)
    location = 1.45 if city == REGIONS[code][3] else 0.66 + seed(city) % 75 / 100
    usd = area * factor * location * (1 - age * .009) * (1.5 if index in (3, 5, 7, 8) else 1)
    photo = PHOTOS[photos[(n // 83) % len(photos)]]
    return dict(id=key, name=f"{city} · {kind}", category="Ev", emoji="🏡", city=city, age=age,
                desc=f"{rooms} · {area} m² · {floor} · {str(age)+' yaşında' if age else 'Sıfır bina'}",
                rooms=rooms, area=area, floor=floor, usd=usd, representative=True,
                image=f"https://images.unsplash.com/photo-{photo}?auto=format&fit=crop&w=640&q=80")


EXAMPLES = {}
for row in CARS.values():
    if row["photo"]:
        for key in (row["brand"], row["body"].lower()):
            EXAMPLES.setdefault(key, []).append(row["photo"])


def car(code, spec, condition, year, color=""):
    if condition not in ("new", "used"):
        raise ValueError("Araç durumunu seç.")
    if spec.startswith("custom:"):
        brand, model = map(clean, spec[7:].split(":"))
        data = CARS.get(fold(brand) + "-" + fold(model))
        if data:
            spec = data["id"]
        else:
            data = dict(brand=brand, model=model, start="", end="", body="", photo="")
    else:
        data = CARS.get(spec)
    if not data:
        raise ValueError("Model bulunamadı.")
    new = condition == "new"
    start, end = int(data["start"] or 0), int(data["end"] or 0)
    if start > year or (new and end and end < year):
        raise ValueError("Bu tarihte satışta değil.")
    brand, model = data["brand"], data["model"]
    n = seed(spec + code)
    make_year = year if new else max(start, min(end or year, year - (1 + n % 13)))
    age = year - make_year
    km = 0 if new else max(1, age) * (4500 + n % 16800)
    color = (color or COLORS[0]) if new else COLORS[n % len(COLORS)]
    if color not in COLORS:
        raise ValueError("Renk geçersiz.")
    value = 22000 + n % 20500
    if brand in ("Porsche", "Maserati", "Lotus"):
        value *= 3.7
    if brand in ("Mercedes-Benz", "BMW", "Volvo", "Audi", "Lexus", "Land Rover", "Tesla"):
        value *= 2.1
    if brand in ("Bugatti", "Ferrari", "Lamborghini", "Bentley", "McLaren", "Rolls-Royce"):
        value *= 10
    price = value * (1 if new else max(.08, .87 ** max(1, age))) * (.94 + seed(code) % 30 / 100)
    pool = EXAMPLES.get(brand) or EXAMPLES.get(data["body"].lower()) or EXAMPLES["Toyota"]
    path = data["photo"] or pool[n % len(pool)]
    label = "Sıfır" if new else "İkinci el"
    return dict(id=f"car|{code}|{spec}|{condition}", category="Araç", emoji="🚙", brand=brand,
                name=f"{brand} {model}", model=model, year=make_year, km=km, color=color, condition=condition,
                desc=f"{label} · {make_year} · {km:,} km · {color}".replace(",", "."),
                usd=price, representative=not bool(data["photo"]), image="https://www.auto-data.net"+path)


def priced(item, code, currency):
    country, iso, rate, _ = REGIONS[code]
    local = round(item.pop("usd") * rate)
    item.update(listing_id=item["id"], country=country, local_price=local, local_currency=iso, currency=currency,
                price=round(local * RATES[currency] / rate, 2))
    return item


def resolve(listing_id, color, currency, year):
    kind, code, key, variant = listing_id.split("|")
    if code not in REGIONS or currency not in RATES:
        raise ValueError("Para birimi bulunamadı.")
    if kind == "home":
        item = home(city_for(code, key), code, int(variant))
    elif kind == "car":
        item = car(code, key, variant, year, color)
    else:
        raise ValueError("İlan bulunamadı.")
    return priced(item, code, currency)


def browse(params, currency, year):
    code = params.get("code", "TR")
    if code not in REGIONS or currency not in RATES:
        raise ValueError("Konum veya hesap para birimi desteklenmiyor.")
    q = params.get("q", "").strip()[:90]
    key = fold(q)
    if params.get("tab") == "cities":
        key = fold(CITY_NAMES.get(code, {}).get(key, q))
        return dict(cities=[s for s in cities()[code] if (fold(s).startswith(key) if key else s.startswith(q))][:40])
    if params.get("tab") == "meta":
        return dict(countries=REGIONS, brands=BRANDS, colors=COLORS)
    if params.get("tab") != "car":
        city = city_for(code, q)
        return dict(items=[priced(home(city, code, i), code, currency) for i in range(len(HOMES))])
    condition = params.get("condition", "new")
    brand = params.get("brand", "")
    if params.get("custom"):
        spec = "custom:" + clean(params["custom"]) + ":" + clean(q)
        return dict(items=[priced(car(code, spec, condition, year), code, currency)])
    models = [r for r in CARS.values() if (not brand or r["brand"] == brand)
              and (not q or (key and key in r["id"].replace("-", "")) or q.casefold() in (r["brand"]+" "+r["model"]).casefold())
              and int(r["start"] or 0) <= year
              and (condition == "used" or not int(r["end"] or 0) or int(r["end"]) >= year)]
    models.sort(key=lambda r: (not r["photo"], r["brand"] not in ("Audi","BMW","Toyota","Togg","Mercedes-Benz"),
                               r["brand"], r["model"]))
    offset = max(0, int(params.get("offset", 0)))
    return dict(total=len(models), items=[priced(car(code, r["id"], condition, year), code, currency)
                                         for r in models[offset:offset+24]])
