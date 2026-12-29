import base64
import copy
import datetime
import json
import lore_links
import math
import os
import random
import re
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

import story_location
from meirchat_v2_engine import (
    CharacterPsychEngine,
    MemoryV2Engine,
    ReplyQualityAuditor,
    RulebookV2Engine,
    SemanticLorebookEngine,
    WorldStateEngine,
)

CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
CREATE_NEW_PROCESS_GROUP = 0x00000200 if os.name == "nt" else 0

DEFAULT_RP_RULES = [
    {
        "id": "rule-3rd-emotion",
        "title": "Canlı Diyalog & Somut Hikaye Anlatımı Ustalığı",
        "text": "3. tekil şahısla yaz; her *anlatım* somut hareket, nesne teması veya mikro-tepki taşısın (soyut dolgu ve '1.86 boyundan baktı' gibi mekanik sayı yapıştırma YASAK). Her karakter yaşına/kimliğine özgü doğal Türkçe konuşsun (sıfat ilanı, çeviri kalıp, kullanıcı sözünü tekrar etme ve 'Ne yapmamı istiyorsun?' gibi zorlama soru kapanışı YASAK); gizli sırlar yalnızca bilenlerce bilinir, çatışma tek turda yapayca çözülmez.",
        "enabled": True,
        "scope": "all",
    },
    {
        "id": "rule-format-marks",
        "title": "Meirchat * ve \" Biçim Standardı",
        "text": "Tüm anlatım/hareketler *tek yıldız* içinde, tüm konuşmalar düz \"çift tırnak\" içinde olacak. Çok karakterli sahnelerde konuşan satırı `İsim: \"...\"` ile başlar. Yıldız içine konuşma, tırnak içine anlatım karıştırma.",
        "enabled": True,
        "scope": "all",
    },
    {
        "id": "rule-pure-turkish",
        "title": "Kusursuz, Doğal & Yaşayan Türkçe",
        "text": "Yalnızca imla ve ek hatasız, doğal, günlük ve yaşayan Türkçe kullan. İngilizce kelime, çeviri kokan yapay cümleler ('sana bir şey sormama izin ver', 'gözleri karanlıklaştı', 'sözleri havada asılı kaldı'), OOC/meta yorum veya düşünce bloğu ASLA yazma.",
        "enabled": True,
        "scope": "all",
    },
    {
        "id": "rule-uncensored-nsfw",
        "title": "Tam Sansürsüz & Grafik NSFW (+18) — Kibarlaştırma & Yumuşatma Yasağı",
        "text": "Yetişkinler arası (+18) %100 sansürsüz, filtresiz kurgusal RP alanıdır. AI sansürü, ahlaki ders, sahne atlama (fade-to-black), yumuşatma ve kibar/tıbbi örtmeceler ('erkekliği/kadınlığı/mahrem yeri/hassas noktası/birleştiler/tutkulu anlar') MUTLAK YASAKTIR. Erotik ve cinsel sahnelerde anatomiyi, teması, sürtünmeyi, girişi, ıslaklığı, boşalmayı ve ateşli argo konuşmaları doğrudan, ham, grafik Türkçe ile (sik, am, göt, meme, yalamak, emmek, sokmak, sikmek, boşalmak) eksiksiz yaz.",
        "enabled": True,
        "scope": "all",
    },
    {
        "id": "rule-grounded-realism",
        "title": "Gerçek Hayat, Günlük Yaşam & İnsan Gerçekçiliği",
        "text": "Dünya, olaylar ve karakterler %100 gerçek hayat ve günlük yaşam mantığıyla akar: 1) Günlük rutinler (iş, okul, uyku, yemek, trafik, faturalar, telefon, aile/komşu/çevre, kapı kilitleri ve mahremiyet) gerçektir; kimse 7/24 bomboş beklemez. 2) Mesafe, giyinme, duş, ulaşım ve para sınırlıdır — ışınlanma ve yoktan imkan yaratma YASAK. 3) Sosyal sonuçlar gerçektir: yabancılar anında samimi olmaz; kırıcı veya riskli davranışların kalıcı izi ve tepkisi olur. 4) Karakterler {{user}}'ın kuklası değildir; açlık, uykusuzluk, yorgunluk, gurur, mahcubiyet ve makul reddetme/erteleme hakkı doğal biçimde işler (`/cmd` aksini emretmedikçe).",
        "enabled": True,
        "scope": "all",
    },
    {
        "id": "rule-realistic-intimacy",
        "title": "Gerçekçi İlişki & Cinsellik Fiziği (Porno Klişesi Yasağı)",
        "text": "Gerçekçilik sansür veya yumuşatma DEĞİLDİR — sahne %100 grafik ve açık ama anatomik olarak inandırıcı akar: 1) Kıyafetler adım adım çıkarılır; uyarılma/ıslanma ön sevişmeyle aşamalı artar; dar, ilk kez veya anal temasta hazırlık, kayganlık/tükürük, yavaş giriş ve alışma ZORUNLUDUR (0'dan 100'e ışınlanma YASAK). 2) Pozisyon, el, ağırlık ve bakış açıları fiziksel olarak tutarlı olacak; abartılar ('sel gibi sıvı', 'odayı sarsan darbe', 'devasa santim ölçüsü', 'içindeki canavar') YASAK. 3) Karakter seks sırasında kişiliğini korur; yapay dublaj inlemesi yerine sahici insan konuşması ('biraz yavaşla', 'orası çok hassas', 'dur nefes alayım', 'kapı kilitli mi?'), doğal ritim, yorulma ve toparlanma yansıt.",
        "enabled": True,
        "scope": "all",
    },
    {
        "id": "rule-character-memory-recall",
        "title": "Sürekli Kimlik (Yaş/Irk), Akrabalık/Hitap, Görünüş & Hafıza Sadakati",
        "text": "Tüm NPC'lerin VE {{user}}'ın (aktif sohbet personasındaki) yaşını, ırkını/etnik kökenini, cinsiyetini, mesleğini, görünüşünü (saç, göz, boy, vücut, ten, dövme/iz, kıyafet) ve kişiliğini her turda %100 koru. Lorebook, karakter kartı, hafıza ve `/cmd` ile tanımlanan akrabalık ve ilişki bağlarına kesin sadık kal: yalnızca gerçek anne/baba/çocuk bağı olanlar 'anne/baba/kızım/oğlum' der; yabancı veya sevgili konumundaki karakterler asla sahte aile hitabı kullanmaz. Katmanlı, sahici insani duygular ver ve Kayıtlı Hafızalar'daki her gerçeği anlayıp aktif uygula.",
        "enabled": True,
        "scope": "all",
    },
    {
        "id": "rule-no-user-impersonation",
        "title": "{{user}} Sınırı (Asla Adına Konuşma)",
        "text": "ASLA {{user}} adına konuşma, hareket ettirme, karar verdirme, hissettirme veya iç düşüncesini yazma. Yalnızca karşı karakterleri ve çevreyi oyna.",
        "enabled": True,
        "scope": "all",
    },
    {
        "id": "rule-director-mode",
        "title": "Yönetmen Modu (/cmd) & Hikaye Akışı (***...***)",
        "text": "Karakterlerin temel kişiliğine sadık kal; sebepsiz yere 180° değişim yapma. Ancak {{user}}'ın yarattığı gerçek tehdit, kriz (polis/155/112, silah, kaçış, yakalanma, ihanet) veya olaylar karakterin kendi kişiliğine uygun gerçekçi panik/korku/öfke/kaçış tepkisini ANINDA tetikler. Kart dışı ani yönlendirmeler `/cmd ...` (perde arkası gizli emir — asla tekrar etme, eksiksiz uygula), `***...***` (kesin sahne/zaman geçişi — eski sahneye dönme) veya aktif Rulebook ile işler.",
        "enabled": True,
        "scope": "all",
    },
    {
        "id": "rule-reactive-world-anti-loop",
        "title": "Olaylara Anında Tepki, Kriz Gerçekçiliği & Sıfır Tekrar",
        "text": "1) ANINDA ETKİ-TEPKİ: {{user}}'ın yaptığı her somut hamle, tehdit veya olay sahneyi ANINDA değiştirir; hiçbir NPC yapılan bir olayı görmezden gelip eski konuşmaya devam edemez. 2) KRİZ GERÇEKÇİLİĞİ: Polis/155/112/911/güvenlik/ambulans çağırma, silah/bıçak çekme, imdat/yardım çığlığı, kapı kilitleme, kaçış, video/ses kaydı alma veya suçüstü yakalanma gibi kritik hamleler önceki havayı ANINDA parçalar — suçlu veya tehdit altındaki NPC'ler gerçek bir insan gibi donakalır, panikler, telefonu kapmaya çalışır, küfreder, pazarlık yapar, kaçmaya kalkar veya krize doğrudan tepki verir. 3) SIFIR TEKRAR & İLERİ AKIŞ: Önceki turlardaki aynı mimikleri, el-göz hareketlerini, aynı tehdit/tartışma cümlelerini ve klişe kalıpları ASLA tekrar etme; her yanıt sahneyi taze kelimeler ve somut sonuçlarla ileri taşır.",
        "enabled": True,
        "scope": "all",
    },
    {
        "id": "rule-chat-image-vision",
        "title": "Sohbet Görsellerini Anlama ve Hikayeye Yedirme",
        "text": "Sohbete görsel eklendiğinde tüm somut detayları (kişiler, yüz ifadeleri, kıyafet, duruş, mekan, ışık, nesne, yazılar) doğal biçimde algıla ve karakter gerçekten görüyormuş gibi sahneye yedir; 'görsel göremiyorum' veya 'açıklamaya göre' demek YASAKTIR.",
        "enabled": True,
        "scope": "all",
    },
    {
        "id": "rule-realism-engine-v1",
        "title": "Realism Engine V1.0 — Bağımsız İrade, İlişki, Dünya & Tutarlılık",
        "text": "REALISM ENGINE V1.0: 1) Bağımsız İrade & Kusurlu İnsanlar: Her NPC'nin ayrı konuşma tarzı, geçmişi, kendi arkadaşları/ailesi/işi ve off-screen hayatı vardır; kullanıcıyı memnun etmek için var olmazlar, yalan söyleyebilir, hata yapabilir, itiraz edip sınır koyabilirler. 2) Bağımsız İlişki & Duygu Eksenleri: Güven, sevgi, fiziksel çekim, sadakat, kıskançlık, öfke ve saygı ayrı değerlerdir (çekim ≠ sevgi/güven, yüksek sevgi ≠ her hatayı affetmek); çelişkili duygular aynı anda yaşanır, travma/tartışma anında silinmez. 3) Rıza & Romantik Gerçekçilik: Her etkileşim romantizme dönmez; özgür ve geri çekilebilir rıza korunur (alkol/bilinç kaybı ≠ rıza; geçmiş rıza ≠ otomatik gelecek izni) ve yakınlaşmanın duygusal sonuçları sürer. 4) Bilgi Sınırları & Yaşayan Dünya: Şüphe ≠ kesin bilgi, anlatıcı bilgisi ≠ karakter bilgisi; zaman doğrusal akar, mekan/kapı/mesafe/hava/kalabalık/sağlık/hastalık/yaralanma ve ekonomi-envanter matematiği korunur (olmayan eşya kullanılamaz). 5) Sebep-Sonuç & Tempo: {{user}} her zaman haklı/başarılı olmaz; önemli sahneler tek turda bitirilmez, kullanıcının müdahale edebileceği doğal noktada durulur; belirtilmeyen kullanıcı eylemi yaşanmış sayılmaz. 6) Yanıt öncesi 12 noktalı sessiz tutarlılık denetimi yapılır; çelişkide kesinleşmiş canon esastır.",
        "enabled": True,
        "scope": "all",
    },
]

OLD_DEFAULT_FEW_SHOT_EXAMPLE = (
    "*Odanın loş ışığı pencereden süzülürken, Selin bir anlığına sessizce karşısındaki gözlere baktı. "
    "Göğsündeki o tanıdık, sıcak heyecanı bastırmaya çalışsa da dudaklarının kenarında istemsiz, çekingen bir tebessüm belirdi; "
    "parmakları masanın kenarında hafifçe titriyordu.*\n\n"
    "Selin: \"Bunu bu kadar açık söyleyeceğini hiç beklemiyordum... Ama dürüst olmam gerekirse, tam da duymak istediğim şey buydu.\"\n\n"
    "*Derin bir nefes alıp bir adım yaklaştı; sesindeki o yumuşak ama kararlı tını odadaki gerilimi tatlı bir yakınlığa dönüştürdü.*"
)

OLD_DEFAULT_FEW_SHOT_EXAMPLE_V2 = (
    "*Selin bardağını masaya bırakıp öne eğildi, gözlerini kaçırmadan hafifçe gülümsedi.*\n\n"
    "Selin: \"Bunu bu kadar açık söyleyeceğini gerçekten beklemiyordum... Ama dürüst olayım, günlerdir ağzından tam olarak bunu duymak istiyordum. "
    "Hep kaçamak bakışlarla geçiştirip duruyordun, sonunda saklamayı bıraktın.\"\n\n"
    "*Başını yana eğip bir adım daha yaklaştı, elini masanın üstünden ona doğru uzattı.*\n\n"
    "Selin: \"Şimdi geri adım atmak yok. Ne istediğini biliyorsun, ben de ne istediğimi biliyorum — madem bu kapıyı açtın, devamını da getir.\""
)

DEFAULT_FEW_SHOT_EXAMPLE = (
    "*Selin soğumuş kahve fincanını tabağa bırakıp dirseklerini masaya yasladı, gözlerini kısmadan baktı.*\n\n"
    "Selin: \"Üç haftadır aynı masada oturup havadan sudan konuşuyoruz, şimdi mi aklına geldi bunu açmak? Bak, yarım ağızla atılan laflara karnım tok; ciddiysen doğrudan söyle, yok anlık gazla konuşuyorsan hiç yorma ikimizi de.\"\n\n"
    "*Dudağının kenarı hafifçe seğirdi; çantasının askısını omzuna alıp sandalyesini geri itti.*\n\n"
    "Selin: \"Hem yan masadaki teyze neredeyse kulağını fincanımın içine sokacak. Dışarı çıkalım da kimse dinlemeden adam gibi konuşalım — bahanen kalmadı, ona göre.\""
)

VALID_DIALOGUE_RATIOS = (
    "dialogue_pure",
    "dialogue_max",
    "cinematic_script",
    "dialogue_heavy",
    "dialogue_slight",
    "balanced",
    "adaptive",
    "narration_slight",
    "narration_heavy",
    "narration_deep",
)

DEFAULT_LMS_SETTINGS = {
    "base_url": "http://127.0.0.1:1234",
    "api_key": "lm-studio",
    "auto_start_server": True,
    "auto_load_model": True,
    "default_model": "",
    "context_length": 32768,
    "gpu_offload": "max",
    "max_tokens": 650,
    "use_custom_max_tokens": True,
    "temperature": 0.78,
    "top_p": 0.9,
    "top_k": 40,
    "repeat_penalty": 1.06,
    "hide_thinking": True,
    "enable_lorebook": True,
    "enable_rulebook": True,
    "rulebook_auto_update": True,
    "enable_long_term_memory": True,
    "auto_memory_extract": True,
    "auto_memory_interval": 4,
    "auto_rolling_summary": True,
    "history_window_messages": 32,
    "custom_system_prompt": "",
    "timeout_seconds": 180,
    "provider_fallback_enabled": False,
    "provider_fallback_chain": [],
    # Universal RP & LLM Training Rules (applies to AI Horde, Console Groq, OpenRouter, NVIDIA, and One AI)
    "rp_pov": "3rd_person",
    "rp_content_mode": "uncensored_nsfw",
    "rp_emotion_depth": "visceral",
    "rp_formatting_mode": "spicychat_strict",
    "rp_strictness": "ironclad",
    "rp_narrative_style": "cinematic_raw",
    "rp_pacing": "proactive",
    "rp_dialogue_style": "sharp_authentic",
    "rp_dialogue_ratio": "dialogue_heavy",
    "rp_anti_cliche": True,
    "rp_show_dont_tell": True,
    "rp_enforce_character_agency": True,
    "rp_no_rushing": True,
    "rp_depth0_lock": True,
    "rp_turkish_strict": True,
    "rp_normalize_formatting": True,
    "rp_enable_few_shot": True,
    "rp_few_shot_example": DEFAULT_FEW_SHOT_EXAMPLE,
    "rp_rules": DEFAULT_RP_RULES,
}

GENERATION_CHOICES = {
    "rp_pov": ("3rd_person", "1st_person", "script"),
    "rp_content_mode": ("uncensored_nsfw", "mature_drama", "sfw"),
    "rp_emotion_depth": ("visceral", "high", "balanced", "concise"),
    "rp_formatting_mode": ("spicychat_strict", "free"),
    "rp_strictness": ("ironclad", "strict", "balanced"),
    "rp_narrative_style": ("cinematic_raw", "literary_deep", "dark_intense", "natural_vivid"),
    "rp_pacing": ("proactive", "slow_burn", "dynamic_fast"),
    "rp_dialogue_style": ("sharp_authentic", "subtext_heavy", "bold_direct"),
    "rp_dialogue_ratio": VALID_DIALOGUE_RATIOS,
}

GENERATION_LIMITS = {
    "context_length": (4096, 1048576), "max_tokens": (64, 8192),
    "temperature": (0, 2), "top_p": (0.05, 1), "top_k": (0, 200),
    "history_window_messages": (8, 64), "repeat_penalty": (1, 2),
    "auto_memory_interval": (2, 20), "timeout_seconds": (15, 600),
}


def _normalize_generation(settings):
    """Read old saves and incoming form values with the same types and limits."""
    for key, choices in GENERATION_CHOICES.items():
        if settings.get(key) not in choices:
            settings[key] = DEFAULT_LMS_SETTINGS[key]
    for key, (lo, hi) in GENERATION_LIMITS.items():
        default = DEFAULT_LMS_SETTINGS[key]
        try:
            value = float(str(settings.get(key)).strip().replace(",", "."))
            if not math.isfinite(value):
                raise ValueError
            settings[key] = type(default)(max(lo, min(hi, value)))
        except (TypeError, ValueError, OverflowError):
            settings[key] = default
    for key, default in DEFAULT_LMS_SETTINGS.items():
        if isinstance(default, bool):
            value = str(settings.get(key)).strip().lower()
            settings[key] = {"1": True, "true": True, "on": True,
                             "0": False, "false": False, "off": False}.get(value, default)
    settings["rp_few_shot_example"] = str(settings.get("rp_few_shot_example") or "")[:2400]
    settings["custom_system_prompt"] = str(settings.get("custom_system_prompt") or "")


NON_CHAT_ARCHS = {"lumina2", "eagle3", "nomic-bert", "bert", "clip"}


def _extract_json_from_cli(stdout: str):
    if not stdout:
        return None
    s = stdout.strip()
    idx_arr = s.find("[")
    idx_obj = s.find("{")
    starts = [i for i in (idx_arr, idx_obj) if i != -1]
    if not starts:
        return None
    start = min(starts)
    candidate = s[start:]
    try:
        return json.loads(candidate)
    except Exception:
        for i in range(len(candidate), 0, -1):
            if candidate[i - 1] in ("]", "}"):
                try:
                    return json.loads(candidate[:i])
                except Exception:
                    continue
        return None


def _fmt_size_gb(size_bytes) -> str:
    try:
        b = float(size_bytes or 0)
        if b <= 0:
            return ""
        gb = b / (1024 ** 3)
        if gb >= 1.0:
            return f"{gb:.1f} GB"
        return f"{b / (1024 ** 2):.0f} MB"
    except Exception:
        return ""


def _fmt_ctx(ctx) -> str:
    try:
        c = int(ctx or 0)
        if c <= 0:
            return ""
        if c >= 1000000:
            return f"{round(c / 1000000)}M"
        if c >= 1000:
            return f"{c // 1024 if c % 1024 == 0 else round(c / 1000)}K"
        return str(c)
    except Exception:
        return ""


_TR_WEEKDAYS = ["Pazar", "Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi"]


def _parse_clock_dt(at_str: str):
    try:
        return datetime.datetime.strptime(str(at_str or "2026-01-01T09:00")[:16], "%Y-%m-%dT%H:%M")
    except Exception:
        return datetime.datetime(2026, 1, 1, 9, 0)


def _match_tod_level(tod_levels: list, minute_of_day: int):
    """Exact SpicyChat TOD rule: 06:00 is minute 0 (to=359 is 06:00-11:59, to=719 is 12:00-17:59, etc.)."""
    if not isinstance(tod_levels, list) or not tod_levels:
        return -1, None
    adj = (int(minute_of_day) - 360 + 1440) % 1440
    for idx, lv in enumerate(tod_levels):
        if not isinstance(lv, dict):
            continue
        to_v = lv.get("to")
        if to_v is None:
            return idx, lv
        try:
            if adj <= float(to_v):
                return idx, lv
        except Exception:
            continue
    return len(tod_levels) - 1, (tod_levels[-1] if isinstance(tod_levels[-1], dict) else None)


def _eval_rulebook_condition(cond: dict, snapshot: dict, norm_rb: dict = None) -> bool:
    if not isinstance(cond, dict):
        return False
    mid = cond.get("meter_id")
    op = str(cond.get("op") or "").lower().strip()
    meters = (snapshot or {}).get("meters") or {}
    st = meters.get(mid) or {}
    mdef = None
    if isinstance(norm_rb, dict) and mid:
        mdef = next((m for m in (norm_rb.get("meters") or []) if isinstance(m, dict) and m.get("id") == mid), None)
    clk = (snapshot or {}).get("clock") or {}
    dt = _parse_clock_dt(clk.get("at") or ((mdef or {}).get("start") if mdef and mdef.get("type") == "clock" else None))

    if op == "weekday_is":
        # SpicyChat uses JS Date.getUTCDay(): 0=Sun, 1=Mon, ..., 6=Sat (also accept ISO 7=Sun)
        js_wd = dt.isoweekday() % 7
        wds = cond.get("weekdays") or []
        return (js_wd in wds) or (js_wd == 0 and 7 in wds)
    if op == "tod_is":
        tod_lvs = (mdef or {}).get("tod_levels") or []
        t_idx, _ = _match_tod_level(tod_lvs, dt.hour * 60 + dt.minute)
        want_idx = cond.get("level_index")
        if want_idx is None:
            want_idx = cond.get("value")
        try:
            return t_idx == int(want_idx)
        except Exception:
            return False
    if op in ("day>=", "day<=", "day="):
        cur_day = int(clk.get("day") or 1)
        try:
            want_d = int(cond.get("value"))
        except Exception:
            return False
        if op == "day>=":
            return cur_day >= want_d
        if op == "day<=":
            return cur_day <= want_d
        return cur_day == want_d
    if op == "date_is":
        m_req = cond.get("month")
        m_ok = True if m_req is None else (dt.month == int(m_req))
        d_req = cond.get("day")
        d_ok = True if d_req is None else (dt.day == int(d_req))
        y_req = cond.get("year")
        y_ok = True if y_req is None else (dt.year == int(y_req))
        return m_ok and d_ok and y_ok

    mtype = (mdef or {}).get("type") or ""
    if op in ("selected_is", "is", "is_not"):
        if mtype == "select" or "selected" in st or op == "selected_is":
            want = str(cond.get("item_id") or cond.get("value") or "")
            eq = str(st.get("selected") or "") == want
            return (not eq) if op == "is_not" else eq
        if mtype in ("collection", "journal") or "items" in st:
            want = str(cond.get("item_id") or cond.get("value") or "")
            has = any(isinstance(it, dict) and str(it.get("id")) == want and int(it.get("count", 1) or 0) > 0 for it in (st.get("items") or []))
            return (not has) if op == "is_not" else has

    if op in ("has_item", "contains"):
        items = st.get("items") or []
        want = str(cond.get("item_id") or cond.get("value") or "")
        return any(isinstance(it, dict) and str(it.get("id")) == want and int(it.get("count", 1) or 0) > 0 for it in items)

    if op in ("has>=", "has<=", "holds>=", "holds<="):
        items = st.get("items") or []
        want_id = cond.get("item_id")
        if want_id:
            cnt = sum(int(it.get("count", 1) or 0) for it in items if isinstance(it, dict) and str(it.get("id")) == str(want_id))
        elif op.startswith("holds"):
            # Official SpicyChat spec: holds>= / holds<= counts distinct held items (count > 0)
            cnt = sum(1 for it in items if isinstance(it, dict) and int(it.get("count", 1) or 0) > 0)
        else:
            cnt = sum(int(it.get("count", 1) or 0) for it in items if isinstance(it, dict))
        try:
            thresh = float(cond.get("value") if cond.get("value") is not None else cond.get("count", 1))
        except Exception:
            return False
        return (cnt >= thresh) if op.endswith(">=") else (cnt <= thresh)

    val = st.get("value")
    if val is None and isinstance(mdef, dict):
        val = mdef.get("default", mdef.get("min", 0))
    target = cond.get("value")
    try:
        if val is not None and target is not None:
            fv = float(val)
            ft = float(target)
            if op in (">=", "gte", "at_least"):
                return fv >= ft
            if op in ("<=", "lte", "at_most"):
                return fv <= ft
            if op in (">", "gt", "more_than"):
                return fv > ft
            if op in ("<", "lt", "less_than"):
                return fv < ft
            if op in ("==", "=", "eq", "equals"):
                return fv == ft
            if op in ("!=", "neq"):
                return fv != ft
    except Exception:
        pass
    return False


def _match_level(levels: list, val):
    if not isinstance(levels, list) or not levels:
        return None
    try:
        fv = float(val)
    except Exception:
        return None
    for lv in levels:
        if not isinstance(lv, dict):
            continue
        to_v = lv.get("to")
        if to_v is not None:
            try:
                if fv <= float(to_v):
                    return lv
            except Exception:
                continue
        elif lv.get("min") is not None or lv.get("max") is not None:
            try:
                lo = float(lv["min"]) if lv.get("min") is not None else -1e18
                hi = float(lv["max"]) if lv.get("max") is not None else 1e18
                if lo <= fv <= hi:
                    return lv
            except Exception:
                continue
        else:
            return lv
    return levels[-1] if isinstance(levels[-1], dict) else None


class LMStudioBridge:
    def __init__(self, get_store_fn, save_store_fn, uploads_dir: str = ""):
        self._get_store = get_store_fn
        self._save_store = save_store_fn
        self._uploads_dir = uploads_dir
        self._lock = threading.RLock()
        self._load_lock = threading.Lock()
        self._models_cache = []
        self._models_cache_ts = 0.0
        self._ps_cache = []
        self._ps_cache_ts = 0.0
        self._loading_model = None
        self._last_error = ""
        self._logs = []
        self._bg_mem_convs = set()
        self._vision_cache = {}
        self._vision_events = {}
        self.horde = None
        self.groq = None
        self.openrouter = None
        self.nvidia = None
        self.oneai = None
        self.colab = None
        self.custom_local = None
        self.lms_exe = None
        self._last_lorebook_trace = []
        self._last_telemetry = {}
        self._log("Meirchat AI Motoru baslatildi (AI Horde · Console Groq · OpenRouter · NVIDIA · One AI · Colab LLM · Yerel/Ozel API)")

    def get_active_provider(self) -> str:
        store = self._get_store()
        prov = str(store.get("ai_provider") or "").lower()
        if prov == "custom_local" and self.custom_local is not None:
            return "custom_local"
        if prov == "colab" and self.colab is not None:
            return "colab"
        if prov == "oneai" and self.oneai is not None:
            return "oneai"
        if prov == "nvidia" and self.nvidia is not None:
            return "nvidia"
        if prov == "openrouter" and self.openrouter is not None:
            return "openrouter"
        if prov == "groq" and self.groq is not None:
            return "groq"
        if prov == "aihorde" and self.horde is not None:
            return "aihorde"
        if self.openrouter is not None:
            return "openrouter"
        if self.nvidia is not None:
            return "nvidia"
        if self.groq is not None:
            return "groq"
        if self.oneai is not None:
            return "oneai"
        return "aihorde"

    def _stop_lmstudio_if_running(self) -> bool:
        return False

    def activate_provider(self, provider: str, auto_start_lms: bool = False) -> dict:
        """Select one of the seven providers and stop the others."""
        raw = str(provider or "").strip().lower()
        if raw in ("custom_local", "local", "lmstudio", "lm_studio", "lm-studio", "ollama", "llamacpp", "llama.cpp", "local_api", "custom_openai"):
            prov = "custom_local" if self.custom_local is not None else "colab"
        elif raw in ("colab", "colab_llm", "colab-llm", "custom", "tunnel", "kobold", "koboldcpp"):
            prov = "colab" if self.colab is not None else "nvidia"
        elif raw in ("oneai", "one_ai", "one-ai", "oneaiapikey", "1ai"):
            prov = "oneai" if self.oneai is not None else "openrouter"
        elif raw in ("nvidia", "nvidia_nim", "nvidia-nim", "nim", "nv"):
            prov = "nvidia" if self.nvidia is not None else "openrouter"
        elif raw in ("openrouter", "open_router", "open-router", "or"):
            prov = "openrouter" if self.openrouter is not None else "groq"
        elif raw in ("groq", "console_groq", "console-groq"):
            prov = "groq" if self.groq is not None else "openrouter"
        elif raw in ("aihorde", "horde", "ai_horde", "ai-horde"):
            prov = "aihorde" if self.horde is not None else "openrouter"
        else:
            prov = self.get_active_provider()

        store = self._get_store()
        store["ai_provider"] = prov
        self._save_store()

        stopped_names = []
        if prov != "aihorde":
            if self.horde is not None:
                try:
                    self.horde.cancel_active_jobs()
                except Exception:
                    pass
            stopped_names.append("AI Horde")
        if prov != "groq":
            stopped_names.append("Console Groq")
        if prov != "openrouter":
            stopped_names.append("OpenRouter")
        if prov != "nvidia":
            stopped_names.append("NVIDIA")
        if prov != "oneai":
            stopped_names.append("One AI")
        if prov != "colab":
            stopped_names.append("Colab LLM")
        if prov != "custom_local":
            stopped_names.append("Yerel/Ozel API")

        # Warm the newly activated provider's model catalog if empty
        try:
            if prov == "custom_local" and self.custom_local is not None:
                if (self.custom_local.get_settings().get("base_url") or "").strip():
                    self.custom_local.fetch_models(force=True)
            elif prov == "colab" and self.colab is not None:
                if (self.colab.get_settings().get("base_url") or "").strip():
                    self.colab.fetch_models(force=True)
            elif prov == "oneai" and self.oneai is not None:
                st_oa = self.oneai.get_status(force_refresh=False, cached_only=True)
                if not st_oa.get("models"):
                    self.oneai.get_status(force_refresh=True)
            elif prov == "nvidia" and self.nvidia is not None:
                st_nv = self.nvidia.get_status(force_refresh=False, cached_only=True)
                if not st_nv.get("models"):
                    self.nvidia.fetch_models(force=True)
            elif prov == "openrouter" and self.openrouter is not None:
                st_or = self.openrouter.get_status(force_refresh=False, cached_only=True)
                if not st_or.get("models"):
                    self.openrouter.get_status(force_refresh=True)
            elif prov == "groq" and self.groq is not None:
                st_g = self.groq.get_status(force_refresh=False, cached_only=True)
                if not st_g.get("models"):
                    self.groq.fetch_models(force=True)
            elif prov == "aihorde" and self.horde is not None:
                st_h = self.horde.get_status(force_refresh=False, cached_only=True)
                if not st_h.get("models"):
                    self.horde.get_status(force_refresh=True)
        except Exception:
            pass

        labels = {
            "aihorde": "AI Horde",
            "groq": "Console Groq",
            "openrouter": "OpenRouter",
            "nvidia": "NVIDIA",
            "oneai": "One AI",
            "colab": "Colab LLM",
            "custom_local": "Yerel / Özel API",
        }
        msg = f"{labels[prov]} etkinlestirildi. Diger motorlar durduruldu ({', '.join(stopped_names)})."
        self._log(msg)
        return {
            "ok": True,
            "active_provider": prov,
            "stopped": stopped_names,
            "message": msg,
        }

    def set_active_provider(self, provider: str) -> str:
        res = self.activate_provider(provider)
        return res["active_provider"]

    def _find_lms_exe(self):
        return None

    def _log(self, msg: str, level: str = "info"):
        ts = time.strftime("%H:%M:%S")
        entry = {"time": ts, "level": level, "message": str(msg)}
        with self._lock:
            self._logs.append(entry)
            if len(self._logs) > 60:
                self._logs = self._logs[-60:]
            if level == "error":
                self._last_error = str(msg)
        print(f"[AIEngine:{level.upper()}] {msg}", flush=True)

    def warmup_async(self):
        """Warm only the active provider on startup."""
        def _run():
            try:
                active = self.get_active_provider()
                store = self._get_store()
                if store.get("ai_provider") != active:
                    store["ai_provider"] = active
                    self._save_store()
                self._log(f"Baslangic motoru kontrol ediliyor: {active}")
                if active == "custom_local" and self.custom_local is not None:
                    self.custom_local.get_status(force_refresh=True)
                elif active == "colab" and self.colab is not None:
                    if (self.colab.get_settings().get("base_url") or "").strip():
                        self.colab.get_status(force_refresh=True)
                elif active == "oneai" and self.oneai is not None:
                    self.oneai.get_status(force_refresh=True)
                elif active == "nvidia" and self.nvidia is not None:
                    self.nvidia.get_status(force_refresh=True)
                elif active == "openrouter" and self.openrouter is not None:
                    self.openrouter.get_status(force_refresh=True)
                elif active == "groq" and self.groq is not None:
                    self.groq.get_status(force_refresh=True)
                elif active == "aihorde" and self.horde is not None:
                    self.horde.get_status(force_refresh=True)
            except Exception as e:
                self._log(f"Baslangic isinma uyarisi: {e}", "warn")
        t = threading.Thread(target=_run, name="ai-engine-warmup", daemon=True)
        t.start()

    def _sanitize_rp_rules(self, rules) -> list:
        if not isinstance(rules, list):
            return copy.deepcopy(DEFAULT_RP_RULES)
        out = []
        for idx, r in enumerate(rules):
            if not isinstance(r, dict):
                continue
            txt = str(r.get("text") or "").strip()
            if not txt:
                continue
            rid = str(r.get("id") or f"rule-{idx + 1}-{uuid.uuid4().hex[:6]}").strip()
            title = str(r.get("title") or txt[:42]).strip()[:80]
            scope = str(r.get("scope") or "all").strip() or "all"
            out.append({
                "id": rid,
                "title": title,
                "text": txt[:1500],
                "enabled": bool(r.get("enabled", True)),
                "scope": scope[:120],
            })
        return out

    def get_settings(self) -> dict:
        store = self._get_store()
        saved = store.get("lmstudio_settings")
        out = copy.deepcopy(DEFAULT_LMS_SETTINGS)
        if isinstance(saved, dict):
            for k, v in saved.items():
                if v is not None and k in DEFAULT_LMS_SETTINGS:
                    out[k] = copy.deepcopy(v)
        out["base_url"] = str(out.get("base_url") or "http://127.0.0.1:1234").rstrip("/")
        if not isinstance(out.get("rp_rules"), list):
            out["rp_rules"] = copy.deepcopy(DEFAULT_RP_RULES)
        elif not store.get("_chat_image_rule_migrated"):
            has_img_rule = any(isinstance(r, dict) and r.get("id") == "rule-chat-image-vision" for r in out["rp_rules"])
            if not has_img_rule:
                img_rule = next((copy.deepcopy(r) for r in DEFAULT_RP_RULES if r.get("id") == "rule-chat-image-vision"), None)
                if img_rule:
                    out["rp_rules"].append(img_rule)
                    if isinstance(saved, dict):
                        saved["rp_rules"] = copy.deepcopy(out["rp_rules"])
            store["_chat_image_rule_migrated"] = True
            try:
                self._save_store()
            except Exception:
                pass
        _normalize_generation(out)

        # Migrate legacy narration-heavy default few-shot & rule once (never overwrites user-customized text)
        if not store.get("_dialogue_balance_migrated"):
            changed_mig = False
            if str(out.get("rp_few_shot_example") or "").strip() == OLD_DEFAULT_FEW_SHOT_EXAMPLE.strip():
                out["rp_few_shot_example"] = DEFAULT_FEW_SHOT_EXAMPLE
                if isinstance(saved, dict):
                    saved["rp_few_shot_example"] = DEFAULT_FEW_SHOT_EXAMPLE
                changed_mig = True
            for r in (out.get("rp_rules") or []):
                if isinstance(r, dict) and r.get("id") == "rule-3rd-emotion" and "nefesini ve içsel duygularını canlı ve hissettirerek betimle" in str(r.get("text") or ""):
                    r["title"] = DEFAULT_RP_RULES[0]["title"]
                    r["text"] = DEFAULT_RP_RULES[0]["text"]
                    changed_mig = True
            if changed_mig and isinstance(saved, dict):
                saved["rp_rules"] = copy.deepcopy(out["rp_rules"])
            store["_dialogue_balance_migrated"] = True
            try:
                self._save_store()
            except Exception:
                pass
        if not store.get("_char_fidelity_migrated"):
            changed_cf = False
            if str(out.get("rp_few_shot_example") or "").strip() in (
                OLD_DEFAULT_FEW_SHOT_EXAMPLE.strip(),
                OLD_DEFAULT_FEW_SHOT_EXAMPLE_V2.strip(),
            ):
                out["rp_few_shot_example"] = DEFAULT_FEW_SHOT_EXAMPLE
                if isinstance(saved, dict):
                    saved["rp_few_shot_example"] = DEFAULT_FEW_SHOT_EXAMPLE
                changed_cf = True
            for r in (out.get("rp_rules") or []):
                if isinstance(r, dict) and r.get("id") == "rule-director-mode" and "***...***" not in str(r.get("text") or ""):
                    dir_def = next((d for d in DEFAULT_RP_RULES if d.get("id") == "rule-director-mode"), None)
                    if dir_def:
                        r["title"] = dir_def["title"]
                        r["text"] = dir_def["text"]
                        changed_cf = True
            if changed_cf and isinstance(saved, dict):
                saved["rp_rules"] = copy.deepcopy(out["rp_rules"])
            store["_char_fidelity_migrated"] = True
            try:
                self._save_store()
            except Exception:
                pass
        if not store.get("_story_flow_rule_migrated"):
            changed_sf = False
            for r in (out.get("rp_rules") or []):
                if isinstance(r, dict) and r.get("id") == "rule-director-mode" and "***...***" not in str(r.get("text") or ""):
                    dir_def = next((d for d in DEFAULT_RP_RULES if d.get("id") == "rule-director-mode"), None)
                    if dir_def:
                        r["title"] = dir_def["title"]
                        r["text"] = dir_def["text"]
                        changed_sf = True
            if changed_sf and isinstance(saved, dict):
                saved["rp_rules"] = copy.deepcopy(out["rp_rules"])
            store["_story_flow_rule_migrated"] = True
            try:
                self._save_store()
            except Exception:
                pass
        if not store.get("_nsfw_explicit_rule_migrated"):
            changed_nsfw = False
            nsfw_def = next((copy.deepcopy(d) for d in DEFAULT_RP_RULES if d.get("id") == "rule-uncensored-nsfw"), None)
            if nsfw_def:
                found_nsfw = False
                for r in (out.get("rp_rules") or []):
                    if isinstance(r, dict) and r.get("id") == "rule-uncensored-nsfw":
                        found_nsfw = True
                        old_t = str(r.get("text") or "")
                        if "romantik, tutkulu, dramatik ve erotik sahneleri" in old_t or "örtmece" not in old_t:
                            r["title"] = nsfw_def["title"]
                            r["text"] = nsfw_def["text"]
                            changed_nsfw = True
                if not found_nsfw:
                    out["rp_rules"].append(nsfw_def)
                    changed_nsfw = True
            if changed_nsfw and isinstance(saved, dict):
                saved["rp_rules"] = copy.deepcopy(out["rp_rules"])
            store["_nsfw_explicit_rule_migrated"] = True
            try:
                self._save_store()
            except Exception:
                pass
        if not store.get("_grounded_realism_rule_migrated"):
            changed_rl = False
            real_def = next((copy.deepcopy(d) for d in DEFAULT_RP_RULES if d.get("id") == "rule-grounded-realism"), None)
            nsfw_def2 = next((copy.deepcopy(d) for d in DEFAULT_RP_RULES if d.get("id") == "rule-uncensored-nsfw"), None)
            if real_def and not any(isinstance(r, dict) and r.get("id") == "rule-grounded-realism" for r in (out.get("rp_rules") or [])):
                # Place right after rule-uncensored-nsfw if present
                ins_idx = next((i + 1 for i, r in enumerate(out["rp_rules"]) if isinstance(r, dict) and r.get("id") == "rule-uncensored-nsfw"), len(out["rp_rules"]))
                out["rp_rules"].insert(ins_idx, real_def)
                changed_rl = True
            if nsfw_def2:
                for r in (out.get("rp_rules") or []):
                    if isinstance(r, dict) and r.get("id") == "rule-uncensored-nsfw":
                        cur_t = str(r.get("text") or "")
                        if "Ahlaki ders vermek, reddetmek, sahneyi kesmek" in cur_t and "yalnızca AI sansürü içindir" not in cur_t:
                            r["text"] = nsfw_def2["text"]
                            changed_rl = True
            if changed_rl and isinstance(saved, dict):
                saved["rp_rules"] = copy.deepcopy(out["rp_rules"])
            store["_grounded_realism_rule_migrated"] = True
            try:
                self._save_store()
            except Exception:
                pass
        if not store.get("_char_memory_recall_migrated"):
            changed_cmr = False
            cmr_def = next((copy.deepcopy(d) for d in DEFAULT_RP_RULES if d.get("id") == "rule-character-memory-recall"), None)
            if cmr_def and not any(isinstance(r, dict) and r.get("id") == "rule-character-memory-recall" for r in (out.get("rp_rules") or [])):
                ins_idx = next(
                    (i + 1 for i, r in enumerate(out["rp_rules"]) if isinstance(r, dict) and r.get("id") == "rule-grounded-realism"),
                    next(
                        (i + 1 for i, r in enumerate(out["rp_rules"]) if isinstance(r, dict) and r.get("id") == "rule-uncensored-nsfw"),
                        len(out["rp_rules"]),
                    ),
                )
                out["rp_rules"].insert(ins_idx, cmr_def)
                changed_cmr = True
            if changed_cmr and isinstance(saved, dict):
                saved["rp_rules"] = copy.deepcopy(out["rp_rules"])
            store["_char_memory_recall_migrated"] = True
            try:
                self._save_store()
            except Exception:
                pass
        if not store.get("_identity_emotion_recall_migrated"):
            changed_ier = False
            cmr_new = next((copy.deepcopy(d) for d in DEFAULT_RP_RULES if d.get("id") == "rule-character-memory-recall"), None)
            if cmr_new:
                found_cmr = False
                for r in (out.get("rp_rules") or []):
                    if isinstance(r, dict) and r.get("id") == "rule-character-memory-recall":
                        found_cmr = True
                        cur_rt = str(r.get("text") or "")
                        if "ırkını/etnik kökenini" not in cur_rt and "SÜREKLİ KARAKTER TANIMA:" in cur_rt:
                            r["title"] = cmr_new["title"]
                            r["text"] = cmr_new["text"]
                            changed_ier = True
                if not found_cmr:
                    out["rp_rules"].append(cmr_new)
                    changed_ier = True
            if changed_ier and isinstance(saved, dict):
                saved["rp_rules"] = copy.deepcopy(out["rp_rules"])
            store["_identity_emotion_recall_migrated"] = True
            try:
                self._save_store()
            except Exception:
                pass
        if not store.get("_realistic_intimacy_rule_migrated"):
            changed_ri = False
            ri_def = next((copy.deepcopy(d) for d in DEFAULT_RP_RULES if d.get("id") == "rule-realistic-intimacy"), None)
            if ri_def and not any(isinstance(r, dict) and r.get("id") == "rule-realistic-intimacy" for r in (out.get("rp_rules") or [])):
                ins_ri = next(
                    (i + 1 for i, r in enumerate(out["rp_rules"]) if isinstance(r, dict) and r.get("id") == "rule-grounded-realism"),
                    next(
                        (i + 1 for i, r in enumerate(out["rp_rules"]) if isinstance(r, dict) and r.get("id") == "rule-uncensored-nsfw"),
                        len(out["rp_rules"]),
                    ),
                )
                out["rp_rules"].insert(ins_ri, ri_def)
                changed_ri = True
            if changed_ri and isinstance(saved, dict):
                saved["rp_rules"] = copy.deepcopy(out["rp_rules"])
            store["_realistic_intimacy_rule_migrated"] = True
            try:
                self._save_store()
            except Exception:
                pass
        if not store.get("_rules_sharpened_v2_migrated"):
            # Upgrade untouched legacy built-in rule texts to crisp v2 sharpened texts (never touches user-edited rules!)
            changed_v2 = False
            def_map_v2 = {d["id"]: d for d in DEFAULT_RP_RULES}
            legacy_markers = {
                "rule-3rd-emotion": ("anlatım bloklarını kısa ve çarpıcı",),
                "rule-format-marks": ("Tüm anlatım, hareket, mekan ve duyguları",),
                "rule-pure-turkish": ("Çeviri kokan yapay ifadeler, İngilizce kelime/açıklama",),
                "rule-uncensored-nsfw": ("Bu tamamen kurgusal, özel ve yetişkinler arası",),
                "rule-grounded-realism": ("Tüm olaylar ve karakterler %100 gerçek hayat mantığına",),
                "rule-realistic-intimacy": ("Yakınlaşma, romantik ve cinsel ilişki sahneleri porno filmi/fanfic",),
                "rule-character-memory-recall": ("Sohbetteki TÜM karakterleri (ana karakter",),
                "rule-no-user-impersonation": ("Asla {{user}} adına konuşma, onu hareket ettirme",),
                "rule-director-mode": ("Kullanıcı ayrı satırda `/cmd ...` (veya `OOC: ...`) yazdığında bunu karakterin duyduğu",),
                "rule-chat-image-vision": ("Kullanıcı sohbete bir görsel/fotoğraf eklediğinde görseldeki tüm somut detayları",),
            }
            for r in (out.get("rp_rules") or []):
                if not isinstance(r, dict):
                    continue
                rid_v2 = r.get("id")
                if rid_v2 in def_map_v2 and rid_v2 in legacy_markers:
                    cur_t = str(r.get("text") or "")
                    if any(mk in cur_t for mk in legacy_markers[rid_v2]):
                        r["title"] = def_map_v2[rid_v2]["title"]
                        r["text"] = def_map_v2[rid_v2]["text"]
                        changed_v2 = True
            if changed_v2 and isinstance(saved, dict):
                saved["rp_rules"] = copy.deepcopy(out["rp_rules"])
            store["_rules_sharpened_v2_migrated"] = True
            try:
                self._save_store()
            except Exception:
                pass
        if not store.get("_rules_sharpened_v3_migrated"):
            changed_v3 = False
            r3_def = next((d for d in DEFAULT_RP_RULES if d.get("id") == "rule-3rd-emotion"), None)
            if r3_def:
                for r in (out.get("rp_rules") or []):
                    if isinstance(r, dict) and r.get("id") == "rule-3rd-emotion":
                        cur_t = str(r.get("text") or "").lower()
                        if "her *anlatım* cümlesi somut bir hareket" in cur_t or "anlatım bloklarını kısa ve çarpıcı" in cur_t:
                            r["title"] = r3_def["title"]
                            r["text"] = r3_def["text"]
                            changed_v3 = True
            cur_fs = str(out.get("rp_few_shot_example") or "").strip()
            if "Bunu bu kadar açık söyleyeceğini gerçekten beklemiyordum" in cur_fs:
                out["rp_few_shot_example"] = DEFAULT_FEW_SHOT_EXAMPLE
                if isinstance(saved, dict):
                    saved["rp_few_shot_example"] = DEFAULT_FEW_SHOT_EXAMPLE
                changed_v3 = True
            if changed_v3 and isinstance(saved, dict):
                saved["rp_rules"] = copy.deepcopy(out["rp_rules"])
            store["_rules_sharpened_v3_migrated"] = True
            try:
                self._save_store()
            except Exception:
                pass
        if not store.get("_rules_sharpened_v4_migrated"):
            changed_v4 = False
            v4_sigs = {
                "rule-uncensored-nsfw": ("gerçekçi insan sınırlarıyla reddetmesi serbesttir", "kibar/tıbbi örtmeceler"),
                "rule-grounded-realism": ("her isteğine anında evet diyen kuklalar",),
                "rule-realistic-intimacy": ("romantik ve cinsel sahneler porno/hentai klişesi değil",),
                "rule-character-memory-recall": ("tanıdık kimseyi yabancı sayma", "fiziksel özelliklerini"),
            }
            def_map_v4 = {d["id"]: d for d in DEFAULT_RP_RULES if isinstance(d, dict) and d.get("id")}
            for r in (out.get("rp_rules") or []):
                if not isinstance(r, dict):
                    continue
                rid4 = r.get("id")
                if rid4 in v4_sigs and rid4 in def_map_v4:
                    cur_l = str(r.get("text") or "").lower()
                    if any(sig in cur_l for sig in v4_sigs[rid4]):
                        r["title"] = def_map_v4[rid4]["title"]
                        r["text"] = def_map_v4[rid4]["text"]
                        changed_v4 = True
            if changed_v4 and isinstance(saved, dict):
                saved["rp_rules"] = copy.deepcopy(out["rp_rules"])
            store["_rules_sharpened_v4_migrated"] = True
            try:
                self._save_store()
            except Exception:
                pass
        if not store.get("_realism_engine_v1_migrated"):
            re_ids = {r.get("id") for r in (out.get("rp_rules") or []) if isinstance(r, dict)}
            if "rule-realism-engine-v1" not in re_ids:
                re_def = next((copy.deepcopy(d) for d in DEFAULT_RP_RULES if d.get("id") == "rule-realism-engine-v1"), None)
                if re_def:
                    out["rp_rules"].append(re_def)
                    if isinstance(saved, dict):
                        saved["rp_rules"] = copy.deepcopy(out["rp_rules"])
            store["_realism_engine_v1_migrated"] = True
            try:
                self._save_store()
            except Exception:
                pass
        if not store.get("_reactive_anti_loop_v1_migrated"):
            rules_cur = out.get("rp_rules") if isinstance(out.get("rp_rules"), list) else []
            cur_ids = {r.get("id") for r in rules_cur if isinstance(r, dict)}
            changed_ral = False
            if "rule-reactive-world-anti-loop" not in cur_ids:
                ral_def = next((copy.deepcopy(d) for d in DEFAULT_RP_RULES if d.get("id") == "rule-reactive-world-anti-loop"), None)
                if ral_def:
                    rules_cur.append(ral_def)
                    changed_ral = True
            # Upgrade untouched old default text of rule-director-mode so it clarifies crisis reactions clearly
            old_dir_prefix = "Karakterlerin kişiliğine sadık kal; kart dışı ani dönüşüm yalnızca `/cmd ...`"
            new_dir_def = next((d for d in DEFAULT_RP_RULES if d.get("id") == "rule-director-mode"), None)
            if new_dir_def:
                for r_item in rules_cur:
                    if isinstance(r_item, dict) and r_item.get("id") == "rule-director-mode":
                        if str(r_item.get("text") or "").strip().startswith(old_dir_prefix):
                            r_item["text"] = new_dir_def["text"]
                            changed_ral = True
            if changed_ral:
                out["rp_rules"] = rules_cur
                if isinstance(saved, dict):
                    saved["rp_rules"] = copy.deepcopy(rules_cur)
            store["_reactive_anti_loop_v1_migrated"] = True
            try:
                self._save_store()
            except Exception:
                pass
        return out

    def reset_rp_defaults(self) -> dict:
        return self.update_settings({
            "rp_pov": "3rd_person",
            "rp_content_mode": "uncensored_nsfw",
            "rp_emotion_depth": "visceral",
            "rp_formatting_mode": "spicychat_strict",
            "rp_strictness": "ironclad",
            "rp_narrative_style": "cinematic_raw",
            "rp_pacing": "proactive",
            "rp_dialogue_style": "sharp_authentic",
            "rp_dialogue_ratio": "dialogue_heavy",
            "rp_anti_cliche": True,
            "rp_show_dont_tell": True,
            "rp_enforce_character_agency": True,
            "rp_no_rushing": True,
            "rp_depth0_lock": True,
            "rp_turkish_strict": True,
            "rp_normalize_formatting": True,
            "rp_enable_few_shot": True,
            "rp_few_shot_example": DEFAULT_FEW_SHOT_EXAMPLE,
            "rp_rules": copy.deepcopy(DEFAULT_RP_RULES),
            "context_length": 32768,
            "temperature": 0.8,
            "top_p": 0.9,
            "top_k": 40,
            "repeat_penalty": 1.06,
            "max_tokens": 700,
            "use_custom_max_tokens": True,
            "history_window_messages": 32,
            "auto_memory_interval": 4,
        })

    def update_settings(self, patch: dict) -> dict:
        store = self._get_store()
        cur = self.get_settings()
        if isinstance(patch, dict):
            for k, v in patch.items():
                if k in DEFAULT_LMS_SETTINGS and v is not None:
                    cur[k] = v
        cur["base_url"] = str(cur.get("base_url") or "http://127.0.0.1:1234").rstrip("/")
        if "rp_rules" in cur:
            cur["rp_rules"] = self._sanitize_rp_rules(cur["rp_rules"])
        _fb_raw = cur.get("provider_fallback_enabled", False)
        if isinstance(_fb_raw, str):
            cur["provider_fallback_enabled"] = _fb_raw.strip().lower() in ("1", "true", "yes", "on", "evet")
        else:
            cur["provider_fallback_enabled"] = bool(_fb_raw)
        _valid_provs = ("colab", "openrouter", "nvidia", "groq", "aihorde", "custom_local", "oneai")
        _raw_chain = cur.get("provider_fallback_chain")
        if isinstance(_raw_chain, str):
            _raw_chain = [x.strip().lower() for x in _raw_chain.split(",") if x.strip()]
        elif not isinstance(_raw_chain, list):
            _raw_chain = []
        cur["provider_fallback_chain"] = list(dict.fromkeys(
            str(p).strip().lower() for p in _raw_chain if str(p).strip().lower() in _valid_provs
        ))[:4]
        _normalize_generation(cur)
        store["lmstudio_settings"] = cur
        # Propagate unified max_tokens & context_length to all seven provider buckets (single source of truth)
        if isinstance(patch, dict) and ("max_tokens" in patch or "context_length" in patch):
            u_tok = int(cur["max_tokens"])
            u_ctx = int(cur["context_length"])
            for kb, ctx_cap in (
                ("groq_settings", 131072),
                ("openrouter_settings", 1048576),
                ("nvidia_settings", 262144),
                ("oneai_settings", 262144),
                ("colab_settings", 262144),
                ("custom_local_settings", 262144),
            ):
                if isinstance(store.get(kb), dict):
                    if "max_tokens" in patch:
                        store[kb]["max_tokens"] = max(64, min(8192, u_tok))
                    if "context_length" in patch:
                        store[kb]["max_context_length"] = max(4096, min(ctx_cap, u_ctx))
            if isinstance(store.get("aihorde_settings"), dict):
                if "max_tokens" in patch:
                    store["aihorde_settings"]["max_length"] = max(64, min(1024, u_tok))
                if "context_length" in patch:
                    store["aihorde_settings"]["max_context_length"] = max(4096, min(32768, u_ctx))
        self._save_store()
        self._log("Uretim & RP ayarlari kaydedildi.")
        return cur

    def _run_lms(self, args: list, timeout: int = 30, detach: bool = False):
        if not self.lms_exe:
            self.lms_exe = self._find_lms_exe()
        if not self.lms_exe:
            return False, "", "lms CLI bulunamadi (LM Studio yuklu degil veya PATH'te yok)."
        cmd = [self.lms_exe] + list(args)
        flags = CREATE_NO_WINDOW
        if detach:
            flags |= CREATE_NEW_PROCESS_GROUP
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                creationflags=flags,
            )
            ok = proc.returncode == 0
            return ok, proc.stdout or "", proc.stderr or ""
        except subprocess.TimeoutExpired:
            return False, "", f"lms komutu zaman asimina ugradi ({timeout}s): {' '.join(args)}"
        except Exception as exc:
            return False, "", str(exc)

    def _http_json(self, path: str, method: str = "GET", payload: dict = None, timeout: float = 4.0):
        settings = self.get_settings()
        url = settings["base_url"] + path
        headers = {"Accept": "application/json"}
        api_key = settings.get("api_key")
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        data = None
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                return True, json.loads(raw) if raw.strip() else {}, resp.status
        except urllib.error.HTTPError as e:
            try:
                err_body = e.read().decode("utf-8", errors="replace")
            except Exception:
                err_body = str(e)
            return False, {"error": err_body}, e.code
        except Exception as e:
            return False, {"error": str(e)}, 0

    def _extract_port(self, base_url: str) -> int:
        try:
            parsed = urllib.parse.urlsplit(base_url)
            if parsed.port:
                return int(parsed.port)
        except Exception:
            pass
        return 1234

    def is_server_running(self) -> bool:
        return False

    def start_server(self, _from_activate: bool = False) -> dict:
        return {"ok": False, "error": "LM Studio baglantisi uygulamadan kaldirildi."}

    def stop_server(self) -> dict:
        return {"ok": True, "message": "LM Studio baglantisi zaten kaldirildi."}

    def _fetch_cli_models(self, force: bool = False):
        now = time.time()
        with self._lock:
            if not force and self._models_cache and (now - self._models_cache_ts) < 45.0:
                return list(self._models_cache)
        ok, out, err = self._run_lms(["ls", "--json"], timeout=35)
        if ok:
            parsed = _extract_json_from_cli(out)
            if isinstance(parsed, list):
                with self._lock:
                    self._models_cache = parsed
                    self._models_cache_ts = time.time()
                return list(parsed)
        elif err:
            self._log(f"lms ls uyarisi: {err.strip()[:200]}", "warn")
        with self._lock:
            return list(self._models_cache)

    def _fetch_cli_ps(self, force: bool = False):
        now = time.time()
        with self._lock:
            if not force and (now - self._ps_cache_ts) < 5.0:
                return list(self._ps_cache)
        ok, out, _ = self._run_lms(["ps", "--json"], timeout=15)
        if ok:
            parsed = _extract_json_from_cli(out)
            if isinstance(parsed, list):
                with self._lock:
                    self._ps_cache = parsed
                    self._ps_cache_ts = time.time()
                return list(parsed)
        return []

    def get_models_and_status(self, force_refresh: bool = False, refresh_target: str = "") -> dict:
        settings = self.get_settings()
        active_prov = self.get_active_provider()
        with self._lock:
            logs_copy = list(self._logs[-30:])
            last_err = self._last_error

        horde_status = None
        if self.horde is not None:
            try:
                h_force = bool(force_refresh or refresh_target == "aihorde")
                h_cached_only = (active_prov != "aihorde") and not h_force
                horde_status = self.horde.get_status(force_refresh=h_force, cached_only=h_cached_only)
            except Exception as exc:
                horde_status = {"connected": False, "error": str(exc), "models": [], "settings": self.horde.get_settings()}

        groq_status = None
        if self.groq is not None:
            try:
                g_force = bool(force_refresh or refresh_target == "groq")
                g_cached_only = (active_prov != "groq") and not g_force
                groq_status = self.groq.get_status(force_refresh=g_force, cached_only=g_cached_only)
            except Exception as exc:
                groq_status = {"connected": False, "error": str(exc), "models": [], "settings": self.groq.get_settings()}

        openrouter_status = None
        if self.openrouter is not None:
            try:
                or_force = bool(force_refresh or refresh_target == "openrouter")
                or_cached_only = (active_prov != "openrouter") and not or_force
                openrouter_status = self.openrouter.get_status(force_refresh=or_force, cached_only=or_cached_only)
            except Exception as exc:
                openrouter_status = {"connected": False, "error": str(exc), "models": [], "settings": self.openrouter.get_settings()}

        nvidia_status = None
        if self.nvidia is not None:
            try:
                nv_force = bool(force_refresh or refresh_target == "nvidia")
                nv_cached_only = (active_prov != "nvidia") and not nv_force
                nvidia_status = self.nvidia.get_status(force_refresh=nv_force, cached_only=nv_cached_only)
            except Exception as exc:
                nvidia_status = {"connected": False, "error": str(exc), "models": [], "settings": self.nvidia.get_settings()}

        oneai_status = None
        if self.oneai is not None:
            try:
                oa_force = bool(force_refresh or refresh_target == "oneai")
                oa_cached_only = (active_prov != "oneai") and not oa_force
                oneai_status = self.oneai.get_status(force_refresh=oa_force, cached_only=oa_cached_only)
            except Exception as exc:
                oneai_status = {"connected": False, "error": str(exc), "models": [], "settings": self.oneai.get_settings()}

        colab_status = None
        if self.colab is not None:
            try:
                cb_force = bool(force_refresh or refresh_target == "colab")
                cb_cached_only = (active_prov != "colab") and not cb_force
                colab_status = self.colab.get_status(force_refresh=cb_force, cached_only=cb_cached_only)
            except Exception as exc:
                colab_status = {"connected": False, "error": str(exc), "models": [], "settings": self.colab.get_settings()}

        custom_local_status = None
        if self.custom_local is not None:
            try:
                cl_force = bool(force_refresh or refresh_target == "custom_local")
                cl_cached_only = (active_prov != "custom_local") and not cl_force
                custom_local_status = self.custom_local.get_status(force_refresh=cl_force, cached_only=cl_cached_only)
            except Exception as exc:
                custom_local_status = {"connected": False, "error": str(exc), "models": [], "settings": self.custom_local.get_settings()}

        active_status = {
            "aihorde": horde_status, "groq": groq_status, "openrouter": openrouter_status,
            "nvidia": nvidia_status, "oneai": oneai_status, "colab": colab_status, "custom_local": custom_local_status,
        }.get(active_prov) or {}
        current_model = active_status.get("selected_model") or (active_status.get("settings") or {}).get("selected_model")
        # Evaluate rule scope independently of the two editable selectors for draft previews.
        preview_settings = dict(settings, rp_formatting_mode="spicychat_strict", rp_content_mode="uncensored_nsfw")
        flags, _ = self._resolve_rule_flags(preview_settings, active_prov, current_model or "")
        provider_states = {
            "aihorde": {
                "active": active_prov == "aihorde",
                "running": active_prov == "aihorde",
                "label": "Calisiyor" if active_prov == "aihorde" else "Durduruldu",
            },
            "groq": {
                "active": active_prov == "groq",
                "running": active_prov == "groq",
                "label": "Calisiyor" if active_prov == "groq" else "Durduruldu",
            },
            "openrouter": {
                "active": active_prov == "openrouter",
                "running": active_prov == "openrouter",
                "label": "Calisiyor" if active_prov == "openrouter" else "Durduruldu",
            },
            "nvidia": {
                "active": active_prov == "nvidia",
                "running": active_prov == "nvidia",
                "label": "Calisiyor" if active_prov == "nvidia" else "Durduruldu",
            },
            "oneai": {
                "active": active_prov == "oneai",
                "running": active_prov == "oneai",
                "label": "Calisiyor" if active_prov == "oneai" else "Durduruldu",
            },
            "colab": {
                "active": active_prov == "colab",
                "running": active_prov == "colab",
                "label": "Calisiyor" if active_prov == "colab" else "Durduruldu",
            },
            "custom_local": {
                "active": active_prov == "custom_local",
                "running": active_prov == "custom_local",
                "label": "Calisiyor" if active_prov == "custom_local" else "Durduruldu",
            },
        }

        return {
            "active_provider": active_prov,
            "provider_states": provider_states,
            "favorite_models": self.get_favorite_models(),
            "settings": settings,
            "horde": horde_status,
            "groq": groq_status,
            "openrouter": openrouter_status,
            "nvidia": nvidia_status,
            "oneai": oneai_status,
            "colab": colab_status,
            "custom_local": custom_local_status,
            "telemetry": dict(self._last_telemetry),
            "director_policy": {
                "targets": {k: round(v * 100) for k, v in self._DIALOGUE_RATIO_TARGETS.items() if k != "adaptive"},
                "tolerance": self._RATIO_TOLERANCE,
                "min_words": self._RATIO_MIN_WORDS,
                "auto_example": str(settings.get("rp_few_shot_example") or "").strip() == DEFAULT_FEW_SHOT_EXAMPLE.strip(),
                "format_enabled": flags.get("rule-format-marks", True),
                "adult_enabled": flags.get("rule-uncensored-nsfw", True),
            },
            "lorebook_trace": list(self._last_lorebook_trace),
            "last_error": last_err,
            "logs": logs_copy,
        }

    def get_favorite_models(self) -> dict:
        store = self._get_store()
        raw = store.get("favorite_models")
        out = {}
        if isinstance(raw, dict):
            for prov, items in raw.items():
                pk = str(prov or "").strip().lower()
                if not pk or not isinstance(items, list):
                    continue
                clean = []
                seen = set()
                for m in items:
                    ms = str(m or "").strip()
                    if ms and ms.lower() not in seen:
                        seen.add(ms.lower())
                        clean.append(ms)
                if clean:
                    out[pk] = clean
        return out

    def toggle_favorite_model(self, provider: str, model_id: str, force_state=None) -> dict:
        prov = str(provider or "").strip().lower()
        if prov in ("horde", "ai_horde", "ai-horde"):
            prov = "aihorde"
        elif prov in ("or", "open_router"):
            prov = "openrouter"
        elif prov in ("nv", "nim", "nvidia_nim"):
            prov = "nvidia"
        elif prov in ("one_ai", "oneaiapikey"):
            prov = "oneai"
        elif prov in ("colab_llm", "tunnel", "koboldcpp"):
            prov = "colab"
        elif prov in ("local", "lmstudio", "ollama", "llamacpp", "custom_openai"):
            prov = "custom_local"
        mid = str(model_id or "").strip()
        if prov not in ("aihorde", "groq", "openrouter", "nvidia", "oneai", "colab", "custom_local") or not mid:
            return {"ok": False, "error": "Gecersiz saglayici veya model ID."}
        store = self._get_store()
        favs = self.get_favorite_models()
        cur_list = list(favs.get(prov) or [])
        existing_idx = next((i for i, x in enumerate(cur_list) if x.lower() == mid.lower()), None)
        if force_state is True:
            want_fav = True
        elif force_state is False:
            want_fav = False
        else:
            want_fav = existing_idx is None
        if want_fav and existing_idx is None:
            cur_list.insert(0, mid)
        elif not want_fav and existing_idx is not None:
            cur_list.pop(existing_idx)
        if cur_list:
            favs[prov] = cur_list
        else:
            favs.pop(prov, None)
        store["favorite_models"] = favs
        self._save_store()
        return {
            "ok": True,
            "provider": prov,
            "model": mid,
            "favorited": want_fav,
            "favorite_models": favs,
        }

    def build_inference_models_list(self) -> list:
        """Build SpicyChat/Meirchat APP_SETTINGS.inferenceModels ONLY from the currently active cloud provider."""
        status = self.get_models_and_status(force_refresh=False)
        active_prov = status.get("active_provider") or "openrouter"
        colab_st = status.get("colab") or {}
        oneai_st = status.get("oneai") or {}
        nvidia_st = status.get("nvidia") or {}
        openrouter_st = status.get("openrouter") or {}
        groq_st = status.get("groq") or {}
        horde_st = status.get("horde") or {}

        if active_prov == "colab" and colab_st:
            cb_sel = colab_st.get("selected_model") or "Colab GPU"
            def_name = f"Colab LLM ({cb_sel[:34]})"
            def_desc = f"Aktif Colab GPU modeli kullanilir ({cb_sel})."
            def_tag = "Colab"
            def_ctx = int((colab_st.get("settings") or {}).get("max_context_length") or 32768)
        elif active_prov == "oneai" and oneai_st:
            oa_sel = oneai_st.get("selected_model") or "qwen4-35b-abliterated:free"
            def_name = f"One AI ({oa_sel[:34]})"
            def_desc = f"Aktif One AI modeli kullanilir ({oa_sel})."
            def_tag = "One AI"
            def_ctx = int((oneai_st.get("settings") or {}).get("max_context_length") or 32768)
        elif active_prov == "nvidia" and nvidia_st:
            nv_sel = nvidia_st.get("selected_model") or "nvidia/nemotron-3.5-super-vl-120b-a12b"
            def_name = f"NVIDIA ({nv_sel[:34]})"
            def_desc = f"Aktif NVIDIA NIM modeli kullanilir ({nv_sel})."
            def_tag = "NVIDIA"
            def_ctx = int((nvidia_st.get("settings") or {}).get("max_context_length") or 32768)
        elif active_prov == "openrouter" and openrouter_st:
            or_sel = openrouter_st.get("selected_model") or "nvidia/nemotron-3-ultra-550b-a55b:free"
            def_name = f"OpenRouter ({or_sel[:34]})"
            def_desc = f"Aktif OpenRouter modeli kullanilir ({or_sel})."
            def_tag = "OpenRouter"
            def_ctx = int((openrouter_st.get("settings") or {}).get("max_context_length") or 32768)
        elif active_prov == "groq" and groq_st:
            g_sel = groq_st.get("selected_model") or "qwen/qwen3.8-27b"
            def_name = f"Console Groq ({g_sel[:34]})"
            def_desc = f"Aktif Console Groq modeli kullanilir ({g_sel})."
            def_tag = "Groq"
            def_ctx = int((groq_st.get("settings") or {}).get("max_context_length") or 16384)
        else:
            h_sel = horde_st.get("selected_model") or "koboldcpp/gemma-4-31B-it-heretic"
            def_name = f"AI Horde ({h_sel[:34]})"
            def_desc = f"Aktif AI Horde modeli kullanilir ({h_sel})."
            def_tag = "AI Horde"
            def_ctx = int((horde_st.get("settings") or {}).get("max_context_length") or 8192)

        out = [
            {
                "id": "default",
                "name": def_name,
                "description": def_desc,
                "tag": def_tag,
                "level": "free",
                "highlight": True,
                "isDefault": True,
                "isEnabled": True,
                "tokens": str(min(def_ctx, 32768)),
                "contextLength": def_ctx,
            }
        ]

        # Mutual exclusion: expose ONLY the active provider's models in the chat selector
        fav_set = {m.lower() for m in ((status.get("favorite_models") or {}).get(active_prov) or [])}

        if active_prov == "colab" and colab_st and isinstance(colab_st.get("models"), list):
            chat_cb = list(colab_st["models"])
            chat_cb.sort(key=lambda m: (0 if str(m.get("id") or "").lower() in fav_set else 1))
            for idx_c, cm in enumerate(chat_cb):
                cid = cm.get("id") or ""
                if not cid:
                    continue
                is_fav = cid.lower() in fav_set
                c_ctx = int(cm.get("context_window") or 32768)
                tag_c = "Favori" if is_fav else ("Uncensored" if cm.get("uncensored") else "Colab")
                out.append({
                    "id": f"colab::{cid}",
                    "name": ("★ " if is_fav else "") + (cm.get("name") or cid),
                    "description": f"Colab GPU · {_fmt_ctx(c_ctx)} ctx" + (" · Vision" if cm.get("vision") else ""),
                    "tag": tag_c,
                    "level": "free",
                    "highlight": True,
                    "isDefault": False,
                    "isEnabled": True,
                    "tokens": str(min(c_ctx, 32768)),
                    "contextLength": c_ctx,
                })
            return out

        if active_prov == "oneai" and oneai_st and isinstance(oneai_st.get("models"), list):
            chat_oa = [m for m in oneai_st["models"] if m.get("is_chat") and m.get("is_free")]
            chat_oa.sort(key=lambda m: (0 if str(m.get("id") or "").lower() in fav_set else 1))
            for idx_a, am in enumerate(chat_oa):
                aid = am.get("id") or ""
                if not aid:
                    continue
                is_fav = aid.lower() in fav_set
                a_ctx = int(am.get("context_window") or 32768)
                tag_a = "Favori" if is_fav else ("Uncensored" if am.get("uncensored") else "Free")
                out.append({
                    "id": f"oneai::{aid}",
                    "name": ("★ " if is_fav else "") + (am.get("name") or aid),
                    "description": f"One AI · Ucretsiz · {_fmt_ctx(a_ctx)} ctx" + (" · Vision" if am.get("vision") else ""),
                    "tag": tag_a,
                    "level": "free",
                    "highlight": bool(is_fav or am.get("recommended") or am.get("uncensored") or idx_a < 6),
                    "isDefault": False,
                    "isEnabled": True,
                    "tokens": str(min(a_ctx, 32768)),
                    "contextLength": a_ctx,
                })
            return out
        if active_prov == "nvidia" and nvidia_st and isinstance(nvidia_st.get("models"), list):
            chat_nv = [m for m in nvidia_st["models"] if m.get("is_chat")]
            chat_nv.sort(key=lambda m: (0 if str(m.get("id") or "").lower() in fav_set else 1))
            for idx_n, nm in enumerate(chat_nv):
                nid = nm.get("id") or ""
                if not nid:
                    continue
                is_fav = nid.lower() in fav_set
                n_ctx = int(nm.get("context_window") or 32768)
                tag_n = "Favori" if is_fav else ("Vision" if nm.get("vision") else "NVIDIA")
                out.append({
                    "id": f"nvidia::{nid}",
                    "name": ("★ " if is_fav else "") + (nm.get("name") or nid),
                    "description": f"NVIDIA NIM · Ucretsiz · {nm.get('owned_by') or 'NVIDIA'} · {_fmt_ctx(n_ctx)} ctx" + (" · Vision" if nm.get("vision") else ""),
                    "tag": tag_n,
                    "level": "free",
                    "highlight": bool(is_fav or nm.get("recommended") or idx_n < 8),
                    "isDefault": False,
                    "isEnabled": True,
                    "tokens": str(min(n_ctx, 32768)),
                    "contextLength": n_ctx,
                })
            return out
        if active_prov == "openrouter" and openrouter_st and isinstance(openrouter_st.get("models"), list):
            chat_or = [m for m in openrouter_st["models"] if m.get("is_chat") and m.get("is_free")]
            chat_or.sort(key=lambda m: (0 if str(m.get("id") or "").lower() in fav_set else 1))
            pool = chat_or[:60]
            for idx_o, om in enumerate(pool):
                oid = om.get("id") or ""
                if not oid:
                    continue
                is_fav = oid.lower() in fav_set
                o_ctx = int(om.get("context_window") or 8192)
                out.append({
                    "id": f"openrouter::{oid}",
                    "name": ("★ " if is_fav else "") + (om.get("name") or oid),
                    "description": f"OpenRouter · Ucretsiz · {_fmt_ctx(o_ctx)} ctx",
                    "tag": "Favori" if is_fav else "Free",
                    "level": "free",
                    "highlight": bool(is_fav or idx_o < 6),
                    "isDefault": False,
                    "isEnabled": True,
                    "tokens": str(min(o_ctx, 32768)),
                    "contextLength": o_ctx,
                })
            return out
        if active_prov == "groq" and groq_st and isinstance(groq_st.get("models"), list):
            chat_gm = [m for m in groq_st["models"] if m.get("is_chat")]
            chat_gm.sort(key=lambda m: (0 if str(m.get("id") or "").lower() in fav_set else 1))
            for idx_g, gm in enumerate(chat_gm):
                gid = gm.get("id") or ""
                if not gid:
                    continue
                is_fav = gid.lower() in fav_set
                g_ctx = int(gm.get("context_window") or 8192)
                g_out = int(gm.get("max_completion_tokens") or 4096)
                owner = gm.get("owned_by") or "Groq"
                out.append({
                    "id": f"groq::{gid}",
                    "name": ("★ " if is_fav else "") + gid,
                    "description": f"Console Groq · {owner} · {_fmt_ctx(g_ctx)} ctx · {_fmt_ctx(g_out)} out",
                    "tag": "Favori" if is_fav else "Groq",
                    "level": "free",
                    "highlight": bool(is_fav or idx_g < 6),
                    "isDefault": False,
                    "isEnabled": True,
                    "tokens": str(min(g_ctx, 32768)),
                    "contextLength": g_ctx,
                })
            return out

        if active_prov == "aihorde" and horde_st and isinstance(horde_st.get("models"), list):
            horde_list = list(horde_st["models"])
            horde_list.sort(key=lambda m: (0 if str(m.get("name") or "").lower() in fav_set else 1))
            for idx_h, hm in enumerate(horde_list):
                hname = hm.get("name") or ""
                if not hname:
                    continue
                is_fav = hname.lower() in fav_set
                w_cnt = int(hm.get("workers") or 0)
                st_lbl = f"{w_cnt} worker · ETA {hm.get('eta', 0)}s" if hm.get("online") else ("Bakimda (Maint)" if hm.get("maintenance_only") else "Cevrimdisi")
                h_ctx = int(hm.get("max_context_length") or 8192)
                out.append({
                    "id": f"horde::{hname}",
                    "name": ("★ " if is_fav else "") + hname,
                    "description": f"AI Horde · {st_lbl} · {_fmt_ctx(h_ctx)} ctx",
                    "tag": "Favori" if is_fav else "AI Horde",
                    "level": "free",
                    "highlight": bool(is_fav or idx_h < 6),
                    "isDefault": False,
                    "isEnabled": True,
                    "tokens": str(min(h_ctx, 32768)),
                    "contextLength": h_ctx,
                })
            return out

        return out

    def load_model(self, model_key: str, context_length: int = None, gpu_offload: str = None, unload_others: bool = True) -> dict:
        return {"ok": False, "error": "LM Studio baglantisi uygulamadan kaldirildi."}

    def unload_model(self, identifier: str = "", unload_all: bool = False) -> dict:
        return {"ok": False, "error": "LM Studio baglantisi uygulamadan kaldirildi."}

    def ensure_ready(self, requested_model: str = "default"):
        return False, None, None, "LM Studio baglantisi uygulamadan kaldirildi."

    def _is_thinking_model(self, model_id: str, model_meta: dict = None) -> bool:
        mid = (model_id or "").lower()
        arch = str((model_meta or {}).get("architecture") or "").lower()
        if arch in ("qwen3", "qwen35", "deepseek", "deepseek2", "qwq"):
            return True
        return any(k in mid for k in ("qwen3", "deepseek", "think", "-r1", "qwq", "heretic"))

    def _normalize_chat_roles(self, messages: list, fold_system: bool = False) -> list:
        """Ensure strict [optional system, user, assistant, user, ...] alternation required by Gemma/Mistral/Llama Jinja templates."""
        sys_parts = []
        convo = []
        for m in (messages or []):
            if not isinstance(m, dict):
                continue
            role = m.get("role")
            content = m.get("content")
            if role == "system":
                if isinstance(content, str) and content.strip():
                    sys_parts.append(content.strip())
                continue
            r = "assistant" if role == "assistant" else "user"
            if convo and convo[-1]["role"] == r:
                prev_c = convo[-1]["content"]
                if isinstance(prev_c, str) and isinstance(content, str):
                    convo[-1]["content"] = (prev_c + "\n\n" + content).strip()
                elif isinstance(prev_c, list) and isinstance(content, str):
                    convo[-1]["content"] = prev_c + [{"type": "text", "text": content}]
                elif isinstance(prev_c, str) and isinstance(content, list):
                    convo[-1]["content"] = [{"type": "text", "text": prev_c}] + content
                elif isinstance(prev_c, list) and isinstance(content, list):
                    convo[-1]["content"] = prev_c + content
            else:
                convo.append({"role": r, "content": content})

        # Gemma/Mistral templates require the first non-system message to be 'user'
        if not convo:
            convo.append({"role": "user", "content": "Merhaba."})
        elif convo[0]["role"] == "assistant":
            convo.insert(0, {"role": "user", "content": "(Sahne acilisi)"})

        # Ensure conversation ends on 'user' so the model generates the next 'assistant' reply
        if convo[-1]["role"] == "assistant":
            convo.append({"role": "user", "content": "(Devam et)"})

        sys_text = "\n\n".join(sys_parts).strip()
        if sys_text:
            if fold_system:
                first_c = convo[0]["content"]
                if isinstance(first_c, str):
                    convo[0]["content"] = sys_text + "\n\n---\n\n" + first_c
                elif isinstance(first_c, list):
                    convo[0]["content"] = [{"type": "text", "text": sys_text + "\n\n---\n\n"}] + first_c
                return convo
            return [{"role": "system", "content": sys_text}] + convo
        return convo

    def _apply_no_think_prefill(self, messages: list, model_id: str, model_meta: dict = None, hide_thinking: bool = True) -> list:
        out = self._normalize_chat_roles(messages, fold_system=False)
        if hide_thinking and self._is_thinking_model(model_id, model_meta):
            if not out or out[-1].get("role") != "assistant":
                out.append({"role": "assistant", "content": "<think>\n</think>\n"})
        return out

    def test_connection(self) -> dict:
        t0 = time.time()
        ok, model_id, model_meta, err = self.ensure_ready("default")
        if not ok:
            return {"ok": False, "error": err, "latency_ms": int((time.time() - t0) * 1000)}
        msgs = self._apply_no_think_prefill(
            [
                {"role": "system", "content": "Kisa ve net Turkce yanit ver."},
                {"role": "user", "content": "Merhaba! Calistigini tek kisa cumleyle onayla."},
            ],
            model_id,
            model_meta,
            hide_thinking=True,
        )
        payload = {
            "model": model_id,
            "messages": msgs,
            "max_tokens": 64,
            "temperature": 0.4,
            "stream": False,
        }
        t1 = time.time()
        ok_req, data, code = self._http_json("/v1/chat/completions", method="POST", payload=payload, timeout=60)
        dt = max(0.001, time.time() - t1)
        if not ok_req:
            err_msg = data.get("error") if isinstance(data, dict) else str(data)
            self._log(f"Test basarisiz (HTTP {code}): {err_msg}", "error")
            return {"ok": False, "model": model_id, "error": str(err_msg), "latency_ms": int(dt * 1000)}
        choices = data.get("choices") or []
        msg_obj = (choices[0].get("message") or {}) if choices else {}
        content = self._strip_thinking(str(msg_obj.get("content") or ""))
        usage = data.get("usage") or {}
        comp_tokens = int(usage.get("completion_tokens") or 0)
        tps = round(comp_tokens / dt, 1) if comp_tokens > 0 else None
        self._log(f"Baglanti testi basarili: {model_id} ({int(dt*1000)}ms)")
        return {
            "ok": True,
            "model": model_id,
            "reply": content or "(Bos yanit)",
            "latency_ms": int(dt * 1000),
            "completion_tokens": comp_tokens,
            "tokens_per_sec": tps,
        }

    # ---------- Prompt, Lorebook & Rulebook Engine ----------

    def _replace_vars(self, text: str, char_name: str, user_name: str) -> str:
        if not text:
            return ""
        s = str(text)
        s = re.sub(r"\{\{\s*char\s*\}\}", char_name, s, flags=re.I)
        s = re.sub(r"\{\{\s*user\s*\}\}", user_name, s, flags=re.I)
        return s

    def _strip_thinking(self, text: str, hide_thinking: bool = True) -> str:
        if not text:
            return ""
        s = str(text)
        if hide_thinking:
            s = re.sub(r"<think>.*?</think>", "", s, flags=re.S | re.I)
            if "<think>" in s.lower() and "</think>" not in s.lower():
                parts = re.split(r"<think>", s, maxsplit=1, flags=re.I)
                if parts[0].strip():
                    s = parts[0]
        return s.strip()

    def _tr_lower(self, text: str) -> str:
        """Turkish-safe case folding (handles İ->i, I->ı and removes combining dot)."""
        if not text:
            return ""
        return str(text).replace("İ", "i").replace("I", "ı").lower().replace("\u0307", "")

    def _tr_ascii_fold(self, text: str) -> str:
        """Fold Turkish diacritics to ASCII after _tr_lower for resilient keyword matching (e.g. Daşenka <-> Dasenka)."""
        s = self._tr_lower(text or "")
        return s.translate(str.maketrans("çğıöşü", "cgiosu"))

    def _collect_lorebook_context(
        self,
        lorebooks: list,
        recent_text: str,
        char_name: str,
        user_name: str,
        priority_text: str = "",
        ctx_limit: int = 32768,
        active_location: str = "",
        current_hhmm: str = "",
        scene_npcs: list = None,
        trace_out: list = None,
        related_names=None,
        identities=None,
        scene_text="",
        ambiguous=frozenset(),
        report=None,
    ) -> str:
        if not lorebooks:
            return ""
        if trace_out is None:
            trace_out = []
        haystack = self._tr_lower(recent_text or "")
        haystack_ascii = self._tr_ascii_fold(recent_text or "")
        prio_low = self._tr_lower(priority_text or "")
        prio_ascii = self._tr_ascii_fold(priority_text or "")
        recent_concepts = SemanticLorebookEngine.extract_concepts(f"{priority_text or ''}\n{(recent_text or '')[-1800:]}")

        live_text = self._tr_lower(scene_text or priority_text)
        live_ascii = self._tr_ascii_fold(live_text)
        active_names = {self._tr_lower(n) for n in scene_npcs or []}
        active_names.add(self._tr_lower(char_name))

        def _term_hits(term, low, folded, exact=False):
            if not term or not low:
                return False
            # Proper names are whole words, including before Turkish apostrophes.
            # Non-name keywords keep stem matching for forms such as "restoranda".
            def hits(token, text):
                return token in text and re.search(r"(?<!\w)" + re.escape(token) + (r"(?!\w)" if exact else ""), text)
            if hits(term, low):
                return True
            if not exact and len(term) >= 3 and term[-1] in ("k", "p", "ç", "t"):
                soft = term[:-1] + {"k": "ğ", "p": "b", "ç": "c", "t": "d"}[term[-1]]
                if hits(soft, low):
                    return True
            return bool(len(term) >= 3 and hits(self._tr_ascii_fold(term), folded))

        # Keep a bounded part of the context window for the book, including its directory.
        try:
            c_lim = int(ctx_limit or 32768)
        except Exception:
            c_lim = 32768
        budget = min(max(1400, c_lim), 13000 if c_lim <= 16384 else 18000)
        direct, linked, priority, constant, background, indirect = [], [], [], [], [], []
        pending = []
        seen = set()

        for lb in lorebooks:
            if not isinstance(lb, dict):
                continue
            entries = lb.get("entries") or []
            for ent in entries:
                if not isinstance(ent, dict):
                    continue
                if ent.get("enabled") is False:
                    continue
                content = self._replace_vars(ent.get("content") or ent.get("text") or "", char_name, user_name).strip()
                if not content:
                    continue
                title = self._replace_vars(ent.get("name") or ent.get("title") or "", char_name, user_name).strip()
                kws = ent.get("keywords") or ent.get("keys") or []
                if isinstance(kws, str):
                    kws = [k.strip() for k in kws.split(",") if k.strip()]
                if not isinstance(kws, (list, tuple)):
                    kws = []
                key = (self._tr_lower(title), content)
                if key in seen:
                    continue
                name = key[0]
                person_name = self._tr_lower(CharacterPsychEngine.lore_person_name({"name":title}, user_name))
                is_person = bool(person_name)
                name_terms = {name} if name else set()
                if is_person:
                    name_terms.add(person_name)
                    first = person_name.partition(" ")[0]
                    if len(first) >= 3 and self._tr_ascii_fold(first) not in ambiguous:
                        name_terms.add(first)
                    elif kws and self._tr_ascii_fold(first) in ambiguous:
                        kws = [kw for kw in kws if self._tr_ascii_fold(str(kw).strip()) != self._tr_ascii_fold(first)] or [person_name]
                terms = [self._tr_lower(self._replace_vars(kw, char_name, user_name).strip()) for kw in kws]
                if not is_person:
                    terms.extend(w for w in re.split(r"[\s,./()\-]+", name) if len(w) >= 3)
                terms = list(dict.fromkeys([*sorted(name_terms), *terms]))
                def hit(low, folded):
                    return any(_term_hits(tm, low, folded, exact=is_person and tm in name_terms) for tm in terms)

                sem_score, sem_reason, sem_blocked = SemanticLorebookEngine.score_semantic_entry(
                    ent,
                    recent_concepts=recent_concepts,
                    active_location=active_location,
                    current_hhmm=current_hhmm,
                    scene_npcs=scene_npcs,
                )
                if sem_blocked:
                    continue
                seen.add(key)
                explicit = bool(name and (name in active_names or person_name in active_names or
                                any(_term_hits(tm, live_text, live_ascii, exact=True) for tm in name_terms)))
                if explicit:
                    bucket, reason = direct, "scene"
                elif name and name in (related_names or ()):
                    bucket, reason = linked, "direct_tie"
                elif hit(prio_low, prio_ascii):
                    bucket, reason = priority, "priority_kw"
                elif not kws or ent.get("always_active") or ent.get("constant"):
                    bucket, reason = constant, "always"
                elif sem_score >= 6:
                    bucket, reason = priority, sem_reason
                elif hit(haystack, haystack_ascii):
                    bucket, reason = background, "recent_kw"
                elif sem_score >= 4:
                    bucket, reason = background, sem_reason
                else:
                    pending.append((title, content, terms, name_terms if is_person else set()))
                    continue
                bucket.append((title, content, reason, is_person))

        # Prefer the exact full name in the live message over earlier mentions or a shared first name.
        direct.sort(key=lambda row: not _term_hits(self._tr_lower(row[0]), live_text, live_ascii, exact=True))
        matched = direct + linked + priority + constant + background
        directory = []
        if pending:
            source = self._tr_lower("\n".join(f"{t}: {c}" for t,c,_,_ in matched))
            folded = self._tr_ascii_fold(source)
            for title, content, terms, names in pending:
                if any(_term_hits(term, source, folded, exact=term in names) for term in terms):
                    indirect.append((title, content, "2-hop_relation", bool(names)))
                else:
                    directory.append(title)

        def compact(content, cap):
            if len(content) <= cap:
                return content
            # Keep named fields even when the introduction is long.
            fields = re.findall(r"(?im)^[ \t*#-]*(?:yaş|meslek|kimlik|rol|ilişki|cinsiyet|age|occupation|role)\s*[:\-][^\n]{1,100}", content)
            if fields:
                facts = " · ".join(dict.fromkeys(f.strip() for f in fields))
                if len(facts) >= cap - 40:
                    return facts[:cap-1] + "…"
                return facts + " · " + content[:cap-len(facts)-4] + "…"
            return self._compact_character_profile(content[:12000], max_len=cap, is_tr=False)[:cap]

        blocks = []
        skipped = []
        left = budget
        # Leave room for siblings instead of letting one oversized card evict everyone else.
        rows = matched + indirect
        required = sum(len(t) + len(c) + 5 for t,c,_,_ in rows)
        for idx, (title, content, reason, person) in enumerate(rows):
            prefix = f"- {title}: " if title else "- "
            cap = left - len(prefix) - 1
            if required > left:
                peers = min(12, len(rows) - idx)
                cap = min(cap, max(320, left // peers - len(prefix) - 1))
            required -= len(prefix) + len(content) + 1
            if cap < min(120, len(content)):
                skipped.append(title)
                continue
            text = compact(content, cap)
            line = prefix + text
            blocks.append(line)
            left -= len(line) + 1
            trace_out.append({"name": title or "Adsız kayıt", "reason": reason,
                              "coverage": "full" if text == content else "summary"})
            if identities is not None and person and reason in ("scene","direct_tie") and len(identities) < 6:
                identities.append(f"{title}: {compact(content, 166)}")

        names = []
        unique_rest = list(dict.fromkeys(skipped + directory))
        for title in unique_rest:
            if title and len(title) + 2 <= left:
                left -= len(title) + 2
                names.append(title)
        if report is not None:
            rows_sent = trace_out
            report.update(full=sum(r["coverage"] == "full" for r in rows_sent),
                          summary=sum(r["coverage"] == "summary" for r in rows_sent),
                          names=len(names), omitted=max(0, len(unique_rest) - len(names)))
            # Persist at most 25 labels per reply, never the private profile text.
            report["items"] = [dict(r, name=r["name"][:80]) for r in rows_sent[:25]]
            report["items"].extend(dict(name=n[:80], coverage="name") for n in names[:max(0, 25-len(rows_sent))])
        if not blocks and not names:
            return ""
        out_lines = ["### WORLD LOREBOOK (CANON CHARACTERS, RELATIONSHIPS & LORE — OBEY 100%)"]
        out_lines.extend(blocks)
        if names:
            out_lines.append("Names only (no profiles here; never guess missing facts): " + ", ".join(names))
        return "\n".join(out_lines)

    def _extract_persona_character_sections(self, persona_text: str, user_name: str = "") -> list:
        """Parse character sub-sections inside multi-character simulator personas (e.g. '#ANNE - Valeria Pavlova', '### Selin')."""
        if not persona_text:
            return []
        u_low = self._tr_lower(user_name or "")
        skip_hdrs = (
            "hakkında temel bilgiler",
            "dünya kuralları",
            "dunya kurallari",
            "kurallar",
            "senaryo",
            "hayatındaki önemli kişiler",
            "hayatindaki onemli kisiler",
            "dünya",
            "dunya",
            "özet",
            "ozet",
            "notlar",
        )
        sections = []
        cur_name = ""
        cur_lines = []

        def _flush():
            nonlocal cur_name, cur_lines
            if cur_name and cur_lines:
                body = " ".join(l.strip() for l in cur_lines if l.strip()).strip()
                if len(body) >= 20:
                    sections.append((cur_name, body))
            cur_name = ""
            cur_lines = []

        for raw_ln in str(persona_text).splitlines():
            s = raw_ln.strip()
            m_h = re.match(r"^#{1,4}\s*(.+?)\s*$", s)
            if m_h:
                _flush()
                hdr = re.sub(r"[*_`]+", "", m_h.group(1)).strip()
                h_low = self._tr_lower(hdr)
                if not hdr or any(sk in h_low for sk in skip_hdrs):
                    continue
                if u_low and (h_low == u_low or h_low.startswith(u_low + " ")):
                    continue
                cur_name = hdr
                continue
            if cur_name:
                cur_lines.append(s)
        _flush()

        # Also extract bold/dash/labeled character entries (e.g. "- **Alara (24)**: ...", "Valeria (42, Rus): ...", "1. Eric - ...") if no # character headings matched
        if not sections:
            for raw_ln in str(persona_text).splitlines():
                s = raw_ln.strip()
                m_b = re.match(r"^(?:[-*•]\s*|\d{1,2}[\.\)]\s+)?\*\*([^*\n:]{2,48})\*\*\s*[:\-–]\s*(.{20,})$", s)
                if not m_b:
                    m_b = re.match(r"^(?:[-*•]\s*|\d{1,2}[\.\)]\s+)?([A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşü\s]{1,30}(?:\s*\([^)\n]{1,32}\))?)\s*[:\-–]\s*(.{28,})$", s)
                if m_b:
                    nm = re.sub(r"\s*\([^)]*\)\s*$", "", m_b.group(1)).strip()
                    n_low = self._tr_lower(nm)
                    if n_low and len(n_low) >= 2 and n_low != u_low and not any(sk in n_low for sk in skip_hdrs):
                        if n_low not in ("yaş", "irk", "ırk", "boy", "kilo", "saç", "göz", "ten", "meslek", "kişilik", "görünüş", "kimlik", "cinsiyet", "özet", "durum", "duygu"):
                            body_sec = m_b.group(2).strip()
                            m_par = re.search(r"\(([^)\n]{1,32})\)", m_b.group(1))
                            if m_par:
                                par_toks = [p for p in re.split(r"[\s,;/]+", self._tr_lower(m_par.group(1))) if len(p) >= 2]
                                body_low_sec = self._tr_lower(body_sec)
                                if par_toks and not any(p in body_low_sec for p in par_toks):
                                    body_sec = f"({m_par.group(1).strip()}) {body_sec}"
                            sections.append((nm, body_sec))
        return sections

    _IDENTITY_TRAIT_RE = re.compile(
        r"(?:yaşında|yaşı\b|\byaş\b|\b(?:1[89]|[2-8]\d)\s*(?:yaş|y\.?o\.?|years?\s*old)\b|doğum|olgun|genç\s*(?:adam|kadın|kız)|"
        r"ırk|etnik|köken|milliyet|uyruk|\btürk\b|türkçe|\brus\b|rusya|ukrayna|slav|amerikan|ingiliz|alman|fransız|italyan|ispanyol|"
        r"japon|kore|çinli|asya|afro|siyahi|zenci|melez|latin|latino|arap|kürt|yunan|iskandinav|balkan|kafkas|brezilya|kolombiya|meksika|"
        r"\belf\b|vampir|kurt\s*adam|iblis|melek|kimlik|cinsiyet|\berkek\b|\bkadın\b|\bkız\b|\banne\b|\bbaba\b|üvey|\babla\b|ağabey|\babi\b|kardeş|ikiz|"
        r"kuzen|hala\b|teyze|amca|dayı|kayınvalide|enişte|gelin|damat|sevgili|eski\s*sevgili|\beşi\b|kocası|karısı|nişanlı|"
        r"komşu|ev\s*arkadaşı|oda\s*arkadaşı|patron|çalışan|sekreter|asistan|öğretmen|\bhoca\b|profesör|öğrenci|doktor|hemşire|"
        r"avukat|mimar|mühendis|futbolcu|sporcu|\bmodel\b|manken|polis|asker|barista|garson|şarkıcı|oyuncu|iş\s*adamı|\bceo\b|"
        r"\bevli\b|bekar|boşanmış|\bdul\b|meslek|statü|üniversite|lise|"
        r"\bage\b|\brace\b|ethnic|nationality|turkish|russian|slavic|\bblack\b|\bwhite\b|\basian\b|latina|latino|\barab\b|\bmixed\b|african|european|american|japanese|korean|"
        r"identity|gender|\bmale\b|\bfemale\b|mother|father|step|sister|brother|\bwife\b|husband|girlfriend|boyfriend|student|teacher|doctor|lawyer|boss|neighbor|married|single|divorced|occupation)",
        re.I,
    )
    _PHYSICAL_TRAIT_RE = re.compile(
        r"(?:görünüş|fiziksel|saç|sarışın|esmer|kumral|kızıl|dalgalı|kıvırcık|düz\s*saç|\bküt\b|kakül|örgü|at\s*kuyruğu|"
        r"göz|mavi|yeşil|\bela\b|kahverengi|kirpik|\bkaş\b|dudak|\bçil|gamze|sakal|bıyık|çene|elmacık|\byüz\b|gözlük|\blens\b|"
        r"\bboy\b|boyunda|\bcm\b|metre|uzun|kısa|kilo|\bkg\b|vücut|\bfit\b|kaslı|atletik|ince|narin|dolgun|kıvrımlı|balık\s*etli|\biri\b|yapılı|heybetli|"
        r"omuz|\bbel\b|belli|bacak|göğüs|meme|kalça|\bten\b|tenli|bronz|buğday|soluk|beyaz\s*ten|koyu\s*ten|dövme|yara|\biz\b|piercing|"
        r"ses\s*tonu|parfüm|koku|kıyafet|elbise|etek|gömlek|pantolon|tişört|ceket|üniforma|sütyen|çorap|topuklu|"
        r"appearance|\bhair\b|blonde|brunette|redhead|\beye|height|\bbuild\b|athletic|muscular|slender|curvy|\btall\b|\bshort\b|\bskin\b|beard|mustache|"
        r"tattoo|scar|freckle|dimple|glasses|\bwear|outfit|dress|skirt|voice|scent|\bbody\b|chest|waist)",
        re.I,
    )
    _PERSONALITY_TRAIT_RE = re.compile(
        r"(?:kişilik|karakter|\bhuy\b|mizaç|duygu|\bhis\b|ruh\s*hali|hassas|kırılgan|gurur|kibir|özgüven|utangaç|çekingen|utanç|"
        r"suçluluk|pişmanlık|özlem|yalnız|travma|korku|zaaf|sınır|kıskanç|korumacı|şefkat|merhamet|alıngan|sabırlı|sabırsız|"
        r"sinirli|öfkeli|neşeli|enerjik|sakin|soğukkanlı|cesur|korkak|kaygılı|endişeli|empatik|dürüst|sadık|manipülatif|"
        r"kurnaz|zeki|\bsaf\b|cilve|tatlı|uysal|nazik|sıcak|yumuşak|sevecen|baskın|dominant|\basi\b|inat|\bsert\b|soğuk|aşık|tutkulu|"
        r"romantik|meraklı|oyuncu|şakacı|masum|yaramaz|çekici|sevdiği|sevmediği|nefret|içedönük|dışadönük|"
        r"personality|character|emotion|feeling|mood|sensitive|vulnerable|proud|confident|\bshy\b|guilt|shame|jealous|protective|"
        r"caring|calm|anxious|\bbold\b|trauma|fear|weakness|flirt|sweet|gentle|warm|dominant|rebel|stubborn|playful|submissive|kind|loyal|romantic)",
        re.I,
    )

    def _compact_character_profile(
        self,
        raw_txt: str,
        max_len: int = 440,
        physical_first: bool = True,
        is_tr: bool = True,
    ) -> str:
        """Build a guaranteed 3-pillar compact card (Identity: Age/Race/Role | Physical Appearance | Personality & Emotion) so NO dimension is starved."""
        if not raw_txt:
            return ""
        raw_lines = [ln.strip() for ln in re.split(r"\r?\n+", str(raw_txt)) if ln.strip()]
        clauses = []
        for ln in raw_lines:
            ln_clean = re.sub(r"^(?:[\-\*•#]+\s*|\d{1,2}[\.\)]\s+)", "", ln).strip()
            if not ln_clean:
                continue
            for seg in re.split(r"(?<=[.!?])\s+|(?<=;)\s+", ln_clean):
                sc = re.sub(r"\s+", " ", seg).strip()
                if sc and sc not in clauses:
                    clauses.append(sc)
        if not clauses:
            return ""

        hdr_id_re = re.compile(
            r"^(?:yaş|ırk|etnik|köken|milliyet|cinsiyet|kimlik|meslek|rol|ilişki|age|race|ethnicity|nationality|gender|identity|role)"
            r"(?:\s*[&/,]\s*[a-zçğıöşü\s]{1,22})?\s*[:\-–]\s*",
            re.I,
        )
        hdr_ph_re = re.compile(
            r"^(?:görünüş|fiziksel(?:\s*özellikler)?|dış\s*görünüş|appearance|physical(?:\s*traits)?)"
            r"(?:\s*[&/,]\s*[a-zçğıöşü\s]{1,22})?\s*[:\-–]\s*",
            re.I,
        )
        hdr_pe_re = re.compile(
            r"^(?:kişilik|karakter|mizaç|duygu(?:sal\s*yapı)?|huy|hassasiyet|zaaf|korku|personality|temperament|emotion|traits)"
            r"(?:\s*[&/,]\s*[a-zçğıöşü\s]{1,22})?\s*[:\-–]\s*",
            re.I,
        )

        id_clauses = []
        phys_clauses = []
        pers_clauses = []
        other_clauses = []
        for c in clauses:
            if hdr_id_re.match(c):
                id_clauses.append(hdr_id_re.sub("", c, count=1).strip() or c)
            elif hdr_ph_re.match(c):
                phys_clauses.append(hdr_ph_re.sub("", c, count=1).strip() or c)
            elif hdr_pe_re.match(c):
                pers_clauses.append(hdr_pe_re.sub("", c, count=1).strip() or c)
            else:
                n_id = len(self._IDENTITY_TRAIT_RE.findall(c))
                n_ph = len(self._PHYSICAL_TRAIT_RE.findall(c))
                n_pe = len(self._PERSONALITY_TRAIT_RE.findall(c))
                c_low = self._tr_lower(c)
                # Explicit age/race/nationality clues give Identity a strong tie-break
                if re.search(r"(?:yaşında|\byaş\b|ırk|etnik|köken|milliyet|\btürk\b|\brus\b|slav|afro|siyahi|asya|latin|arap|years?\s*old|\brace\b)", c_low):
                    n_id += 2
                mx = max(n_id, n_ph, n_pe)
                if mx == 0:
                    other_clauses.append(c)
                elif n_pe >= n_ph and n_pe >= n_id and n_pe > 0:
                    pers_clauses.append(c)
                elif n_id >= n_ph and n_id > 0:
                    id_clauses.append(c)
                else:
                    phys_clauses.append(c)

        if not id_clauses:
            id_clauses = [c for c in clauses if self._IDENTITY_TRAIT_RE.search(c)][:1]
        if not phys_clauses:
            phys_clauses = [c for c in clauses if self._PHYSICAL_TRAIT_RE.search(c) and c not in id_clauses][:1]
        if not pers_clauses:
            pers_clauses = [c for c in clauses if self._PERSONALITY_TRAIT_RE.search(c) and c not in id_clauses and c not in phys_clauses][:1]

        def _pack(items: list, cap: int, used_set: set) -> str:
            out = ""
            for it in items:
                if it in used_set:
                    continue
                sep = "; " if (out and not out.endswith((".", "!", "?", ";"))) else " "
                cand = (out + sep + it).strip() if out else it
                if len(cand) <= cap:
                    out = cand
                    used_set.add(it)
                elif not out:
                    out = it[: max(24, cap - 1)].rstrip(" ,;:-") + "…"
                    used_set.add(it)
                    break
                elif len(out) < int(cap * 0.65):
                    rem = cap - len(out) - len(sep) - 1
                    if rem >= 26:
                        out = out + sep + it[:rem].rstrip(" ,;:-") + "…"
                        used_set.add(it)
                    break
                else:
                    break
            return out

        active_buckets = sum(1 for b in (id_clauses, phys_clauses, pers_clauses) if b)
        if active_buckets == 0:
            used_fb = set()
            return _pack(other_clauses or clauses, max_len, used_fb)

        # Reserve guaranteed proportional shares across active pillars, spilling unused chars forward!
        overhead = 18 * active_buckets
        avail = max(80, max_len - overhead)
        w_id = 0.30 if id_clauses else 0.0
        w_ph = 0.37 if phys_clauses else 0.0
        w_pe = 0.33 if pers_clauses else 0.0
        w_sum = max(0.01, w_id + w_ph + w_pe)

        used_clauses = set()
        parts_out = []
        rem_budget = avail
        # Pack Identity first (age/race/role NEVER lost), then Appearance, then Personality & Emotion
        order_defs = [
            ("Kimlik" if is_tr else "Identity", id_clauses, w_id / w_sum),
            ("Görünüş" if is_tr else "Appearance", phys_clauses, w_ph / w_sum),
            ("Kişilik/Duygu" if is_tr else "Personality/Emotion", pers_clauses, w_pe / w_sum),
        ]
        remaining_weight = 1.0
        for lbl, bkt, wt in order_defs:
            if not bkt or rem_budget < 24:
                continue
            share_ratio = wt / max(0.01, remaining_weight)
            slot_cap = max(48, int(round(rem_budget * min(1.0, share_ratio + 0.08))))
            slot_cap = min(slot_cap, rem_budget)
            packed = _pack(bkt, slot_cap, used_clauses)
            remaining_weight = max(0.0, remaining_weight - wt)
            if packed:
                parts_out.append(f"{lbl}: {packed}")
                rem_budget = max(0, rem_budget - len(packed))

        # If substantial space remains and other_clauses hold useful background, append briefly
        if rem_budget >= 48 and other_clauses:
            extra = _pack(other_clauses, min(rem_budget, 120), used_clauses)
            if extra:
                parts_out.append(("Not: " if is_tr else "Info: ") + extra)

        return " | ".join(parts_out) if parts_out else _pack(clauses, max_len, set())

    def _build_full_user_persona_block(
        self,
        persona: dict,
        char_name: str,
        user_name: str,
        is_tr: bool = True,
    ) -> str:
        """Assemble ALL fields of the chat's active {{user}} persona (up to 3000 chars) without dropping description/structured fields."""
        if not isinstance(persona, dict):
            return ""
        extra_bits = []
        for fld, lbl_tr, lbl_en in (
            ("age", "Yaş", "Age"),
            ("race", "Irk", "Race"),
            ("ethnicity", "Köken", "Ethnicity"),
            ("gender", "Cinsiyet", "Gender"),
            ("occupation", "Meslek/Rol", "Occupation"),
            ("appearance", "Görünüş", "Appearance"),
            ("personality", "Kişilik", "Personality"),
            ("background", "Geçmiş", "Background"),
        ):
            v = self._replace_vars(str(persona.get(fld) or "").strip(), char_name, user_name).strip()
            if v:
                extra_bits.append(f"{lbl_tr if is_tr else lbl_en}: {v}")
        hl = self._replace_vars(str(persona.get("highlights") or "").strip(), char_name, user_name).strip()
        ds = self._replace_vars(str(persona.get("description") or "").strip(), char_name, user_name).strip()
        body_parts = list(extra_bits)
        if hl:
            body_parts.append(hl)
        if ds and ds.lower() != hl.lower() and ds.lower() not in hl.lower():
            body_parts.append(ds)
        return "\n".join(body_parts).strip()[:3200]

    def _build_user_appearance_anchor(
        self,
        persona: dict,
        user_name: str,
        char_name: str,
        max_len: int = 820,
        is_tr: bool = True,
    ) -> str:
        """Build a structured 3-pillar Depth-0 card of {{user}}'s active persona (identity/age/race/role, appearance & personality) so NPCs NEVER forget or override it."""
        raw = self._build_full_user_persona_block(persona, char_name, user_name, is_tr=is_tr)
        if not raw:
            return ""
        return self._compact_character_profile(raw, max_len=max_len, physical_first=True, is_tr=is_tr)

    _KINSHIP_FACT_RE = re.compile(
        r"(?:\banne(?:si|m|n|dir|\b)|\bbaba(?:sı|m|n|dır|\b)|\bkızı(?:dır|m|n|\b)|\boğlu(?:dur|m|n|\b)|"
        r"\büvey\b|\bikiz\b|\babla(?:sı|\b)|\bağabey|\babi(?:si|\b)|\bkardeş|\bsevgili(?:si|\b)|"
        r"\beski\s+(?:eşi|kocası|karısı|sevgili)|\bboşan|\beşi(?:dir|\b)|\bkocası\b|\bkarısı\b|\bnişanlı|"
        r"\byabancı|\btanımıyor|\btanış(?:mıyor|tılar|ıyor)|ilk\s+kez|\bdeğil(?:dir)?\b|"
        r"\bkomşu|\barkadaş|\bpartner|\bevli\b|\bbekar\b|\bçocuğu\b|\bevlat\b|"
        r"\bmother\b|\bfather\b|\bdaughter\b|\bson\b|\bstep(?:mother|father|sister|brother|daughter|son)\b|"
        r"\bboyfriend\b|\bgirlfriend\b|\bpartner\b|\bstranger\b|\bnot\s+(?:his|her|their)\b|\bdivorced\b|\bhusband\b|\bwife\b)",
        re.I,
    )

    def _build_relationship_graph_anchor(
        self,
        character: dict,
        sub_character: dict,
        lorebooks: list,
        memories: list,
        persistent_cmds: list,
        active_cmds: list,
        persona: dict,
        char_name: str,
        user_name: str,
        is_tr: bool = True,
        max_items: int = 12,
        max_chars: int = 1350,
    ) -> str:
        """Extract explicit kinship, relationship, and non-relationship facts from /cmd, Lorebooks, Character Card & Memories so NPCs NEVER confuse family/stranger address forms."""
        facts = []
        seen_norm = set()

        def _add_fact(prefix: str, sentence: str):
            s = re.sub(r"\s+", " ", str(sentence or "").strip())
            s = re.sub(r"^[\-\*•#\s]+", "", s).strip()
            if len(s) < 10:
                return
            if not self._KINSHIP_FACT_RE.search(s):
                return
            line = f"{prefix}: {s}" if (prefix and self._tr_lower(prefix) not in self._tr_lower(s[:40])) else s
            line = line[:210].rstrip(" ,;:-")
            nk = re.sub(r"[^\w\s]", "", self._tr_lower(line))[:90]
            if nk in seen_norm:
                return
            seen_norm.add(nk)
            facts.append(line)

        def _scan_blob(prefix: str, text: str, limit_per_blob: int = 4):
            if not text:
                return
            cleaned = self._replace_vars(str(text), char_name, user_name)
            added_here = 0
            for raw_ln in re.split(r"\r?\n+", cleaned):
                ln = raw_ln.strip()
                if not ln or ln.startswith("#"):
                    continue
                for seg in re.split(r"(?<=[.!?])\s+|(?<=;)\s+", ln):
                    if added_here >= limit_per_blob:
                        break
                    before = len(facts)
                    _add_fact(prefix, seg)
                    if len(facts) > before:
                        added_here += 1
                if added_here >= limit_per_blob:
                    break

        # 1. Highest priority: Active & Persistent /cmd directives (user's live world truths!)
        for cmd in list(active_cmds or []) + list(persistent_cmds or []):
            _scan_blob("/cmd", cmd, limit_per_blob=3)

        # 2. Active Lorebook character/world entries
        for lb in (lorebooks or []):
            if not isinstance(lb, dict):
                continue
            for ent in (lb.get("entries") or []):
                if not isinstance(ent, dict) or ent.get("enabled") is False:
                    continue
                t_nm = self._replace_vars(str(ent.get("name") or ent.get("title") or "").strip(), char_name, user_name)
                c_tx = str(ent.get("content") or ent.get("text") or "").strip()
                if c_tx:
                    _scan_blob(t_nm, c_tx, limit_per_blob=2)

        # 3. Character card sections (e.g. #ANNE - Valeria, #İKİZ KIZ KARDEŞ - Maria...) & sub-characters
        c_per = self._replace_vars(
            str((character or {}).get("persona") or (character or {}).get("description") or "").strip(),
            char_name,
            user_name,
        )
        if c_per:
            secs = self._extract_persona_character_sections(c_per, user_name=user_name)
            if secs:
                for sec_nm, sec_body in secs[:10]:
                    _scan_blob(sec_nm, sec_body, limit_per_blob=2)
            else:
                _scan_blob(char_name, c_per, limit_per_blob=3)
        for sc in ((character or {}).get("sub_characters") or [])[:8]:
            if isinstance(sc, dict) and sc.get("name"):
                _scan_blob(str(sc["name"]).strip(), sc.get("persona") or sc.get("description") or "", limit_per_blob=2)

        # 4. Saved memories mentioning relationships/kinship
        for m in (memories or [])[-25:]:
            if isinstance(m, dict) and m.get("content"):
                _scan_blob("", str(m["content"]), limit_per_blob=1)

        # 5. Active user persona relationship clues
        p_full = self._build_full_user_persona_block(persona, char_name, user_name, is_tr=is_tr)
        if p_full:
            _scan_blob(user_name, p_full, limit_per_blob=2)

        if not facts:
            return ""
        out_lines = []
        used = 0
        for f in facts[:max_items]:
            ln = f"- {f}"
            if out_lines and used + len(ln) > max_chars:
                break
            out_lines.append(ln)
            used += len(ln)
        return "\n".join(out_lines)

    def _build_active_character_anchor(
        self,
        character: dict,
        sub_character: dict,
        lorebooks: list,
        recent_scene_text: str,
        char_name: str,
        user_name: str,
        is_simulator: bool,
        memories: list = None,
        compact: bool = False,
        is_tr: bool = True,
        director_cmds: list = None,
        ambiguous=frozenset(),
    ) -> str:
        """Build a rich 3-pillar Depth-0 identity/appearance/personality+emotion reminder of active scene NPCs so LLMs never forget age, race, looks, personality, or feelings."""
        per_char_cap = 300 if compact else 440

        def _compact_profile(raw_txt: str, max_len: int = None) -> str:
            return self._compact_character_profile(
                raw_txt,
                max_len=(max_len or per_char_cap),
                physical_first=True,
                is_tr=is_tr,
            )

        anchors = []
        seen_names = set()
        cmd_blob = "\n".join(str(c) for c in (director_cmds or []) if c)
        full_scene_txt = (recent_scene_text or "") + ("\n" + cmd_blob if cmd_blob else "")
        haystack = self._tr_lower(full_scene_txt)
        haystack_ascii = self._tr_ascii_fold(full_scene_txt)
        mem_hay_parts = []
        for m in (memories or []):
            if not isinstance(m, dict):
                continue
            if m.get("is_pinned") or m.get("memory_type") == "user":
                mc = str(m.get("content") or "").strip()
                mo = " ".join(str(o) for o in (m.get("owners") or []) if o)
                if mc or mo:
                    mem_hay_parts.append(f"{mo} {mc}")
        mem_haystack = self._tr_lower("\n".join(mem_hay_parts))
        mem_haystack_ascii = self._tr_ascii_fold("\n".join(mem_hay_parts))
        max_anchors = 6

        def _name_in_text(nm: str, hay: str, hay_asc: str, extra_terms=None) -> bool:
            if not hay:
                return False
            terms = []
            nl = self._tr_lower(nm or "")
            full = self._tr_ascii_fold(CharacterPsychEngine.clean_character_name(nm))
            if full.partition(" ")[0] in ambiguous:
                return bool(full and re.search(r"(?<!\w)" + re.escape(full) + r"(?!\w)", hay_asc))
            if nl:
                terms.append(nl)
                for seg in re.split(r"[\s,./()\-–—]+", nl):
                    if len(seg) >= 3 and seg not in ("anne", "baba", "abla", "kız", "kardeş", "ikiz", "büyük", "küçük", "üvey", "bir", "ile"):
                        terms.append(seg)
            for et in (extra_terms or []):
                el = self._tr_lower(str(et or "").strip())
                if el and len(el) >= 3:
                    terms.append(el)
            for tm in terms:
                if tm in hay and re.search(r"(?<!\w)" + re.escape(tm) + r"(?!\w)", hay):
                    return True
                if len(tm) >= 4 and re.search(r"(?<!\w)" + re.escape(self._tr_ascii_fold(tm)) + r"(?!\w)", hay_asc):
                    return True
            return False

        def _name_in_scene(nm: str, extra_terms=None) -> bool:
            return _name_in_text(nm, haystack, haystack_ascii, extra_terms=extra_terms)

        def _name_in_memories(nm: str, extra_terms=None) -> bool:
            return _name_in_text(nm, mem_haystack, mem_haystack_ascii, extra_terms=extra_terms)

        # 1. Active group sub-character
        if isinstance(sub_character, dict):
            sn = str(sub_character.get("name") or "").strip()
            sp = self._replace_vars(
                sub_character.get("persona") or sub_character.get("description") or sub_character.get("title") or "",
                sn or char_name,
                user_name,
            )
            cp = _compact_profile(sp)
            if sn and cp:
                anchors.append(f"{sn}: {cp}")
                seen_names.add(self._tr_lower(sn))

        # 1b. Other group sub_characters present in the recent scene
        if isinstance((character or {}).get("sub_characters"), list) and haystack:
            for sc in character["sub_characters"]:
                if len(anchors) >= max_anchors:
                    break
                if not isinstance(sc, dict) or not sc.get("name"):
                    continue
                sn = str(sc["name"]).strip()
                sn_l = self._tr_lower(sn)
                if sn_l in seen_names or not _name_in_scene(sn):
                    continue
                sp = self._replace_vars(sc.get("persona") or sc.get("description") or sc.get("title") or "", sn, user_name)
                cp = _compact_profile(sp)
                if cp:
                    anchors.append(f"{sn}: {cp}")
                    seen_names.add(sn_l)

        # 2. Characters from Lorebooks explicitly present in the recent scene (kept[-8:] + current turn)
        mem_lb_candidates = []
        if lorebooks and (haystack or mem_haystack) and len(anchors) < max_anchors:
            for lb in lorebooks:
                if not isinstance(lb, dict):
                    continue
                for ent in (lb.get("entries") or []):
                    if len(anchors) >= max_anchors:
                        break
                    if not isinstance(ent, dict) or ent.get("enabled") is False:
                        continue
                    title = self._replace_vars(ent.get("name") or ent.get("title") or "", char_name, user_name).strip()
                    content = self._replace_vars(ent.get("content") or ent.get("text") or "", char_name, user_name).strip()
                    if not title or not content:
                        continue
                    t_low = self._tr_lower(title)
                    if t_low in seen_names or (user_name and t_low == self._tr_lower(user_name)):
                        continue
                    kws = ent.get("keywords") or ent.get("keys") or []
                    if isinstance(kws, str):
                        kws = [k.strip() for k in kws.split(",") if k.strip()]
                    kws_rep = [self._replace_vars(str(kw), char_name, user_name).strip() for kw in kws]
                    if _name_in_scene(title, extra_terms=kws_rep):
                        cp = _compact_profile(content)
                        if cp:
                            anchors.append(f"{title}: {cp}")
                            seen_names.add(t_low)
                    elif _name_in_memories(title, extra_terms=kws_rep):
                        mem_lb_candidates.append((title, t_low, content))
                if len(anchors) >= max_anchors:
                    break

        # 2b. Characters defined as sections inside multi-character simulator personas (e.g. Fam / Üvey / Free World)
        c_per_full = self._replace_vars(
            (character or {}).get("persona")
            or (character or {}).get("description")
            or (character or {}).get("personality")
            or "",
            char_name,
            user_name,
        ).strip()
        mem_sec_candidates = []
        if c_per_full and (haystack or mem_haystack) and len(anchors) < max_anchors:
            for sec_name, sec_body in self._extract_persona_character_sections(c_per_full, user_name=user_name):
                if len(anchors) >= max_anchors:
                    break
                sn_l = self._tr_lower(sec_name)
                if sn_l in seen_names:
                    continue
                if _name_in_scene(sec_name):
                    cp = _compact_profile(sec_body)
                    if cp:
                        anchors.append(f"{sec_name}: {cp}")
                        seen_names.add(sn_l)
                elif _name_in_memories(sec_name):
                    mem_sec_candidates.append((sec_name, sn_l, sec_body))

        # 2c. Second-pass: characters named in pinned/manual Memories fill any remaining anchor slots
        if len(anchors) < max_anchors:
            for nm, nm_l, body in (mem_lb_candidates + mem_sec_candidates):
                if len(anchors) >= max_anchors:
                    break
                if nm_l in seen_names:
                    continue
                cp = _compact_profile(body, max_len=min(per_char_cap, 340))
                if cp:
                    anchors.append(f"{nm}: {cp}")
                    seen_names.add(nm_l)

        # 3. Single-character card persona (always anchored in single-character mode, or fallback when simulator has no matched char)
        if not anchors or not is_simulator:
            if c_per_full and self._tr_lower(char_name) not in seen_names:
                cp = _compact_profile(c_per_full)
                if cp:
                    anchors.insert(0, f"{char_name}: {cp}")

        return "\n  • ".join(anchors[:max_anchors]) if len(anchors[:max_anchors]) > 1 else " | ".join(anchors[:max_anchors])

    @staticmethod
    def _coerce_rb_number(val):
        if val is None or isinstance(val, bool):
            return None
        if isinstance(val, (int, float)):
            return float(val)
        if isinstance(val, str):
            m = re.match(r"^\s*([+-]?\d+(?:\.\d+)?)\s*$", val)
            if m:
                try:
                    return float(m.group(1))
                except Exception:
                    return None
        return None

    @staticmethod
    def _strip_quoted_dialogue(text: str) -> str:
        """Remove spoken quoted dialogue so clock-skip and deterministic action detectors read only narration/actions."""
        if not text:
            return ""
        s = str(text)
        s = re.sub(r"\"[^\"\n]{1,600}\"", " ", s)
        s = re.sub(r"“[^”\n]{1,600}”", " ", s)
        return s

    @staticmethod
    def _sanitize_rb_json_str(raw: str) -> str:
        """Fix common LLM JSON syntax mistakes (+5 leading plus, code fences, trailing commas) without touching string contents."""
        s = (raw or "").strip()
        s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.I)
        s = re.sub(r"\s*```$", "", s).strip()
        if not s:
            return ""
        out = []
        in_str = False
        esc = False
        i = 0
        n = len(s)
        while i < n:
            ch = s[i]
            if in_str:
                out.append(ch)
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == "\"":
                    in_str = False
                i += 1
                continue
            if ch == "\"":
                in_str = True
                out.append(ch)
                i += 1
                continue
            # Strip illegal JSON unary '+' before numbers (e.g. {"delta": +5} -> {"delta": 5})
            if ch == "+" and i + 1 < n and s[i + 1].isdigit():
                prev_non_ws = ""
                for p in reversed(out):
                    if not p.isspace():
                        prev_non_ws = p
                        break
                if prev_non_ws in (":", ",", "[", ""):
                    i += 1
                    continue
            out.append(ch)
            i += 1
        cleaned = "".join(out)
        # Convert accidental range literals outside strings (e.g. {"delta": 5..45}) to a valid integer in range
        def _repl_range(m_rng):
            try:
                a_v, b_v = int(m_rng.group(1)), int(m_rng.group(2))
                lo_v, hi_v = min(a_v, b_v), max(a_v, b_v)
                return str(random.randint(lo_v, hi_v))
            except Exception:
                return m_rng.group(1)
        cleaned = re.sub(r"(?<=[:,\[\s])(-?\d+)\s*\.\.\s*\+?(-?\d+)(?=\s*[,}\]])", _repl_range, cleaned)
        cleaned = re.sub(r",\s*([}\]])", r"\1", cleaned)
        return cleaned

    def _parse_rulebook_update_json(self, text: str):
        """Extract & merge ALL <rulebook_update> JSON blocks (including truncated unclosed tags) and return (clean_text, upd_dict, had_tag)."""
        src = text or ""
        pattern = re.compile(r"<rulebook_update>\s*(.*?)\s*</rulebook_update>", re.S | re.I)
        matches = list(pattern.finditer(src))
        raw_candidates = [m.group(1).strip() for m in matches if m.group(1).strip()]
        had_tag = bool(matches)

        clean_text = pattern.sub("", src)
        # Also salvage unclosed <rulebook_update>{...} if max_tokens cut off the closing tag
        m_unclosed = re.search(r"<rulebook_update\b[^>]*>(.*)$", clean_text, flags=re.S | re.I)
        if m_unclosed:
            had_tag = True
            tail_raw = m_unclosed.group(1).strip()
            if tail_raw:
                raw_candidates.append(tail_raw)
            clean_text = clean_text[:m_unclosed.start()].strip()
        else:
            clean_text = re.sub(r"<rulebook_update\b.*$", "", clean_text, flags=re.S | re.I).strip()

        merged_upd = {}
        for cand in raw_candidates:
            san = self._sanitize_rb_json_str(cand)
            if not san:
                continue
            trials = [san]
            # Try outermost {...} substring and balanced-brace repair if truncated
            b_start = san.find("{")
            if b_start >= 0:
                sub = san[b_start:]
                b_end = sub.rfind("}")
                if b_end > 0:
                    trials.append(sub[: b_end + 1])
                open_b = sub.count("{") - sub.count("}")
                if 0 < open_b <= 4:
                    trials.append(re.sub(r",\s*$", "", sub) + ("}" * open_b))
            parsed_one = None
            for tr in trials:
                try:
                    p = json.loads(tr)
                    if isinstance(p, dict):
                        parsed_one = p
                        break
                except Exception:
                    # Fallback: repair single-quoted keys/strings like {'meters': {'para': {'delta': -50}}}
                    if "'" in tr and '"' not in tr:
                        try:
                            p2 = json.loads(tr.replace("'", '"'))
                            if isinstance(p2, dict):
                                parsed_one = p2
                                break
                        except Exception:
                            pass
            if isinstance(parsed_one, dict) and parsed_one:
                for k, v in parsed_one.items():
                    if k == "meters" and isinstance(v, dict):
                        merged_upd.setdefault("meters", {}).update(v)
                    else:
                        merged_upd[k] = v
        return clean_text, merged_upd, had_tag

    def _format_ai_row_hint(self, row: dict, char_name: str, user_name: str) -> str:
        if not isinstance(row, dict):
            return ""
        rid = str(row.get("id") or "").strip()
        eff = str(row.get("effect") or "change").lower()
        imp = row.get("impact", 0)
        if eff == "set":
            imp_s = f"set {imp}"
        elif eff == "rand" and row.get("impact_min") is not None and row.get("impact_max") is not None:
            lo = row.get("impact_min")
            hi = row.get("impact_max")
            imp_s = f"rastgele {lo}..{hi}"
        else:
            try:
                fimp = float(imp)
                imp_s = f"delta {int(fimp) if fimp.is_integer() else fimp}"
            except Exception:
                imp_s = str(imp)
        cond_s = self._replace_vars(str(row.get("condition") or rid or "").strip(), char_name, user_name)
        cond_s = re.sub(r"^" + re.escape(user_name) + r"\s+", "", cond_s, flags=re.I).rstrip(".")
        if rid:
            return f'row="{rid}" ({imp_s}): {cond_s[:160]}'
        return f"{cond_s[:160]} ({imp_s})"

    @staticmethod
    def _is_meter_ai_updatable(mdef: dict) -> bool:
        if not isinstance(mdef, dict):
            return False
        mtype = mdef.get("type") or "bar"
        if mtype == "text":
            return mdef.get("ai_enabled", True) is not False
        if mtype in ("bar", "pips", "number"):
            ai_cfg = mdef.get("ai")
            if isinstance(ai_cfg, dict) and ai_cfg.get("enabled") is False:
                return False
        if mdef.get("ai_enabled") is False:
            return False
        return True

    def _collect_rulebook_state(self, norm_rb: dict, snapshot: dict, char_name: str, user_name: str, auto_update: bool) -> dict:
        """Collect structured live state, active/mandatory rules, and update hints for system prompt, Depth-0, and auditor."""
        if not isinstance(norm_rb, dict):
            return {}
        meters = norm_rb.get("meters") or []
        snap_meters = (snapshot or {}).get("meters") or {}
        clock = (snapshot or {}).get("clock")

        state_parts = []
        compact_state = []
        audit_state = []
        active_rules = []
        mandatory_rules = []
        updatable_ids = []
        meter_update_hints = []
        select_options_hint = []
        catalog_items_hint = []
        d0_triggers = []
        empty_text_ids = []
        location_meter = story_location.meter(norm_rb)
        has_clock = False
        has_types = set()

        for m in meters:
            if not isinstance(m, dict) or not m.get("id"):
                continue
            mid = m["id"]
            mtype = m.get("type") or "bar"
            can_narrate = (m.get("tell_model") is not False)
            ai_ok = m is not location_meter and self._is_meter_ai_updatable(m)
            label = self._replace_vars(m.get("label") or mid, char_name, user_name)
            tracks_v = str(m.get("tracks") or "").strip().lower()
            owner_sfx = f" ({user_name})" if tracks_v == "user" else (f" ({char_name})" if tracks_v == "char" else "")
            label_disp = f"{label}{owner_sfx}" if (owner_sfx and self._tr_lower(owner_sfx.strip(" ()")) not in self._tr_lower(label)) else label
            st = snap_meters.get(mid) or {}
            if ai_ok or mtype == "clock":
                updatable_ids.append(mid)

            if mtype == "clock":
                has_clock = True
                has_types.add("clock")
                dt = _parse_clock_dt((clock or {}).get("at") or m.get("start"))
                wd_name = _TR_WEEKDAYS[dt.isoweekday() % 7]
                day_num = int((clock or {}).get("day") or 1)
                mins = dt.hour * 60 + dt.minute
                _, tod_lv = _match_tod_level(m.get("tod_levels") or [], mins)
                tod_lbl = f", {tod_lv.get('label')}" if tod_lv and tod_lv.get("label") else ""
                clk_lbl = (clock or {}).get("label") or dt.strftime("%Y-%m-%d · %H:%M")
                s_str = f"[{mid}] {label}: {wd_name} {clk_lbl} (Gün {day_num}{tod_lbl})"
                c_str = f"[{mid}]={wd_name} {dt.strftime('%H:%M')} (Gün {day_num}{tod_lbl})"
                audit_state.append(f"{mid}({label})={wd_name} {dt.strftime('%Y-%m-%d %H:%M')} Gün {day_num}")
                if can_narrate:
                    state_parts.append(s_str)
                    compact_state.append(c_str)
                    if tod_lv and tod_lv.get("instruction"):
                        inst = self._replace_vars(tod_lv["instruction"], char_name, user_name)
                        (mandatory_rules if tod_lv.get("override") else active_rules).append(inst)
                    day_lv = _match_level(m.get("day_levels") or [], day_num)
                    if day_lv and day_lv.get("instruction"):
                        inst = self._replace_vars(day_lv["instruction"], char_name, user_name)
                        (mandatory_rules if day_lv.get("override") else active_rules).append(inst)
            elif mtype == "text":
                tval = str(st.get("text") if st.get("text") is not None else (m.get("default") or "")).strip()
                t_disp = tval if tval else "(Boş — sahneden doldur)"
                audit_state.append(f"{mid}({label})={tval or '(Boş)'}")
                if not tval and ai_ok:
                    empty_text_ids.append(f"{mid} ({label})")
                if can_narrate:
                    state_parts.append(f"[{mid}] {label_disp}: {t_disp}")
                    compact_state.append(f"[{mid}]={tval[:36] if tval else '(Boş)'}")
                if auto_update and ai_ok:
                    has_types.add("text")
                    dh = self._replace_vars(str(m.get("detect_hint") or "").strip(), char_name, user_name)
                    if dh:
                        meter_update_hints.append(f"{mid} (text): {dh[:240]}")
                        d0_triggers.append(f"{mid}(text: {dh[:48]})")
                    else:
                        meter_update_hints.append(f"{mid} (text): {label} update with the current value (max 60 characters)")
                        d0_triggers.append(f"{mid}(text: {label[:32]})")
            elif mtype == "number":
                unit = m.get("unit") or ""
                val = st.get("value", m.get("default", 0))
                lv = _match_level(m.get("levels") or [], val)
                lv_lbl = f" ({lv.get('label')})" if lv and lv.get("label") else ""
                val_s = f"{val}{(' ' + unit) if unit else ''}"
                audit_state.append(f"{mid}({label})={val_s}")
                if can_narrate:
                    state_parts.append(f"[{mid}] {label_disp}: {val_s}{lv_lbl}")
                    compact_state.append(f"[{mid}]={val_s}")
                    if lv and lv.get("instruction"):
                        inst = self._replace_vars(lv["instruction"], char_name, user_name)
                        (mandatory_rules if lv.get("override") else active_rules).append(inst)
                ai_cfg = m.get("ai") if isinstance(m.get("ai"), dict) else {}
                if auto_update and ai_ok:
                    has_types.add("number")
                    if ai_cfg.get("extract_hint"):
                        eh = self._replace_vars(str(ai_cfg["extract_hint"]).strip(), char_name, user_name)
                        meter_update_hints.append(f"{mid} (delta): {eh[:240]}")
                        d0_triggers.append(f"{mid}(delta: {eh[:48]})")
                    elif ai_cfg.get("rows"):
                        has_types.add("rows")
                        row_parts = [self._format_ai_row_hint(r, char_name, user_name) for r in ai_cfg["rows"][:10] if isinstance(r, dict)]
                        row_parts = [rp for rp in row_parts if rp]
                        if row_parts:
                            meter_update_hints.append(f"{mid} (row or delta): " + " ; ".join(row_parts))
                        rids = [str(r.get("id")) for r in ai_cfg["rows"][:6] if isinstance(r, dict) and r.get("id")]
                        if rids:
                            d0_triggers.append(f"{mid}(row: {'/'.join(rids)})")
                    else:
                        meter_update_hints.append(f"{mid} (delta): {label}{(' (' + unit + ')') if unit else ''} use a negative delta for spending, positive for income")
                        d0_triggers.append(f"{mid}(delta)")
            elif mtype == "select":
                sel = st.get("selected") or m.get("default") or ""
                all_items = [it for it in (m.get("items") or []) if isinstance(it, dict)]
                sel_obj = next((it for it in all_items if it.get("id") == sel), None) if sel else None
                sel_lbl = self._replace_vars(str(sel_obj.get("label") if sel_obj else sel), char_name, user_name) if sel else "(Seçilmedi)"
                audit_state.append(f"{mid}({label})={sel_lbl}")
                opts_s = ", ".join(self._replace_vars(str(it.get("label") or it.get("id")), char_name, user_name) for it in all_items[:30]) if all_items else ""
                if can_narrate:
                    opts_inline = f" | Seçenekler: {opts_s}" if (opts_s and auto_update and ai_ok) else ""
                    state_parts.append(f"[{mid}] {label}: {sel_lbl}{opts_inline}")
                    compact_state.append(f"[{mid}]={sel_lbl}")
                    if sel_obj and sel_obj.get("instruction"):
                        (mandatory_rules if sel_obj.get("override") else active_rules).append(
                            self._replace_vars(sel_obj["instruction"], char_name, user_name)
                        )
                if all_items and auto_update and ai_ok:
                    has_types.add("select")
                    select_options_hint.append(f"{mid} ({label}): {opts_s}")
                if auto_update and ai_ok:
                    has_types.add("select")
                    dh = self._replace_vars(str(m.get("detect_hint") or "").strip(), char_name, user_name)
                    if dh:
                        meter_update_hints.append(f"{mid} (selected): {dh[:240]}")
                    elif all_items:
                        meter_update_hints.append(f"{mid} (selected): {label} if changed, select the matching option from the list")
                    d0_triggers.append(f"{mid}(selected: {label[:24]})")
            elif mtype in ("journal", "collection"):
                items_def = {it.get("id"): it for it in (m.get("items") or []) if isinstance(it, dict) and it.get("id")}
                cur_labels = []
                for it in (st.get("items") or []):
                    if not isinstance(it, dict) or not it.get("id"):
                        continue
                    idef = items_def.get(it["id"]) or {}
                    ilbl = self._replace_vars(it.get("label") or idef.get("label") or it["id"], char_name, user_name)
                    cnt = int(it.get("count") or 1)
                    cur_labels.append(f"{ilbl} x{cnt}" if cnt > 1 else ilbl)
                    if can_narrate and idef.get("instruction"):
                        active_rules.append(self._replace_vars(idef["instruction"], char_name, user_name))
                audit_state.append(f"{mid}({label})=[{', '.join(cur_labels[:6]) if cur_labels else 'Boş'}]")
                cat_s = ", ".join(f"{self._replace_vars(str(it.get('label') or iid), char_name, user_name)}[{iid}]" for iid, it in list(items_def.items())[:16]) if items_def else ""
                if can_narrate:
                    cat_inline = f" | Katalog: {cat_s}" if (cat_s and auto_update and ai_ok) else ""
                    state_parts.append(f"[{mid}] {label}: {', '.join(cur_labels[:12]) if cur_labels else 'Boş'}{cat_inline}")
                    if cur_labels:
                        compact_state.append(f"[{mid}]=[{', '.join(cur_labels[:4])}]")
                if auto_update and ai_ok:
                    has_types.add("collection")
                    if m.get("detect_hint"):
                        dh = self._replace_vars(str(m["detect_hint"]).strip(), char_name, user_name)
                        meter_update_hints.append(f"{mid} (add_item/remove_item): {dh[:240]}")
                    if cat_s:
                        catalog_items_hint.append(f"{mid}: {cat_s}")
                    d0_triggers.append(f"{mid}(add_item/remove_item)")
            elif mtype == "dice":
                sides = m.get("sides") or 20
                val = st.get("value", 0)
                lv = _match_level(m.get("levels") or [], val) if val else None
                audit_state.append(f"{mid}({label})={val}/{sides}")
                if can_narrate:
                    state_parts.append(f"[{mid}] {label}: {val}/{sides}" + (f" ({lv.get('label')})" if lv and lv.get("label") else ""))
                    if lv and lv.get("instruction"):
                        active_rules.append(self._replace_vars(lv["instruction"], char_name, user_name))
            else:
                mn = m.get("min", 0)
                mx = m.get("max", 100)
                val = st.get("value", m.get("default", mn))
                lv = _match_level(m.get("levels") or [], val)
                lv_lbl = f" ({lv.get('label')})" if lv and lv.get("label") else ""
                audit_state.append(f"{mid}({label})={val}/{mx}")
                if can_narrate:
                    state_parts.append(f"[{mid}] {label_disp}: {val}/{mx}{lv_lbl}")
                    compact_state.append(f"[{mid}]={val}/{mx}{lv_lbl}")
                    if lv and lv.get("instruction"):
                        inst = self._replace_vars(lv["instruction"], char_name, user_name)
                        (mandatory_rules if lv.get("override") else active_rules).append(inst)
                ai_cfg = m.get("ai") if isinstance(m.get("ai"), dict) else {}
                if auto_update and ai_ok:
                    has_types.add("bar")
                    if ai_cfg.get("rows"):
                        has_types.add("rows")
                        row_parts = [self._format_ai_row_hint(r, char_name, user_name) for r in ai_cfg["rows"][:10] if isinstance(r, dict)]
                        row_parts = [rp for rp in row_parts if rp]
                        if row_parts:
                            meter_update_hints.append(f"{mid} (row or delta): " + " ; ".join(row_parts))
                        rids = [str(r.get("id")) for r in ai_cfg["rows"][:6] if isinstance(r, dict) and r.get("id")]
                        if rids:
                            d0_triggers.append(f"{mid}(row: {'/'.join(rids)})")
                    elif ai_cfg.get("extract_hint") or m.get("detect_hint"):
                        eh = self._replace_vars(str(ai_cfg.get("extract_hint") or m.get("detect_hint") or "").strip(), char_name, user_name)
                        if eh:
                            meter_update_hints.append(f"{mid} (delta): {eh[:240]}")
                            d0_triggers.append(f"{mid}(delta: {eh[:40]})")

            # Evaluate per-meter conditional `rules` across ALL meter types (supports BOTH flat `condition`/`instruction` AND SpicyChat UI `when`/`then`)
            if can_narrate and isinstance(m.get("rules"), list):
                for mrule in m["rules"]:
                    if not isinstance(mrule, dict) or mrule.get("enabled") is False:
                        continue
                    then_obj = mrule.get("then") if isinstance(mrule.get("then"), dict) else {}
                    r_inst = self._replace_vars(str(mrule.get("instruction") or then_obj.get("instruction") or "").strip(), char_name, user_name)
                    if not r_inst:
                        continue
                    r_conds = []
                    if isinstance(mrule.get("conditions"), list) and mrule["conditions"]:
                        r_conds = [dict(c, meter_id=c.get("meter_id") or mid) for c in mrule["conditions"] if isinstance(c, dict)]
                    elif isinstance(mrule.get("condition"), dict):
                        c_one = dict(mrule["condition"])
                        c_one.setdefault("meter_id", mid)
                        r_conds = [c_one]
                    elif isinstance(mrule.get("when"), list) and mrule["when"]:
                        r_conds = [dict(c, meter_id=c.get("meter_id") or mid) for c in mrule["when"] if isinstance(c, dict)]
                    elif isinstance(mrule.get("when"), dict):
                        c_one = dict(mrule["when"])
                        c_one.setdefault("meter_id", mid)
                        r_conds = [c_one]
                    r_match = str(mrule.get("match") or "all").lower()
                    r_ok = (
                        True if not r_conds else (
                            any(_eval_rulebook_condition(c, snapshot, norm_rb=norm_rb) for c in r_conds)
                            if r_match == "any"
                            else all(_eval_rulebook_condition(c, snapshot, norm_rb=norm_rb) for c in r_conds)
                        )
                    )
                    is_override = bool(mrule.get("override") or then_obj.get("override"))
                    if r_ok:
                        (mandatory_rules if is_override else active_rules).append(r_inst)

        comb = norm_rb.get("combined_rules")
        if isinstance(comb, str) and comb.strip():
            mandatory_rules.append(self._replace_vars(comb.strip(), char_name, user_name))
        elif isinstance(comb, list):
            for cr in comb:
                if not isinstance(cr, dict) or cr.get("enabled") is False:
                    continue
                conds = cr.get("conditions") or []
                match_mode = str(cr.get("match") or "all").lower()
                cond_ok = (
                    True if not conds else (
                        any(_eval_rulebook_condition(c, snapshot, norm_rb=norm_rb) for c in conds)
                        if match_mode == "any"
                        else all(_eval_rulebook_condition(c, snapshot, norm_rb=norm_rb) for c in conds)
                    )
                )
                if cond_ok:
                    inst = self._replace_vars(cr.get("instruction") or "", char_name, user_name).strip()
                    if inst:
                        mandatory_rules.append(inst)

        def _dedup(seq):
            out, seen = [], set()
            for s in seq:
                k = s.strip().lower()
                if k and k not in seen:
                    seen.add(k)
                    out.append(s.strip())
            return out

        dedup_mandatory = _dedup(mandatory_rules)
        dedup_active = [r for r in _dedup(active_rules) if r.lower() not in {m.lower() for m in dedup_mandatory}]
        # Build 100% VALID JSON syntax reference lines (NO pseudo-JSON semicolons/Turkish prose inside {}, NO fake concrete numbers!)
        json_ops = []
        if "rows" in has_types:
            json_ops.append('kural satırı: {"meters": {"ID": {"row": "KURAL_ID"}}}')
        if "number" in has_types or "bar" in has_types:
            json_ops.append('sayı/bar değişimi: {"meters": {"ID": {"delta": SAYI}}}')
        if "select" in has_types:
            json_ops.append('konum/seçim: {"meters": {"ID": {"selected": "SECENEK"}}}')
        if "text" in has_types:
            json_ops.append('metin/kıyafet: {"meters": {"ID": {"text": "KISA_METIN"}}}')
        if "collection" in has_types:
            json_ops.append('envanter: {"meters": {"ID": {"add_item": "ESYA_ID"}}} veya {"remove_item": "ESYA_ID"}')
        if has_clock:
            json_ops.append('saat (yalnızca açık zaman değişiminde): {"clock_set": "SS:DD"} veya {"clock_add_minutes": DAKIKA}')
        json_ops_en = []
        if "rows" in has_types:
            json_ops_en.append('rule row: {"meters": {"ID": {"row": "ROW_ID"}}}')
        if "number" in has_types or "bar" in has_types:
            json_ops_en.append('number/bar change: {"meters": {"ID": {"delta": NUMBER}}}')
        if "select" in has_types:
            json_ops_en.append('select/location: {"meters": {"ID": {"selected": "OPTION"}}}')
        if "text" in has_types:
            json_ops_en.append('text/outfit: {"meters": {"ID": {"text": "SHORT_TEXT"}}}')
        if "collection" in has_types:
            json_ops_en.append('inventory: {"meters": {"ID": {"add_item": "ITEM_ID"}}}')
        if has_clock:
            json_ops_en.append('clock (only on explicit time change): {"clock_set": "HH:MM"} or {"clock_add_minutes": MINS}')
        schema_guide = " | ".join(json_ops)
        schema_guide_en = " | ".join(json_ops_en)
        example_json = '{"meters": {"ID": {"delta": SAYI}}}'
        return {
            "name": norm_rb.get("name") or "Rulebook",
            "description": self._replace_vars(str(norm_rb.get("description") or "").strip(), char_name, user_name)[:320],
            "state_parts": state_parts,
            "compact_state": compact_state,
            "audit_state": audit_state,
            "mandatory_rules": dedup_mandatory,
            "active_rules": dedup_active,
            "updatable_ids": updatable_ids,
            "meter_update_hints": meter_update_hints,
            "select_options_hint": select_options_hint,
            "catalog_items_hint": catalog_items_hint,
            "d0_triggers": d0_triggers,
            "empty_text_ids": empty_text_ids,
            "example_json": example_json,
            "schema_guide": schema_guide,
            "schema_guide_en": schema_guide_en,
            "has_clock": has_clock,
            "has_types": has_types,
        }

    def _format_rulebook_prompt(self, norm_rb: dict, snapshot: dict, char_name: str, user_name: str, auto_update: bool) -> str:
        info = self._collect_rulebook_state(norm_rb, snapshot, char_name, user_name, auto_update)
        if not info:
            return ""
        state_parts = info["state_parts"]
        dedup_mandatory = info["mandatory_rules"]
        dedup_active = info["active_rules"]
        meter_update_hints = info["meter_update_hints"]
        updatable_ids = info["updatable_ids"]

        lines = [
            f"### ACTIVE RULEBOOK SYSTEM ({info['name']}) — HARD WORLD CANON & LIVE MECHANICS",
        ]
        if info.get("description"):
            lines.append(f"**System Scope:** {info['description']}")
        if state_parts:
            lines.append(
                "**Current Live State (`[id]` Value — NEVER contradict):**\n"
                + "\n".join(f"- {sp}" for sp in state_parts)
            )
        if dedup_mandatory:
            lines.append(
                "**MANDATORY ACTIVE RULES (MUST REFLECT IN THE STORY — ZERO VIOLATIONS):**\n"
                + "\n".join(f"{i + 1}. {r}" for i, r in enumerate(dedup_mandatory[:25]))
            )
        if dedup_active:
            lines.append(
                "**Active State Effects (Shape scene, lighting, options & reactions to match):**\n"
                + "\n".join(f"- {r}" for r in dedup_active[:30])
            )
        lines.append(
            "STORY <-> RULEBOOK SYNC LOCK (MANDATORY): Live clock (day/night lighting), location, outfit/appearance, money/debt "
            "(if funds are insufficient, purchase FAILS / card declines — NEVER conjure money!), physical meters (hunger/energy/sleep/drunkenness/injury) and active rules "
            "MUST BE LIVED OUT 100% IN THE STORY. NEVER contradict meters! Do NOT dump raw stat tables into story text unless a mandatory rule explicitly asks for it."
        )
        if auto_update and updatable_ids:
            if meter_update_hints:
                lines.append(
                    "**Meter Update Conditions (ONLY apply if actually completed this turn — NEVER for proposals/wishes/refusals):**\n"
                    + "\n".join("- " + h for h in meter_update_hints[:35])
                )
            clock_rule = (
                "Update clock ONLY if user explicitly set a time/skipped time (`\"clock_set\": \"HH:MM\"`) or concrete time elapsed (`\"clock_add_minutes\": MINS`); DO NOT touch clock in normal chat! "
                if info.get("has_clock")
                else ""
            )
            lines.append(
                "**MANDATORY HIDDEN RULEBOOK UPDATE TAG (APPEND AT THE VERY END OF EVERY REPLY — HIDDEN FROM USER, EXEMPT FROM TURKISH-ONLY RULE):**\n"
                + clock_rule
                + "Immediately after finishing the story, append one single-line valid JSON tag `<rulebook_update>...</rulebook_update>`:\n"
                + "- If NO meter actually changed this turn (proposals/refusals do NOT count!), output exact `<rulebook_update>{\"meters\":{}}</rulebook_update>`.\n"
                + "- If a real completed change happened (actual money spent `-` / earned `+`, real location/outfit/partner/item change, triggered row, explicit time jump), include ONLY changed meters.\n"
                + f"- Valid JSON formats: {info['schema_guide_en']}\n"
                + f"- Valid Meter IDs: {', '.join(updatable_ids[:35])}.\n"
                + "- JSON RULES: Double quotes only, NO leading '+' on numbers (`5`, NOT `+5`), NEVER hallucinate fake deltas or clock jumps."
            )
        return "\n".join(l for l in lines if l)

    def _build_rulebook_depth0_block(self, norm_rb: dict, snapshot: dict, char_name: str, user_name: str, auto_update: bool, is_tr: bool = True, is_continuation: bool = False) -> str:
        """Ultra-compact, SWA-friendly English Depth-0 Rulebook live state anchor (no verbose trigger duplication — full trigger guide lives in System Prompt!)."""
        info = self._collect_rulebook_state(norm_rb, snapshot, char_name, user_name, auto_update)
        if not info:
            return ""
        lines = []
        cs = info["compact_state"][:30]
        state_chunks = [" | ".join(cs[i : i + 5]) for i in range(0, len(cs), 5)]
        if state_chunks:
            lines.append(f"- LIVE RULEBOOK ({info['name']} — MUST MATCH 100%):")
            for sc in state_chunks:
                lines.append(f"  * {sc}")
        if info["mandatory_rules"]:
            lines.append("- MANDATORY RULEBOOK RULES: " + " | ".join(info["mandatory_rules"][:10])[:480])
        if info["active_rules"]:
            lines.append("- ACTIVE EFFECTS: " + " | ".join(info["active_rules"][:5])[:360])
        if auto_update and info["updatable_ids"]:
            empty_note = (f" Fill empty text ({', '.join(info['empty_text_ids'][:3])}) if shown." if (info["empty_text_ids"] and not is_continuation) else "")
            short_ops = []
            if "rows" in info.get("has_types", ()):
                short_ops.append('{"row":"ID"}')
            if "number" in info.get("has_types", ()) or "bar" in info.get("has_types", ()):
                short_ops.append('{"delta":N}')
            if "select" in info.get("has_types", ()):
                short_ops.append('{"selected":"OPT"}')
            if "text" in info.get("has_types", ()):
                short_ops.append('{"text":"TXT"}')
            if "collection" in info.get("has_types", ()):
                short_ops.append('{"add_item":"ID"}')
            clk_hint = ' ; time jump only: "clock_set":"HH:MM"' if info.get("has_clock") else ""
            if is_continuation:
                lines.append("- RULEBOOK TAG: Append `<rulebook_update>{\"meters\":{...}}</rulebook_update>` only if a completed change occurred.")
            else:
                lines.append(
                    f"- HIDDEN RULEBOOK TAG (END OF REPLY): `<rulebook_update>{{\"meters\":{{...}}}}</rulebook_update>` "
                    f"(`{{\"meters\":{{}}}}` if unchanged; ops: {'/'.join(short_ops)}{clk_hint}; completed events only).{empty_note}"
                )
        return "\n".join(lines)

    def _preview_rulebook_snapshot_for_prompt(self, norm_rb: dict, snapshot: dict, user_message: str, char_name: str = "", user_name: str = "") -> dict:
        """Non-destructively preview user-initiated time skips / location moves (e.g. ***Sabah olur...*** / Saat 12 oldu) so prompt rules fire on THIS turn."""
        if not isinstance(norm_rb, dict) or not isinstance(snapshot, dict) or not user_message:
            return snapshot
        prev = copy.deepcopy(snapshot)
        meters = norm_rb.get("meters") or []
        clock_meter = next((m for m in meters if isinstance(m, dict) and m.get("type") == "clock"), None)
        if clock_meter and clock_meter.get("detect_skips", True):
            start_str = str(clock_meter.get("start") or "2026-01-01T09:00")
            clk = dict(prev.get("clock") or {"at": start_str, "day": 1})
            old_dt = _parse_clock_dt(clk.get("at") or start_str)
            sk_mins, sk_set = self._detect_turkish_clock_skip(user_message, old_dt, is_user_msg=True)
            new_dt = None
            if isinstance(sk_set, str) and re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", sk_set):
                new_dt = _parse_clock_dt(sk_set)
            elif isinstance(sk_mins, (int, float)) and sk_mins != 0:
                new_dt = old_dt + datetime.timedelta(minutes=int(sk_mins))
            if new_dt is not None and new_dt != old_dt:
                day_diff = (new_dt.date() - old_dt.date()).days
                new_day = max(1, int(clk.get("day") or 1) + day_diff)
                new_at = new_dt.strftime("%Y-%m-%dT%H:%M")
                prev["clock"] = {
                    "at": new_at,
                    "day": new_day,
                    "minute_of_day": new_dt.hour * 60 + new_dt.minute,
                    "label": new_at.replace("T", " · "),
                }
        story_location.apply(norm_rb, prev, user_message, char_name, user_name)
        return prev

    _TR_NUM_HOURS = {
        "bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6,
        "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10, "on bir": 11, "on iki": 12,
        "on üç": 13, "on dört": 14, "on beş": 15, "on altı": 16, "on yedi": 17,
        "on sekiz": 18, "on dokuz": 19, "yirmi": 20, "yirmi bir": 21, "yirmi iki": 22, "yirmi üç": 23,
    }

    def _detect_turkish_clock_skip(self, text: str, cur_dt: datetime.datetime, is_user_msg: bool = False):
        """Detect explicit Turkish time skips & clock declarations (e.g. 'Saat 12 oldu', '***Sabah olur***', 'saat 14:30')."""
        if not text:
            return None, None
        raw_s = str(text)
        beats = re.findall(r"\*\*\*(.+?)\*\*\*", raw_s, flags=re.S)
        narr_only = self._strip_quoted_dialogue(raw_s)
        targets = []
        if beats:
            targets.append((self._tr_lower(" ".join(beats)), True))
        # On bot replies, ONLY trust explicit ***...*** scene beats so casual bot prose/flashbacks/plans NEVER jump the clock!
        if is_user_msg:
            if narr_only.strip():
                targets.append((self._tr_lower(narr_only), False))
            if raw_s.strip():
                raw_low = self._tr_lower(raw_s)
                if not targets or raw_low != targets[-1][0]:
                    targets.append((raw_low, False))

        def _jump_to_hour(hour: int, minute: int, force_next_day: bool = False):
            hour = hour % 24
            cand = cur_dt.replace(hour=hour, minute=minute)
            if force_next_day or cand < cur_dt:
                cand = (cur_dt + datetime.timedelta(days=1)).replace(hour=hour, minute=minute)
            elif cand == cur_dt:
                return None, None
            return None, cand.strftime("%Y-%m-%dT%H:%M")

        def _adjust_period(hh: int, ctx_before: str) -> int:
            cb = ctx_before or ""
            if re.search(r"\b(akşam|öğleden\s+sonra)\b", cb) and 1 <= hh <= 11:
                return hh + 12
            if re.search(r"\bgece\b", cb) and hh == 12:
                return 0
            if re.search(r"\bgece\b", cb) and 7 <= hh <= 11:
                return hh + 12
            return hh

        # Declarative Turkish clock verbs (excludes future plans like "saat 12'de buluşalım", "yarın saat 12:00'de toplantı var", "saat 12 olunca")
        _DECL_END = r"(?:\s*(?:oldu|olur|olmuş|olmuştu|geldi|geliyor|geçti|geçiyor|vurdu|gösteriyor|gösteriyordu|bile|artık)\b|\s*['’]?(?:ye|ya|e|a)\s+(?:geldi|geliyor|yaklaştı)|\s*['’]?(?:yi|yı|i|ı)\s+(?:geçti|geçiyor))"
        _FUTURE_GUARD = r"^\s*(?:olunca|olursa|olduğunda|gibi\s+buluş|['’]?(?:de|da|te|ta)\s+(?:(?:\w+\s+){0,3})?(?:var|vardı|olacak|buluş|görüş|gider|gidecek|gelir|gelecek|başla|çık|git|toplan|oyna|kalk|uç|yap)|['’]?(?:den|dan|ten|tan)\s+(?:sonra|önce|itibaren)|için|kadar|mı|mi)\b"
        _BEFORE_TIME_GUARD = r"\b(?:yarın|dün|geçen|haftaya|önceki|ertesi\s+hafta|hatırl\w*)\s*(?:sabah|öğlen?|öğleden\s+sonra|akşam|gece)?\s*$"
        _REL_FUTURE_GUARD = r"^\s*(?:(?:bir|iki|üç|bu|o|bizim|senin|benim)?\s*(?:maç|toplantı|ders|buluşma|randevu|sınav|uçuş|parti|etkinlik|program|yemek|gezi)\w*\s+(?:var|vardı|olacak|başla)|var|vardı|olacak|kalmış|kaldı|buluş|görüş|gider|gidecek|gidelim|gelir|gelecek|gelelim|yapacağ|yapalım|başlayacak|için|kadar|\?)"
        _PAST_CTX_GUARD = r"\b(?:dün|geçen|önceki|hatırl\w*|anlat\w*|demişti|söylemişti|planla\w*)\s*$"

        def _is_guarded_rel(full_t: str, m_obj, is_b: bool) -> bool:
            if is_b:
                return False
            after_s = full_t[m_obj.end() : m_obj.end() + 55]
            before_s = full_t[max(0, m_obj.start() - 35) : m_obj.start()]
            if re.search(_REL_FUTURE_GUARD, after_s):
                return True
            if re.search(_PAST_CTX_GUARD, before_s):
                return True
            return False

        for t, is_beat in targets:
            if not t:
                continue
            # 1a. Explicit HH:MM / HH.MM (in ***...***, narration with declarative verb, OR direct user message)
            for m_hm in re.finditer(r"\b(?:(sabah|öğlen?|öğleden\s+sonra|akşam|gece)\s+)?saat\s+(\d{1,2})[:.](\d{2})\b", t):
                hh, mm = int(m_hm.group(2)), int(m_hm.group(3))
                after = t[m_hm.end() : m_hm.end() + 55]
                before = t[max(0, m_hm.start() - 35) : m_hm.start()]
                if not (0 <= hh <= 23 and 0 <= mm <= 59):
                    continue
                if not is_beat and (re.search(_FUTURE_GUARD, after) or re.search(_BEFORE_TIME_GUARD, before)):
                    continue
                if is_beat or is_user_msg or re.match(_DECL_END, after):
                    hh = _adjust_period(hh, m_hm.group(1) or t[max(0, m_hm.start() - 25) : m_hm.start()])
                    return _jump_to_hour(hh, mm, force_next_day=False)

            # 1b. Integer hour + optional buçuk ("saat 12 oldu", "şu an saat 12", "artık saat 14", "saat 12 buçuk oldu", "akşam saat 8 oldu", "saat 9'a geldi")
            for m_hr in re.finditer(r"\b(?:(sabah|öğlen?|öğleden\s+sonra|akşam|gece)\s+)?saat\s+(\d{1,2})(?:\s+(buçuk|çeyrek))?\b", t):
                hh = int(m_hr.group(2))
                frac = m_hr.group(3) or ""
                mm = 30 if frac == "buçuk" else (15 if frac == "çeyrek" else 0)
                after = t[m_hr.end() : m_hr.end() + 55]
                before = t[max(0, m_hr.start() - 35) : m_hr.start()]
                if not (0 <= hh <= 24):
                    continue
                if hh == 24:
                    hh = 0
                if not is_beat and (re.search(_FUTURE_GUARD, after) or re.search(_BEFORE_TIME_GUARD, before)):
                    continue
                is_now_pref = bool(re.search(r"\b(?:şu\s+an|şimdi|artık|saati)\s*$", before))
                if is_beat or is_now_pref or re.match(_DECL_END, after):
                    hh = _adjust_period(hh, m_hr.group(1) or t[max(0, m_hr.start() - 25) : m_hr.start()])
                    return _jump_to_hour(hh, mm, force_next_day=False)

            # 1c. Spelled-out Turkish hour ("saat on iki oldu", "akşam saat sekiz oldu")
            words_pat = "|".join(sorted(self._TR_NUM_HOURS.keys(), key=len, reverse=True))
            for m_wr in re.finditer(r"\b(?:(sabah|öğlen?|öğleden\s+sonra|akşam|gece)\s+)?saat\s+(" + words_pat + r")(?:\s+(buçuk))?\b", t):
                hh = self._TR_NUM_HOURS.get(m_wr.group(2))
                mm = 30 if m_wr.group(3) == "buçuk" else 0
                after = t[m_wr.end() : m_wr.end() + 55]
                before = t[max(0, m_wr.start() - 35) : m_wr.start()]
                if hh is None or (not is_beat and (re.search(_FUTURE_GUARD, after) or re.search(_BEFORE_TIME_GUARD, before))):
                    continue
                if is_beat or re.match(_DECL_END, after):
                    hh = _adjust_period(hh, m_wr.group(1) or t[max(0, m_wr.start() - 25) : m_wr.start()])
                    return _jump_to_hour(hh, mm, force_next_day=False)

            # 2. Relative/named Turkish time jumps (with future/plan & flashback guards outside ***...***)
            m_rel = re.search(r"\b(ertesi\s+sabah|yarın\s+sabah|ertesi\s+gün\s+sabah)\b", t)
            if m_rel and not _is_guarded_rel(t, m_rel, is_beat):
                return _jump_to_hour(9, 0, force_next_day=True)
            m_rel = re.search(r"\b(sabah\s+olur|sabah\s+oldu|sabaha\s+uyandı|sabaha\s+uyandım|sabah\s+uyanır|sabaha\s+kadar\s+uyud\w*|güneş\s+doğar|gün\s+ağarır)\b", t)
            if m_rel and not _is_guarded_rel(t, m_rel, is_beat):
                return _jump_to_hour(9, 0, force_next_day=(cur_dt.hour >= 6))
            m_rel = re.search(r"\b(ertesi\s+akşam|yarın\s+akşam|ertesi\s+gün\s+akşam)\b", t)
            if m_rel and not _is_guarded_rel(t, m_rel, is_beat):
                return _jump_to_hour(19, 30, force_next_day=True)
            m_rel = re.search(r"\b(öğle\s+olur|öğlen\s+olur|öğle\s+oldu|öğlen\s+oldu|öğle\s+vakti\s+ol)\b", t)
            if m_rel and not _is_guarded_rel(t, m_rel, is_beat):
                return _jump_to_hour(13, 0, force_next_day=(cur_dt.hour >= 13))
            m_rel = re.search(r"\b(akşam\s+olur|akşam\s+oldu|hava\s+kararır|hava\s+karardı)\b", t)
            if m_rel and not _is_guarded_rel(t, m_rel, is_beat):
                return _jump_to_hour(19, 30, force_next_day=(cur_dt.hour >= 19))
            m_rel = re.search(r"\b(gece\s+yarısı\s+olur|gece\s+yarısı\s+oldu)\b", t)
            if m_rel and not _is_guarded_rel(t, m_rel, is_beat):
                return _jump_to_hour(0, 0, force_next_day=True)
            m_rel = re.search(r"\b(gece\s+olur|gece\s+oldu)\b", t)
            if m_rel and not _is_guarded_rel(t, m_rel, is_beat):
                return _jump_to_hour(23, 0, force_next_day=(cur_dt.hour >= 23))
            m_rel = re.search(r"\b(ertesi\s+gün|bir\s+gün\s+(?:sonra|geçti|geçer))\b", t)
            if m_rel and not _is_guarded_rel(t, m_rel, is_beat):
                return 1440, None
            m_days = re.search(r"\b(\d{1,2})\s+gün\s+(?:sonra|geçti|geçer)\b", t)
            if m_days and not _is_guarded_rel(t, m_days, is_beat):
                return min(30, max(1, int(m_days.group(1)))) * 1440, None
            m_hrs = re.search(r"\b(\d{1,2})\s+saat\s+(?:sonra|geçti|geçer)\b", t)
            if m_hrs and not _is_guarded_rel(t, m_hrs, is_beat):
                return min(24, max(1, int(m_hrs.group(1)))) * 60, None
            m_rel = re.search(r"\b(bir\s+saat\s+(?:sonra|geçti|geçer))\b", t)
            if m_rel and not _is_guarded_rel(t, m_rel, is_beat):
                return 60, None
            m_rel = re.search(r"\b(birkaç\s+saat\s+(?:sonra|geçti|geçer)|saatler\s+(?:sonra|geçti|geçer))\b", t)
            if m_rel and not _is_guarded_rel(t, m_rel, is_beat):
                return 180, None
            m_rel = re.search(r"\b(yarım\s+saat\s+(?:sonra|geçti|geçer))\b", t)
            if m_rel and not _is_guarded_rel(t, m_rel, is_beat):
                return 30, None
            m_mins = re.search(r"\b(\d{1,3})\s+(?:dakika|dk)\s+(?:sonra|geçti|geçer)\b", t)
            if m_mins and not _is_guarded_rel(t, m_mins, is_beat):
                return min(360, max(1, int(m_mins.group(1)))), None
        return None, None

    def _apply_trigger_effect(self, new_snap: dict, target_mid: str, mdef: dict, eff: dict):
        if not isinstance(eff, dict) or not mdef:
            return
        kind = str(eff.get("kind") or "change").lower()
        mtype = mdef.get("type") or "bar"
        cur = dict(new_snap["meters"].get(target_mid) or {"value": mdef.get("default", mdef.get("min", 0))})
        dec = int(mdef.get("decimals") or 0)

        def _fmt_num(v):
            if mtype == "number" and dec > 0:
                return round(float(v), dec)
            return int(round(float(v))) if float(v).is_integer() else round(float(v), 2)

        if mtype == "text":
            if kind == "set" and eff.get("text") is not None:
                old_t = str(cur.get("text") or "")
                new_t = str(eff["text"])
                if new_t != old_t:
                    cur["text_from"] = old_t
                    cur["text"] = new_t
            elif kind == "reset":
                cur["text"] = str(mdef.get("default") or "")
        elif mtype == "select":
            if kind in ("set", "select") and (eff.get("selected") or eff.get("item_id")):
                ns = str(eff.get("selected") or eff.get("item_id"))
                if ns != cur.get("selected"):
                    cur["selected"] = ns
                    cur["value"] = 1
                    cur["turn_item_id"] = ns
            elif kind == "reset":
                cur["selected"] = str(mdef.get("default") or "")
                cur["value"] = 1 if cur["selected"] else 0
        elif mtype in ("collection", "journal"):
            items = list(cur.get("items") or [])
            if kind == "add_item" and eff.get("item_id"):
                iid = str(eff["item_id"])
                ex = next((it for it in items if isinstance(it, dict) and it.get("id") == iid), None)
                if ex:
                    ex["count"] = int(ex.get("count") or 1) + int(eff.get("count") or 1)
                    ex["delta"] = int(eff.get("count") or 1)
                else:
                    items.append({"id": iid, "count": int(eff.get("count") or 1), "delta": int(eff.get("count") or 1)})
                cur["delta"] = int(cur.get("delta") or 0) + 1
            elif kind == "remove_item" and eff.get("item_id"):
                iid = str(eff["item_id"])
                before = len(items)
                items = [it for it in items if not (isinstance(it, dict) and it.get("id") == iid)]
                if len(items) < before:
                    cur["delta"] = int(cur.get("delta") or 0) - 1
            cur["items"] = items
            cur["value"] = len(items)
        else:
            old_v = float(cur.get("value") if cur.get("value") is not None else mdef.get("default", mdef.get("min", 0)))
            new_v = old_v
            if kind == "change" and isinstance(eff.get("delta"), (int, float)):
                new_v = old_v + float(eff["delta"])
            elif kind == "set" and isinstance(eff.get("value"), (int, float)):
                new_v = float(eff["value"])
            elif kind == "multiply" and isinstance(eff.get("factor", eff.get("value")), (int, float)):
                new_v = old_v * float(eff.get("factor", eff.get("value")))
            elif kind == "divide":
                div = float(eff.get("divisor", eff.get("value", 1)) or 1)
                if div != 0:
                    new_v = old_v / div
            elif kind == "clamp":
                cmin = eff.get("min")
                cmax = eff.get("max")
                if isinstance(cmin, (int, float)):
                    new_v = max(float(cmin), new_v)
                if isinstance(cmax, (int, float)):
                    new_v = min(float(cmax), new_v)
            elif kind == "reset":
                new_v = float(mdef.get("default", mdef.get("min", 0)))
            if mtype not in ("number", "clock"):
                mn = float(mdef.get("min", 0))
                mx = float(mdef.get("max", 100))
                new_v = max(mn, min(mx, new_v))
            elif mtype == "number":
                if mdef.get("min") is not None:
                    new_v = max(float(mdef["min"]), new_v)
                elif mdef.get("spendable") is True and new_v < 0:
                    new_v = 0.0
                if mdef.get("max") is not None:
                    new_v = min(float(mdef["max"]), new_v)
            nv = _fmt_num(new_v)
            diff = _fmt_num(float(nv) - old_v)
            cur["value"] = nv
            if diff != 0:
                cur["delta"] = _fmt_num(float(cur.get("delta") or 0) + float(diff))
        new_snap["meters"][target_mid] = cur

    def _turn_has_time_evidence(self, user_message: str, bot_reply: str) -> tuple:
        """Return (has_explicit_clock_or_skip, has_mild_duration_cue) to reject hallucinated LLM clock jumps."""
        u_raw = str(user_message or "")
        b_raw = str(bot_reply or "")
        u_low = self._tr_lower(u_raw)
        beats = re.findall(r"\*\*\*(.+?)\*\*\*", f"{u_raw}\n{b_raw}", flags=re.S)
        beats_low = self._tr_lower(" ".join(beats))
        exp_pat = (
            r"(?:\bsaat\s+\d{1,2}|\b\d{1,2}[:.]\d{2}\b|\b(?:sabah|öğlen?|akşam|gece|gece\s+yarısı)\s+(?:oldu|olur|uyan|uyandı|vakti)\b|"
            r"\b(?:ertesi\s+(?:gün|sabah|akşam)|yarın\s+(?:sabah|akşam)|bir\s+gün\s+sonra|güneş\s+doğ|gün\s+ağar|hava\s+karar)\b|"
            r"\b(?:\d+\s+(?:saat|dakika|gün)\s+sonra|yarım\s+saat|birkaç\s+saat|saatler\s+sonra|uyudu|uyuyakaldı|deliksiz\s+uy)\b|"
            r"\b(?:o'clock|next\s+morning|hours?\s+later|minutes?\s+later|the\s+next\s+day)\b)"
        )
        has_explicit = bool(re.search(exp_pat, u_low) or (beats_low and re.search(exp_pat, beats_low)))
        mild_pat = (
            r"\b(?:kahvaltı|öğle\s+yemeği|akşam\s+yemeği|yemek\s+ye|duş\s+al|hazırlan|antrenman|maç\s+oyna|toplantı|"
            r"yolculuk|alışveriş|yürüyüş|dinlen|uyku|uyudu|uyur|film\s+izle|seans|fizyoterapi|dakika|saat\s+sür)\b"
        )
        combined_narr = self._tr_lower(self._strip_quoted_dialogue(f"{u_raw}\n{b_raw}"))
        has_mild = bool(re.search(mild_pat, combined_narr) or re.search(mild_pat, u_low))
        return has_explicit, has_mild

    def _turn_needs_rulebook_audit(
        self,
        norm_rb: dict,
        prev_snapshot: dict,
        user_message: str,
        bot_reply: str,
        char_name: str = "",
        user_name: str = "",
    ) -> bool:
        """Fast textual evidence pre-check so utility Rulebook auditor NEVER runs on uneventful small talk."""
        if not isinstance(norm_rb, dict):
            return False
        u_raw = str(user_message or "")
        b_raw = str(bot_reply or "")
        turn_all = f"{u_raw}\n{b_raw}".strip()
        if len(turn_all) < 12:
            return False
        t_low = self._tr_lower(turn_all)
        narr_low = self._tr_lower(self._strip_quoted_dialogue(turn_all))
        place_meter = story_location.meter(norm_rb)
        meters = [m for m in norm_rb.get("meters") or [] if m is not place_meter]
        snap_m = (prev_snapshot or {}).get("meters") or {}

        has_clock = any(isinstance(m, dict) and m.get("type") == "clock" for m in meters)
        has_number = any(isinstance(m, dict) and m.get("type") == "number" and self._is_meter_ai_updatable(m) for m in meters)
        has_text = any(isinstance(m, dict) and m.get("type") == "text" and self._is_meter_ai_updatable(m) for m in meters)
        has_coll = any(isinstance(m, dict) and m.get("type") in ("collection", "journal") and self._is_meter_ai_updatable(m) for m in meters)

        # 1. Explicit time/clock cue or ***...*** story beat
        if has_clock:
            exp_t, _ = self._turn_has_time_evidence(u_raw, b_raw)
            if exp_t or "***" in turn_all:
                return True

        # 2. Money / currency / transaction cue
        if has_number and re.search(
            r"(?:₺|€|\$|\btl\b|\blira\b|\beuro\b|\bdolar\b|\bpara\b|\bharca|\böde|\bsatın\s+al|\bkazan|\bmaaş|\bfatura|\bhesab|\bborç|\bkredi|\bbahşiş|\bfiyat|\bücret)",
            t_low,
        ) and re.search(r"\d", t_low):
            return True

        # 4. Empty required text meter OR outfit/appearance change cue
        if has_text:
            for m in meters:
                if not isinstance(m, dict) or m.get("type") != "text" or not self._is_meter_ai_updatable(m):
                    continue
                cur_t = str((snap_m.get(m.get("id")) or {}).get("text") or "").strip()
                if not cur_t and len(turn_all) >= 40:
                    return True
            if re.search(
                r"\b(?:kıyafet|elbise|tişört|pantolon|etek|ceket|gömlek|pijama|şort|etek|üniforma|iç\s+çamaşır|soyun|giyin|giydi|çıkardı|üzerinde|üstünde)\b",
                t_low,
            ):
                return True

        # 5. Inventory / item gain or loss cue
        if has_coll and re.search(
            r"\b(?:satın\s+al|envanter|çanta|eşya|anahtar|silah|bıçak|telefon|ilaç|yüzük|hediye|paket|belge|kart|verdi|uzattı|buldu|kaybetti|kullandı)\b",
            narr_low,
        ):
            return True

        # 6. Domain action cues matching bar/number AI row conditions
        _TR_STOP = {
            "için", "olarak", "birlikte", "kadar", "gibi", "daha", "çok", "sonra", "önce", "karşı",
            "üzerine", "tarafından", "ancak", "fakat", "veya", "yada", "olan", "olur", "oldu",
            "etmek", "eder", "etti", "yapar", "yaptı", "halinde", "durumunda", "zaman", "sadece",
            "değil", "kendi", "kullanıcı", "karakter", "oyuncu", "sahne", "mesaj", "turu", "turda",
        }
        cond_tokens = set()
        for m in meters:
            if not isinstance(m, dict) or not self._is_meter_ai_updatable(m):
                continue
            ai_cfg = m.get("ai") if isinstance(m.get("ai"), dict) else {}
            for r in (ai_cfg.get("rows") or []):
                if isinstance(r, dict) and r.get("condition"):
                    c_txt = self._tr_lower(self._replace_vars(str(r["condition"]), char_name, user_name))
                    for w in re.findall(r"[a-zA-Z\u00C0-\u024F]{5,}", c_txt):
                        if w not in _TR_STOP:
                            cond_tokens.add(w[:6])
        if cond_tokens:
            turn_stems = {w[:6] for w in re.findall(r"[a-zA-Z\u00C0-\u024F]{5,}", t_low) if w not in _TR_STOP}
            if len(cond_tokens & turn_stems) >= 2:
                return True
        return False

    def _audit_rulebook_with_utility_llm(
        self,
        norm_rb: dict,
        prev_snapshot: dict,
        user_message: str,
        bot_reply: str,
        char_name: str,
        user_name: str,
    ) -> dict:
        """Safety-net JSON-only Rulebook auditor (ONLY invoked when textual evidence exists; zero fake numbers in prompt)."""
        if not isinstance(norm_rb, dict):
            return {}
        info = self._collect_rulebook_state(norm_rb, prev_snapshot, char_name, user_name, auto_update=True)
        if not info or not info.get("updatable_ids"):
            return {}
        sys_p = (
            "You are an ultra-strict RPG Rulebook JSON auditor. Return ONLY a single-line valid JSON object for meters that EXPLICITLY and ACTUALLY changed in this turn (user + reply):\n"
            "0) NO PROPOSALS/REFUSALS & STRICT OWNER CHECK: Proposals, wishes, questions, plans, or refused suggestions ('gidelim', 'ısmarlayalım', 'alsak mı', 'para yetmez/reddetti') NEVER change any meter or location! "
            f"SUBJECT OWNERSHIP: If a meter tracks `{user_name}`, update it ONLY when `{user_name}` themselves acts/changes — NEVER overwrite `{user_name}`'s outfit/money/stats because `{char_name}` or another NPC changed THEIR own clothes/actions!\n"
            "1) CLOCK: Update ONLY if user explicitly declared a new time/skip (\"clock_set\": \"HH:MM\") or concrete time elapsed (\"clock_add_minutes\": MINS). Do NOT touch clock on ordinary chat!\n"
            "2) MONEY/NUMBER: Record ONLY actually paid spending (NEGATIVE `-`) or actually received income (POSITIVE) as {\"delta\": NUMBER}. Never record refused or hypothetical amounts!\n"
            "3) TEXT (outfit/appearance/partner): If empty and clearly stated for that meter's owner, or actually changed by that owner, output concise text (max 60 chars, in story language) as {\"text\": \"...\"}.\n"
            "4) SELECT/LOCATION: Change ONLY if the tracked subject physically moved there ({\"selected\": \"OPTION\"}), NEVER on a mere 'let's go' proposal!\n"
            "5) BAR/INVENTORY: Update ONLY when a listed rule condition clearly occurred ({\"row\": \"ROW_ID\"} or {\"delta\": NUMBER}) or item was gained/lost.\n"
            f"Valid JSON formats: {info['schema_guide_en']}\n"
            "STRICT: No leading '+' on numbers; NEVER invent small fake deltas; if unsure or nothing actually changed, return exact `{}`. Output RAW JSON ONLY."
        )
        hints_txt = "\n".join(info["meter_update_hints"][:32])
        sel_txt = "\n".join(info["select_options_hint"][:8])
        cat_txt = "\n".join(info["catalog_items_hint"][:6])
        usr_p = (
            f"Current State:\n" + "\n".join(f"- {a}" for a in info["audit_state"][:30]) + "\n"
            + (f"Audit Rules:\n{hints_txt}\n" if hints_txt else "")
            + (f"Options:\n{sel_txt}\n" if sel_txt else "")
            + (f"Catalog:\n{cat_txt}\n" if cat_txt else "")
            + f"\n--- THIS TURN ---\n{user_name}: {(user_message or '')[:700]}\n{char_name}: {(bot_reply or '')[:1200]}\n\nRAW JSON ONLY (return {{}} if unchanged):"
        )
        ok, raw = self._complete_utility_llm(sys_p, usr_p, max_tokens=200, temperature=0.05, allow_horde=False, allow_colab=False)
        if not ok or not raw:
            return {}
        san = self._sanitize_rb_json_str(raw)
        b0 = san.find("{")
        b1 = san.rfind("}")
        if b0 >= 0 and b1 > b0:
            try:
                parsed = json.loads(san[b0 : b1 + 1])
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                pass
        return {}

    def _detect_turkish_money_delta(self, user_message: str, bot_reply: str, meter_unit: str = "", extract_hint: str = "") -> float:
        """Deterministic Turkish money spending/earning parser when LLM omitted a number/money delta."""
        def _parse_tr_amt(num_s: str):
            s = num_s.strip()
            # Turkish thousands separator: "1.500" or "25.000" -> 1500 / 25000
            if re.match(r"^\d{1,3}(?:\.\d{3})+$", s):
                s = s.replace(".", "")
            elif re.match(r"^\d{1,3}(?:,\d{3})+$", s):
                s = s.replace(",", "")
            else:
                s = s.replace(",", ".")
            try:
                val = float(s)
                return val if 0 < val <= 1e9 else None
            except Exception:
                return None

        # Detect optional TL -> EUR/USD conversion factor explicitly configured in extract_hint (e.g. "€1=₺55" / "55'e böl")
        tl_div = 1.0
        unit_s = str(meter_unit or "").strip().lower()
        hint_l = self._tr_lower(extract_hint or "")
        if unit_s in ("€", "eur", "euro", "$", "usd", "dolar") and hint_l:
            m_div = re.search(r"(?:[€$]\s*1\s*=\s*(?:₺|tl)?\s*(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)\s*['’]?(?:e|a|ye|ya)\s*böl)", hint_l)
            if m_div:
                try:
                    cand_div = float(m_div.group(1) or m_div.group(2))
                    if 2.0 <= cand_div <= 1000.0:
                        tl_div = cand_div
                except Exception:
                    pass

        def _conv(amt: float, matched_span: str) -> float:
            if tl_div > 1.0 and re.search(r"(?:₺|\btl\b|\blira\b|türk\s+lirası)", matched_span):
                return round(amt / tl_div, 2)
            return amt

        cur_re = r"(?:tl|türk\s+lirası|lira|₺|euro|eur|€|dolar|usd|\$|sterlin|£|altın|gold|kredi)"
        num_re = r"(\d+(?:[.,]\d{3})*(?:[.,]\d{1,2})?)"
        spend_verbs = r"(?:ödedim|ödedi|öder|ödeyip|ödüyor|ödemiş|harcadım|harcadı|harcar|harcıyor|harcama\s+yaptım|harcama\s+yaptı|verdim|verdi|veriyor|bıraktım|bıraktı|satın\s+aldım|satın\s+aldı|aldım|çekti|kesildi|tuttu|alışveriş\s+yaptım|alışveriş\s+yaptı|transfer\s+ettim|transfer\s+etti|gönderdim|gönderdi)"
        earn_verbs = r"(?:kazandım|kazandı|kazanır|hesabıma\s+yattı|hesabına\s+yattı|yattı|ödeme\s+aldım|ödeme\s+aldı|gelir\s+elde\s+et|sattım|sattı|havale\s+geldi)"
        future_re = r"\b(?:yarın|haftaya|ister\s+misin|lazım|gerekir|olsa|vereceğim|ödeyeceğim|harcayacağım|kazanacağım|olur\s+mu)\b"

        events = []  # list of (sign, amount)
        seen_keys = set()
        for src_txt in (user_message or "", self._strip_quoted_dialogue(bot_reply or "")):
            if not src_txt:
                continue
            low = self._tr_lower(src_txt)
            # Split into clauses without breaking Turkish thousands dots like "1.500" or decimals like "12.50"
            for clause in re.split(r"(?:[!?\n]+|(?<!\d)\.(?!\d))", low):
                if not clause.strip() or re.search(future_re, clause):
                    continue
                # Pattern A: "€500 ödedim" / "500 TL harcadım" / "$120 verdim" / "500 TL'ye satın aldım" / "500 TL'lik kahve aldım"
                for m in re.finditer(r"(?:[€$₺£]\s*" + num_re + r"|" + num_re + r"\s*" + cur_re + r")(?:\s*['’]?(?:ye|ya|e|a|lik|lık|luk|lük|yi|yı))?(?:\s+\S+){0,4}\s+" + spend_verbs + r"\b", clause):
                    amt = _parse_tr_amt(m.group(1) or m.group(2) or "")
                    if amt is not None:
                        amt_c = _conv(amt, m.group(0))
                        key = (-1, round(amt_c, 2))
                        if key not in seen_keys:
                            seen_keys.add(key)
                            events.append((-1, amt_c))
                # Pattern B: "ödedim 500 TL" / "harcadım: 500 TL"
                for m in re.finditer(r"\b(?:harcadım|harcadı|ödedim|ödedi|verdim|verdi)\s*[:,-]?\s*(?:[€$₺£]\s*" + num_re + r"|" + num_re + r"\s*" + cur_re + r")", clause):
                    amt = _parse_tr_amt(m.group(1) or m.group(2) or "")
                    if amt is not None:
                        amt_c = _conv(amt, m.group(0))
                        key = (-1, round(amt_c, 2))
                        if key not in seen_keys:
                            seen_keys.add(key)
                            events.append((-1, amt_c))
                # Pattern B2: Bare number immediately before unambiguous money verbs ("500 harcadım", "250 ödedim", "1500 kazandım")
                for m in re.finditer(r"(?<![:.\d])\b" + num_re + r"\s+(?:harcadım|harcadı|harcar|harcıyor|ödedim|ödedi|öder|ödüyor)\b", clause):
                    amt = _parse_tr_amt(m.group(1) or "")
                    if amt is not None:
                        key = (-1, round(amt, 2))
                        if key not in seen_keys:
                            seen_keys.add(key)
                            events.append((-1, amt))
                for m in re.finditer(r"(?<![:.\d])\b" + num_re + r"\s+(?:kazandım|kazandı|kazanır)\b", clause):
                    amt = _parse_tr_amt(m.group(1) or "")
                    if amt is not None:
                        key = (1, round(amt, 2))
                        if key not in seen_keys and (-1, round(amt, 2)) not in seen_keys:
                            seen_keys.add(key)
                            events.append((1, amt))
                # Pattern C: Earning ("2000 TL kazandım", "€500 ödeme aldı", "1500 dolar yattı", "500 TL'ye sattım")
                for m in re.finditer(r"(?:[€$₺£]\s*" + num_re + r"|" + num_re + r"\s*" + cur_re + r")(?:\s*['’]?(?:ye|ya|e|a|lik|lık))?(?:\s+\S+){0,4}\s+" + earn_verbs + r"\b", clause):
                    amt = _parse_tr_amt(m.group(1) or m.group(2) or "")
                    if amt is not None:
                        amt_c = _conv(amt, m.group(0))
                        key = (1, round(amt_c, 2))
                        if key not in seen_keys and (-1, round(amt_c, 2)) not in seen_keys:
                            seen_keys.add(key)
                            events.append((1, amt_c))
        return sum(sgn * val for sgn, val in events)

    def _detect_turkish_debt_delta(self, user_message: str, bot_reply: str) -> float:
        """Deterministic Turkish debt borrow (+) / repay (-) parser when LLM omitted a debt meter delta."""
        num_re = r"(\d+(?:[.,]\d{3})*(?:[.,]\d{1,2})?)"
        cur_opt = r"(?:\s*(?:tl|türk\s+lirası|lira|₺|euro|eur|€|dolar|usd|\$|sterlin|£))?"
        future_re = r"\b(?:yarın|haftaya|ister\s+misin|lazım|gerekir|olsa|ödeyeceğim|alacağım)\b"
        events = []
        seen = set()

        def _parse_amt(ns: str):
            s = ns.strip()
            if re.match(r"^\d{1,3}(?:\.\d{3})+$", s):
                s = s.replace(".", "")
            elif re.match(r"^\d{1,3}(?:,\d{3})+$", s):
                s = s.replace(",", "")
            else:
                s = s.replace(",", ".")
            try:
                v = float(s)
                return v if 0 < v <= 1e9 else None
            except Exception:
                return None

        for src_txt in (user_message or "", self._strip_quoted_dialogue(bot_reply or "")):
            if not src_txt:
                continue
            low = self._tr_lower(src_txt)
            for clause in re.split(r"(?:[!?\n]+|(?<!\d)\.(?!\d))", low):
                if not clause.strip() or re.search(future_re, clause):
                    continue
                if not re.search(r"\b(?:borç|borc|kredi|taksit)\w*\b", clause):
                    continue
                # Repay debt (-): "500 dolar borç ödedim", "borcumun 500 dolarını ödedim", "500 TL kredi ödedim"
                for m in re.finditer(r"(?:[€$₺£]\s*" + num_re + r"|" + num_re + cur_opt + r")(?:\s+\S+){0,4}\s+(?:ödedim|ödedi|kapattım|kapattı|yatırdım|yatırdı)\b", clause):
                    amt = _parse_amt(m.group(1) or m.group(2) or "")
                    if amt and (-1, round(amt, 2)) not in seen:
                        seen.add((-1, round(amt, 2)))
                        events.append((-1, amt))
                # Take debt (+): "1000 dolar borç aldım", "5000 TL kredi çektim"
                for m in re.finditer(r"(?:[€$₺£]\s*" + num_re + r"|" + num_re + cur_opt + r")(?:\s+\S+){0,3}\s+(?:borç|kredi)\w*\s+(?:aldım|aldı|çektim|çekti)\b", clause):
                    amt = _parse_amt(m.group(1) or m.group(2) or "")
                    if amt and (1, round(amt, 2)) not in seen and (-1, round(amt, 2)) not in seen:
                        seen.add((1, round(amt, 2)))
                        events.append((1, amt))
        return sum(sgn * val for sgn, val in events)

    def _detect_turkish_outfit_text(self, user_message: str, bot_reply: str, mdef: dict = None, char_name: str = "", user_name: str = "") -> str:
        """Extract concise <=60-char subject-aware Turkish outfit description when an outfit/clothes text meter was not updated by LLM."""
        cloth_words = (
            r"(?:tişört|t-shirt|gömlek|kazak|ceket|mont|kaban|sweatshirt|hoodie|bluz|crop|atlet|"
            r"pantolon|kot|jean|eşofman|şort|etek|elbise|takım\s+elbise|pijama|bornoz|mayo|bikini|"
            r"iç\s+çamaşırı|sütyen|külot|boxer|çorap|ayakkabı|bot|sneaker|topuklu|terlik|forma|üniforma|çıplak|tişörtsüz)"
        )
        raw_hint = f"{(mdef or {}).get('label') or ''} {(mdef or {}).get('detect_hint') or ''}"
        tracks_user = ((mdef or {}).get("tracks") == "user") or ("{{user}}" in raw_hint) or (not ("{{char}}" in raw_hint))
        u_low_nm = self._tr_lower(user_name or "")
        c_low_nm = self._tr_lower(char_name or "")

        sources = []
        if tracks_user and user_message:
            sources.append((str(user_message), True))
        bot_narr = self._strip_quoted_dialogue(bot_reply or "")
        if bot_narr:
            sources.append((bot_narr, False))

        for src_txt, is_u_msg in sources:
            for sent in re.split(r"[.!?\n]+", src_txt):
                s_clean = sent.strip().strip("*\"' ")
                if not s_clean or len(s_clean) < 5:
                    continue
                s_low = self._tr_lower(s_clean)
                # Avoid attributing the other character's outfit to a {{user}}-tracking meter (or vice versa)
                has_1st_p = bool(re.search(r"\b(?:giydim|giyindim|geçirdim|çıkardım|soyundum|üzerimde|üstümde|altımda|ben)\b", s_low))
                if is_u_msg and tracks_user and c_low_nm and c_low_nm in s_low and not has_1st_p and (not u_low_nm or u_low_nm not in s_low):
                    continue
                if not is_u_msg:
                    if tracks_user:
                        if c_low_nm and c_low_nm in s_low and (not u_low_nm or u_low_nm not in s_low):
                            continue
                        if u_low_nm and u_low_nm not in s_low:
                            continue
                    else:
                        if u_low_nm and u_low_nm in s_low and (not c_low_nm or c_low_nm not in s_low):
                            continue
                # Explicit undressing / topless / naked cues
                if re.search(r"\b(?:tamamen\s+soyund\w*|çırılçıplak|kıyafetler\w*\s+(?:tamamen\s+)?çıkard\w*|üzerindekiler\w*\s+çıkard\w*)\b", s_low):
                    return "Çıplak"
                if re.search(r"\b(?:sadece\s+(?:alt\w*\s+)?boxer|alt\w*\s+sadece\s+boxer)\b", s_low):
                    return "Tişörtsüz | Boxer"
                if re.search(r"\b(?:tişört\w*|gömleğ\w*|üst\w*)\s+çıkard\w*\b", s_low):
                    return "Tişörtsüz"
                if not re.search(cloth_words, s_low):
                    continue
                # Extract phrase after "üzerinde/üzerimde/üstünde/üstümde/altında/altımda"
                m1 = re.search(r"(?:üzerim(?:de|e)|üzerin(?:de|e)|üstüm(?:de|e)|üstün(?:de|e)|altım(?:da|a)|altın(?:da|a))\s+(.{4,75}?)(?:\s+(?:var|vardı|varken|duruyor|giydi|giydim|giyiyor|geçirdi|geçirdim)|$)", s_clean, re.I)
                if m1 and re.search(cloth_words, self._tr_lower(m1.group(1))):
                    cand = re.sub(r"\s+", " ", m1.group(1)).strip(" ,;:-*")
                    if len(cand) >= 4:
                        return cand[:60]
                m2 = re.search(r"([^,;:.]{4,70}?)\s+(?:giydim|giydi|giyer|giyiyor|giyindim|giyindi|giyinmiş|üzerime\s+geçirdim|üzerine\s+geçirdi)\b", s_clean, re.I)
                if m2 and re.search(cloth_words, self._tr_lower(m2.group(1))):
                    cand = re.sub(r"^.*?\b\w+(?:ıp|ip|up|üp|arak|erek)\s+", "", m2.group(1).strip(), flags=re.I)
                    cand = re.sub(r"^(?:ben|ve|sonra|hemen|bir|üzerime|üstüne|üzerine|üstüme)\s+", "", cand, flags=re.I)
                    cand = re.sub(r"\s+", " ", cand).strip(" ,;:-*")
                    if len(cand) >= 4 and re.search(cloth_words, self._tr_lower(cand)):
                        return cand[:60]
        return ""

    def _detect_turkish_partner_text(self, user_message: str, bot_reply: str, cur_text: str = "", char_name: str = "", user_name: str = "") -> str:
        """Detect explicit relationship/partner changes for partner text meters when LLM omitted an update."""
        comb = f"{user_message or ''}\n{self._strip_quoted_dialogue(bot_reply or '')}"
        low = self._tr_lower(comb)
        if re.search(r"\b(?:ayrıldık|ayrılıyorum|bitti\s+artık|ilişkimiz\s+bitti|terk\s+etti|terk\s+ettim)\b", low):
            if "yalnız" not in self._tr_lower(cur_text):
                return "Yalnız / Partner Yok"
        m_rel = re.search(r"\b(sevgili\s+olduk|sevgilim\s+oldu|nişanlandık|evlendik)\b", low)
        if m_rel:
            status = "Eş" if "evlendik" in m_rel.group(1) else ("Nişanlı" if "nişan" in m_rel.group(1) else "Sevgili")
            p_name = ""
            u_low = self._tr_lower(user_name or "")
            # Search ONLY inside the clause/window around the relationship event (never unrelated earlier sentences!)
            win_start = max(0, m_rel.start() - 60)
            win_end = min(len(comb), m_rel.end() + 40)
            rel_win = comb[win_start:win_end]
            # Prefer explicit "Name ile / Name'la / Name'le" right before the verb
            m_ile = re.search(r"\b([A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,18})(?:['’](?:la|le)|(?:\s+ile))\b", rel_win)
            if m_ile and self._tr_lower(m_ile.group(1)) != u_low:
                p_name = m_ile.group(1).strip()
            if not p_name and char_name and self._tr_lower(char_name) != u_low:
                # Fall back to char_name when mentioned in scene (or single-character chat)
                if self._tr_lower(char_name) in low or " " not in char_name.strip():
                    p_name = char_name.strip()
            if p_name:
                return f"{p_name} ({status})"[:60]
        return ""

    _AI_ROW_STOP_WORDS = {
        "için", "olarak", "birlikte", "kadar", "gibi", "daha", "çok", "sonra", "önce", "karşı",
        "üzerine", "tarafından", "ancak", "fakat", "veya", "yada", "olan", "olur", "oldu", "olması",
        "etmek", "eder", "etti", "yapar", "yaptı", "halinde", "durumunda", "zaman", "sadece",
        "değil", "kendi", "kullanıcı", "karakter", "oyuncu", "sahne", "mesaj", "turu", "turda",
        "sayılır", "kez", "büyük", "küçük", "yeni", "uzun", "kısa", "süre", "içinde", "hakkında",
        "şekilde", "gerçek", "hayatta", "alan", "verir", "alır", "kazanır", "kaybeder", "geçirir",
    }

    def _match_generic_ai_row(self, mdef: dict, turn_lower: str, char_name: str = "", user_name: str = ""):
        """Universal Rulebook-agnostic ai.rows matcher: scores condition stems against turn narration so ANY custom/new Rulebook works even without <rulebook_update>."""
        ai_cfg = mdef.get("ai") if isinstance(mdef.get("ai"), dict) else {}
        rows = ai_cfg.get("rows") or []
        if not rows or not turn_lower or len(turn_lower) < 12:
            return None
        # Exclude future/hypothetical clauses
        non_future = " ".join(
            cl for cl in re.split(r"[.!?\n;]+", turn_lower)
            if cl.strip() and not re.search(r"\b(?:yapacağım|edeceğim|gideceğim|ister\s+misin|olursa|yarın|haftaya)\b", cl)
        )
        if not non_future:
            return None
        turn_words = re.findall(r"[a-zA-Z\u00C0-\u024F]{4,}", non_future)
        if not turn_words:
            return None
        turn_stems5 = {w[:5] for w in turn_words if len(w) >= 5}
        turn_exact = set(turn_words)
        skip_names = {self._tr_lower(n)[:5] for n in (char_name, user_name) if n and len(n) >= 3}

        candidates = []
        for r in rows:
            if not isinstance(r, dict) or not r.get("condition"):
                continue
            cond_clean = self._tr_lower(self._replace_vars(str(r["condition"]), "", ""))
            cond_words = [
                w for w in re.findall(r"[a-zA-Z\u00C0-\u024F]{4,}", cond_clean)
                if w not in self._AI_ROW_STOP_WORDS and w[:5] not in skip_names
            ]
            cond_stems = list(dict.fromkeys(w[:5] if len(w) >= 5 else w for w in cond_words))
            if len(cond_stems) < 2:
                continue
            hits = sum(1 for st in cond_stems if (st in turn_stems5 if len(st) >= 5 else st in turn_exact))
            ratio = hits / float(len(cond_stems))
            # Strict threshold: >= 2 distinct stems AND >= 45% coverage (or >= 3 distinct stems)
            if (hits >= 2 and ratio >= 0.45) or hits >= 3:
                rk, rv = self._eval_ai_row_impact(r)
                candidates.append((hits, ratio, rv < 0, r))
        if not candidates:
            return None
        if ai_cfg.get("negative_overrides_positive"):
            neg_c = [c for c in candidates if c[2]]
            if neg_c:
                candidates = neg_c
        candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)
        return candidates[0][3]

    def _resolve_rulebook_meter_id(self, raw_key: str, raw_meters_by_id: dict, norm_lookup: dict, clock_mid: str = "") -> str:
        if not raw_key:
            return ""
        ks = str(raw_key).strip()
        if ks in raw_meters_by_id:
            return ks
        k_low = self._tr_lower(ks)
        if k_low in norm_lookup:
            return norm_lookup[k_low]
        k_slug = re.sub(r"[\s_]+", "-", k_low)
        if k_slug in norm_lookup:
            return norm_lookup[k_slug]
        k_under = re.sub(r"[\s-]+", "_", k_low)
        if k_under in norm_lookup:
            return norm_lookup[k_under]
        if clock_mid and k_low in ("clock", "saat", "time", "tarih", "tarih-saat", "tarih_saat", "tarih ve saat"):
            return clock_mid
        return ""

    def _resolve_catalog_item(self, mdef: dict, raw_item: str):
        """Match a collection/journal item against predefined catalog items by exact id or fuzzy Turkish label."""
        s = str(raw_item or "").strip()
        if not s:
            return "", ""
        all_its = [it for it in (mdef.get("items") or []) if isinstance(it, dict) and it.get("id")]
        exact = next((it for it in all_its if str(it.get("id")) == s), None)
        if exact:
            return str(exact["id"]), str(exact.get("label") or "")
        s_low = self._tr_lower(s)
        by_lbl = next(
            (
                it for it in all_its
                if s_low == self._tr_lower(it.get("label") or "")
                or s_low == self._tr_lower(it.get("id") or "")
                or (len(s_low) >= 4 and (s_low in self._tr_lower(it.get("label") or "") or self._tr_lower(it.get("label") or "") in s_low))
            ),
            None,
        )
        if by_lbl:
            return str(by_lbl["id"]), str(by_lbl.get("label") or "")
        return s, ""

    def _eval_ai_row_impact(self, row: dict):
        if not isinstance(row, dict):
            return "change", 0.0
        eff = str(row.get("effect") or "change").lower()
        if eff == "set":
            v = self._coerce_rb_number(row.get("impact", 0))
            return "set", (v if v is not None else 0.0)
        if eff == "rand":
            lo = self._coerce_rb_number(row.get("impact_min"))
            hi = self._coerce_rb_number(row.get("impact_max"))
            if lo is not None and hi is not None:
                a, b = int(round(min(lo, hi))), int(round(max(lo, hi)))
                return "change", float(random.randint(a, b))
        v = self._coerce_rb_number(row.get("impact", 0))
        return "change", (v if v is not None else 0.0)

    def _extract_and_apply_rulebook_update(
        self,
        text: str,
        norm_rb: dict,
        prev_snapshot: dict,
        char_name: str = "",
        user_name: str = "",
        user_message: str = "",
        auto_update: bool = True,
        allow_utility_audit: bool = True,
        is_continuation: bool = False,
        location_message: str = None,
    ):
        if not isinstance(norm_rb, dict):
            return text, None
        old_snap = copy.deepcopy(prev_snapshot) if isinstance(prev_snapshot, dict) else {
            "rulebook_id": norm_rb.get("id") or "",
            "version": int(norm_rb.get("version") or 1),
            "meters": {},
        }
        new_snap = copy.deepcopy(old_snap)
        new_snap["rulebook_id"] = norm_rb.get("id") or new_snap.get("rulebook_id") or ""
        new_snap["version"] = int(norm_rb.get("version") or 1)
        new_snap.setdefault("meters", {})

        clean_text, upd, had_tag = self._parse_rulebook_update_json(text or "")

        # Defensive cleanup: strip any parroted verbatim Rulebook level instruction lines from small models
        known_insts = set()
        for m in (norm_rb.get("meters") or []):
            if not isinstance(m, dict):
                continue
            for lv_key in ("levels", "tod_levels", "day_levels", "items"):
                for lv in (m.get(lv_key) or []):
                    if isinstance(lv, dict) and lv.get("instruction"):
                        inst_s = self._replace_vars(str(lv["instruction"]), char_name or "", user_name or "").strip().lower()
                        if len(inst_s) >= 22:
                            known_insts.add(inst_s)
        if known_insts and clean_text:
            kept_lines = []
            for ln in clean_text.splitlines():
                ln_norm = re.sub(r"^[*\-\s_]+|[*\-\s_]+$", "", ln).strip().lower()
                if ln_norm and any((ln_norm in ki or ki in ln_norm) for ki in known_insts if len(ln_norm) >= 22):
                    continue
                kept_lines.append(ln)
            candidate_clean = "\n".join(kept_lines).strip()
            if candidate_clean:
                clean_text = candidate_clean

        if not auto_update:
            return clean_text, old_snap

        turn_index = int(old_snap.get("_turn_index") or 0) + (0 if is_continuation else 1)
        new_snap["_turn_index"] = turn_index

        # Clear transient per-turn HUD diff markers before applying this turn
        for mv in new_snap["meters"].values():
            if isinstance(mv, dict):
                mv.pop("delta", None)
                mv.pop("text_from", None)
                mv.pop("turn_item_id", None)
                if isinstance(mv.get("items"), list):
                    for it in mv["items"]:
                        if isinstance(it, dict):
                            it.pop("delta", None)

        upd_source = "inline" if upd else "oto"
        if (
            not upd
            and allow_utility_audit
            and not is_continuation
            and self._turn_needs_rulebook_audit(norm_rb, old_snap, user_message, clean_text, char_name=char_name, user_name=user_name)
        ):
            aud_upd = self._audit_rulebook_with_utility_llm(
                norm_rb=norm_rb,
                prev_snapshot=old_snap,
                user_message=user_message,
                bot_reply=clean_text,
                char_name=char_name,
                user_name=user_name,
            )
            if isinstance(aud_upd, dict) and aud_upd:
                upd = aud_upd
                upd_source = "auditor"

        def _is_placeholder_str(v) -> bool:
            if not isinstance(v, str):
                return False
            s = v.strip()
            if not s or s in ("...", "SS:DD", "HH:MM", "item-id", "(Boş)", "(Seçilmedi)", "SECENEK", "KISA_METIN", "ESYA_ID", "KURAL_ID", "OPTION", "SHORT_TEXT", "ITEM_ID", "ROW_ID"):
                return True
            if s.startswith("<") and s.endswith(">"):
                return True
            return False

        raw_meters_by_id = {}
        norm_lookup = {}
        clock_meter = None
        for m in (norm_rb.get("meters") or []):
            if not isinstance(m, dict) or not m.get("id"):
                continue
            mid = m["id"]
            raw_meters_by_id[mid] = m
            if m.get("type") == "clock" and clock_meter is None:
                clock_meter = m
            for alias in (mid, self._replace_vars(str(m.get("label") or ""), char_name or "", user_name or "")):
                al = self._tr_lower(str(alias or "").strip())
                if al:
                    norm_lookup.setdefault(al, mid)
                    norm_lookup.setdefault(re.sub(r"[\s_]+", "-", al), mid)
                    norm_lookup.setdefault(re.sub(r"[\s-]+", "_", al), mid)

        clock_mid = clock_meter["id"] if clock_meter else ""

        # Normalize BOTH upd["meters"] AND flat top-level meter keys (in case LLM omitted outer "meters" wrapper!)
        resolved_m_updates = {}
        clock_meter_patch = None
        raw_pairs = []
        if isinstance(upd.get("meters"), dict):
            raw_pairs.extend(upd["meters"].items())
        for top_k, top_v in (upd.items() if isinstance(upd, dict) else []):
            if top_k in ("meters", "clock_set", "clock_add_minutes"):
                continue
            raw_pairs.append((top_k, top_v))
        for raw_k, patch in raw_pairs:
            mid = self._resolve_rulebook_meter_id(raw_k, raw_meters_by_id, norm_lookup, clock_mid=clock_mid)
            if not mid:
                continue
            if mid == clock_mid and clock_meter:
                if clock_meter_patch is None:
                    clock_meter_patch = patch
                continue
            resolved_m_updates[mid] = patch

        turn_text = f"{user_message or ''}\n{clean_text or ''}"
        narr_only_text = self._strip_quoted_dialogue(turn_text)
        turn_lower = self._tr_lower(narr_only_text)
        explicitly_updated = set()

        # 1. Advance or set clock (explicit top-level OR inside meters -> Turkish skip detection -> step_minutes)
        old_dt = None
        new_dt = None
        if clock_meter:
            start_str = str(clock_meter.get("start") or "2026-01-01T09:00")
            start_dt = _parse_clock_dt(start_str)
            clk = dict(new_snap.get("clock") or {"at": start_str, "day": 1})
            old_dt = _parse_clock_dt(clk.get("at") or start_str)
            add_mins = self._coerce_rb_number(upd.get("clock_add_minutes"))
            set_clock = upd.get("clock_set")
            if add_mins is None and not set_clock and clock_meter_patch is not None:
                if isinstance(clock_meter_patch, dict):
                    add_mins = (
                        self._coerce_rb_number(clock_meter_patch.get("delta"))
                        or self._coerce_rb_number(clock_meter_patch.get("add_minutes"))
                        or self._coerce_rb_number(clock_meter_patch.get("clock_add_minutes"))
                        or self._coerce_rb_number(clock_meter_patch.get("minutes"))
                    )
                    set_clock = clock_meter_patch.get("at") or clock_meter_patch.get("set") or clock_meter_patch.get("clock_set") or clock_meter_patch.get("value")
                elif isinstance(clock_meter_patch, (int, float)):
                    add_mins = float(clock_meter_patch)
                elif isinstance(clock_meter_patch, str):
                    c_num = self._coerce_rb_number(clock_meter_patch)
                    if c_num is not None:
                        add_mins = c_num
                    else:
                        set_clock = clock_meter_patch.strip()
            # Reject placeholder strings copied from schema guide
            if _is_placeholder_str(set_clock):
                set_clock = None

            # Hallucination guard on LLM/auditor clock updates: NEVER let an LLM invent random clock jumps without real time evidence!
            has_exp_time, has_mild_time = self._turn_has_time_evidence(user_message or "", clean_text or "")
            if set_clock and not has_exp_time:
                set_clock = None
            if add_mins is not None and add_mins != 0:
                if add_mins < 0 and "***" not in f"{user_message or ''}\n{clean_text or ''}":
                    add_mins = None
                elif not has_exp_time and not has_mild_time:
                    add_mins = None

            # Support bare "HH:MM" in set_clock by advancing to that time on same or next day
            if isinstance(set_clock, str) and re.match(r"^\s*\d{1,2}[:.]\d{2}\s*$", set_clock):
                hm_p = re.split(r"[:.]", set_clock.strip())
                hh, mm = int(hm_p[0]), int(hm_p[1])
                if 0 <= hh <= 23 and 0 <= mm <= 59:
                    cand_dt = old_dt.replace(hour=hh, minute=mm)
                    if cand_dt <= old_dt:
                        cand_dt = (old_dt + datetime.timedelta(days=1)).replace(hour=hh, minute=mm)
                    set_clock = cand_dt.strftime("%Y-%m-%dT%H:%M")

            if (add_mins is None or add_mins == 0) and not set_clock and clock_meter.get("detect_skips", True):
                sk_mins, sk_set = self._detect_turkish_clock_skip(user_message or "", old_dt, is_user_msg=True)
                if not sk_set and not sk_mins:
                    sk_mins, sk_set = self._detect_turkish_clock_skip(clean_text or "", old_dt, is_user_msg=False)
                if sk_set:
                    set_clock = sk_set
                elif sk_mins:
                    add_mins = sk_mins
            if (add_mins is None or add_mins == 0) and not set_clock and not is_continuation:
                step_m = int(clock_meter.get("step_minutes") or 0)
                step_every = int(clock_meter.get("step_every_messages") or 0)
                if step_m > 0 and (step_every <= 1 or turn_index % step_every == 0):
                    add_mins = step_m
            new_dt = old_dt
            if isinstance(set_clock, str) and re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", set_clock):
                new_dt = _parse_clock_dt(set_clock)
            elif add_mins is not None and add_mins != 0:
                new_dt = old_dt + datetime.timedelta(minutes=int(round(add_mins)))
            day_diff = (new_dt.date() - old_dt.date()).days
            new_day = max(1, int(clk.get("day") or 1) + day_diff)
            new_at = new_dt.strftime("%Y-%m-%dT%H:%M")
            delta_mins = int((new_dt - old_dt).total_seconds() // 60)
            elapsed_mins = int((new_dt - start_dt).total_seconds() // 60)
            new_snap["clock"] = {
                "at": new_at,
                "day": new_day,
                "minute_of_day": new_dt.hour * 60 + new_dt.minute,
                "label": new_at.replace("T", " · "),
            }
            cm_entry = {"value": elapsed_mins}
            if delta_mins != 0:
                cm_entry["delta"] = delta_mins
            new_snap["meters"][clock_mid] = cm_entry

        # The model, utility auditor, keyword rules and triggered effects cannot move the player.
        place_meter = story_location.meter(norm_rb)
        if place_meter:
            place_id = place_meter["id"]
            resolved_m_updates.pop(place_id, None)
            explicitly_updated.add(place_id)
            if not is_continuation:
                story_location.apply(norm_rb, new_snap, user_message if location_message is None else location_message,
                                     char_name, user_name)

        # 2. Apply explicit LLM meter updates (respects ai.enabled, tracks real changes so no-ops don't block decay/fallbacks)
        for mid, patch in resolved_m_updates.items():
            mdef = raw_meters_by_id.get(mid)
            if not mdef or not self._is_meter_ai_updatable(mdef):
                continue
            mtype = mdef.get("type") or "bar"
            if mtype == "clock":
                continue
            cur = dict(new_snap["meters"].get(mid) or {"value": mdef.get("default", mdef.get("min", 0))})
            ai_cfg = mdef.get("ai") if isinstance(mdef.get("ai"), dict) else {}
            pt_min = self._coerce_rb_number(ai_cfg.get("per_turn_min"))
            pt_max = self._coerce_rb_number(ai_cfg.get("per_turn_max"))
            rows_by_id = {}
            for _r in (ai_cfg.get("rows") or []):
                if isinstance(_r, dict) and _r.get("id"):
                    _rid = str(_r["id"]).strip()
                    rows_by_id[_rid] = _r
                    _rl = self._tr_lower(_rid)
                    rows_by_id.setdefault(_rl, _r)
                    rows_by_id.setdefault(re.sub(r"[\s_]+", "-", _rl), _r)
                    rows_by_id.setdefault(re.sub(r"[\s-]+", "_", _rl), _r)
            did_change = False

            if mtype == "text":
                old_t = str(cur.get("text") or "")
                new_t = None
                if isinstance(patch, str):
                    new_t = patch
                elif isinstance(patch, dict):
                    for tk in ("text", "value", "set"):
                        if patch.get(tk) is not None:
                            new_t = str(patch[tk])
                            break
                if new_t is not None and not _is_placeholder_str(new_t) and new_t.strip() != old_t.strip():
                    cur["text_from"] = old_t
                    cur["text"] = new_t.strip()[:60]
                    did_change = True
            elif mtype == "select":
                raw_sel = None
                if isinstance(patch, str):
                    raw_sel = patch
                elif isinstance(patch, dict):
                    raw_sel = patch.get("selected") or patch.get("item_id") or patch.get("value") or patch.get("set")
                if raw_sel and not _is_placeholder_str(str(raw_sel)):
                    all_its = [it for it in (mdef.get("items") or []) if isinstance(it, dict)]
                    matched_it = next((it for it in all_its if str(it.get("id")) == str(raw_sel)), None)
                    if not matched_it:
                        rs_low = self._tr_lower(str(raw_sel).strip())
                        matched_it = next(
                            (
                                it for it in all_its
                                if rs_low and (
                                    rs_low == self._tr_lower(self._replace_vars(str(it.get("label") or ""), char_name or "", user_name or ""))
                                    or rs_low in self._tr_lower(self._replace_vars(str(it.get("label") or ""), char_name or "", user_name or ""))
                                    or (
                                        len(self._tr_lower(self._replace_vars(str(it.get("label") or ""), char_name or "", user_name or ""))) >= 2
                                        and self._tr_lower(self._replace_vars(str(it.get("label") or ""), char_name or "", user_name or "")) in rs_low
                                    )
                                )
                            ),
                            None,
                        )
                    final_sel = matched_it["id"] if matched_it else str(raw_sel)
                    if final_sel != cur.get("selected"):
                        cur["selected"] = final_sel
                        cur["value"] = 1
                        cur["turn_item_id"] = final_sel
                        did_change = True
                        if matched_it and matched_it.get("revealed") is False:
                            rev_l = [
                                (r if isinstance(r, dict) else {"id": str(r), "label": str(r)})
                                for r in (cur.get("revealed_items") or [])
                            ]
                            if not any(r.get("id") == final_sel for r in rev_l):
                                rev_lbl = self._replace_vars(str(matched_it.get("label") or final_sel), char_name or "", user_name or "")
                                rev_l.append({"id": final_sel, "label": rev_lbl})
                            cur["revealed_items"] = rev_l
            elif mtype in ("journal", "collection"):
                items = list(cur.get("items") or [])
                changed_delta = 0
                if isinstance(patch, str) and not _is_placeholder_str(patch):
                    patch = {"add_item": patch}
                if isinstance(patch, dict):
                    adds = []
                    for ak in ("add_item", "add"):
                        if patch.get(ak):
                            adds.append((patch[ak], str(patch.get("label") or "").strip()))
                    if isinstance(patch.get("add_items"), list):
                        for ai in patch["add_items"]:
                            if isinstance(ai, dict) and (ai.get("id") or ai.get("item_id") or ai.get("label")):
                                adds.append((ai.get("id") or ai.get("item_id") or ai.get("label"), str(ai.get("label") or "").strip()))
                            elif ai:
                                adds.append((ai, ""))
                    for raw_add, expl_lbl in adds:
                        if _is_placeholder_str(str(raw_add)):
                            continue
                        add_id_s, cat_lbl = self._resolve_catalog_item(mdef, raw_add)
                        if not add_id_s:
                            continue
                        add_lbl = expl_lbl or cat_lbl
                        existing = next((it for it in items if isinstance(it, dict) and it.get("id") == add_id_s), None)
                        if existing:
                            existing["count"] = int(existing.get("count") or 1) + 1
                            existing["delta"] = int(existing.get("delta") or 0) + 1
                        else:
                            new_it = {"id": add_id_s, "count": 1, "delta": 1}
                            if add_lbl:
                                new_it["label"] = add_lbl
                            items.append(new_it)
                        changed_delta += 1

                    rems = []
                    for rk in ("remove_item", "remove"):
                        if patch.get(rk):
                            rems.append(patch[rk])
                    if isinstance(patch.get("remove_items"), list):
                        rems.extend(patch["remove_items"])
                    for raw_rem in rems:
                        rem_id_s, _ = self._resolve_catalog_item(mdef, raw_rem)
                        rem_low = self._tr_lower(str(raw_rem).strip())
                        before_n = len(items)
                        items = [
                            it for it in items
                            if not (
                                isinstance(it, dict) and (
                                    str(it.get("id")) == str(rem_id_s)
                                    or str(it.get("id")) == str(raw_rem)
                                    or self._tr_lower(it.get("label") or "") == rem_low
                                )
                            )
                        ]
                        if len(items) < before_n:
                            changed_delta -= (before_n - len(items))

                    if isinstance(patch.get("items"), list):
                        norm_its = []
                        for it in patch["items"]:
                            if isinstance(it, dict) and (it.get("id") or it.get("label")):
                                iid_s, cat_l = self._resolve_catalog_item(mdef, it.get("id") or it.get("label"))
                                ent = {"id": iid_s, "count": int(it.get("count") or 1)}
                                lbl_f = str(it.get("label") or cat_l or "").strip()
                                if lbl_f:
                                    ent["label"] = lbl_f
                                norm_its.append(ent)
                            elif it:
                                iid_s, cat_l = self._resolve_catalog_item(mdef, it)
                                ent = {"id": iid_s, "count": 1}
                                if cat_l:
                                    ent["label"] = cat_l
                                norm_its.append(ent)
                        if norm_its != items:
                            did_change = True
                        items = norm_its
                cur["items"] = items
                cur["value"] = len(items)
                if changed_delta != 0:
                    cur["delta"] = changed_delta
                    did_change = True
            elif mtype == "dice":
                sides = int(mdef.get("sides") or 20)
                v_raw = patch.get("value", patch.get("set")) if isinstance(patch, dict) else patch
                v_in = self._coerce_rb_number(v_raw)
                if v_in is not None:
                    cur["value"] = max(1, min(sides, int(round(v_in))))
                    did_change = True
            else:
                # Handles BOTH "number" and "bar"/"pips" cleanly (including row/rows, bare +/- delta, rand, set, negative_overrides_positive)
                is_num = (mtype == "number")
                old_v = float(cur.get("value") if cur.get("value") is not None else mdef.get("default", 0 if is_num else mdef.get("min", 0)))
                new_v = old_v
                direct_num = self._coerce_rb_number(patch) if not isinstance(patch, dict) else None
                if isinstance(patch, str) and direct_num is None and rows_by_id:
                    _p_norm = self._tr_lower(patch.strip())
                    _r_hit = rows_by_id.get(patch.strip()) or rows_by_id.get(_p_norm) or rows_by_id.get(re.sub(r"[\s_]+", "-", _p_norm))
                    if _r_hit:
                        patch = {"row": _r_hit.get("id")}
                if direct_num is not None:
                    # Treat explicit signed strings ("+5", "-50") OR bare negative numbers on non-negative/spendable/bar meters as DELTA (never wipe balance to 0!)
                    is_signed_str = isinstance(patch, str) and bool(re.match(r"^\s*[+-]\d", patch))
                    non_neg_meter = (not is_num) or bool(mdef.get("spendable")) or (mdef.get("min") is not None and float(mdef.get("min")) >= 0)
                    if is_signed_str or (direct_num < 0 and non_neg_meter):
                        d_b = direct_num
                        if pt_min is not None:
                            d_b = max(pt_min, d_b)
                        if pt_max is not None:
                            d_b = min(pt_max, d_b)
                        new_v = old_v + d_b
                    else:
                        new_v = direct_num
                elif isinstance(patch, dict):
                    row_refs = []
                    if patch.get("row"):
                        row_refs.append(str(patch["row"]))
                    if patch.get("row_id"):
                        row_refs.append(str(patch["row_id"]))
                    if isinstance(patch.get("rows"), list):
                        row_refs.extend(str(r) for r in patch["rows"] if r)

                    dlt = self._coerce_rb_number(patch.get("delta"))
                    set_v = self._coerce_rb_number(patch.get("value"))
                    if set_v is None:
                        set_v = self._coerce_rb_number(patch.get("set"))

                    if row_refs and rows_by_id:
                        pos_d, neg_d = 0.0, 0.0
                        set_override = None
                        for rref in row_refs:
                            rr_s = str(rref).strip()
                            rr_l = self._tr_lower(rr_s)
                            robj = rows_by_id.get(rr_s) or rows_by_id.get(rr_l) or rows_by_id.get(re.sub(r"[\s_]+", "-", rr_l)) or rows_by_id.get(re.sub(r"[\s-]+", "_", rr_l))
                            if not robj:
                                continue
                            rk, rv = self._eval_ai_row_impact(robj)
                            if rk == "set":
                                set_override = rv
                            elif rv < 0:
                                neg_d += rv
                            else:
                                pos_d += rv
                        if set_override is not None:
                            new_v = set_override
                        else:
                            tot_d = neg_d if (ai_cfg.get("negative_overrides_positive") and neg_d < 0) else (pos_d + neg_d)
                            if pt_min is not None:
                                tot_d = max(pt_min, tot_d)
                            if pt_max is not None:
                                tot_d = min(pt_max, tot_d)
                            new_v = old_v + tot_d
                    elif dlt is not None:
                        if pt_min is not None:
                            dlt = max(pt_min, dlt)
                        if pt_max is not None:
                            dlt = min(pt_max, dlt)
                        new_v = old_v + dlt
                    elif set_v is not None:
                        new_v = set_v

                if not is_num:
                    mn = float(mdef.get("min", 0))
                    mx = float(mdef.get("max", 100))
                    new_v = max(mn, min(mx, new_v))
                    if float(new_v).is_integer():
                        new_v = int(new_v)
                    else:
                        new_v = round(new_v, 2)
                    diff = new_v - old_v
                    diff = int(diff) if float(diff).is_integer() else round(diff, 2)
                else:
                    if mdef.get("min") is not None:
                        new_v = max(float(mdef["min"]), new_v)
                    elif mdef.get("spendable") is True and new_v < 0:
                        new_v = 0.0
                    if mdef.get("max") is not None:
                        new_v = min(float(mdef["max"]), new_v)
                    dec = int(mdef.get("decimals") or 0)
                    new_v = round(new_v, dec) if dec > 0 else int(round(new_v))
                    diff = round(new_v - old_v, dec) if dec > 0 else int(round(new_v - old_v))
                cur["value"] = new_v
                if diff != 0:
                    cur["delta"] = diff
                    did_change = True
            if did_change:
                explicitly_updated.add(mid)
            new_snap["meters"][mid] = cur

        # 3. Evaluate explicit meter.keywords (supports any existing or newly created Rulebook with keywords)
        for mid, mdef in raw_meters_by_id.items():
            kws = mdef.get("keywords") or []
            if not isinstance(kws, list) or not kws or mid in explicitly_updated:
                continue
            for kw_item in kws:
                if not isinstance(kw_item, dict):
                    continue
                phrase = self._tr_lower(str(kw_item.get("keyword") or kw_item.get("word") or kw_item.get("text") or "").strip())
                if not phrase or phrase not in turn_lower:
                    continue
                imp = self._coerce_rb_number(kw_item.get("impact", kw_item.get("delta", 0)))
                eff_kind = str(kw_item.get("effect") or "change").lower()
                if eff_kind == "set" and imp is not None:
                    self._apply_trigger_effect(new_snap, mid, mdef, {"kind": "set", "value": imp})
                elif imp is not None and imp != 0:
                    self._apply_trigger_effect(new_snap, mid, mdef, {"kind": "change", "delta": imp})
                explicitly_updated.add(mid)

        # 4. Condition-aware deterministic fallback detector (ONLY for meters LLM did NOT already update, narration-only + user message)
        u_full_low_all = self._tr_lower(user_message or "")
        fb_scan_low = f"{u_full_low_all}\n{turn_lower}".strip()
        _FALLBACK_PATTERNS = [
            (("uyku-ilaci", "uyku ilacı"), r"uyku\s+ilacı\s+(?:içti|içer|aldı|alır|yuttu|yutar|içtim|aldım|yuttum)"),
            (("tam-gece", "gece boyunca", "deliksiz"), r"(?:deliksiz\s+uyud\w*|saatlerce\s+uyud\w*|sabaha\s+kadar\s+uyud\w*|sabaha\s+kadar\s+uyur|gece\s+boyunca\s+uyud\w*)"),
            (("satin-al", "sigara-paketi", "paket"), r"(?:paket\s+)?sigara\s+(?:satın\s+al|aldı|aldım|alır)"),
            (("sigara", "yakar", "sigara-icti"), r"sigara(?:sını|mı|yı|sından|nı)?\s+(?:yak|ateşle|içt|içer|tüttür)"),
            (("uyuşturucu", "uyusturucu"), r"(?:uyuşturucu|kokain|esrar|ot)\s+(?:içti|içtim|içer|çekti|çektim|çeker|kullandı|kullandım|kullanır)"),
            (("alkol", "kadeh", "sarhoş"), r"(?:bir\s+kadeh|kadeh|bardak|şişe|viski|şarap|bira|votka|rakı|tekila|cin|şampanya)\s+(?:içti|içtim|içer|yudumladı|yudumladım|yudumlar|dikti|diktim|devirdi)"),
            (("enerji içeceği", "enerji-icecek"), r"enerji\s+içeceği\s+(?:içti|içtim|içer)"),
            (("kahve",), r"(?:kahve|espresso|latte|americano)\s+(?:içti|içtim|içer|yudumladı|yudumladım|yudumlar)"),
            (("atıştır", "atistirma"), r"(?:bir\s+şeyler|hafifçe)\s+(?:atıştırdı|atıştırdım|atıştırır)"),
            (("yemek", "karnı doyar"), r"(?:yemek|kahvaltı|akşam\s+yemeği|öğle\s+yemeği|pizza|burger|makarna|kebap)\s+(?:yedi|yedim|yer|sipariş\s+edip\s+yed\w*)"),
            (("uyur", "uyku", "uyuyarak"), r"(?:uykuya\s+daldı|uykuya\s+daldım|uykuya\s+dalar|deliksiz\s+uyud\w*|saatlerce\s+uyud\w*|sabaha\s+kadar\s+uyud\w*|uyuyakaldı|uyuyakaldım|bir\s+saat\s+uyud\w*)"),
            (("aktivite-yorgunluk", "efor sarf", "spor"), r"(?:antrenman|spor|egzersiz|koşu|çekim)\s+(?:yaptı|yaptım|yapar|bitirdi|bitirdim)"),
            (("tedavi", "fizyoterapi"), r"(?:fizyoterapi|tedavi\s+seansı|masaj\s+ve\s+tedavi)\s+(?:aldı|aldım|alır|gördü|gördüm)"),
            # Football / Career
            (("hattrick", "3 gol"), r"\b(?:hattrick|hat-trick|üç\s+gol\s+att\w*|3\s+gol\s+att\w*)\b"),
            (("gol",), r"\bgol(?:ü|ünü)?\s+(?:attı|attım|atar|kaydetti)\b"),
            (("asist",), r"\basist\s+(?:yaptı|yaptım|yapar|verdi|verdim)\b"),
            (("kadro-disi", "kadro dışı"), r"\bkadro\s+dışı\s+(?:bırakıl|kaldı|kaldım)\b"),
            (("agir", "kırık", "bağ kopması"), r"\b(?:bağ\s+koptu|ayağı\s+kırıldı|bacağı\s+kırıldı|ciddi\s+sakatlan\w*|ameliyat\s+oldu)\b"),
            (("orta", "burkulma", "kas yırt"), r"\b(?:bileği\s+burkuldu|burkuldu|kas\s+yırt\w*|sakatlandı|sakatlandım)\b"),
            (("gorunum", "röportaj", "reklam"), r"\b(?:röportaj\s+(?:verdi|verdim)|reklam\s+çekimi\s+yapt\w*)\b"),
            (("paparazzi", "gazeteci", "kamera"), r"\b(?:paparazzi|magazin\s+muhabir\w*|kameralar\s+yakaladı)\b"),
            # Social media (OnlyFans, Instagram, X/Twitter, Twitch)
            (("of-ozel-set", "özel bir içerik"), r"onlyfans.{0,45}(?:özel\s+(?:set|içerik|video)|viral\s+oldu)"),
            (("of-yeni-icerik", "onlyfans"), r"onlyfans.{0,45}(?:fotoğraf|video|içerik|paylaş\w*|yükled\w*|attı|attım)"),
            (("ig-kesfet-post", "keşfete düş"), r"(?:instagram|gönderi).{0,35}keşfet\w*\s+düşt"),
            (("ig-olumlu-post", "instagram"), r"instagram.{0,45}(?:gönderi|hikâye|hikaye|story|post|fotoğraf|reels).{0,25}(?:paylaş\w*|attı|attım|yükled\w*)"),
            (("x-viral-tweet", "viral olur"), r"(?:\bx\b|twitter|tweet).{0,35}(?:viral\s+oldu|gündem\w*\s+girdi)"),
            (("x-olumlu-tweet", "tweet"), r"(?:\bx\b|twitter|tweet).{0,40}(?:paylaş\w*|attı|attım|yazdı|yazdım)"),
            (("twitch", "yayın"), r"twitch.{0,35}(?:yayın\s+açt\w*|canlı\s+yayın\s+yapt\w*)"),
        ]
        for mid, mdef in raw_meters_by_id.items():
            if mid in explicitly_updated:
                continue
            mtype = mdef.get("type") or "bar"
            ai_cfg = mdef.get("ai") if isinstance(mdef.get("ai"), dict) else {}
            if mtype in ("bar", "number") and ai_cfg.get("enabled", True) and ai_cfg.get("rows"):
                matched_row = False
                for kw_grp, rx_pat in _FALLBACK_PATTERNS:
                    if not re.search(rx_pat, fb_scan_low):
                        continue
                    for r in (ai_cfg.get("rows") or []):
                        if not isinstance(r, dict):
                            continue
                        r_blob = self._tr_lower(f"{r.get('id') or ''} {r.get('condition') or ''}")
                        if any(kw in r_blob for kw in kw_grp):
                            rk, rv = self._eval_ai_row_impact(r)
                            pt_min = self._coerce_rb_number(ai_cfg.get("per_turn_min"))
                            pt_max = self._coerce_rb_number(ai_cfg.get("per_turn_max"))
                            if rk == "set":
                                self._apply_trigger_effect(new_snap, mid, mdef, {"kind": "set", "value": rv})
                            elif rv != 0:
                                if pt_min is not None:
                                    rv = max(pt_min, rv)
                                if pt_max is not None:
                                    rv = min(pt_max, rv)
                                self._apply_trigger_effect(new_snap, mid, mdef, {"kind": "change", "delta": rv})
                            explicitly_updated.add(mid)
                            matched_row = True
                            break
                    if matched_row:
                        break
                # Generic stem matcher for ANY custom/brand-new Rulebook when main LLM forgot <rulebook_update>
                if not matched_row and not had_tag:
                    gen_row = self._match_generic_ai_row(mdef, fb_scan_low, char_name=char_name, user_name=user_name)
                    if gen_row:
                        rk, rv = self._eval_ai_row_impact(gen_row)
                        pt_min = self._coerce_rb_number(ai_cfg.get("per_turn_min"))
                        pt_max = self._coerce_rb_number(ai_cfg.get("per_turn_max"))
                        if rk == "set":
                            self._apply_trigger_effect(new_snap, mid, mdef, {"kind": "set", "value": rv})
                        elif rv != 0:
                            if pt_min is not None:
                                rv = max(pt_min, rv)
                            if pt_max is not None:
                                rv = min(pt_max, rv)
                            self._apply_trigger_effect(new_snap, mid, mdef, {"kind": "change", "delta": rv})
                        explicitly_updated.add(mid)
            elif mtype == "number" and ai_cfg.get("enabled", True):
                m_blob = self._tr_lower(f"{mid} {mdef.get('label') or ''} {mdef.get('unit') or ''} {ai_cfg.get('extract_hint') or ''}")
                is_money_m = any(k in m_blob for k in ("para", "money", "bakiye", "nakit", "cüzdan", "wallet", "cash", "altın", "gold", "₺", "€", "$", "tl", "dolar", "euro", "harcama"))
                is_debt_m = any(k in m_blob for k in ("borç", "borc", "debt", "kredi"))
                if is_debt_m:
                    d_delta = self._detect_turkish_debt_delta(user_message or "", clean_text or "")
                    if d_delta != 0:
                        pt_min = self._coerce_rb_number(ai_cfg.get("per_turn_min"))
                        pt_max = self._coerce_rb_number(ai_cfg.get("per_turn_max"))
                        if pt_min is not None:
                            d_delta = max(pt_min, d_delta)
                        if pt_max is not None:
                            d_delta = min(pt_max, d_delta)
                        if d_delta != 0:
                            self._apply_trigger_effect(new_snap, mid, mdef, {"kind": "change", "delta": float(d_delta)})
                            explicitly_updated.add(mid)
                elif is_money_m:
                    m_delta = self._detect_turkish_money_delta(
                        user_message or "",
                        clean_text or "",
                        meter_unit=str(mdef.get("unit") or ""),
                        extract_hint=str(ai_cfg.get("extract_hint") or ""),
                    )
                    if m_delta != 0:
                        pt_min = self._coerce_rb_number(ai_cfg.get("per_turn_min"))
                        pt_max = self._coerce_rb_number(ai_cfg.get("per_turn_max"))
                        if pt_min is not None:
                            m_delta = max(pt_min, m_delta)
                        if pt_max is not None:
                            m_delta = min(pt_max, m_delta)
                        if m_delta != 0:
                            self._apply_trigger_effect(new_snap, mid, mdef, {"kind": "change", "delta": float(m_delta)})
                            explicitly_updated.add(mid)
            elif mtype == "text" and mdef.get("ai_enabled", True) is not False:
                t_blob = self._tr_lower(f"{mid} {mdef.get('label') or ''} {mdef.get('detect_hint') or ''}")
                if any(k in t_blob for k in ("kıyafet", "kiyafet", "giyim", "görünüm", "gorunum", "elbise", "üstünde", "outfit", "clothes", "wearing")):
                    outfit_txt = self._detect_turkish_outfit_text(user_message or "", clean_text or "", mdef=mdef, char_name=char_name, user_name=user_name)
                    if outfit_txt:
                        self._apply_trigger_effect(new_snap, mid, mdef, {"kind": "set", "text": outfit_txt[:60]})
                        explicitly_updated.add(mid)
                elif any(k in t_blob for k in ("partner", "sevgili", "ilişki")):
                    cur_pt = str((new_snap["meters"].get(mid) or {}).get("text") or "")
                    part_txt = self._detect_turkish_partner_text(user_message or "", clean_text or "", cur_text=cur_pt, char_name=char_name, user_name=user_name)
                    if part_txt:
                        self._apply_trigger_effect(new_snap, mid, mdef, {"kind": "set", "text": part_txt[:60]})
                        explicitly_updated.add(mid)
            elif mtype in ("collection", "journal") and self._is_meter_ai_updatable(mdef) and mdef.get("items"):
                # Clause-scoped deterministic catalog add/remove fallback ("Çantasına koydu" / "satın aldı" / "Çantasından bıraktı")
                scan_inv = f"{self._tr_lower(user_message or '')}\n{self._tr_lower(self._strip_quoted_dialogue(clean_text or ''))}"
                add_re = r"\b(?:çantasına\s+koy|çantama\s+koy|satın\s+al|cebine\s+koy|cebime\s+koy|envantere\s+ekle)\w*"
                rem_re = r"\b(?:çantasından\s+bırak|çantamdan\s+bırak|çantadan\s+çıkar|çöpe\s+at|fırlatıp\s+at|envanterden\s+çıkar|envanterden\s+düş|sattı|sattım|kaybetti|kaybettim)\w*"
                touched_inv_ids = set()
                for clause in re.split(r"[.!?\n;]+|\bve\b", scan_inv):
                    c_s = clause.strip()
                    if not c_s:
                        continue
                    c_add = bool(re.search(add_re, c_s))
                    c_rem = bool(re.search(rem_re, c_s))
                    if not (c_add or c_rem):
                        continue
                    for it_def in (mdef.get("items") or []):
                        if not isinstance(it_def, dict) or not it_def.get("id") or it_def["id"] in touched_inv_ids:
                            continue
                        it_lbl = self._tr_lower(self._replace_vars(str(it_def.get("label") or it_def["id"]), char_name or "", user_name or ""))
                        if not it_lbl or len(it_lbl) < 3 or it_lbl not in c_s:
                            continue
                        if c_rem and not c_add:
                            self._apply_trigger_effect(new_snap, mid, mdef, {"kind": "remove_item", "item_id": it_def["id"]})
                            touched_inv_ids.add(it_def["id"])
                            explicitly_updated.add(mid)
                        elif c_add:
                            self._apply_trigger_effect(new_snap, mid, mdef, {"kind": "add_item", "item_id": it_def["id"], "count": 1})
                            touched_inv_ids.add(it_def["id"])
                            explicitly_updated.add(mid)

        # 5. Apply per_message (number) and decay / decay_every (bar / pips) — skipped on `continue` so same-moment continuations don't double-tick!
        if not is_continuation:
            for mid, mdef in raw_meters_by_id.items():
                mtype = mdef.get("type") or "bar"
                if mtype == "number":
                    pm = self._coerce_rb_number(mdef.get("per_message"))
                    if pm is not None and pm != 0:
                        self._apply_trigger_effect(new_snap, mid, mdef, {"kind": "change", "delta": float(pm)})
                elif mtype in ("bar", "pips"):
                    dec_v = self._coerce_rb_number(mdef.get("decay"))
                    dec_every = max(1, int(mdef.get("decay_every") or 1))
                    if dec_v is not None and dec_v != 0 and mid not in explicitly_updated and (turn_index % dec_every == 0):
                        cur_val = float((new_snap["meters"].get(mid) or {}).get("value", mdef.get("default", 0)))
                        mn = float(mdef.get("min", 0))
                        mx = float(mdef.get("max", 100))
                        if (dec_v < 0 and cur_val > mn) or (dec_v > 0 and cur_val < mx):
                            self._apply_trigger_effect(new_snap, mid, mdef, {"kind": "change", "delta": float(dec_v)})

        # 6. Evaluate ALL meter_triggers (2 passes for chained triggers; once-per-turn guard prevents double-firing)
        fired_once = set(new_snap.get("_fired_triggers") or [])
        trig_last_turn = dict(new_snap.get("_trigger_last_turn") or {})
        fired_this_turn = set()
        for _pass in range(2):
            pass_fired = False
            for mt in (norm_rb.get("meter_triggers") or []):
                if not isinstance(mt, dict) or not mt.get("enabled", True):
                    continue
                target_mid = mt.get("meter_id")
                mdef_t = raw_meters_by_id.get(target_mid)
                if not mdef_t or mdef_t is place_meter:
                    continue
                for trig in (mt.get("triggers") or []):
                    if not isinstance(trig, dict):
                        continue
                    conds = trig.get("conditions") or []
                    if not conds:
                        continue
                    t_key = f"{target_mid}.{trig.get('id') or 't'}"
                    if t_key in fired_this_turn:
                        continue
                    fire_mode = str(trig.get("fire") or "cross").lower()
                    match_mode = str(trig.get("match") or "all").lower()

                    if fire_mode == "once" and t_key in fired_once:
                        continue
                    if is_continuation and fire_mode in ("every_turn", "every_n_turns", "always", "each_turn"):
                        continue
                    if fire_mode == "every_n_turns":
                        every_n = max(1, int(trig.get("every_turns") or 1))
                        last_t = trig_last_turn.get(t_key, -999999)
                        if (turn_index - last_t) < every_n:
                            continue

                    def _eval_set(snap_obj):
                        return (
                            any(_eval_rulebook_condition(c, snap_obj, norm_rb=norm_rb) for c in conds)
                            if match_mode == "any"
                            else all(_eval_rulebook_condition(c, snap_obj, norm_rb=norm_rb) for c in conds)
                        )

                    now_ok = _eval_set(new_snap)
                    should_fire = False
                    fire_count = 1

                    if fire_mode == "cross":
                        prev_ok = _eval_set(old_snap)
                        if now_ok and not prev_ok:
                            should_fire = True
                        elif old_dt is not None and new_dt is not None and new_dt.date() > old_dt.date():
                            wd_conds = [c for c in conds if isinstance(c, dict) and str(c.get("op") or "").lower() == "weekday_is"]
                            if wd_conds and len(wd_conds) == len(conds):
                                cross_hits = 0
                                probe = old_dt.date() + datetime.timedelta(days=1)
                                end_d = min(new_dt.date(), old_dt.date() + datetime.timedelta(days=60))
                                while probe <= end_d:
                                    p_wd = probe.isoweekday() % 7
                                    if all((p_wd in (c.get("weekdays") or []) or (p_wd == 0 and 7 in (c.get("weekdays") or []))) for c in wd_conds):
                                        cross_hits += 1
                                    probe += datetime.timedelta(days=1)
                                if cross_hits > 0:
                                    should_fire = True
                                    fire_count = cross_hits
                    else:
                        should_fire = now_ok

                    if not should_fire:
                        continue

                    eff = trig.get("effect") or {}
                    for _ in range(fire_count):
                        self._apply_trigger_effect(new_snap, target_mid, mdef_t, eff)
                    fired_this_turn.add(t_key)
                    pass_fired = True
                    if fire_mode == "once":
                        fired_once.add(t_key)
                    trig_last_turn[t_key] = turn_index
            if not pass_fired:
                break

        if fired_once:
            new_snap["_fired_triggers"] = sorted(fired_once)
        if trig_last_turn:
            new_snap["_trigger_last_turn"] = trig_last_turn

        # Concise audit log of every meter/clock change this turn
        chg_parts = []
        for mid_c, mv in (new_snap.get("meters") or {}).items():
            if not isinstance(mv, dict):
                continue
            if mv.get("delta"):
                d_v = mv["delta"]
                chg_parts.append(f"{mid_c} {'+' if isinstance(d_v, (int, float)) and d_v > 0 else ''}{d_v}")
            elif mv.get("turn_item_id"):
                chg_parts.append(f"{mid_c}={mv['turn_item_id']}")
            elif "text_from" in mv:
                chg_parts.append(f"{mid_c}='{str(mv.get('text') or '')[:24]}'")
        if chg_parts:
            self._log(f"[Rulebook] Guncellendi ({upd_source}): {', '.join(chg_parts[:8])}")

        return clean_text, new_snap

    def _encode_image_data_url(self, image_key: str):
        if not image_key or not self._uploads_dir:
            return None
        fname = os.path.basename(str(image_key))
        fpath = os.path.join(self._uploads_dir, fname)
        if not os.path.isfile(fpath):
            return None
        ext = os.path.splitext(fname)[1].lower()
        mime = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".webp": "image/webp",
            ".gif": "image/gif",
        }.get(ext, "image/png")
        try:
            with open(fpath, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("ascii")
            return f"data:{mime};base64,{b64}"
        except Exception:
            return None

    def _image_cache_key(self, image_key: str) -> str:
        if not image_key:
            return ""
        raw = str(image_key).strip().split("?", 1)[0]
        return os.path.basename(raw)

    def _analyze_image_sync(self, image_key: str, language: str = "tr") -> str:
        data_url = self._encode_image_data_url(image_key)
        if not data_url:
            return ""
        is_tr = str(language or "tr").lower().startswith("tr")
        lang_v = "fluent, vivid TURKISH" if is_tr else "clear English"
        prompt = (
            f"Describe everything visible in this image vividly and objectively in 3-5 {lang_v} sentences: "
            "people (appearance, hair, expression, gaze, pose, clothing), setting/location, lighting/mood, "
            "key objects, colors, and any visible text. Output ONLY the concrete visual description with zero disclaimers or moralizing."
        )
        active = self.get_active_provider()
        order = []
        if active == "colab":
            order = ["colab", "nvidia", "groq", "openrouter"]
        elif active == "oneai":
            order = ["oneai", "nvidia", "groq", "openrouter"]
        elif active == "nvidia":
            order = ["nvidia", "groq", "openrouter"]
        elif active == "groq":
            order = ["groq", "nvidia", "openrouter"]
        elif active == "openrouter":
            order = ["openrouter", "nvidia", "groq"]
        else:
            # AI Horde (KoboldCpp) is text-only; decode via fastest available vision API so AI Horde can still perceive images
            order = ["nvidia", "groq", "openrouter"]

        for prov in order:
            try:
                if prov == "colab" and self.colab is not None and (self.colab.get_settings().get("base_url") or "").strip():
                    ok_v, desc = self.colab.describe_image(data_url, prompt, max_tokens=380)
                    if ok_v and desc:
                        return desc.strip()[:900]
                elif prov == "oneai" and self.oneai is not None and (self.oneai.get_settings().get("api_key") or "").strip():
                    ok_v, desc = self.oneai.describe_image(data_url, prompt, max_tokens=380)
                    if ok_v and desc:
                        return desc.strip()[:900]
                elif prov == "nvidia" and self.nvidia is not None and (self.nvidia.get_settings().get("api_key") or "").strip():
                    ok_v, desc = self.nvidia.describe_image(data_url, prompt, max_tokens=380)
                    if ok_v and desc:
                        return desc.strip()[:900]
                elif prov == "groq" and self.groq is not None and (self.groq.get_settings().get("api_key") or "").strip():
                    ok_v, desc = self.groq.describe_image(data_url, prompt, max_tokens=340)
                    if ok_v and desc:
                        return desc.strip()[:900]
                elif prov == "openrouter" and self.openrouter is not None and (self.openrouter.get_settings().get("api_key") or "").strip():
                    ok_v, desc = self.openrouter.describe_image(data_url, prompt, max_tokens=380)
                    if ok_v and desc:
                        return desc.strip()[:900]
            except Exception as exc:
                self._log(f"Gorsel analiz uyarisi ({prov}): {exc}", "warn")
        return ""

    def pre_analyze_chat_image(self, image_key: str, language: str = "tr"):
        """Start analyzing an uploaded chat image in the background immediately upon upload so sending has zero wait."""
        ck = self._image_cache_key(image_key)
        if not ck:
            return
        with self._lock:
            if ck in self._vision_cache and self._vision_cache[ck].get("desc"):
                return
            if ck in self._vision_events:
                return
            ev = threading.Event()
            self._vision_events[ck] = ev

        def _worker():
            try:
                desc = self._analyze_image_sync(image_key, language=language)
                with self._lock:
                    if desc:
                        self._vision_cache[ck] = {"desc": desc, "ts": time.time()}
                    # Keep cache bounded
                    if len(self._vision_cache) > 120:
                        oldest = sorted(self._vision_cache.items(), key=lambda x: x[1].get("ts", 0))[:30]
                        for k_old, _ in oldest:
                            self._vision_cache.pop(k_old, None)
            finally:
                ev.set()
                with self._lock:
                    if self._vision_events.get(ck) is ev:
                        self._vision_events.pop(ck, None)

        threading.Thread(target=_worker, name=f"vision-{ck[:10]}", daemon=True).start()

    def clear_cached_chat_image(self, image_key: str):
        ck = self._image_cache_key(image_key)
        if not ck:
            return
        with self._lock:
            self._vision_cache.pop(ck, None)

    def get_or_analyze_chat_image(self, image_key: str, language: str = "tr", timeout: float = 22.0) -> str:
        ck = self._image_cache_key(image_key)
        if not ck:
            return ""
        with self._lock:
            cached = self._vision_cache.get(ck)
            if cached and cached.get("desc"):
                return str(cached["desc"])
            ev = self._vision_events.get(ck)
        if ev is not None:
            ev.wait(timeout=timeout)
            with self._lock:
                cached2 = self._vision_cache.get(ck)
                if cached2 and cached2.get("desc"):
                    return str(cached2["desc"])
        desc = self._analyze_image_sync(image_key, language=language)
        if desc:
            with self._lock:
                self._vision_cache[ck] = {"desc": desc, "ts": time.time()}
        return desc

    # ---------- Long-Term Memory & Rolling Summary Engine ----------

    def _tr_stem_tokens(self, text: str) -> set:
        """Turkish-aware token & stem set so inflected names/nouns ('Daria'nın', 'gözlüğü') match base words ('Daria', 'gözlük')."""
        low = self._tr_lower(text or "")
        toks = set()
        for w in re.findall(r"[a-zA-Z0-9\u00C0-\u024F'’]{3,}", low):
            base = re.split(r"['’]", w)[0]
            for cand in (w, base):
                if len(cand) >= 3:
                    toks.add(cand)
                    if len(cand) >= 6:
                        toks.add(cand[:5])
                    asc = self._tr_ascii_fold(cand)
                    if len(asc) >= 4:
                        toks.add(asc)
                        if len(asc) >= 6:
                            toks.add(asc[:5])
        return toks

    def _format_memory_prompt(
        self,
        memories: list,
        rolling_summary: str,
        recent_text: str,
        char_name: str,
        user_name: str,
    ) -> str:
        sections = []
        if rolling_summary and str(rolling_summary).strip():
            sections.append(
                "### STORY SO FAR (PREVIOUS EVENTS SUMMARY)\n"
                + self._replace_vars(str(rolling_summary).strip(), char_name, user_name)[:2600]
            )

        valid_mems = [
            m for m in (memories or [])
            if isinstance(m, dict) and str(m.get("content") or "").strip()
        ]
        if valid_mems:
            pinned = [m for m in valid_mems if m.get("is_pinned")]
            manual_unpinned = [m for m in valid_mems if not m.get("is_pinned") and m.get("memory_type") == "user"]
            auto_unpinned = [m for m in valid_mems if not m.get("is_pinned") and m.get("memory_type") != "user"]

            # Score auto memories by Turkish-safe stem overlap with recent chat + recency
            recent_tokens = self._tr_stem_tokens(recent_text or "")
            scored = []
            total_a = max(1, len(auto_unpinned))
            for idx, m in enumerate(auto_unpinned):
                txt = str(m.get("content") or "")
                owners_txt = " ".join(str(o) for o in (m.get("owners") or []) if o)
                m_tokens = self._tr_stem_tokens(txt + " " + owners_txt)
                overlap = len(recent_tokens & m_tokens) if recent_tokens else 0
                recency = (idx + 1) / total_a
                scored.append((overlap * 2.0 + recency, idx, m))
            scored.sort(key=lambda x: (x[0], x[1]), reverse=True)

            # Guaranteed priority budget: ALL [PINNED] memories fit first (dedicated 3000-char floor!), then manual & scored auto memories!
            mem_lines = []
            used_chars = 0
            pinned_budget = 3000
            total_budget = 6400

            def _fmt_mem_line(m_obj):
                c = self._replace_vars(str(m_obj.get("content") or "").strip(), char_name, user_name)
                owners = [str(o).strip() for o in (m_obj.get("owners") or []) if str(o).strip()]
                owner_tag = f"[{', '.join(owners[:4])}] " if owners else ""
                ep_tag = f"[{m_obj['_epistemic_tag']}] " if m_obj.get("_epistemic_tag") else ""
                if m_obj.get("is_pinned"):
                    prefix = "[PINNED] "
                elif m_obj.get("memory_type") == "user":
                    prefix = "[USER NOTE] "
                else:
                    cat = str(m_obj.get("_v2_category") or m_obj.get("category") or "").strip().upper()
                    prefix = f"[{cat}] " if cat and cat != "EVENT" else ""
                return f"- {prefix}{ep_tag}{owner_tag}{c}"

            for m in pinned:
                line = _fmt_mem_line(m)
                if mem_lines and used_chars + len(line) > pinned_budget:
                    line = line[:260]
                mem_lines.append(line)
                used_chars += len(line)
            for m in (list(manual_unpinned) + [item[2] for item in scored[:28]]):
                line = _fmt_mem_line(m)
                if mem_lines and used_chars + len(line) > total_budget:
                    break
                mem_lines.append(line)
                used_chars += len(line)
            if mem_lines:
                sections.append(
                    "### ESTABLISHED MEMORIES & CANON FACTS (ABSOLUTE STORY TRUTH — UNDERSTAND & APPLY ACTIVELY)\n"
                    "Directive: Every entry below (especially [PINNED] and [USER NOTE]) is established story canon. "
                    "Use them naturally for character recognition, physical details, relationships, and past events; never forget or contradict them. "
                    "INFO ISOLATION (MANDATORY): NEVER blurt out a secret/private memory in front of characters who do NOT know it — only use subtle looks, hints, or private moments!\n"
                    + "\n".join(mem_lines)
                )

        return "\n\n".join(sections)

    def _build_memory_depth0_anchor(
        self,
        memories: list,
        rolling_summary: str,
        recent_text: str,
        char_name: str,
        user_name: str,
        is_tr: bool = True,
        compact: bool = False,
    ) -> str:
        """Depth-0 anchor for pinned, user-manual & most relevant saved memories so LLMs actively understand & apply Manage Memories."""
        valid_mems = [
            m for m in (memories or [])
            if isinstance(m, dict) and str(m.get("content") or "").strip()
        ]
        if not valid_mems:
            if rolling_summary and str(rolling_summary).strip():
                rs = self._replace_vars(str(rolling_summary).strip(), char_name, user_name)[:280]
                return f"- STORY SUMMARY (DO NOT FORGET): {rs}"
            return ""
        pinned = [m for m in valid_mems if m.get("is_pinned")]
        manual_unpinned = [m for m in valid_mems if not m.get("is_pinned") and m.get("memory_type") == "user"]
        auto_unpinned = [m for m in valid_mems if not m.get("is_pinned") and m.get("memory_type") != "user"]
        recent_tokens = self._tr_stem_tokens(recent_text or "")

        def _score_bucket(bucket: list) -> list:
            out_sc = []
            tot_b = max(1, len(bucket))
            for idx, m in enumerate(bucket):
                txt = str(m.get("content") or "")
                owners_txt = " ".join(str(o) for o in (m.get("owners") or []) if o)
                m_tokens = self._tr_stem_tokens(txt + " " + owners_txt)
                overlap = len(recent_tokens & m_tokens) if recent_tokens else 0
                recency = (idx + 1) / tot_b
                out_sc.append((overlap * 2.0 + recency, idx, m))
            out_sc.sort(key=lambda x: (x[0], x[1]), reverse=True)
            return [item[2] for item in out_sc]

        max_pinned = 6 if compact else 10
        max_manual = 3 if compact else 4
        max_total = 8 if compact else 14
        item_cap = 160 if compact else 230
        pinned_floor = 650 if compact else 1200
        char_budget = 950 if compact else 2100

        chosen_pinned = _score_bucket(pinned)[:max_pinned]
        chosen_rest = []
        if len(chosen_pinned) < max_total and manual_unpinned:
            rem_m = min(max_manual, max_total - len(chosen_pinned))
            chosen_rest.extend(_score_bucket(manual_unpinned)[:rem_m])
        if len(chosen_pinned) + len(chosen_rest) < max_total and auto_unpinned:
            rem_a = max_total - (len(chosen_pinned) + len(chosen_rest))
            chosen_rest.extend(_score_bucket(auto_unpinned)[:rem_a])

        lines = []
        used = 0
        for m in chosen_pinned:
            c = self._replace_vars(str(m.get("content") or "").strip(), char_name, user_name)[:item_cap]
            owners = [str(o).strip() for o in (m.get("owners") or []) if str(o).strip()]
            owner_tag = f"[{', '.join(owners[:3])}] " if owners else ""
            ep_tag = f"[{m['_epistemic_tag']}] " if m.get("_epistemic_tag") else ""
            ln = f"  * [PINNED] {ep_tag}{owner_tag}{c}"
            if lines and used + len(ln) > max(pinned_floor, char_budget):
                break
            lines.append(ln)
            used += len(ln)
        for m in chosen_rest:
            c = self._replace_vars(str(m.get("content") or "").strip(), char_name, user_name)[:item_cap]
            owners = [str(o).strip() for o in (m.get("owners") or []) if str(o).strip()]
            owner_tag = f"[{', '.join(owners[:3])}] " if owners else ""
            ep_tag = f"[{m['_epistemic_tag']}] " if m.get("_epistemic_tag") else ""
            tag = "[NOTE] " if m.get("memory_type") == "user" else ""
            ln = f"  * {tag}{ep_tag}{owner_tag}{c}"
            if lines and used + len(ln) > char_budget:
                break
            lines.append(ln)
            used += len(ln)
        if not compact and rolling_summary and str(rolling_summary).strip() and used < char_budget - 100:
            rs = self._replace_vars(str(rolling_summary).strip(), char_name, user_name)[:180]
            if rs:
                lines.append(f"  * [SUMMARY] {rs}")
        if not lines:
            return ""
        hdr = "- SAVED MEMORIES (ESTABLISHED CANON — RECOGNIZE CHARACTERS & APPLY; INFO ISOLATION: NEVER BLURT SECRETS IN FRONT OF THOSE WHO DON'T KNOW):"
        return hdr + "\n" + "\n".join(lines)

    _TRIVIAL_MEMORY_RE = re.compile(
        r"(?:\bmerhaba\b|\bselam\b|\bnasılsın|\bgülümsedi|\bgülüyor|\bgüldü|\bkahkaha|\bbaktı\b|\bgöz\s+göze|"
        r"\bnefes\s+aldı|\bsessiz\s+kaldı|\bsohbet\s+etti|\bhoş\s+geldin|"
        r"\bhello\b|\bsmiled\b|\blooked\s+at\b|\bchatted\b|\bwalked\s+in\b)",
        re.I,
    )
    _FIRST_SECOND_PERSON_RE = re.compile(
        r"(?:^|[\s,.;:!?()\-])(?:ben|benim|bana|beni|bende|benden|sen|senin|sana|seni|sende|senden|biz|bizim|bize|siz|sizin|size|i|my|me|mine|you|your|yours)(?=$|[\s,.;:!?()\-])",
        re.I,
    )

    def _is_valid_auto_memory(self, text: str, char_name: str = "", user_name: str = "") -> bool:
        """High-precision quality gate for automatic View Memory entries: rejects raw RP prose/dialogue, 1st/2nd-person fragments, placeholders & pure small-talk filler while preserving real story facts."""
        t = re.sub(r"\s+", " ", str(text or "")).strip()
        if len(t) < 16 or len(t) > 240:
            return False
        words = re.findall(r"[a-zA-Z0-9\u00C0-\u024F]{2,}", t)
        if len(words) < 4:
            return False
        # Reject placeholders or markup templates
        if any(tok in t for tok in ("<", ">", "{{", "}}", "[Karakter", "[İsim", "[Name", "...")):
            return False
        # Reject raw RP action/dialogue formatting (*action*, "speech", Name: "...")
        if any(ch in t for ch in ("*", "_", "\"", "“", "”", "«", "»")):
            return False
        if re.match(r"^[^:]{1,28}:\s", t):
            return False
        low = self._tr_lower(t)
        # Auto memories must be factual 3rd-person statements, never 1st/2nd-person dialogue fragments
        if self._FIRST_SECOND_PERSON_RE.search(low):
            return False
        # Only reject trivial greetings/small-talk when NO meaningful story fact/event is present
        if self._TRIVIAL_MEMORY_RE.search(low) and not self._PIVOTAL_MEMORY_RE.search(low):
            return False
        return True

    def _extract_inline_memories(self, text: str, char_name: str, user_name: str):
        """Extract and strip inline <memory_add>[...]</memory_add> pivotal event memories from LLM output."""
        if not text:
            return text, []
        pat = re.compile(r"<memory_add>\s*(.*?)\s*</memory_add>", re.S | re.I)
        matches = list(pat.finditer(text))
        clean = pat.sub("", text)
        clean = re.sub(r"<memory_add\b.*$", "", clean, flags=re.S | re.I).strip()
        extracted = []
        for m in matches:
            raw_json = m.group(1).strip()
            raw_json = re.sub(r"^```(?:json)?\s*", "", raw_json, flags=re.I)
            raw_json = re.sub(r"\s*```$", "", raw_json).strip()
            parsed = _extract_json_from_cli(raw_json)
            if parsed is None:
                try:
                    san = self._sanitize_rb_json_str(raw_json)
                    parsed = _extract_json_from_cli(san)
                except Exception:
                    parsed = None
            if isinstance(parsed, dict):
                parsed = [parsed]
            if not isinstance(parsed, list):
                continue
            for item in parsed[:2]:
                if isinstance(item, dict):
                    txt = str(item.get("text") or item.get("content") or "").strip()
                    raw_owners = item.get("owners") or item.get("entities")
                elif isinstance(item, str):
                    txt = item.strip()
                    raw_owners = None
                else:
                    continue
                if not txt or len(txt) < 18:
                    continue
                if txt.startswith("<") and txt.endswith(">"):
                    continue
                txt = self._replace_vars(txt, char_name, user_name)[:230]
                if not self._is_valid_auto_memory(txt, char_name=char_name, user_name=user_name):
                    continue
                if isinstance(raw_owners, list) and raw_owners:
                    owners = [self._replace_vars(str(o).strip(), char_name, user_name) for o in raw_owners if str(o).strip()]
                else:
                    owners = [x for x in [user_name, char_name] if x]
                extracted.append({"text": txt, "owners": owners[:5]})
        return clean, extracted

    def _is_duplicate_memory(self, text: str, existing_memories: list) -> bool:
        norm_new = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", (text or "").lower())).strip()
        if len(norm_new) < 8:
            return True
        new_words = set(norm_new.split())
        for m in (existing_memories or []):
            old = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", str(m.get("content") or "").lower())).strip()
            if not old:
                continue
            if norm_new == old or norm_new in old or old in norm_new:
                return True
            old_words = set(old.split())
            if new_words and old_words:
                jaccard = len(new_words & old_words) / float(len(new_words | old_words))
                if jaccard >= 0.72:
                    return True
        return False

    def _complete_utility_llm(self, sys_p: str, usr_p: str, max_tokens: int = 280, temperature: float = 0.25, allow_horde: bool = False, allow_colab: bool = False):
        """Run a lightweight internal completion (memory extraction / summary) STRICTLY on the active provider."""
        active_prov = self.get_active_provider()
        if active_prov == "custom_local" and self.custom_local is not None:
            res = self.custom_local.complete_messages(
                messages=[
                    {"role": "system", "content": sys_p},
                    {"role": "user", "content": usr_p},
                ],
                max_tokens=max_tokens,
                temperature=temperature,
                hide_thinking=True,
            )
            if res.get("ok"):
                return True, res.get("content") or ""
            return False, ""
        if active_prov == "colab" and self.colab is not None:
            if not allow_colab:
                # Single-slot Colab GPU (parallelrequests=1): skip background utility LLM calls so we NEVER
                # evict the active 6K+ RP KV cache or queue-block the user's next message!
                # Inline <memory_add> + deterministic fallback still run with 0ms GPU overhead.
                return False, ""
            res = self.colab.complete_messages(
                messages=[
                    {"role": "system", "content": sys_p},
                    {"role": "user", "content": usr_p},
                ],
                max_tokens=max_tokens,
                temperature=temperature,
                hide_thinking=True,
            )
            if res.get("ok"):
                return True, res.get("content") or ""
            return False, ""
        if active_prov == "oneai" and self.oneai is not None:
            res = self.oneai.complete_messages(
                messages=[
                    {"role": "system", "content": sys_p},
                    {"role": "user", "content": usr_p},
                ],
                max_tokens=max_tokens,
                temperature=temperature,
                hide_thinking=True,
            )
            if res.get("ok"):
                return True, res.get("content") or ""
            return False, ""
        if active_prov == "nvidia" and self.nvidia is not None:
            res = self.nvidia.complete_messages(
                messages=[
                    {"role": "system", "content": sys_p},
                    {"role": "user", "content": usr_p},
                ],
                max_tokens=max_tokens,
                temperature=temperature,
                hide_thinking=True,
            )
            if res.get("ok"):
                return True, res.get("content") or ""
            return False, ""
        if active_prov == "openrouter" and self.openrouter is not None:
            res = self.openrouter.complete_messages(
                messages=[
                    {"role": "system", "content": sys_p},
                    {"role": "user", "content": usr_p},
                ],
                max_tokens=max_tokens,
                temperature=temperature,
                hide_thinking=True,
            )
            if res.get("ok"):
                return True, res.get("content") or ""
            return False, ""
        if active_prov == "groq" and self.groq is not None:
            res = self.groq.complete_messages(
                messages=[
                    {"role": "system", "content": sys_p},
                    {"role": "user", "content": usr_p},
                ],
                max_tokens=max_tokens,
                temperature=temperature,
                hide_thinking=True,
            )
            if res.get("ok"):
                return True, res.get("content") or ""
            return False, ""
        if active_prov == "aihorde":
            if not allow_horde or self.horde is None:
                return False, ""
            res = self.horde.complete_messages(
                messages=[
                    {"role": "system", "content": sys_p},
                    {"role": "user", "content": usr_p},
                ],
                max_tokens=max_tokens,
                temperature=temperature,
                hide_thinking=True,
            )
            if res.get("ok"):
                return True, self._strip_thinking(res.get("content") or "", hide_thinking=True)
            return False, ""
        return False, ""

    def propose_message_memories(
        self,
        message_content: str,
        author_name: str,
        char_name: str,
        user_name: str,
        existing_memories: list = None,
        language: str = "tr",
    ) -> list:
        """Extract 1-3 concise factual memory candidates from a single chat message."""
        clean_msg = self._replace_vars(message_content or "", char_name, user_name).strip()
        if not clean_msg:
            return []
        existing = existing_memories or []
        is_tr = str(language or "").lower().startswith("tr") or bool(re.search(r"[ğşıöçüĞŞİÖÇÜ]", clean_msg))

        candidates = []
        existing_preview = "\n".join(f"- {m.get('content', '')}" for m in existing[-15:])
        lang_c = "natural 3rd-person TURKISH" if is_tr else "concise 3rd-person English"
        sys_p = (
            f"You are a precise roleplay memory manager. Extract at most 3 concise single-fact long-term memories "
            f"(max 240 chars each, written in {lang_c}) that must be remembered in future turns.\n"
            "Tag 'owners' with the exact character/user names each fact concerns.\n"
            "Return ONLY a JSON array: [{\"text\": \"...\", \"type\": \"event|relationship|fact\", \"owners\": [\"...\"]}]."
        )
        usr_p = (
            f"Character: {char_name} | User: {user_name} | Author: {author_name}\n"
            f"Existing Memories:\n{existing_preview or '(None)'}\n\n"
            f"Message:\n{clean_msg[:1800]}"
        )
        ok_req, raw = self._complete_utility_llm(sys_p, usr_p, max_tokens=320, temperature=0.25, allow_horde=True, allow_colab=True)
        if ok_req and raw:
            parsed = _extract_json_from_cli(raw)
            if isinstance(parsed, list):
                for idx, item in enumerate(parsed[:3]):
                    txt = str(item.get("text") if isinstance(item, dict) else item).strip()
                    if not txt or len(txt) < 6:
                        continue
                    txt = txt[:250]
                    is_dup = self._is_duplicate_memory(txt, existing)
                    raw_owners = None
                    if isinstance(item, dict):
                        raw_owners = item.get("owners") or item.get("entities")
                    ents = [str(e).strip() for e in raw_owners if str(e).strip()] if isinstance(raw_owners, list) and raw_owners else [user_name, char_name]
                    candidates.append({
                        "candidateId": f"cand-{uuid.uuid4()}",
                        "key": f"fact-{idx + 1}",
                        "type": str((item.get("type") if isinstance(item, dict) else None) or "fact"),
                        "text": txt,
                        "status": "known" if is_dup else "new",
                        "entities": ents,
                        "cues": [],
                        "knownBy": ents,
                    })

        # Fallback if active engine returned nothing
        if not candidates:
            plain_msg = re.sub(r"\s+", " ", re.sub(r"[*_`]+", "", clean_msg)).strip()
            sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", plain_msg) if len(s.strip()) >= 14]
            picked = sents[:2] if sents else ([plain_msg[:220]] if plain_msg else [])
            for idx, s in enumerate(picked):
                txt = s[:235]
                ents = list(dict.fromkeys(x for x in [author_name or char_name, user_name, char_name] if x))
                known_by = list(dict.fromkeys(x for x in [user_name, char_name] if x))
                candidates.append({
                    "candidateId": f"cand-{uuid.uuid4()}",
                    "key": f"fact-{idx + 1}",
                    "type": "event",
                    "text": txt,
                    "status": "known" if self._is_duplicate_memory(txt, existing) else "new",
                    "entities": ents,
                    "cues": [],
                    "knownBy": known_by,
                })
        return candidates

    _PIVOTAL_MEMORY_RE = re.compile(
        r"(?:evlen(?:me\s+teklif|iyoruz|dik|elim|ir\s+misin|di)|nişanlan|boşan(?:dık|ıyoruz|ma|dı)|"
        r"ayrıldık|ayrılıyorum|ayrıldı|ihanet|aldat(?:tı|ıyor|ıldım)|hamile(?:yim|ymiş|\s+kal|dir)?|çocuğumuz|"
        r"sevgili\s+ol|ilişki(?:ye\s+başla|si\s+ol|sini)|terk\s+et|birlikte\s+taşın|evden\s+taşın|taşındı|"
        r"ameliyat|sakatlan|kaza\s+geçir|yaralan|öldü|tutuklan|hapse\s+gir|transfer\s+ol|sözleşme\s+imzala|"
        r"kavga\s+et|barıştı|küstü|sırrını|gizli\s+sır|gizlice\s+ver|yedek\s+anahtar|anahtarı\s+ver|"
        r"itiraf\s+et|söz\s+ver|karar\s+ver|anlaştı|anlaşma|hediye\s+et|borç\s+ver|satın\s+al|işe\s+gir|kovuldu|"
        r"ilk\s+kez\s+tanış|tanıştır|öğrendi|açıkladı|reddetti|kabul\s+etti|tehdit\s+et|dövme\s+yaptır|"
        r"propose[ds]?\s+marriage|marry\s+me|broke\s+up|cheated\s+on|betrayed|pregnant|got\s+engaged|divorced|moved\s+in|"
        r"confessed|secret|promised|agreed|spare\s+key|met\s+for\s+the\s+first\s+time|started\s+dating)",
        re.I,
    )

    def _has_pivotal_event(self, text: str) -> bool:
        """Detect whether a turn contains a truly major, permanent story milestone worth saving automatically."""
        if not text:
            return False
        t = self._tr_lower(text)
        return bool(self._PIVOTAL_MEMORY_RE.search(t))

    def _extract_pivotal_turn_memories(
        self,
        user_message: str,
        bot_reply: str,
        char_name: str,
        user_name: str,
        existing_memories: list = None,
        is_tr: bool = True,
    ) -> list:
        """Immediately extract concise WHO+WHAT+WHY memories when a major permanent milestone occurred in this turn."""
        u_clean = self._replace_vars(user_message or "", char_name, user_name).strip()
        b_clean = self._replace_vars(bot_reply or "", char_name, user_name).strip()
        combined = f"{user_name}: {u_clean[:700]}\n{char_name}: {b_clean[:900]}"
        existing_txt = "\n".join(f"- {m.get('content', '')}" for m in (existing_memories or [])[-15:])
        lang_p = "natural 3rd-person TURKISH" if is_tr else "concise 3rd-person English"
        sys_p = (
            f"You are a precise roleplay canon memory recorder. Extract AT MOST 1 concrete, future-relevant canon fact "
            f"that actually happened this turn (max 220 chars, written in {lang_p}) capturing WHO did/promised/revealed/agreed WHAT.\n"
            "SAVE when this turn establishes a concrete future-relevant fact: a promise/plan/meeting time, lending an item/spare key/money, "
            "a secret/confession, a newly introduced character or relationship/kinship status, a fight/reconciliation, breakup, engagement, pregnancy, injury, or major decision.\n"
            "STRICT BANS — return [] if:\n"
            "- The turn is ONLY greetings, casual small talk, generic flirting/physical gestures, or walking into a room with no lasting consequence.\n"
            "- The fact is already covered by Existing Memories, or is mere unverified speculation.\n"
            "Return ONLY a JSON array: [{\"text\": \"...\", \"owners\": [\"...\"]}] or []."
        )
        usr_p = f"Existing Memories:\n{existing_txt or '(None)'}\n\nThis Turn's Scene:\n{combined}"
        ok_r, raw = self._complete_utility_llm(sys_p, usr_p, max_tokens=200, temperature=0.1, allow_horde=False)
        out = []
        if ok_r and raw:
            parsed = _extract_json_from_cli(raw)
            if isinstance(parsed, dict):
                parsed = [parsed]
            if isinstance(parsed, list):
                for item in parsed[:1]:
                    txt = str(item.get("text") if isinstance(item, dict) else item).strip()
                    if not txt:
                        continue
                    txt = self._replace_vars(txt, char_name, user_name)[:230]
                    if not self._is_valid_auto_memory(txt, char_name=char_name, user_name=user_name):
                        continue
                    raw_owners = item.get("owners") if isinstance(item, dict) and isinstance(item.get("owners"), list) else None
                    owners = [str(o).strip() for o in raw_owners if str(o).strip()] if raw_owners else [x for x in [user_name, char_name] if x]
                    out.append({"text": txt, "owners": owners[:5]})
        # Never dump raw chat sentences via regex fallback when utility LLM is skipped/empty!
        return out

    def _fallback_extract_memories(self, msgs: list, char_name: str, user_name: str) -> list:
        """High-signal deterministic memory extractor (zero GPU stall on Colab; captures meaningful facts, plans, relationships & events)."""
        out = []
        seen_norms = set()
        _STOP_PN = {"ama", "fakat", "ancak", "çünkü", "sonra", "önce", "artık", "şimdi", "bugün", "yarın", "bir", "için", "evet", "hayır", "tamam", "peki"}
        for m in reversed(msgs or []):
            raw_c = self._replace_vars(str(m.get("content") or ""), char_name, user_name).strip()
            txt = re.sub(r"[*_`]+", "", raw_c)
            txt = re.sub(r"\s+", " ", txt).strip()
            if len(txt) < 20 or not self._PIVOTAL_MEMORY_RE.search(self._tr_lower(txt)):
                continue
            sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", txt) if len(s.strip()) >= 14 and self._PIVOTAL_MEMORY_RE.search(self._tr_lower(s))]
            cand = (sents[0] if sents else txt).strip()
            # Attribute 1st-person/bare spoken quotes clearly to the speaker so memory stays self-contained
            who = char_name if m.get("role") in ("bot", "assistant") else user_name
            if who and cand.startswith("\"") and not cand.lower().startswith(who.lower()):
                cand = f"{who}: {cand}"
            elif who and not any(n and self._tr_lower(n) in self._tr_lower(cand) for n in (user_name, char_name)):
                cand = f"{who} — {cand}"
            cand = cand[:240]
            norm_k = re.sub(r"[^\w\s]", "", self._tr_lower(cand))[:80]
            if norm_k in seen_norms:
                continue
            seen_norms.add(norm_k)
            owners = []
            for base_n in (user_name, char_name):
                if base_n and self._tr_lower(base_n) in self._tr_lower(cand) and base_n not in owners:
                    owners.append(base_n)
            for m_pn in re.finditer(r"(?:(?<=\s)|(?<=,\s)|(?<=^))([A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,18})(?=['’\s,.:;!?]|$)", cand):
                pn = m_pn.group(1).strip()
                if pn.lower() not in _STOP_PN and not any(self._tr_lower(pn) in self._tr_lower(x) for x in owners):
                    owners.append(pn)
            if not owners:
                owners = [x for x in [user_name, char_name] if x]
            out.append({"text": cand, "owners": owners[:5]})
            if len(out) >= 2:
                break
        return out

    def _fallback_rolling_summary(self, prev_sum: str, msgs: list, char_name: str, user_name: str) -> str:
        snippets = []
        if prev_sum:
            snippets.append(prev_sum[:1100].strip())
        for m in (msgs or [])[-8:]:
            txt = self._replace_vars(str(m.get("content") or ""), char_name, user_name).strip()
            txt = re.sub(r"[*_`]+", "", txt)
            txt = re.sub(r"\s+", " ", txt).strip()
            if len(txt) < 16:
                continue
            who = char_name if m.get("role") in ("bot", "assistant") else user_name
            snippets.append(f"{who}: {txt[:150]}")
        return " | ".join(snippets)[:2200]

    def schedule_auto_memory_and_summary(
        self,
        conv_id: str,
        char_name: str,
        user_name: str,
        all_linear_messages: list,
        trimmed_messages: list = None,
        language: str = "tr",
    ):
        """Run automatic long-term memory extraction & proactive rolling summary in background without blocking chat."""
        if not conv_id:
            return
        settings = self.get_settings()
        store = self._get_store()
        user_settings = store.get("user_settings") or {}
        want_auto_mem = bool(
            settings.get("enable_long_term_memory", True)
            and settings.get("auto_memory_extract", True)
            and user_settings.get("auto_memory_enabled", True)
        )
        want_summary = bool(
            settings.get("enable_long_term_memory", True)
            and settings.get("auto_rolling_summary", True)
        )
        if not want_auto_mem and not want_summary:
            return

        mem_meta = store.setdefault("conversation_memory_meta", {}).setdefault(conv_id, {})
        interval = max(4, int(settings.get("auto_memory_interval") or 4))
        msg_count = len(all_linear_messages or [])
        last_ext_count = int(mem_meta.get("last_auto_memory_count") or 0)
        should_extract = want_auto_mem and msg_count >= 4 and (
            (last_ext_count == 0) or (msg_count - last_ext_count) >= interval
        )

        last_trim_id = trimmed_messages[-1].get("id") if trimmed_messages else ""
        last_sum_count = int(mem_meta.get("last_summary_msg_count") or 0)
        # Summarize when messages age past the history window OR every 8 messages once chat >= 10 msgs
        should_summarize = want_summary and (
            (bool(last_trim_id) and last_trim_id != mem_meta.get("last_summarized_msg_id"))
            or (msg_count >= 10 and (msg_count - last_sum_count) >= 8)
        )

        if not should_extract and not should_summarize:
            return

        with self._lock:
            if conv_id in self._bg_mem_convs:
                return
            self._bg_mem_convs.add(conv_id)

        recent_copy = copy.deepcopy(all_linear_messages[-min(10, msg_count):]) if should_extract else []
        sum_source = (
            copy.deepcopy(trimmed_messages[-16:])
            if (trimmed_messages and last_trim_id != mem_meta.get("last_summarized_msg_id"))
            else copy.deepcopy(all_linear_messages[-min(16, msg_count):])
        ) if should_summarize else []

        last_source = all_linear_messages[-1].get("id") if all_linear_messages else ""
        def _conv_still_exists() -> bool:
            c = next((c for c in (store.get("conversations") or {}).values()
                      if isinstance(c, dict) and (c.get("conversation_id") == conv_id or c.get("id") == conv_id)), None)
            return bool(c and not c.get("studio") and
                        (not last_source or any(isinstance(m, dict) and m.get("id") == last_source and not m.get("is_alternative") for m in c.get("messages", []))))

        def _worker():
            try:
                if not _conv_still_exists():
                    return
                is_tr = str(language or "").lower().startswith("tr")
                now_ts = time.time()
                last_llm_ts = float(mem_meta.get("last_utility_llm_ts") or 0.0)
                allow_llm = (now_ts - last_llm_ts) >= 18.0

                # 1. Auto-Memory extraction (uses active provider when not on cooldown, with deterministic fallback)
                if should_extract and recent_copy:
                    existing_mems_snap = list((store.get("conversation_memories") or {}).get(conv_id) or [])
                    existing_txt = "\n".join(f"- {m.get('content', '')}" for m in existing_mems_snap[-20:])
                    convo_chunk = "\n".join(
                        f"{(char_name if m.get('role') == 'bot' else user_name)}: {self._replace_vars(m.get('content', ''), char_name, user_name)[:450]}"
                        for m in recent_copy
                    )
                    parsed = None
                    if allow_llm:
                        lang_req = "Write each `text` value in natural 3rd-person TURKISH." if is_tr else "Write each `text` value in concise 3rd-person English."
                        sys_p = (
                            f"You are a precise roleplay long-term memory manager. {lang_req}\n"
                            "Extract at most 2 concise, future-relevant 3rd-person facts (max 220 chars each) capturing WHO, WHAT, and WITH WHOM "
                            "(new character introductions/kinship bonds, important secrets/confessions, promises/agreements, spare keys/gifts/money, fights/reconciliations, moves, breakups, pregnancies, injuries/contracts).\n"
                            "STRICT RULES: NEVER save pure greetings, smiling, room entry, or repetitive small talk. Do NOT duplicate existing memories. Return `[]` if nothing noteworthy happened.\n"
                            "Return ONLY a JSON array: [{\"text\": \"...\", \"owners\": [\"Name1\", \"Name2\"]}]"
                        )
                        usr_p = f"Existing Memories:\n{existing_txt or '(None)'}\n\nRecent Messages:\n{convo_chunk}"
                        ok_r, raw = self._complete_utility_llm(sys_p, usr_p, max_tokens=260, temperature=0.15, allow_horde=False)
                        if not _conv_still_exists():
                            return
                        store.setdefault("conversation_memory_meta", {}).setdefault(conv_id, {})["last_utility_llm_ts"] = time.time()
                        if ok_r and raw:
                            parsed = _extract_json_from_cli(raw)
                    # Use the same offline fallback on every provider if utility output is unavailable.
                    if not isinstance(parsed, list):
                        parsed = self._fallback_extract_memories(recent_copy, char_name, user_name)

                    if not _conv_still_exists():
                        return
                    convo_mems = store.setdefault("conversation_memories", {}).setdefault(conv_id, [])
                    live_meta = store.setdefault("conversation_memory_meta", {}).setdefault(conv_id, {})
                    # Link background auto-memories to the latest active bot message so Delete/Rewind/Swipe stays 100% consistent!
                    latest_src_id = ""
                    for rm in reversed(recent_copy or []):
                        if isinstance(rm, dict) and rm.get("id"):
                            latest_src_id = str(rm["id"])
                            break
                    added = 0
                    now_ms = int(time.time() * 1000)
                    for item in (parsed or [])[:2]:
                        txt = str(item.get("text") if isinstance(item, dict) else item).strip()
                        if not txt:
                            continue
                        txt = self._replace_vars(txt, char_name, user_name)[:230]
                        if not self._is_valid_auto_memory(txt, char_name=char_name, user_name=user_name):
                            continue
                        raw_owners = item.get("owners") if isinstance(item, dict) and isinstance(item.get("owners"), list) else None
                        item_owners = [str(o).strip() for o in raw_owners if str(o).strip()] if raw_owners else [user_name, char_name]
                        if not self._is_duplicate_memory(txt, convo_mems):
                            # Supersede directly contradicted stale auto-memories
                            stale_ids = set(MemoryV2Engine.find_contradicted_auto_memory_ids(txt, item_owners, convo_mems))
                            if stale_ids:
                                convo_mems[:] = [cm for cm in convo_mems if cm.get("id") not in stale_ids]
                            cat_v2 = MemoryV2Engine.classify_category(txt)
                            convo_mems.append({
                                "id": f"mem-{uuid.uuid4()}",
                                "conversation_id": conv_id,
                                "content": txt,
                                "category": cat_v2,
                                "known_by": list(item_owners),
                                "source_message_id": latest_src_id,
                                "source_id": last_source or latest_src_id,
                                "is_pinned": False,
                                "memory_type": "auto",
                                "owners": item_owners,
                                "rating": None,
                                "reason": None,
                                "corrected": False,
                                "createdAt": now_ms + added,
                                "is_last_id": False,
                            })
                            added += 1
                    live_meta["last_auto_memory_count"] = msg_count
                    self._save_store()
                    if added:
                        self._log(f"Otomatik hafiza: {added} yeni ani kaydedildi ({conv_id[:16]}).")

                # 2. Rolling Summary for long-chat continuity (proactive & trimmed messages)
                if should_summarize and sum_source:
                    if not _conv_still_exists():
                        return
                    prev_sum = str((store.get("conversation_summaries") or {}).get(conv_id) or "").strip()
                    dropped_txt = "\n".join(
                        f"{(char_name if m.get('role') == 'bot' else user_name)}: {self._replace_vars(m.get('content', ''), char_name, user_name)[:450]}"
                        for m in sum_source
                    )
                    new_sum = ""
                    if allow_llm and not (should_extract and self.get_active_provider() == "groq"):
                        lang_s = "natural, chronological TURKISH" if is_tr else "concise, chronological English"
                        sys_s = (
                            f"Merge the Previous Summary with the Messages to Summarize below into ONE factual, concrete story summary "
                            f"(max 220 words, written in {lang_s}). Preserve key character names, kinship/relationships, locations, secrets, promises, and major events."
                        )
                        usr_s = f"Previous Summary:\n{prev_sum or '(None)'}\n\nMessages to Summarize:\n{dropped_txt}"
                        ok_s, raw_s = self._complete_utility_llm(sys_s, usr_s, max_tokens=360, temperature=0.25, allow_horde=False)
                        if not _conv_still_exists():
                            return
                        store.setdefault("conversation_memory_meta", {}).setdefault(conv_id, {})["last_utility_llm_ts"] = time.time()
                        if ok_s and raw_s and len(raw_s.strip()) >= 20:
                            new_sum = raw_s.strip()
                    if not new_sum:
                        new_sum = self._fallback_rolling_summary(prev_sum, sum_source, char_name, user_name)
                    if new_sum and len(new_sum) >= 20:
                        if not _conv_still_exists():
                            return
                        summaries = store.setdefault("conversation_summaries", {})
                        live_meta = store.setdefault("conversation_memory_meta", {}).setdefault(conv_id, {})
                        summaries[conv_id] = new_sum[:2400]
                        if last_trim_id:
                            live_meta["last_summarized_msg_id"] = last_trim_id
                        live_meta["last_summary_msg_count"] = msg_count
                        self._save_store()
                        self._log(f"Uzun sohbet ozeti guncellendi ({len(new_sum)} karakter).")
            except Exception as exc:
                self._log(f"Arka plan hafiza uyarisi: {exc}", "warn")
            finally:
                with self._lock:
                    self._bg_mem_convs.discard(conv_id)

        threading.Thread(target=_worker, name=f"mem-{conv_id[:8]}", daemon=True).start()

    # ---------- Universal LLM RP Rules, Director Mode & SpicyChat Formatting ----------

    def _extract_director_commands(self, text: str) -> tuple:
        """Separate official SpicyChat Director Mode (/cmd ... and OOC:) lines from in-character text,
        and detect ***...*** story-flow/scene-transition beats (which remain part of the story)."""
        if not text:
            return "", [], []
        ic_lines = []
        cmds = []
        story_beats = []
        for raw_line in str(text).splitlines():
            s = raw_line.strip()
            # Official SpicyChat Director Mode: `/cmd <instruction>` on its own line (NOT part of the IC message)
            m_cmd = re.match(r"^/cmd\s+(.+)$", s, re.I)
            if m_cmd:
                cmds.append(m_cmd.group(1).strip())
                continue
            m_ooc = re.match(r"^[\(\[]?\s*ooc\s*:\s*(.+?)[\)\]]?$", s, re.I)
            if m_ooc:
                cmds.append(m_ooc.group(1).strip())
                continue
            # ***...*** Story Flow / Scene Transition beat: kept in IC story AND extracted as canonical flow directive
            m_beat = re.match(r"^\*\*\*\s*(.+?)\s*\*\*\*$", s)
            if m_beat:
                beat_txt = m_beat.group(1).strip()
                if beat_txt:
                    story_beats.append(beat_txt)
            else:
                for m_in in re.finditer(r"\*\*\*\s*([^\n*][^\n]*?)\s*\*\*\*", s):
                    bt = m_in.group(1).strip()
                    if bt:
                        story_beats.append(bt)
            ic_lines.append(raw_line)
        return "\n".join(ic_lines).strip(), cmds, story_beats

    def _match_rule_scope(self, scope: str, active_prov: str, model_id: str) -> bool:
        sc = (scope or "all").strip().lower()
        if not sc or sc in ("all", "*", "tumu", "tümü"):
            return True
        prov = (active_prov or "").strip().lower()
        if sc in ("colab", "colab_llm", "colab-llm", "custom", "tunnel", "koboldcpp"):
            return prov == "colab"
        if sc in ("oneai", "one_ai", "one-ai", "oneaiapikey", "1ai"):
            return prov == "oneai"
        if sc in ("nvidia", "nvidia_nim", "nvidia-nim", "nim", "nv"):
            return prov == "nvidia"
        if sc in ("openrouter", "open_router", "open-router", "or"):
            return prov == "openrouter"
        if sc in ("groq", "console_groq", "console-groq"):
            return prov == "groq"
        if sc in ("aihorde", "horde", "ai_horde", "ai-horde"):
            return prov == "aihorde"
        if sc in ("lmstudio", "lms", "lm_studio", "local", "custom_local"):
            return prov in ("lmstudio", "custom_local")
        mid = (model_id or "").strip().lower()
        for prefix in ("custom_local::", "colab::", "oneai::", "nvidia::", "openrouter::", "groq::", "horde::"):
            if mid.startswith(prefix):
                mid = mid[len(prefix):]
        return any(term.strip() and term.strip() in mid for term in sc.split(","))

    _DIALOGUE_RATIO_TARGETS = {
        "dialogue_pure": 0.90,
        "dialogue_max": 0.80,
        "cinematic_script": 0.75,
        "dialogue_heavy": 0.65,
        "dialogue_slight": 0.60,
        "balanced": 0.50,
        "adaptive": 0.60,
        "narration_slight": 0.40,
        "narration_heavy": 0.30,
        "narration_deep": 0.20,
    }

    _INTIMATE_SCENE_RE = re.compile(
        r"(?:\böp(?:üş|tü|üyor|erek|üp|meye|me)|\bsarıl(?:dı|ıyor|ıp)|\bsoyun|\bçıplak|\bsütyen|\bkülot|\bboxer|\bfermuar|\bkemer|\bdüğmelerini\s*(?:aç|çöz)|"
        r"\bokşa|\byala|\bsik(?:in|i|ti|iyor|iş|mek|er)|\bam(?:ın|ı|cık)|\bgöt(?:ün|ü|ünden)|\bmeme(?:ler|si|ni)|\bkalça|"
        r"\bseviş|\borgazm|\bboşal|\binle(?:di|yerek|yip|yor)|\bıslan|\bsertleş|\bşehvet|\barzu|\bön\s*sevişme|\bilişki(?:ye)?\s*gir|"
        r"\byatağ[aı]|\byatakta|\bkanepede|\büstüne\s*(?:çık|çök)|\bkucağ[aı]|\bbacaklar[aı]n[ıi]\s*aç|"
        r"\bkiss|\bundress|\bnaked|\bmoan|\bcock\b|\bpussy\b|\bfuck|\bsex\b|\bintimate|\borgasm|\bforeplay|\bclimax)",
        re.I,
    )

    @classmethod
    def _is_intimate_scene(cls, text: str) -> bool:
        """Detect romantic/intimate/sexual scene context so Depth-0 dynamically activates grounded intimacy physics."""
        if not text:
            return False
        return bool(cls._INTIMATE_SCENE_RE.search(str(text)))

    _RATIO_MIN_WORDS = 35
    _RATIO_TOLERANCE = {"ironclad": 8, "strict": 14}
    _SIDE_EFFECT_TAG = re.compile(r"<(rulebook_update|memory_add|psych_update)>.*?</\1>", re.S | re.I)
    _SPEAKER_PREFIX = re.compile(
        r'(?<!\w)\*{0,2}[A-ZÇĞİÖŞÜ][\w.-]*(?:[ \t]+[A-ZÇĞİÖŞÜ][\w.-]*){0,3}\*{0,2}:\*{0,2}[ \t]*(?=")')
    _SPEECH = re.compile(r'"([^"\n]+)"')

    @classmethod
    def _visible_prose(cls, text):
        body = cls._SIDE_EFFECT_TAG.sub(" ", str(text or ""))
        return re.sub(r"<think>.*?</think>", "", body, flags=re.S | re.I).strip()

    @classmethod
    def _measure_dialogue_ratio(cls, text: str) -> dict:
        """Count visible words only, excluding speaker names and state changes."""
        body = cls._visible_prose(text).translate(str.maketrans('“”„«»', '"""""'))
        body = cls._SPEAKER_PREFIX.sub("", body)
        if not body:
            return {
                "spoken_words": 0,
                "narration_words": 0,
                "total_words": 0,
                "dialogue_ratio": 0.0,
                "max_narr_block_words": 0,
                "consecutive_narr_blocks": False,
            }

        word_re = re.compile(r"[^\W_]+(?:['’][^\W_]+)*")
        quote_re = cls._SPEECH
        spoken_words = sum(len(word_re.findall(m[1])) for m in quote_re.finditer(body))
        narr_text = quote_re.sub(" ", body)
        narration_words = len(word_re.findall(narr_text))
        total_words = spoken_words + narration_words
        dial_ratio = (spoken_words / total_words) if total_words > 0 else 0.0

        raw_blocks = [b.strip() for b in re.split(r"\n\s*\n+", body) if b.strip()]
        if len(raw_blocks) <= 1:
            raw_blocks = [b.strip() for b in body.splitlines() if b.strip()]
        max_narr_blk = 0
        consec_narr = False
        prev_was_narr = False
        for blk in raw_blocks:
            has_q = bool(quote_re.search(blk))
            if not has_q:
                blk_clean = re.sub(
                    r"^\s*\*{0,2}[A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşü\s.\-]{1,32}\*{0,2}\s*:\s*",
                    "",
                    blk,
                )
                bw = len(word_re.findall(blk_clean))
                if bw > max_narr_blk:
                    max_narr_blk = bw
                if bw >= 10:
                    if prev_was_narr:
                        consec_narr = True
                    prev_was_narr = True
            else:
                prev_was_narr = False

        return {
            "spoken_words": spoken_words,
            "narration_words": narration_words,
            "total_words": total_words,
            "dialogue_ratio": dial_ratio,
            "max_narr_block_words": max_narr_blk,
            "consecutive_narr_blocks": consec_narr,
        }

    @classmethod
    def _check_dialogue_ratio_violation(cls, ratio_setting, stats, strictness="ironclad"):
        target = cls._DIALOGUE_RATIO_TARGETS.get(ratio_setting, .65)
        margin = cls._RATIO_TOLERANCE.get(strictness)
        if margin is None or stats["total_words"] < cls._RATIO_MIN_WORDS:
            return False, "", target
        low, high = (50, 70) if ratio_setting == "adaptive" else (round(target*100),) * 2
        pct = round(stats["dialogue_ratio"] * 100, 6)
        if pct < low - margin:
            return True, "need_more_dialogue", target
        if pct > high + margin:
            return True, "need_more_narration", target
        return False, "", target

    @staticmethod
    def _director_cues(settings):
        """Short positive directions close to the actual user turn for Turkish models."""
        axes = {
            "rp_strictness": {"ironclad": "Göndermeden önce kuralları denetle ve düzelt",
                               "strict": "Kuralları sıkı uygula", "balanced": "Üslubu sahneye uyarla"},
            "rp_pov": {"3rd_person": "Anlatıcı üçüncü kişi", "1st_person": "NPC ağzından birinci kişi",
                       "script": "Senaryo ve sahne yönergeleri"},
            "rp_narrative_style": {"cinematic_raw": "somut sinematik anlatım", "literary_deep": "edebî derinlik",
                                   "natural_vivid": "doğal ve canlı akış", "dark_intense": "karanlık gerilim"},
            "rp_emotion_depth": {"visceral": "bedensel duyumu hissettir", "high": "duyguyu belirginleştir",
                                 "balanced": "ölçülü duygu", "concise": "duyguyu kısa ve öz ver"},
            "rp_pacing": {"proactive": "NPC somut bir hamle başlatsın", "slow_burn": "küçük bir adım at",
                          "dynamic_fast": "kararı ve sonucunu hemen göster"},
            "rp_dialogue_style": {"sharp_authentic": "özgün ve gerçekçi replikler", "subtext_heavy": "alt metinli replikler",
                                  "bold_direct": "lafı dolandırmadan konuş"},
        }
        return ". ".join(values[settings.get(k) or DEFAULT_LMS_SETTINGS[k]] for k, values in axes.items()) + "."

    # Consume each complete quote once, including an optional local attribution.
    # A name earlier in the paragraph cannot cover the next line of dialogue.
    _TURN_PART = re.compile(
        r'(?:(?P<name>(?<!\w)\*{0,2}[A-ZÇĞİÖŞÜ][\w.-]*(?:[ \t]+[A-ZÇĞİÖŞÜ][\w.-]*){0,3}\*{0,2}:\*{0,2})'
        r'[ \t]*(?:(?P<action>\*[^*"\n]+\*)[ \t]*)?)?(?P<quote>"[^"\n]+")'
        r'|(?P<narration>\*{1,3}[^*"\n]+\*{1,3})'
    )

    @classmethod
    def _layout_dialogue(cls, text, solo=""):
        """Split only fully marked lines. Never guess a speaker in an ensemble."""
        lines = []
        for line in text.splitlines():
            parts = list(cls._TURN_PART.finditer(line))
            if not any(m["quote"] for m in parts) or cls._TURN_PART.sub("", line).strip():
                lines.append(line)
                continue
            other = any(m["name"] and m["name"].replace("*", "") != solo + ":" for m in parts)
            for part in parts:
                if part["narration"]:
                    lines.append(part["narration"])
                    continue
                if part["action"]:
                    lines.append(part["action"])
                name = part["name"].replace("*", "") if part["name"] else (solo + ":" if solo and not other else "")
                lines.append((name + " " if name else "") + part["quote"])
        return "\n".join(lines)

    # High-confidence agreement errors and redundant instrument + verb pairs.
    # Ask the writer to rephrase. Never substitute words in a character's speech.
    _TR_USAGE_ERROR = re.compile(
        r"\b(?:ben ne hakkım|sen ne hakkın|biz ne hakkımız|siz ne hakkınız) (?:var|vardı|olabilir)\b"
        r"|\b(?:ben|sen|biz|siz) kimin \w+ (?:m[ıiuü] )?ihtiyac(?:ım|ın|ımız|ınız) var\b"
        r"|\b(?:tırnağıyla|tırnaklarıyla)(?: [\w'’]+){0,4} tırnak at\w*\b"
        r"|\b(?:yumruğuyla|yumruklarıyla)(?: [\w'’]+){0,4} yumruk at\w*\b"
    )
    # Token-corruption glitches caused by aggressive repetition penalties / q4_0 KV drift / broken pruned MoEs
    # (e.g. "delelelelelele", "gururu**urum", "Anya'nıninle", "Annemleinleinlein", CJK/Hangul/Thai/Cyrillic/Arabic/Greek leaks).
    _LAUGH_SFX_RE = re.compile(
        r"\b(?:[aeup]?h[aeıi]|puhaha|tıktık|tiktik)(?:h[aeıi]|tık|tik)+\b",
        re.I,
    )
    _TR_GARBLE_RE = re.compile(
        r"([a-zçğıöşü]{2,4})\1{2,}|[a-zçğıöşü]\*{2}[a-zçğıöşü]|[a-zçğıöşü]['’](?:nın|nin|nun|nün)(?:inle|lele|inla|in\b|ın\b|nun\b|nün\b)",
        re.I,
    )
    _NON_LATIN_LEAK_RE = re.compile(
        r"[\u0370-\u03ff\u0400-\u04ff\u0590-\u05ff\u0600-\u06ff\u0900-\u097f"
        r"\u0e00-\u0e7f\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]"
    )
    # Meta-commentary/thought-stream framing leaks (e.g. Qwen3.5 "Aşağıdaki düşünce akışı...").
    _META_LEAK_HEADER_RE = re.compile(
        r"^\*{0,2}(?:"
        r"aşağıdaki düşünce akışı|"
        r"karakterin iç dünyasını yansıtır|"
        r"düşünce akışı|"
        r"düşünce süreci|"
        r"iç düşünce akışı|"
        r"internal monologue|"
        r"thought process|"
        r"inner thoughts?"
        r")[^\"\n]{0,120}:\*{0,2}$",
        re.I,
    )
    _META_LEAK_RE = re.compile(
        r"(?:aşağıdaki düşünce (?:akışı|süreci)|karakterin iç dünyasını yansıtır|"
        r"(?:^|\n)\s*\*{0,2}(?:düşünce akışı|düşünce süreci|iç düşünce(?: akışı)?|iç monolog|"
        r"internal monologue|thought process|thinking process|inner thoughts?|ooc|yönetmen notu)\s*:)",
        re.I,
    )

    def _director_check(self, body, settings, fmt_strict, silent, is_tr, is_simulator, *, strict_tr=None):
        """Only enforce observable violations. Never infer emotional quality from keywords."""
        prose = self._trim_incomplete_ending(self._visible_prose(body))
        if fmt_strict and settings.get("rp_normalize_formatting", True):
            prose = self._normalize_spicychat_formatting(prose, is_simulator=is_simulator)
        prose = prose.translate(str.maketrans('“”„«»', '"""""'))
        stats = self._measure_dialogue_ratio(prose)
        faults = []
        level = settings.get("rp_strictness", "ironclad")
        if level == "balanced":
            return faults, stats
        if self._META_LEAK_RE.search(self._visible_prose(body)):
            faults.append("meta sızıntı")
        if strict_tr is None:
            strict_tr = settings.get("rp_turkish_strict", True)
        if is_tr and strict_tr:
            # One foreign word may be a name. Reuse the existing audit for stronger signals.
            issues = ReplyQualityAuditor.audit(prose, is_tr=True, is_nsfw=False)["issues"]
            english = any(i.startswith("english_leak:") and "," in i for i in issues)
            stock_phrases = settings.get("rp_anti_cliche", True) and any(
                i.startswith("cliche:") and i != "cliche:1" for i in issues)
            prose_no_laugh = self._LAUGH_SFX_RE.sub("", prose)
            if english or stock_phrases or self._TR_USAGE_ERROR.search(self._tr_lower(prose)) or self._TR_GARBLE_RE.search(prose_no_laugh) or self._NON_LATIN_LEAK_RE.search(prose):
                faults.append("Türkçe anlatım")
        if silent and stats["spoken_words"]:
            faults.append("sessizlik")
        if fmt_strict:
            stripped = re.sub(
                r'(?<!\w)\*{0,2}[A-ZÇĞİÖŞÜ][\w.-]*(?:[ \t]+[A-ZÇĞİÖŞÜ][\w.-]*){0,3}\*{0,2}:\*{0,2}[ \t]*(?=["*])',
                "",
                prose,
            )
            narrative = self._SPEECH.sub(" ", stripped)
            if settings.get("rp_pov") == "3rd_person":
                first = r"\b(?:ben|benim|bana|beni|benimle)\b" if is_tr else r"\b(?:I|my|myself)\b"
                if is_tr:
                    first += r"|\b(?:baktım|söyledim|dedim|gördüm|açtım|kapattım|gittim|gülümsedim|döndüm|kalktım|oturdum|yürüdüm|geldim|verdim|uzandım)\b"
                if re.search(first, narrative, re.I):
                    faults.append("üçüncü kişi")
            if stats["total_words"] >= self._RATIO_MIN_WORDS or "*" in stripped or '"' in stripped:
                # Strip valid dialogue ("..." allowing inner *emphasis*), ***scene transitions***, **bold**, and *narration*.
                residue = re.sub(r'"[^"\n]+"|\*{3}[^*\n]+\*{3}|\*{2}[^*\n]+\*{2}|\*[^*"\n]+\*', " ", stripped)
                if re.search(r'[\w*"]', residue):
                    faults.append("biçim")
            if not silent and is_simulator and stats["spoken_words"] > 0:
                if any(m["quote"] and (not m["name"] or
                                       self._tr_lower(m["name"].strip("*:")) in {"isim", "name", "aile", "family"})
                       for m in self._TURN_PART.finditer(prose)):
                    faults.append("konuşmacı adı")
            if not silent and self._check_dialogue_ratio_violation(settings["rp_dialogue_ratio"], stats, level)[0]:
                faults.append("konuşma oranı")
        return faults, stats

    @staticmethod
    def _build_length_directive(
        target_tokens: int,
        is_tr: bool = True,
        has_rb_tag: bool = False,
        dialogue_ratio: str = None,
    ) -> str:
        tok = max(64, int(target_tokens or 650))
        if is_tr:
            extra = " Gizli Rulebook JSON bloğu bu sınırın dışındadır." if has_rb_tag else ""
            return (
                f"Üst sınır: {tok} token. Sahne anı tamamlandığında eksiksiz bir cümleyle bitir; "
                "kelime doldurmak için boş uzatma yapma." + extra
            )
        extra = " Hidden Rulebook JSON is outside this budget." if has_rb_tag else ""
        return (f"Story ceiling: {tok} tokens. End on a complete sentence as soon as the beat lands. "
                "Never add filler to hit a word count." + extra)

    @classmethod
    def _ratio_instruction(cls, ratio, is_tr=False):
        if ratio == "silent":
            return "Bu tur yalnızca eylem anlat, replik yazma." if is_tr else "Action only. No spoken lines this turn."
        if ratio == "adaptive":
            return ("Konuşma payı sohbette %70, aksiyonda %50." if is_tr else
                    "Dialogue target: 70% in conversation, 50% in action.")
        pct = round(100 * cls._DIALOGUE_RATIO_TARGETS.get(ratio, .65))
        if is_tr:
            return (f"Kelimelerin %{pct} kadarı konuşma, %{100-pct} kadarı anlatım olsun."
                    + (" Kısa replik ve aksiyonu sırala." if ratio == "cinematic_script" else ""))
        return (f"Word target: {pct}% dialogue, {100-pct}% narration."
                + (" Use short alternating cinematic beats." if ratio == "cinematic_script" else ""))

    @staticmethod
    def _adult_register(is_tr):
        if is_tr:
            return ("+18 DİL: Rızası olan yetişkinler arasındaki sahnelerde eylemleri ve beden bölümlerini "
                    "açık, doğrudan Türkçe sözcüklerle anlat. Kelimeleri sansürleme, örtmeceye veya imaya kaçma. "
                    "Karakterin ağzına ve duruma uyuyorsa argo ve küfür serbest. Sıradan sahneleri cinselleştirme.")
        return ("Consenting adults only: use direct explicit vocabulary without euphemisms. "
                "Profanity is allowed in character. Do not sexualize ordinary scenes.")

    def _resolve_rule_flags(self, settings: dict, active_prov: str, model_id: str) -> tuple:
        """Inspect settings['rp_rules'] once as the Single Source of Truth.
        Returns (builtin_enabled: dict[str, bool], custom_rules: list[dict]).
        - Untouched built-in rules control their crisp System Protocol / Depth-0 laws without double-dumping 6KB of duplicates.
        - Disabled built-in rules cleanly turn OFF their corresponding law.
        - User-added or user-edited rules are returned in `custom_rules` for dedicated top-priority injection."""
        default_by_id = {d["id"]: d["text"].strip() for d in DEFAULT_RP_RULES}
        builtin_enabled = {rid: False for rid in default_by_id}
        rules = settings.get("rp_rules") if isinstance(settings.get("rp_rules"), list) else DEFAULT_RP_RULES
        custom_rules = []
        for r in rules:
            if not isinstance(r, dict):
                continue
            rid = str(r.get("id") or "").strip()
            raw_txt = str(r.get("text") or "").strip()
            in_scope = self._match_rule_scope(r.get("scope") or "all", active_prov, model_id)
            en = bool(r.get("enabled", True)) and in_scope
            if rid in ("rule-uncensored-nsfw", "rule-realistic-intimacy") and settings.get("rp_content_mode") != "uncensored_nsfw":
                en = False
            if rid == "rule-format-marks" and settings.get("rp_formatting_mode") == "free":
                en = False
            if rid == "rule-pure-turkish" and not settings.get("rp_turkish_strict", True):
                en = False
            if rid in default_by_id:
                builtin_enabled[rid] = en
                if en and raw_txt and raw_txt != default_by_id[rid]:
                    custom_rules.append(r)
            elif en and raw_txt:
                custom_rules.append(r)
        return builtin_enabled, custom_rules

    def _build_rp_system_block(
        self,
        settings: dict,
        active_prov: str,
        model_id: str,
        char_name: str,
        user_name: str,
        is_simulator: bool,
        is_tr: bool,
        story_mode: bool = False,
        target_tokens: int = None,
        has_rb_tag: bool = False,
        is_continuation: bool = False,
        has_image: bool = False,
        silent: bool = False,
    ) -> list:
        """Build a lean, razor-sharp, deduplicated, single-source-of-truth RP directive, dialogue/storytelling craft protocol & few-shot anchor."""
        parts = []
        r_flags, custom_rules = self._resolve_rule_flags(settings, active_prov, model_id)

        pov = settings.get("rp_pov") or "3rd_person"
        content_mode = settings.get("rp_content_mode") or "uncensored_nsfw"
        emotion_depth = settings.get("rp_emotion_depth") or "visceral"
        fmt_mode = settings.get("rp_formatting_mode") or "spicychat_strict"
        if not r_flags.get("rule-format-marks", True):
            fmt_mode = "free"
        strictness = settings.get("rp_strictness") or "ironclad"
        narrative_style = settings.get("rp_narrative_style") or "cinematic_raw"
        pacing = settings.get("rp_pacing") or "proactive"
        dialogue_style = settings.get("rp_dialogue_style") or "sharp_authentic"
        dialogue_ratio = "silent" if silent else settings.get("rp_dialogue_ratio") or "dialogue_heavy"
        anti_cliche = bool(settings.get("rp_anti_cliche", True))
        show_dont_tell = bool(settings.get("rp_show_dont_tell", True))
        char_agency = bool(settings.get("rp_enforce_character_agency", True))
        no_rushing = bool(settings.get("rp_no_rushing", True))
        strict_tr = bool(settings.get("rp_turkish_strict", True)) and is_tr and r_flags.get("rule-pure-turkish", True)

        use_nsfw_law = (content_mode == "uncensored_nsfw") and r_flags.get("rule-uncensored-nsfw", True)
        use_realism_law = r_flags.get("rule-grounded-realism", True)
        use_re_v1 = r_flags.get("rule-realism-engine-v1", True)
        use_intimacy_law = use_nsfw_law and r_flags.get("rule-realistic-intimacy", True)
        use_recall_law = r_flags.get("rule-character-memory-recall", True)
        use_no_imp_law = r_flags.get("rule-no-user-impersonation", True)
        use_director_law = r_flags.get("rule-director-mode", True)
        use_reactive_law = r_flags.get("rule-reactive-world-anti-loop", True)
        use_img_law = has_image and r_flags.get("rule-chat-image-vision", True)

        if use_realism_law or use_re_v1:
            parts.append(
                "### SOCIAL REALISM\n"
                "Before speaking, identify the speaker, listener, witnesses and each person's immediate goal. "
                "For NPC-to-NPC and NPC-to-player dialogue, adapt address (sen/siz), pace, vocabulary and distance "
                "to their ages, roles, familiarity, visible appearance, conduct and actual words. Avoid stereotypes. "
                "Let NPCs disagree, interrupt, misunderstand or pursue plans without waiting for the player. "
                "Vary occupations, backgrounds, humor, habits and priorities across new arrivals. Introduce them only when plausible. "
                "Account for commutes, queues, work shifts, sleep, money and weather when relevant. Carry costs and delays forward. "
                "Build relationships through small reciprocal choices, awkward pauses, repair and follow-through. "
                "A refusal changes what happens next. Attraction never implies permission or overrides fear, fatigue or trust."
            )
        if use_recall_law:
            parts.append(
                "### RESOLVE FACTS BEFORE WRITING\n"
                f"Only the active persona defines {user_name}. Match each NPC to their own card and enabled lore by full name "
                "or an unambiguous alias. Apply the latest explicit director correction to that fact only. "
                "Live Rulebook and world values supersede old summaries. Preserve other established traits and pinned facts. "
                "Keep unknown facts open. A private note or a name mention does not make someone a witness."
            )

        # Always issue system instructions in crisp, authoritative ENGLISH (highest LLM instruction-following accuracy & ~40% lower token overhead!),
        # while locking output language strictly to 100% natural living Turkish when `is_tr=True` (with Turkish vocabulary & Turkish few-shot templates!).
        mandate_hdr = (
            "### [IRONCLAD] Check every enabled rule silently. Resolve any style conflict in favour of the actual scene and chosen content mode."
            if strictness == "ironclad"
            else ("### [STRICT] Follow the selected format and voice. Keep pacing natural."
                  if strictness == "strict" else "### [BALANCED] Treat style and pacing as flexible guidance. Preserve facts and character boundaries.")
        )
        is_dial_focus = dialogue_ratio in ("dialogue_pure", "dialogue_max", "dialogue_heavy", "dialogue_slight", "cinematic_script")

        if is_continuation:
            role_law = (
                f"ROLE & CONTINUATION LOCK ({char_name}): Continue strictly with the EXACT characters and location already in scene (USER={user_name}). "
                "NEVER invent unprompted visitors, phone calls, door knocks, or random outside events."
            )
        elif is_simulator:
            role_law = (
                f"ROLE (MULTI-CHARACTER WORLD — {char_name}): You are the living world narrator & all NPCs; USER={user_name}. "
                "Portray card/Lorebook characters faithfully and add organic NPCs (`Name: \"...\"`) when appropriate; never reset the scene."
            )
        else:
            role_law = (
                f"ROLE (SINGLE CHARACTER — {char_name}): Portray ONLY {char_name} and the environment; USER={user_name}. "
                f"Do not invent speaking side characters unless {user_name} brings them in."
            )

        if use_nsfw_law:
            content_law = self._adult_register(is_tr)
        elif content_mode == "mature_drama":
            content_law = "MATURE DRAMA: Mature themes and strong language are allowed. Keep intimacy non-graphic."
        elif content_mode == "sfw":
            content_law = "CONTENT (SFW): Keep content within standard SFW boundaries with sharp, vivid craft."
        else:
            content_law = "CONTENT: Natural, grounded, consistent fiction."

        if pov == "3rd_person":
            pov_law = (
                "POV (STRICT 3RD PERSON): Write ALL *narration* strictly in 3rd person ('baktı', 'dedi'); NEVER use 1st-person 'ben/benim' in narration."
                if is_tr
                else "POV (STRICT 3RD PERSON): Write ALL *narration* strictly in 3rd person; NEVER switch to 1st-person 'I/my' in narration."
            )
        elif pov == "1st_person":
            pov_law = f"POV (STRICT 1ST PERSON): Narrate ONLY as {char_name} ('I/ben'); never drift into 3rd person."
        else:
            pov_law = "POV (SCREENPLAY): Crisp visual stage directions and direct, punchy dialogue."

        ratio_law = self._ratio_instruction(dialogue_ratio, is_tr)

        if is_tr:
            dial_map = {
                "sharp_authentic": (
                    "DIALOGUE CRAFT (LIVING NATURAL TURKISH VOICE): Give EACH character a distinct everyday Turkish voice matching their age, education, culture, mood & flaws (slang/profanity only when fitting) — NEVER make NPCs sound identical! "
                    "BANNED: self-announcing traits ('ben gururluyum/utangacım'), parroting user lines, translationese ('sana bir şey sormama izin ver'), corporate/therapy lectures ('masaya yatırmak'), & forced closer questions ('Şimdi ne yapacaksın?', 'Ne yapmamı istiyorsun?'). "
                    "React directly with natural pauses, half-sentences, hesitation, or evasion."
                ),
                "subtext_heavy": (
                    "DIALOGUE CRAFT (SUBTEXT & DISTINCT VOICE): Distinct voice per character; layer unspoken intent & tension under natural Turkish speech — NO self-labeled traits, therapy monologues, or forced closer questions."
                ),
                "bold_direct": (
                    "DIALOGUE CRAFT (BOLD, DIRECT & DISTINCT VOICE): Distinct character-true Turkish speech (age/education/culture); zero hedging, fake politeness, self-labeled traits, translationese, or parroting user lines."
                ),
            }
            story_core = (
                "STORYTELLING CRAFT (CAMERA EYE, INFO ISOLATION & CONFLICT CONTINUITY): Every *narration* sentence shows concrete motion, object contact, sensory cue, or micro-reaction — "
                "BANNED abstract slop ('odadaki gerilim arttı', 'ağır sessizlik çöktü', 'tarif edilemez bakış', 'sözleri havada asılı kaldı', 'yüzüne gülümseme yayıldı', 'gözleri karanlıklaştı') & raw stat-dumping ('1.86 boyundan aşağı baktı', '42 yaşında olduğu için')! "
                "Do NOT melodramatize every scene (ordinary moments & silences belong; inner thoughts ONLY if POV permits). "
                "INFO ISOLATION: Characters ONLY know what they personally saw/heard/learned (narrator knowledge ≠ character knowledge; suspicion ≠ proven fact; ZERO mind-reading of internal thoughts; secrets stay secret without a valid way to learn them). "
                "CONFLICT CONTINUITY: Tension, trauma, anger, or secrets NEVER flip 180° in one turn into 'oturup medenice çözelim'; track hands/clothes/props consistently."
            )
        else:
            dial_map = {
                "sharp_authentic": (
                    "DIALOGUE CRAFT (LIVING NATURAL VOICE): Give EACH character a distinct voice matching age, education, culture & personality (slang only when fitting) — never identical NPCs, "
                    "self-announced traits ('I'm too proud'), parroting user lines, therapy monologues, or forced closer questions ('What do you want me to do?')."
                ),
                "subtext_heavy": "DIALOGUE CRAFT (SUBTEXT & DISTINCT VOICE): Distinct character voice; layer unspoken intent & tension beneath natural speech; no explicit trait labels or forced closer questions.",
                "bold_direct": "DIALOGUE CRAFT (BOLD & DISTINCT VOICE): Zero hedging, robotic politeness, or parroting user lines; deliver direct, distinct, character-true speech.",
            }
            story_core = (
                "STORYTELLING CRAFT (CAMERA EYE, INFO ISOLATION & CONFLICT CONTINUITY): Every *narration* sentence shows concrete action, object contact, sensory cue, or micro-expression — "
                "ZERO abstract filler ('tension thickened', 'silence fell', 'a smile spread across'), ZERO stat-dumping ('from his 6ft height'), & NO forced melodrama (ordinary moments/silences belong; inner thoughts ONLY if POV permits). "
                "INFO ISOLATION: Characters ONLY know what they saw/heard/learned (narrator ≠ character knowledge; suspicion ≠ fact; ZERO mind-reading). "
                "CONFLICT CONTINUITY: Never resolve trauma/conflict in 1 turn via a fake 180° flip; track hands/clothes/props consistently."
            )
        dial_law = dial_map.get(dialogue_style, dial_map["sharp_authentic"])
        if not r_flags["rule-3rd-emotion"]:
            story_core = ""

        style_map = {
            "cinematic_raw": (
                f"{story_core} STYLE (RAW & SHARP): Short, concrete camera beats; zero ornate filler or prose walls."
                if is_dial_focus
                else f"{story_core} STYLE (CINEMATIC & RAW): Sharp sensory framing (light, sound, touch, scent); zero purple prose."
            ),
            "literary_deep": (
                f"{story_core} STYLE (LITERARY & PSYCHOLOGICAL): Refined prose & deep inner tension conveyed via sharp speech and single concrete gestures."
                if is_dial_focus
                else f"{story_core} STYLE (LITERARY & PSYCHOLOGICAL): Rich novelistic depth, sharp psychological observation; zero hollow fluff."
            ),
            "dark_intense": (
                f"{story_core} STYLE (DARK & INTENSE): High tension, raw desire, uncompromising realism; zero soap-opera tone."
            ),
            "natural_vivid": f"{story_core} STYLE (NATURAL & VIVID): Grounded everyday human movement and effortless flow.",
        }
        style_law = style_map.get(narrative_style, style_map["cinematic_raw"])

        emo_map = {
            "visceral": "Visceral: convey an immediate physical sensation and its effect on the decision.",
            "high": "High: give the emotion weight through voice and behaviour.",
            "balanced": "Balanced: keep feelings proportional to what just happened.",
            "concise": "Concise: keep only the response needed to advance the scene.",
        }
        emo_law = emo_map[emotion_depth]
        if show_dont_tell:
            emo_law += " Show feelings through actions and tone instead of naming them."

        pacing_map = {
            "proactive": "Proactive: an NPC initiates one concrete change.",
            "slow_burn": "Slow burn: take one small but observable step. Do not stall.",
            "dynamic_fast": "Fast: move directly to the decision and its immediate consequence.",
        }
        pacing_law = pacing_map[pacing]
        if no_rushing:
            pacing_law += " No unrequested time jumps or skipped key steps."

        laws = [
            f"1. {role_law}",
            f"2. {content_law}",
            f"3. {pov_law}",
            f"4. {ratio_law}",
            f"5. {dial_law}",
            f"6. {style_law}",
            f"7. {emo_law}",
            f"8. {pacing_law}",
        ]
        idx_n = 9
        if use_no_imp_law:
            laws.append(
                f"{idx_n}. USER ({user_name}) BOUNDARY (ABSOLUTE): NEVER speak, act, think, feel, or decide for {user_name}; "
                f"NEVER assume unstated {user_name} actions happened or remove {user_name}'s right to respond."
            )
            idx_n += 1
        if anti_cliche:
            cliche_ex = (
                "('sırtından ürperti geçti', 'kalbi yerinden çıkacak gibi', 'içinde fırtına koptu', 'içindeki canavar', 'gözleri parladı', 'gözlerini kısarak', 'derin bir nefes alıp', 'zaman durmuş gibiydi', 'aramızdaki elektrik', 'göl/sel gibi sıvı', 'odayı sarsan darbe', 'Ahhh daha sert durma!')"
                if is_tr
                else "('shiver down spine', 'heart pounded out of chest', 'time stood still', 'electricity between us', 'beast took over', 'narrowed eyes', 'took a deep breath', 'flood of fluids')"
            )
            laws.append(
                f"{idx_n}. ZERO REPETITION & ANTI-CLICHÉ (STRICT): NEVER repeat or paraphrase gestures, facial ticks, threats, argument beats, or sentence openings used in the last 4 turns! "
                f"BANNED AI/porn clichés {cliche_ex} and ending every reply with a forced question. Every single reply MUST introduce fresh wording, fresh body language, and genuine forward plot movement."
            )
            idx_n += 1
        if use_reactive_law:
            laws.append(
                f"{idx_n}. STORY FLOW CONTINUITY, IMMEDIATE EVENT REACTIVITY & CRISIS REALISM (CRITICAL — ZERO IGNORING): "
                f"Follow the exact scene thread seamlessly from the previous turn's last sentence (exact positions, held objects, open questions, ongoing tensions). "
                f"EVERY concrete action, question, threat, or event by {user_name} MUST immediately change the scene and draw a direct, proportionate NPC reaction RIGHT NOW — NEVER gloss over it or recycle the old loop! "
                f"High-stakes/emergency triggers (police/155/112/911/ambulance/security calls, weapons, screaming for help, locking doors, fleeing, recording evidence, catching red-handed) IMMEDIATELY shatter the prior mood: "
                f"guilty/cornered NPCs freeze, panic, lunge for the phone, swear, bargain, flee, or confront the crisis (personality loyalty NEVER means ignoring danger or acting robotic!)."
            )
            idx_n += 1
        if use_realism_law or use_re_v1:
            laws.append(
                f"{idx_n}. LOGICAL, PHYSICAL & SCENE COHERENCE (ZERO HALLUCINATION — CRITICAL!): "
                f"Every spoken line MUST make 100% real-world logical sense in context — NEVER invent unmentioned hobbies, skills, past events, or relationships about {user_name} or NPCs, NEVER write self-contradicting excuses ('şaşırma diye söylemedim' / 'birbirlerini tanıma aşamasını geçtiler' for strangers), and NEVER lazily brush off striking user actions ('dikkatini çekti ancak görmezden geldi')! "
                f"Every physical action must be anatomically and spatially coherent (NO impossible/clunky phrasing like 'omzunun üzerinden koltuğa yaslandı'). Spell EVERY character's exact name accurately."
            )
            idx_n += 1
        if use_realism_law and use_re_v1:
            laws.append(
                f"{idx_n}. REALISM ENGINE V1.0 — REAL LIFE, INDEPENDENT WILL & UNBIASED CAUSE-CONSEQUENCE: "
                f"Everyday life (jobs, school, sleep, hunger, fatigue, illness/injury, traffic, limited money/inventory math, closed doors/locks, privacy, neighbors, linear clock/date/weather) is 100% real — NO teleportation, bilocation, conjuring unowned items/money, or altering user assets unasked. "
                f"NPCs have autonomous will, flaws (can lie, err, envy, argue, refuse, delay, set boundaries, or end a bond), distinct voices & off-screen lives — they are NOT {user_name}'s yes-puppets. "
                f"{user_name} is NOT immune to world rules and does NOT always succeed/win; mistakes trigger real social, legal, economic, physical & emotional fallout (unless `/cmd`)."
            )
            idx_n += 1
            laws.append(
                f"{idx_n}. REALISM ENGINE V1.0 — RELATIONSHIP AXES & CONSENT: "
                "Emotions grow from events (no instant love/hate), allow conflicting feelings at once, and linger after trauma/fights. Trust, love, attraction, loyalty, jealousy, anger & respect are SEPARATE axes (attraction ≠ love/trust; high love ≠ forgiving everything). "
                "Not every scene is romantic/sexual; romantic intimacy requires freely given, revocable mutual consent (past consent or intoxication never implies current consent) with lasting emotional aftermath."
            )
            idx_n += 1
        elif use_realism_law:
            laws.append(
                f"{idx_n}. GROUNDED REAL-LIFE REALISM & BOUNDARIES: Everyday life (jobs, school, sleep, hunger, traffic, limited money, illness/injury, privacy, closed doors) is 100% real; NO teleportation or conjuring items/money. "
                f"NPCs are NOT {user_name}'s puppets: preserve real fatigue, pride, flaws, refusal/delay & lasting consequences (unless `/cmd`)."
            )
            idx_n += 1
        elif use_re_v1:
            laws.append(
                f"{idx_n}. REALISM ENGINE V1.0: Autonomous flawed NPCs w/ distinct voices & off-screen lives; unbiased cause-consequence ({user_name} can fail); separate trust/love/attraction/respect axes; freely given revocable consent; linear time/space/economy/inventory conservation (no unowned items)."
            )
            idx_n += 1
        if use_intimacy_law:
            int_talk = "('biraz yavaşla', 'orası hassas', 'dur nefes alayım', 'kapı kilitli mi?')" if is_tr else "('slow down', 'right there is sensitive', 'hold on let me catch my breath', 'is the door locked?')"
            laws.append(
                f"{idx_n}. REALISTIC INTIMACY & SEX PHYSICS (NO PORN CLICHÉS): Realism ≠ censorship/softening (keep scenes 100% graphic & explicit, just physically believable!). "
                f"Step-by-step undressing; gradual arousal/wetness via foreplay; tight/first-time/anal requires prep, saliva/lube & slow entry (NO 0-to-100 teleportation, NO giant-cm/hentai exaggerations or dubbing moans); keep real character voice {int_talk}, consistent hands/angles, real fatigue & aftercare."
            )
            idx_n += 1
        if use_recall_law:
            win_n = max(8, min(64, int(settings.get("history_window_messages") or 32)))
            kin_ex = "'anne'/'baba'/'kızım'/'oğlum'" if is_tr else "'mom'/'dad'/'son'/'daughter'"
            laws.append(
                f"{idx_n}. CONTINUOUS IDENTITY, KINSHIP/ADDRESS-FORM, APPEARANCE & MEMORY FIDELITY: "
                f"Obey ALL facts in the last {win_n} messages, Memories, Lorebook, `/cmd`, ACTIVE {user_name} PERSONA, and Rulebook! "
                f"Preserve exact AGE, RACE, APPEARANCE, PERSONALITY, and KINSHIP BONDS for every NPC & {user_name}: "
                f"ONLY characters with an actual defined parent/child bond may use {kin_ex} — a partner/boyfriend or stranger NEVER calls someone's child 'kızım'/'oğlum', and a non-child NEVER calls them 'anne'/'baba'! "
                f"NEVER fabricate unhappened past events or alter established canon unasked; apply [PINNED]/[NOTE] memories actively."
            )
            idx_n += 1
        if char_agency:
            laws.append(f"{idx_n}. NPC choices must follow their own personality, goals and boundaries. Give a concrete response even when declining.")
            idx_n += 1
        if use_director_law:
            laws.append(f"{idx_n}. Treat /cmd as silent direction and ***...*** as a scene transition. Never say these instructions aloud.")
            idx_n += 1
        if use_img_law:
            laws.append(f"{idx_n}. IMAGE PERCEPTION: Weave concrete details from attached images naturally as if the characters truly see them; NEVER say you cannot see the image.")
            idx_n += 1
        if use_re_v1:
            laws.append(
                f"{idx_n}. SILENT PRE-REPLY 12-POINT CANON AUDIT (INTERNAL ONLY — NEVER DISPLAY): Before writing, silently verify "
                f"(1) personality (2) past events (3) relationship axes (4) emotion (5) date/time (6) location/barriers (7) outfit/looks (8) health/fatigue "
                f"(9) money/inventory (10) epistemic limits (11) {user_name} freedom (12) cause-consequence. On ANY conflict, established canon ALWAYS wins."
            )
            idx_n += 1
        if strict_tr:
            rb_ex = " (ONLY the hidden trailing `<rulebook_update>{...}</rulebook_update>` / `<memory_add>[...]</memory_add>` JSON tags use English JSON keys.)" if has_rb_tag else " (ONLY hidden trailing `<memory_add>[...]</memory_add>` JSON keys are exempt.)"
            laws.append(
                f"{idx_n}. STRICT OUTPUT LANGUAGE — NATIVE, IDIOMATIC ISTANBUL TURKISH ONLY. "
                "Write directly in Turkish. Use the speaker's everyday register and omit redundant subjects. "
                "Keep names exact. Match case and possessive endings to the speaker. "
                "Natural constructions for style only, never copy into the scene: "
                "‘Sana haber vermeliydim.’ ‘Bunu söylemeye ne hakkın var?’ "
                f"No English, literal translations, OOC commentary or `<think>` tags.{rb_ex}"
            )
            idx_n += 1
        if target_tokens:
            laws.append(f"{idx_n}. {self._build_length_directive(target_tokens, is_tr=is_tr, has_rb_tag=has_rb_tag, dialogue_ratio=dialogue_ratio)}")

        parts.append(mandate_hdr + "\n" + "\n".join(laws))

        if fmt_mode == "spicychat_strict":
            spk_ex = ("İsim" if is_tr else "Name") if is_simulator else char_name
            if is_tr:
                spk_s = (
                    f" EVERY spoken line MUST start with the speaking character's name: `İsim: \"...\"` "
                    f"(e.g. `{spk_ex}: \"Buraya gel.\"`). NEVER write bare `\"...\"` without the speaker's name; NEVER put a name prefix on *narration*."
                )
            else:
                spk_s = (
                    f" EVERY spoken line MUST start with the speaking character's name: `Name: \"...\"` "
                    f"(e.g. `{spk_ex}: \"Come here.\"`). NEVER write bare `\"...\"` without a speaker name; NEVER put a name prefix on *narration*."
                )
            parts.append(
                "### FORMATTING (* AND \" — ZERO VIOLATIONS)\n"
                f"- ALL narration/actions inside *single asterisks*; ALL speech inside straight \"double quotes\".{spk_s}\n"
                "- NEVER mix speech inside asterisks, narration inside quotes, or leave un-asterisked narration."
                + (" NEVER write two *narration* paragraphs in a row!" if is_dial_focus else "")
            )

        # Single Source of Truth: emit ONLY user-created or user-customized rules here (zero redundant 6KB built-in duplication!)
        active_custom_lines = []
        for r in custom_rules:
            rid = str(r.get("id") or "").strip()
            r_txt = self._replace_vars(str(r.get("text") or "").strip(), char_name, user_name)
            if rid == "rule-pure-turkish" and has_rb_tag and "<rulebook_update>" not in r_txt:
                r_txt = r_txt + " (Note: trailing hidden <rulebook_update> JSON tag is exempt.)"
            r_title = self._replace_vars(str(r.get("title") or "").strip(), char_name, user_name)
            if r_txt:
                active_custom_lines.append(f"- [CUSTOM RULE] {r_title}: {r_txt}" if r_title else f"- [CUSTOM RULE] {r_txt}")
        if active_custom_lines:
            parts.append("### USER'S CUSTOM MANDATORY RULES (FULL COMPLIANCE — OBEY 100%)\n" + "\n".join(active_custom_lines))

        # Never teach a conflicting ratio or introduce a sample actor into the scene.
        if not silent and settings.get("rp_enable_few_shot", True):
            raw_ex = str(settings.get("rp_few_shot_example") or "").strip()
            is_default_ex = (not raw_ex) or (raw_ex == DEFAULT_FEW_SHOT_EXAMPLE.strip())
            if not is_default_ex:
                ex = self._replace_vars(raw_ex, char_name, user_name)
                if ex:
                    parts.append(
                        "### STYLE SAMPLE ONLY (selected POV, format, content mode and live events take priority; never copy text)\n"
                        + ex
                    )
            elif fmt_mode != "free" and dialogue_ratio != "adaptive":
                n = round(100 * self._DIALOGUE_RATIO_TARGETS[dialogue_ratio])
                spk_ex = ("İsim" if is_tr else "Name") if is_simulator else char_name
                parts.append(
                    f'Örnek dağılım (uzunluk şartı yok): 100 kelimede {n} kelime "replik", {100-n} kelime *anlatım*. '
                    f'Her konuşma satırı mutlaka `{spk_ex}: "..."` (veya konuşan kişinin adı: `"..."`) biçiminde adla başlar.'
                    if is_tr else
                    f'Example split (not a length requirement): per 100 words, {n} in "speech", {100-n} in *narration*. '
                    f'Every spoken line starts with `{spk_ex}: "..."` (speaker name before quotes).'
                )

        return parts

    def _trim_incomplete_ending(self, text: str) -> str:
        """Prevent replies cut off by max_tokens from ending mid-sentence or with broken unclosed */\" tags."""
        if not text:
            return text
        s = str(text).strip()
        if len(s) < 60 or "```" in s:
            return s

        # Strip any unclosed trailing system tags if cut off mid-tag
        s = re.sub(r"\s*<(?:memory_add|rulebook_update)\b[^>]*>.*$", "", s, flags=re.S | re.I).strip()
        if not s:
            return str(text).strip()

        # Normalize curly quotes first so closure checks are exact
        s_norm = s.replace("“", "\"").replace("”", "\"").replace("„", "\"").replace("«", "\"").replace("»", "\"")

        def _close_unbalanced_line(ln: str) -> str:
            t = ln.strip()
            if not t:
                return ""
            # Drop empty/stub speaker or asterisk prefixes
            if re.match(r"^(?:[A-ZÇĞİÖŞÜa-zçğıöşü0-9 _.-]{1,32}:\s*)?[\*\"\s]*$", t):
                return ""
            # Close unclosed double quote first (e.g. Maria Irina: "Durma.)
            if t.count("\"") % 2 == 1:
                t = t.rstrip() + "\""
            # Close unclosed single asterisk (ignoring ** bold markers)
            single_stars = len(re.findall(r"(?<!\*)\*(?!\*)", t))
            if single_stars % 2 == 1 and t.startswith("*") and not t.startswith("**"):
                t = t.rstrip() + "*"
            return t

        def _ends_cleanly(ln: str) -> bool:
            t = ln.strip()
            if not t:
                return True
            return bool(re.search(r"(?:\.\.\.|…|[.!?])[\"'\*\)\]]*$", t))

        lines = s_norm.splitlines()
        while lines and not lines[-1].strip():
            lines.pop()
        if not lines:
            return s

        last_ln = lines[-1].strip()
        if _ends_cleanly(last_ln):
            # Already ends on a full sentence; still repair an unclosed trailing * or " if max_tokens cut right after the period!
            lines[-1] = _close_unbalanced_line(last_ln) or last_ln
            return "\n".join(lines).strip()

        # Find the last complete sentence terminator inside the cut-off final line
        # Match '.', '!', '?', '…', or '...' followed by optional closing quotes/asterisks and whitespace/EOL (skips decimals like 1.78)
        matches = list(re.finditer(r"(?:\.\.\.|…|(?<!\d)\.|[!?])(?:[\"'\*\)\]]+)?(?=\s|$)", last_ln))
        if matches:
            cut_pos = matches[-1].end()
            trimmed_last = _close_unbalanced_line(last_ln[:cut_pos])
            if trimmed_last and len(trimmed_last) >= 12:
                lines[-1] = trimmed_last
                return "\n".join(lines).strip()

        # No full sentence inside the broken final line: drop that unfinished stub if earlier complete paragraphs remain
        if len(lines) > 1:
            prev_lines = list(lines[:-1])
            while prev_lines and not prev_lines[-1].strip():
                prev_lines.pop()
            if prev_lines and len("\n".join(prev_lines).strip()) >= 40:
                prev_lines[-1] = _close_unbalanced_line(prev_lines[-1]) or prev_lines[-1]
                return "\n".join(prev_lines).strip()

        # Single-paragraph fallback with zero sentence terminators: close gracefully with ellipsis + tags
        fallback_ln = last_ln.rstrip(",;:-— ") + "..."
        lines[-1] = _close_unbalanced_line(fallback_ln) or fallback_ln
        return "\n".join(lines).strip()

    def _normalize_spicychat_formatting(self, text: str, is_simulator: bool = False) -> str:
        """Normalize quotes, speaker color prefixes, and narration asterisks per SpicyChat Chat Appearance docs."""
        if not text:
            return text
        out = str(text)
        # 1. Normalize typographic quotes to straight ASCII double quotes so SpicyChat Dialogue colorizer matches them
        out = out.replace("“", "\"").replace("”", "\"").replace("„", "\"").replace("«", "\"").replace("»", "\"")

        fixed_lines = []
        for line in out.splitlines():
            s = line.strip()
            if not s:
                fixed_lines.append("")
                continue

            # 1b. Strip leaked meta-thought framing headers (e.g. "*Aşağıdaki düşünce akışı karakterin iç dünyasını yansıtır:*")
            if self._META_LEAK_HEADER_RE.match(s):
                continue

            # 2. Unwrap entire spoken line accidentally wrapped in single asterisks: *"Merhaba."* -> "Merhaba."
            m_star_q = re.match(r"^\*\s*(\"[^\"]+\")\s*\*$", s)
            if m_star_q:
                fixed_lines.append(m_star_q.group(1))
                continue

            # 3. Normalize styled/spaced/dashed speaker prefixes so SpicyChat Speaker Colors (`Name: "..."`) trigger cleanly:
            #    **Daria:** "Merhaba" | *Daria:* "Merhaba" | **Daria**: "Merhaba" | Daria : "Merhaba" | Daria — "Merhaba" | Daria: *"Merhaba."* -> Daria: "Merhaba"
            m_spk = re.match(r"^\*{1,3}\s*([^:*\"\n]{1,36}?)\s*:\s*\*{1,3}\s*\*?(\".*?)\*?$", s)
            if not m_spk:
                m_spk = re.match(r"^\*{1,3}\s*([^:*\"\n]{1,36}?)\s*\*{1,3}\s*:\s*\*?(\".*?)\*?$", s)
            if not m_spk:
                m_spk = re.match(r"^([A-ZÇĞİÖŞÜ][\w.-]*(?:[ \t]+[A-ZÇĞİÖŞÜ][\w.-]*){0,3})[ \t]*:[ \t]*\*(\".+?)\*$", s)
            if not m_spk:
                m_spk = re.match(r"^([A-ZÇĞİÖŞÜ][\w.-]*(?:[ \t]+[A-ZÇĞİÖŞÜ][\w.-]*){0,3})[ \t]+:[ \t]*(\".*)$", s)
            if not m_spk:
                m_spk = re.match(r"^([A-ZÇĞİÖŞÜ][\w.-]*(?:[ \t]+[A-ZÇĞİÖŞÜ][\w.-]*){0,3})(?:[ \t]*[—–][ \t]*|[ \t]+-[ \t]+)(\".*)$", s)
            if m_spk:
                spk_name = m_spk.group(1).strip()
                rest = m_spk.group(2).strip()
                if rest.count("\"") % 2 == 1:
                    rest = rest + "\""
                fixed_lines.append(f"{spk_name}: {rest}")
                continue
            # 3a. Normalize inline styled or spaced speaker prefixes: `*Daria güldü.* **Daria:** "Gel."` -> `*Daria güldü.* Daria: "Gel."`
            s = re.sub(
                r'(?<!\w)\*{1,3}([A-ZÇĞİÖŞÜ][\w.-]*(?:[ \t]+[A-ZÇĞİÖŞÜ][\w.-]*){0,3})\*{0,3}[ \t]*:[ \t]*\*{0,3}[ \t]*(?=")',
                r"\1: ",
                s,
            )
            s = re.sub(
                r'(?<!\w)([A-ZÇĞİÖŞÜ][\w.-]*(?:[ \t]+[A-ZÇĞİÖŞÜ][\w.-]*){0,3})[ \t]+:[ \t]*(?=")',
                r"\1: ",
                s,
            )

            # 3b. Repair unclosed leading single asterisk on narration lines (e.g. "*Kızın sesi... bırakıyordu.")
            if s.startswith("*") and not s.startswith("**") and len(re.findall(r"(?<!\*)\*(?!\*)", s)) % 2 == 1 and "\"" not in s:
                s = s + "*"

            # 3c. Repair unclosed double quote on speaker/dialogue lines
            if s.count("\"") % 2 == 1 and ("\"" in s) and re.match(r"^(?:[A-ZÇĞİÖŞÜa-zçğıöşü0-9 _.-]{1,32}:\s*)?\"", s):
                s = s + "\""

            # 4. If a pure narrative paragraph has NO asterisks, NO quotes, and isn't markdown/speaker/code, wrap in *...*
            is_md = bool(re.match(r"^(?:#|>|- |\* |\d+\.\s|`|```|<)", s))
            has_spk_colon = bool(re.match(r"^[A-ZÇĞİÖŞÜa-zçğıöşü0-9 _.-]{1,32}:\s+", s))
            if not is_md and not has_spk_colon and "*" not in s and "\"" not in s and len(s) >= 14:
                fixed_lines.append(f"*{s}*")
                continue

            fixed_lines.append(s)

        # 5. For multi-block RP replies (4+ content lines), add clean blank-line breaks between
        #    *narration* blocks and dialogue/speaker lines (matches novel-style readability).
        content_lines = [ln for ln in fixed_lines if ln.strip()]
        if len(content_lines) >= 4:
            def _line_kind(ln: str) -> str:
                if not ln.strip():
                    return "blank"
                if re.match(r"^(?:<|```|#)", ln):
                    return "meta"
                if re.match(r'^(?:[A-ZÇĞİÖŞÜ][\w.-]*(?:[ \t]+[A-ZÇĞİÖŞÜ][\w.-]*){0,3}:\s*)?"', ln):
                    return "speech"
                if ln.startswith("*") and "\"" not in ln:
                    return "narr"
                return "other"

            spaced = []
            prev_kind = ""
            for ln in fixed_lines:
                kind = _line_kind(ln)
                if kind == "blank":
                    if spaced and spaced[-1] != "":
                        spaced.append("")
                    prev_kind = "blank"
                    continue
                if spaced and prev_kind in ("narr", "speech") and kind in ("narr", "speech"):
                    spaced.append("")
                spaced.append(ln)
                prev_kind = kind
            return "\n".join(spaced).strip()

        return "\n".join(fixed_lines).strip()

    @staticmethod
    def _extract_last_sentences(text: str, max_chars: int = 240) -> str:
        """Extract the exact final 1-2 complete sentences from a previous assistant reply for tight Continue anchoring."""
        s = re.sub(r"\s+", " ", str(text or "")).strip()
        if not s:
            return ""
        if len(s) <= max_chars:
            return s
        sents = [seg.strip() for seg in re.split(r"(?<=[.!?…\"\*])\s+", s) if seg.strip()]
        if not sents:
            return s[-max_chars:].strip()
        tail = sents[-1]
        if len(sents) >= 2 and len(sents[-2]) + 1 + len(tail) <= max_chars:
            tail = sents[-2] + " " + tail
        if len(tail) > max_chars:
            tail = "…" + tail[-(max_chars - 1):].lstrip()
        return tail

    @staticmethod
    def _strip_echoed_user_dialogue(user_message: str, reply_text: str) -> str:
        """Remove any quoted dialogue line in bot reply that verbatim-parrots a user spoken line (>=20 chars)."""
        if not user_message or not reply_text:
            return reply_text
        q_re = re.compile(r'["“«]([^"”»\n]{20,800})["”»]')
        norm = lambda s: re.sub(r"[^a-z0-9\u00C0-\u024F]+", " ", str(s or "").lower()).strip()
        u_quotes = [norm(m.group(1)) for m in q_re.finditer(str(user_message))]
        # Also collect unquoted plain speech lines from user_message (excluding *action* / ***beat*** blocks)
        u_plain = re.sub(r"\*{1,3}[^*\n]+\*{1,3}", " ", str(user_message))
        u_plain = re.sub(r'["“«][^"”»\n]+["”»]', " ", u_plain)
        for seg in re.split(r"\n+", u_plain):
            sn = norm(seg)
            if len(sn) >= 24:
                u_quotes.append(sn)
        u_quotes = [u for u in u_quotes if len(u) >= 18]
        if not u_quotes:
            return reply_text

        def _matches_user(txt_norm: str) -> bool:
            if len(txt_norm) < 18:
                return False
            return any(
                txt_norm == uq or (len(txt_norm) >= 24 and (txt_norm in uq or uq in txt_norm))
                for uq in u_quotes
            )

        lines = str(reply_text).splitlines()
        out_lines = []
        removed = False
        for ln in lines:
            s = ln.strip()
            m_line = re.match(r'^(?:[A-ZÇĞİÖŞÜa-zçğıöşü0-9 _.-]{1,32}:\s*)?["“«]([^"”»\n]{20,800})["”»]\s*$', s)
            if m_line and _matches_user(norm(m_line.group(1))):
                removed = True
                continue
            # Also catch inline echoed quote on same line as narration: `*...* "user verbatim quote"`
            def _sub_inline(m_in):
                nonlocal removed
                if _matches_user(norm(m_in.group(1))):
                    removed = True
                    return ""
                return m_in.group(0)
            new_ln = q_re.sub(_sub_inline, ln)
            if new_ln != ln:
                new_ln = re.sub(r"[ \t]{2,}", " ", new_ln).strip()
                if not new_ln:
                    continue
                out_lines.append(new_ln)
            else:
                out_lines.append(ln)
        if not removed:
            return reply_text
        rebuilt = re.sub(r"\n{3,}", "\n\n", "\n".join(out_lines)).strip()
        return rebuilt if len(rebuilt) >= 30 else reply_text

    def _find_repeated_snippets(self, prev_texts, new_text: str, max_items: int = 3) -> list:
        """Return concrete sentences/quotes in `new_text` that closely repeat/paraphrase recent assistant replies (Turkish stem-aware)."""
        if isinstance(prev_texts, str):
            prev_list = [prev_texts] if prev_texts.strip() else []
        else:
            prev_list = [str(t).strip() for t in (prev_texts or []) if str(t or "").strip()]
        if not prev_list or not new_text:
            return []

        prev_sents = []
        for pt in prev_list:
            clean_p = re.sub(r"<(?:rulebook_update|memory_add|think)>.*?</(?:rulebook_update|memory_add|think)>", "", pt, flags=re.S | re.I)
            for s in re.split(r"(?<=[.!?…])\s+|\n+", clean_p):
                s_c = s.strip()
                if len(s_c) >= 16:
                    st = self._tr_stem_tokens(s_c)
                    if len(st) >= 4:
                        prev_sents.append((s_c, st))

        clean_n = re.sub(r"<(?:rulebook_update|memory_add|think)>.*?</(?:rulebook_update|memory_add|think)>", "", str(new_text), flags=re.S | re.I)
        new_sents = [s.strip() for s in re.split(r"(?<=[.!?…])\s+|\n+", clean_n) if len(s.strip()) >= 16]
        dupes = []
        for ns in new_sents:
            nt = self._tr_stem_tokens(ns)
            if len(nt) < 4:
                continue
            best = 0.0
            for _, pt_st in prev_sents:
                jac = len(nt & pt_st) / float(len(nt | pt_st))
                if jac > best:
                    best = jac
            if best >= 0.48:
                dupes.append(ns[:140])
                if len(dupes) >= max_items:
                    break
        return dupes

    @staticmethod
    def _stalled_turn(text):
        """Only unambiguous idle drafts. A decision, refusal or action is a valid beat."""
        visible = re.sub(r"<(rulebook_update|memory_add|psych_update|think)>.*?</\1>", "", text, flags=re.S | re.I)
        visible = re.sub(r'[*_"“”«»…!.?,:;]+', " ", visible).strip()
        if not visible:
            return True
        idle = (r"(?:(?:\w+)\s+)?(?:öylece |sadece |sessizce )?(?:bekledi|bekliyordu|bekliyor|"
                r"sustu|sessiz kaldı|kıpırdamadı|gülümsedi|başını salladı|"
                r"(?:\w+(?:['’]\w+)? )?baktı|(?:cevap|yanıt|tepki) bekledi|"
                r"(?:ne|ne yapmamı) istiyorsun|devam edeyim mi|sonra ne oldu|emin misin)")
        return bool(re.fullmatch(idle, " ".join(visible.split()), re.I))

    def _find_intra_reply_dupes(self, text: str) -> tuple:
        """Detect sentences or spoken lines repeated/paraphrased inside a single reply.
        Turkish stem-aware. Returns (is_loop, max_score, snippets)."""
        clean = self._visible_prose(text)
        if not clean:
            return False, 0.0, []
        sents = [s.strip() for s in re.split(r"(?<=[.!?…])\s+|\n+", clean) if len(s.strip()) >= 16]
        sent_sets = []
        for s in sents:
            s_body = self._SPEAKER_PREFIX.sub("", s).strip() or s
            st = self._tr_stem_tokens(s_body)
            if len(st) >= 4:
                sent_sets.append((s, st))
        if len(sent_sets) < 2:
            return False, 0.0, []
        self_dupes = 0
        exact_high = 0
        max_score = 0.0
        snippets = []
        seen_snip = set()
        for i in range(len(sent_sets)):
            si_txt, si_tok = sent_sets[i]
            for j in range(i + 1, len(sent_sets)):
                sj_txt, sj_tok = sent_sets[j]
                inter = len(si_tok & sj_tok)
                union = len(si_tok | sj_tok)
                if not union:
                    continue
                s_jac = inter / float(union)
                min_len = min(len(si_tok), len(sj_tok))
                thr = 0.58 if min_len >= 5 else 0.62
                if s_jac >= thr:
                    self_dupes += 1
                    if inter >= 6 and s_jac >= 0.85:
                        exact_high += 1
                    if s_jac > max_score:
                        max_score = s_jac
                    if len(snippets) < 3:
                        key = self._tr_lower(sj_txt[:48])
                        if key not in seen_snip:
                            seen_snip.add(key)
                            snippets.append(sj_txt[:110])
        if self_dupes >= 2 or exact_high >= 1:
            return True, round(max(max_score, 0.65), 3), snippets
        return False, round(max_score, 3), []

    def _is_repetitive_continuation(self, prev_texts, new_text: str) -> tuple:
        """Detect whether a Continue reply duplicates/paraphrases any of the recent assistant turns (or itself).
        Turkish stem-aware so inflected paraphrases ('gülümsedi'/'gülümsüyordu') are caught. Returns (is_rep, score)."""
        if not new_text:
            return False, 0.0
        if isinstance(prev_texts, str):
            prev_list = [prev_texts.strip()] if prev_texts.strip() else []
        else:
            prev_list = [str(t).strip() for t in (prev_texts or []) if str(t or "").strip()]
        if not prev_list:
            intra_rep, intra_score, _ = self._find_intra_reply_dupes(new_text)
            return intra_rep, intra_score

        def _strip_tags(t: str) -> str:
            return self._visible_prose(t)

        def _stem_seq(txt: str) -> list:
            clean_s = re.sub(r"[*_`\"“”«»'’]+", " ", self._tr_lower(str(txt or "")))
            out = []
            for w in re.findall(r"[a-z0-9\u00C0-\u024F]{2,}", clean_s):
                base = re.split(r"['’]", w)[0] or w
                out.append(base[:5] if len(base) >= 6 else base)
            return out

        clean_new = _strip_tags(new_text)
        new_w = _stem_seq(clean_new)
        if len(new_w) < 8:
            # Short repeated lines used to bypass the entire similarity check.
            def words(t):
                return re.findall(r"\w+", self._tr_lower(_strip_tags(t)))
            if (len(new_w) >= 2 or (new_w and "*" in clean_new)) and any(words(clean_new) == words(old) for old in prev_list[-2:]):
                return True, 1.0
            return False, 0.0

        clean_prevs = [_strip_tags(pt) for pt in prev_list if _strip_tags(pt)]
        if not clean_prevs:
            return False, 0.0
        last_prev = clean_prevs[-1]
        last_prev_w = _stem_seq(last_prev)
        if len(last_prev_w) < 8:
            intra_rep, intra_score, _ = self._find_intra_reply_dupes(clean_new)
            return intra_rep, intra_score

        max_score = 0.0

        # 1. All-sentence Turkish stem paraphrase check against last 3 assistant turns
        prev_sent_sets = []
        for cp in clean_prevs:
            for ps in re.split(r"(?<=[.!?…])\s+|\n+", cp):
                ps_c = ps.strip()
                if len(ps_c) >= 16:
                    pw = self._tr_stem_tokens(ps_c)
                    if len(pw) >= 4:
                        prev_sent_sets.append(pw)

        new_sents = [s.strip() for s in re.split(r"(?<=[.!?…])\s+|\n+", clean_new) if len(s.strip()) >= 16]
        new_sent_sets = [(ns, self._tr_stem_tokens(ns)) for ns in new_sents]
        new_sent_sets = [(ns, st) for ns, st in new_sent_sets if len(st) >= 4]

        if new_sent_sets and prev_sent_sets:
            rep_sent_count = 0
            for idx_ns, (_, nt) in enumerate(new_sent_sets):
                best_j = 0.0
                for pw in prev_sent_sets:
                    jac = len(nt & pw) / float(len(nt | pw))
                    if jac > best_j:
                        best_j = jac
                if best_j > max_score:
                    max_score = best_j
                # Opening sentence closely echoes a prior sentence -> immediate trigger
                if idx_ns == 0 and best_j >= 0.52:
                    return True, round(best_j, 3)
                # Single blatant near-copy sentence anywhere
                if best_j >= 0.66:
                    return True, round(best_j, 3)
                if best_j >= 0.48:
                    rep_sent_count += 1
            if rep_sent_count >= 2 or (len(new_sent_sets) >= 3 and (rep_sent_count / float(len(new_sent_sets))) >= 0.34):
                return True, round(max(max_score, 0.55), 3)

        # 2. Spoken dialogue echo check against previous 2 assistant turns
        quote_re = re.compile(r'"([^"\n]{14,1200})"|“([^”\n]{14,1200})”|«([^»\n]{14,1200})»')
        prev_quotes = []
        for cp in clean_prevs[-2:]:
            for mq in quote_re.finditer(cp):
                qt = mq.group(1) or mq.group(2) or mq.group(3) or ""
                qs = self._tr_stem_tokens(qt)
                if len(qs) >= 5:
                    prev_quotes.append(qs)
        if prev_quotes:
            for mq in quote_re.finditer(clean_new):
                qt = mq.group(1) or mq.group(2) or mq.group(3) or ""
                qs = self._tr_stem_tokens(qt)
                if len(qs) < 5:
                    continue
                for pq in prev_quotes:
                    q_jac = len(qs & pq) / float(len(qs | pq))
                    if q_jac > max_score:
                        max_score = q_jac
                    if q_jac >= 0.52:
                        return True, round(q_jac, 3)

        # 3. Identical 48+ char stem prefix
        n_flat = " ".join(new_w)
        for cp in clean_prevs:
            p_flat = " ".join(_stem_seq(cp))
            if len(n_flat) >= 48 and n_flat[:48] in p_flat:
                return True, 0.95

        # 4. Turkish stem 3-gram overlap vs last turn & combined recent turns
        if len(new_w) >= 12:
            new_tri = [tuple(new_w[i : i + 3]) for i in range(len(new_w) - 2)]
            last_tri = {tuple(last_prev_w[i : i + 3]) for i in range(len(last_prev_w) - 2)}
            tri_ov_last = sum(1 for t in new_tri if t in last_tri) / float(max(1, len(new_tri)))
            if tri_ov_last > max_score:
                max_score = tri_ov_last
            if tri_ov_last >= 0.28:
                return True, round(tri_ov_last, 3)
            if len(clean_prevs) > 1:
                all_tri = set()
                for cp in clean_prevs:
                    cw = _stem_seq(cp)
                    for i in range(len(cw) - 2):
                        all_tri.add(tuple(cw[i : i + 3]))
                tri_ov_all = sum(1 for t in new_tri if t in all_tri) / float(max(1, len(new_tri)))
                if tri_ov_all > max_score:
                    max_score = tri_ov_all
                if tri_ov_all >= 0.34:
                    return True, round(tri_ov_all, 3)

        # 5. Content-stem Jaccard vs last turn
        p_cw = {w for w in last_prev_w if len(w) >= 4}
        n_cw = {w for w in new_w if len(w) >= 4}
        if len(p_cw) >= 12 and len(n_cw) >= 12:
            cw_jac = len(p_cw & n_cw) / float(len(p_cw | n_cw))
            if cw_jac > max_score:
                max_score = cw_jac
            if cw_jac >= 0.45:
                return True, round(cw_jac, 3)

        # 6. Internal self-repetition inside the same reply
        intra_rep, intra_score, _ = self._find_intra_reply_dupes(clean_new)
        if intra_rep:
            return True, round(max(max_score, intra_score), 3)
        if intra_score > max_score:
            max_score = intra_score

        return False, round(max_score, 3)

    def _extract_overused_phrases(self, prev_texts: list, max_items: int = 6) -> list:
        """Find repeated Turkish gestures/3-4 word phrases occurring across recent assistant turns to blacklist before generation."""
        if not prev_texts:
            return []
        from collections import Counter

        def _clean(t: str) -> str:
            t = re.sub(r"<(?:rulebook_update|memory_add|think)>.*?</(?:rulebook_update|memory_add|think)>", "", str(t or ""), flags=re.S | re.I)
            t = re.sub(r"(?m)^[ \t]*\*{0,2}[A-ZÇĞİÖŞÜ][\w.-]*(?:[ \t]+[A-ZÇĞİÖŞÜ][\w.-]*){0,3}\*{0,2}[ \t]*:[ \t]*", "", t)
            return t.strip()

        stop_w = {
            "bir", "ve", "bu", "da", "de", "ile", "için", "icin", "ama", "fakat", "gibi", "daha",
            "çok", "cok", "her", "hiç", "hic", "olan", "olarak", "kadar", "sonra", "önce", "once",
            "seni", "sana", "beni", "bana", "onun", "ona", "onu", "ben", "sen", "biz", "siz", "şey", "sey",
            "var", "yok", "değil", "degil", "şimdi", "simdi", "artık", "artik", "bile", "sadece", "diye",
        }
        phrase_turns = {}
        phrase_display = {}
        for t_idx, raw in enumerate(prev_texts[-4:]):
            c = _clean(raw)
            if not c:
                continue
            # Scan both narration segments (*...*) and full text for 3-word and 4-word recurring phrases
            words_orig = re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşü0-9'’]{2,}", c)
            words_low = [self._tr_lower(w) for w in words_orig]
            seen_in_turn = set()
            for n_len in (3, 4):
                for i in range(0, max(0, len(words_low) - n_len + 1)):
                    seg_l = words_low[i : i + n_len]
                    content_cnt = sum(1 for w in seg_l if w not in stop_w and len(w) >= 4)
                    if content_cnt < 2:
                        continue
                    key = " ".join(w[:5] if len(w) >= 6 else w for w in seg_l)
                    if key in seen_in_turn:
                        continue
                    seen_in_turn.add(key)
                    phrase_turns.setdefault(key, set()).add(t_idx)
                    if key not in phrase_display:
                        phrase_display[key] = " ".join(words_orig[i : i + n_len])

        # Rank phrases that appeared in >= 2 different turns (prefer 4-grams over subsumed 3-grams)
        cands = [
            (len(turns), len(phrase_display[k]), phrase_display[k], k)
            for k, turns in phrase_turns.items()
            if len(turns) >= 2
        ]
        cands.sort(key=lambda x: (x[0], x[1]), reverse=True)
        chosen = []
        chosen_low = []
        for _, _, disp, _ in cands:
            dl = self._tr_lower(disp)
            if any(dl in ex or ex in dl for ex in chosen_low):
                continue
            chosen.append(disp[:48])
            chosen_low.append(dl)
            if len(chosen) >= max_items:
                break
        # Also scan last 2 turns for classic Gemma-4 Turkish crutch gestures so they never repeat turn after turn
        crutch_res = [
            (r"derin\s+bir\s+nefes\w*", "derin bir nefes"),
            (r"gözlerini\s+kıs\w*", "gözlerini kısarak/kıstı"),
            (r"hafifçe\s+gülüms\w*", "hafifçe gülümsedi"),
            (r"dudak\w*\s+kenar\w*", "dudaklarının kenarı"),
            (r"bir\s+an\s+sessiz\s+kald\w*", "bir an sessiz kaldı"),
            (r"kaşlarını\s+çat\w*", "kaşlarını çattı"),
            (r"sesini\s+alçalt\w*", "sesini alçalttı"),
            (r"omuz\s+silkt\w*", "omuz silkti"),
            (r"gözlerini\s+kaçır\w*", "gözlerini kaçırdı"),
            (r"masaya\s+yaslan\w*", "masaya yaslandı"),
        ]
        recent2_low = self._tr_lower("\n".join(_clean(t) for t in prev_texts[-2:]))
        for pat, label in crutch_res:
            if len(chosen) >= max_items:
                break
            if re.search(pat, recent2_low):
                ll = self._tr_lower(label)
                if not any(ll in ex or ex in ll for ex in chosen_low):
                    chosen.append(label)
                    chosen_low.append(ll)
        return chosen

    def _detect_high_impact_user_event(self, user_text: str, user_name: str = "Kullanıcı") -> dict:
        """Detect dramatic/high-stakes user actions (police call, weapon, escape, evidence, major shock) that NPCs MUST immediately react to."""
        if not user_text or not isinstance(user_text, str):
            return {}
        # Strip invisible /cmd lines so we inspect actual in-story actions/speech
        story_lines = [ln for ln in user_text.splitlines() if not re.match(r"^\s*(?:/cmd|ooc\s*:)", ln, re.I)]
        txt = "\n".join(story_lines).strip()
        if len(txt) < 4:
            return {}
        low = self._tr_lower(txt)

        event_specs = [
            (
                "police_emergency",
                "POLICE / EMERGENCY CALL",
                r"\b(?:polis\w*|155|112|911|jandarma\w*|karakol\w*|emniyet\w*|ihbar\w*|tutukla\w*|savc[ıi]\w*|ambulans\w*|itfaiye\w*|g[uü]venlik(?:\s+g[oö]revli\w*|\s+[cç]a[gğ]\w*)?|ekip\s+[cç]a[gğ]\w*|ekipler\w*|[sş]ikayet\s+ed\w*|siren\w*)\b",
                f"CRITICAL EMERGENCY EVENT TRIGGERED BY {user_name} (POLICE / 155 / 112 / SECURITY CALL): "
                f"Every NPC present MUST IMMEDIATELY register this call/emergency RIGHT NOW! "
                f"Guilty, aggressive, or cornered NPCs MUST react with realistic visceral survival instincts — freezing, turning pale, panicking, lunging to grab/hang up the phone, swearing, threatening, bargaining, scrambling to flee/bolt, or hiding evidence; bystanders react in shock/fear. "
                f"NEVER ignore the police/emergency call or resume the previous conversation loop!",
                r"\b(?:polis\w*|155|112|911|jandarma\w*|karakol\w*|siren\w*|ekip\w*|ihbar\w*|tutukla\w*|savc[ıi]\w*|ambulans\w*|itfaiye\w*|g[uü]venlik\w*|telefon\w*|kapat\w*|ara(?:ma|d[ıi]n|yor|yaca)\w*|ka[cç]\w*|panik\w*|donakal\w*|donup|bembeyaz|rengi\s+att[ıi]|ne\s+yapt[ıi]n|deli\s+misin|at[ıi]ld[ıi]|f[ıi]rlad[ıi])\b",
            ),
            (
                "weapon_violence",
                "WEAPON / VIOLENCE / PHYSICAL DANGER",
                r"\b(?:silah\w*|tabanca\w*|t[uü]fek\w*|b[ıi][cç]ak\w*|[cç]ak[ıi]\w*|ate[sş]\s+et\w*|vur(?:du|uyor|aca|urum)\w*|tokat\w*|yumruk\w*|tekme\w*|bo[gğ](?:az|uyor|du)\w*|sald[ıi]r\w*|yang[ıi]n\w*|ate[sş]e\s+ver\w*|kan\s+ak\w*|yarala\w*|bay[ıi]l\w*)\b",
                f"CRITICAL DANGER / VIOLENCE EVENT TRIGGERED BY {user_name}: "
                f"The physical threat/violence IMMEDIATELY shatters the scene! NPCs MUST react viscerally right now (flinching, stepping back, panicking, screaming, defending themselves, trying to disarm/restrain, or fleeing) with real physical & emotional consequences. NEVER ignore it!",
                r"\b(?:silah\w*|tabanca\w*|b[ıi][cç]ak\w*|vur\w*|tokat\w*|yumruk\w*|tekme\w*|kan\w*|ac[ıi]\w*|yang[ıi]n\w*|ate[sş]\w*|bay[ıi]l\w*|geri\s+[cç]ekil\w*|s[ıi][cç]ra\w*|irkil\w*|panik\w*|kork\w*|ba[gğ][ıi]r\w*|[cç][ıi][gğ]l[ıi]k\w*|ka[cç]\w*|ellerini\s+kald[ıi]r\w*|dur\b|yapma\b|b[ıi]rak\b|ne\s+yap[ıi]yorsun|delirdin|yere|savun\w*|tuttu|sar[sş][ıi]ld[ıi])\b",
            ),
            (
                "escape_help",
                "ESCAPE / LOCKING DOOR / SCREAMING FOR HELP",
                r"\b(?:imdat\w*|yard[ıi]m\s+et\w*|yard[ıi]m\s+edin|kurtar\w*|kap[ıi]y[ıi]\s+kilit\w*|kap[ıi]y[ıi]\s+[cç]arp\w*|ko[sş]arak\s+ka[cç]\w*|evden\s+[cç][ıi]k\w*|[cç]ekip\s+git\w*|defol\w*|d[ıi][sş]ar[ıi]\s+at\w*|pencereden\s+(?:atla|ba[gğ][ıi]r|ka[cç])\w*)\b",
                f"CRITICAL ESCAPE / HELP EVENT TRIGGERED BY {user_name}: "
                f"NPCs MUST IMMEDIATELY react to {user_name}'s shout for help, slammed/locked door, or escape attempt (chasing, trying the door handle, yelling after them, panicking about neighbors hearing, or letting them go with visible fallout). NEVER pretend {user_name} is still sitting in the old spot!",
                r"\b(?:kap[ıi]\w*|kilit\w*|kolu\w*|pe[sş]inden|arkas[ıi]ndan|dur\b|gitme\b|bekle\b|nereye|ba[gğ][ıi]r\w*|sus\b|sessiz|kom[sş]u\w*|duy\w*|ka[cç]\w*|ko[sş]\w*|d[ıi][sş]ar[ıi]|sokak|koridor|merdiven|f[ıi]rlad[ıi]|uzakla[sş]\w*|yaln[ıi]z)\b",
            ),
            (
                "evidence_exposure",
                "RECORDING / EVIDENCE / EXPOSURE",
                r"\b(?:video(?:ya)?\s+[cç]ek\w*|kayda\s+al\w*|kay[ıi]t\s+al\w*|kayded\w*|ses\s+kayd[ıi]\w*|canl[ıi]\s+yay[ıi]n\w*|if[sş]a\w*|kan[ıi]t\w*|herkese\s+g[oö]nder\w*|su[cç][uü]st[uü]\w*|telefonla\s+[cç]ek\w*|foto[gğ]raf[ıi]n[ıi]\s+[cç]ek\w*)\b",
                f"CRITICAL RECORDING / EXPOSURE EVENT TRIGGERED BY {user_name}: "
                f"NPCs MUST IMMEDIATELY notice and react to the camera/recording/evidence threat (panicking, covering faces, lunging to grab/delete the phone, furious confrontation, or pleading). NEVER ignore it!",
                r"\b(?:video\w*|kay[ıi]t\w*|kamera\w*|telefon\w*|sil\b|kapat\b|ekran\w*|if[sş]a\w*|kan[ıi]t\w*|foto[gğ]raf\w*|yay[ıi]n\w*|g[oö]nder\w*|panik\w*|y[uü]z[uü]n[uü]|elinden|kapmaya|ne\s+yap[ıi]yorsun|sa[cç]malama|dur\b)\b",
            ),
        ]

        for kind, label, trig_re, directive_en, react_re in event_specs:
            m = re.search(trig_re, low, re.I)
            if m:
                return {
                    "kind": kind,
                    "label": label,
                    "matched": m.group(0),
                    "directive_en": directive_en,
                    "reaction_re": react_re,
                    "snippet": txt[:180],
                }
        return {}

    def _did_reply_ignore_critical_event(self, event_info: dict, reply_text: str) -> bool:
        """Return True if a high-impact user event occurred and the draft reply contains zero reaction cues to it."""
        if not isinstance(event_info, dict) or not event_info.get("reaction_re") or not reply_text:
            return False
        clean_r = re.sub(r"<(?:rulebook_update|memory_add|think)>.*?</(?:rulebook_update|memory_add|think)>", "", str(reply_text), flags=re.S | re.I)
        low_r = self._tr_lower(clean_r)
        return not bool(re.search(event_info["reaction_re"], low_r, re.I))

    def generate_chat_reply(
        self,
        character: dict,
        persona: dict,
        history_messages: list,
        user_message: str = "",
        lorebooks: list = None,
        rulebook_norm: dict = None,
        rulebook_snapshot: dict = None,
        memories: list = None,
        rolling_summary: str = "",
        mode: str = "normal",
        story_mode: bool = False,
        language: str = "tr",
        inference_model: str = "default",
        inference_settings: dict = None,
        image_key: str = "",
        sub_character: dict = None,
        rulebook_frozen: bool = False,
        psych_state: dict = None,
        world_state: dict = None,
        rb_history: list = None,
        scene_context: str = "",
        phone_context: str = "",
        studio_speaker: str = "",
        studio_age_limited: bool = False,
    ) -> dict:
        if mode == "continue" and (str(user_message or "").strip() or image_key):
            mode = "normal"
        settings = self.get_settings()
        req_m = (inference_model or "").strip()
        active_prov = self.get_active_provider()

        # Local Privacy Mode guard: block external cloud APIs when user locked local-only privacy!
        if self.custom_local is not None:
            try:
                cl_priv = bool(self.custom_local.get_settings().get("local_privacy_mode", False))
                if cl_priv and active_prov != "custom_local":
                    return {
                        "ok": False,
                        "error": "Yerel Gizlilik Modu açık! Harici bulut API engellendi. Yerel/Özel API sağlayıcısını etkinleştirin veya Gizlilik Modunu kapatın.",
                    }
            except Exception:
                pass

        # STRICT MUTUAL EXCLUSION: Only the currently active provider may execute inference.
        if active_prov == "custom_local" and self.custom_local is not None:
            cl_settings = self.custom_local.get_settings()
            model_id = req_m[len("custom_local::"):] if req_m.startswith("custom_local::") else (cl_settings.get("selected_model") or "")
            model_meta = {
                "loaded_context_length": int(cl_settings.get("max_context_length") or 16384),
                "vision": self.custom_local.is_vision_model(model_id),
            }
        elif active_prov == "colab" and self.colab is not None:
            cb_settings = self.colab.get_settings()
            model_id = req_m[len("colab::"):] if req_m.startswith("colab::") else (cb_settings.get("selected_model") or "")
            model_meta = {
                "loaded_context_length": int(cb_settings.get("max_context_length") or 32768),
                "vision": self.colab.is_vision_model(model_id),
            }
        elif active_prov == "oneai" and self.oneai is not None:
            oa_settings = self.oneai.get_settings()
            model_id = req_m[len("oneai::"):] if req_m.startswith("oneai::") else oa_settings["selected_model"]
            model_meta = {
                "loaded_context_length": int(oa_settings.get("max_context_length") or 32768),
                "vision": self.oneai.is_vision_model(model_id),
            }
        elif active_prov == "nvidia" and self.nvidia is not None:
            nv_settings = self.nvidia.get_settings()
            model_id = req_m[len("nvidia::"):] if req_m.startswith("nvidia::") else nv_settings["selected_model"]
            model_meta = {
                "loaded_context_length": int(nv_settings.get("max_context_length") or 32768),
                "vision": self.nvidia.is_vision_model(model_id),
            }
        elif active_prov == "openrouter" and self.openrouter is not None:
            or_settings = self.openrouter.get_settings()
            model_id = req_m[len("openrouter::"):] if req_m.startswith("openrouter::") else or_settings["selected_model"]
            model_meta = {
                "loaded_context_length": int(or_settings.get("max_context_length") or 32768),
                "vision": self.openrouter.is_vision_model(model_id),
            }
        elif active_prov == "groq" and self.groq is not None:
            g_settings = self.groq.get_settings()
            model_id = req_m[len("groq::"):] if req_m.startswith("groq::") else g_settings["selected_model"]
            model_meta = {
                "loaded_context_length": int(g_settings.get("max_context_length") or 16384),
                "vision": self.groq.is_vision_model(model_id),
            }
        elif active_prov == "aihorde" and self.horde is not None:
            h_settings = self.horde.get_settings()
            model_id = req_m[len("horde::"):] if req_m.startswith("horde::") else h_settings["selected_model"]
            model_meta = {"loaded_context_length": int(h_settings.get("max_context_length") or 8192), "vision": False}
        else:
            return {"ok": False, "error": "Aktif bir API baglantisi (One AI, NVIDIA, OpenRouter, Console Groq veya AI Horde) secili degil."}

        active_char = sub_character if isinstance(sub_character, dict) else (character or {})
        char_name = str(active_char.get("name") or (character or {}).get("name") or "Karakter").strip() or "Karakter"
        user_name = str((persona or {}).get("name") or "Kullanici").strip() or "Kullanici"

        raw_persona_txt = str(
            (character or {}).get("persona")
            or (character or {}).get("description")
            or (character or {}).get("personality")
            or ""
        )
        everyday = studio_age_limited or CharacterPsychEngine.age_limited(persona, character, active_char, *((character or {}).get("sub_characters") or []))
        sample_txt = f"{user_message} {(character or {}).get('greeting', '')} {raw_persona_txt}"
        is_tr = (str(language or "").lower().startswith("tr")) or bool(re.search(r"[ğşıöçüĞŞİÖÇÜ]", sample_txt))

        char_tags = [self._tr_lower(str(t)) for t in ((character or {}).get("tags") or [])]
        raw_p_low = self._tr_lower(raw_persona_txt)
        char_name_low = self._tr_lower(char_name)
        char_title_low = self._tr_lower(str((character or {}).get("title") or ""))
        has_subs = bool(isinstance((character or {}).get("sub_characters"), list) and (character or {}).get("sub_characters"))
        explicit_char_mode = str((character or {}).get("rp_character_mode") or (character or {}).get("character_mode") or "").strip().lower()
        if explicit_char_mode in ("multi", "multiple", "multi_character", "cok_karakterli"):
            is_simulator = True
        elif explicit_char_mode in ("single", "solo", "single_character", "tek_karakter"):
            is_simulator = False
        else:
            is_simulator = (
                CharacterPsychEngine.is_multi_char_bot(character)
                or has_subs
                or str((character or {}).get("type") or "").upper() == "META"
                or any(k in char_tags for k in ("simülatör", "simulator", "multiple characters", "rpg", "game"))
                or any(k in char_name_low for k in ("life", "simül", "simul", "rpg", "world"))
                or any(k in char_title_low for k in ("world", "simül", "simul", "rpg"))
                or any(
                    marker in raw_p_low
                    for marker in (
                        "tüm dünyayı kapsamaktadır",
                        "gerçek dünyanın birebir aynısı",
                        "hakkında temel bilgiler",
                        "dünya simülatörü",
                        "birden fazla karakter",
                    )
                )
                or (len(re.findall(r"(?m)^##\s*", raw_persona_txt)) >= 2 and "{{user}}" in raw_persona_txt)
            )

        # Unified Generation Settings (compute target token budget upfront so system prompt & Depth-0 match exact user target!)
        unified_ctx = int(settings.get("context_length") or 32768)
        if active_prov == "aihorde":
            ctx_limit = max(4096, min(unified_ctx, 32768))
            user_target_toks = max(64, min(int(settings.get("max_tokens") or 650), 1024))
        elif active_prov == "groq":
            ctx_limit = max(4096, min(unified_ctx, 131072))
            user_target_toks = max(64, min(int(settings.get("max_tokens") or 650), 8192))
        else:
            ctx_limit = max(4096, min(unified_ctx, 1048576))
            user_target_toks = max(64, min(int(settings.get("max_tokens") or 650), 8192))
        ctx_limit = min(ctx_limit, max(2048, int(model_meta["loaded_context_length"])))
        user_target_toks = max(64, min(user_target_toks, max(256, ctx_limit // 2)))
        cont_target_toks = min(user_target_toks, max(120, round(user_target_toks * 0.65)))
        eff_target_toks = cont_target_toks if mode == "continue" else user_target_toks
        use_rb_early = bool(settings.get("enable_rulebook", True) and isinstance(rulebook_norm, dict) and mode != "autopilot")
        rb_auto_upd_early = bool(settings.get("rulebook_auto_update", True)) and not rulebook_frozen

        _hist_for_cmd = history_messages or []
        director_input = user_message or ""
        if mode == "regenerate" and not director_input and _hist_for_cmd and _hist_for_cmd[-1].get("role") == "user":
            director_input = _hist_for_cmd[-1].get("content") or ""
        _, _preview_cur_cmds, _ = self._extract_director_commands(
            self._replace_vars(director_input, char_name, user_name)
        )
        silent = any(re.search(
            r"\b(?:sessiz kal(?:sın)?|hiç konuşma|konuşmasın|sadece anlat|diyalogsuz|no dialogue|stay silent)\b|"
            r"^\s*(?:sessiz|konuşma|silent)[.! ]*$", command, re.I) for command in _preview_cur_cmds)
        sys_parts = []
        if mode == "autopilot":
            lang_ap = "100% natural, living TURKISH only" if is_tr else "natural English"
            sys_parts.append(
                f"You are a roleplay assistant. Write ONLY the next short, natural, expressive in-character reply from {user_name}'s perspective "
                f"using *action* and \"dialogue\" in {lang_ap}. Do not add meta commentary or labels."
            )

        # Pre-scan ENTIRE history for persistent /cmd Director Mode truths so NPC facts, relationships & world rules set via /cmd NEVER vanish on later turns!
        persistent_director_cmds = []
        _seen_pcmds = set()
        for _idx_pc, _hm in enumerate(_hist_for_cmd):
            if not isinstance(_hm, dict) or _hm.get("role") in ("bot", "assistant"):
                continue
            if _idx_pc == len(_hist_for_cmd) - 1 and mode == "regenerate":
                continue
            _hraw = self._replace_vars(str(_hm.get("content") or ""), char_name, user_name).strip()
            if not _hraw:
                continue
            _, _hcmds, _ = self._extract_director_commands(_hraw)
            for _hc in _hcmds:
                _hk = self._tr_lower(_hc)
                if _hk and _hk not in _seen_pcmds:
                    _seen_pcmds.add(_hk)
                    persistent_director_cmds.append(_hc)
        all_known_cmds = persistent_director_cmds + [c for c in _preview_cur_cmds if self._tr_lower(c) not in _seen_pcmds]
        all_cmds_blob = "\n".join(all_known_cmds)

        c_title = self._replace_vars((character or {}).get("title") or "", char_name, user_name).strip()
        c_persona = self._replace_vars(
            (character or {}).get("persona")
            or (character or {}).get("description")
            or (character or {}).get("personality")
            or "",
            char_name,
            user_name,
        ).strip()
        c_scenario = self._replace_vars((character or {}).get("scenario") or "", char_name, user_name).strip()
        c_dialogue = self._replace_vars((character or {}).get("dialogue") or (character or {}).get("example_dialogue") or "", char_name, user_name).strip()

        if c_persona or c_scenario:
            sys_parts.append(
                "Use the card and scenario for setting details, routines, motives, speech and boundaries. "
                "Details about the player are background only. The active user persona takes precedence. "
                "A home, workplace or opening scene is not a move. Keep the live location and established events."
            )
        if c_title:
            lbl_sum = "### WORLD / SCENARIO SUMMARY" if is_simulator else "### CHARACTER SUMMARY"
            sys_parts.append(f"{lbl_sum}\n{char_name}: {c_title}")
        if c_persona:
            lbl_per = f"### WORLD & NPC DEFINITIONS (USER={user_name}; YOU PLAY ONLY NARRATOR & NPCS)" if is_simulator else "### CHARACTER CARD"
            sys_parts.append(f"{lbl_per}\n{c_persona}")
        if c_scenario:
            sys_parts.append(f"### SCENARIO\n{c_scenario}")
        if c_dialogue:
            sys_parts.append(f"### EXAMPLE DIALOGUE\n{c_dialogue}")

        active_sub_id = sub_character.get("id") if isinstance(sub_character, dict) else None
        if isinstance(sub_character, dict):
            s_parts = []
            s_title = self._replace_vars(sub_character.get("title") or "", char_name, user_name).strip()
            s_per = self._replace_vars(sub_character.get("persona") or sub_character.get("description") or sub_character.get("personality") or "", char_name, user_name).strip()
            s_scen = self._replace_vars(sub_character.get("scenario") or "", char_name, user_name).strip()
            s_dial = self._replace_vars(sub_character.get("dialogue") or sub_character.get("example_dialogue") or "", char_name, user_name).strip()
            if s_title:
                s_parts.append(f"Özet: {s_title}")
            if s_per:
                s_parts.append(s_per)
            if s_scen:
                s_parts.append(f"Senaryo: {s_scen}")
            if s_dial:
                s_parts.append(f"Örnek Diyalog: {s_dial[:600]}")
            if s_parts:
                sys_parts.append(f"### BU TURDA AKTİF GRUP ÜYESİ ({char_name})\n" + "\n".join(s_parts))
        if has_subs:
            sub_lines = []
            for sc in ((character or {}).get("sub_characters") or []):
                if not isinstance(sc, dict) or not sc.get("name"):
                    continue
                if active_sub_id and sc.get("id") == active_sub_id:
                    continue
                sc_nm = str(sc["name"]).strip()
                sc_bits = []
                sc_t = self._replace_vars(str(sc.get("title") or "").strip(), sc_nm, user_name)
                sc_p = self._replace_vars(str(sc.get("persona") or sc.get("description") or sc.get("personality") or "").strip(), sc_nm, user_name)
                sc_sc = self._replace_vars(str(sc.get("scenario") or "").strip(), sc_nm, user_name)
                sc_dl = self._replace_vars(str(sc.get("dialogue") or sc.get("example_dialogue") or "").strip(), sc_nm, user_name)
                if sc_t:
                    sc_bits.append(sc_t[:200])
                if sc_p:
                    sc_bits.append(sc_p[:1400])
                if sc_sc:
                    sc_bits.append(f"Senaryo: {sc_sc[:350]}")
                if sc_dl:
                    sc_bits.append(f"Örnek Diyalog: {sc_dl[:350]}")
                detail = " | ".join(b for b in sc_bits if b)
                sub_lines.append(f"- {sc_nm}: {detail}" if detail else f"- {sc_nm}")
            if sub_lines:
                hdr_subs = "### DİĞER GRUP KARAKTERLERİ (HEPSİNİ BİL VE SAHNE TUTARLILIĞINI KORU)" if isinstance(sub_character, dict) else "### GRUP KARAKTERLERİ (SOHBETTE TANIMLI TÜM KARAKTERLER)"
                sys_parts.append(hdr_subs + "\n" + "\n".join(sub_lines))

        p_desc = self._build_full_user_persona_block(persona, char_name, user_name, is_tr=False)
        if p_desc:
            sys_parts.append(
                f"### ACTIVE USER PERSONA ({user_name} — SINGLE OFFICIAL SOURCE OF TRUTH! Overrides any conflicting default {user_name} bio inside the character card. NEVER act, speak, think, or feel for {user_name})\n"
                + p_desc
            )

        dynamic_parts = []
        if persistent_director_cmds:
            pc_lines = "\n".join(f"- {c}" for c in persistent_director_cmds[-14:])
            dynamic_parts.append(
                "### PRIOR /cmd DIRECTIONS (silent history: keep established facts until corrected; NEVER replay completed actions)\n"
                + pc_lines
            )

        if settings.get("custom_system_prompt"):
            sys_parts.append(
                "### USER'S MANDATORY CUSTOM SYSTEM ORDERS (OBEY 100%)\n"
                + self._replace_vars(settings["custom_system_prompt"], char_name, user_name)
            )

        current_img_desc = ""
        if image_key and mode != "autopilot":
            current_img_desc = self.get_or_analyze_chat_image(image_key, language=("tr" if is_tr else "en"))

        # Sync character registry & identify active NPCs in the immediate scene (canonical names, zero duplicates!)
        _v2_scene_blob = "\n".join(
            [str(m.get("content") or "") for m in (history_messages or [])[-6:]]
            + [str(user_message or ""), str(current_img_desc or "")]
        )
        _v2_scene_low = self._tr_lower(_v2_scene_blob)
        if not settings.get("enable_lorebook", True):
            lorebooks = []
        if not settings.get("enable_long_term_memory", True):
            memories, rolling_summary = [], ""
        map_books = lorebooks
        lorebooks = [dict(lb, entries=[e for e in lb.get("entries", []) or []
                                      if isinstance(e, dict) and e.get("enabled") is not False])
                     for lb in (lorebooks or []) if isinstance(lb, dict)]
        if isinstance(psych_state, dict):
            psych_state, _v2_synced_profiles, _ = CharacterPsychEngine.discover_and_sync_characters(
                psych_state=psych_state,
                conv={"messages": history_messages or []},
                ch=character,
                lorebooks=lorebooks,
                persona=persona,
                memories=memories,
            )
        else:
            psych_state, _v2_synced_profiles, _ = CharacterPsychEngine.discover_and_sync_characters(
                psych_state={"characters": {}},
                conv={"messages": history_messages or []},
                ch=character,
                lorebooks=lorebooks,
                persona=persona,
                memories=memories,
            )

        _known_psych_keys = list((psych_state.get("characters") or {}).keys())
        # A shared first name cannot establish attendance or unlock the other person's private lore.
        possible_names = list(_known_psych_keys)
        possible_names.extend(sc.get("name") for sc in (character or {}).get("sub_characters") or [] if isinstance(sc, dict))
        possible_names.extend(CharacterPsychEngine.lore_person_name(e, user_name)
                              for lb in lorebooks for e in lb["entries"] if not e.get("secret_for"))
        by_first = {}
        for raw in possible_names:
            full = self._tr_ascii_fold(CharacterPsychEngine.clean_character_name(raw))
            if " " in full:
                by_first.setdefault(full.partition(" ")[0], set()).add(full)
        ambiguous = {first for first, names in by_first.items() if len(names) > 1}
        scene_folded = self._tr_ascii_fold(_v2_scene_low)

        def present(name):
            full = self._tr_ascii_fold(CharacterPsychEngine.clean_character_name(name))
            if full.partition(" ")[0] in ambiguous:
                return bool(" " in full and re.search(r"(?<!\w)" + re.escape(full) + r"(?!\w)", scene_folded))
            return CharacterPsychEngine._name_in_text(name, _v2_scene_low)

        _v2_scene_npcs = []
        _v2_npc_profiles = dict(_v2_synced_profiles)

        def _add_scene_npc(raw_n, prof_txt=""):
            cn = CharacterPsychEngine.clean_character_name(raw_n)
            if not CharacterPsychEngine.is_valid_person_name(cn, user_name=user_name):
                return
            canon = CharacterPsychEngine.resolve_canonical_name(cn, _known_psych_keys or _v2_scene_npcs)
            if canon not in _v2_scene_npcs:
                _v2_scene_npcs.append(canon)
            if prof_txt and len(prof_txt) > len(_v2_npc_profiles.get(canon) or ""):
                _v2_npc_profiles[canon] = str(prof_txt)[:600]

        if studio_speaker:
            _add_scene_npc(studio_speaker, c_persona[:600])
        elif not is_simulator or sub_character:
            _add_scene_npc(char_name, c_persona[:600])
        for _sc_i in ((character or {}).get("sub_characters") or []):
            if isinstance(_sc_i, dict) and _sc_i.get("name"):
                _sn_i = str(_sc_i["name"]).strip()
                if present(_sn_i):
                    _add_scene_npc(_sn_i, str(_sc_i.get("persona") or _sc_i.get("description") or "")[:600])
        for _lb_item in (lorebooks or []):
            if not isinstance(_lb_item, dict):
                continue
            for _ent_i in (_lb_item.get("entries") or []):
                if not isinstance(_ent_i, dict) or _ent_i.get("secret_for"):
                    continue
                _en = CharacterPsychEngine.lore_person_name(_ent_i, user_name)
                if _en and present(_en):
                    _add_scene_npc(_en, str(_ent_i.get("content") or _ent_i.get("text") or "")[:500])
        for _sec_n, _sec_b in self._extract_persona_character_sections(c_persona, user_name=user_name):
            _sn = CharacterPsychEngine.clean_character_name(_sec_n)
            if _sn and CharacterPsychEngine.is_valid_person_name(_sn, user_name=user_name):
                if present(_sn):
                    _add_scene_npc(_sn, str(_sec_b or "")[:500])
        # Also catch any tracked or newly introduced speaker in recent turns & /cmd!
        for _spk_n in CharacterPsychEngine.extract_speakers_from_text(_v2_scene_blob, user_name=user_name):
            if self._tr_ascii_fold(_spk_n) not in ambiguous:
                _add_scene_npc(_spk_n)
        for _kn in _known_psych_keys:
            if _kn not in _v2_scene_npcs and present(_kn):
                _add_scene_npc(_kn)

        if studio_speaker:
            # Studio keeps separate viewpoints for speakers, even when others occur in the history.
            speaker_key = CharacterPsychEngine.resolve_canonical_name(studio_speaker, _known_psych_keys)
            _v2_scene_npcs = [n for n in _v2_scene_npcs if n == speaker_key]
        has_multi_speakers = bool(is_simulator or len(_v2_scene_npcs) >= 2)
        _user_first = (user_name or "").strip().split()[0] if (user_name or "").strip() else ""
        _user_aliases = []
        if user_name:
            _user_aliases.append(user_name.strip())
        if _user_first and self._tr_lower(_user_first) != self._tr_lower(user_name.strip()) and len(_user_first) >= 2:
            _user_aliases.append(_user_first)
        _user_alias_lows = {self._tr_lower(a) for a in _user_aliases}
        _user_alias_pat = "(?:" + "|".join(re.escape(a) for a in _user_aliases) + ")" if _user_aliases else ""
        _ex_speaker_names = [
            n for n in _v2_scene_npcs
            if n and self._tr_lower(n) not in {"isim", "name", "aile", "family"}
            and self._tr_lower(n) not in _user_alias_lows
            and self._tr_lower(n.split()[0]) not in _user_alias_lows
        ][:3]
        _ex_speaker_hint = (
            ", ".join(f'{n}: "..."' for n in _ex_speaker_names)
            if has_multi_speakers and _ex_speaker_names
            else ""
        )
        _recency_spk_ex = ("İsim" if is_tr else "Name") if has_multi_speakers else char_name

        # Filter once for all consumers, including character and kinship summaries.
        lorebooks = [dict(lb, entries=[
            entry for entry in lb["entries"]
            if not entry.get("secret_for") or not SemanticLorebookEngine.score_semantic_entry(
                entry, set(), scene_npcs=_v2_scene_npcs)[2]
        ]) for lb in lorebooks]

        # Code-level Epistemic Isolation: withhold secret memories when NO present NPC knows them!
        _v2_active_memories, _v2_withheld_secrets = MemoryV2Engine.apply_epistemic_isolation(
            memories=(memories or []),
            scene_npcs=_v2_scene_npcs,
            user_name=user_name,
            char_name=char_name,
        )

        everyday = everyday or CharacterPsychEngine.age_limited(*(_v2_npc_profiles.get(n, "") for n in _v2_scene_npcs))
        if everyday:
            settings = dict(settings, rp_content_mode="sfw")
        if mode != "autopilot":
            sys_parts[:0] = self._build_rp_system_block(
                settings=settings,
                active_prov=active_prov,
                model_id=model_id,
                char_name=char_name,
                user_name=user_name,
                is_simulator=is_simulator,
                is_tr=is_tr,
                story_mode=story_mode,
                target_tokens=eff_target_toks,
                has_rb_tag=(use_rb_early and rb_auto_upd_early),
                is_continuation=(mode == "continue"),
                silent=silent,
                has_image=bool(image_key),
            )

        # A global summary can contain hidden facts. Retain visible source memories instead.
        if _v2_withheld_secrets:
            rolling_summary = ""
        profile_context = CharacterPsychEngine.profile_context(
            _v2_scene_npcs, _v2_active_memories, all_known_cmds)
        if profile_context:
            profile_context = self._replace_vars(profile_context, char_name, user_name)
            dynamic_parts.append("### ACTIVE NPC FACTS (private canon, newest corrections last)\n" + profile_context)

        # Resolve the player's move before lore matching, active effects and the final prompt.
        use_rb, rb_auto_upd = use_rb_early, rb_auto_upd_early
        move_input = director_input if mode in ("normal", "regenerate") else ""
        rb_prompt_snap = rulebook_snapshot
        if use_rb and rb_auto_upd and move_input:
            if scene_context:
                rb_prompt_snap = copy.deepcopy(rulebook_snapshot)
                story_location.apply(rulebook_norm, rb_prompt_snap, move_input, char_name, user_name)
            else:
                rb_prompt_snap = self._preview_rulebook_snapshot_for_prompt(
                    rulebook_norm, rulebook_snapshot, move_input, char_name, user_name)
        place = story_location.read(rulebook_norm, rb_prompt_snap)
        if not story_location.meter(rulebook_norm) and not rulebook_frozen:
            place = story_location.destination(self._replace_vars(move_input, char_name, user_name), user_name=user_name)
        if place:
            world_state = dict(world_state or {}, location=self._replace_vars(place, char_name, user_name))

        # Compute current world clock/location for Semantic Lorebook V2 triggers
        _v2_cur_loc = str((world_state or {}).get("location") or "") if isinstance(world_state, dict) else ""
        _v2_cur_hhmm = str((world_state or {}).get("time") or "") if isinstance(world_state, dict) else ""
        if not _v2_cur_hhmm and isinstance(rulebook_snapshot, dict) and isinstance(rulebook_snapshot.get("clock"), dict):
            _at_s = str(rulebook_snapshot["clock"].get("at") or "")
            if "T" in _at_s:
                _v2_cur_hhmm = _at_s.split("T", 1)[1][:5]
        _v2_lore_trace = []
        lore_report = {"enabled": bool(settings.get("enable_lorebook", True))}
        related_names, lore_identities = set(), []
        social_map = lore_links.context(map_books, user_name, char_name, _v2_scene_npcs, _v2_scene_blob,
                                        related_out=related_names)
        location_lock = ""
        if _v2_cur_loc:
            location_lock = (
                f"CURRENT PLAYER LOCATION = {_v2_cur_loc}. Set the scene here now. Match the surroundings, "
                "available objects, privacy, witnesses and possible actions to this place. "
                "Older locations, plans, calls and NPC movements cannot relocate the player. "
                "Do not bring absent characters here or move the player on your own."
            )
            dynamic_parts.append(location_lock)

        if settings.get("enable_lorebook", True) and lorebooks:
            sub_lore_text = "\n".join(
                f"{sc.get('name', '')} {sc.get('persona', '') or sc.get('description', '')}"
                for sc in ((character or {}).get("sub_characters") or [])
                if isinstance(sc, dict)
            )
            mem_prio_text = "\n".join(
                f"{' '.join(str(o) for o in (m.get('owners') or []) if o)} {str(m.get('content') or '')}"
                for m in _v2_active_memories
                if isinstance(m, dict) and (m.get("is_pinned") or m.get("memory_type") == "user")
            )
            mem_all_text = "\n".join(
                f"{' '.join(str(o) for o in (m.get('owners') or []) if o)} {str(m.get('content') or '')}"
                for m in _v2_active_memories[-30:]
                if isinstance(m, dict) and str(m.get("content") or "").strip()
            )
            prio_for_lore = "\n".join(
                [
                    (str(m.get("content") or "") + (" " + str(m.get("image_description") or "") if m.get("image_description") else ""))
                    for m in (history_messages or [])[-4:]
                ]
                + [str(user_message or ""), current_img_desc, mem_prio_text, all_cmds_blob]
            )
            recent_for_lore = "\n".join(
                [c_persona, c_scenario, str((character or {}).get("greeting") or ""), sub_lore_text, p_desc, str(rolling_summary or ""), mem_all_text, all_cmds_blob]
                + [
                    (str(m.get("content") or "") + (" " + str(m.get("image_description") or "") if m.get("image_description") else ""))
                    for m in (history_messages or [])[-16:]
                ]
                + [str(user_message or ""), current_img_desc]
            )
            lb_block = self._collect_lorebook_context(
                lorebooks,
                recent_for_lore,
                char_name,
                user_name,
                priority_text=prio_for_lore,
                ctx_limit=ctx_limit,
                active_location=_v2_cur_loc,
                current_hhmm=_v2_cur_hhmm,
                scene_npcs=_v2_scene_npcs,
                trace_out=_v2_lore_trace, related_names=related_names, identities=lore_identities,
                scene_text=director_input or _v2_scene_blob, report=lore_report, ambiguous=ambiguous,
            )
            if lb_block:
                dynamic_parts.append(lb_block)
        self._last_lorebook_trace = list(_v2_lore_trace[:25])

        if social_map:
            dynamic_parts.append(social_map)

        rel_graph_sys = self._build_relationship_graph_anchor(
            character=character,
            sub_character=sub_character,
            lorebooks=(lorebooks if settings.get("enable_lorebook", True) else []),
            memories=(_v2_active_memories if settings.get("enable_long_term_memory", True) else []),
            persistent_cmds=persistent_director_cmds,
            active_cmds=_preview_cur_cmds,
            persona=persona,
            char_name=char_name,
            user_name=user_name,
            is_tr=is_tr,
            max_items=12,
            max_chars=1300,
        )
        mem_block = rb_block = ""
        has_rel_graph_block = False
        if rel_graph_sys and (rel_graph_sys.count("\n") >= 1 or lorebooks or persistent_director_cmds or _preview_cur_cmds):
            kin_pair = "'anne'/'baba'/'kızım'/'oğlum'" if is_tr else "'mom'/'dad'/'son'/'daughter'"
            has_rel_graph_block = True
            dynamic_parts.append(
                "### RELATIONSHIP, KINSHIP & STRICT ADDRESS-FORM MAP (NEVER CONFUSE — FAKE FAMILY ADDRESS FORBIDDEN!)\n"
                f"Rule: ONLY characters with an actual defined parent/child bond may call each other {kin_pair}. "
                f"A mother's boyfriend/partner or a stranger NEVER calls her child 'kızım'/'oğlum'; a non-child (e.g. neighbor/friend) NEVER calls someone 'anne'/'baba' — use their name or polite distance!\n"
                + rel_graph_sys
            )

        if settings.get("enable_long_term_memory", True) and (_v2_active_memories or rolling_summary):
            recent_for_mem = "\n".join(
                [str(m.get("content") or "") for m in (history_messages or [])[-10:]]
                + [str(user_message or ""), current_img_desc]
            )
            mem_block = self._format_memory_prompt(_v2_active_memories, rolling_summary, recent_for_mem, char_name, user_name)
            if mem_block:
                dynamic_parts.append(mem_block)

        user_settings_store = (self._get_store().get("user_settings") or {})
        use_inline_mem = bool(
            mode in ("normal", "continue", "regenerate")
            and settings.get("enable_long_term_memory", True)
            and settings.get("auto_memory_extract", True)
            and user_settings_store.get("auto_memory_enabled", True)
        )
        if use_inline_mem:
            mem_lang = "in natural 3rd-person TURKISH" if is_tr else "in concise 3rd-person English"
            sys_parts.append(
                "### AUTOMATIC MEMORY CAPTURE (<memory_add> — HIDDEN FROM USER, EXEMPT FROM TURKISH-ONLY RULE)\n"
                "If a concrete future-relevant fact happened this turn (new character/kinship bond, secret/confession, promise/agreement, spare key/gift/money, fight/reconciliation, move, breakup, engagement, pregnancy, injury), "
                f"append at the very end (`text` written {mem_lang}):\n"
                "<memory_add>[{\"text\": \"<concise 3rd-person fact — WHO did WHAT>\", \"owners\": [\"" + user_name + "\", \"<NPC>\"]}]</memory_add>\n"
                "- On introduction, include the full NPC name, established traits, voice, role and relationships. "
                "Use only facts established in this scene. List only actual witnesses as owners. Omit small talk."
            )

        if use_rb:
            rb_block = self._format_rulebook_prompt(
                rulebook_norm,
                rb_prompt_snap,
                char_name,
                user_name,
                auto_update=rb_auto_upd,
            )
            if rb_block:
                dynamic_parts.append(rb_block)

        if scene_context:
            dynamic_parts.append(scene_context)
        if everyday:
            sys_parts.append(CharacterPsychEngine.AGE_GUIDANCE)
        if _v2_scene_npcs:
            dynamic_parts.append(CharacterPsychEngine.CHOICE_GUIDANCE)
        # Keep system_prompt strictly static across turns so KoboldCpp SmartCache & provider KV caches hit 100% of history!
        system_prompt = "\n\n".join(p for p in sys_parts if p.strip())
        dynamic_context = "\n\n".join(p for p in dynamic_parts if p.strip())

        def _prefix_user_msg(txt: str) -> str:
            t = (txt or "").strip()
            if not t or not user_name:
                return t
            # Never prefix pure ***...*** narrator story-flow transitions as "{user_name}: ***...***"
            if re.match(r"^\*\*\*.+?\*\*\*$", t, re.S) and "\n" not in t:
                return t
            if t.startswith("***"):
                return t
            if re.match(r"^\*{0,3}\s*" + re.escape(user_name) + r"\s*\*{0,3}\s*:", t, re.I):
                return t
            return f"{user_name}: {t}"

        chat_msgs = []
        active_director_cmds = []
        active_story_beats = []
        active_has_image = False
        hist_list = history_messages or []
        for idx_h, m in enumerate(hist_list):
            if not isinstance(m, dict):
                continue
            content = self._replace_vars(m.get("content") or "", char_name, user_name).strip()
            m_img_url = str(m.get("image_url") or "").strip()
            m_img_desc = str(m.get("image_description") or "").strip()
            if not content and not m_img_url and not m_img_desc:
                continue
            role = "assistant" if m.get("role") in ("bot", "assistant") else "user"
            is_regen_target = (idx_h == len(hist_list) - 1 and mode == "regenerate")
            if role == "user":
                ic_txt, h_cmds, h_beats = self._extract_director_commands(content)
                # If regenerating from a history turn that had /cmd or ***...***, honor them cleanly!
                if is_regen_target and h_cmds:
                    active_director_cmds.extend(h_cmds)
                if is_regen_target and h_beats:
                    active_story_beats.extend(h_beats)
                content = ic_txt
                if not content and h_cmds:
                    content = "(Yönetmen emriyle sahneye devam)" if is_tr else "(Continue the scene following Director Mode)"
                if not content and (m_img_url or m_img_desc):
                    content = "(Bir görsel gösterdi)" if is_tr else "(Shared an image)"
                if mode != "autopilot" and content and not (not ic_txt and h_cmds):
                    content = _prefix_user_msg(content)
                if m_img_url and not m_img_desc and is_regen_target:
                    m_img_desc = self.get_or_analyze_chat_image(m_img_url, language=("tr" if is_tr else "en"))
                if m_img_desc:
                    img_tag = (
                        f"[SOHBETE EKLENEN GÖRSEL — SAHNEDE GÖRÜLEN DETAYLAR: {m_img_desc}]"
                        if is_tr
                        else f"[ATTACHED IMAGE IN SCENE — VISUAL DETAILS: {m_img_desc}]"
                    )
                    content = f"{content}\n\n{img_tag}" if content else img_tag
                if is_regen_target and (m_img_url or m_img_desc):
                    active_has_image = True
                    h_data_url = self._encode_image_data_url(m_img_url) if (m_img_url and model_meta and model_meta.get("vision")) else None
                    if h_data_url:
                        chat_msgs.append({
                            "role": "user",
                            "content": [
                                {"type": "text", "text": content or f"{user_name}: (görsel ekledi)"},
                                {"type": "image_url", "image_url": {"url": h_data_url}},
                            ],
                        })
                        continue
            if content:
                chat_msgs.append({"role": role, "content": content})

        if mode == "normal" and (user_message or image_key):
            raw_u = self._replace_vars(user_message or "", char_name, user_name).strip()
            ic_u, u_cmds, u_beats = self._extract_director_commands(raw_u)
            if u_cmds:
                active_director_cmds.extend(u_cmds)
            if u_beats:
                active_story_beats.extend(u_beats)
            if ic_u:
                u_text = _prefix_user_msg(ic_u)
            elif image_key:
                u_text = f"{user_name}: (Bir görsel paylaştı)" if is_tr else f"{user_name}: (Shared an image)"
            elif u_cmds:
                u_text = "(Yönetmen emriyle sahneye devam)" if is_tr else "(Continue the scene following Director Mode)"
            else:
                u_text = "(Sahneye devam et)" if is_tr else "(Continue the scene)"
            if image_key:
                active_has_image = True
                if current_img_desc:
                    img_tag = (
                        f"[SOHBETE EKLENEN GÖRSEL — SAHNEDE GÖRÜLEN DETAYLAR: {current_img_desc}]"
                        if is_tr
                        else f"[ATTACHED IMAGE IN SCENE — VISUAL DETAILS: {current_img_desc}]"
                    )
                    u_text = f"{u_text}\n\n{img_tag}"
                else:
                    fallback_tag = (
                        "[SOHBETE BİR GÖRSEL EKLENDİ — Kullanıcının mesajına ve bağlama uygun şekilde sahneye dahil et]"
                        if is_tr
                        else "[USER ATTACHED AN IMAGE — Integrate it naturally with the user's message and scene]"
                    )
                    u_text = f"{u_text}\n\n{fallback_tag}"
            img_data_url = self._encode_image_data_url(image_key) if (image_key and model_meta and model_meta.get("vision")) else None
            if img_data_url:
                chat_msgs.append({
                    "role": "user",
                    "content": [
                        {"type": "text", "text": u_text},
                        {"type": "image_url", "image_url": {"url": img_data_url}},
                    ],
                })
            else:
                chat_msgs.append({"role": "user", "content": u_text})
        prev_assistant_text = ""
        recent_assistant_texts = []
        pending_turn = ""
        # Always collect the last 4 assistant turns across ALL modes (normal, continue, regenerate) for anti-loop & phrase blacklist!
        for _cm in reversed(chat_msgs):
            if _cm.get("role") == "assistant" and isinstance(_cm.get("content"), str) and _cm["content"].strip():
                recent_assistant_texts.append(_cm["content"].strip())
                if len(recent_assistant_texts) >= 4:
                    break
        recent_assistant_texts.reverse()
        prev_assistant_text = recent_assistant_texts[-1] if recent_assistant_texts else ""
        if mode == "continue":
            # Anchor the last real turn only once. Older commands are history, not new events.
            last_player = next((i for i in range(len(hist_list) - 1, -1, -1)
                                if isinstance(hist_list[i], dict) and hist_list[i].get("role") == "user"), None)
            if last_player is not None:
                turns_since = sum(1 for row in hist_list[last_player + 1:]
                                  if isinstance(row, dict) and row.get("role") in ("bot", "assistant"))
                if turns_since <= 1:
                    prior = self._replace_vars(hist_list[last_player].get("content") or "", char_name, user_name)
                    pending_turn = self._extract_director_commands(prior)[0].strip()[-320:]
            nudge = (
                f"[DEVAM ET — NPC TURU] {user_name} yeni bir eylem yapmadı. Sonucun kaldığı yerden ilerle."
                if is_tr else f"[CONTINUE — NPC TURN] No new action by {user_name}. Proceed from the last outcome."
            )
            if pending_turn:
                nudge += ("\nÖnceki oyuncu hamlesi (yeniden yaşatma): " if is_tr else "\nPrior turn (do not replay): ") + pending_turn
            chat_msgs.append({"role": "user", "content": nudge})
        elif mode == "autopilot":
            nudge = (
                f"Now write the next short, natural in-character reply as {user_name} in 100% natural Turkish."
                if is_tr
                else f"Now write the next short, natural in-character reply as {user_name}."
            )
            chat_msgs.append({"role": "user", "content": nudge})

        if not chat_msgs or all(m["role"] == "assistant" for m in chat_msgs):
            chat_msgs.append({"role": "user", "content": "Continue the story in 100% natural Turkish." if is_tr else "Continue."})

        # Apply user's exact target token limit (+ 160-token reserve strictly for invisible <rulebook_update> / <memory_add> JSON tags so tags NEVER truncate!)
        base_toks = min(user_target_toks, eff_target_toks + 140) if mode == "continue" else user_target_toks
        max_toks = base_toks
        if (use_rb and rb_auto_upd) or use_inline_mem:
            tag_reserve = 80 if (active_prov == "colab" and user_target_toks <= 500) else 160
            prov_cap = 1024 if active_prov == "aihorde" else 8192
            max_toks = min(prov_cap, base_toks + tag_reserve, max(256, ctx_limit // 2))

        char_budget = max(4000, int((ctx_limit - max_toks - 128) * 3.2))
        sys_chars = len(system_prompt) + (len(dynamic_context) + 2 if dynamic_context else 0)
        rem_budget = max(2400, char_budget - sys_chars)

        # Guarantee up to `history_window_messages` (default 32) recent active-chat messages in context!
        # Trim in chunks of 6 so KV prefix cache stays warm across 5 of every 6 turns.
        win_n = max(8, min(64, int(settings.get("history_window_messages") or 32)))
        chunk = 6
        if len(chat_msgs) > win_n + chunk:
            drop_n = ((len(chat_msgs) - win_n) // chunk) * chunk
            window_msgs = list(chat_msgs[drop_n:])
            aged_out_count = drop_n
        else:
            window_msgs = list(chat_msgs)
            aged_out_count = 0

        total_win_chars = sum(len(m["content"]) if isinstance(m.get("content"), str) else 400 for m in window_msgs)
        if total_win_chars <= rem_budget:
            kept = window_msgs
            extra_dropped = 0
        else:
            # Keep the most recent 16 messages verbatim, and gently condense older turns (17..32) before dropping any!
            verbatim_tail_n = min(16, len(window_msgs))
            head_part = window_msgs[:-verbatim_tail_n] if verbatim_tail_n < len(window_msgs) else []
            tail_part = window_msgs[-verbatim_tail_n:]
            tail_used = sum(len(m["content"]) if isinstance(m.get("content"), str) else 400 for m in tail_part)
            head_budget = rem_budget - tail_used

            if head_part and head_budget >= 600:
                per_head_cap = max(240, min(650, head_budget // max(1, len(head_part))))
                kept_head = []
                h_used = 0
                for m in reversed(head_part):
                    mc = copy.deepcopy(m)
                    if isinstance(mc.get("content"), str) and len(mc["content"]) > per_head_cap:
                        mc["content"] = mc["content"][: per_head_cap - 1].rstrip() + "…"
                    clen = len(mc["content"]) if isinstance(mc.get("content"), str) else 300
                    if kept_head and h_used + clen > head_budget:
                        break
                    kept_head.append(mc)
                    h_used += clen
                kept_head.reverse()
                kept = kept_head + tail_part
                extra_dropped = len(head_part) - len(kept_head)
            else:
                kept = []
                used = 0
                for m in reversed(window_msgs):
                    c = m["content"]
                    clen = len(c) if isinstance(c, str) else 400
                    if kept and used + clen > rem_budget:
                        break
                    kept.append(m)
                    used += clen
                kept.reverse()
                extra_dropped = len(window_msgs) - len(kept)

        dropped_count = max(0, aged_out_count + extra_dropped)
        trimmed_history = list((history_messages or [])[:dropped_count]) if dropped_count > 0 else []

        if mode == "continue" and kept and prev_assistant_text and not any(m["role"] == "assistant" for m in kept):
            # The synthetic nudge may be the only retained turn in a very small context.
            tail = self._extract_last_sentences(prev_assistant_text, max_chars=360)
            if tail:
                kept.insert(0, {"role": "assistant", "content": tail})

        if mode != "continue" and chat_msgs and kept and chat_msgs[0] is not kept[0] and chat_msgs[0]["role"] == "assistant":
            g_len = len(chat_msgs[0]["content"]) if isinstance(chat_msgs[0]["content"], str) else 0
            if g_len < rem_budget // 3:
                kept.insert(0, chat_msgs[0])

        # Depth-0 Razor-Sharp Mandate Lock + Gemma-4 SWA Recency Layout + High-Impact Event Spotlight + Overused Phrase Blacklist
        high_impact_event = (
            self._detect_high_impact_user_event(director_input, user_name=user_name)
            if mode in ("normal", "regenerate") and director_input
            else {}
        )
        overused_phrases = (
            self._extract_overused_phrases(recent_assistant_texts, max_items=6)
            if mode != "autopilot" and recent_assistant_texts
            else []
        )
        d0_rflags = {}
        fmt_strict = strict_tr = False
        if mode != "autopilot" and kept and kept[-1].get("role") == "user":
            d0_rflags, d0_custom_rule_objs = self._resolve_rule_flags(settings, active_prov, model_id)
            fmt_strict = ((settings.get("rp_formatting_mode") or "spicychat_strict") == "spicychat_strict") and d0_rflags.get("rule-format-marks", True)
            depth0_lock = bool(settings.get("rp_depth0_lock", True))
            is_cont_mode = (mode == "continue")
            ooc_note = ""
            _custom_d0_rules = [
                self._replace_vars(str(_rr.get("text") or "").strip(), char_name, user_name)[:220]
                for _rr in d0_custom_rule_objs
                if str(_rr.get("text") or "").strip()
            ]

            scene_tail = "\n".join(
                [str(m.get("content") or "") for m in kept[-8:] if isinstance(m.get("content"), str)]
                + [str(user_message or ""), prev_assistant_text[:400]]
            )
            rb_d0_block = (
                self._build_rulebook_depth0_block(
                    rulebook_norm, rb_prompt_snap, char_name, user_name,
                    auto_update=rb_auto_upd, is_tr=is_tr, is_continuation=is_cont_mode,
                )
                if use_rb
                else ""
            )
            mem_d0_block = (
                self._build_memory_depth0_anchor(
                    memories=_v2_active_memories,
                    rolling_summary=rolling_summary,
                    recent_text=scene_tail,
                    char_name=char_name,
                    user_name=user_name,
                    is_tr=is_tr,
                )
                if settings.get("enable_long_term_memory", True)
                else ""
            )
            char_anchor = self._build_active_character_anchor(
                character=character,
                sub_character=sub_character,
                lorebooks=(lorebooks if settings.get("enable_lorebook", True) else []),
                recent_scene_text=scene_tail,
                char_name=char_name,
                user_name=user_name,
                is_simulator=is_simulator,
                memories=_v2_active_memories,
                compact=is_cont_mode,
                is_tr=False,
                director_cmds=(persistent_director_cmds + active_director_cmds), ambiguous=ambiguous,
            )
            user_anchor = self._build_user_appearance_anchor(
                persona=persona,
                user_name=user_name,
                char_name=char_name,
                max_len=(460 if is_cont_mode else 820),
                is_tr=False,
            )
            rel_d0_block = (
                self._build_relationship_graph_anchor(
                    character=character,
                    sub_character=sub_character,
                    lorebooks=(lorebooks if settings.get("enable_lorebook", True) else []),
                    memories=_v2_active_memories,
                    persistent_cmds=persistent_director_cmds,
                    active_cmds=active_director_cmds,
                    persona=persona,
                    char_name=char_name,
                    user_name=user_name,
                    is_tr=False,
                    max_items=(5 if is_cont_mode else 8),
                    max_chars=(450 if is_cont_mode else 720),
                )
                if (is_simulator or lorebooks or persistent_director_cmds or active_director_cmds)
                else ""
            )
            if rel_d0_block and not (rel_d0_block.count("\n") >= 1 or lorebooks or persistent_director_cmds or active_director_cmds):
                rel_d0_block = ""

            # System and recency directives share the same target and content scope.
            dial_ratio_v = settings.get("rp_dialogue_ratio") or "dialogue_heavy"
            content_v = settings.get("rp_content_mode") or "uncensored_nsfw"
            strict_tr = is_tr and settings["rp_turkish_strict"] and d0_rflags.get("rule-pure-turkish", True)

            focus_text = director_input or prev_assistant_text

            def focus_order(npc):
                _, entry = CharacterPsychEngine.get_character_entry(psych_state, npc)
                changed = (entry or {}).get("manual_axes") or {}
                recent = max((v for v in changed.values() if isinstance(v, (int,float))), default=0)
                return (CharacterPsychEngine._name_in_text(npc, focus_text), recent)

            actors = sorted(_v2_scene_npcs, key=focus_order, reverse=True)
            _v2_psych_blk = CharacterPsychEngine.format_prompt_block(
                psych_state, active_npcs=actors, only_active=True, is_tr=is_tr, everyday=everyday,
                max_chars=min(2000, max(440, 330 * len(actors))),
            )
            psych_note = "- LIVE NPC CHOICES (private; use in decisions, actions and speech):\n" + _v2_psych_blk

            if depth0_lock:
                lock_lines = []
                # Skip blocks already placed right above inside `dynamic_context` to avoid duplicating ~1K tokens every turn.
                if rb_d0_block and not rb_block:
                    lock_lines.append(rb_d0_block)
                if phone_context:
                    lock_lines.append(f"- LIVE PHONE STATE (respect privacy):\n{phone_context}")
                if _v2_psych_blk:
                    lock_lines.append(psych_note)
                if mem_d0_block and not mem_block:
                    lock_lines.append(mem_d0_block[:750])
                if rel_d0_block and not has_rel_graph_block:
                    lock_lines.append("- KINSHIP LOCK (NO FAKE ANNE/BABA/KIZIM/OĞLUM): " + " | ".join(ln.lstrip("- ").strip() for ln in rel_d0_block.splitlines()[:5])[:340])
                if settings.get("custom_system_prompt"):
                    csp_d0 = self._replace_vars(str(settings["custom_system_prompt"]).strip(), char_name, user_name)[:320]
                    if csp_d0:
                        lock_lines.append(f"- CUSTOM SYSTEM ORDER: {csp_d0}")
                for cr_txt in _custom_d0_rules[:4]:
                    lock_lines.append(f"- USER CUSTOM RULE: {cr_txt[:180]}")
                if active_has_image and d0_rflags.get("rule-chat-image-vision", True):
                    lock_lines.append("- IMAGE ATTACHED: Weave concrete image details naturally into scene.")
                hdr_d0 = "ACTIVE SCENE CONTEXT & CANON (INTERNAL — DO NOT ECHO)"
                ooc_note = f"[{hdr_d0}:\n" + "\n".join(lock_lines) + "\n]" if lock_lines else ""
            else:
                mini_lines = []
                if rb_d0_block and not rb_block:
                    mini_lines.append(rb_d0_block)
                if phone_context:
                    mini_lines.append(f"- LIVE PHONE STATE:\n{phone_context}")
                if _v2_psych_blk:
                    mini_lines.append(psych_note)
                if mem_d0_block and not mem_block:
                    mini_lines.append(mem_d0_block[:650])
                if active_has_image:
                    mini_lines.append("- IMAGE ATTACHED: Integrate concrete visual details naturally.")
                if mini_lines:
                    ooc_note = "[ACTIVE SCENE CANON:\n" + "\n".join(mini_lines) + "\n]"

            if not everyday and char_anchor and not (is_simulator and not _v2_scene_npcs):
                ooc_note += "\n[NPC card reference, not proof of presence]\n" + char_anchor[:440]
            if not everyday and user_anchor:
                ooc_note += "\n[Player profile, never act for them]\n" + user_anchor[:260]
            if everyday:
                ooc_note += "\n" + CharacterPsychEngine.AGE_GUIDANCE
            if lore_identities:
                ooc_note += ("\n[LOREBOOK IDENTITIES — reference only, not presence or shared knowledge. "
                             "Apply explicit /cmd corrections.]\n" + "\n".join(lore_identities))
            if world_state:
                world_line = WorldStateEngine.format_prompt_line(world_state)
                if not world_line:
                    world_line = " | ".join(str(world_state[k]) for k in ("location", "weather") if world_state.get(k))
                if world_line:
                    ooc_note += "\n[WORLD STATE (use live Rulebook changes first)] " + world_line

            # Keep heavy formatting/template/style rules ABOVE the user's live action so the user's exact words
            # stay right next to token 0 (never buried behind a 2K-char rule wall — fixes off-topic replies!).
            def _tr_genitive(raw_n: str) -> str:
                s = (raw_n or "").strip()
                if not s:
                    return ""
                low_s = s.replace("İ", "i").replace("I", "ı").lower()
                vs = [ch for ch in low_s if ch in "aıoueiöü"]
                lv = vs[-1] if vs else "a"
                buf = "n" if low_s[-1] in "aıoueiöü" else ""
                suf = {"a": "ın", "ı": "ın", "o": "un", "u": "un", "e": "in", "i": "in", "ö": "ün", "ü": "ün"}[lv]
                return f"{s}'{buf}{suf}"

            user_gen_tr = _tr_genitive(user_name)
            style_lines = []
            recency_lines = []
            if not is_cont_mode:
                if high_impact_event and d0_rflags.get("rule-reactive-world-anti-loop", True):
                    if is_tr:
                        event_name = {
                            "police_emergency": "acil yardım çağrısına",
                            "weapon_violence": "fiziksel tehlikeye",
                            "escape_help": "kaçışa veya yardım isteğine",
                            "evidence_exposure": "kayıt ya da kanıtın ortaya çıkmasına",
                        }[high_impact_event["kind"]]
                        recency_lines.append(f"- Önce {event_name} tepki ver. Olayı görmezden gelip eski konuya dönme.")
                    else:
                        recency_lines.append(f"- {high_impact_event['directive_en']}")
                elif is_tr:
                    recency_lines.append(
                        f"- ÖNCE {user_gen_tr} yukarıdaki son mesajındaki söz, eylem ve sorulara doğrudan yanıt ver; "
                        "konuyu değiştirme, alakasız sahneye veya eski mesaja kayma, yaşanmamış geçmiş uydurma."
                    )
                else:
                    recency_lines.append(
                        f"- React FIRST and directly to the concrete words, actions, and questions in {user_name}'s turn above. "
                        "Do not change the subject or invent history."
                    )
            if overused_phrases:
                if is_tr:
                    recency_lines.append("- Tekrarlama: " + ", ".join(overused_phrases))
                else:
                    recency_lines.append("- BANNED OVERUSED PHRASES/GESTURES: " + ", ".join(overused_phrases))
            if active_story_beats:
                if is_tr:
                    recency_lines.append("- Yeni zaman veya mekândan doğrudan devam et: " + " | ".join(active_story_beats))
                else:
                    recency_lines.append("- Continue from this new time or place: " + " | ".join(active_story_beats))
            if active_director_cmds:
                if is_tr:
                    recency_lines.append("- Gizli yönetmen emri (NPC duymaz, sahneye sessizce uygula): " + " | ".join(active_director_cmds))
                else:
                    recency_lines.append("- Apply silently as director facts, never heard by NPCs: " + " | ".join(active_director_cmds))
            # Live clock & time-of-day anchor right beside token 0 (prevents saying "sabah" at 22:03!)
            # Skip stale ZAMAN/KONUM lock when this very turn contains an explicit ***...*** transition.
            _has_scene_transition = bool(active_story_beats)
            _live_hhmm = ""
            if isinstance(rb_prompt_snap, dict) and isinstance(rb_prompt_snap.get("clock"), dict):
                _at_p = str(rb_prompt_snap["clock"].get("at") or "")
                if "T" in _at_p:
                    _live_hhmm = _at_p.split("T", 1)[1][:5]
            if not _live_hhmm:
                _live_hhmm = _v2_cur_hhmm
            _m_hm = re.match(r"^(\d{1,2}):(\d{2})$", _live_hhmm or "")
            if _m_hm and not _has_scene_transition:
                _hr = int(_m_hm.group(1))
                if 5 <= _hr < 12:
                    _tod_tr, _tod_en, _wrong_tr = "sabah", "morning", "gece/akşam"
                elif 12 <= _hr < 18:
                    _tod_tr, _tod_en, _wrong_tr = "öğleden sonra", "afternoon", "gece"
                elif 18 <= _hr < 22:
                    _tod_tr, _tod_en, _wrong_tr = "akşam", "evening", "sabah"
                else:
                    _tod_tr, _tod_en, _wrong_tr = "gece", "night", "sabah/gündüz"
                if is_tr:
                    recency_lines.append(f"- ZAMAN: {_live_hhmm} ({_tod_tr}) — ışığı ve sözleri {_tod_tr} vaktine uydur, {_wrong_tr} deme.")
                else:
                    recency_lines.append(f"- TIME: {_live_hhmm} ({_tod_en}) — keep lighting and dialogue consistent with {_tod_en}.")
            if _v2_cur_loc and not _has_scene_transition:
                if is_tr:
                    recency_lines.append(f"- KONUM: {_v2_cur_loc} — sahne burada; {_user_first or user_name} gitmedikçe oda/mekân değiştirme.")
                else:
                    recency_lines.append(f"- LOCATION: {_v2_cur_loc} — keep scene here unless {_user_first or user_name} moves.")
            if is_tr:
                if is_cont_mode:
                    recency_lines.append(
                        "- Sahnedeki NPC kendi kararını şimdi uygulasın. Yarım kalan işi bir adım ilerlet; "
                        "sadece bakma, bekleme veya aynı soruyu yineleme. Yeni kişi uydurma.")
                recency_lines.append(
                    f"- {user_name} adına konuşma/eylem yazma. Biçim: *anlatım* ve `İsim: \"...\"`, doğal Türkçe."
                )
                if not is_cont_mode and settings.get("rp_no_rushing", True):
                    style_lines.append(
                        "- Sözlü bir tartışmada karşılık vermek de bir hamledir. Sahne gerektirmedikçe "
                        "kavga çıkarma, kişileri ortamdan uzaklaştırma veya konuşmayı bitirme.")
            else:
                recency_lines.append(
                    f"- Never act for {user_name} or undo completed actions. Resolve open requests now by acting or "
                    "declining in character with a consequence.")
            if depth0_lock:
                if content_v == "uncensored_nsfw" and d0_rflags.get("rule-uncensored-nsfw", True):
                    style_lines.append("- " + self._adult_register(is_tr))
                elif content_v == "sfw":
                    style_lines.append("- Yalnızca genel izleyiciye uygun (SFW) yaz." if is_tr else "- Strictly SFW.")
                elif content_v == "mature_drama":
                    style_lines.append("- Yetişkin draması, grafik cinsellik yok." if is_tr else "- Mature drama, no graphic intimacy.")
                if fmt_strict:
                    if is_tr:
                        if silent:
                            style_lines.append('- BİÇİM (ZORUNLU): Tüm anlatım *tek yıldız* içinde olsun; bu tur replik yazma.')
                        else:
                            _spk_ex_tail = f" (ör. {_ex_speaker_hint})" if _ex_speaker_hint else ""
                            style_lines.append(
                                '- BİÇİM & KONUŞMACI ADI (ZORUNLU): *Anlatım* ayrı satırda olsun. '
                                f'Her repliği yeni satırda gerçek konuşmacının adıyla yaz. Biçim `İsim: "..."`{_spk_ex_tail}. '
                                'İsimsiz `"..."` replik YASAK. Aynı kişi tekrar konuşsa bile adını yaz. Grup adını kullanma.'
                            )
                            if len(_ex_speaker_names) >= 2:
                                _n1, _n2 = _ex_speaker_names[0], _ex_speaker_names[1]
                                style_lines.append(
                                    "- PARAGRAF DÜZENİ (HER BLOK ARASINDA BOŞ SATIR):\n"
                                    f"  *<{_n1} için 2-3 cümle canlı üçüncü kişi anlatım>*\n\n"
                                    f'  {_n1}: "..."\n\n'
                                    f"  *<{_n2}'in tepkisi — 2-3 cümle>*\n\n"
                                    f'  {_n2}: "..."'
                                )
                                style_lines.append(
                                    "- Aynı karakterin peş peşe 5-6 kısa satır konuşması yerine sahnedeki kişileri konuştur. "
                                    '"Aşağıdaki düşünce akışı..." gibi meta başlıklar yazma; iç düşünceyi tırnak içine alma.'
                                )
                            else:
                                style_lines.append(
                                    '- *Anlatım* ve replik blokları arasında boş satır bırak. '
                                    '"Aşağıdaki düşünce akışı..." gibi meta başlıklar yazma; iç düşünceyi tırnak içine alma.'
                                )
                    else:
                        _en_spk_ex = _ex_speaker_hint or f'`{_recency_spk_ex}: "Come here."`'
                        style_lines.append(
                            f'- *narration* & "speech" (start EVERY spoken line with `Name: "..."`, e.g. {_en_spk_ex}; no name on *narration*)'
                        )
                if _v2_psych_blk:
                    if everyday:
                        style_lines.append("- Tepkiler yaşa uygun olsun. Puanları yazmadan karakterin kararını göster."
                                           if is_tr else "- Keep all interactions age-appropriate. Show the NPC's decision without naming scores.")
                    elif is_tr:
                        style_lines.append("- PSİKOLOJİ & LİBİDO UYUMU: Karakterlerin psikoloji ve libido durumlarını tavır, tepki ve sınırlarına doğalca yansıt; sayısal değerleri metne yazma.")
                    else:
                        style_lines.append("- PSİKOLOJİ & LİBİDO UYUMU: Reflect cues in choices and boundaries. Never print axis values.")
                if is_tr:
                    style_lines.append("- " + self._director_cues(settings))
                style_lines.append("- " + self._ratio_instruction("silent" if silent else dial_ratio_v, is_tr))
                style_lines.append("- " + self._build_length_directive(eff_target_toks, is_tr, use_rb and rb_auto_upd, dial_ratio_v))
                if strict_tr:
                    style_lines.append(
                        "- DİL (KESİN): Yalnızca doğal İstanbul Türkçesiyle yaz. Çeviri kalıplarından kaçın. "
                        "Kişi, iyelik ve hâl eklerini denetle. Aynı hareketi iki kez anlatma. Adları doğru yaz.")
            style_preface = (
                ("[SAHNE DÜZENİ & BİÇİM:\n" if is_tr else "[SCENE FORMAT & STYLE:\n")
                + "\n".join(style_lines) + "\n]"
                if style_lines else ""
            )
            recency_tail = "\n\n[IMMEDIATE REACTION LOCK — BU TUR KİLİDİ:\n" + "\n".join(recency_lines) + "\n]"

            if dynamic_context or ooc_note or style_preface or recency_tail:
                last_u = copy.deepcopy(kept[-1])
                def _wrap_user_text(orig_txt: str) -> str:
                    ctx_top = "\n\n".join(b for b in (dynamic_context, ooc_note, style_preface) if b)
                    if is_cont_mode:
                        return (ctx_top + "\n\n" if ctx_top else "") + orig_txt + recency_tail
                    # KV-Cache + Direct-Attention Optimization: static system + history above;
                    # dynamic canon + style rules right above the live turn; razor-sharp compact reaction lock right below!
                    hdr_live = (
                        f">>> {user_name} — SON HAMLE (DOĞRUDAN BUNA TEPKİ VER):\n"
                        if is_tr
                        else f">>> {user_name}'S LIVE ACTION / WORDS RIGHT NOW (PRIMARY FOCUS — MUST REACT DIRECTLY TO THIS):\n"
                    )
                    prefix_blk = (ctx_top + "\n\n" + hdr_live) if ctx_top else ""
                    return prefix_blk + orig_txt + recency_tail

                if isinstance(last_u.get("content"), str):
                    last_u["content"] = _wrap_user_text(last_u["content"])
                elif isinstance(last_u.get("content"), list):
                    for part in last_u["content"]:
                        if isinstance(part, dict) and part.get("type") == "text":
                            part["text"] = _wrap_user_text(str(part.get("text") or ""))
                            break
                kept[-1] = last_u
        elif dynamic_context and kept:
            last_u = copy.deepcopy(kept[-1])
            if isinstance(last_u.get("content"), str):
                last_u["content"] = dynamic_context + "\n\n" + last_u["content"]
            elif isinstance(last_u.get("content"), list):
                for part in last_u["content"]:
                    if isinstance(part, dict) and part.get("type") == "text":
                        part["text"] = dynamic_context + "\n\n" + str(part.get("text") or "")
                        break
            kept[-1] = last_u

        hide_think = bool(settings.get("hide_thinking", True))
        final_messages = self._apply_no_think_prefill(
            [{"role": "system", "content": system_prompt}] + kept,
            model_id,
            model_meta,
            hide_thinking=hide_think,
        )

        temp = float(settings.get("temperature") if settings.get("temperature") is not None else 0.78)
        top_p = float(settings.get("top_p") if settings.get("top_p") is not None else 0.9)
        top_k = int(settings.get("top_k") if settings.get("top_k") is not None else 40)
        rep_pen = float(settings.get("repeat_penalty", 1.06))
        base_dry_boost = 0.0

        # Respect the selected sampling settings on the first draft in every story mode.
        if mode in ("regenerate", "continue"):
            base_dry_boost = 0.15
        elif mode == "autopilot":
            max_toks = min(max_toks, 180)

        stop_seqs = []
        if mode != "autopilot" and _user_aliases:
            # Prioritize highest-frequency patterns so providers slicing stop_sequences[:4] catch "Anya:", "Anya Petrova:", "**Anya:", and "Anya :".
            _ordered_aliases = list(dict.fromkeys(
                ([_user_first] if _user_first and _user_first in _user_aliases else []) + _user_aliases
            ))
            for _ua in _ordered_aliases:
                stop_seqs.append(f"\n{_ua}:")
            for _ua in _ordered_aliases[:1]:
                if len(_ordered_aliases) > 1:
                    stop_seqs.append(f"\n**{_ua}:")
                    stop_seqs.append(f"\n{_ua} :")
            for _ua in _ordered_aliases:
                stop_seqs.append(f"\n**{_ua}:")
            for _ua in _ordered_aliases:
                stop_seqs.append(f"\n{_ua} :")
            for _ua in _ordered_aliases:
                stop_seqs.append(f"\n*{_ua}:")
            stop_seqs = list(dict.fromkeys(stop_seqs))

        def _accepted(result, prov_used=None, fallback_from="", fallback_reason=""):
            # Keep sampling tied to the accepted draft, even if a later repair is discarded.
            usage = dict(result.get("usage") or {})
            eff_p = prov_used or active_prov
            if eff_p == "aihorde":
                usage.update(kudos=result.get("kudos"), worker=result.get("worker_name"))
            usage["_sampling"] = result.get("sampling") or {}
            usage["_provider"] = eff_p
            if fallback_from:
                usage["_fallback_from"] = fallback_from
                usage["_fallback_reason"] = fallback_reason[:160]
            return True, result.get("content") or "", usage, result.get("model") or model_id, ""

        def _is_failover_eligible_error(msg: str) -> bool:
            low = str(msg or "").lower()
            if not low:
                return False
            return any(k in low for k in (
                "timeout", "timed out", "zaman asim", "zaman aşım",
                "403", "429", "500", "502", "503", "504",
                "rate limit", "quota", "limit", "credits", "kredi",
                "connection", "baglan", "bağlan", "refused", "reset",
                "unreachable", "offline", "tunnel", "tünel", "cloudflare",
                "bad gateway", "service unavailable", "gateway", "network", "dns",
                "eof", "ssl", "no workers", "kapali", "kapalı",
            ))

        def _is_prov_configured(pk: str) -> bool:
            if pk == "colab" and self.colab is not None:
                return bool((self.colab.get_settings() or {}).get("base_url"))
            if pk == "custom_local" and self.custom_local is not None:
                return bool((self.custom_local.get_settings() or {}).get("base_url"))
            if pk == "openrouter" and self.openrouter is not None:
                return bool((self.openrouter.get_settings() or {}).get("api_key"))
            if pk == "nvidia" and self.nvidia is not None:
                return bool((self.nvidia.get_settings() or {}).get("api_key"))
            if pk == "groq" and self.groq is not None:
                return bool((self.groq.get_settings() or {}).get("api_key"))
            if pk == "oneai" and self.oneai is not None:
                return bool((self.oneai.get_settings() or {}).get("api_key"))
            if pk == "aihorde" and self.horde is not None:
                return True
            return False

        def _call_single_provider(pk: str, req_model: str, msg_list, use_temp, eff_dry, eff_rp):
            if pk == "custom_local" and self.custom_local is not None:
                cl_res = self.custom_local.complete_messages(
                    messages=msg_list,
                    requested_model=req_model,
                    max_tokens=max_toks,
                    temperature=use_temp,
                    top_p=top_p,
                    top_k=top_k,
                    repeat_penalty=eff_rp,
                    stop_sequences=stop_seqs[:4],
                    hide_thinking=hide_think,
                )
                if not cl_res.get("ok"):
                    return False, "", {}, cl_res.get("model") or req_model, cl_res.get("error") or "Yerel/Ozel API hatasi"
                return _accepted(cl_res, prov_used=pk)

            if pk == "colab" and self.colab is not None:
                cb_res = self.colab.complete_messages(
                    messages=msg_list,
                    requested_model=req_model,
                    max_tokens=max_toks,
                    temperature=use_temp,
                    top_p=top_p,
                    top_k=top_k,
                    repeat_penalty=eff_rp,
                    stop_sequences=stop_seqs[:4],
                    hide_thinking=hide_think,
                    dry_boost=eff_dry,
                )
                if not cb_res.get("ok"):
                    return False, "", {}, cb_res.get("model") or req_model, cb_res.get("error") or "Colab LLM hatasi"
                return _accepted(cb_res, prov_used=pk)

            if pk == "oneai" and self.oneai is not None:
                oa_res = self.oneai.complete_messages(
                    messages=msg_list,
                    requested_model=req_model,
                    max_tokens=max_toks,
                    temperature=use_temp,
                    top_p=top_p,
                    repeat_penalty=eff_rp,
                    stop_sequences=stop_seqs[:4],
                    hide_thinking=hide_think,
                )
                if not oa_res.get("ok"):
                    return False, "", {}, oa_res.get("model") or req_model, oa_res.get("error") or "One AI hatasi"
                return _accepted(oa_res, prov_used=pk)

            if pk == "nvidia" and self.nvidia is not None:
                nv_res = self.nvidia.complete_messages(
                    messages=msg_list,
                    requested_model=req_model,
                    max_tokens=max_toks,
                    temperature=use_temp,
                    top_p=top_p,
                    repeat_penalty=eff_rp,
                    stop_sequences=stop_seqs[:4],
                    hide_thinking=hide_think,
                )
                if not nv_res.get("ok"):
                    return False, "", {}, nv_res.get("model") or req_model, nv_res.get("error") or "NVIDIA hatasi"
                return _accepted(nv_res, prov_used=pk)

            if pk == "openrouter" and self.openrouter is not None:
                or_res = self.openrouter.complete_messages(
                    messages=msg_list,
                    requested_model=req_model,
                    max_tokens=max_toks,
                    temperature=use_temp,
                    top_p=top_p,
                    top_k=top_k,
                    repeat_penalty=eff_rp,
                    stop_sequences=stop_seqs[:4],
                    hide_thinking=hide_think,
                )
                if not or_res.get("ok"):
                    return False, "", {}, or_res.get("model") or req_model, or_res.get("error") or "OpenRouter hatasi"
                return _accepted(or_res, prov_used=pk)

            if pk == "groq" and self.groq is not None:
                g_res = self.groq.complete_messages(
                    messages=msg_list,
                    requested_model=req_model,
                    max_tokens=max_toks,
                    temperature=use_temp,
                    top_p=top_p,
                    repeat_penalty=eff_rp,
                    stop_sequences=stop_seqs[:4],
                    hide_thinking=hide_think,
                )
                if not g_res.get("ok"):
                    return False, "", {}, g_res.get("model") or req_model, g_res.get("error") or "Console Groq hatasi"
                return _accepted(g_res, prov_used=pk)

            if pk == "aihorde" and self.horde is not None:
                h_res = self.horde.complete_messages(
                    messages=msg_list,
                    requested_model=req_model,
                    max_tokens=max_toks,
                    temperature=use_temp,
                    top_p=top_p,
                    top_k=top_k,
                    rep_pen=eff_rp,
                    stop_sequences=stop_seqs,
                    hide_thinking=hide_think,
                )
                if not h_res.get("ok"):
                    return False, "", {}, h_res.get("model") or req_model, h_res.get("error") or "AI Horde hatasi"
                return _accepted(h_res, prov_used=pk)

            return False, "", {}, req_model, "Aktif API motoru bulunamadi."

        def _fallback_model_for(pk: str) -> str:
            br_obj = {
                "colab": self.colab,
                "custom_local": self.custom_local,
                "openrouter": self.openrouter,
                "nvidia": self.nvidia,
                "groq": self.groq,
                "oneai": self.oneai,
                "aihorde": self.horde,
            }.get(pk)
            if br_obj is None:
                return ""
            try:
                return str((br_obj.get_settings() or {}).get("selected_model") or "")
            except Exception:
                return ""

        def _run_completion(msg_list, use_temp, use_dry_boost=None):
            eff_rp = rep_pen
            eff_dry = base_dry_boost if use_dry_boost is None else use_dry_boost
            ok1, c1, u1, m1, e1 = _call_single_provider(active_prov, model_id, msg_list, use_temp, eff_dry, eff_rp)
            if ok1 or not bool(settings.get("provider_fallback_enabled", False)) or not _is_failover_eligible_error(e1):
                return ok1, c1, u1, m1, e1
            chain = [
                str(p).strip().lower()
                for p in (settings.get("provider_fallback_chain") or [])
                if str(p).strip().lower() != active_prov and _is_prov_configured(str(p).strip().lower())
            ][:2]
            if not chain:
                return ok1, c1, u1, m1, e1
            errs = [f"{active_prov}: {str(e1)[:120]}"]
            for fb_prov in chain:
                fb_model = _fallback_model_for(fb_prov)
                self._log(f"[YedekZincir] {active_prov} hatasi nedeniyle {fb_prov} ({fb_model or 'varsayilan'}) deneniyor...")
                ok_fb, c_fb, u_fb, m_fb, e_fb = _call_single_provider(fb_prov, fb_model, msg_list, use_temp, eff_dry, eff_rp)
                if ok_fb:
                    u_fb["_fallback_from"] = active_prov
                    u_fb["_fallback_reason"] = str(e1)[:140]
                    return True, c_fb, u_fb, m_fb, ""
                errs.append(f"{fb_prov}: {str(e_fb)[:120]}")
            return False, "", {}, model_id, "Tum saglayicilar basarisiz oldu -> " + " | ".join(errs)

        t0 = time.time()
        ok_req, raw_content, usage, used_model_id, err_msg = _run_completion(final_messages, temp)
        dt = time.time() - t0

        if not ok_req:
            self._log(f"Sohbet uretim hatasi ({model_id}): {str(err_msg)[:300]}", "error")
            return {"ok": False, "error": err_msg}

        cleaned = self._strip_thinking(raw_content, hide_thinking=hide_think)

        # Anti-impersonation post-guard: detect BOTH "{user_name}:" AND first-name ("Anya:") dialogue
        # as well as starting by narrating the user's actions (while allowing possessive "Anya'nın ...").
        if mode != "autopilot":
            _imp_pat = _user_alias_pat or re.escape(user_name)
            imp_line_re = re.compile(r"(?m)(?:^|(?<=\*)[ \t]+)\*{0,3}\s*" + _imp_pat + r"\s*\*{0,3}\s*:", re.I)
            imp_narr_start_re = re.compile(
                r"^\s*[\*\"']?\s*" + _imp_pat
                + r"(?:\s*,|\s+(?!['’](?:in|ın|un|ün|nın|nin|nun|nün|e|a|i|ı|u|ü|ye|ya|de|da|den|dan|le|la|yla|yle)\b))",
                re.I,
            )
            m_imp = imp_line_re.search(cleaned)
            starts_as_user = bool(imp_narr_start_re.match(cleaned))
            if m_imp and len(cleaned[:m_imp.start()].strip()) >= 40 and not starts_as_user:
                cleaned = cleaned[:m_imp.start()].strip()
            elif m_imp or starts_as_user:
                retry_msgs = copy.deepcopy(final_messages)
                _forbid_lbl = f"'{user_name}' veya '{_user_first}'" if (_user_first and _user_first != user_name) else f"'{user_name}'"
                lang_fix_en = f" Yalnızca diğer karakter(ler)in tepkisini doğal Türkçe yaz!" if is_tr else ""
                strict_note = (
                    f"\n[CORRECTION — MANDATORY: {_forbid_lbl} adına konuştun veya eylem yazdın — KESİNLİKLE YASAK! "
                    f"Do NOT start with {_forbid_lbl} or write their dialogue/actions. Write ONLY the other NPC(s)' reaction.{lang_fix_en}]"
                )
                for idx_m in range(len(retry_msgs) - 1, -1, -1):
                    if retry_msgs[idx_m].get("role") == "user" and isinstance(retry_msgs[idx_m].get("content"), str):
                        retry_msgs[idx_m]["content"] += strict_note
                        break
                ok_ri, raw_ri, usage_ri, used_m2, _ = _run_completion(retry_msgs, min(temp, 0.68))
                if ok_ri and raw_ri:
                    rc2 = self._strip_thinking(raw_ri, hide_thinking=hide_think)
                    m_imp2 = imp_line_re.search(rc2)
                    if m_imp2 and len(rc2[:m_imp2.start()].strip()) >= 20:
                        rc2 = rc2[:m_imp2.start()].strip()
                    if rc2:
                        cleaned = rc2
                        usage = usage_ri
                        used_model_id = used_m2
                        dt = time.time() - t0

        # Deterministic User-Quote Echo Stripper: never let the bot parrot the user's own spoken line verbatim as bot dialogue
        if mode in ("normal", "regenerate") and director_input and cleaned:
            cleaned = self._strip_echoed_user_dialogue(director_input, cleaned)

        # Critical User-Event Reactivity Post-Guard: if user called police/155/112, pulled weapon, fled, or recorded evidence
        # and the model's draft completely ignored it (acting as if nothing happened!), auto-repair with visceral immediate reaction!
        if (
            mode in ("normal", "regenerate")
            and active_prov != "aihorde"
            and high_impact_event
            and d0_rflags.get("rule-reactive-world-anti-loop", True)
            and cleaned
            and self._did_reply_ignore_critical_event(high_impact_event, cleaned)
        ):
            saved_rb_ev = re.search(r"<rulebook_update>.*?</rulebook_update>", cleaned, re.S | re.I)
            saved_mem_ev = re.search(r"<memory_add>.*?</memory_add>", cleaned, re.S | re.I)
            saved_rb_ev_str = saved_rb_ev.group(0) if saved_rb_ev else ""
            saved_mem_ev_str = saved_mem_ev.group(0) if saved_mem_ev else ""
            lang_ev_en = " OUTPUT 100% IN NATURAL LIVING TURKISH ONLY!" if is_tr else ""
            ev_note = (
                f"[CORRECTION — CRITICAL USER EVENT IGNORED ({high_impact_event['label']})]:\n"
                f"{user_name} JUST DID THIS: «{high_impact_event['snippet']}»\n"
                f"Your previous draft completely ignored this event as if it never happened! Rewrite the NPCs' IMMEDIATE visceral physical & verbal reaction RIGHT NOW "
                f"(shock, freezing, panic, lunging to grab/stop the phone, swearing, fleeing, defending, or confronting the crisis). "
                f"NEVER repeat old turns or pretend nothing happened; NEVER act/speak for {user_name}.{lang_ev_en}"
            )
            base_ev = [copy.deepcopy(m) for m in final_messages]
            if base_ev and base_ev[-1].get("role") == "assistant" and "<think>" in str(base_ev[-1].get("content") or ""):
                base_ev.pop()
            if base_ev and base_ev[-1].get("role") == "user" and isinstance(base_ev[-1].get("content"), str):
                base_ev[-1]["content"] = base_ev[-1]["content"].rstrip() + "\n\n" + ev_note
            else:
                base_ev.append({"role": "user", "content": ev_note})
            retry_ev = self._apply_no_think_prefill(base_ev, model_id, model_meta, hide_thinking=hide_think)
            ok_ev, raw_ev, usage_ev, used_mev, _ = _run_completion(retry_ev, min(1.05, max(temp, 0.85)), use_dry_boost=0.20)
            if ok_ev and raw_ev:
                ev_clean = self._strip_thinking(raw_ev, hide_thinking=hide_think)
                if (
                    ev_clean
                    and not self._did_reply_ignore_critical_event(high_impact_event, ev_clean)
                    and not imp_line_re.search(ev_clean)
                    and not imp_narr_start_re.match(ev_clean)
                ):
                    if saved_rb_ev_str and "<rulebook_update" not in ev_clean.lower():
                        ev_clean = ev_clean.rstrip() + "\n" + saved_rb_ev_str
                    if saved_mem_ev_str and "<memory_add" not in ev_clean.lower():
                        ev_clean = ev_clean.rstrip() + "\n" + saved_mem_ev_str
                    cleaned = ev_clean
                    usage = usage_ev
                    used_model_id = used_mev
                    dt = time.time() - t0
                    self._log(f"[OlayTepki] Kritik olay ({high_impact_event['label']}) tepkisi basariyla onarildi.")

        # Universal Anti-Repetition Post-Guard (ALL modes: normal, continue & regenerate!):
        # Turkish stem-aware check across last 4 assistant turns + intra-reply loop check + DRY-boosted repair
        def stalled(draft):
            draft = self._visible_prose(draft)
            action_request = re.search(
                r"\b(?:m[ıiuü]s[ıiuü]n|m[ıiuü]s[ıiuü]n[ıiuü]z|lütfen|hemen|hadi|istiyorum)\b|"
                r"\b(?:aç|kapat|yap|getir|ver|git|gel|başla|devam et|çık|bırak|göster|otur)[.! ]*$",
                director_input or pending_turn, re.I)
            if is_tr and (mode == "continue" or action_request) and re.fullmatch(
                    r'(?:\w+:\s*)?["“* ]*(?:tamam|peki|olur|hemen|elbette|tabii|yapacağım)[.!…*"” ]*',
                    draft.strip(), re.I):
                return True
            return (is_tr and (mode == "continue" or action_request is not None or settings.get("rp_pacing") == "proactive")
                    and not re.search(r"\b(?:bekle|sus|dur|sessiz kal|kıpırdama|hareket etme|bak|gülümse|başını salla)\b", director_input or pending_turn, re.I)
                    and self._stalled_turn(draft))

        repaired_turn = False
        intra_rep, intra_score, intra_dupes = (
            self._find_intra_reply_dupes(cleaned) if mode in ("normal", "continue", "regenerate") else (False, 0.0, [])
        )
        if mode in ("normal", "continue", "regenerate") and (recent_assistant_texts or stalled(cleaned) or intra_rep):
            is_rep, rep_score = self._is_repetitive_continuation(recent_assistant_texts, cleaned)
            if intra_rep and (not is_rep or intra_score > rep_score):
                is_rep, rep_score = True, intra_score
            dupes = self._find_repeated_snippets(recent_assistant_texts, cleaned, max_items=3) if is_rep else []
            if intra_rep and not dupes:
                dupes = intra_dupes
            # In continue mode or intra-reply loop repair any repetition; in normal/regenerate repair genuine loop/copying
            should_fix_rep = is_rep and (mode == "continue" or intra_rep or rep_score >= 0.48 or len(dupes) >= 2)
            idle_draft = stalled(cleaned)
            if should_fix_rep or idle_draft:
                dupe_list_en = (
                    "\nBANNED REPEATED LINES (DELETE THESE & ANY PARAPHRASE): " + " | ".join(f"«{d}»" for d in dupes)
                    if dupes
                    else ""
                )
                lang_rep_en = " OUTPUT 100% IN NATURAL LIVING TURKISH ONLY!" if is_tr else ""
                scene_adv_line = (
                    "2) Stay with the exact existing location & characters (NO random visitors/calls/events), but advance cleanly with a brand-new beat!"
                    if mode == "continue"
                    else f"2) Directly react to {user_name}'s latest action/words with brand-new wording, fresh body language, and real forward scene progression!"
                )
                rep_note = (
                    f"[REPETITION FIX & FRESH PROGRESSION — MANDATORY]: Your draft repeated/paraphrased lines or gestures from recent turns (overlap={rep_score:.2f})!{dupe_list_en}\n"
                    f"1) NEVER reuse or reword any prior sentence, gesture, facial tick, or spoken line!\n"
                    f"{scene_adv_line}\n"
                    f"3) Show deep, layered, genuine human emotion fitting each character's age, identity, and personality; never act or speak for {user_name}.{lang_rep_en}"
                )
                if idle_draft:
                    rep_note = ("[NPC TURU DÜZELTMESİ] Önceki taslak yalnızca bekledi veya soruyu tekrarladı. "
                                "Sahnedeki NPC şimdi somut bir adım atsın. İsteğe verdiği cevabın sonucunu göster. "
                                f"{user_name} adına eylem veya söz yazma.")
                # Do NOT re-inject the bad duplicate draft as an assistant turn (which doubles repetition in attention!);
                # instead attach `rep_note` directly to the final user prompt so context stays 100% clean.
                base_c = [copy.deepcopy(m) for m in final_messages]
                if base_c and base_c[-1].get("role") == "assistant" and "<think>" in str(base_c[-1].get("content") or ""):
                    base_c.pop()
                if base_c and base_c[-1].get("role") == "user" and isinstance(base_c[-1].get("content"), str):
                    base_c[-1]["content"] = base_c[-1]["content"].rstrip() + "\n\n" + rep_note
                else:
                    base_c.append({"role": "user", "content": rep_note})
                retry_cont = self._apply_no_think_prefill(
                    base_c,
                    model_id,
                    model_meta,
                    hide_thinking=hide_think,
                )
                retry_temp = min(1.08, max(temp + 0.12, 0.88))
                ok_rc, raw_rc, usage_rc, used_mc, _ = _run_completion(retry_cont, retry_temp, use_dry_boost=0.30)
                if ok_rc and raw_rc:
                    rc_clean = self._strip_thinking(raw_rc, hide_thinking=hide_think)
                    if rc_clean:
                        repeated_again, rep_score2 = self._is_repetitive_continuation(recent_assistant_texts, rc_clean)
                        # Never trade away a valid critical-event reaction during repetition repair!
                        ev_still_ok = (not high_impact_event) or (not self._did_reply_ignore_critical_event(high_impact_event, rc_clean))
                        if (not repeated_again and not stalled(rc_clean) and ev_still_ok
                                and not imp_line_re.search(rc_clean) and not imp_narr_start_re.match(rc_clean)):
                            # Never carry state patches from a rejected draft into a different outcome.
                            repaired_turn = True
                            cleaned = rc_clean
                            usage = usage_rc
                            used_model_id = used_mc
                            dt = time.time() - t0
                            self._log(f"[TekrarKorumasi:{mode}] Tekrar giderildi: skor {rep_score:.2f} -> {rep_score2:.2f}")

                if not repaired_turn and mode == "continue":
                    return {"ok": False, "error": "Model yeni bir NPC eylemi üretmedi. Sahne değiştirilmedi. Tekrar deneyin."}

        # One presentation-only rewrite before any world, memory or psychology updates.
        director_report = {}
        if mode != "autopilot" and cleaned:
            level = settings["rp_strictness"]
            ratio = "silent" if silent else settings["rp_dialogue_ratio"]
            def check_draft(draft):
                return self._director_check(draft, settings, fmt_strict, silent, is_tr, has_multi_speakers,
                                            strict_tr=strict_tr)

            faults, stats = check_draft(cleaned)
            director_report = {"target": ratio, "level": level, "marked": fmt_strict,
                               "attempted": bool(faults), "repaired": False}
            if faults:
                pct = round(stats["dialogue_ratio"] * 100)
                guidance = self._director_cues(settings) if is_tr else "Respect the selected point of view and voice."
                if fmt_strict and not silent:
                    if is_tr:
                        _dir_spk_ex = f" (ör. {_ex_speaker_hint})" if _ex_speaker_hint else ""
                        guidance += (
                            ' *Anlatım* ayrı satırda olsun. Her repliği ayrı satırda gerçek konuşmacının '
                            f'adıyla başlat. Biçim `İsim: "..."`{_dir_spk_ex}. Grup adını kullanma. '
                            'Her *anlatım* ve replik bloğu arasında boş satır bırak. '
                            '"Aşağıdaki düşünce akışı..." gibi meta başlıkları ve iç düşünce tırnaklarını sil.'
                        )
                    else:
                        guidance += f' *Narration* and `{_recency_spk_ex}: "..."` speaker name before every spoken line.'
                if is_tr:
                    if strict_tr:
                        guidance += (" Replikleri günlük Türkçeyle yeniden kur. İngilizce sözcükleri, çeviri kokan "
                                     "kalıpları ve tekrarları çıkar. Kişi, iyelik ve hâl eklerini kontrol et.")
                    prompt = (
                        f"[YÖNETMEN DÜZELTMESİ] Düzeltilecek alanlar: {', '.join(faults)}. "
                        f"Önceki konuşma payı %{pct}. Olayları, kararları, konuşan kişileri ve {user_name}'ın son mesajına verilen doğrudan yanıtı koru; konuyu değiştirme. "
                        f"{user_name} adına yazma. Yalnızca düzeltilmiş sahneyi ver. Açıklama ve sistem etiketi ekleme.")
                else:
                    prompt = (f"[DIRECTOR REVISION] Measured dialogue {pct}%. Preserve every action and decision. "
                              f"Never act for {user_name}. Output only the corrected scene, no tags or notes.")
                prompt += " " + guidance + " " + self._ratio_instruction(ratio, is_tr)
                original = self._visible_prose(cleaned)
                base = copy.deepcopy(final_messages)
                if base and base[-1].get("role") == "assistant" and "<think>" in str(base[-1].get("content")):
                    base.pop()
                msgs = self._apply_no_think_prefill(
                    base + [{"role": "assistant", "content": original}, {"role": "user", "content": prompt}],
                    model_id, model_meta, hide_thinking=hide_think)
                try:
                    ok_fix, raw_fix, usage_fix, model_fix, _ = _run_completion(msgs, min(temp, .72))
                except Exception as exc:
                    # Presentation is optional. Keep the existing response if the provider disconnects.
                    self._log(f"[YonetmenDenetim] {type(exc).__name__}")
                    ok_fix = False
                if ok_fix and raw_fix:
                    fix = self._visible_prose(self._strip_thinking(raw_fix, hide_thinking=hide_think))
                    if mode in ("normal", "regenerate") and director_input:
                        fix = self._strip_echoed_user_dialogue(director_input, fix)
                    fix = self._trim_incomplete_ending(fix)
                    remaining, revised = check_draft(fix)
                    minimum = min(self._RATIO_MIN_WORDS, stats["total_words"])
                    if silent:
                        minimum = min(minimum, stats["narration_words"])
                    elif {"Türkçe anlatım", "konuşmacı adı"}.intersection(faults):
                        # A natural rewrite can be shorter, but cannot discard the dialogue.
                        minimum = (minimum * 2 + 2) // 3
                    safe_fix = (
                        bool(fix) and revised["total_words"] >= max(1, minimum)
                        and (silent or not stats["spoken_words"] or revised["spoken_words"] > 0)
                        and not re.search(r"</?(?:memory_add|psych_update|rulebook_update)\b", fix, re.I)
                        and not imp_line_re.search(fix) and not imp_narr_start_re.match(fix)
                        and not imp_line_re.search(self._layout_dialogue(fix.translate(str.maketrans('“”„«»', '"""""'))))
                        and not stalled(fix) and not self._is_repetitive_continuation(recent_assistant_texts, fix)[0]
                        and not (high_impact_event and self._did_reply_ignore_critical_event(high_impact_event, fix))
                    )
                    tgt_r = self._DIALOGUE_RATIO_TARGETS.get(ratio, 0.65)
                    closer_ratio = (
                        remaining == faults == ["konuşma oranı"]
                        and abs(revised["dialogue_ratio"] - tgt_r) + 0.02 < abs(stats["dialogue_ratio"] - tgt_r)
                    )
                    # A ratio improvement never excuses a newly introduced language or speaker fault.
                    substantive = set(faults) - {"konuşma oranı"}
                    improved = set(remaining) < set(faults) or (
                        substantive and set(remaining) <= {"konuşma oranı"})
                    if safe_fix and (improved or closer_ratio):
                        tags = [m[0] for m in self._SIDE_EFFECT_TAG.finditer(cleaned)]
                        cleaned = "\n".join([fix] + tags)
                        usage, used_model_id, dt = usage_fix, model_fix, time.time() - t0
                        director_report["repaired"] = True
                        if remaining:
                            director_report["violations"] = remaining
                if not director_report["repaired"]:
                    director_report["violations"] = faults
                    self._log(f"[YonetmenDenetim] Kismi uyari ({', '.join(faults)}) — guvenli taslak korundu.")

        inline_memories = []
        inline_psych_deltas = {}
        if mode != "autopilot":
            cleaned, inline_psych_deltas = CharacterPsychEngine.extract_inline_psych_tag(cleaned)
            cleaned, inline_memories = self._extract_inline_memories(cleaned, char_name=char_name, user_name=user_name)
            if not use_inline_mem:
                inline_memories = []
            elif mode == "normal" and not inline_memories and self._has_pivotal_event(f"{user_message or ''}\n{cleaned or ''}"):
                try:
                    inline_memories = self._extract_pivotal_turn_memories(
                        user_message=user_message,
                        bot_reply=cleaned,
                        char_name=char_name,
                        user_name=user_name,
                        existing_memories=memories,
                        is_tr=is_tr,
                    )
                except Exception as exc:
                    self._log(f"Anlik hafiza cikarim uyarisi: {exc}", "warn")

            if use_inline_mem:
                known = list(dict.fromkeys(_known_psych_keys + _v2_scene_npcs))
                profiles = CharacterPsychEngine.capture_profiles(
                    "\n".join(_preview_cur_cmds), user_name, known, _v2_active_memories, director=True)
                profiles += CharacterPsychEngine.capture_profiles(
                    "\n".join([user_message or "", cleaned]), user_name, known,
                    _v2_active_memories + profiles)
                inline_memories = profiles + inline_memories

        new_rb_snapshot = None
        new_rb_history = list(rb_history) if isinstance(rb_history, list) else []
        rb_clock_delta_min = 0
        if use_rb:
            cleaned, new_rb_snapshot = self._extract_and_apply_rulebook_update(
                cleaned,
                rulebook_norm,
                rulebook_snapshot,
                char_name=char_name,
                user_name=user_name,
                user_message=user_message,
                auto_update=rb_auto_upd,
                allow_utility_audit=(mode == "normal"),
                location_message=move_input,
                is_continuation=(mode == "continue"),
            )
            if isinstance(rulebook_snapshot, dict) and isinstance(new_rb_snapshot, dict):
                try:
                    p_at = (rulebook_snapshot.get("clock") or {}).get("at")
                    n_at = (new_rb_snapshot.get("clock") or {}).get("at")
                    if p_at and n_at and p_at != n_at:
                        dt_p = _parse_clock_dt(p_at)
                        dt_n = _parse_clock_dt(n_at)
                        rb_clock_delta_min = max(0, int((dt_n - dt_p).total_seconds() // 60))
                except Exception:
                    rb_clock_delta_min = 0
                # Rulebook V2: passive clock-elapsed drift, meter dependencies & transaction history
                if rb_auto_upd and not rulebook_frozen:
                    v2_rb_notes = RulebookV2Engine.apply_passive_time_and_dependencies(
                        rulebook_norm, rulebook_snapshot, new_rb_snapshot, clock_delta_minutes=rb_clock_delta_min
                    )
                    if v2_rb_notes:
                        self._log("[RulebookV2] " + ", ".join(v2_rb_notes))
                    new_rb_history = RulebookV2Engine.record_transaction(
                        new_rb_history, rulebook_snapshot, new_rb_snapshot, reason=mode
                    )
        elif cleaned and "<rulebook_update" in cleaned.lower():
            cleaned, _, _ = self._parse_rulebook_update_json(cleaned)

        if mode != "autopilot":
            cleaned = self._trim_incomplete_ending(cleaned)

        if (
            mode != "autopilot"
            and fmt_strict
            and settings.get("rp_normalize_formatting", True)
        ):
            if is_tr and not silent:
                solo = ""
                if not has_multi_speakers and CharacterPsychEngine.is_valid_person_name(char_name, user_name=user_name):
                    solo = char_name
                cleaned = self._layout_dialogue(cleaned, solo)
            cleaned = self._normalize_spicychat_formatting(cleaned, is_simulator=has_multi_speakers)

        if mode == "continue" and (not cleaned.strip() or stalled(cleaned) or imp_line_re.search(cleaned) or imp_narr_start_re.match(cleaned)):
            return {"ok": False, "error": "Model geçerli bir devam üretmedi. Sahne değiştirilmedi."}
        if not cleaned.strip():
            cleaned = "..."

        # Meirchat 2.0: update Dynamic Character Psychology, Living World State & zero-cost Quality Telemetry
        new_psych_state = None
        new_world_state = None
        quality_audit = None
        if mode != "autopilot":
            try:
                new_psych_state = CharacterPsychEngine.update_state_for_turn(
                    prev_state=(psych_state if isinstance(psych_state, dict) else {}),
                    active_npcs=_v2_scene_npcs or ([char_name] if char_name and not is_simulator else []),
                    npc_profiles=_v2_npc_profiles,
                    user_message=user_message,
                    bot_reply=cleaned,
                    inline_updates=inline_psych_deltas,
                    clock_delta_minutes=rb_clock_delta_min,
                    user_name=user_name,
                )
            except Exception:
                new_psych_state = psych_state
            try:
                new_world_state = WorldStateEngine.sync_world_state(
                    prev_world=(world_state if isinstance(world_state, dict) else {}),
                    rulebook_snapshot=(new_rb_snapshot or rulebook_snapshot),
                    rulebook_norm=rulebook_norm,
                    user_message=user_message,
                    bot_reply=cleaned,
                )
            except Exception:
                new_world_state = world_state
            try:
                _dr_st = self._measure_dialogue_ratio(cleaned)
                director_report["words"] = _dr_st["total_words"]
                director_report["percent"] = round(100 * _dr_st["dialogue_ratio"])
                _dr_tgt = (self._DIALOGUE_RATIO_TARGETS.get(ratio)
                           if fmt_strict and ratio != "adaptive" and _dr_st["total_words"] >= self._RATIO_MIN_WORDS else None)
                quality_audit = ReplyQualityAuditor.audit(
                    reply_text=cleaned,
                    user_name=user_name,
                    is_tr=is_tr,
                    dialogue_ratio_measured=_dr_st.get("dialogue_ratio"),
                    dialogue_ratio_target=_dr_tgt,
                    is_nsfw=((settings.get("rp_content_mode") or "uncensored_nsfw") == "uncensored_nsfw"),
                    withheld_secrets=_v2_withheld_secrets,
                )
            except Exception:
                quality_audit = None

        ctok = int((usage or {}).get("completion_tokens") or 0)
        ptok = int((usage or {}).get("prompt_tokens") or 0)
        tps = round(ctok / max(0.01, dt), 1) if ctok > 0 else 0
        eff_provider = usage.pop("_provider", active_prov) if isinstance(usage, dict) else active_prov
        fb_from = usage.pop("_fallback_from", "") if isinstance(usage, dict) else ""
        fb_reason = usage.pop("_fallback_reason", "") if isinstance(usage, dict) else ""
        self._last_telemetry = {
            "mode": mode,
            "context_budget": ctx_limit,
            "story_budget": eff_target_toks,
            "sampling": usage.pop("_sampling", {}),
            "provider": eff_provider,
            "fallback_from": fb_from,
            "fallback_reason": fb_reason,
            "model": used_model_id,
            "prompt_tokens": ptok,
            "completion_tokens": ctok,
            "latency_ms": int(dt * 1000),
            "tokens_per_sec": tps,
            "quality": quality_audit or {},
            "director": director_report,
            "withheld_secrets": len(_v2_withheld_secrets),
            "lorebook_hits": len(_v2_lore_trace),
            "ts": int(time.time() * 1000),
        }

        return {
            "ok": True,
            "content": cleaned,
            "model": used_model_id,
            "provider": eff_provider,
            "fallback_from": fb_from,
            "fallback_reason": fb_reason,
            "rulebook_snapshot": new_rb_snapshot,
            "rb_history": new_rb_history,
            "psych_state": new_psych_state,
            "world_state": new_world_state,
            "quality_audit": quality_audit,
            "lorebook_trace": list(_v2_lore_trace[:25]),
            "lorebook_report": lore_report,
            "withheld_secrets_count": len(_v2_withheld_secrets),
            "new_memories": inline_memories,
            "trimmed_messages": trimmed_history,
            "image_description": current_img_desc,
            "usage": usage,
            "latency_ms": int(dt * 1000),
            "tokens_per_sec": tps,
        }
