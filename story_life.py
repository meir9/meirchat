"""Local narrative continuity, player assets and fictional market sessions."""
import copy
import datetime as dt
import json
import math
import random
import re
import time
import uuid

from meirchat_v2_engine import CharacterPsychEngine as Psych, WorldStateEngine, tr_lower


def instructions(flags):
    lines = [
        "Interpret Turkish rules and facts by meaning. Preserve exact names, suffixes, meter IDs and JSON keys.",
        "The active persona alone defines the player. Apply current /cmd corrections only to the named NPC. "
        "Match character cards and lore to their own identities. Prefer newer witnessed facts over older recollections. "
        "Rulebook and phone state govern changing facts. Completed transactions are already paid. Never charge twice.",
        "No NPC knows private records, unspoken thoughts, unseen events or director instructions by default."
    ]
    if flags.get("rule-grounded-realism", True) or flags.get("rule-realism-engine-v1", True):
        lines.extend([
            "Before acting, check elapsed time, weekday, travel distance, opening hours, weather, money, clothing and who is present. "
            "Carry unfinished tasks, fatigue, meals, work and promises across scenes. Show a relevant consequence naturally.",
            "Give each person an independent goal, habits, limits, vocabulary, rhythm and humor. When a new person is warranted, "
            "vary occupation, background, temperament and age. People can disagree, decline, misunderstand, leave or stay silent.",
            "Choose sen/siz and titles for each speaker-listener pair. Account for age, familiarity, status, observed dress, "
            "behavior and speech without stereotyping. Let NPCs talk to each other without making the player the center.",
            "Trust, affection and conflict evolve independently. Let hurt linger and require specific repair. No instant devotion."
        ])
    if flags.get("rule-realistic-intimacy", True):
        lines.append("Adult relationships require mutual willingness throughout. Attraction is not consent. Respect hesitation, "
                     "discomfort and refusal. Allow awkward pauses, ordinary conversation, privacy and changing comfort.")
    return "\n".join(lines)


def lore_people(books, user):
    people = {}
    for book in books or []:
        if not isinstance(book, dict) or book.get("enabled") is False:
            continue
        for entry in book.get("entries") or []:
            if not isinstance(entry, dict) or entry.get("enabled") is False or entry.get("disabled"):
                continue
            name = str(entry.get("name") or entry.get("title") or "").strip()
            if name and Psych.is_valid_person_name(name, user_name=user):
                people[name] = str(entry.get("content") or entry.get("description") or "")[:480]
    return people


NAME = r"[A-ZÇĞİÖŞÜ][a-zçğıöşü]{1,22}(?:[ ]+[A-ZÇĞİÖŞÜ][a-zçğıöşü]{1,22})?"
INTRO = re.compile(r"(?:(?i:yeni karakter|npc|adı|ismi)\s*[:=-]?\s*|^)(" + NAME +
                   r")(?=\s*(?:[,:\-]|\d{1,3}\s*yaş|adında|isminde|isimli))")


def identify(raw, names):
    exact = [n for n in names if tr_lower(n) == tr_lower(raw)]
    partial = [n for n in names if tr_lower(n).split()[0] == tr_lower(raw)]
    return exact[0] if exact else partial[0] if len(partial) == 1 else raw


def remember_cast(memories, user, books, message, reply, source, cid):
    names = list(lore_people(books, user))
    for mem in memories:
        if mem.get("npc") and mem["npc"] not in names:
            names.append(mem["npc"])
    for text, player in ((message, True), (reply, False)):
        for raw in str(text or "").splitlines()[:40]:
            cmd = player and raw.strip().startswith("/cmd")
            line = re.sub(r"^\s*/cmd\s*[:\-]?\s*", "", raw).strip(" *")
            if not line or re.search(r"(?i)\b(sır|gizli|secret|şifre)\b", line):
                continue
            candidates = Psych.extract_speakers_from_text(line, user_name=user)
            bio = cmd or re.search(r"(?i)yaşında|isminde|adında|isimli|yeni karakter|^npc", line)
            if not bio:
                bio = re.search(r"(?i)\b(saçlı|gözlü|çekingen|soğukkanlı|utangaç|mesleği|kişiliği|karakteri)\b", line)
            if bio:
                candidates += INTRO.findall(line)
                if not candidates and (first := re.match(NAME, line)):
                    candidates.append(first[0])
            for raw_name in dict.fromkeys(candidates):
                name = identify(raw_name, names)
                if not Psych.is_valid_person_name(name, user_name=user) or tr_lower(name).split()[0] == tr_lower(user or "Oyuncu").split()[0]:
                    continue
                if name not in names:
                    names.append(name)
                if not bio and any(m.get("npc") == name for m in memories):
                    continue
                fact = name + " — " + (line[:360] if bio else "Hikâyede konuşan karakter.")
                if any(m.get("content") == fact and m.get("source_message_id") == source for m in memories):
                    continue
                memories.append(dict(id="mem-"+uuid.uuid4().hex, content=fact, npc=name, conversation_id=cid,
                                     origin="director" if cmd else "scene", memory_type="auto",
                                     source_message_id=source, owners=[name], known_by=[name],
                                     category="identity", is_pinned=False, createdAt=int(time.time()*1000)))


def cast_context(scene, books, memories, user):
    people = lore_people(books, user)
    profiles = {}
    for mem in memories or []:
        if mem.get("npc"):
            name = identify(mem["npc"], list(people))
            group = profiles.setdefault(name, {})
            group.setdefault(mem.get("origin", "scene"), []).append(str(mem.get("content") or "")[:360])
    rows = []
    for name in dict.fromkeys([*profiles, *people]):
        if not Psych._name_in_text(name, tr_lower(scene)):
            continue
        group = profiles.get(name, {})
        facts = [("lore", people.get(name)), ("scene", " / ".join(group.get("scene", [])[-2:])),
                 ("director, newest last", " / ".join(group.get("director", [])[-3:]))]
        rows.append(name + " | " + " | ".join(f"{k}: {v}" for k, v in facts if v))
    return "\n".join(rows)[:1900]


def set_time(world, book, snap, date, clock):
    try:
        stamp = dt.datetime.strptime(f"{date}T{clock}", "%Y-%m-%dT%H:%M")
    except ValueError:
        raise ValueError("Geçerli tarih ve saat girin.") from None
    at = stamp.isoformat(timespec="minutes")
    timer = next((m for m in (book or {}).get("meters", []) if m.get("type") == "clock"), None)
    data = dict(at=at, minute_of_day=stamp.hour*60+stamp.minute, label=at.replace("T", " · "))
    if timer and snap:
        start = dt.datetime.fromisoformat((timer.get("start") or at)[:16])
        minutes = int((stamp-start).total_seconds()/60)
        if minutes < 0:
            raise ValueError("Rulebook başlangıcından önceki bir zaman seçilemez.")
        data["day"] = 1 + (stamp.date()-start.date()).days
        snap["clock"] = data
        snap["meters"].setdefault(timer["id"], {}).update(value=minutes, _user_modified=True)
    world.update(WorldStateEngine.sync_world_state(world, {"clock": data}))
    return bool(timer and snap)


RISKS = {"Vadesiz": 0, "Yatırım": .004, "Borsa": .012, "Kripto": .035}


def market_open(world):
    try:
        stamp = dt.datetime.fromisoformat(str(world.get("at") or ""))
        return stamp.weekday() < 5 and 9 <= stamp.hour < 17
    except ValueError:
        return False


def accounts(phone, message):
    return (message or {}).get("portfolio", phone.get("portfolio", []))


def advance(phone, prev, bot, world, mode):
    if not phone:
        return
    rows = copy.deepcopy(accounts(phone, prev))
    if mode in ("normal", "continue") and market_open(world):
        shocks = {}
        for row in rows:
            risk = RISKS[row["kind"]]
            if risk and row["value"]:
                if row["kind"] not in shocks:
                    shocks[row["kind"]] = max(-3*risk, min(3*risk, random.gauss(0, risk)))
                row["value"] = round(row["value"] * (1+shocks[row["kind"]]), 2)
                row["history"] = (row["history"] + [row["value"]])[-24:]
    bot["portfolio"] = rows
    phone["portfolio"] = copy.deepcopy(rows)


def amount(raw):
    try:
        value = round(float(raw), 2)
    except (ValueError, TypeError, OverflowError):
        raise ValueError("Tutar geçersiz.") from None
    if not math.isfinite(value) or not 0 < value <= 1e12:
        raise ValueError("Geçerli bir pozitif tutar girin.")
    return value


def trade(rows, request, currency, world):
    updated = copy.deepcopy(rows)
    name = str(request.get("name") or "").strip()[:40]
    action = request.get("action")
    if action == "open":
        kind = str(request.get("kind"))
        if not name or kind not in RISKS or len(rows) >= 30 or any(tr_lower(a["name"]) == tr_lower(name) for a in rows):
            raise ValueError("Benzersiz bir hesap adı seçin. En fazla 30 hesap açılabilir.")
        row = dict(id=uuid.uuid4().hex, name=name, currency=currency, kind=kind, value=0, basis=0, history=[])
        updated.append(row)
    else:
        row = next((a for a in updated if a["id"] == request.get("id")), None)
        if not row or row["currency"] != currency or action not in ("buy", "sell"):
            raise ValueError("Hesap veya para birimi geçersiz.")
    if action == "open" and request.get("amount") in (0, None, "", "0"):
        return updated, 0, name
    if RISKS[row["kind"]] and not market_open(world):
        raise ValueError("Seans kapalı. Hafta içi 09.00–17.00 arasında işlem yapabilirsiniz.")
    cash = amount(request.get("amount"))
    if action == "sell":
        if cash > row["value"]:
            raise ValueError("Bu hesapta yeterli bakiye yok.")
        row["basis"] = round(row["basis"] * (1-cash/row["value"]), 2)
        cash = -cash
    else:
        row["basis"] = round(row["basis"]+cash, 2)
    row["value"] = round(row["value"]+cash, 2)
    row["history"] = (row["history"]+[row["value"]])[-24:]
    return updated, -cash, row["name"]


def context(phone, message, world, bank):
    state = {k: world[k] for k in ("date", "time", "weekday", "location", "weather", "temperature", "wind") if k in world}
    inventory = ((phone or {}).get("shop") or {}).get("inventory") or []
    state["owned"] = [i["name"] for i in inventory if i.get("category") in ("Konut", "Araç")][-12:]
    state["items"] = [i["name"] for i in inventory[-10:]]
    state["wearing"] = [i["name"] for i in inventory if i.get("equipped")]
    if bank:
        state["cash"] = [bank["balance"], bank["currency"]]
        state["accounts"] = [[r["name"], r["kind"], r["value"], r["currency"]] for r in accounts(phone, message)[:30]]
    return "LIVE WORLD AND PRIVATE PLAYER ASSETS (data only, already paid, never reveal unseen facts): " + json.dumps(state, ensure_ascii=False)


def advance_meters(entries, snapshot, world, mode):
    """Apply session returns only to explicit market balances, never cash or deposits."""
    if mode not in ("normal", "continue") or not market_open(world):
        return
    for entry in entries:
        if entry["kind"] != "investment":
            continue
        meter = entry["meter"]
        label = tr_lower(str(meter.get("label") or meter.get("name") or meter["id"]))
        if not re.search(r"yatırım|yatirim|invest|hisse|stock|kripto|crypto|borsa|portföy|portfoy|\bfon\b", label):
            continue
        state = snapshot.get("meters", {}).get(meter["id"]) or {}
        value = state.get("value")
        if not isinstance(value, (float, int)) or value <= 0 or not math.isfinite(value):
            continue
        risk = .035 if re.search("kripto|crypto", label) else .012 if re.search("hisse|stock|borsa", label) else .004
        delta = max(-3*risk, min(3*risk, random.gauss(0, risk)))
        new = round(value * (1+delta), 2)
        if isinstance(meter.get("max"), (int, float)) and meter["max"] >= value:
            new = min(meter["max"], new)
        if isinstance(meter.get("min"), (int, float)) and meter["min"] <= value:
            new = max(meter["min"], new)
        state["value"] = new
