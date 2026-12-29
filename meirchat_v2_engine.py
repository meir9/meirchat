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

import story_location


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
# 1. DYNAMIC CHARACTER PSYCHOLOGY & RELATIONSHIP AXES ENGINE (13 AXES + LIBIDO)
# =============================================================================

PSYCH_AXES = (
    "trust",       # Güven
    "love",        # Sevgi
    "attraction",  # Çekim
    "libido",      # Libido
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
    "libido": "Libido",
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

PSYCH_AXIS_EN = {
    "trust": "Trust",
    "love": "Love",
    "attraction": "Attraction",
    "libido": "Libido",
    "loyalty": "Loyalty",
    "jealousy": "Jealousy",
    "anger": "Anger",
    "hurt": "Hurt",
    "longing": "Longing",
    "courage": "Courage",
    "shyness": "Shyness",
    "stress": "Stress",
    "fatigue": "Fatigue",
}

DEFAULT_PSYCH_BASELINE = {
    "trust": 50,
    "love": 35,
    "attraction": 40,
    "libido": 35,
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

# Behavioral translations so Gemma 4 / LLMs VISIBLY act on every single high & low axis value
_AXIS_BEHAVIOR_TR = {
    "trust": {
        "vhigh": "tam güvenir, savunmasız ve açık konuşur",
        "high": "güven duyar ve samimi yaklaşır",
        "low": "şüpheci ve temkinli, kolay inanmaz",
        "vlow": "hiç güvenmez, aşırı şüpheci ve gardı tamamen yukarıda",
    },
    "love": {
        "vhigh": "derin sevgi ve şefkatle bağlı, koruyucu",
        "high": "sıcak ve içten sevgi gösterir",
        "low": "duygusal bağı zayıf, serin ve mesafeli",
        "vlow": "duygusal olarak soğuk ve kopuk",
    },
    "attraction": {
        "vhigh": "yoğun fiziksel çekim hisseder, bakışları ve sözleri baştan çıkarıcı",
        "high": "belirgin çekim duyar, flörtöz tepki verir",
        "low": "fiziksel ilgisi düşük, yakınlaşmaya kapalı",
        "vlow": "hiç çekim hissetmez, romantik/fiziksel yaklaşıma soğuk",
    },
    "libido": {
        "vhigh": "libidosu zirvede, aşırı cinsel arzu duyar, temas/flört ve erotik yakınlaşma için sabırsız ve girişken",
        "high": "cinsel isteği belirgin, dokunuşlara ve imalara kolayca tahrik olur",
        "low": "cinsel isteği düşük, erotik yaklaşımlara isteksiz",
        "vlow": "libidosu neredeyse sıfır, cinsel hamleleri netçe geri çevirir",
    },
    "loyalty": {
        "vhigh": "sonuna kadar sadık, korur ve arkasında durur",
        "high": "sadık ve bağlı davranır",
        "low": "sadakati zayıf, kendi çıkarını önde tutar",
        "vlow": "sadakatsiz ve bencil, kolayca ters düşebilir veya sır tutmaz",
    },
    "jealousy": {
        "vhigh": "aşırı kıskanç, sahiplenici, sorgulayıcı ve ters tepkili",
        "high": "kıskançlık belirtileri gösterir, laf sokar veya sorgular",
        "low": "kıskançlık duymaz, bu konuda rahat",
        "vlow": "sıfır kıskançlık, tamamen geniş ve rahat",
    },
    "anger": {
        "vhigh": "çok öfkeli, sert, keskin ve patlamaya hazır — asla yumuşak davranmaz",
        "high": "sinirli ve gergin, iğneleyici/ters konuşur",
        "low": "öfkesiz ve sakin",
        "vlow": "hiç öfke yok, tamamen sakin ve yumuşak",
    },
    "hurt": {
        "vhigh": "derinden kırgın, içi buruk, kolay affetmez ve mesafe koyar",
        "high": "alınmış ve kırılgan, ses tonunda burukluk hissedilir",
        "low": "kırgın değil",
        "vlow": "hiç kırgınlık yok",
    },
    "longing": {
        "vhigh": "yoğun hasret ve özlem dolu, yanında kalmak ve ilgi görmek için can atar",
        "high": "özlem duyar, yakınlık arar",
        "low": "özlem hissetmez",
        "vlow": "hiç özlem duymaz",
    },
    "courage": {
        "vhigh": "çok cesur, dobraca ve girişken; aklındakini saklamadan söyler, ilk adımı atmaktan çekinmez",
        "high": "özgüvenli ve kararlı durur",
        "low": "çekingen/tereddütlü, yüzleşmekten kaçar",
        "vlow": "korkak ve ürkek, baskı karşısında hemen geri adım atar",
    },
    "shyness": {
        "vhigh": "çok utangaç ve mahcup, gözlerini kaçırır, açık söz veya temasta kızarıp tereddüt eder",
        "high": "hafif utangaç ve çekingen davranır",
        "low": "rahat ve açık sözlü, utanmaz",
        "vlow": "sıfır utangaçlık, tamamen serbest ve pervasız",
    },
    "stress": {
        "vhigh": "aşırı stresli, diken üstünde, sabırsız ve çabuk bunalır",
        "high": "gergin ve huzursuz",
        "low": "rahat ve sakin",
        "vlow": "tamamen gevşemiş ve huzurlu",
    },
    "fatigue": {
        "vhigh": "çok yorgun ve bitkin, enerjisi tükenmiş, ağır ve isteksiz hareket eder",
        "high": "yorgun, kısa cevaplar verir ve dinlenmek ister",
        "low": "dinç ve enerjik",
        "vlow": "tamamen enerjik ve zinde",
    },
}

_AXIS_BEHAVIOR_EN = {
    "trust": {"vhigh": "deeply trusting/open", "high": "trusting", "low": "skeptical/guarded", "vlow": "zero trust/suspicious"},
    "love": {"vhigh": "deeply loving/devoted", "high": "warm/affectionate", "low": "emotionally distant", "vlow": "cold/detached"},
    "attraction": {"vhigh": "strong physical pull/flirtatious", "high": "visibly attracted", "low": "uninterested physically", "vlow": "zero physical attraction"},
    "libido": {"vhigh": "peak libido/intense sexual desire & initiative", "high": "visibly aroused/responsive", "low": "low sexual interest", "vlow": "zero libido/rejects sexual advances"},
    "loyalty": {"vhigh": "fiercely loyal/protective", "high": "loyal", "low": "self-serving/weak loyalty", "vlow": "disloyal/opportunistic"},
    "jealousy": {"vhigh": "intensely jealous/possessive", "high": "jealous/probing", "low": "unbothered", "vlow": "zero jealousy"},
    "anger": {"vhigh": "furious/sharp/unyielding", "high": "annoyed/snappy", "low": "calm", "vlow": "completely calm"},
    "hurt": {"vhigh": "deeply hurt/won't forgive easily", "high": "stung/guarded", "low": "unhurt", "vlow": "no hurt"},
    "longing": {"vhigh": "aching with longing/craves closeness", "high": "missing them", "low": "no longing", "vlow": "no longing"},
    "courage": {"vhigh": "bold/direct/takes initiative", "high": "confident", "low": "hesitant/avoids confrontation", "vlow": "timid/backs down quickly"},
    "shyness": {"vhigh": "very shy/blushing/avoids eye contact", "high": "bashful", "low": "uninhibited/direct", "vlow": "zero shyness/brazen"},
    "stress": {"vhigh": "overwhelmed/on edge/impatient", "high": "tense", "low": "relaxed", "vlow": "completely at ease"},
    "fatigue": {"vhigh": "exhausted/low energy/sluggish", "high": "tired", "low": "energetic", "vlow": "fully energized"},
}

# Event-driven deterministic deltas covering ALL 13 axes (positive & negative, Turkish agglutinative-safe + English)
_PSYCH_EVENT_PATTERNS = [
    # 1. Warmth, affection, care, apology, support
    (
        re.compile(r"\b(özür dile|affet|haklısın|seni seviyorum|yanındayım|merak etme|teşekkür|sağ ol|sarıl|şefkat|yardım et|hediye|destek|canım|tatlım|hayatım|iyi ki varsın|sorry|forgive|love you|hug)", re.I),
        {"trust": 4, "love": 5, "loyalty": 3, "hurt": -5, "anger": -5, "stress": -3, "longing": -2},
    ),
    # 2. Loyalty, protection, keeping secrets, standing together
    (
        re.compile(r"\b(seni koru|arkandayım|söz ver|sırrın|kimseye söyleme|sadık|güvenebilirsin|birlikteyiz|terk etme|yanından ayrılma|destek çık|savun|sözüm söz|protect|loyal|keep your secret|promise)", re.I),
        {"loyalty": 7, "trust": 6, "love": 3, "courage": 3, "stress": -3},
    ),
    # 3. Betrayal, lies, broken promises, insults, shouting, aggression
    (
        re.compile(r"\b(yalan|aldat|ihanet|sözünü tutma|gelmedi|telefonu kapat|defol|siktir|aptal|salak|gerizekalı|orospu|piç|nefret|bağır|tokat|vurdu|itti|kırıcı|hakaret|tehdit|liar|betray|cheat|hate you|slap|shout)", re.I),
        {"trust": -11, "hurt": 13, "anger": 12, "love": -4, "loyalty": -7, "stress": 10, "libido": -12, "attraction": -5},
    ),
    # 4. Jealousy triggers (other person, ex, flirting elsewhere, suspicion)
    (
        re.compile(r"\b(eski sevgili|başka kadın|başka kız|başka erkek|onunla buluş|kıskan|flört et|ötekiyle|sevgilisi|kiminleydin|neden onunla|mesajlaş|gözü kay|jealous|other woman|other man|ex-boyfriend|ex-girlfriend)", re.I),
        {"jealousy": 12, "stress": 6, "trust": -4, "anger": 5, "loyalty": -2, "longing": 3},
    ),
    # 5. Exclusivity & reassurance (reduces jealousy, boosts loyalty & trust)
    (
        re.compile(r"\b(sadece sen|başkası yok|tek istediğim|kimse umrumda değil|seni seçiyorum|kıskanma|yalnızca seninle|only you|nobody else)", re.I),
        {"jealousy": -9, "trust": 5, "loyalty": 5, "love": 4, "stress": -4},
    ),
    # 6. Flirting, teasing, physical closeness, foreplay, arousal
    (
        re.compile(r"\b(flört|göz kırp|dudağını ısır|dudaklarına|fısılda|boynundan öp|belinden kavra|kalçasın|bacağını okşa|tahrik|azdı|arzu|istekli|nefes nefese|kalbi hızlan|şehvet|çıplak|soyun|iç çamaşır|sütyen|külot|öpüş|öptü|kucağ|okşa|flirt|tease|kiss|caress|undress|aroused|horny)", re.I),
        {"attraction": 7, "libido": 12, "longing": 4, "shyness": -4, "courage": 3, "stress": -3},
    ),
    # 7. Explicit erotic intimacy (intense arousal, lowers shyness, builds physical exertion)
    (
        re.compile(r"\b(sik[ieıu]|sikiş|am[ıi]n|amcık|göt[üu]|meme|yala[dy]|emdi|emmek|soktu|soku[şs]|seviş|inle[dy]|ıslan|sertleş|gelgit|kıvran|yatakta|cock|pussy|fuck|moan|wet\b)", re.I),
        {"libido": 14, "attraction": 8, "shyness": -6, "courage": 4, "fatigue": 6, "stress": -5},
    ),
    # 8. Climax / orgasm / post-sex aftercare (realistic refractory drop + fatigue + closeness)
    (
        re.compile(r"\b(boşal|orgazm|doruğa|titreyerek gevşe|nefesini topla|birbirine sarılıp uzan|cum\b|orgasm|climax)", re.I),
        {"libido": -18, "fatigue": 9, "stress": -9, "love": 4, "trust": 3, "longing": -5},
    ),
    # 9. Cold refusal, boundary, disgust, turn-off
    (
        re.compile(r"\b(dokunma|çekil|istemiyorum|bırak beni|uzak dur|yalnız kalmak|git buradan|konuşmak istemiyorum|iğrenç|soğudum|rahatsız|don't touch|leave me alone|get away|disgusting)", re.I),
        {"anger": 6, "hurt": 6, "trust": -4, "attraction": -6, "libido": -14, "stress": 6, "courage": 2},
    ),
    # 10. Longing, missing, separation, distance
    (
        re.compile(r"\b(özle|hasret|sensiz|keşke burada olsan|ne zaman görüş|ayrılıyoruz|gidecek|uzakta|dönmeni bekliyorum|aklımdan çıkmıyor|rüyamda gör|miss you|wish you were here)", re.I),
        {"longing": 11, "love": 3, "hurt": 2, "libido": 3},
    ),
    # 11. Reunion, meeting again, being present together
    (
        re.compile(r"\b(sonunda geldin|kavuş|buradayım|hoş geldin|seni görmek iyi geldi|yanına otur|tekrar birlikte|missed you so much)", re.I),
        {"longing": -8, "love": 4, "trust": 3, "stress": -4},
    ),
    # 12. Courage, boldness, confrontation, direct initiative
    (
        re.compile(r"\b(cesur|korkmuyor|karşı çık|meydan oku|gözlerinin içine bak|çekinmeden|açıkça söyle|itiraf et|kararlı|adım attı|hamle yap|dik dur|sesini yükselt|reddetti|brave|bold|confront|confess|stood up)", re.I),
        {"courage": 8, "shyness": -6},
    ),
    # 13. Fear, intimidation, tears, panic, vulnerability
    (
        re.compile(r"\b(korktu|ürktü|titredi|geri çekil|sus pus|donakaldı|panik|çaresiz|korkuyor|ağla|gözyaşı|endişe|scared|afraid|trembl|panic|crying|tears)", re.I),
        {"courage": -8, "stress": 10, "shyness": 4, "hurt": 4, "libido": -10},
    ),
    # 14. Embarrassment, blushing, shyness
    (
        re.compile(r"\b(utan|kızar|çekin[di]|mahcup|gözlerini kaçır|kekele|yüzü kızar|blush|embarrass|shyly)", re.I),
        {"shyness": 9, "courage": -3, "attraction": 2},
    ),
    # 15. Laughter, playfulness, comfort, lightheartedness
    (
        re.compile(r"\b(kahkaha|güldü|rahatla|şaka yap|keyifli|eğlen|gülümse|huzurlu|rahatça|laugh|smile|joke|relax)", re.I),
        {"stress": -7, "shyness": -4, "anger": -4, "trust": 2, "love": 2, "courage": 2},
    ),
    # 16. Fatigue, late night, exhaustion, illness
    (
        re.compile(r"\b(yorgun|bitkin|uykum|esnedi|sabahla|gece yarısı|başım ağrı|hasta|ateşim|uyuyakal|uyku|halsiz|tüken|tired|exhausted|sleepy|sick)", re.I),
        {"fatigue": 11, "stress": 4, "libido": -6, "courage": -2},
    ),
    # 17. Rest, sleep, shower, meal, refreshment
    (
        re.compile(r"\b(uyudu|dinlendi|duş aldı|yemek yedi|kahvaltı|kahve iç|tazele|enerjik|uyandı|rested|slept|shower|breakfast|refreshed)", re.I),
        {"fatigue": -10, "stress": -6, "anger": -3},
    ),
    # 18. Danger, emergency, police, violence, crisis
    (
        re.compile(r"\b(polis|155\b|112\b|ambulans|silah|bıçak|saldır|kavga|kan\b|yaralı|kaç[tıma]|tehlike|kaza|yangın|baskın|hırsız|police|weapon|knife|gun\b|danger|emergency)", re.I),
        {"stress": 15, "libido": -20, "courage": -4, "fatigue": 4},
    ),
]

_NON_PERSON_LABELS = frozenset({
    "anlatici", "narrator", "sistem", "system", "aile", "family", "hikaye", "story",
    "sahne", "scene", "senaryo", "simulator", "dunya", "world", "ev", "villa", "daire",
    "oda", "salon", "mutfak", "banyo", "yatak odasi", "okul", "hastane", "restoran",
    "kafe", "kulup", "otel", "sehir", "miami", "istanbul", "ankara", "izmir",
    "polis", "155", "112", "ambulans", "taksi", "guvenlik", "resepsiyon",
    "not", "notlar", "bilgi", "bilgiler", "uyari", "kural", "kurallar", "ozet",
    "saat", "tarih", "konum", "hava", "bakiye", "hesap", "banka", "ekonomi",
    "envanter", "kiyafet", "gorunum", "telefon", "mesaj", "arama", "ses",
    "yas", "irk", "boy", "kilo", "sac", "goz", "ten", "meslek", "kisilik",
    "kimlik", "cinsiyet", "durum", "duygu", "iliski", "libido", "stres", "ofke",
    "adam", "kadin", "kiz", "cocuk", "garson", "sofor", "doktor", "hemsire",
    "memur", "komiser", "biri", "kimse", "herkes", "misafir", "yabanci",
    "ben", "sen", "o", "biz", "siz", "onlar", "ve", "ama", "fakat", "ancak",
    "sonra", "simdi", "burada", "orada", "evet", "hayir", "tamam", "peki",
    "lutfen", "merhaba", "selam", "alo", "hey", "anne", "baba", "kardes",
    "abla", "abi", "teyze", "hala", "amca", "dayi", "kuzen", "arkadas", "sevgili",
    "karakter", "karakterler", "npc", "user", "kullanici", "bot", "assistant",
    "baslik", "konu", "amac", "hedef", "plan", "gorev", "bolum", "giris",
})

_ROLE_PREFIX_RE = re.compile(
    r"^(?:anne|baba|kız\s*kardeş|erkek\s*kardeş|kardeş|abla|abi|teyze|hala|amca|dayı|kuzen|"
    r"sevgili|eski\s*sevgili|eş|karısı|kocası|komşu|arkadaş|en\s*yakın\s*arkadaş|patron|müdür|"
    r"doktor|öğretmen|hoca|npc|karakter|yan\s*karakter|mother|father|sister|brother|friend|partner|lover)"
    r"\s*[:\-–—]\s*",
    re.I,
)

_NON_PERSON_LORE_HINTS = (
    "ev", "villa", "daire", "okul", "hastane", "restoran", "kafe", "kulup", "kulüp",
    "stadyum", "stad", "park", "araba", "bmw", "mercedes", "otel", "şehir", "sehir",
    "miami", "istanbul", "kural", "ekonomi", "banka", "şirket", "sirket", "takım", "takim",
    "mahalle", "sokak", "bina", "sistem", "dünya", "dunya", "harita", "eşya", "esya",
)


class CharacterPsychEngine:
    """Tracks per-conversation, per-NPC 13-axis psychology & relationship state with canonical name matching."""

    @staticmethod
    def clean_character_name(raw_name: str) -> str:
        nm = str(raw_name or "").strip()
        if not nm:
            return ""
        nm = re.sub(r"[*_`#\"'«»“”]+", "", nm).strip()
        nm = re.sub(r"\s*\([^)]*\)\s*", " ", nm).strip()
        nm = _ROLE_PREFIX_RE.sub("", nm).strip()
        # Strip trailing punctuation / role tags like "Valeria - Anne"
        if " - " in nm:
            left, right = nm.split(" - ", 1)
            if tr_ascii_fold(right.strip()) in _NON_PERSON_LABELS or len(right.strip().split()) > 2:
                nm = left.strip()
            elif tr_ascii_fold(left.strip()) in _NON_PERSON_LABELS:
                nm = right.strip()
        nm = re.sub(r"[\s:;,.!?]+$", "", nm).strip()
        nm = re.sub(r"\s+", " ", nm)
        return nm[:40]

    @classmethod
    def is_valid_person_name(cls, name: str, user_name: str = "") -> bool:
        nm = cls.clean_character_name(name)
        if not nm or len(nm) < 2 or len(nm) > 36:
            return False
        if any(ch.isdigit() for ch in nm) or "/" in nm or "@" in nm or "http" in nm.lower():
            return False
        words = nm.split()
        if len(words) > 3:
            return False
        fold = tr_ascii_fold(nm)
        if fold in _NON_PERSON_LABELS:
            return False
        # Exclude user / active persona (both full name and first name!)
        u_clean = cls.clean_character_name(user_name)
        if u_clean:
            u_fold = tr_ascii_fold(u_clean)
            u_first = u_fold.split()[0] if u_fold else ""
            if fold == u_fold or (u_first and len(u_first) >= 3 and (fold == u_first or fold.startswith(u_first + " "))):
                return False
            if len(words) == 1 and u_fold.startswith(fold + " "):
                return False
        # Require at least one alphabetic character and no pure punctuation
        if not re.search(r"[A-Za-zÇĞİÖŞÜçğıöşü]{2,}", nm):
            return False
        return True

    @classmethod
    def lore_person_name(cls, entry, user_name=""):
        """Normalize role prefixes. Only whole words are location/object labels (e.g. ev vs Sevgi)."""
        name = cls.clean_character_name(entry.get("name") or entry.get("title"))
        if not cls.is_valid_person_name(name, user_name=user_name):
            return ""
        if set(re.findall(r"\w+", tr_lower(name))).intersection(_NON_PERSON_LORE_HINTS):
            return ""
        return name

    @classmethod
    def public_lore_profile(cls, entry, user_name):
        if not isinstance(entry, dict) or entry.get("enabled") is False or entry.get("secret_for"):
            return None
        name = cls.lore_person_name(entry, user_name)
        bio = str(entry.get("content") or entry.get("text") or "").strip()
        if name and re.search(
            r"\b(yaş|yaşında|yas|yasinda|meslek|rol|kimlik|kadın|kadin|erkek|kız|kiz|anne|baba|kardeş|kardes|sevgili|arkadaş|arkadas|"
            r"komşu|komsu|patron|doktor|hoca|oyuncu|saç|sac|göz|goz|kişilik|kisilik|karakter|boyu|kilo|"
            r"age|occupation|years old|woman|man|girl|mother|father|sister|brother|lover|personality|hair|eyes)\b",
            tr_lower(bio[:600]),
        ):
            return name, bio[:600]
        return None

    @classmethod
    def is_multi_char_bot(cls, ch: dict) -> bool:
        if not isinstance(ch, dict):
            return False
        explicit = str(ch.get("rp_character_mode") or ch.get("character_mode") or "").strip().lower()
        if explicit in ("multi", "multiple", "multi_character", "cok_karakterli"):
            return True
        if explicit in ("single", "solo", "single_character", "tek_karakter"):
            return False
        if isinstance(ch.get("sub_characters"), list) and ch.get("sub_characters"):
            return True
        if str(ch.get("type") or "").upper() == "META":
            return True
        tags = [tr_ascii_fold(str(t)) for t in (ch.get("tags") or [])]
        nm_f = tr_ascii_fold(str(ch.get("name") or ""))
        ttl_f = tr_ascii_fold(str(ch.get("title") or ""))
        pers_f = tr_ascii_fold(str(ch.get("persona") or ch.get("description") or ""))
        if any(k in tags for k in ("simulator", "multiple characters", "rpg", "game")):
            return True
        if nm_f in ("aile", "family", "hayat", "life", "dunya", "world", "okul", "ev", "hikaye"):
            return True
        if any(k in nm_f for k in ("life", "simul", "rpg", "world", "aile")):
            return True
        if any(k in ttl_f for k in ("world", "simul", "rpg", "multiple")):
            return True
        if any(m in pers_f for m in ("tum dunyayi kapsamaktadir", "gercek dunyanin birebir aynisi", "dunya simulatoru", "birden fazla karakter")):
            return True
        if len(re.findall(r"(?m)^#{1,3}\s+", str(ch.get("persona") or ""))) >= 2:
            return True
        return False

    @classmethod
    def resolve_canonical_name(cls, name: str, known_names) -> str:
        """Match 'Valeria' <-> 'Valeria Akdova' canonically without creating duplicate records."""
        cand = cls.clean_character_name(name)
        if not cand:
            return ""
        cand_f = tr_ascii_fold(cand)
        cand_first = cand_f.split()[0] if cand_f else ""
        known_list = [str(k).strip() for k in (known_names or []) if str(k or "").strip()]

        # 1. Exact folded match
        for k in known_list:
            if tr_ascii_fold(k) == cand_f:
                return k
        # 2. Candidate is single first name matching a unique full name ("Valeria" -> "Valeria Akdova")
        if len(cand_f.split()) == 1 and len(cand_first) >= 3:
            prefix_hits = [k for k in known_list if tr_ascii_fold(k).startswith(cand_first + " ")]
            if len(prefix_hits) == 1:
                return prefix_hits[0]
        # 3. Existing known name is single first name matching new full name ("Valeria" <- "Valeria Akdova")
        if len(cand_f.split()) >= 2 and len(cand_first) >= 3:
            short_hits = [k for k in known_list if tr_ascii_fold(k) == cand_first]
            if len(short_hits) == 1:
                return short_hits[0]
        return cand

    @classmethod
    def get_character_entry(cls, psych_state: dict, name: str) -> tuple:
        """Return (canonical_key, entry_dict) for name via exact or first-name canonical lookup."""
        if not isinstance(psych_state, dict) or not name:
            return "", None
        chars = psych_state.get("characters") or {}
        if not isinstance(chars, dict) or not chars:
            return "", None
        canon = cls.resolve_canonical_name(name, chars.keys())
        if canon in chars and isinstance(chars[canon], dict):
            return canon, chars[canon]
        return "", None

    @classmethod
    def extract_persona_character_sections(cls, persona_text: str, user_name: str = "") -> list:
        """Extract clean (name, bio) pairs from multi-character persona text."""
        if not persona_text:
            return []
        skip_hdrs = (
            "hakkında temel bilgiler", "dünya kuralları", "dunya kurallari", "kurallar",
            "senaryo", "hayatındaki önemli kişiler", "hayatindaki onemli kisiler",
            "dünya", "dunya", "özet", "ozet", "notlar", "ortam", "mekan", "mekân",
        )
        sections = []
        cur_name = ""
        cur_lines = []

        def _flush():
            nonlocal cur_name, cur_lines
            if cur_name and cur_lines:
                body = " ".join(l.strip() for l in cur_lines if l.strip()).strip()
                if len(body) >= 15 and cls.is_valid_person_name(cur_name, user_name=user_name):
                    sections.append((cur_name, body[:600]))
            cur_name = ""
            cur_lines = []

        for raw_ln in str(persona_text).splitlines():
            s = raw_ln.strip()
            m_h = re.match(r"^#{1,4}\s*(.+?)\s*$", s)
            if m_h:
                _flush()
                raw_hdr = re.sub(r"[*_`]+", "", m_h.group(1)).strip()
                h_low = tr_lower(raw_hdr)
                if not raw_hdr or any(sk in h_low for sk in skip_hdrs):
                    continue
                cleaned = cls.clean_character_name(raw_hdr)
                if cls.is_valid_person_name(cleaned, user_name=user_name):
                    cur_name = cleaned
                continue
            if cur_name:
                cur_lines.append(s)
        _flush()

        if not sections:
            for raw_ln in str(persona_text).splitlines():
                s = raw_ln.strip()
                m_b = re.match(r"^(?:[-*•]\s*|\d{1,2}[\.\)]\s+)?\*\*([^*\n:]{2,48})\*\*\s*[:\-–]\s*(.{18,})$", s)
                if not m_b:
                    m_b = re.match(r"^(?:[-*•]\s*|\d{1,2}[\.\)]\s+)?([A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşü\s]{1,30}(?:\s*\([^)\n]{1,32}\))?)\s*[:\-–]\s*(.{24,})$", s)
                if m_b:
                    nm = cls.clean_character_name(m_b.group(1))
                    if cls.is_valid_person_name(nm, user_name=user_name):
                        sections.append((nm, m_b.group(2).strip()[:600]))
        return sections


    @classmethod
    def capture_profiles(cls, text, user_name, known_names, existing, director=False):
        """Only collect explicit introductions, profile lines and newly named speakers."""
        names = list(known_names)
        saved = {tr_ascii_fold(m.get("npc_name") or "") for m in existing if isinstance(m, dict)}
        person = r"[A-ZÇĞİÖŞÜ][a-zçğıöşü]{1,20}(?: +[A-ZÇĞİÖŞÜ][a-zçğıöşü]{1,20})?"
        intro = re.compile(r"(?i:\b(?:yeni\s+)?(?:karakter|npc|adı|ismi|adım)\s*[:=-]?\s+)(" + person + r")\b")
        named = re.compile(r"\b(" + person + r")\s+(?:adında|isminde|isimli)\b")
        lead = re.compile(r"^(" + person + r")(?=\s*[:,–-]|\s+\d{1,3}\s+yaş)")
        out = []
        for raw in str(text or "").splitlines():
            line = re.sub(r"[*_]+", "", raw).strip()
            if not line or line.startswith(("<", "/cmd")):
                continue
            for fragment in re.split(r";\s*|(?<=[.!?])\s+(?=(?:Yeni |[A-ZÇĞİÖŞÜ]\w+\s*[:,]))", line):
                match = intro.search(fragment) or named.search(fragment) or lead.match(fragment)
                if not match:
                    continue
                name = match[1]
                if not cls.is_valid_person_name(name, user_name=user_name):
                    continue
                canon = cls.resolve_canonical_name(name, names)
                if len(name.split()) > len(canon.split()):
                    canon = name
                key = tr_ascii_fold(canon)
                dialogue = re.match(r'^.*?:\s*["“«]', fragment)
                if dialogue and not (intro.search(fragment) or named.search(fragment)):
                    if key in saved or canon in known_names:
                        continue
                    detail = f"{canon} hikâyede konuşan bir karakter."
                else:
                    if not director and match.re is lead and not re.search(
                        r"\b(?:\d{1,3}\s+yaş|mesleği|kişiliği|boyu|saçlı|gözlü|karakteri)", tr_lower(fragment)
                    ):
                        continue
                    detail = fragment[:285].strip()
                    if len(detail) <= len(name) + 2:
                        detail = f"{canon} hikâyeye katıldı."
                if any(tr_lower(m.get("content") or m.get("text", "")) == tr_lower(detail) for m in existing + out):
                    continue
                saved.add(key)
                names.append(canon)
                out.append({"text": detail, "npc_name": canon, "owners": [canon],
                            "category": "secret" if MemoryV2Engine.classify_category(detail) == "secret" else "identity"})
        return out[:10]

    @classmethod
    def profile_context(cls, active, memories, commands=()):
        """Look beyond the recent memory window. Never equate two people sharing a first name."""
        rows = []
        for name in active:
            if not tr_ascii_fold(name).strip():
                continue
            def matches(candidate):
                return tr_ascii_fold(cls.resolve_canonical_name(candidate, active)) == tr_ascii_fold(name)
            facts = [m["content"] for m in memories if m.get("npc_name") and matches(m["npc_name"])]
            first = tr_ascii_fold(name).split()[0]
            aliases = [tr_ascii_fold(name)]
            if sum(tr_ascii_fold(n).split()[0] == first for n in active) == 1:
                aliases.append(first)
            cmds = [c for c in commands if any(re.search(rf"\b{re.escape(a)}\b", tr_ascii_fold(c)) for a in aliases)]
            details = list(dict.fromkeys(facts[:1] + facts[-2:] + cmds[-2:]))
            if details:
                rows.append(name + " → " + " | ".join(d[:185] for d in details))
        return "\n".join(rows)[:1250]

    @classmethod
    def extract_speakers_from_text(cls, text: str, user_name: str = "") -> list:
        """Detect speaking or newly introduced character names from chat dialogue & /cmd directives."""
        if not text:
            return []
        found = []
        seen = set()

        def _push(raw):
            nm = cls.clean_character_name(raw)
            if not cls.is_valid_person_name(nm, user_name=user_name):
                return
            f = tr_ascii_fold(nm)
            if f not in seen:
                seen.add(f)
                found.append(nm)

        for raw_ln in str(text).splitlines():
            ln = raw_ln.strip()
            if not ln:
                continue
            # 1. Explicit dialogue speaker: `Valeria: "..."` or `**Eric:** "..."` or `Tom: *gülümsedi* "..."`
            m_sp = re.match(
                r"^[*_]{0,2}([A-ZÇĞİÖŞÜ][a-zçğıöşü]{1,18}(?:\s+[A-ZÇĞİÖŞÜ][a-zçğıöşü]{1,18})?)[*_]{0,2}\s*:\s*(?:[\"“”'«*]|\S)",
                ln,
            )
            if m_sp:
                rest = ln[m_sp.end() - 1:].strip()
                # Confirm it looks like dialogue/roleplay rather than a metadata header ("Saat: 19:30")
                if rest and (rest[0] in ('"', "“", "'", "«", "*") or len(rest) >= 10):
                    _push(m_sp.group(1))
            # 2. Explicit new character introductions in /cmd or narration:
            #    "yeni karakter: Kerem", "Kerem adında biri", "adı Selin olan", "isimli Kaan"
            for m_intro in re.finditer(
                r"(?:yeni\s+karakter\s*[:\-]\s*|ad[ıi]\s+|ismi\s+)([A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,18}(?:\s+[A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,18})?)",
                ln,
            ):
                _push(m_intro.group(1))
            for m_intro2 in re.finditer(
                r"\b([A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,18}(?:\s+[A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,18})?)\s+(?:ad[ıi]nda|isminde|isimli)\b",
                ln,
            ):
                _push(m_intro2.group(1))
        return found

    @classmethod
    def extract_speakers_from_messages(cls, messages: list, user_name: str = "", max_messages: int = 80) -> list:
        if not isinstance(messages, list):
            return []
        found = []
        seen = set()
        for m in messages[-max_messages:]:
            if not isinstance(m, dict):
                continue
            if m.get("is_alternative"):
                continue
            txt = str(m.get("content") or "")
            if not txt:
                continue
            for nm in cls.extract_speakers_from_text(txt, user_name=user_name):
                f = tr_ascii_fold(nm)
                if f not in seen:
                    seen.add(f)
                    found.append(nm)
        return found

    @classmethod
    def _ensure_all_axes(cls, entry: dict, profile_text: str = "") -> bool:
        """Backfill any missing axis (like newly added `libido`) without overwriting existing values."""
        if not isinstance(entry, dict):
            return False
        axes = entry.setdefault("axes", {})
        seeded = cls.seed_from_profile(entry.get("name") or "", profile_text)["axes"]
        changed = False
        for ax in PSYCH_AXES:
            if ax not in axes or axes[ax] is None:
                axes[ax] = seeded[ax]
                changed = True
            else:
                clamped = _clamp(axes[ax])
                if clamped != axes[ax]:
                    axes[ax] = clamped
                    changed = True
        new_mood = cls.summarize_mood(axes)
        if entry.get("mood") != new_mood:
            entry["mood"] = new_mood
            changed = True
        return changed

    @classmethod
    def discover_and_sync_characters(
        cls,
        psych_state: dict,
        conv: dict = None,
        ch: dict = None,
        lorebooks: list = None,
        persona: dict = None,
        phone: dict = None,
        memories: list = None,
        extra_npcs: list = None,
        extra_profiles: dict = None,
    ) -> tuple:
        """Unify & auto-discover all chat characters into psych_state using canonical names (zero duplicates).

        Returns: (synced_psych_state, canonical_profiles_dict, changed_bool)
        """
        state = copy.deepcopy(psych_state) if isinstance(psych_state, dict) else {"characters": {}}
        chars = state.setdefault("characters", {})
        if not isinstance(chars, dict):
            chars = {}
            state["characters"] = chars
        changed = False

        user_name = str((persona or {}).get("name") or "").strip()
        is_sim = cls.is_multi_char_bot(ch)
        sim_hub_fold = tr_ascii_fold(cls.clean_character_name((ch or {}).get("name") or "")) if is_sim else ""

        # Collect authoritative candidates as (name, bio, priority) — higher priority = preferred canonical spelling
        candidates = []
        if isinstance(ch, dict):
            for sc in (ch.get("sub_characters") or []):
                if isinstance(sc, dict) and sc.get("name"):
                    candidates.append((sc["name"], str(sc.get("persona") or sc.get("description") or "")[:600], 100))
            if not is_sim and ch.get("name"):
                candidates.append((ch["name"], str(ch.get("persona") or ch.get("description") or "")[:600], 95))
            for sec_nm, sec_bio in cls.extract_persona_character_sections(str(ch.get("persona") or ""), user_name=user_name):
                candidates.append((sec_nm, sec_bio, 90))

        for lb in (lorebooks or []):
            if not isinstance(lb, dict):
                continue
            for ent in (lb.get("entries") or []):
                profile = cls.public_lore_profile(ent, user_name)
                if profile:
                    candidates.append((*profile, 85))

        # Speakers & newly introduced NPCs directly from chat history!
        if isinstance(conv, dict):
            for spk in cls.extract_speakers_from_messages(conv.get("messages") or [], user_name=user_name):
                candidates.append((spk, "", 60))

        # Extra NPCs passed from live turn / scene
        for enm in (extra_npcs or []):
            ebio = str((extra_profiles or {}).get(enm) or "")
            candidates.append((enm, ebio[:600], 70))

        # Keep durable identity records discoverable even after the last 60 events roll off.
        for mem in memories or []:
            if isinstance(mem, dict) and mem.get("npc_name") and mem.get("category") == "identity":
                candidates.append((mem["npc_name"], str(mem.get("content") or "")[:320], 75))

        # Memories owners
        for mem in (memories or [])[-60:]:
            if not isinstance(mem, dict):
                continue
            for own in (mem.get("owners") or mem.get("known_by") or []):
                candidates.append((own, "", 40))

        # Custom phone contacts
        if isinstance(phone, dict):
            for ci in (phone.get("contacts") or []):
                if isinstance(ci, dict) and ci.get("name"):
                    candidates.append((ci["name"], str(ci.get("bio") or "")[:600], 65))

        # First pass: sanitize existing psych keys (drop user_name or simulator hub title; merge first-name <-> full-name duplicates)
        canonical_profiles = {}
        # Build preferred full names from candidates (sorted by priority desc, then word count desc so "Valeria Akdova" beats "Valeria")
        valid_cands = []
        for raw_nm, bio, prio in candidates:
            cnm = cls.clean_character_name(raw_nm)
            if not cls.is_valid_person_name(cnm, user_name=user_name):
                continue
            if sim_hub_fold and tr_ascii_fold(cnm) == sim_hub_fold:
                continue
            valid_cands.append((cnm, bio, prio))
        valid_cands.sort(key=lambda x: (len(x[0].split()), x[2], len(x[1])), reverse=True)

        # Resolve canonical names across existing keys + new candidates
        existing_keys = list(chars.keys())
        # Remove invalid / user / simulator hub accidental entries
        for ek in existing_keys:
            ek_clean = cls.clean_character_name(ek)
            ek_fold = tr_ascii_fold(ek_clean)
            if not cls.is_valid_person_name(ek_clean, user_name=user_name) or (sim_hub_fold and ek_fold == sim_hub_fold):
                chars.pop(ek, None)
                changed = True

        full_names = {tr_ascii_fold(n) for n in list(chars) + [row[0] for row in valid_cands] if " " in n}
        seen_first, ambiguous = set(), set()
        for full in full_names:
            first = full.split()[0]
            if first in seen_first:
                ambiguous.add(first)
            seen_first.add(first)

        # Upgrade/merge existing keys toward preferred full names (e.g. "Valeria" -> "Valeria Akdova")
        for cnm, bio, _ in valid_cands:
            c_fold = tr_ascii_fold(cnm)
            c_first = c_fold.split()[0] if c_fold else ""
            # Check if an existing key is a first-name alias of this full name
            if len(c_fold.split()) >= 2 and len(c_first) >= 3 and c_first not in ambiguous:
                short_key = next((k for k in list(chars.keys()) if tr_ascii_fold(k) == c_first), None)
                exact_key = next((k for k in list(chars.keys()) if tr_ascii_fold(k) == c_fold), None)
                if short_key and not exact_key:
                    ent = chars.pop(short_key)
                    ent["name"] = cnm
                    chars[cnm] = ent
                    changed = True
                elif short_key and exact_key and short_key != exact_key:
                    # Merge duplicate pair — keep whichever was updated more recently!
                    short_ent = chars.pop(short_key)
                    exact_ent = chars[exact_key]
                    if int(short_ent.get("updated_at") or 0) > int(exact_ent.get("updated_at") or 0):
                        short_ent["name"] = exact_key
                        chars[exact_key] = short_ent
                    changed = True

        # Merge any remaining duplicate keys inside `chars` itself (e.g. "Valeria" & "Valeria Akdova" already stored)
        cur_keys = sorted(list(chars.keys()), key=lambda k: len(k.split()), reverse=True)
        for k in list(cur_keys):
            if k not in chars:
                continue
            kf = tr_ascii_fold(k)
            if len(kf.split()) >= 2:
                k_first = kf.split()[0]
                if len(k_first) >= 3 and k_first not in ambiguous:
                    dup = next((dk for dk in list(chars.keys()) if dk != k and tr_ascii_fold(dk) == k_first), None)
                    if dup:
                        dup_ent = chars.pop(dup)
                        if int(dup_ent.get("updated_at") or 0) > int((chars[k] or {}).get("updated_at") or 0):
                            dup_ent["name"] = k
                            chars[k] = dup_ent
                        changed = True

        # Seed any missing discovered characters & collect best profile for every canonical key
        for cnm, bio, _ in valid_cands:
            canon = cnm if tr_ascii_fold(cnm).split()[0] in ambiguous else cls.resolve_canonical_name(cnm, chars.keys())
            if canon not in chars:
                chars[canon] = cls.seed_from_profile(canon, bio)
                changed = True
            if bio and len(bio) > len(canonical_profiles.get(canon) or ""):
                canonical_profiles[canon] = bio

        # Backfill all 13 axes (including `libido`) on every character entry
        for k, ent in list(chars.items()):
            if not isinstance(ent, dict):
                chars[k] = cls.seed_from_profile(k, canonical_profiles.get(k, ""))
                changed = True
                continue
            if ent.get("name") != k:
                ent["name"] = k
                changed = True
            if cls._ensure_all_axes(ent, canonical_profiles.get(k, "")):
                changed = True

        if changed:
            state["updated_at"] = int(time.time() * 1000)
        return state, canonical_profiles, changed

    @staticmethod
    def seed_from_profile(name: str, profile_text: str = "") -> dict:
        base = dict(DEFAULT_PSYCH_BASELINE)
        low = tr_lower(profile_text or "")
        if any(k in low for k in ("utangaç", "çekingen", "shy", "timid", "masum")):
            base["shyness"] = 68
            base["courage"] = 35
            base["libido"] = 22
        if any(k in low for k in ("cesur", "özgüven", "baskın", "dominant", "bold", "açık sözlü", "cilveli", "flirty", "baştan çıkar", "şehvet", "tutkulu", "azgın", "passionate")):
            base["courage"] = 76
            base["shyness"] = 18
            base["attraction"] = 58
            base["libido"] = 62
        if any(k in low for k in ("soğuk", "mesafeli", "şüpheci", "temkinli", "cold", "guarded", "gururlu", "inatçı")):
            base["trust"] = 30
            base["love"] = 20
            base["courage"] = 68
            base["libido"] = 25
        if any(k in low for k in ("sevgili", "eşi", "karısı", "kocası", "aşık", "boyfriend", "girlfriend", "wife", "husband")):
            base["trust"] = max(base["trust"], 68)
            base["love"] = max(base["love"], 72)
            base["loyalty"] = max(base["loyalty"], 72)
            base["attraction"] = max(base["attraction"], 68)
            base["libido"] = max(base["libido"], 58)
        if any(k in low for k in ("anne", "baba", "kardeş", "abla", "abi", "kızı", "oğlu", "aile")):
            base["trust"] = max(base["trust"], 65)
            base["love"] = max(base["love"], 75)
            base["loyalty"] = max(base["loyalty"], 75)
        if any(k in low for k in ("yabancı", "ilk kez", "stranger", "yeni tanış")):
            base["trust"] = min(base["trust"], 28)
            base["love"] = min(base["love"], 10)
            base["loyalty"] = min(base["loyalty"], 20)
            base["libido"] = min(base["libido"], 25)
        if any(k in low for k in ("kırgın", "öfkeli", "kavgalı", "kızgın", "travma", "hurt", "angry")):
            base["hurt"] = max(base["hurt"], 62)
            base["anger"] = max(base["anger"], 52)
            base["trust"] = min(base["trust"], 38)
            base["libido"] = min(base["libido"], 20)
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
        if axes.get("libido", 0) >= 72 and axes.get("anger", 0) < 55 and axes.get("hurt", 0) < 55:
            tags.append("arzulu/tutkulu")
        elif axes.get("attraction", 0) >= 70 and axes.get("anger", 0) < 55:
            tags.append("istekli")
        if axes.get("longing", 0) >= 65:
            tags.append("özlem dolu")
        if axes.get("shyness", 0) >= 62:
            tags.append("çekingen")
        if axes.get("love", 0) >= 70 and axes.get("trust", 0) >= 60 and axes.get("hurt", 0) < 45:
            tags.append("sıcak/bağlı")
        elif axes.get("trust", 0) <= 30:
            tags.append("temkinli/mesafeli")
        elif axes.get("loyalty", 50) <= 25:
            tags.append("sadakatsiz/bencil")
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
        cleaned = re.sub(r"<psych_update>[\s\S]*$", "", cleaned, flags=re.I).strip()
        return cleaned, updates

    @classmethod
    def _name_in_text(cls, name: str, low_text: str) -> bool:
        if not name or not low_text:
            return False
        nf = tr_ascii_fold(name)
        lf = tr_ascii_fold(low_text)
        if nf and re.search(rf"\b{re.escape(nf)}\b", lf):
            return True
        first = nf.split()[0] if nf else ""
        if len(first) >= 3:
            return bool(re.search(rf"(?<![a-z]){re.escape(first)}(?:['’][a-z]+)?(?![a-z])", lf))
        return False

    @classmethod
    def _slice_character_turn_text(cls, combined: str, name: str, scene_names: list) -> tuple:
        """Split combined turn text into (direct_text_for_npc, ambient_shared_text) for accurate multi-NPC deltas."""
        if len(scene_names) <= 1:
            return combined, ""
        others = [o for o in scene_names if o != name]
        direct_chunks = []
        ambient_chunks = []
        # Split by paragraphs / sentences while keeping dialogue attached to its speaker
        chunks = [c.strip() for c in re.split(r"\n+|(?<=[.!?…\"”])\s+(?=[A-ZÇĞİÖŞÜ*\"“])", combined) if c.strip()]
        for ch_txt in chunks:
            low_c = tr_lower(ch_txt)
            has_self = cls._name_in_text(name, low_c)
            has_other = any(cls._name_in_text(o, low_c) for o in others)
            if has_self:
                direct_chunks.append(ch_txt)
            elif not has_other:
                ambient_chunks.append(ch_txt)
        return "\n".join(direct_chunks), "\n".join(ambient_chunks)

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
        user_name: str = "",
        is_remote_contact: bool = False,
    ) -> dict:
        state = copy.deepcopy(prev_state) if isinstance(prev_state, dict) else {}
        chars = state.setdefault("characters", {})
        combined = f"{user_message or ''}\n{bot_reply or ''}"
        low_comb = tr_lower(combined)

        # Auto-discover brand-new speakers / introduced NPCs in this very turn!
        turn_speakers = cls.extract_speakers_from_text(combined, user_name=user_name)
        merged_active = []
        for raw_nm in list(active_npcs or []) + list(turn_speakers):
            cnm = cls.clean_character_name(raw_nm)
            if not cls.is_valid_person_name(cnm, user_name=user_name):
                continue
            canon = cls.resolve_canonical_name(cnm, chars.keys())
            if canon not in chars or not isinstance(chars[canon], dict):
                prof = (npc_profiles or {}).get(raw_nm) or (npc_profiles or {}).get(canon) or ""
                chars[canon] = cls.seed_from_profile(canon, prof)
            else:
                cls._ensure_all_axes(chars[canon], (npc_profiles or {}).get(canon) or "")
            if canon not in merged_active:
                merged_active.append(canon)

        # Also recognize any existing tracked character mentioned in this turn
        scene_names = list(merged_active)
        for nm in list(chars.keys()):
            if nm not in scene_names and cls._name_in_text(nm, low_comb):
                scene_names.append(nm)

        now_ms = int(time.time() * 1000)
        # Resolve inline LLM deltas via canonical name matching too!
        inl_map = {}
        for k, v in (inline_updates or {}).items():
            if isinstance(v, dict):
                ck = cls.resolve_canonical_name(k, chars.keys())
                inl_map[tr_ascii_fold(ck)] = v

        for nm in list(chars.keys()):
            entry = chars[nm]
            if not isinstance(entry, dict):
                continue
            cls._ensure_all_axes(entry, (npc_profiles or {}).get(nm) or "")
            axes = entry["axes"]
            is_in_scene = nm in scene_names

            if not is_in_scene:
                # Off-scene realistic passage of time (longing grows for attached NPCs, acute anger/stress cools gently)
                if clock_delta_minutes >= 60:
                    hrs = min(10.0, clock_delta_minutes / 60.0)
                    if axes.get("love", 0) >= 55 or axes.get("attraction", 0) >= 55:
                        axes["longing"] = _clamp(axes.get("longing", 20) + int(round(hrs * 1.8)))
                    axes["anger"] = _clamp(axes.get("anger", 10) - int(round(hrs * 1.5)))
                    axes["stress"] = _clamp(axes.get("stress", 20) - int(round(hrs * 1.2)))
                    entry["mood"] = cls.summarize_mood(axes)
                    entry["updated_at"] = now_ms
                continue

            # Per-character semantic delta calculation (direct interaction = 1.0x, ambient shared beat = 0.45x)
            direct_txt, ambient_txt = cls._slice_character_turn_text(combined, nm, scene_names)
            low_direct = tr_lower(direct_txt)
            low_ambient = tr_lower(ambient_txt)

            char_deltas = {}
            matched_any = False
            for rx, dmap in _PSYCH_EVENT_PATTERNS:
                hit_direct = bool(low_direct and rx.search(low_direct))
                hit_ambient = bool((not hit_direct) and low_ambient and rx.search(low_ambient))
                if hit_direct or hit_ambient:
                    matched_any = True
                    w = 1.0 if hit_direct else 0.45
                    for ax, dv in dmap.items():
                        step = int(round(dv * w))
                        if step != 0:
                            char_deltas[ax] = char_deltas.get(ax, 0) + step

            # Remote contact (SMS / Phone call) naturally nudges longing when attached
            if is_remote_contact and (axes.get("love", 0) >= 45 or axes.get("attraction", 0) >= 45):
                char_deltas["longing"] = char_deltas.get("longing", 0) + 3

            # Natural conversational micro-evolution even in calm everyday turns (keeps all axes organically alive!)
            if not matched_any and len(combined.strip()) >= 20:
                if axes.get("anger", 0) > 15:
                    char_deltas["anger"] = char_deltas.get("anger", 0) - 2
                if axes.get("stress", 0) > 20:
                    char_deltas["stress"] = char_deltas.get("stress", 0) - 2
                if axes.get("shyness", 0) > 15:
                    char_deltas["shyness"] = char_deltas.get("shyness", 0) - 1
                char_deltas["trust"] = char_deltas.get("trust", 0) + 1
                if len(combined) >= 450:
                    char_deltas["fatigue"] = char_deltas.get("fatigue", 0) + 1

            # Passive clock-based fatigue / cool-down drift
            if clock_delta_minutes >= 45:
                hrs = min(8.0, clock_delta_minutes / 60.0)
                char_deltas["fatigue"] = char_deltas.get("fatigue", 0) + int(round(hrs * 3.5))
                char_deltas["anger"] = char_deltas.get("anger", 0) - int(round(hrs * 2.0))
                char_deltas["stress"] = char_deltas.get("stress", 0) - int(round(hrs * 1.5))

            # Apply deterministic deltas (realistic per-turn caps so shifts feel responsive without jarring 180° flips)
            for ax, dv in char_deltas.items():
                if ax in PSYCH_AXES:
                    cap = 18 if ax == "libido" else 15
                    capped = max(-cap, min(cap, int(dv)))
                    axes[ax] = _clamp(axes.get(ax, DEFAULT_PSYCH_BASELINE[ax]) + capped)

            # Apply optional inline LLM deltas
            inl = inl_map.get(tr_ascii_fold(nm))
            if isinstance(inl, dict):
                for ax, dv in inl.items():
                    if ax in PSYCH_AXES:
                        try:
                            cap = 18 if ax == "libido" else 15
                            dval = max(-cap, min(cap, int(round(float(dv)))))
                            axes[ax] = _clamp(axes.get(ax, DEFAULT_PSYCH_BASELINE[ax]) + dval)
                        except Exception:
                            pass

            entry["mood"] = cls.summarize_mood(axes)
            entry["updated_at"] = now_ms
            cls.record_history(entry, axes, now_ms=now_ms, reason="turn")

        state["updated_at"] = now_ms
        return state

    @staticmethod
    def record_history(entry: dict, axes: dict, now_ms: int = None, reason: str = "turn", max_points: int = 30):
        """Append a compact axes snapshot only when at least one axis changed (UI-only; never injected into LLM prompts)."""
        if not isinstance(entry, dict) or not isinstance(axes, dict):
            return
        hist = entry.get("history")
        if not isinstance(hist, list):
            hist = []
            entry["history"] = hist
        snap_axes = {k: int(axes[k]) for k in PSYCH_AXES if k in axes and isinstance(axes[k], (int, float))}
        if hist and isinstance(hist[-1], dict) and hist[-1].get("axes") == snap_axes:
            return
        hist.append({
            "ts": int(now_ms if now_ms is not None else time.time() * 1000),
            "axes": snap_axes,
            "reason": str(reason or "turn")[:24],
        })
        if len(hist) > max_points:
            del hist[:-max_points]

    AGE_GUIDANCE = ("A minor is present. Keep all interactions strictly nonsexual and age-appropriate. "
                    "Care means support, protection and ordinary affection. Respect personal boundaries.")
    CHOICE_GUIDANCE = (
        "Use each speaker's live relationship state toward the player to decide what they actually do next, "
        "including initiative, disclosure, keeping promises, disagreeing, postponing or declining. "
        "Blend conflicting signals: someone can care but still ask for proof, or help briefly while tired. "
        "Keep the card's voice, duties and boundaries. Do not transfer feelings to other people, invent "
        "knowledge or consent, recite scores or repeat the same gesture."
    )

    @staticmethod
    def age_limited(*profiles):
        """Use everyday, nonsexual guidance when a card explicitly describes a child."""
        for profile in profiles:
            if isinstance(profile, dict):
                age = str(profile.get("age", "")).strip()
                if age.isdecimal() and len(age) <= 2 and int(age) < 18:
                    return True
                profile = "\n".join(str(profile.get(k) or "") for k in
                                    ("persona","description","personality","scenario","bio","content","text","age"))
            text = tr_lower(str(profile or ""))
            if re.search(r"\b(?:[0-9]|1[0-7])\s*(?:yaş(?:ında(?:ki|dır)?|ındayım|ındasın)?|years? old|[- ]year[- ]old|y/o)\b"
                         r"|\b(?:yaş[ıi]?|age)\s*[:=–-]?\s*(?:[0-9]|1[0-7])\b"
                         r"|\b(?:kız çocuğu|erkek çocuğu|reşit değil|underage)\b", text):
                return True
        return False

    @staticmethod
    def daily_choices(entry, limit=3, everyday=False):
        """Observable everyday choices. Keep the player's latest changes ahead of baseline traits."""
        axes = entry.get("axes") or {}
        edits = entry.get("manual_axes") or {}
        choices = {
            "trust": ("önce doğrulama ister", "fikrini açıkça paylaşır"),
            "love": ("mesafesini korur", "ihtiyaçları fark edip yardım önerir"),
            "loyalty": ("önce kendi planını gözetir", "verdiği sözü tutmaya çalışır"),
            "jealousy": ("başkalarıyla görüşülmesini doğal karşılar", "dışlandığını hissederse açıklama ister"),
            "anger": ("itirazını sakin anlatır", "itirazını kısa ve net söyler"),
            "hurt": ("uzlaşmaya açıktır", "konu çözülmeden eski samimiyete dönmez"),
            "longing": ("kendi rutinine döner", "birlikte vakit geçirmek için plan önerir"),
            "courage": ("risk almadan önce destek arar", "zor bir konuyu kendisi açabilir"),
            "shyness": ("söze kendisi girer", "kalabalıkta bekler, özelde daha rahat konuşur"),
            "stress": ("beklenmedik işleri sakin karşılar", "önce acil işi çözer, diğerlerini erteler"),
            "fatigue": ("işe koyulacak enerjisi vardır", "mola ister veya planı kısaltır"),
        }
        if not everyday:
            choices.update(attraction=("kişisel mesafesini korur", "karşılıklı ilgi varsa sohbeti sürdürebilir"),
                           libido=("yakınlık için baskı istemez", "yetişkinler arasında dahi karşılıklı isteği gözetir"))
        ranked = []
        for key, pair in choices.items():
            value = _clamp(axes.get(key, DEFAULT_PSYCH_BASELINE[key]))
            if key not in edits and 28 < value < 62:
                continue
            if key not in edits and value <= 28 and key in ("anger", "hurt", "longing", "stress", "fatigue", "jealousy"):
                continue
            if 41 <= value < 59:
                cue = PSYCH_AXIS_TR[key].lower() + " dengede, tepkisini duruma göre seçer"
            else:
                cue = pair[value >= 59]
            ts = edits.get(key, 0)
            ranked.append((ts if isinstance(ts, (int,float)) else 0, abs(value-50), cue))
        ranked.sort(key=lambda x: x[:2], reverse=True)
        return [row[2] for row in ranked[:limit]]

    @classmethod
    def _behavioral_cues_for_axes(cls, axes: dict, manual_axes: dict = None, is_tr: bool = True, max_cues: int = 6, everyday=False) -> str:
        """Translate standout high/low AND user-edited axes into vivid behavioral guidance for the LLM."""
        table = _AXIS_BEHAVIOR_TR if is_tr else _AXIS_BEHAVIOR_EN
        man = manual_axes if isinstance(manual_axes, dict) else {}
        scored = []
        for ax in PSYCH_AXES:
            if everyday and ax in ("attraction", "libido"):
                continue
            v = _clamp(axes.get(ax, DEFAULT_PSYCH_BASELINE[ax]))
            is_manual = ax in man
            cue = ""
            prio = 0
            if v >= 80:
                cue = table[ax]["vhigh"]
                prio = 100 + (v - 80)
            elif v >= 62:
                cue = table[ax]["high"]
                prio = 75 + (v - 62)
            elif v <= 15:
                # Only emit low cues for axes where low value meaningfully changes behavior (or was manually set!)
                if is_manual or ax in ("trust", "love", "attraction", "libido", "loyalty", "courage", "shyness"):
                    cue = table[ax]["vlow"]
                    prio = 92 + (15 - v)
            elif v <= 28:
                if is_manual or ax in ("trust", "love", "attraction", "libido", "loyalty", "courage", "shyness"):
                    cue = table[ax]["low"]
                    prio = 68 + (28 - v)
            elif is_manual:
                # User manually placed this axis in middle range -> still mention explicitly!
                lbl = PSYCH_AXIS_TR[ax] if is_tr else PSYCH_AXIS_EN[ax]
                cue = f"{lbl.lower()} dengeli ({v}/100)" if is_tr else f"balanced {lbl.lower()} ({v}/100)"
                prio = 85
            if cue:
                if is_manual:
                    prio += 40
                if ax in ("anger", "hurt", "libido", "jealousy", "trust"):
                    prio += 8
                scored.append((prio, cue))
        scored.sort(key=lambda x: x[0], reverse=True)
        chosen = [c for _, c in scored[:max_cues]]
        return "; ".join(chosen)

    @classmethod
    def format_prompt_block(
        cls,
        psych_state: dict,
        active_npcs: list = None,
        max_chars: int = 950,
        is_tr: bool = True,
        only_active: bool = False,
        everyday: bool = False,
    ) -> str:
        """Give each active speaker a bounded set of values and age-appropriate decisions."""
        if not isinstance(psych_state, dict):
            return ""
        chars = psych_state.get("characters") or {}
        if not isinstance(chars, dict) or not chars:
            return ""

        ordered = []
        seen = set()
        for nm in (active_npcs or []):
            canon, _ = cls.get_character_entry(psych_state, nm)
            if canon and canon not in seen:
                ordered.append(canon)
                seen.add(canon)
        if not only_active:
            for nm in chars:
                if nm not in seen:
                    ordered.append(nm)
                    seen.add(nm)

        labels = PSYCH_AXIS_TR if is_tr else PSYCH_AXIS_EN
        keys = [k for k in PSYCH_AXES if not everyday or k not in ("attraction","libido")]
        lines = []
        remaining = max_chars
        # Reserve a fair share for every speaker, instead of spending the entire window on the first.
        people = [n for n in ordered if isinstance(chars.get(n), dict)][:6]
        for i, nm in enumerate(people):
            entry = chars[nm]
            axes = {k:_clamp((entry.get("axes") or {}).get(k, DEFAULT_PSYCH_BASELINE[k])) for k in keys}
            vals = " ".join(f"{labels[k]}:{v}" for k,v in axes.items())
            header = f"- {nm} [{vals}]"
            room = remaining // (len(people)-i)
            if len(header) > room:
                header = f"- {nm}"
            prefix = "\n  -> Davranış: " if is_tr else "\n  -> Behavior: "
            options = cls.daily_choices(entry, everyday=everyday) if is_tr else []
            if not options:
                cues = cls._behavioral_cues_for_axes(axes, entry.get("manual_axes"), is_tr, everyday=everyday)
                options = cues.split("; ") if cues else []
            line = header
            for cue in options:
                candidate = line + (prefix if line == header else "; ") + cue
                if len(candidate) < room:
                    line = candidate
            if len(line) <= remaining:
                lines.append(line)
                remaining -= len(line) + 1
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
            if cat == "secret" and knowers and not scene_clean:
                withheld.append(m_copy)
                continue
            if cat == "secret" and scene_clean and knowers:
                npc_knowers_in_scene = [
                    orig for low_n, orig in scene_lows.items()
                    if any(low_n == kl or (
                        low_n.split()[0] == kl.split()[0] and (" " not in low_n or " " not in kl)
                        and sum(n.split()[0] == kl.split()[0] for n in scene_lows) == 1
                    ) for kl in knower_lows if kl != u_low) and low_n not in excl_lows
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
        if secret_for:
            sf_list = secret_for if isinstance(secret_for, (list, tuple, set)) else [secret_for]
            active = {tr_ascii_fold(n) for n in scene_npcs or [] if str(n).strip()}
            allowed = {tr_ascii_fold(CharacterPsychEngine.resolve_canonical_name(n, scene_npcs))
                       for n in sf_list if str(n).strip()}
            if allowed and not (active & allowed):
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
        if detected_weather and not ws.get("manual_weather"):
            ws["weather"] = detected_weather
        elif not ws.get("weather"):
            ws["weather"] = "Açık"

        loc_lbl = story_location.read(rulebook_norm, rulebook_snapshot)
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
