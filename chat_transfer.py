"""Portable single-chat files (Meirchat 2.0 compatible). Only add records, never import account settings."""
import base64
import copy
import hashlib
import json
import math
from pathlib import Path
import re
import uuid

FORMAT = "meirchat.chat"
MAX_BYTES = 32 * 1024 * 1024
COLLECTIONS = ("custom_characters", "personas", "lorebooks", "rulebooks")
CONTEXT = {
    "conversation_rulebooks": dict,
    "conversation_memories": list,
    "conversation_summaries": str,
    "conversation_memory_meta": dict,
}
V2_CONTEXT = {
    "conversation_psych": dict,
    "conversation_world": dict,
    "conversation_rb_history": list,
    "conversation_phone": dict,
}
ALL_CONTEXT = {**CONTEXT, **V2_CONTEXT}
LINKS = ("rulebook_attachments", "lorebook_attachments")
MEDIA_FIELDS = ("avatar_url", "image_url", "cover_url", "background_url", "voice")
MEDIA = re.compile(r"(?:(?:https?://[^/]+)?/)?(?:_local/)?uploads/([a-zA-Z0-9_-]{1,100}\.(?:jpg|jpeg|png|gif|webp|avif|webm))(?:\?[^#]*)?", re.I)


class Invalid(ValueError):
    pass


def require(ok, message="Sohbet dosyası eksik veya bozuk."):
    if not ok:
        raise Invalid(message)


def valid_id(value):
    return isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,150}", value)


def validate_store(store):
    require(isinstance(store, dict) and isinstance(store.get("conversations"), dict),
            "Geçerli bir Meirchat yedeği seçin.")
    for name in COLLECTIONS:
        items = store.get(name)
        require(isinstance(items, list) and all(isinstance(x, dict) and valid_id(x.get("id")) for x in items),
                "Karakter, persona veya kitap kayıtları eksik.")
        require(len({x["id"] for x in items}) == len(items), "Dosyada tekrarlanan kayıt kimliği var.")
    for key, alias in (("custom_characters", "character_id"), ("rulebooks", "rulebook_id"),
                       ("lorebooks", "lorebook_id")):
        for x in store[key]:
            require(not x.get(alias) or x[alias] == x["id"])
    for key, field in (("rulebooks", "meters"), ("lorebooks", "entries")):
        for record in store[key]:
            values = record.get(field, [])
            require(isinstance(values, list) and all(isinstance(x, dict) for x in values))
    for k, v in store.items():
        if k.endswith("_settings") or k in ("user_profile", "user_persist", "rulebook_versions",
                                            "latest_conv_by_char", *LINKS, *ALL_CONTEXT):
            require(isinstance(v, dict))
    if "trashed_conversations" in store:
        require(isinstance(store["trashed_conversations"], list))
    for k, kind in ALL_CONTEXT.items():
        for entry in store.get(k, {}).values():
            require(isinstance(entry, kind))
            if k == "conversation_memories":
                require(all(isinstance(m, dict) and isinstance(m.get("content"), str) for m in entry))
    for k in LINKS:
        for value in store.get(k, {}).values():
            require(not value or valid_id(value) or (k == "lorebook_attachments"
                    and isinstance(value, list) and all(valid_id(x) for x in value)))
    seen = set()
    for c in store["conversations"].values():
        require(isinstance(c, dict) and valid_id(c.get("conversation_id")) and valid_id(c.get("character_id")))
        require(c["conversation_id"] not in seen and isinstance(c.get("messages"), list))
        seen.add(c["conversation_id"])
        ids = set()
        for m in c["messages"]:
            require(isinstance(m, dict) and valid_id(m.get("id")) and m["id"] not in ids
                    and isinstance(m.get("content"), str) and isinstance(m.get("role"), str)
                    and isinstance(m.get("prev_id", ""), (str, type(None))), "Mesaj kayıtları geçersiz.")
            ids.add(m["id"])
        for record in [c, *c["messages"]]:
            for key in ("createdAt", "updatedAt"):
                t = record.get(key) or 0
                require(isinstance(t, (float, int)) and 0 <= t < 10**16 and math.isfinite(t))


def _index(store, key):
    return {x["id"]: x for x in store.get(key, [])}


def _conversations(store):
    # Early releases keyed the first conversation by character ID.
    return {c["conversation_id"]: c for c in store["conversations"].values()}


def _describe(store, c):
    char = _index(store, "custom_characters").get(c["character_id"], {})
    cid = c["conversation_id"]
    return {"id": cid, "character": str(char.get("name") or "Karakter"),
            "label": str(c.get("label") or ""), "messages": len(c["messages"]),
            "memories": len(store.get("conversation_memories", {}).get(cid, [])),
            "updated": c.get("updatedAt") or c.get("createdAt") or 0}


def catalog(store):
    rows = [_describe(store, c) for c in _conversations(store).values()]
    return sorted(rows, key=lambda item: item["updated"], reverse=True)


def _values(value):
    if not value:
        return []
    values = value if isinstance(value, list) else [value]
    require(all(valid_id(x) for x in values))
    return values


def _subset(store, cid):
    """Rebuild the dependency list on both sides so unrelated rows cannot be imported."""
    c = _conversations(store).get(cid)
    require(c, "Sohbet bulunamadı.")
    out = {key: [] for key in COLLECTIONS}
    out["conversations"] = {cid: c}
    for key in ALL_CONTEXT:
        if cid in store.get(key, {}):
            out[key] = {cid: store[key][cid]}
    chars = _index(store, "custom_characters")
    require(c["character_id"] in chars, "Bu sohbetin karakteri bulunamadı.")
    owners = {"conversation:" + cid: c}
    queue = [c["character_id"]]
    while queue:
        key = queue.pop()
        char = chars.get(key)
        if not char or "character:" + key in owners:
            continue
        owners["character:" + key] = char
        out["custom_characters"].append(char)
        for field in ("sub_character_ids", "member_ids", "sub_characters", "members"):
            members = char.get(field) or []
            require(isinstance(members, list))
            for member in members:
                if isinstance(member, dict):
                    member = member.get("id") or member.get("character_id")
                if member:
                    require(valid_id(member))
                    queue.append(member)
    pid = c.get("user_persona_id")
    if pid:
        require(valid_id(pid))
        persona = _index(store, "personas").get(pid)
        if persona:
            owners["persona:" + pid] = persona
            out["personas"].append(persona)
    rb_ids, lb_ids = set(), set()
    if "studio" in c:
        scene = c["studio"]
        require(isinstance(scene, dict) and isinstance(scene.get("live"), dict) and isinstance(scene.get("points"), dict))
        for w in [scene["live"]] + [p["live"] for p in scene["points"].values()]:
            require(isinstance(w.get("people"), list) and w["people"] and isinstance(w.get("facts"), list))
            rb_ids.update(w.get("books", {}))
            rb_ids.update(w.get("off_books", {}))
            lb_ids.update(w.get("lbs", []))
    for owner, obj in owners.items():
        for link, ids in zip(LINKS, (rb_ids, lb_ids)):
            value = store.get(link, {}).get(owner)
            if value:
                ids.update(_values(value))
                out.setdefault(link, {})[owner] = value
        rb_ids.update(_values(obj.get("rulebook_id")))
        for field in ("lorebook_ids", "attached_lorebook_ids", "lorebook_id",
                      "attached_lorebook_id", "attachedLorebookId"):
            lb_ids.update(_values(obj.get(field)))
    settings = store.get("conversation_rulebooks", {}).get(cid, {})
    for obj in [settings, settings.get("snapshot"), *(m.get("rulebook") for m in c["messages"])]:
        if isinstance(obj, dict):
            rb_ids.update(_values(obj.get("rulebook_id")))
    for key, ids in (("rulebooks", rb_ids), ("lorebooks", lb_ids)):
        out[key] = [x for x in store.get(key, []) if x["id"] in ids]
    # Version archives can include earlier private drafts. The current books suffice.
    return copy.deepcopy(out)


def media_refs(data):
    refs = {}
    def visit(obj):
        if isinstance(obj, dict):
            for key, value in obj.items():
                if key in MEDIA_FIELDS and isinstance(value, str):
                    match = MEDIA.fullmatch(value)
                    if match:
                        refs.setdefault(match.group(1), []).append((obj, key))
                elif isinstance(value, (dict, list)):
                    visit(value)
        elif isinstance(obj, list):
            for item in obj:
                visit(item)
    visit(data)
    return refs


def _image_valid(name, raw):
    ext = name.rsplit(".", 1)[-1].lower()
    if ext == "webm":
        return raw.startswith(b"\x1aE\xdf\xa3")
    if ext == "webp":
        return raw.startswith(b"RIFF") and raw[8:12] == b"WEBP"
    if ext == "avif":
        return raw[4:12] in (b"ftypavif", b"ftypavis")
    return raw.startswith({"jpg": b"\xff\xd8\xff", "jpeg": b"\xff\xd8\xff",
                           "png": b"\x89PNG\r\n\x1a\n", "gif": b"GIF8"}[ext])


def export_chat(store, cid, directory):
    data = _subset(store, cid)
    validate_store(data)
    package = {"format": FORMAT, "version": 1, "data": data, "images": {}}
    total = 0
    for name in media_refs(data):
        path = Path(directory, name)
        if path.is_symlink() or not path.is_file():
            continue
        total += path.stat().st_size
        require(total <= MAX_BYTES * 3 // 4, "Görseller bu aktarım için çok büyük. Sınır 32 MB.")
        raw = path.read_bytes()
        if _image_valid(name, raw):
            package["images"][name] = base64.b64encode(raw).decode("ascii")
    encoded = json.dumps(package, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    require(len(encoded) <= MAX_BYTES, "Sohbet dosyası 32 MB sınırını aşıyor.")
    return encoded


def _fingerprint(data, cid):
    # Only content attached to the conversation determines whether the chat diverged.
    row = copy.deepcopy(data["conversations"][cid])
    for msg in row["messages"]:
        msg.pop("is_last_id", None)
        if not msg.get("prev_id"):
            msg.pop("prev_id", None)
    payload = {"chat": row}
    for key in ALL_CONTEXT:
        value = data.get(key, {}).get(cid)
        if key == "conversation_memories" and value:
            value = [{k: v for k, v in mem.items() if k not in ("id", "conversation_id")}
                     for mem in value]
        payload[key] = value or None
    for key in LINKS:
        payload[key] = data.get(key, {}).get("conversation:" + cid)
    return hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()


def _prepare_media(data, images, directory):
    refs = media_refs(data)
    require(isinstance(images, dict) and set(images) <= refs.keys(), "İlişkisiz görsel bulundu.")
    files = {}
    for name, encoded in images.items():
        require(isinstance(encoded, str))
        try:
            raw = base64.b64decode(encoded, validate=True)
        except ValueError:
            raise Invalid("Görsel verisi okunamadı.") from None
        require(_image_valid(name, raw), "Görsel biçimi hatalı.")
        target = Path(directory, name)
        require(not target.is_symlink())
        if target.exists():
            if target.read_bytes() == raw:
                continue
            # A local image with the same name must survive the import.
            renamed = hashlib.sha256(raw).hexdigest()[:32] + target.suffix
            for obj, field in refs[name]:
                obj[field] = obj[field].replace("/" + name, "/" + renamed)
            target = Path(directory, renamed)
            require(not target.is_symlink())
            if target.exists():
                require(target.read_bytes() == raw, "Çakışan görsel dosyası var.")
                continue
        require(target not in files or files[target] == raw)
        files[target] = raw
    missing = sum(not Path(directory, name).is_file() for name in refs.keys() - images.keys())
    return files, missing


def _fork(data, old, new):
    c = data["conversations"].pop(old)
    data["conversations"][new] = c
    c["conversation_id"] = new
    c["label"] = str(c.get("label") or "Sohbet") + " (aktarılan)"
    mapping = {m["id"]: "msg-" + str(uuid.uuid4()) for m in c["messages"]}
    for m in c["messages"]:
        m["conversation_id"] = new
        m["id"] = mapping[m["id"]]
        if m.get("prev_id") in mapping:
            m["prev_id"] = mapping[m["prev_id"]]
    if "studio" in c:
        from studio import remap_scene
        remap_scene(c["studio"], new, mapping)
    for key in ALL_CONTEXT:
        if key in data and old in data[key]:
            data[key][new] = data[key].pop(old)
    meta = data.get("conversation_memory_meta", {}).get(new, {})
    if meta.get("last_summarized_msg_id") in mapping:
        meta["last_summarized_msg_id"] = mapping[meta["last_summarized_msg_id"]]
    for mem in data.get("conversation_memories", {}).get(new, []):
        if isinstance(mem, dict) and mem.get("source_msg_id") in mapping:
            mem["source_msg_id"] = mapping[mem["source_msg_id"]]
    psych = data.get("conversation_psych", {}).get(new)
    if isinstance(psych, dict) and isinstance(psych.get("snapshots"), dict):
        psych["snapshots"] = {mapping.get(k, k): v for k, v in psych["snapshots"].items()}
    for tx in data.get("conversation_rb_history", {}).get(new, []):
        if isinstance(tx, dict) and tx.get("msg_id") in mapping:
            tx["msg_id"] = mapping[tx["msg_id"]]
    for link in LINKS:
        if link in data and "conversation:" + old in data[link]:
            data[link]["conversation:" + new] = data[link].pop("conversation:" + old)


def plan_import(store, package, directory):
    require(isinstance(package, dict) and package.get("format") == FORMAT and package.get("version") == 1,
            "Tek sohbet için Meirchat sohbet dosyası seçin.")
    source = package.get("data")
    validate_store(source)
    require(len(source["conversations"]) == 1, "Dosya tek bir sohbet içermeli.")
    c = next(iter(source["conversations"].values()))
    cid = c["conversation_id"]
    data = _subset(source, cid)
    info = _describe(data, c)
    files, missing = _prepare_media(data, package.get("images", {}), directory)
    fingerprint = _fingerprint(data, cid)
    existing = _conversations(store)
    mode = "new"
    if cid in existing:
        if fingerprint == _fingerprint(_subset(store, cid), cid):
            mode = "duplicate"
        else:
            mode = "copy"
    # A deterministic ID prevents another copy if the same file is selected again.
    fork_id = "conv-" + str(uuid.uuid5(uuid.NAMESPACE_URL, "meirchat:" + fingerprint))
    if fork_id in existing:
        mode = "duplicate"
    info.update(mode=mode, images=len(package.get("images", {})), missing=missing,
                rulebooks=len(data["rulebooks"]), lorebooks=len(data["lorebooks"]), reused=0)
    if mode == "duplicate":
        return info, {}, {}
    if mode == "copy":
        _fork(data, cid, fork_id)
        cid = fork_id
    require(cid not in store["conversations"] and all(cid not in store.get(k, {}) for k in ALL_CONTEXT),
            "Bu kimliğe bağlı başka kayıtlar var. İçe aktarma durduruldu.")
    info["id"] = cid
    memory_ids = {old.get("id") for rows in store.get("conversation_memories", {}).values() for old in rows}
    for m in data.get("conversation_memories", {}).get(cid, []):
        m["conversation_id"] = cid
        if mode == "copy" or not valid_id(m.get("id")) or m["id"] in memory_ids:
            m["id"] = "mem-" + str(uuid.uuid4())
        memory_ids.add(m["id"])
    scene = data["conversations"][cid].get("studio")
    if scene:
        # Scene facts live in multiple checkpoints. Share their IDs with the classic view.
        scene_facts = scene["live"]["facts"]
        if mode == "copy":
            data.setdefault("conversation_memories", {})[cid] = copy.deepcopy(scene_facts)
        else:
            rows = data.get("conversation_memories", {}).get(cid, [])
            if len(rows) == len(scene_facts):
                mid = {x["id"]: r["id"] for x, r in zip(scene_facts, rows) if x.get("content") == r.get("content")}
                for w in [scene["live"]] + [point["live"] for point in scene["points"].values()]:
                    for fact in w["facts"]:
                        if fact.get("id") in mid:
                            fact["id"] = mid[fact["id"]]
                            fact["conversation_id"] = cid
    # Reuse local records and their attachments. Never replace a local default persona.
    new_owners = {"conversation:" + cid}
    for key in COLLECTIONS:
        local = _index(store, key)
        info["reused"] += sum(x["id"] in local and x != local[x["id"]] for x in data[key])
        data[key] = [x for x in data[key] if x["id"] not in local]
    for p in data["personas"]:
        p["is_default"] = False
        new_owners.add("persona:" + p["id"])
    for char in data["custom_characters"]:
        new_owners.add("character:" + char["id"])
    for link in LINKS:
        if link in data:
            data[link] = {k: v for k, v in data[link].items()
                          if k in new_owners and k not in store.get(link, {})}
    if c["character_id"] not in store.get("latest_conv_by_char", {}):
        previous = [x for x in existing.values() if x.get("character_id") == c["character_id"]
                    and (len(x["messages"]) > 1 or x.get("started_new")
                         or any(m.get("role") == "user" for m in x["messages"]))]
        current = max(previous, key=lambda x: x.get("updatedAt") or x.get("createdAt") or 0, default=None)
        data["latest_conv_by_char"] = {c["character_id"]: current["conversation_id"] if current else cid}
    refs = media_refs(data)
    files = {path: raw for path, raw in files.items() if path.name in refs}
    return info, data, files


def _add(store, additions):
    for key, values in additions.items():
        if isinstance(values, list):
            store.setdefault(key, []).extend(values)
        else:
            store.setdefault(key, {}).update(values)


def commit(live, snapshot, additions, files, write_snapshot):
    """Called under STORE_LOCK. Never overwrite an existing file, even on a race."""
    _add(snapshot, additions)
    created = []
    try:
        for target, raw in files.items():
            with target.open("xb") as out:
                created.append(target)
                out.write(raw)
        write_snapshot(snapshot)
    except Exception:
        for target in created:
            target.unlink(missing_ok=True)
        raise
    # Retain references held by the active chat and provider bridges.
    _add(live, additions)
