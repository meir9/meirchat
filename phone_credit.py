"""Simulated credit line. Only posted purchases create debt. Collection uses story dates."""
import datetime
import math
import time
import uuid

import phone_os


def next_due(date, day):
    year, month = date.year, date.month
    if date.day >= day:
        year += month == 12
        month = month % 12 + 1
    return datetime.date(year, month, day).isoformat()


def manage(phone, state, action, body):
    bank = phone["bank"]
    card = bank.get("credit")
    if action == "close":
        extra = bank.get("extra", [])
        account = next((a for a in extra if a["meter_id"] == body.get("meter_id")), None)
        if not account or account["balance"] != 0 or account["currency"] != state["currency"]:
            raise ValueError("Yalnızca eklediğin sıfır bakiyeli hesapları silebilirsin.")
        extra.remove(account)
    elif action == "issue":
        if card:
            raise ValueError("Zaten bir kredi kartın var.")
        try:
            day = int(str(body.get("day")))
            limit = round(float(body.get("limit")), 2)
        except (TypeError, ValueError, OverflowError):
            raise ValueError("Limit ve ödeme günü gir.") from None
        if not 1 <= day <= 28 or not 0 < limit <= 1e9:
            raise ValueError("Ödeme gününü 1–28 aralığında, limiti pozitif gir.")
        bank["credit"] = dict(last4=str(1000 + uuid.uuid4().int % 9000), day=day, limit=limit,
                              debt=0, due="", currency=state["currency"])
    elif action == "cancel":
        if not card or card["debt"]:
            raise ValueError("İptal için önce kart borcunu kapat.")
        del bank["credit"]


def charge(phone, norm, snap, date, amount, title):
    state = phone_os.resolve_bank_state(phone, norm, snap)
    bank = phone["bank"]
    card = bank.get("credit")
    if not card or state["currency"] != card["currency"]:
        return False, "Bu para birimine bağlı kredi kartın yok.", state
    if not date or not math.isfinite(amount) or amount <= 0 or card["debt"] + amount > card["limit"] + .00001:
        return False, "Kart limiti yetersiz veya tutar geçersiz.", state
    if card["due"] and card["due"] <= date:
        return False, "Önce vadesi gelen borcunu öde.", state
    if not card["debt"]:
        card["due"] = next_due(datetime.date.fromisoformat(date), card["day"])
    card["debt"] = round(card["debt"] + amount, 2)
    tx = dict(id="tx-"+uuid.uuid4().hex[:10], kind="credit_purchase", title=title[:100], amount=-amount,
              account="Kredi kartı •"+card["last4"], currency=card["currency"], story_time=date,
              balance_after=state["balance"], ts=int(time.time()*1000))
    bank["transactions"].append(tx)
    del bank["transactions"][:-60]
    return True, tx, phone_os.resolve_bank_state(phone, norm, snap)


def collect(store, conv, phone, norm, snap, date, mid="", manual=False):
    card = (phone or {}).get("bank", {}).get("credit")
    if not card or not card["debt"] or not date or (not manual and date < card["due"]):
        return False
    state = phone_os.resolve_bank_state(phone, norm, snap)
    if state["currency"] != card["currency"] or state["balance"] < card["debt"]:
        return False
    ok, tx, bank = phone_os.apply_money_change(
        store, conv, phone, norm, snap, -card["debt"], "Kredi kartı borç ödemesi",
        party="MeirBank", kind="credit_payment", story_time=date, active_msg_id=mid)
    if not ok:
        return False
    history = store.get("conversation_rb_history", {}).get(conv["conversation_id"], [])
    if history and history[-1].get("bank_tx_id") == tx["id"]:
        history[-1]["credit_before"] = dict(card)
    card.update(debt=0, due="")
    return True
