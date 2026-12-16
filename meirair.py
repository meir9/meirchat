"""MeirAir flights use one story clock, including across time zones."""
import csv
from datetime import datetime, timedelta
import math
from pathlib import Path
import uuid

import phone_os
import phone_credit
from meirchat_v2_engine import tr_ascii_fold


def _load():
    with Path(__file__).with_name("airports.csv").open(encoding="utf-8", newline="") as f:
        return {r["code"]: r for r in csv.DictReader(f)}


AIRPORTS = _load()
INDEX = {k: tr_ascii_fold(" ".join([k, r["city"], r["country"], r["name"]]))
         for k, r in AIRPORTS.items()}


def search(query):
    q = tr_ascii_fold(query.strip()[:80])
    if not q:
        codes = ["IST", "SAW", "ESB", "ADB", "AYT", "JFK", "CDG", "LHR", "HND", "DXB", "SYD"]
    else:
        codes = [k for k, text in INDEX.items() if all(t in text for t in q.split())]
        codes.sort(key=lambda k: (k.lower() != q, tr_ascii_fold(AIRPORTS[k]["city"]) != q,
                                  not tr_ascii_fold(AIRPORTS[k]["city"]).startswith(q),
                                  AIRPORTS[k]["major"] != "1", k))
    return [AIRPORTS[k] for k in codes[:25] if k in AIRPORTS]


def _clock(ctx):
    return datetime.strptime(f"{ctx['story_date']} {ctx['story_time']}", "%Y-%m-%d %H:%M")


def state(phone, ctx):
    tickets = []
    try:
        now = _clock(ctx)
    except (ValueError, KeyError):
        now = None
    for t in (phone or {}).get("flights", []):
        try:
            dep = datetime.fromisoformat(t["departure"])
            arr = datetime.fromisoformat(t["arrival"])
            mins = int((dep - now).total_seconds() // 60) if now else None
            status = "Planlandı"
            if now and now >= dep:
                status = "Uçuşta" if now < arr else "Tamamlandı"
            due = mins is not None and 0 < mins <= 360
            tickets.append(dict(t, status=status, minutes=mins, due=due, notify=due and not t.get("seen")))
        except (ValueError, KeyError, TypeError):
            continue
    return sorted(tickets, key=lambda t: (t["status"] == "Tamamlandı", t["departure"]))


def quote(phone, ctx, body, currency):
    src = AIRPORTS.get(str(body.get("origin")))
    dst = AIRPORTS.get(str(body.get("destination")))
    if not src or not dst or src == dst:
        raise ValueError("İki farklı havalimanı seç.")
    try:
        now = _clock(ctx)
        dep = datetime.strptime(str(body.get("departure")), "%Y-%m-%dT%H:%M")
    except (ValueError, KeyError):
        raise ValueError("Geçerli bir hikâye tarihi ve kalkış saati seç.") from None
    if dep <= now:
        raise ValueError("Kalkış hikâye saatinden sonra olmalı.")
    lat1, lon1, lat2, lon2 = [math.radians(float(r[k])) for r in (src, dst) for k in ("lat", "lon")]
    a = math.sin((lat2 - lat1) / 2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2 - lon1) / 2)**2
    km = round(12742 * math.asin(math.sqrt(min(1, a))))
    duration = 35 + 5 * math.ceil(km / 70)
    try:
        arrival = dep + timedelta(minutes=duration)
    except OverflowError:
        raise ValueError("Bu tarih aralık dışında.") from None
    start, end = dep.isoformat(timespec="minutes"), arrival.isoformat(timespec="minutes")
    if any(start < t["arrival"] and end > t["departure"] for t in state(phone, ctx)):
        raise ValueError("Bu saatlerde zaten bir biletin var.")
    fare = 690 + km * 1.35 + (500 if src["country"] != dst["country"] else 0)
    price = phone_os._round_nice_price(fare * phone_os._currency_scale_from_try(currency), currency)
    return dict(origin=src["code"], destination=dst["code"], route=f"{src['city']} → {dst['city']}",
                departure=start, arrival=end, km=km, duration=duration, price=price, currency=currency)


def action(path, store, conv, phone, norm, snap, ctx, mid, user, body):
    if path == "/air/seen":
        ids = {t["id"] for t in state(phone, ctx) if t["notify"]}
        for t in phone.get("flights", []):
            if t["id"] in ids and t["id"] == body.get("id"):
                t["seen"] = True
        return dict(ok=True)
    currency = phone_os.resolve_bank_state(phone, norm, snap)["currency"]
    ticket = quote(phone, ctx, body, currency)
    if path == "/air/quote":
        return dict(ok=True, ticket=ticket)
    if body.get("price") != ticket["price"] or body.get("currency") != currency:
        raise ValueError("Fiyat değişti. Uçuşu yeniden sorgula.")
    ok, tx, bank = phone_credit.purchase(
        store, conv, phone, norm, snap, body, ticket["price"], "Uçak bileti · " + ticket["route"],
        party="MeirAir", date=ctx["story_date"], story_time=ctx["story_time"], mid=mid, undoable=True)
    if not ok:
        raise ValueError(tx)
    ticket.update(id=uuid.uuid4().hex[:8].upper(), passenger=user, purchase_id=tx["id"],
                  payment=body.get("payment", "cash"), account=tx["account"])
    phone.setdefault("flights", []).append(ticket)
    phone_os.append_story_memory(
        store, conv["conversation_id"],
        f"{user}, MeirAir üzerinden {ticket['route']} için {ticket['departure'].replace('T', ' ')} kalkışlı bilet aldı.",
        owners=[user], is_pinned=False, bank_tx_id=tx["id"])
    return dict(ok=True, ticket=ticket, bank=bank, target_message_id=bank.get("synced_message_id") or mid,
                rulebook_snapshot=snap if bank.get("linked_rulebook") else None)


def context(phone):
    flights = (phone or {}).get("flights", [])
    if not flights:
        return ""
    lines = [f"{t['passenger']} · {t['route']} ({t['origin']}–{t['destination']}) "
             f"{t['departure']} → {t['arrival']}" for t in flights[-6:]]
    return "[MeirAir · private bookings, story time. A ticket alone does not imply travel.]\\n" + "\\n".join(lines)
