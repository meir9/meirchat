"""Simulated credit line. Only posted purchases create debt. Collection uses story dates."""
import copy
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


def purchase(store, conv, phone, norm, snap, body, amount, title, *, date, story_time, mid,
             party, kind="debit", meter_id="", undoable=False):
    """Charge the selected source only. Prices and story dates come from the app, never the selector."""
    method = body.get("payment", "cash")
    if method == "cash":
        return phone_os.apply_money_change(
            store, conv, phone, norm, snap, -amount, title, party=party, kind=kind,
            story_time=story_time, meter_id=meter_id, active_msg_id=mid)
    state = phone_os.resolve_bank_state(phone, norm, snap)
    if method != "credit":
        return False, "Geçersiz ödeme yöntemi.", state
    card = phone["bank"].get("credit")
    if not card or state["currency"] != card["currency"]:
        return False, "Bu para birimine bağlı kredi kartın yok.", state
    if body.get("card_last4", card["last4"]) != card["last4"]:
        return False, "Kart değişti. Ödeme yöntemini yeniden seç.", state
    try:
        today = datetime.date.fromisoformat(date)
    except (ValueError, TypeError):
        return False, "Kart ödemesi için hikâye tarihini kontrol et.", state
    if not math.isfinite(amount) or round(amount, 2) <= 0:
        return False, "Kart tutarı geçersiz.", state
    if card["due"] and card["due"] <= date:
        return False, "Önce vadesi gelen borcunu öde.", state
    amount = round(amount, 2)
    if round(card["debt"] + amount, 2) > card["limit"]:
        return False, "Kredi kartının kullanılabilir limiti yetersiz.", state
    before = dict(card)
    if not card["debt"]:
        card["due"] = next_due(today, card["day"])
    # A new statement can start on the same date after a manual payment.
    if not card.get("cycle"):
        card["cycle"] = uuid.uuid4().hex
    result = _post_card(phone, norm, snap, amount, title, party, date, state["balance"])
    if undoable and state["linked_rulebook"] and isinstance(snap, dict):
        # Save the snapshot before any inventory changes. The transaction ID links the ticket or items.
        tx = result[1]
        history = store.setdefault("conversation_rb_history", {}).setdefault(conv["conversation_id"], [])
        history.append({
            "ts": tx["ts"], "reason": f"iPhone: {title[:60]}", "msg_id": mid, "bank_tx_id": tx["id"],
            "prev_snapshot": copy.deepcopy(snap), "credit_before": before, "credit_after": dict(card),
            "changes": [{"meter": tx["account"], "before": before["debt"], "after": card["debt"]}],
        })
        del history[:-40]
    return result


def _post_card(phone, norm, snap, amount, title, party, date, balance):
    bank = phone["bank"]
    card = bank["credit"]
    card["debt"] = round(card["debt"] + amount, 2)
    if not card["debt"]:
        card["due"] = ""
        card.pop("cycle", None)
    tx = dict(id="tx-"+uuid.uuid4().hex[:10], kind="credit_purchase" if amount > 0 else "credit_refund",
              title=title[:100], party=party[:60], amount=-amount, account="Kredi kartı •"+card["last4"],
              currency=card["currency"], story_time=date, ts=int(time.time()*1000),
              balance_after=balance)
    bank.setdefault("transactions", []).append(tx)
    del bank["transactions"][:-60]
    return True, tx, phone_os.resolve_bank_state(phone, norm, snap)


def refund_ride(store, conv, phone, norm, snap, ride, now, mid):
    """Reverse an open card charge, or return already paid funds to the account."""
    state = phone_os.resolve_bank_state(phone, norm, snap)
    if ride.get("currency", state["currency"]) != state["currency"]:
        return False, "İade için yolculuğun para birimine dön.", state
    fare = float(ride["fare"])
    title = f"Uber iptal iadesi: {ride['class_name']}"
    if ride.get("payment") == "credit":
        card = phone["bank"].get("credit")
        if card and card.get("cycle") and ride.get("card_cycle") == card["cycle"]:
            if card["currency"] != state["currency"] or card["debt"] < fare:
                return False, "Kart borcu veya para birimi iadeyle uyuşmuyor.", state
            return _post_card(phone, norm, snap, -fare, title, "Uber İade", now, state["balance"])
    return phone_os.apply_money_change(store, conv, phone, norm, snap, fare, title,
                                       party="Uber İade", kind="credit", story_time=now, active_msg_id=mid)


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
    card.pop("cycle", None)
    return True
