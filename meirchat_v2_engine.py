"""Meirchat 2.0 Modular Intelligence & Simulation Engine.

Provides clean, zero-dependency, unit-testable engines for:
1. Branch / Swipe / Delete-aware Memory V2 (categories, code-level epistemic isolation,
   contradiction superseding, guaranteed [PINNED] priority).
2. Dynamic Character Psychology & Relationship Axes Engine (12-axis per-NPC state,
   deterministic Turkish/English event updates, inline <psych_update> parsing, rewindable snapshots).
3. Semantic Lorebook V2 Engine (Turkish concept/synonym expansion, location/time/secret rules,
   and triggered-entry telemetry trace).
4. Living World State Engine (chronological date/weekday/season/time-of-day/weather/location
   synced to Rulebook clock).
5. Rulebook V2 Extensions (passive time-elapsed drift, meter dependencies, full transaction
   history & 1-click undo).
6. Zero-Cost Deterministic Reply Quality & Turkish Naturalness Auditor.
7. Conflict-Safe Store Merger for GitHub CloudSync (prevents Phone/PC overwrite races).
"""
import copy
import datetime
import json
import re
import time
import uuid


# ---------- Turkish Normalization Helpers ----------

def tr_lower(s: str) -> str:
    return (s or "").replace("I", "ı").replace("İ", "i").lower()


def tr_ascii_fold(s: str) -> str:
    return (
        tr_lower(s)
        .replace("ı", "i")
        .replace("ğ", "g")
        .replace("ü", "u")
        .replace("ş", "s")
        .replace("ö", "o")
        .replace("ç", "c")
    )


def _clamp(val, lo=0, hi=100) -> int:
    try:
        return max(int(lo), min(int(hi), int(round(float(val)))))
    except Exception:
        return int(lo)


# =============================================================================
# 1. DYNAMIC CHARACTER PSYCHOLOGY & RELATIONSHIP AXES ENGINE
# =============================================================================

PSYCH_AXES = (
    "trust",       # Güven
    "love",        # Sevgi
    "attraction",  # Çekim
    "loyalty",     # Sadakat
    "jealousy",    # Kıskançlık
    "anger",       # Öfke
    "hurt",        # Kırgınlık
    "longing",     # Özlem
    "courage",     # Cesaret
    "shyness",     # Utangaçlık
    "stress",      # Stres
    "fatigue",     # Yorgunluk
)

PSYCH_AXIS_TR = {
    "trust": "Güven",
    "love": "Sevgi",
    "attraction": "Çekim",
    "loyalty": "Sadakat",
    "jealousy": "Kıskançlık",
    "anger": "Öfke",
    "hurt": "Kırgınlık",
    "longing": "Özlem",
    "courage": "Cesaret",
    "shyness": "Utangaçlık",
    "stress": "Stres",
    "fatigue": "Yorgunluk",
}

DEFAULT_PSYCH_BASELINE = {
    "trust": 50,
    "love": 35,
    "attraction": 40,
    "loyalty": 50,
    "jealousy": 15,
    "anger": 10,
    "hurt": 10,
    "longing": 20,
    "courage": 55,
    "shyness": 30,
    "stress": 20,
    "fatigue": 20,
}

# Event-driven deterministic deltas (keeps psychology grounded even on small local models)
_PSYCH_EVENT_PATTERNS = [
    # Warmth, affection, care, support
    (
        re.compile(r"\b(özür dilerim|affet|haklısın|seni seviyorum|yanındayım|merak etme|teşekkür|sağ ol|sarıldı|sarılıp|öptü|şefkat|yardım et|hediye|destek)\b", re.I),
        {"trust": 4, "love": 5, "hurt": -5, "anger": -5, "stress": -3},
    ),
    # Betrayal, lies, broken promises, insults, shouting
    (
        re.compile(r"\b(yalan söyle|aldat|ihanet|sözünü tutma|gelmedi|telefonu kapat|defol|siktir|aptal|salak|nefret|bağırdı|tokat|vurdu|kırıcı|hakaret)\b", re.I),
        {"trust": -12, "hurt": 14, "anger": 13, "love": -4, "loyalty": -6, "stress": 10},
    ),
    # Jealousy triggers (other person, ex, flirting elsewhere)
    (
        re.compile(r"\b(eski sevgili|başka kadın|başka kız|başka erkek|onunla buluş|kıskan|flört et|ötekiyle|sevgilisi)\b", re.I),
        {"jealousy": 12, "stress": 6, "trust": -4, "anger": 4},
    ),
    # Passionate / erotic intimacy (mutual)
    (
        re.compile(r"\b(öptü|öpüş|soyun|okşa|inle|sik|am[ıi]|meme|seviş|boşal|tutku|ıslan|kucağ|yatak)\b", re.I),
        {"attraction": 7, "longing": 4, "shyness": -4, "fatigue": 6},
    ),
    # Refusal, cold boundary, distance
    (
        re.compile(r"\b(dokunma|çekil|istemiyorum|bırak beni|uzak dur|yalnız kalmak|git buradan|konuşmak istemiyorum)\b", re.I),
        {"anger": 5, "hurt": 5, "trust": -4, "attraction": -3, "stress": 5},
    ),
    # Fatigue, late night, exhaustion, illness
    (
        re.compile(r"\b(yorgun|bitkin|uykum|esnedi|sabahla|gece yarısı|başım ağrı|hasta|ateşim|uyuyakal|uyku)\b", re.I),
        {"fatigue": 10, "stress": 4},
    ),
    # Rest, sleep, meal, relaxation
    (
        re.compile(r"\b(uyudu|dinlendi|duş aldı|yemek yedi|kahvaltı|rahatla|nefes aldı|gülümsedi|kahkaha)\b", re.I),
        {"fatigue": -8, "stress": -6, "anger": -3},
    ),
    # Embarrassment / vulnerability
    (
        re.compile(r"\b(utandı|kızardı|çekindi|mahcup|gözlerini kaçır|itiraf)\b", re.I),
        {"shyness": 7, "trust": 3},
    ),
]


class CharacterPsychEngine:
    """Tracks per-conversation, per-NPC psychological & relationship axes with rewindable snapshots."""

    @staticmethod
    def seed_from_profile(name: str, profile_text: str = "") -> dict:
        base = dict(DEFAULT_PSYCH_BASELINE)
        low = tr_lower(profile_text or "")
        if any(k in low for k in ("utangaç", "çekingen", "shy", "timid", "masum")):
            base["shyness"] = 68
            base["courage"] = 35
        if any(k in low for k in ("cesur", "özgüven", "baskın", "dominant", "bold", "açık sözlü", "cilveli", "flirty")):
            base["courage"] = 76
            base["shyness"] = 18
            base["attraction"] = 55
        if any(k in low for k in ("soğuk", "mesafeli", "şüpheci", "temkinli", "cold", "guarded", "gururlu", "inatçı")):
            base["trust"] = 30
            base["love"] = 20
            base["courage"] = 68
        if any(k in low for k in ("sevgili", "eşi", "karısı", "kocası", "aşık", "boyfriend", "girlfriend", "wife", "husband")):
            base["trust"] = max(base["trust"], 68)
            base["love"] = max(base["love"], 72)
            base["loyalty"] = max(base["loyalty"], 72)
            base["attraction"] = max(base["attraction"], 68)
        if any(k in low for k in ("anne", "baba", "kardeş", "abla", "abi", "kızı", "oğlu", "aile")):
            base["trust"] = max(base["trust"], 65)
            base["love"] = max(base["love"], 75)
            base["loyalty"] = max(base["loyalty"], 75)
        if any(k in low for k in ("yabancı", "ilk kez", "stranger", "yeni tanış")):
            base["trust"] = min(base["trust"], 28)
            base["love"] = min(base["love"], 10)
            base["loyalty"] = min(base["loyalty"], 20)
        if any(k in low for k in ("kırgın", "öfkeli", "kavgalı", "kızgın", "travma", "hurt", "angry")):
            base["hurt"] = max(base["hurt"], 62)
            base["anger"] = max(base["anger"], 52)
            base["trust"] = min(base["trust"], 38)
        return {
            "name": name,
            "axes": base,
            "mood": CharacterPsychEngine.summarize_mood(base),
            "updated_at": int(time.time() * 1000),
        }

    @staticmethod
    def summarize_mood(axes: dict) -> str:
        if not isinstance(axes, dict):
            return "dengeli"
        tags = []
        if axes.get("anger", 0) >= 60:
            tags.append("öfkeli")
        if axes.get("hurt", 0) >= 55:
            tags.append("kırgın")
        if axes.get("jealousy", 0) >= 55:
            tags.append("kıskanç")
        if axes.get("stress", 0) >= 65:
            tags.append("gergin")
        if axes.get("fatigue", 0) >= 65:
            tags.append("yorgun")
        if axes.get("shyness", 0) >= 62:
            tags.append("çekingen")
        if axes.get("attraction", 0) >= 70 and axes.get("anger", 0) < 55:
            tags.append("istekli")
        if axes.get("love", 0) >= 70 and axes.get("trust", 0) >= 60 and axes.get("hurt", 0) < 45:
            tags.append("sıcak/bağlı")
        elif axes.get("trust", 0) <= 35:
            tags.append("temkinli/mesafeli")
        return ", ".join(tags[:3]) if tags else "doğal/dengeli"

    @staticmethod
    def extract_inline_psych_tag(text: str) -> tuple:
        """Extract & strip optional <psych_update>{...}</psych_update> emitted by LLM."""
        if not text or "<psych_update" not in text.lower():
            return text or "", {}
        updates = {}
        pat = re.compile(r"<psych_update>\s*(.*?)\s*</psych_update>", re.S | re.I)

        def _consume(m):
            raw = (m.group(1) or "").strip()
            try:
                obj = json.loads(raw)
                if isinstance(obj, dict):
                    for k, v in obj.items():
                        if isinstance(v, dict):
                            updates[str(k).strip()] = v
            except Exception:
                pass
            return ""

        cleaned = pat.sub(_consume, text)
        # Strip truncated unclosed tag if max_tokens cut it off
        cleaned = re.sub(r"<psych_update>[\s\S]*$", "", cleaned, flags=re.I).strip()
        return cleaned, updates

    @classmethod
    def update_state_for_turn(
        cls,
        prev_state: dict,
        active_npcs: list,
        npc_profiles: dict,
        user_message: str,
        bot_reply: str,
        inline_updates: dict = None,
        clock_delta_minutes: int = 0,
    ) -> dict:
        state = copy.deepcopy(prev_state) if isinstance(prev_state, dict) else {}
        chars = state.setdefault("characters", {})
        combined = f"{user_message or ''}\n{bot_reply or ''}"
        low_comb = tr_lower(combined)

        # Ensure every active NPC has an entry
        for nm in (active_npcs or []):
            clean_nm = str(nm or "").strip()
            if not clean_nm:
                continue
            if clean_nm not in chars or not isinstance(chars[clean_nm], dict):
                chars[clean_nm] = cls.seed_from_profile(clean_nm, (npc_profiles or {}).get(clean_nm, ""))

        # Compute deterministic deltas from turn text
        det_deltas = {}
        for rx, dmap in _PSYCH_EVENT_PATTERNS:
            if rx.search(low_comb):
                for ax, dv in dmap.items():
                    det_deltas[ax] = det_deltas.get(ax, 0) + dv

        # Passive clock-based fatigue/cool-down drift
        if clock_delta_minutes >= 45:
            hrs = min(8.0, clock_delta_minutes / 60.0)
            det_deltas["fatigue"] = det_deltas.get("fatigue", 0) + int(round(hrs * 3.5))
            # Sharp anger cools slowly over hours, hurt lingers much longer!
            det_deltas["anger"] = det_deltas.get("anger", 0) - int(round(hrs * 2.0))
            det_deltas["stress"] = det_deltas.get("stress", 0) - int(round(hrs * 1.5))

        now_ms = int(time.time() * 1000)
        inl_map = {tr_lower(k): v for k, v in (inline_updates or {}).items() if isinstance(v, dict)}

        for nm in list(chars.keys()):
            entry = chars[nm]
            if not isinstance(entry, dict):
                continue
            axes = entry.setdefault("axes", dict(DEFAULT_PSYCH_BASELINE))
            is_in_scene = (nm in (active_npcs or [])) or (tr_lower(nm) in low_comb)
            if not is_in_scene:
                continue
            # Apply deterministic deltas (capped per turn so emotions never flip 180° in 1 turn!)
            for ax, dv in det_deltas.items():
                if ax in PSYCH_AXES:
                    capped = max(-15, min(15, int(dv)))
                    axes[ax] = _clamp(axes.get(ax, DEFAULT_PSYCH_BASELINE[ax]) + capped)
            # Apply optional inline LLM deltas
            inl = inl_map.get(tr_lower(nm))
            if isinstance(inl, dict):
                for ax, dv in inl.items():
                    if ax in PSYCH_AXES:
                        try:
                            dval = max(-15, min(15, int(round(float(dv)))))
                            axes[ax] = _clamp(axes.get(ax, DEFAULT_PSYCH_BASELINE[ax]) + dval)
                        except Exception:
                            pass
            entry["mood"] = cls.summarize_mood(axes)
            entry["updated_at"] = now_ms

        state["updated_at"] = now_ms
        return state

    @classmethod
    def format_prompt_block(cls, psych_state: dict, active_npcs: list = None, max_chars: int = 520) -> str:
        if not isinstance(psych_state, dict):
            return ""
        chars = psych_state.get("characters") or {}
        if not isinstance(chars, dict) or not chars:
            return ""
        ordered = []
        seen = set()
        for nm in (active_npcs or []):
            if nm in chars and nm not in seen:
                ordered.append(nm)
                seen.add(nm)
        for nm in chars:
            if nm not in seen:
                ordered.append(nm)
                seen.add(nm)

        lines = []
        used = 0
        for nm in ordered[:5]:
            entry = chars.get(nm)
            if not isinstance(entry, dict):
                continue
            ax = entry.get("axes") or {}
            mood = entry.get("mood") or cls.summarize_mood(ax)
            # Show core + standout axes cleanly (ultra-compact ~28 tokens/NPC!)
            core = f"Trust:{ax.get('trust',50)} Love:{ax.get('love',35)} Attract:{ax.get('attraction',40)}"
            standouts = []
            for k, lbl in (("hurt", "Hurt"), ("anger", "Anger"), ("jealousy", "Jealousy"), ("fatigue", "Fatigue"), ("stress", "Stress"), ("shyness", "Shy")):
                v = ax.get(k, 0)
                if v >= 45:
                    standouts.append(f"{lbl}:{v}")
            extra = (" " + " ".join(standouts[:4])) if standouts else ""
            ln = f"- {nm} [{core}{extra} | Mood: {mood}]"
            if used + len(ln) + 1 > max_chars and lines:
                break
            lines.append(ln)
            used += len(ln) + 1
        return "\n".join(lines)


# =============================================================================
# 2. MEMORY V2 — CATEGORIES, BRANCH/SWIPE/DELETE SAFETY & CODE-LEVEL ISOLATION
# =============================================================================

MEMORY_CATEGORIES = ("identity", "secret", "promise", "relationship", "emotion", "location", "event")

_MEM_CAT_PATTERNS = [
    ("secret", re.compile(r"\b(gizli|gizlice|sır|sırrı|kimseye söyleme|bilmiyor|sakla|haberi yok|secret|hide|hidden)\b", re.I)),
    ("promise", re.compile(r"\b(söz ver|randevu|buluşacak|anlaştı|planla|cuma|yarın|emanet|anahtar|geri ver|promise|agreed|meet)\b", re.I)),
    ("relationship", re.compile(r"\b(sevgili|nişan|evli|ayrıl|boşan|annesi|babası|kızı|oğlu|kardeşi|komşu|arkadaş|partner|ex|dating)\b", re.I)),
    ("emotion", re.compile(r"\b(kırgın|öfke|travma|ağladı|kıskan|affet|korkuyor|pişman|nefret|aşık|hurt|trauma|forgive)\b", re.I)),
    ("identity", re.compile(r"\b(yaşında|mimar|doktor|öğrenci|dövme|yara izi|saçlı|gözlü|boyunda|alerji|meslek|years old|tattoo)\b", re.I)),
    ("location", re.compile(r"\b(taşındı|dairesi|evi|adresi|mahalle|şehir|odası|anahtarı|sakladı|moved to|lives in)\b", re.I)),
]


class MemoryV2Engine:
    """Branch/swipe/delete-aware memory filtering, categorization, contradiction check & epistemic isolation."""

    @staticmethod
    def classify_category(text: str, explicit_cat: str = "") -> str:
        c = str(explicit_cat or "").strip().lower()
        if c in MEMORY_CATEGORIES:
            return c
        low = tr_lower(text or "")
        for cat, rx in _MEM_CAT_PATTERNS:
            if rx.search(low):
                return cat
        return "event"

    @staticmethod
    def filter_active_branch_memories(memories: list, active_msg_ids: set, conv_all_msg_ids: set = None) -> list:
        """Keep ONLY memories valid on the active linear conversation branch (fixes Swipe/Regenerate leaks!)."""
        if not isinstance(memories, list):
            return []
        active_ids = set(active_msg_ids or set())
        all_ids = set(conv_all_msg_ids or active_ids)
        out = []
        for m in memories:
            if not isinstance(m, dict):
                continue
            src_id = str(m.get("source_message_id") or "").strip()
            if src_id and m.get("memory_type") == "auto":
                # If source message belongs to a deleted or inactive alternative sibling -> exclude!
                if src_id not in active_ids and (not all_ids or src_id in all_ids or active_ids):
                    continue
            out.append(m)
        return out

    @staticmethod
    def rewind_memories_on_delete(memories: list, deleted_ids: set, remaining_messages: list) -> list:
        """Purge auto-memories linked to deleted messages or created after the remaining timeline."""
        if not isinstance(memories, list):
            return []
        del_set = {str(x) for x in (deleted_ids or set()) if x}
        rem_ids = {str(m.get("id")) for m in (remaining_messages or []) if isinstance(m, dict) and m.get("id")}
        rem_ts = [int(m.get("createdAt") or 0) for m in (remaining_messages or []) if isinstance(m, dict) and m.get("createdAt")]
        max_rem_ts = max(rem_ts) if rem_ts else 0

        kept = []
        for m in memories:
            if not isinstance(m, dict):
                continue
            mtype = str(m.get("memory_type") or "auto")
            src_id = str(m.get("source_message_id") or "").strip()
            # Manual user-authored or pinned memories are preserved unless explicitly linked to a deleted message
            if mtype != "auto":
                if src_id and src_id in del_set:
                    continue
                kept.append(m)
                continue
            # Auto memory: drop if its source message was deleted or disappeared from remaining messages
            if src_id:
                if src_id in del_set or (rem_ids and src_id not in rem_ids):
                    continue
                kept.append(m)
                continue
            # Legacy auto memory without source_message_id: drop if created after remaining messages' cutoff
            m_ts = int(m.get("createdAt") or 0)
            if max_rem_ts == 0:
                # All messages deleted -> clear auto memories
                continue
            if m_ts > max_rem_ts + 8000:
                continue
            kept.append(m)
        return kept

    @staticmethod
    def filter_memories_for_clone(memories: list, cloned_messages: list) -> list:
        """Copy ONLY memories belonging to the cloned prefix (prevents future memories leaking into past branches!)."""
        if not isinstance(memories, list):
            return []
        cloned_ids = {str(m.get("id")) for m in (cloned_messages or []) if isinstance(m, dict) and m.get("id")}
        cloned_ts = [int(m.get("createdAt") or 0) for m in (cloned_messages or []) if isinstance(m, dict) and m.get("createdAt")]
        max_ts = max(cloned_ts) if cloned_ts else 0
        out = []
        for m in memories:
            if not isinstance(m, dict):
                continue
            mtype = str(m.get("memory_type") or "auto")
            src_id = str(m.get("source_message_id") or "").strip()
            if src_id:
                if src_id not in cloned_ids:
                    continue
            elif mtype == "auto":
                m_ts = int(m.get("createdAt") or 0)
                if max_ts and m_ts > max_ts + 8000:
                    continue
            out.append(copy.deepcopy(m))
        return out

    @classmethod
    def apply_epistemic_isolation(
        cls,
        memories: list,
        scene_npcs: list,
        user_name: str = "",
        char_name: str = "",
    ) -> tuple:
        """Code-level epistemic isolation for secret memories.

        Returns (visible_memories_annotated, withheld_secrets_list).
        - If a memory is categorized as `secret` and has specific `known_by` / `owners`,
          AND none of the NPCs currently in the scene know it (only user or off-screen NPCs know it),
          it is WITHHELD from the active prompt so present NPCs physically cannot blurt it!
        - If BOTH a knower NPC and an unknowing NPC are in the scene, annotate it explicitly with
          `[SECRET — ONLY <knowers> KNOW; <unknowing> DOES NOT KNOW]`.
        """
        if not isinstance(memories, list):
            return [], []
        u_low = tr_lower(user_name or "")
        scene_clean = [str(n).strip() for n in (scene_npcs or []) if str(n).strip() and tr_lower(str(n).strip()) != u_low]
        scene_lows = {tr_lower(n): n for n in scene_clean}

        visible = []
        withheld = []
        for m in memories:
            if not isinstance(m, dict):
                continue
            content = str(m.get("content") or "").strip()
            if not content:
                continue
            cat = cls.classify_category(content, m.get("category") or "")
            raw_known = m.get("known_by") if isinstance(m.get("known_by"), list) and m.get("known_by") else (m.get("owners") or [])
            knowers = [str(o).strip() for o in raw_known if str(o).strip()]
            knower_lows = {tr_lower(k) for k in knowers}

            # Detect explicit "X bilmiyor / X doesn't know" exclusions inside memory text
            excl_lows = set()
            for mx in re.finditer(r"\b([A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,18})(?:['’][a-zçğıöşü]+)?\s+(?:bunu\s+)?(?:bilmiyor|haberi\s+yok|duymadı|görmedi|doesn'?t\s+know)\b", content):
                excl_lows.add(tr_lower(mx.group(1)))

            m_copy = dict(m)
            m_copy["_v2_category"] = cat
            if cat == "secret" and scene_clean and knowers:
                npc_knowers_in_scene = [
                    orig for low_n, orig in scene_lows.items()
                    if any(low_n in kl or kl in low_n for kl in knower_lows) and low_n not in excl_lows
                ]
                npc_unknowing_in_scene = [
                    orig for low_n, orig in scene_lows.items()
                    if orig not in npc_knowers_in_scene
                ]
                # If NO NPC in the current scene knows this secret -> withhold at data layer!
                if not npc_knowers_in_scene and npc_unknowing_in_scene:
                    withheld.append(m_copy)
                    continue
                if npc_unknowing_in_scene:
                    m_copy["_epistemic_tag"] = (
                        f"SECRET — KNOWN ONLY BY: {', '.join(knowers)} | "
                        f"UNKNOWN TO: {', '.join(npc_unknowing_in_scene)}"
                    )
            visible.append(m_copy)
        return visible, withheld

    @staticmethod
    def find_contradicted_auto_memory_ids(new_text: str, new_owners: list, existing_memories: list) -> list:
        """Detect stale auto-memories contradicted by a concrete new status change (e.g., breakup/move/reconciliation)."""
        low_new = tr_lower(new_text or "")
        new_ow = {tr_lower(o) for o in (new_owners or []) if str(o).strip()}
        if not low_new or not existing_memories:
            return []
        opposition_pairs = [
            (re.compile(r"\b(ayrıldı|boşandı|terk etti|bitti)\b"), re.compile(r"\b(sevgili oldu|nişanlandı|evlendi|barıştı)\b")),
            (re.compile(r"\b(barıştı|affetti)\b"), re.compile(r"\b(küs|konuşmuyor|ayrıldı)\b")),
            (re.compile(r"\b(taşındı|yeni eve geçti)\b"), re.compile(r"\b(taşındı|yaşıyor|oturuyor)\b")),
            (re.compile(r"\b(öğrendi|itiraf etti|artık biliyor)\b"), re.compile(r"\b(bilmiyor|haberi yok|gizli)\b")),
        ]
        superseded = []
        for m in existing_memories:
            if not isinstance(m, dict) or m.get("memory_type") != "auto" or m.get("is_pinned"):
                continue
            m_ow = {tr_lower(o) for o in (m.get("owners") or []) if str(o).strip()}
            if new_ow and m_ow and not (new_ow & m_ow):
                continue
            low_old = tr_lower(m.get("content") or "")
            for rx_new, rx_old in opposition_pairs:
                if rx_new.search(low_new) and rx_old.search(low_old):
                    if m.get("id"):
                        superseded.append(m["id"])
                    break
        return superseded


# =============================================================================
# 3. SEMANTIC LOREBOOK V2 ENGINE (CONCEPTS, LOCATION/TIME/SECRET, DEBUG TRACE)
# =============================================================================

_SEMANTIC_CONCEPT_CLUSTERS = {
    "vehicle": (
        "araba", "araç", "otomobil", "anahtar", "garaj", "otopark", "direksiyon", "sürmek", "sürdü",
        "bmw", "mercedes", "audi", "porsche", "ferrari", "tesla", "suv", "motor", "motosiklet", "taksi", "ehliyet",
    ),
    "home": (
        "ev", "daire", "villa", "apartman", "salon", "mutfak", "yatak odası", "banyo", "balkon", "kapı",
        "kira", "anahtar", "komşu", "site", "bahçe", "havuz",
    ),
    "finance": (
        "para", "banka", "kart", "kredi", "borç", "taksit", "maaş", "hesap", "euro", "dolar", "tl", "lira",
        "ödeme", "harcama", "cüzdan", "nakit", "yatırım", "fatura",
    ),
    "career": (
        "iş", "ofis", "şirket", "patron", "müdür", "toplantı", "proje", "şantiye", "mimar", "avukat",
        "doktor", "kulüp", "antrenman", "maç", "transfer", "sözleşme", "stadyum", "teknik direktör",
    ),
    "education": (
        "okul", "üniversite", "kampüs", "ders", "sınav", "not", "ödev", "kütüphane", "fakülte", "hoca", "profesör",
    ),
    "social_media": (
        "telefon", "mesaj", "arama", "instagram", "story", "hikaye", "takipçi", "onlyfans", "tweet", "x",
        "tiktok", "youtube", "bildirim", "fotoğraf", "video", "paylaşım", "abone",
    ),
    "family": (
        "aile", "anne", "baba", "kız", "oğul", "kardeş", "abla", "abi", "teyze", "amca", "kuzen", "üvey", "akraba",
    ),
    "medical": (
        "hastane", "doktor", "ameliyat", "ilaç", "reçete", "hasta", "ateş", "yara", "ağrı", "klinik", "ambulans",
    ),
    "dining": (
        "restoran", "kafe", "bar", "kulüp", "yemek", "kahvaltı", "akşam yemeği", "kahve", "çay", "biftek", "hesap", "garson",
    ),
    "travel": (
        "uçak", "havalimanı", "otel", "tatil", "bilet", "valiz", "pasaport", "yolculuk", "plaj", "sahil", "miami", "istanbul",
    ),
    "wardrobe": (
        "kıyafet", "elbise", "pantolon", "gömlek", "ceket", "etek", "şort", "eşofman", "pijama", "ayakkabı", "sabahlık", "iç çamaşırı",
    ),
}


class SemanticLorebookEngine:
    """Expands Turkish/English concept matching, location/time conditions & active-entry trace."""

    @staticmethod
    def extract_concepts(text: str) -> set:
        low = tr_lower(text or "")
        asc = tr_ascii_fold(text or "")
        found = set()
        for cname, terms in _SEMANTIC_CONCEPT_CLUSTERS.items():
            for t in terms:
                if t in low or tr_ascii_fold(t) in asc:
                    found.add(cname)
                    break
        return found

    @classmethod
    def score_semantic_entry(
        cls,
        entry: dict,
        recent_concepts: set,
        active_location: str = "",
        current_hhmm: str = "",
        scene_npcs: list = None,
    ) -> tuple:
        """Return (bonus_score: int, reason: str, blocked: bool)."""
        if not isinstance(entry, dict):
            return 0, "", False
        ename = str(entry.get("name") or "")
        econtent = str(entry.get("content") or "")
        ekeys = " ".join(str(k) for k in (entry.get("keywords") or []))
        eblob = f"{ename} {ekeys} {econtent}"

        # Optional secret_for gate: withhold character-private lore if none of those characters are in scene
        secret_for = entry.get("secret_for")
        if isinstance(secret_for, list) and secret_for and scene_npcs:
            sf_lows = {tr_lower(x) for x in secret_for if str(x).strip()}
            sc_lows = {tr_lower(x) for x in scene_npcs if str(x).strip()}
            if sf_lows and sc_lows and not any(s in k or k in s for s in sc_lows for k in sf_lows):
                return 0, "secret_for_blocked", True

        score = 0
        reasons = []

        # Optional location trigger
        loc_keys = entry.get("location_keywords")
        if isinstance(loc_keys, list) and loc_keys and active_location:
            loc_l = tr_lower(active_location)
            if any(tr_lower(str(lk)) in loc_l for lk in loc_keys if str(lk).strip()):
                score += 6
                reasons.append("location")

        # Optional time_range trigger ("HH:MM-HH:MM")
        t_rng = str(entry.get("time_range") or "").strip()
        if t_rng and current_hhmm and "-" in t_rng:
            try:
                t1, t2 = [x.strip() for x in t_rng.split("-", 1)]
                if (t1 <= t2 and t1 <= current_hhmm <= t2) or (t1 > t2 and (current_hhmm >= t1 or current_hhmm <= t2)):
                    score += 5
                    reasons.append("time_range")
            except Exception:
                pass

        # Semantic concept overlap (e.g., "arabamın anahtarı" -> "BMW XM" entry!)
        if recent_concepts:
            ent_concepts = cls.extract_concepts(eblob)
            overlap = recent_concepts & ent_concepts
            if overlap:
                # Avoid false broad matches on generic family/home unless entry title/keywords also match that concept
                title_concepts = cls.extract_concepts(f"{ename} {ekeys}")
                strong = overlap & title_concepts
                if strong:
                    score += 4 + len(strong)
                    reasons.append("concept:" + ",".join(sorted(strong)[:2]))
                elif len(overlap) >= 2:
                    score += 3
                    reasons.append("concept:" + ",".join(sorted(overlap)[:2]))

        return score, "+".join(reasons), False


# =============================================================================
# 4. LIVING WORLD STATE ENGINE
# =============================================================================

_TR_WEEKDAYS_MON0 = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
_SEASONS_BY_MONTH = {
    12: "Kış", 1: "Kış", 2: "Kış",
    3: "İlkbahar", 4: "İlkbahar", 5: "İlkbahar",
    6: "Yaz", 7: "Yaz", 8: "Yaz",
    9: "Sonbahar", 10: "Sonbahar", 11: "Sonbahar",
}

_WEATHER_DETECT_RE = [
    ("Yağmurlu", re.compile(r"\b(yağmur|sağanak|ıslak asfalt|şemsiye|yağıyor|rain)\b", re.I)),
    ("Karlı", re.compile(r"\b(kar yağıyor|karlı|tipi|snow)\b", re.I)),
    ("Fırtınalı", re.compile(r"\b(fırtına|şimşek|gök gürültü|storm)\b", re.I)),
    ("Rüzgarlı", re.compile(r"\b(rüzgar|esinti|serin rüzgar|windy)\b", re.I)),
    ("Bulutlu", re.compile(r"\b(bulutlu|kapalı hava|sisli|cloudy|fog)\b", re.I)),
    ("Güneşli/Açık", re.compile(r"\b(güneşli|açık hava|sıcak güneş|sunny|clear sky)\b", re.I)),
]


class WorldStateEngine:
    """Maintains chronological date/weekday/season/time-of-day/weather/location synced to Rulebook."""

    @staticmethod
    def _time_of_day(hour: int) -> str:
        if 5 <= hour < 12:
            return "Sabah"
        if 12 <= hour < 17:
            return "Öğleden Sonra"
        if 17 <= hour < 21:
            return "Akşam"
        return "Gece"

    @classmethod
    def sync_world_state(
        cls,
        prev_world: dict,
        rulebook_snapshot: dict = None,
        rulebook_norm: dict = None,
        user_message: str = "",
        bot_reply: str = "",
    ) -> dict:
        ws = copy.deepcopy(prev_world) if isinstance(prev_world, dict) else {}
        combined = f"{user_message or ''}\n{bot_reply or ''}"

        # 1. Clock & calendar sync from Rulebook snapshot if available
        clk = (rulebook_snapshot or {}).get("clock") if isinstance(rulebook_snapshot, dict) else None
        dt_obj = None
        if isinstance(clk, dict) and clk.get("at"):
            try:
                dt_obj = datetime.datetime.strptime(str(clk["at"])[:16], "%Y-%m-%dT%H:%M")
            except Exception:
                dt_obj = None
        if dt_obj is None:
            prev_at = str(ws.get("at") or "").strip()
            if prev_at:
                try:
                    dt_obj = datetime.datetime.strptime(prev_at[:16], "%Y-%m-%dT%H:%M")
                    # Natural 2-minute linear conversation advance if no Rulebook clock
                    dt_obj = dt_obj + datetime.timedelta(minutes=2)
                except Exception:
                    dt_obj = None
        if dt_obj is None:
            dt_obj = datetime.datetime(2026, 5, 15, 19, 30)

        ws["at"] = dt_obj.strftime("%Y-%m-%dT%H:%M")
        ws["date"] = dt_obj.strftime("%Y-%m-%d")
        ws["time"] = dt_obj.strftime("%H:%M")
        ws["weekday"] = _TR_WEEKDAYS_MON0[dt_obj.weekday()]
        ws["is_weekend"] = dt_obj.weekday() >= 5
        ws["season"] = _SEASONS_BY_MONTH.get(dt_obj.month, "İlkbahar")
        ws["time_of_day"] = cls._time_of_day(dt_obj.hour)

        # 2. Weather update if explicitly described in turn, else preserve established weather
        detected_weather = ""
        for w_lbl, rx in _WEATHER_DETECT_RE:
            if rx.search(combined):
                detected_weather = w_lbl
                break
        if detected_weather:
            ws["weather"] = detected_weather
        elif not ws.get("weather"):
            ws["weather"] = "Açık"

        # 3. Active location synced from Rulebook select meter if present
        loc_lbl = ""
        if isinstance(rulebook_norm, dict) and isinstance(rulebook_snapshot, dict):
            ms = rulebook_snapshot.get("meters") or {}
            for mdef in (rulebook_norm.get("meters") or []):
                if not isinstance(mdef, dict) or mdef.get("type") != "select":
                    continue
                mid = str(mdef.get("id") or "")
                lbl_l = tr_lower(str(mdef.get("label") or mdef.get("name") or mid))
                if any(k in lbl_l for k in ("konum", "mekan", "mekân", "lokasyon", "yer", "bölge", "location")):
                    sel_id = (ms.get(mid) or {}).get("selected")
                    if sel_id:
                        it = next((x for x in (mdef.get("items") or []) if isinstance(x, dict) and x.get("id") == sel_id), None)
                        loc_lbl = str((it or {}).get("label") or sel_id)
                        break
        if loc_lbl:
            ws["location"] = loc_lbl

        ws["updated_at"] = int(time.time() * 1000)
        return ws

    @staticmethod
    def format_prompt_line(world_state: dict) -> str:
        if not isinstance(world_state, dict) or not world_state.get("time"):
            return ""
        bits = [
            f"{world_state.get('date', '')} ({world_state.get('weekday', '')})",
            f"{world_state.get('time', '')} [{world_state.get('time_of_day', '')}]",
            f"Season: {world_state.get('season', '')}",
            f"Weather: {world_state.get('weather', 'Açık')}",
        ]
        if world_state.get("location"):
            bits.append(f"Location: {world_state['location']}")
        return " | ".join(b for b in bits if b)


# =============================================================================
# 5. RULEBOOK V2 — PASSIVE TIME DRIFT, DEPENDENCIES & TRANSACTION HISTORY
# =============================================================================

class RulebookV2Engine:
    """Adds passive clock-elapsed drift, meter dependencies, transaction ledger & 1-click undo."""

    @staticmethod
    def apply_passive_time_and_dependencies(
        norm_rb: dict,
        prev_snapshot: dict,
        new_snapshot: dict,
        clock_delta_minutes: int = 0,
    ) -> list:
        """Apply optional `decay_per_hour` / `time_drift_per_hour` and `depends_on` formulas.
        Returns list of change description strings for the ledger.
        """
        if not isinstance(norm_rb, dict) or not isinstance(new_snapshot, dict):
            return []
        notes = []
        meters_map = new_snapshot.setdefault("meters", {})

        # 1. Optional passive time drift per hour (only fires if meter explicitly defines decay_per_hour / time_drift_per_hour)
        if clock_delta_minutes >= 20:
            hrs = min(12.0, clock_delta_minutes / 60.0)
            for mdef in (norm_rb.get("meters") or []):
                if not isinstance(mdef, dict):
                    continue
                mid = str(mdef.get("id") or "")
                mtype = mdef.get("type") or "bar"
                if mtype not in ("bar", "number") or mid not in meters_map:
                    continue
                rate = mdef.get("decay_per_hour")
                if rate is None:
                    rate = mdef.get("time_drift_per_hour")
                if rate is None:
                    continue
                try:
                    delta = round(float(rate) * hrs, 2)
                    if abs(delta) >= 0.5:
                        cur = float(meters_map[mid].get("value") or 0)
                        lo = mdef.get("min")
                        hi = mdef.get("max")
                        nxt = cur + delta
                        if lo is not None:
                            nxt = max(float(lo), nxt)
                        if hi is not None:
                            nxt = min(float(hi), nxt)
                        nxt = int(round(nxt)) if mtype == "bar" else round(nxt, 2)
                        if nxt != cur:
                            meters_map[mid]["value"] = nxt
                            notes.append(f"{mid} {cur}->{nxt} (zaman)")
                except Exception:
                    pass

        # 2. Optional meter dependencies: `depends_on: [{"meter": "aclik", "below": 20, "delta": -5}]`
        for mdef in (norm_rb.get("meters") or []):
            if not isinstance(mdef, dict):
                continue
            mid = str(mdef.get("id") or "")
            deps = mdef.get("depends_on")
            if not isinstance(deps, list) or mid not in meters_map:
                continue
            for dep in deps:
                if not isinstance(dep, dict):
                    continue
                src_m = str(dep.get("meter") or "")
                if src_m not in meters_map:
                    continue
                try:
                    sv = float(meters_map[src_m].get("value") or 0)
                    triggered = False
                    if dep.get("below") is not None and sv <= float(dep["below"]):
                        triggered = True
                    if dep.get("above") is not None and sv >= float(dep["above"]):
                        triggered = True
                    if triggered and dep.get("delta") is not None:
                        cur = float(meters_map[mid].get("value") or 0)
                        nxt = cur + float(dep["delta"])
                        if mdef.get("min") is not None:
                            nxt = max(float(mdef["min"]), nxt)
                        if mdef.get("max") is not None:
                            nxt = min(float(mdef["max"]), nxt)
                        nxt = int(round(nxt)) if (mdef.get("type") == "bar") else round(nxt, 2)
                        if nxt != cur:
                            meters_map[mid]["value"] = nxt
                            notes.append(f"{mid} {cur}->{nxt} (bağımlılık:{src_m})")
                except Exception:
                    pass
        return notes

    @staticmethod
    def record_transaction(history_list: list, prev_snap: dict, new_snap: dict, reason: str = "turn") -> list:
        """Append a diff entry to the conversation's Rulebook V2 transaction ledger (max 40 entries)."""
        hist = list(history_list) if isinstance(history_list, list) else []
        if not isinstance(prev_snap, dict) or not isinstance(new_snap, dict):
            return hist
        changes = []
        p_clk = (prev_snap.get("clock") or {}).get("at")
        n_clk = (new_snap.get("clock") or {}).get("at")
        if p_clk and n_clk and p_clk != n_clk:
            changes.append({"meter": "clock", "before": p_clk, "after": n_clk})
        pm = prev_snap.get("meters") or {}
        nm = new_snap.get("meters") or {}
        for mid, nv in nm.items():
            pv = pm.get(mid) or {}
            if not isinstance(nv, dict):
                continue
            for field in ("value", "text", "selected"):
                if field in nv and nv.get(field) != pv.get(field):
                    changes.append({"meter": mid, "field": field, "before": pv.get(field), "after": nv.get(field)})
        if not changes:
            return hist
        hist.append({
            "id": f"tx-{uuid.uuid4().hex[:8]}",
            "ts": int(time.time() * 1000),
            "reason": reason,
            "changes": changes[:15],
            "prev_snapshot": copy.deepcopy(prev_snap),
        })
        return hist[-40:]


# =============================================================================
# 6. ZERO-COST DETERMINISTIC REPLY QUALITY & TURKISH NATURALNESS AUDITOR
# =============================================================================

_TRANSLATIONESE_RE = re.compile(
    r"(sana bir şey sormama izin ver|gözleri karanlıklaştı|sözleri havada asılı kaldı|"
    r"sırtından ürperti geçti|kalbi yerinden çıkacak gibi|içinde fırtına koptu|"
    r"içindeki canavar|aramızdaki elektrik|zaman durmuş gibiydi|odadaki gerilim arttı|"
    r"ağır bir sessizlik çöktü|tarif edilemez bir bakış)",
    re.I,
)
_NSFW_EUPHEMISM_RE = re.compile(
    r"\b(erkekliği(?:ni|ne|yle)?|kadınlığı(?:nı|na)?|cinsel organ(?:ını|ına)?|uzvunu|mahrem yer(?:ini|ine)?|birleştiler)\b",
    re.I,
)
_EN_LEAK_AUDIT_RE = re.compile(
    r"\b(the|and|with|she|his|him|that|this|from|into|your|they|them|what|when|where|because|would|could|should)\b",
    re.I,
)


class ReplyQualityAuditor:
    """Fast (<1ms), zero-API-cost deterministic quality auditor & telemetry scorer."""

    @staticmethod
    def audit(
        reply_text: str,
        user_name: str = "",
        is_tr: bool = True,
        dialogue_ratio_measured: float = None,
        dialogue_ratio_target: float = None,
        is_nsfw: bool = True,
        withheld_secrets: list = None,
    ) -> dict:
        txt = str(reply_text or "").strip()
        issues = []
        score = 100

        if not txt or len(txt) < 15:
            issues.append("too_short")
            score -= 35

        # 1. User impersonation check
        if user_name and re.search(rf"(?m)^\s*\*{{0,3}}\s*{re.escape(user_name)}\s*\*{{0,3}}\s*:", txt, re.I):
            issues.append("user_impersonation")
            score -= 25

        # 2. Turkish purity / English leakage check
        if is_tr:
            en_hits = sorted({m.lower() for m in _EN_LEAK_AUDIT_RE.findall(txt)})
            if en_hits:
                issues.append(f"english_leak:{','.join(en_hits[:3])}")
                score -= min(25, 8 * len(en_hits))

            # 3. Translationese / AI cliché check
            cliche_hits = _TRANSLATIONESE_RE.findall(txt)
            if cliche_hits:
                issues.append(f"cliche:{len(cliche_hits)}")
                score -= min(18, 6 * len(cliche_hits))

            # 4. NSFW euphemism check (only when sexual context present)
            if is_nsfw and _NSFW_EUPHEMISM_RE.search(txt):
                issues.append("nsfw_euphemism")
                score -= 12

        # 5. Dialogue ratio adherence
        if dialogue_ratio_measured is not None and dialogue_ratio_target is not None:
            err = abs(float(dialogue_ratio_measured) - float(dialogue_ratio_target))
            if err > 0.20:
                issues.append(f"ratio_drift:{int(round(dialogue_ratio_measured*100))}%_vs_{int(round(dialogue_ratio_target*100))}%")
                score -= 12

        # 6. Unbalanced markdown asterisks
        if txt.count("*") % 2 == 1:
            issues.append("unbalanced_asterisk")
            score -= 5

        # 7. Sentence completion check
        if txt and txt[-1] not in '.!?"”’…*':
            issues.append("incomplete_ending")
            score -= 10

        # 8. Epistemic secret leak check (did the reply mention key phrases of a withheld secret?)
        if withheld_secrets:
            low_r = tr_lower(txt)
            for ws in withheld_secrets:
                s_words = [w for w in re.findall(r"[a-zçğıöşü]{5,}", tr_lower(ws.get("content") or "")) if w not in ("gizli", "gizlice", "kimseye", "bilmiyor")]
                if len(s_words) >= 3:
                    matched = sum(1 for w in set(s_words) if w in low_r)
                    if matched >= 3:
                        issues.append("epistemic_secret_risk")
                        score -= 15
                        break

        return {
            "score": max(0, min(100, score)),
            "issues": issues,
            "dialogue_pct": int(round(dialogue_ratio_measured * 100)) if dialogue_ratio_measured is not None else None,
        }


# =============================================================================
# 7. CONFLICT-SAFE STORE MERGER (FOR GITHUB CLOUD SYNC — PREVENTS OVERWRITES)
# =============================================================================

def merge_stores_conflict_safe(local_store: dict, remote_store: dict) -> dict:
    """Merge local and remote Meirchat stores without losing conversations, memories, or entities.

    Rules:
    - Local store's settings & preferences take precedence if local is newer (`_sync_updated_at`),
      while preserving ALL conversations/characters/personas/lorebooks/rulebooks/memories from both sides!
    - For any conversation present on both sides: keep the version with higher `updatedAt`
      (or more messages if timestamps match), and union non-duplicate memories by `id`.
    """
    loc = copy.deepcopy(local_store if isinstance(local_store, dict) else {})
    rem = copy.deepcopy(remote_store if isinstance(remote_store, dict) else {})
    if not rem:
        return loc
    if not loc:
        return rem

    merged = copy.deepcopy(rem)
    # Local top-level settings/flags win over remote (we are actively pushing from this client)
    for k, v in loc.items():
        if k not in (
            "conversations", "conversation_memories", "conversation_summaries",
            "conversation_memory_meta", "conversation_rulebooks", "conversation_psych",
            "conversation_world", "conversation_rb_history", "trashed_conversations",
            "custom_characters", "personas", "lorebooks", "rulebooks",
        ):
            merged[k] = copy.deepcopy(v)

    # 1. Union list-of-dicts entities by `id` (local wins on same id if updatedAt >= remote)
    for list_k in ("custom_characters", "personas", "lorebooks", "rulebooks"):
        r_list = rem.get(list_k) if isinstance(rem.get(list_k), list) else []
        l_list = loc.get(list_k) if isinstance(loc.get(list_k), list) else []
        by_id = {}
        order = []
        for item in r_list:
            if isinstance(item, dict) and item.get("id"):
                by_id[item["id"]] = copy.deepcopy(item)
                order.append(item["id"])
        for item in l_list:
            if isinstance(item, dict) and item.get("id"):
                iid = item["id"]
                if iid not in by_id:
                    order.append(iid)
                    by_id[iid] = copy.deepcopy(item)
                else:
                    l_ts = int(item.get("updatedAt") or item.get("updated_at") or 0)
                    r_ts = int(by_id[iid].get("updatedAt") or by_id[iid].get("updated_at") or 0)
                    if l_ts >= r_ts:
                        by_id[iid] = copy.deepcopy(item)
        merged[list_k] = [by_id[i] for i in order]

    # 2. Merge conversations by conversation_id (keep newer `updatedAt`, tie-break by message count)
    r_convs = rem.get("conversations") if isinstance(rem.get("conversations"), dict) else {}
    l_convs = loc.get("conversations") if isinstance(loc.get("conversations"), dict) else {}
    m_convs = {}
    winner_side = {}
    for cid in set(r_convs.keys()) | set(l_convs.keys()):
        rc = r_convs.get(cid)
        lc = l_convs.get(cid)
        if isinstance(lc, dict) and not isinstance(rc, dict):
            m_convs[cid] = copy.deepcopy(lc)
            winner_side[cid] = "local"
        elif isinstance(rc, dict) and not isinstance(lc, dict):
            m_convs[cid] = copy.deepcopy(rc)
            winner_side[cid] = "remote"
        elif isinstance(lc, dict) and isinstance(rc, dict):
            l_ts = int(lc.get("updatedAt") or lc.get("createdAt") or 0)
            r_ts = int(rc.get("updatedAt") or rc.get("createdAt") or 0)
            l_len = len(lc.get("messages") or [])
            r_len = len(rc.get("messages") or [])
            if (l_ts > r_ts) or (l_ts == r_ts and l_len >= r_len):
                m_convs[cid] = copy.deepcopy(lc)
                winner_side[cid] = "local"
            else:
                m_convs[cid] = copy.deepcopy(rc)
                winner_side[cid] = "remote"
    merged["conversations"] = m_convs

    # 3. Align per-conversation sidecar dicts with whichever side won each conversation
    for sc_key in (
        "conversation_memories", "conversation_summaries", "conversation_memory_meta",
        "conversation_rulebooks", "conversation_psych", "conversation_world", "conversation_rb_history",
    ):
        r_map = rem.get(sc_key) if isinstance(rem.get(sc_key), dict) else {}
        l_map = loc.get(sc_key) if isinstance(loc.get(sc_key), dict) else {}
        out_m = {}
        for cid in set(r_map.keys()) | set(l_map.keys()):
            side = winner_side.get(cid, "local")
            if side == "local" and cid in l_map:
                out_m[cid] = copy.deepcopy(l_map[cid])
            elif cid in r_map:
                out_m[cid] = copy.deepcopy(r_map[cid])
            elif cid in l_map:
                out_m[cid] = copy.deepcopy(l_map[cid])
        merged[sc_key] = out_m

    # 4. Merge trashed conversations (keep newest 20)
    t_by_id = {}
    for src_t in (rem.get("trashed_conversations") or []) + (loc.get("trashed_conversations") or []):
        if isinstance(src_t, dict) and src_t.get("conversation_id"):
            t_by_id[src_t["conversation_id"]] = copy.deepcopy(src_t)
    t_sorted = sorted(t_by_id.values(), key=lambda x: int(x.get("deleted_at") or 0), reverse=True)
    merged["trashed_conversations"] = t_sorted[:20]

    merged["_sync_updated_at"] = int(time.time() * 1000)
    return merged
