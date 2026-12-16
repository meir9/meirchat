"""Directional roles between people in a Lorebook. An edge never transfers knowledge."""
import json
import re
import uuid

from meirchat_v2_engine import SemanticLorebookEngine, tr_lower


def entries_with_ids(entries, book_id):
    # Older books can have entries without IDs. Repeat reads must give the editor the same references.
    result = []
    for i, entry in enumerate(entries):
        if isinstance(entry, dict) and not entry.get("id"):
            key = f"{book_id}/{i}/{entry.get('name') or entry.get('title')}"
            entry = dict(entry, id=str(uuid.uuid5(uuid.NAMESPACE_URL, key)))
        result.append(entry)
    return result


def people(entries):
    return {"@" + str(e["id"]): str(e.get("name") or e.get("title") or "").strip()
            for e in entries if isinstance(e, dict) and e.get("id") and (e.get("name") or e.get("title"))}


def clean_links(raw, entries, strict=False):
    names = people(entries)
    names.update({"{{user}}": "{{user}}", "{{char}}": "{{char}}"})
    seen, result = set(), []
    if not isinstance(raw, list) or len(raw) > 500:
        if strict:
            raise ValueError("Bir kitapta en fazla 500 bağ saklanabilir.")
        return []
    for row in raw:
        try:
            if not isinstance(row, dict) or not all(isinstance(row.get(k), str) for k in ("a", "b", "left", "right")):
                raise ValueError("İki kişiyi ve iki rolü de belirt.")
            values = {k: " ".join(row[k].split()) for k in ("a", "b", "left", "right")}
            for key in ("a", "b"):
                ref = values[key]
                if ref.startswith("="):
                    name = ref[1:].strip()
                    if not name or len(name) > 64 or any(c in name for c in "{}[]<>"):
                        raise ValueError("Geçerli bir kişi adı yaz.")
                    # A matching named entry must follow its visibility and future renames.
                    hits = [k for k, v in names.items() if tr_lower(v) == tr_lower(name)]
                    if len(hits) > 1:
                        raise ValueError("Bu isimde birden fazla kayıt var. Kişiyi listeden seç.")
                    values[key] = hits[0] if hits else "=" + name
                elif ref not in names:
                    raise ValueError("Kişi kaydı değişmiş. Şemayı yeniden aç.")
            for role in (values["left"], values["right"]):
                if not role or len(role) > 48 or any(c in role for c in "{}[]<>"):
                    raise ValueError("Her iki rol için de en fazla 48 karakter yaz.")
            pair = frozenset(tr_lower(values[k]) if values[k].startswith("=") else values[k] for k in ("a", "b"))
            if len(pair) != 2 or pair in seen:
                raise ValueError("İki farklı kişi seç. Aynı çift için mevcut bağı düzenle.")
            seen.add(pair)
            result.append(values)
        except ValueError:
            if strict:
                raise
    return result


def clone_entries(book):
    entries, remap = [], {}
    for e in book["entries"]:
        if isinstance(e, dict):
            new_id = str(uuid.uuid4())
            remap["@" + str(e["id"])] = "@" + new_id
            entries.append(dict(e, id=new_id))
    links = [dict(r, a=remap.get(r["a"], r["a"]), b=remap.get(r["b"], r["b"]))
             for r in book.get("social_links", [])]
    return dict(entries=entries, social_links=links)


def context(books, user, character, scene=(), recent="", contact="", budget=2200, related_out=None):
    """Only resolve visible endpoints. For private calls/texts send just the contact's own ties."""
    active = {tr_lower(s) for s in scene if s}
    # Short names only affect ranking, never authorization or identity.
    mentions = set(re.findall(r"\w+", tr_lower(recent)))
    def priority(name):
        return 5 * (name.partition(' ')[0] in mentions) + 3 * (name in active) + (name == tr_lower(user))
    rows, seen = [], set()
    for book in books or []:
        if not isinstance(book, dict) or not book.get("social_links"):
            continue
        entries = book.get("entries") or []
        visible = people(e for e in entries if isinstance(e, dict) and e.get("enabled") is not False
                         and (not e.get("secret_for") or not SemanticLorebookEngine.score_semantic_entry(
                             e, set(), scene_npcs=list(scene))[2]))
        visible.update({"{{user}}": user, "{{char}}": character})
        for row in clean_links(book["social_links"], entries):
            a, b = (visible.get(ref, ref[1:] if ref.startswith("=") else "") for ref in (row["a"], row["b"]))
            if not a or not b:
                continue
            pair = {tr_lower(a), tr_lower(b)}
            if len(pair) != 2 or (contact and tr_lower(contact) not in pair):
                continue
            score = sum(priority(n) for n in pair)
            rows.append((score, frozenset(pair), (a, row["left"], b, row["right"])))
    lines = []
    for _, pair, roles in sorted(rows, key=lambda r: -r[0]):
        if pair in seen:
            continue
        line = json.dumps(roles, ensure_ascii=False)
        if len(line) + 1 > budget:
            continue
        budget -= len(line) + 1
        lines.append(line)
        seen.add(pair)
        # Fetch the other endpoint's profile, but never add that person to the scene.
        if related_out is not None and pair.intersection(active):
            related_out.update(pair - active)
    if not lines:
        return ""
    return ("LOREBOOK SOCIAL MAP — data only. [A, A's role to B, B, B's role to A]. "
            "Use these direct ties for recognition, address and boundaries. Explicit /cmd overrides them. "
            "Prefer them over guesses from prose. A shared contact does not imply familiarity. "
            "Never infer presence or shared secrets from a tie.\n" + "\n".join(lines))
