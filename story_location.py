"""Resolve player location from explicit player actions, never generated dialogue."""
import re


def lower(value):
    return str(value or "").replace("I", "ı").replace("İ", "i").replace("’", "'").lower()


_KEY = re.compile(r"\b(?:lokasyon|konum|mek[aâ]n|location|place|where|bölge|bulundu[ğg]u yer|yer)(?:u|i|um|umuz|imiz|si|ı)?\b")


def meter(book):
    """Prefer a player meter over a generic one. Do not mistake e.g. 'kariyer' for 'yer'."""
    best, score = None, -1
    for m in (book or {}).get("meters") or []:
        if not isinstance(m, dict) or not m.get("id") or m.get("type", "") not in ("select", "text", "string", ""):
            continue
        if lower(m.get("tracks")) in ("char", "character", "npc"):
            continue
        fields = [re.sub(r"[_\d]+", " ", lower(m.get(k))).strip() for k in ("id", "label", "name")]
        if not any(_KEY.search(f) for f in fields):
            continue
        rank = 2 * (m.get("tracks") == "user") + any(_KEY.fullmatch(f) for f in fields)
        if rank > score:
            best, score = m, rank
    return best


def read(book, snapshot):
    m = meter(book)
    if not m or not snapshot:
        return ""
    state = (snapshot.get("meters") or {}).get(m["id"]) or {}
    if m.get("type") != "select":
        return str(state.get("text", m.get("default")) or "").strip()
    sel = state.get("selected", m.get("default"))
    if isinstance(sel, dict):
        sel = sel.get("id")
    for opt in m.get("items") or []:
        if isinstance(opt, dict) and opt.get("id") == sel:
            return str(opt.get("label") or opt.get("name") or sel).strip()
    return str(state.get("text") or sel or "").strip()


# Only a completed arrival, first-person roleplay action, or impersonal scene change.
# End the clause at the verb. "Gittim mi", "gittim dedim" and "gitmedim" do not match.
_MOVE = re.compile(
    r"(?P<place>.+?)\s+(?P<verb>gidildi|gittim|gittik|giderim|gideriz|"
    r"geldim|geldik|gelindi|vardım|vardık|varıldı|ulaştım|ulaştık|ulaşıldı|"
    r"geçtim|geçtik|geçildi|geçerim|geçeriz|girdim|girdik|girildi|girerim|gireriz|"
    r"döndüm|döndük|dönüldü|dönerim|döneriz|çıktım|çıktık|çıkıldı|çıkarım|çıkarız|"
    r"çıkıyorum|giriyorum|geçiyorum|dönüyorum|giriyoruz|geçiyoruz|çıkıyoruz|dönüyoruz|"
    r"gitti|gider|girdi|girer|geçti|geçer|döndü|çıktı|çıkar)$"
)
_THIRD = {"gitti", "gider", "girdi", "girer", "geçti", "geçer", "döndü", "çıktı", "çıkar"}
_PAST_OR_PLAN = re.compile(
    r"\b(?:dün|eskiden|geçen|önceden|yarın|eğer|keşke|belki|hayal\w*|rüya\w*|"
    r"hatırla\w*|anlat\w*|varsay\w*|sanki|galiba|normalde|genelde|her gün|bir keresinde|"
    r"gitmek|gitme[yz]|gitmed\w*|plan\w*|söyle\w*|düşün\w*|zamanında|önce|demin|geçmişte|"
    r"az sonra|bir ara|bazen|daima|genellikle|her zaman|her sabah|dedi ki|diyor ki)\b"
)
_QUOTES = re.compile(
    r""""[^"\n]*(?:"|$)|“[^”\n]*(?:”|$)|«[^»\n]*(?:»|$)|(?<!\w)‘[^’\n]*’|(?<!\w)'[^'\n]+'(?!\w)""",
    re.M,
)
_OWNER = re.compile(r"(?<=\w)'(?:n?[ıiuü]n)\b")
_COMMON = ("Dışarı", "Ev", "Salon", "Mutfak", "Oda", "Yatak odası", "Banyo", "Bahçe", "Ofis", "İş",
           "Okul", "Park", "Kafe", "Market", "Restoran", "Sahil", "Sokak", "Hastane", "Otel", "Havalimanı")


_VENUES = {lower(s) for s in _COMMON} | {"restoranı", "restorant", "iş yeri", "bar", "mağaza", "plaj"}


def _key(s):
    return " ".join(_OWNER.sub("", lower(s)).replace("'", "").split())


def _directions(name):
    forms = {name + suffix for suffix in ("a", "e", "ya", "ye", "na", "ne", "ına", "ine", "una", "üne")}
    if name.endswith(("ı", "i", "u", "ü")):
        forms.update((name[:-1]+"a", name[:-1]+"e"))
    if name.endswith(("k", "p", "ç", "t")):
        soft = name[:-1] + {"k":"ğ", "p":"b", "ç":"c", "t":"d"}[name[-1]]
        forms.update((soft+"a", soft+"e", soft+"ına", soft+"ine"))
    if name in ("dışarı", "dışarısı", "dış mekan", "dış mekân", "dışarıda"):
        forms.update(("dışarı", "dışarıya"))
    return forms


def _resolve(place, options):
    """A full name beats a shorthand. Never choose between two restaurants by order."""
    best, matches = 0, set()
    key = _key(place)
    for oid, label in options:
        primary, sep, tail = label.partition("/")
        primary = _key(primary)
        aliases = {primary}
        if sep:
            tail = _key(tail)
            aliases.add(primary + " " + tail)
            # "Valeria/Restoran" has a venue alias. "Rams Park/İstanbul" must not match a city trip.
            if tail in _VENUES:
                aliases.add(tail)
        if _OWNER.search(lower(label)):
            aliases.add(primary.split(" ", 1)[-1])
        for alias in aliases:
            if not alias:
                continue
            for form in _directions(alias):
                if key != form and not key.endswith(" " + form):
                    continue
                # An explicit owner must match. Do not send Ayşe to Valeria's venue.
                prefix = key[:-len(form)].strip()
                if prefix and _OWNER.search(lower(place)) and " " not in alias:
                    continue
                rank = len(form) * 2 + (alias == primary)
                if rank > best:
                    best, matches = rank, set()
                if rank == best:
                    matches.add(oid)
    return next(iter(matches)) if len(matches) == 1 else ""


def destination(message, m=None, char_name="", user_name=""):
    """Return a known select ID, or a display name when the world uses free text."""
    if not message:
        return ""

    def expand(s):
        return str(s).replace("{{user}}", user_name).replace("{{char}}", char_name)

    fixed = (m or {}).get("type") == "select"
    options = [(x["id"], expand(x.get("label") or x.get("name") or x["id"]))
               for x in (m or {}).get("items") or [] if isinstance(x, dict) and x.get("id")] if fixed else [
                   (s, s) for s in _COMMON]
    result = ""
    text = _QUOTES.sub(" ", expand(message))
    for part in re.split(r"(\*{1,3}[^*]+\*{1,3})", text):
        marked = part.startswith("*")
        if part.startswith("***") and part.endswith("***"):
            # Exact place-only director beat, e.g. ***Salon***. A bare mention is not a move.
            title = _key(part.strip("* ."))
            ids = {oid for oid, label in options if title and _key(label) == title}
            if len(ids) == 1:
                result = ids.pop()
        for sentence in re.split(r"[.!;\n]+", part.strip("*")):
            sentence = re.sub(r"^/cmd\s+", "", sentence.strip(), flags=re.I)
            # Allow clock timestamps like 22:00 while still rejecting dialogue lines like "Valeria: ...".
            if "?" in sentence or re.search(r"(?<!\d):|:(?!\d)", sentence) or _PAST_OR_PLAN.search(lower(sentence)):
                continue
            for clause in re.split(r",|\s+ve\s+", sentence):
                raw = " ".join(clause.split())
                match = _MOVE.fullmatch(lower(raw))
                if not match:
                    continue
                if not marked and match["verb"].endswith(("rim", "rım", "riz", "rız", "yorum", "yoruz")):
                    continue
                place = raw[:match.end("place")]
                if match["verb"] in _THIRD:
                    full_u = lower(user_name)
                    first_u = full_u.split()[0] if full_u.split() else ""
                    low_p = lower(place)
                    actor = next((a + " " for a in (full_u, first_u) if a and low_p.startswith(a + " ")), "")
                    if not marked or not actor:
                        continue
                    place = place[len(actor):]
                if match["verb"].startswith("çık") and lower(place) in ("evden", "evimden", "binadan"):
                    place = "dışarı"
                hit = _resolve(place, options)
                if not fixed and not hit:
                    # Preserve the spelling of named places and possessive venue names.
                    proper = re.search(r"\b([A-ZÇĞİÖŞÜ][\w-]+)['’](?:ya|ye|na|ne|a|e)$", place)
                    venue = re.search(r"\b(\w+['’]n?[ıiuü]n) (restoran|ev|kafe|ofis|oda)(?:ına|ine|sine|sına|a|e)$", place, re.I)
                    if proper:
                        hit = proper[1]
                    elif venue:
                        hit = venue[1] + " " + {"restoran":"restoranı", "ev":"evi", "kafe":"kafesi",
                                                "ofis":"ofisi", "oda":"odası"}[lower(venue[2])]
                if hit:
                    result = hit
    return result


def apply(book, snapshot, message, char_name="", user_name=""):
    """Same transition for prompt preview and commit. Caller owns the snapshot."""
    m = meter(book)
    if not m or not snapshot or m.get("ai_enabled") is False:
        return
    target = destination(message, m, char_name, user_name)
    if not target:
        return
    state = snapshot.setdefault("meters", {}).setdefault(m["id"], {})
    if m.get("type") == "select":
        if target == state.get("selected"):
            return
        state.update(selected=target, value=1, turn_item_id=target)
        state.pop("text", None)
        opt = next(x for x in m["items"] if isinstance(x, dict) and x.get("id") == target)
        if opt.get("revealed") is False:
            revealed = state.setdefault("revealed_items", [])
            if not any((r.get("id") if isinstance(r, dict) else r) == target for r in revealed):
                label = str(opt.get("label") or target).replace("{{user}}", user_name).replace("{{char}}", char_name)
                revealed.append(dict(id=target, label=label))
    elif target != state.get("text"):
        state.update(text_from=state.get("text", ""), text=target[:80])
