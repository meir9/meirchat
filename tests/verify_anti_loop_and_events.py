"""Offline verification tests for Meirchat 2.3.2:
- Colab / KoboldCpp Gemma 4 DRY + min_p + presence/frequency sampling & 400 fallback
- Gemma 4 SWA recency prompt layout (context BEFORE user action + compact immediate reaction spotlight AFTER)
- High-impact user event detection (police/155/112, weapons, escape, recording) & ignored-event auto-repair guard
- Overused phrase blacklist & universal normal-mode anti-repetition auto-repair guard
- Automatic rule migration (_reactive_anti_loop_v1_migrated) without clobbering custom user rules
"""
import copy
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import aihorde_bridge
import custom_openai_bridge
import groq_bridge
import nvidia_bridge
import oneai_bridge
import openrouter_bridge
import colab_bridge
import lmstudio_bridge


class FakeColabCapture:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get_settings(self):
        return {
            "base_url": "https://fake-colab.trycloudflare.com/v1",
            "selected_model": "gemma-4-12b-heretic-Q4_K_M.gguf",
            "max_context_length": 16384,
            "max_tokens": 550,
            "timeout_seconds": 180,
        }

    def fetch_models(self, force=False):
        return [{"id": "gemma-4-12b-heretic-Q4_K_M.gguf", "vision": False}]

    def is_vision_model(self, mid):
        return False

    def complete_messages(self, **kwargs):
        self.calls.append(copy.deepcopy(kwargs))
        txt = self.responses.pop(0) if self.responses else '*Valeria donakaldı.* "Polis mi?!"'
        return {"ok": True, "content": txt, "model": kwargs.get("requested_model") or "gemma-4-12b-heretic-Q4_K_M.gguf", "usage": {"completion_tokens": 60}}


def last_user(request):
    return next(m["content"] for m in reversed(request["messages"]) if m["role"] == "user")


class AntiLoopAndEventTests(unittest.TestCase):
    def _make_bridge(self, store_override=None):
        store = {
            "ai_provider": "colab",
            "colab_settings": {
                "base_url": "https://fake-colab.trycloudflare.com/v1",
                "selected_model": "gemma-4-12b-heretic-Q4_K_M.gguf",
                "max_context_length": 16384,
                "max_tokens": 550,
            },
            "lmstudio_settings": {
                "temperature": 0.9,
                "top_p": 0.9,
                "top_k": 40,
                "repeat_penalty": 1.1,
                "rp_dialogue_ratio": "dialogue_heavy",
                "rp_depth0_lock": True,
                "rp_turkish_strict": True,
            },
        }
        if store_override:
            store.update(store_override)
        saved = []
        br = lmstudio_bridge.LMStudioBridge(lambda: store, lambda: saved.append(True))
        return br, store

    def test_director_policy_all_targets_and_visible_words(self):
        br, _ = self._make_bridge()
        status = br.get_models_and_status()
        policy = status["director_policy"]
        self.assertTrue(policy["format_enabled"] and policy["adult_enabled"])
        self.assertEqual(set(policy["targets"]) | {"adaptive"}, set(lmstudio_bridge.VALID_DIALOGUE_RATIOS))
        for choice, goal in policy["targets"].items():
            for delta in (-15, -9, -8, 0, 8, 9, 15):
                if not 0 <= goal + delta <= 100:
                    continue
                stats = {"total_words": 100, "dialogue_ratio": (goal + delta) / 100}
                for level, limit in (("ironclad", 8), ("strict", 14), ("balanced", 100)):
                    self.assertEqual(br._check_dialogue_ratio_violation(choice, stats, level)[0],
                                     abs(delta) > limit, (choice, level, delta))
            for pov in ("1st_person", "3rd_person"):
                settings = dict(br.get_settings(), rp_dialogue_ratio=choice, rp_pov=pov)
                prompt = "\n".join(br._build_rp_system_block(settings, "colab", "gemma", "Ece", "Deniz", True, True))
                self.assertIn(f'{goal} kelime "replik", {100-goal} kelime *anlatım*', prompt)
        stats = br._measure_dialogue_ratio(
            '*Kapıyı usulca açtı.* Ece Soylu: “Ben geldim.”\n<psych_update>{"Ece":{"trust":3}}</psych_update>'
            '<memory_add>özel kayıt</memory_add><rulebook_update>bir değişiklik</rulebook_update><think>iç ses</think>')
        self.assertEqual((stats["spoken_words"], stats["total_words"], stats["dialogue_ratio"]), (2,5,.4))
        for pct in (.5, .65, .7):
            self.assertFalse(br._check_dialogue_ratio_violation("adaptive", {"total_words":50, "dialogue_ratio":pct})[0])
        self.assertFalse(br._check_dialogue_ratio_violation("narration_slight", {"total_words":34, "dialogue_ratio":1})[0])

    def test_natural_profile_repair_including_continue(self):
        br, _ = self._make_bridge()
        br.update_settings({"rp_dialogue_ratio":"narration_slight", "rp_pov":"3rd_person", "rp_pacing":"proactive",
                            "rp_emotion_depth":"concise", "rp_narrative_style":"natural_vivid", "max_tokens":700})
        history = [{"role":"user","content":"Anahtar nerede?"}]
        bad = ('*Ben anahtarı masanın üzerindeki mavi defterin altında buldum ve kırmızı çantanın yanına bıraktım. '
               'Sonra salondaki açık pencereyi kapatıp mutfağa geçtim ve iki bardak sıcak çay doldurdum. '
               'Elimdeki tepsiyi kapının hemen yanındaki sehpanın üzerine koydum.* "Buyur."')
        good = ('*Ece anahtarı masadaki mavi defterin altından çıkarıp çantanın yanına bıraktı. '
                'Pencereyi kapatıp mutfağa geçti ve iki bardak çayı tepsiyle getirip kapının yanındaki sehpaya koydu.* '
                '"Ben anahtarı defterin altında buldum. Çantanın yanına bıraktım, çıkarken alırsın. Şimdi çayını iç de biraz ısın."')
        self.assertEqual(br._measure_dialogue_ratio(good)["total_words"], 40)
        for mode in ("normal", "continue", "regenerate"):
            hist = history + ([{"role":"bot","content":'*Ece masayı aramaya başladı.*'}] if mode=="continue" else [])
            br.colab = FakeColabCapture([bad + '<psych_update>{"Ece":{"trust":1}}</psych_update>',
                                         good + '<psych_update>{"Ece":{"trust":90}}</psych_update>'
                                         '<memory_add>[{"text":"İKİNCİ TASLAK"}]</memory_add>'])
            res = br.generate_chat_reply({"name":"Ece"}, {"name":"Deniz"}, hist,
                                         user_message="Bulabildin mi?" if mode=="normal" else "", mode=mode)
            self.assertTrue(res["ok"], res.get("error"))
            self.assertEqual(len(br.colab.calls), 2)
            tail = last_user(br.colab.calls[0])
            for cue in ("%40", "%60", "üçüncü kişi", "hamle", "doğal ve canlı", "kısa ve öz", "özgün ve gerçekçi"):
                self.assertIn(cue, tail)
            self.assertIn("konuşma oranı", last_user(br.colab.calls[1]))
            self.assertNotIn("trust", br.colab.calls[1]["messages"][-2]["content"])
            self.assertNotIn("İKİNCİ TASLAK", str(res))
            self.assertNotIn("psych_update", res["content"])
            self.assertTrue(br._last_telemetry["director"]["repaired"])
            self.assertEqual(br._last_telemetry["director"]["percent"], 40)

    def test_director_levels_and_no_unsafe_rewrite(self):
        br, _ = self._make_bridge()
        draft = '*Ben pencereyi açtım.* "Biraz hava girsin."'
        for level, calls in (("ironclad", 2), ("strict", 2), ("balanced", 1)):
            br.update_settings({"rp_strictness": level})
            br.colab = FakeColabCapture([draft, 'Deniz: "Başkasının yerine konuştum."'])
            res = br.generate_chat_reply({"name": "Ece"}, {"name": "Deniz"}, [], user_message="Hava nasıl?")
            # Unsafe impersonating rewrites are NEVER adopted, and live chat NEVER crashes with HTTP 500 on presentation warnings.
            self.assertTrue(res["ok"])
            self.assertEqual(len(br.colab.calls), calls)
            self.assertIn("pencereyi", res["content"])
            if level != "balanced":
                self.assertIn("üçüncü kişi", br._last_telemetry["director"].get("violations", []))
        settings = br.get_settings()
        settings["rp_strictness"] = "ironclad"
        self.assertIn("biçim", br._director_check('Ece döndü. "Ben buradayım."', settings, True, False, True, False)[0])
        self.assertFalse(br._director_check(draft, settings, False, False, True, False)[0])
        self.assertFalse(br._director_check('*Ece döndü.* "Ben buradayım."', settings, True, False, True, False)[0])
        # Realistic Markdown & SpicyChat formatting must NOT cause false-positive biçim failures
        for valid_sample in (
            '*Valeria kaşlarını kaldırdı.* "Burada *gerçekten* kalamazsın!"',
            'Valeria: *Gözlerini kıstı.* "Bunu neden yaptın?"',
            '***Ertesi sabah.*** *Valeria kahvesini yudumladı.* "Günaydın."',
            '**Valeria** *masaya yaslandı.* "Gel bakalım."',
            '*Valeria gülümsedi.* “Hoş geldin.”',
        ):
            self.assertEqual(br._director_check(valid_sample, settings, True, False, True, False)[0], [], valid_sample)

        mixed = '*Ece döndü.* Ece: "Ben buradayım." *Masaya oturdu.*'
        self.assertFalse(br._director_check(mixed, settings, True, False, True, True)[0])
        self.assertIn("biçim", br._director_check('*Ece "Geldim" dedi.*', settings, True, False, True, False)[0])

    def test_proactive_rejects_idle_turn_even_with_hidden_updates(self):
        br, _ = self._make_bridge()
        br.colab = FakeColabCapture(['*Ece sessizce bekledi.*<psych_update>{"Ece":{"trust":5}}</psych_update>',
                                     '*Ece pencereyi araladı.* "Biraz hava girsin."'])
        res = br.generate_chat_reply({"name":"Ece"}, {"name":"Deniz"}, [], user_message="Burası çok sıcak.")
        self.assertTrue(res["ok"],res.get("error"))
        self.assertIn("araladı",res["content"])
        self.assertEqual(len(br.colab.calls), 2)

    def test_command_silence_not_confused_with_speech_direction(self):
        br, _ = self._make_bridge()
        for cmd, silent in (("Sessiz kal",True), ("Konuşma tarzını değiştir",False)):
            br.colab = FakeColabCapture(['*Ece kapıyı kapattı.* "Tamam."', '*Ece kapıyı kapattı.*'])
            res = br.generate_chat_reply({"name":"Ece"}, {"name":"Deniz"}, [], user_message="/cmd " + cmd)
            self.assertTrue(res["ok"],res.get("error"))
            self.assertEqual("replik yazma" in last_user(br.colab.calls[0]), silent)
            self.assertEqual("%65" in str(br.colab.calls[0]["messages"]), not silent)
            self.assertEqual(len(br.colab.calls), 2 if silent else 1)

    def test_all_generation_options_and_scopes(self):
        br, store = self._make_bridge()
        for key, choices in lmstudio_bridge.GENERATION_CHOICES.items():
            blocks = set()
            for value in choices:
                with self.subTest(key=key, value=value):
                    br.update_settings({key: value})
                    settings = br.get_settings()
                    self.assertEqual(settings[key], value)
                    blocks.add(tuple(br._build_rp_system_block(
                        settings, "colab", "gemma", "Ece", "Deniz", False, True, is_continuation=True)))
            self.assertEqual(len(blocks), len(choices), key)
            br.update_settings({key: lmstudio_bridge.DEFAULT_LMS_SETTINGS[key]})
        for key, default in lmstudio_bridge.DEFAULT_LMS_SETTINGS.items():
            if isinstance(default, bool):
                for raw, expected in [("false", False), ("1", True)]:
                    br.update_settings({key: raw})
                    self.assertIs(br.get_settings()[key], expected, key)
        br.update_settings({"top_k": 0, "top_p": "0,92", "temperature": 0, "max_tokens": 8192,
                            "repeat_penalty": "nan", "history_window_messages": 17})
        s = br.get_settings()
        self.assertEqual([s[k] for k in ("top_k", "top_p", "temperature", "max_tokens",
                                         "repeat_penalty", "history_window_messages")],
                         [0, .92, 0, 8192, 1.06, 17])
        self.assertTrue(br._match_rule_scope("custom_local", "custom_local", "abc"))
        self.assertFalse(br._match_rule_scope("custom_local", "colab", "abc"))
        self.assertTrue(br._match_rule_scope("qwen, gemma", "colab", "gemma-4"))

    def test_provider_requests_and_actual_parameters(self):
        from generation_params import sampling_report
        providers = {"colab": colab_bridge.ColabLLMBridge, "custom_local": custom_openai_bridge.CustomOpenAIBridge,
                     "oneai": oneai_bridge.OneAIBridge, "groq": groq_bridge.GroqBridge,
                     "openrouter": openrouter_bridge.OpenRouterBridge, "nvidia": nvidia_bridge.NvidiaBridge,
                     "aihorde": aihorde_bridge.AIHordeBridge}
        for name, constructor in providers.items():
            with self.subTest(name=name), patch("time.sleep"), patch("urllib.request.urlopen", side_effect=AssertionError):
                br, store = self._make_bridge({"ai_provider": name})
                model = "gemma-4-12b"
                provider = constructor(lambda: store, lambda: None)
                setattr(br, "horde" if name == "aihorde" else name, provider)
                provider.get_settings = lambda: dict(api_key="fixture", base_url="https://example.invalid/v1",
                                                     selected_model=model, auto_fallback=False, max_context_length=16384)
                provider._probe_server_caps = lambda *a, **kw: {"is_kobold": True, "jinja": True}
                provider._resolve_model_candidates = lambda x: ([model], model, False)
                sent, prompts = [], []
                def request(path, *args, **kw):
                    if "/status/" in path:
                        return True, {"done": True, "generations": [{"text": "Merhaba.", "model": model}]}, 200
                    payload = kw.get("payload") or args[0]
                    prompts.append(str(payload.get("messages") or payload.get("prompt")))
                    sent.append(copy.deepcopy(payload.get("params", payload)))
                    return True, {"id": "test", "model": model, "choices": [{"message":{"content":"Merhaba."}}]}, 200
                provider._http_json = provider._http_chat_stream = request
                br.update_settings({"temperature": .73, "top_p": .92, "top_k": 57, "repeat_penalty": 1.06,
                                    "max_tokens": 320, "auto_memory_extract": False})
                res = br.generate_chat_reply({"name":"Ece"}, {"name":"Deniz"}, [], "Selam İpek!",
                    lorebooks=[{"entries":[dict(name="İpek",content="İpek bir kemancı.",keywords=["İpek"])]}])
                self.assertTrue(res["ok"], res.get("error"))
                self.assertEqual(len(sent), 1)
                self.assertIn("kemancı", prompts[0])
                report = br._last_telemetry["sampling"]
                self.assertEqual(report, sampling_report(sent[0]))
                self.assertEqual(report["top_p"], .92)
                self.assertEqual(report["temperature"], .73)
                self.assertEqual(report.get("max_tokens", report.get("max_length")), 320)
                self.assertEqual(report.get("top_k"), None if name in ("oneai", "nvidia", "groq") else 57)
                self.assertNotIn("messages", report)
                self.assertNotIn("prompt", report)

    def test_continue_reacts_without_replaying_or_leaking(self):
        br, _ = self._make_bridge()
        br.update_settings({"rp_content_mode": "uncensored_nsfw", "rp_pacing": "slow_burn",
                            "temperature": .62, "top_p": .92, "rp_depth0_lock": True})
        history = [{"role":"user", "content":"Pencereyi açar mısın?"},
                   {"role":"bot", "content":'*Ece durdu.* "Tamam."'}]
        good = '*Ece mandalı çevirdi ve pencereyi araladı.* "Hava değişsin."'
        fake = FakeColabCapture(['*Ece bekledi.* <memory_add>[{"text":"HATALI"}]</memory_add>', good])
        br.colab = fake
        res = br.generate_chat_reply({"name":"Ece"}, {"name":"Deniz"}, history, mode="continue",
                                     phone_context="Telefon sessizde.")
        self.assertTrue(res["ok"])
        self.assertIn("mandalı", res["content"])
        self.assertNotIn("HATALI", str(res["new_memories"]))
        self.assertEqual(len(fake.calls), 2)
        req = fake.calls[0]
        last = last_user(req)
        self.assertLess(last.index("Telefon sessizde."), last.index("DEVAM ET"))
        self.assertLess(last.index("Pencereyi açar"), last.index("BU TUR KİLİDİ"))
        self.assertIn("küfür serbest", last)
        self.assertIn("Slow burn", req["messages"][0]["content"])
        self.assertEqual((req["temperature"], req["top_p"]), (.62, .92))
        self.assertIn("NPC TURU DÜZELTMESİ", last_user(fake.calls[1]))
        for mode in ("sfw", "mature_drama"):
            br.update_settings({"rp_content_mode": mode, "rp_depth0_lock": False})
            fake.responses = [good]
            br.generate_chat_reply({"name":"Ece"}, {"name":"Deniz"}, history, mode="continue")
            prompt = str(fake.calls[-1]["messages"])
            self.assertNotIn("+18 DİL", prompt)
            self.assertNotIn("100% graphic", prompt)

    def test_action_request_and_deliberate_wait(self):
        br, _ = self._make_bridge()
        fake = FakeColabCapture(['"Tamam."', '*Ece perdeyi araladı.* "İçerisi aydınlandı."', '*Ece bekledi.*'])
        br.colab = fake
        res = br.generate_chat_reply({"name":"Ece"}, {"name":"Deniz"}, [], "Perdeyi açar mısın?")
        self.assertTrue(res["ok"])
        self.assertIn("araladı", res["content"])
        self.assertEqual(len(fake.calls), 2)
        res = br.generate_chat_reply({"name":"Ece"}, {"name":"Deniz"}, [], "Lütfen sessizce bekle.")
        self.assertIn("bekledi", res["content"])
        self.assertEqual(len(fake.calls), 3)

    def test_repeat_rejected_after_one_retry_and_refusal_allowed(self):
        br, _ = self._make_bridge()
        previous = '*Ece başını çevirdi.*'
        history = [{"role":"bot", "content":previous}]
        fake = FakeColabCapture([previous, previous, '"Hayır." *Ece kapıyı kilitledi.*'])
        br.colab = fake
        self.assertFalse(br.generate_chat_reply({"name":"Ece"}, {"name":"Deniz"}, history, mode="continue")["ok"])
        self.assertEqual(len(fake.calls), 2)
        res = br.generate_chat_reply({"name":"Ece"}, {"name":"Deniz"}, history, "Kapıyı aç.", mode="continue")
        self.assertIn("Hayır", res["content"])
        self.assertIn("Kapıyı aç.", last_user(fake.calls[-1]))
        self.assertNotIn("DEVAM ET", last_user(fake.calls[-1]))

    def scene(self):
        book = {"id": "scene", "name": "Sahne", "meters": [
            {"id": "kariyer", "type": "select", "items": [{"id": "a", "label": "Ev"}]},
            {"id": "loc", "label": "Lokasyon", "type": "select", "default": "ev", "items": [
                {"id": "ev", "label": "Ev"},
                {"id": "out", "label": "Dışarı"},
                {"id": "v", "label": "Valeria/Restoran", "instruction": "Masalar mavi örtülü."},
                {"id": "x", "label": "Ada/Restoran", "revealed": False}]}]}
        return book, {"rulebook_id": "scene", "meters": {"loc": {"selected": "ev", "value": 1}}}

    def test_location_blocks_dialogue_plans_npc_travel_and_model_edits(self):
        br, _ = self._make_bridge()
        book, snap = self.scene()
        book["meter_triggers"] = [{"meter_id":"loc", "triggers":[{"id":"jump", "fire":"always",
            "conditions":[{"meter_id":"loc","op":"selected_is","value":"ev"}],
            "effect":{"kind":"set","selected":"x"}}]}]
        reply = ('*Valeria dışarı çıktı.* "Restorana vardım."'
                 '<rulebook_update>{"meters":{"loc":{"selected":"x"}}}</rulebook_update>')
        for message in ("Valeria nerede?", "Restorana gidelim mi?", "Valeria: Dışarı çıktım.",
                        "Dışarı çıkarım.", "Her sabah dışarı çıkarım.", "Evden çıkmak istiyorum.", "*Valeria dışarı çıktı.*",
                        "*Dışarı çıkılmadı.*", "*Dışarı çıkıldı mı?*", "Valeria dışarıda oturuyor.",
                        "Dün dışarı çıktım.", '"Dışarı çıktım" dedim.', "Dışarı çıkmayı düşünüyorum.",
                        "Restorana gidildi.", "*Valeria evden çıktı ve restorana gitti.*",
                        "Dışarı çıkıldı diye duydum.", "*Evden çıkmadım.*", "*Valeria'nın restoranını aradım.*"):
            with self.subTest(message=message):
                self.assertEqual(br._preview_rulebook_snapshot_for_prompt(book, snap, message), snap)
                _, after = br._extract_and_apply_rulebook_update(reply, book, snap, user_message=message)
                self.assertEqual(after["meters"]["loc"], snap["meters"]["loc"])
        _, cont = br._extract_and_apply_rulebook_update(reply, book, snap, user_message="*Dışarı çıkıldı*",
                                                       is_continuation=True)
        self.assertEqual(cont["meters"]["loc"], snap["meters"]["loc"])
        _, frozen = br._extract_and_apply_rulebook_update(reply, book, snap, user_message="*Dışarı çıkıldı*",
                                                         auto_update=False)
        self.assertEqual(frozen, snap)

    def test_lore_identity_coverage_and_word_boundaries(self):
        br, _ = self._make_bridge()
        intro = "Aynı mahallede büyüdüler. " * 8
        entries = [dict(name="Ece", content=intro+"Pilotluk"), dict(name="Eda", content=intro+"Mühendislik"),
                   dict(name="Can", keywords=["Can"], content="MimarCan"),
                   dict(name="Leyla", keywords=["Leyla"], content="Geçmiş. "*2600+"\nMeslek: Kardiyolog"),
                   dict(name="Ev", keywords=["restoran"], content="Giriş kapısı yeşil."),
                   dict(name="Gizli",content="Özel",secret_for=["Mete"]),
                   dict(name="Kapalı",content="Deneme",enabled=False)]
        trace, report = [], {}
        text = br._collect_lorebook_context([dict(entries=entries)],"Heyecanla restoranda bekliyorum.",
            "Aile","Deniz",priority_text="Ece ve Eda, Leyla’yla tanışın.",ctx_limit=4096,trace_out=trace,report=report)
        for phrase in ("Pilotluk","Mühendislik","Kardiyolog","Giriş kapısı yeşil."):
            self.assertIn(phrase,text)
        for phrase in ("MimarCan","Gizli","Kapalı"):
            self.assertNotIn(phrase,text)
        self.assertEqual((report["full"],report["summary"],report["names"],report["omitted"]),(3,1,1,0))
        self.assertNotIn("Can",{r["name"] for r in trace})
        self.assertIn("MimarCan",br._collect_lorebook_context([dict(entries=entries)],"Can'a sordum.","Aile","Deniz"))

    def test_shared_first_name_does_not_unlock_other_person(self):
        br,_ = self._make_bridge()
        entries=[dict(name="Ece Akın",content="32 yaşında. Avukat.",keywords=["Ece"]),
                 dict(name="Ece Yılmaz",content="43 yaşında. Pilot.",keywords=["Ece"]),
                 dict(name="Hatıra",content="SIR_YILMAZ",secret_for=["Ece Yılmaz"])]
        for name in ("Ece Akın","Ece Yılmaz"):
            br.colab=FakeColabCapture(['*Ece masaya oturdu.* "Buradayım."'])
            result=br.generate_chat_reply(character=dict(name="Aile",type="META"),persona=dict(name="Deniz"),
                history_messages=[], user_message=name+" burada.",lorebooks=[dict(entries=entries)],language="tr")
            text=" ".join(m["content"] for m in br.colab.calls[0]["messages"])
            self.assertEqual("SIR_YILMAZ" in text,name=="Ece Yılmaz")
            self.assertEqual([r["name"] for r in result["lorebook_trace"] if r["reason"]=="scene"],[name])

    def test_direct_relative_profile_without_scene_presence(self):
        br,_ = self._make_bridge()
        entries=[dict(id="a",title="Valeria",text="Valeria 49 yaşında, başhekim.",keywords=["Valeria"]),
                 dict(id="b",name="Maria",content="Maria 31 yaşında, avukat.",keywords=["Maria"]),
                 dict(id="c",name="Derya",content="Gizli meslek",secret_for=["Mete"])]
        links=[dict(a="@a",b="@"+key,left="Abla",right="Kardeş") for key in ("b","c")]
        for mode in ("normal","continue","regenerate"):
            br.colab=FakeColabCapture(['*Valeria konuştu.* "Kardeşim avukat."'])
            question="Valeria, kardeşinin mesleği ne?"
            history=[] if mode=="normal" else [dict(role="user",content=question)]
            if mode=="continue":
                history.append(dict(role="bot",content="Bir düşüneyim."))
            result=br.generate_chat_reply(character=dict(name="Aile",type="META"),persona=dict(name="Deniz"),
                history_messages=history,user_message=question if mode=="normal" else "",mode=mode,
                lorebooks=[dict(entries=entries,social_links=links)],language="tr")
            self.assertTrue(result["ok"])
            message=last_user(br.colab.calls[0])
            self.assertIn("başhekim",message)
            self.assertIn("avukat",message)
            self.assertNotIn("Gizli meslek",message)
            self.assertEqual(result["lorebook_report"]["full"],2)
            self.assertIn({"name":"Maria","reason":"direct_tie","coverage":"full"},result["lorebook_trace"])

    def test_social_map_visibility_and_large_book(self):
        import lore_links
        links = [dict(a="=Kişi " + str(i), b="{{user}}", left="Tanıdık", right="Tanıdık") for i in range(90)]
        links += [dict(a="@v", b="{{char}}", left="Abla", right="Kardeş"),
                  dict(a="@s", b="@v", left="Komşu", right="Komşu")]
        book = dict(entries=[dict(id="v",name="İpek Kaya"),dict(id="s",name="Seda",secret_for=["Ece"])],
                    social_links=links)
        def prompt(person):
            return lore_links.context([book],"Deniz",person,[person],"İpek'i gördün mü?",budget=145)
        self.assertIn('["İpek Kaya", "Abla", "Ada", "Kardeş"]',prompt("Ada"))
        self.assertNotIn("Seda",prompt("Ada"))
        self.assertIn("Seda",prompt("Ece"))
        book["entries"][0]["name"]="İpek Yılmaz"
        self.assertIn("İpek Yılmaz",prompt("Ece"))
        self.assertNotIn("İpek Kaya",prompt("Ece"))

    def test_lorebook_social_map_in_model_requests(self):
        br, db = self._make_bridge()
        book = {"entries":[dict(id="a",name="Valeria"),dict(id="b",name="Mina",enabled=False),
                           dict(id="c",name="Yasemin",secret_for=["Ekin"])],
                "social_links":[dict(a="@a",b="{{user}}",left="Anne",right="Çocuk"),
                                dict(a="@a",b="=Elif",left="Patron",right="Çalışan"),
                                dict(a="@b",b="@a",left="KAPALI",right="X"),
                                dict(a="@c",b="@a",left="GİZLİ",right="Y")]}
        for mode in ("normal", "continue", "regenerate", "disabled"):
            db["lmstudio_settings"]["enable_lorebook"] = mode != "disabled"
            br.colab = FakeColabCapture(['*Valeria masaya oturur.* "Elif, seni dinliyorum."'])
            br.generate_chat_reply(character={"id":"c","name":"Valeria"},persona={"id":"p","name":"Deniz"},
                history_messages=[{"role":"user","content":"Elif burada mı?"}] +
                    ([{"role":"bot","content":"Evet."}] if mode=="continue" else []),
                lorebooks=[book],mode=mode if mode!="disabled" else "normal",
                user_message="" if mode in ("continue","regenerate") else "Merhaba",language="tr")
            request = br.colab.calls[0]
            full = "\n".join(m["content"] for m in request["messages"])
            self.assertNotIn("KAPALI", full)
            self.assertNotIn("GİZLİ", full)
            if mode == "disabled":
                self.assertNotIn("LOREBOOK SOCIAL MAP", full)
                self.assertNotIn("DIRECT TIES", full)
            else:
                self.assertIn("LOREBOOK SOCIAL MAP", full)
                self.assertIn('["Valeria", "Anne", "Deniz", "Çocuk"]', last_user(request))
                self.assertIn('["Valeria", "Patron", "Elif", "Çalışan"]', last_user(request))
                self.assertNotIn('["Deniz", "Arkadaş", "Elif"', full)

    def test_location_preview_matches_commit_and_first_prompt(self):
        br, _ = self._make_bridge()
        book, snap = self.scene()
        message = "*Valeria'nın restorana gidildi.*"
        for raw, expected in [("*Dışarı çıkıldı*", "out"), (message, "v"), ("***Dışarı***", "out"),
                              ("*Dışarı çıkıyorum.*", "out"), ("*Dışarı çıkıldı, sonra eve döndük.*", "ev"),
                              ("***Evden Valeria’nın restoranına geçildi.***", "v"),
                              ("*Ada'nın restoranına vardım.*", "x"),
                              ("*Dışarı çıktım. Eve döndüm.*", "ev")]:
            with self.subTest(raw=raw):
                preview = br._preview_rulebook_snapshot_for_prompt(book, snap, raw)
                _, after = br._extract_and_apply_rulebook_update("*Kapıyı açar.*", book, snap,
                                                                 user_message=raw, allow_utility_audit=False)
                self.assertEqual(preview["meters"]["loc"]["selected"], expected)
                self.assertEqual(preview["meters"], after["meters"])
                self.assertEqual(snap["meters"]["loc"]["selected"], "ev")
        reply = ('*Valeria bir an durup masayı işaret etti.* "Buraya oturabilirsin."'
                 '<rulebook_update>{"meters":{"loc":{"selected":"ev"}}}</rulebook_update>')
        for mode in ("normal", "regenerate", "continue"):
            br.colab = FakeColabCapture([reply])
            history = [] if mode == "normal" else [{"role":"user","content":message}]
            if mode == "continue":
                history.append({"role":"bot","content":"Bekliyorum."})
            result = br.generate_chat_reply(
                character={"id":"c1","name":"Valeria"}, persona={"id":"p1","name":"Deniz"},
                history_messages=history, user_message=message if mode == "normal" else "", mode=mode,
                rulebook_norm=book, rulebook_snapshot=snap, world_state={"location":"Eski konum","time":"18:00"},
                lorebooks=[{"name":"Şehir","entries":[{"name":"Giriş", "keywords":["unusedkey"],
                    "location_keywords":["Restoran"],"content":"Girişte büyük bir akvaryum var."}]}],
                language="tr", inference_model="gemma-4-12b-heretic-Q4_K_M.gguf")
            self.assertTrue(result["ok"])
            label = "Ev" if mode == "continue" else "Valeria/Restoran"
            prompt = [x["content"] for x in br.colab.calls[0]["messages"] if x["role"] == "user"][-1]
            self.assertIn("CURRENT PLAYER LOCATION = " + label, prompt)
            self.assertNotIn("Eski konum", prompt)
            self.assertEqual(result["world_state"]["location"], label)
            if mode != "continue":
                self.assertIn("Masalar mavi örtülü.", prompt)
                self.assertTrue(any(x["reason"] == "location" for x in result["lorebook_trace"]))

    def test_location_ignores_auditor_and_venue_city_suffix(self):
        from unittest.mock import patch
        br, _ = self._make_bridge()
        book, snap = self.scene()
        book["meters"][1]["items"].append({"id":"stadium","label":"Rams Park/İstanbul"})
        book["meters"].append({"id":"puan","type":"number","default":0})
        patch_data = {"meters":{"loc":{"selected":"v"}, "puan":{"delta":3}}}
        with patch.object(br, "_turn_needs_rulebook_audit", return_value=True), patch.object(
                br, "_audit_rulebook_with_utility_llm", return_value=patch_data):
            _, after = br._extract_and_apply_rulebook_update("Tamam.",book,snap,user_message="*İstanbul'a vardım.*")
        self.assertEqual(after["meters"]["loc"]["selected"], "ev")
        self.assertEqual(after["meters"]["puan"]["value"], 3)

    def test_free_text_location_only_changes_on_player_action(self):
        br, _ = self._make_bridge()
        book = {"id":"b","meters":[{"id":"konum","type":"text"}]}
        start = {"meters":{"konum":{"text":"Ev"}}}
        reply = '*Valeria parka gitti.* <rulebook_update>{"konum":"Park"}</rulebook_update>'
        for raw, label in [("Neredesin?", "Ev"), ("*Dışarı çıkıldı*", "Dışarı"),
                           ("*Valeria’nın restoranına gidildi.*", "Valeria’nın restoranı")]:
            _, after = br._extract_and_apply_rulebook_update(reply, book, start, user_message=raw)
            self.assertEqual(after["meters"]["konum"]["text"], label)

    def test_colab_gemma4_dry_sampling_and_400_fallback(self):
        store = {"colab_settings": {"base_url": "https://fake-colab.trycloudflare.com/v1", "selected_model": "gemma-4-12b-heretic-Q4_K_M.gguf"}}
        cb = colab_bridge.ColabLLMBridge(lambda: store, lambda: None)

        sent_payloads = []

        def fake_stream(url, payload, timeout):
            sent_payloads.append(copy.deepcopy(payload))
            return True, {"model": payload["model"], "choices": [{"message": {"content": "Tamam."}}], "usage": {"completion_tokens": 5}}, 200

        cb._probe_server_caps = lambda u, force=False: {"is_kobold": True, "jinja": True, "tmpl_style": "gemma4"}
        cb._http_chat_stream = fake_stream

        res = cb.complete_messages(
            messages=[{"role": "user", "content": "Merhaba"}],
            requested_model="gemma-4-12b-heretic-Q4_K_M.gguf",
            temperature=1.0,
            top_p=0.95,
            top_k=40,
            repeat_penalty=1.15,
            dry_boost=0.30,
        )
        self.assertTrue(res["ok"])
        p = sent_payloads[0]
        # Turkish-morphology-safe Gemma 4 sampling: dry_allowed_length=5, min_p=0.10, gentle repeat_penalty (<=1.04),
        # NO presence_penalty/frequency_penalty stacked on DRY, punctuation sequence breakers, temp <= 0.84!
        self.assertEqual(p["min_p"], 0.10)
        self.assertEqual(p["dry_allowed_length"], 5)
        self.assertEqual(p["dry_base"], 1.75)
        self.assertEqual(p["dry_penalty_last_n"], 1024)
        self.assertIn(".", p["dry_sequence_breakers"])
        self.assertIn(",", p["dry_sequence_breakers"])
        self.assertGreaterEqual(p["dry_multiplier"], 0.60)
        self.assertLessEqual(p["dry_multiplier"], 0.75)
        self.assertNotIn("frequency_penalty", p)
        self.assertNotIn("presence_penalty", p)
        self.assertLessEqual(p["repeat_penalty"], 1.04)
        self.assertEqual(res["sampling"]["repeat_penalty"], p["repeat_penalty"])
        self.assertLessEqual(p["temperature"], 0.84)
        self.assertGreaterEqual(p["top_k"], 50)
        self.assertLessEqual(p["top_p"], 0.92)

        # top_k=0 on Gemma 4 MUST still enforce top_k=64 (never unbounded 262k vocab!) and normal-turn DRY must stay gentle (0.30)
        res_tk0 = cb.complete_messages(
            messages=[{"role": "user", "content": "Selam"}],
            requested_model="Gemma 4 26B-A4B Ultra-Heretic",
            temperature=0.80,
            top_p=0.90,
            top_k=0,
            repeat_penalty=1.06,
            dry_boost=0.0,
        )
        self.assertTrue(res_tk0["ok"])
        p0 = sent_payloads[1]
        self.assertEqual(p0["top_k"], 64)
        self.assertEqual(p0["dry_multiplier"], 0.30)
        self.assertNotIn("presence_penalty", p0)
        self.assertEqual(p0["temperature"], 0.80)

        # Verify HTTP 400 strips DRY/extended fields cleanly on strict servers
        fallback_payloads = []

        def fake_stream_400(url, payload, timeout):
            fallback_payloads.append(copy.deepcopy(payload))
            if "dry_multiplier" in payload:
                return False, {"error": {"message": "unknown field dry_multiplier"}}, 400
            return True, {"model": payload["model"], "choices": [{"message": {"content": "OK"}}]}, 200

        cb._http_chat_stream = fake_stream_400
        res2 = cb.complete_messages(messages=[{"role": "user", "content": "Test"}], requested_model="gemma-4-12b-heretic-Q4_K_M.gguf", temperature=0.85)
        self.assertTrue(res2["ok"])
        self.assertEqual(len(fallback_payloads), 2)
        self.assertNotIn("dry_multiplier", res2["sampling"])
        self.assertNotIn("dry_multiplier", fallback_payloads[1])
        self.assertNotIn("min_p", fallback_payloads[1])
        self.assertEqual(fallback_payloads[1]["top_k"], 64)
        self.assertEqual(res2["sampling"]["top_k"], 64)

    def test_gemma_sampling_boundaries_and_stream_retry(self):
        cb = colab_bridge.ColabLLMBridge(lambda: {}, lambda: None)
        for temp, k, expected, top_p, rp, boost in (
            (0.0, None, 64, 0.1, None, 0),
            (0.40, 0, 64, 0.99, 0.8, 0.5),
            (0.44, 1, 50, 0.91, 1.02, 0),
            (0.47, 80, 80, 0.99, 1.03, 0),
            (1.3, -1, 64, 0.8, 1.3, 0.5),
        ):
            with self.subTest(temperature=temp, top_k=k):
                with patch.object(cb, "_http_chat_stream", side_effect=[
                    (False, {"error": "unsupported chat_template_kwargs"}, 422),
                    (False, {}, 405),
                ]) as stream, patch.object(cb, "_http_json", return_value=(True, {}, 200)) as plain:
                    ok, data, _ = cb._single_completion(
                        "https://example.invalid/v1", "gemma-4-12b", [], 64,
                        temp, top_p, k, rp, [], 1, caps={"is_kobold": True, "jinja": True},
                        dry_boost=boost,
                    )
                self.assertTrue(ok)
                self.assertEqual(stream.call_count, 2)
                self.assertEqual(plain.call_count, 1)
                self.assertEqual(data["_meirchat_sampling"]["top_k"], expected)
                for call in stream.call_args_list + plain.call_args_list:
                    p = call.kwargs["payload"]
                    self.assertEqual(p["top_k"], expected)
                    self.assertEqual(p["top_p"], max(0.88, min(0.92, top_p)))
                    self.assertLessEqual(p["temperature"], 0.84)
                    self.assertEqual(p["min_p"], 0.10)
                    self.assertEqual(p["repeat_penalty"], max(1.01, min(1.04, rp or 1.01)))
                    self.assertEqual(p["rep_pen_range"], 512)
                    self.assertEqual(p["dry_multiplier"], 0.75 if boost else 0.30)
                    self.assertEqual(p["dry_allowed_length"], 5)
                    self.assertEqual(p["dry_penalty_last_n"], 1024)
                    self.assertEqual(p["dry_sequence_breakers"], ["\n", ":", '"', "*", ".", ",", "!", "?", "—", "…"])
                    self.assertNotIn("presence_penalty", p)
                    self.assertNotIn("frequency_penalty", p)
                self.assertNotIn("chat_template_kwargs", plain.call_args.kwargs["payload"])
                self.assertFalse(plain.call_args.kwargs["payload"]["stream"])

    def test_gemma_vision_sampling_and_other_models(self):
        store = {"colab_settings": {"base_url": "https://example.invalid/v1",
                                    "selected_model": "gemma-4-12b"}}
        cb = colab_bridge.ColabLLMBridge(lambda: store, lambda: None)
        with patch.object(cb, "is_vision_model", return_value=True), patch.object(
            cb, "_http_json", side_effect=[
                (False, {"error": "unknown field chat_template_kwargs"}, 400),
                (True, {"choices": [{"message": {"content": "Mavi bir gökyüzü."}}]}, 200),
            ],
        ) as send:
            self.assertTrue(cb.describe_image("data:,test", "Anlat")[0])
        self.assertEqual(send.call_count, 2)
        for call in send.call_args_list:
            payload = call.kwargs["payload"]
            self.assertEqual(payload["top_k"], 64)
            self.assertEqual(payload["dry_multiplier"], 0.30)
            self.assertEqual(payload["temperature"], 0.2)
        with patch.object(cb, "_http_chat_stream", return_value=(True, {}, 200)) as stream:
            cb._single_completion("https://example.invalid/v1", "qwen", [], 64,
                                  0.2, 0.7, 5, None, [], 1, caps={})
        payload = stream.call_args.kwargs["payload"]
        self.assertEqual(payload["top_k"], 5)
        self.assertEqual(payload["top_p"], 0.7)
        self.assertNotIn("dry_multiplier", payload)
        self.assertNotIn("repeat_penalty", payload)

    def test_rule_migration_adds_reactive_anti_loop_preserves_custom(self):
        br, store = self._make_bridge({
            "lmstudio_settings": {
                "rp_rules": [
                    {"id": "rule-director-mode", "title": "Dir", "text": "Karakterlerin kişiliğine sadık kal; kart dışı ani dönüşüm yalnızca `/cmd ...` eski metin", "enabled": True, "scope": "all"},
                    {"id": "custom-user-1", "title": "Benim Kuralım", "text": "Özel kullanıcı kuralı dokunulmasın.", "enabled": True, "scope": "all"},
                ],
            }
        })
        s = br.get_settings()
        ids = [r["id"] for r in s["rp_rules"]]
        self.assertIn("rule-reactive-world-anti-loop", ids)
        self.assertIn("custom-user-1", ids)
        dir_r = next(r for r in s["rp_rules"] if r["id"] == "rule-director-mode")
        self.assertIn("polis/155/112", dir_r["text"])
        cust_r = next(r for r in s["rp_rules"] if r["id"] == "custom-user-1")
        self.assertEqual(cust_r["text"], "Özel kullanıcı kuralı dokunulmasın.")

    def test_police_event_recency_layout_and_ignored_event_auto_repair(self):
        br, _ = self._make_bridge()
        # 1st reply completely ignores the police call; 2nd reply reacts viscerally to the police call!
        fake_colab = FakeColabCapture([
            '*Eric arkasına yaslanıp sırıttı, bardağı salladı.*\n\nEric: "Yemeği ne zaman hazır ediyorsunuz, acıktım. Masaya biraz daha ekmek getirin de keyfimiz yerine gelsin."',
            '*Eric bir anda donakaldı, yüzünün rengi bembeyaz kesildi ve telefonu kapmak için ileri atıldı.*\n\nEric: "Polisi mi aradın lan sen?! Kapat o telefonu hemen! Başımı belaya sokacaksın, ekipler gelmeden buradan çıkmam lazım!"',
        ])
        br.colab = fake_colab

        ch = {"id": "c1", "name": "Eric", "persona": "Sert ve bencil adam."}
        per = {"id": "p1", "name": "Deniz", "description": "22 yaşında."}
        hist = [
            {"role": "bot", "content": '*Eric gözlerini kısarak derin bir nefes aldı.*\n\nEric: "Beni dinleyeceksin."'},
            {"role": "user", "content": "Beni rahat bırak."},
            {"role": "bot", "content": '*Eric gözlerini kısarak derin bir nefes aldı.*\n\nEric: "Hiçbir yere gidemezsin."'},
        ]
        user_msg = '*Telefonu çıkarıp 155\'i ararım.* "Alo, polis mi? Evde tehdit ediliyorum, acil ekip gönderin!"'

        res = br.generate_chat_reply(
            character=ch,
            persona=per,
            history_messages=hist,
            user_message=user_msg,
            world_state={"location": "Salon", "time": "21:10"},
            phone_context="  * [RECENT CALL ENDED] Polis İmdat (155): Ekipler yolda.",
            mode="normal",
            language="tr",
            inference_model="gemma-4-12b-heretic-Q4_K_M.gguf",
        )
        self.assertTrue(res["ok"])
        # Must have retried because draft 1 completely ignored the police call!
        self.assertEqual(len(fake_colab.calls), 2)
        # Check Gemma 4 SWA recency layout on call 1: context BEFORE user's action, IMMEDIATE REACTION LOCK AFTER!
        first_user_prompt = [m for m in fake_colab.calls[0]["messages"] if m.get("role") == "user"][-1]["content"]
        pos_ctx = first_user_prompt.find("[ACTIVE SCENE CONTEXT")
        pos_action = first_user_prompt.find(">>> Deniz — SON HAMLE")
        pos_verbatim = first_user_prompt.find("155'i ararım")
        pos_lock = first_user_prompt.find("[IMMEDIATE REACTION LOCK")
        self.assertTrue(0 <= pos_ctx < pos_action < pos_verbatim < pos_lock, "User action MUST sit below heavy context and immediately above compact reaction lock!")
        self.assertIn("RECENT CALL ENDED", first_user_prompt)
        lock = first_user_prompt[pos_lock:]
        self.assertIn("acil yardım çağrısına", lock)
        self.assertIn("Tekrarlama:", lock)
        self.assertNotIn("CRITICAL EMERGENCY", lock)
        self.assertNotIn("BANNED OVERUSED", lock)
        # Check retry boosted DRY and contained the explicit police-ignored correction
        self.assertEqual(fake_colab.calls[1]["dry_boost"], 0.20)
        retry_user_prompt = [m for m in fake_colab.calls[1]["messages"] if m.get("role") == "user"][-1]["content"]
        self.assertIn("CRITICAL USER EVENT IGNORED", retry_user_prompt)
        # Final reply MUST be the repaired police-reacting reply!
        self.assertIn("Polisi mi aradın", res["content"])

    def test_normal_mode_repetition_guard_repairs_loop_with_dry_boost(self):
        br, _ = self._make_bridge()
        repeated_draft = '*Valeria soğumuş kahve fincanını masaya bırakıp gözlerini kısarak baktı.*\n\nValeria: "Sana kaç kez söyledim, bu konuyu burada kapatıyoruz ve bir daha açmıyoruz. Artık laf dinle ve işine bak."'
        fresh_draft = '*Valeria anahtarlarını çantasından çıkarıp kapıya doğru yürüdü, omzunun üstünden ters bir bakış attı.*\n\nValeria: "Madem ısrar ediyorsun, git kendi gözlerinle gör bakalım. Ben artık kimsenin peşinden koşup açıklama yapacak hâlde değilim, kapıyı da çekip çıkıyorum."'
        fake_colab = FakeColabCapture([repeated_draft, fresh_draft])
        br.colab = fake_colab

        ch = {"id": "c2", "name": "Valeria", "persona": "Dobra kadın."}
        per = {"id": "p1", "name": "Deniz", "description": "22 yaşında."}
        hist = [
            {"role": "bot", "content": repeated_draft},
            {"role": "user", "content": "Peki neden saklıyorsun?"},
        ]

        res = br.generate_chat_reply(
            character=ch,
            persona=per,
            history_messages=hist,
            user_message="Gerçeği söyle artık.",
            mode="normal",
            language="tr",
            inference_model="gemma-4-12b-heretic-Q4_K_M.gguf",
        )
        self.assertTrue(res["ok"])
        self.assertEqual(len(fake_colab.calls), 2)
        self.assertEqual(fake_colab.calls[1]["dry_boost"], 0.30)
        retry_rep_prompt = [m for m in fake_colab.calls[1]["messages"] if m.get("role") == "user"][-1]["content"]
        self.assertIn("REPETITION FIX", retry_rep_prompt)
        self.assertIn("anahtarlarını çantasından", res["content"])

    def test_turkish_director_checks_each_quote_and_visible_prose_only(self):
        br, _ = self._make_bridge()
        settings = br.get_settings()

        def check(body, tr=True, strict=True):
            return br._director_check(body, settings, True, False, tr, True, strict_tr=strict)[0]

        mixed = 'Ece: “Kim geldi?” *Mert içeri baktı.* “Henüz bilmiyorum.”'
        self.assertIn("konuşmacı adı", check(mixed))
        self.assertIn("konuşmacı adı", check('Ece: "Dur." "Beni dinle."'))
        for name in ("Aile", "İsim"):
            self.assertIn("konuşmacı adı", check(f'{name}: "Merhaba."'))
        self.assertFalse(check('Ece: "Kim geldi?" Mert: *Döndü.* "Henüz bilmiyorum."'))
        for bad in ('Ece: "Sen ne hakkın var bunu söylemeye?"',
                    'Ece: "Ben kimin iznine mi ihtiyacım var?"',
                    '*Yumruğuyla masaya yumruk attı.*'):
            self.assertIn("Türkçe anlatım", check(bad))
            self.assertNotIn("Türkçe anlatım", check(bad, tr=False))
            self.assertNotIn("Türkçe anlatım", check(bad, strict=False))
        self.assertIn("Türkçe anlatım", check('Ece: "What would you do?"'))
        self.assertFalse(check('Ece: "The Beatles dinler misin?"'))
        self.assertIn("Türkçe anlatım", check('*Zaman durmuş gibiydi. Sözleri havada asılı kaldı.*'))
        good = 'Ece: "Bunu söylemeye ne hakkın var? Kimin iznine ihtiyacım var?"'
        self.assertFalse(check(good + '<memory_add>Sen ne hakkın var</memory_add>'))
        self.assertEqual(br._layout_dialogue('*Ece döndü.* "Gel." *Bekledi.*', "Ece"),
                         '*Ece döndü.*\nEce: "Gel."\n*Bekledi.*')
        self.assertEqual(br._layout_dialogue('Ece: "Dur." *Mert döndü.* "Ne?"'),
                         'Ece: "Dur."\n*Mert döndü.*\n"Ne?"')
        self.assertEqual(br._layout_dialogue('*Tabelada "Giriş" yazıyordu.*', "Ece"),
                         '*Tabelada "Giriş" yazıyordu.*')

    def test_qwen_turkish_family_turn_rewrites_once_and_preserves_player(self):
        br, _ = self._make_bridge()
        draft = ('*Ece fincanı masaya bıraktı.* “Ben kimin iznine mi ihtiyacım var ki evime gireyim?” '
                 '*Mert araya girdi.* “Peki sen ne hakkın var bunu sormaya?”')
        good = ('*Ece fincanı masaya bıraktı.* Ece: “Kendi evime gelmek için izin mi alacağım?” '
                'Mert: “Bunu sormaya ne hakkın var?”')

        def run(revision):
            br.colab = FakeColabCapture([draft, revision])
            res = br.generate_chat_reply(
                {"name": "Aile", "persona": "Aynı evi paylaşan iki yetişkin."},
                {"name": "Deniz"}, [], user_message="Neden haber vermedin? Misafirler kim?",
                language="tr", inference_model="colab::Qwen3.5-text-9B-NSFW-RP-RolePlay.Q4_K_M.gguf")
            self.assertTrue(res["ok"], res.get("error"))
            self.assertEqual(len(br.colab.calls), 2)
            self.assertIn("Qwen3.5", br.colab.calls[0]["requested_model"])
            self.assertIn("Sözlü bir tartışmada", last_user(br.colab.calls[0]))
            self.assertIn("Türkçe anlatım", last_user(br.colab.calls[1]))
            self.assertIn("konuşmacı adı", last_user(br.colab.calls[1]))
            return res["content"]

        self.assertIn('\nEce: "Kendi evime gelmek için izin mi alacağım?"\nMert:', run(good))
        self.assertTrue(br._last_telemetry["director"]["repaired"])
        self.assertNotIn("Deniz:", run(good.replace("Mert:", "Deniz:")))
        self.assertFalse(br._last_telemetry["director"]["repaired"])
        self.assertIn("konuşmacı adı", br._last_telemetry["director"]["violations"])

    def test_turkish_repair_timeout_keeps_ambiguous_scene_unassigned(self):
        br, _ = self._make_bridge()
        br.colab = FakeColabCapture([])
        draft = '*Kapı açıldı.* "Kim geldi?"'
        with patch.object(br.colab, "complete_messages", side_effect=[
                {"ok": True, "content": draft}, TimeoutError()]) as provider:
            result = br.generate_chat_reply({"name": "Aile"}, {"name": "Deniz"}, [],
                                            user_message="Kapı çaldı.", language="tr")
        self.assertTrue(result["ok"])
        self.assertEqual(provider.call_count, 2)
        self.assertEqual(result["content"], '*Kapı açıldı.*\n"Kim geldi?"')
        self.assertIn("konuşmacı adı", br._last_telemetry["director"]["violations"])

    def test_speaker_name_prefixes_prompt_director_and_normalizer(self):
        br, _ = self._make_bridge()
        settings = br.get_settings()
        settings["rp_strictness"] = "ironclad"

        # 1. Normalizer cleans spaced/dashed/styled speaker prefixes cleanly
        self.assertEqual(br._normalize_spicychat_formatting('Valeria : "Gel buraya."'), 'Valeria: "Gel buraya."')
        self.assertEqual(br._normalize_spicychat_formatting('Valeria — "Gel buraya."'), 'Valeria: "Gel buraya."')
        self.assertEqual(br._normalize_spicychat_formatting('Valeria - "Gel buraya."'), 'Valeria: "Gel buraya."')
        self.assertEqual(br._normalize_spicychat_formatting('**Valeria:** "Gel buraya."'), 'Valeria: "Gel buraya."')
        self.assertEqual(br._normalize_spicychat_formatting('Valeria: *"Gel buraya."*'), 'Valeria: "Gel buraya."')
        self.assertEqual(
            br._normalize_spicychat_formatting('*Valeria güldü.* Valeria : "Gel buraya."'),
            '*Valeria güldü.* Valeria: "Gel buraya."',
        )

        # 2. _director_check flags missing speaker names in multi-character scenes and passes named lines
        nameless = '*Valeria kapıyı araladı.*\n"İçeri gel, üşüyeceksin."'
        half_named = '*Valeria kapıyı araladı.* Valeria: "İçeri gel."\n*Mert başını çevirdi.*\n"Geç kaldın."'
        named_ok = '*Valeria kapıyı araladı.* Valeria: "İçeri gel, üşüyeceksin."'
        named_action_ok = 'Valeria: *Kapıyı araladı.* "İçeri gel, üşüyeceksin."'
        self.assertIn("konuşmacı adı", br._director_check(nameless, settings, True, False, True, True)[0])
        self.assertIn("konuşmacı adı", br._director_check(half_named, settings, True, False, True, True)[0])
        self.assertEqual(br._director_check(named_ok, settings, True, False, True, True)[0], [])
        self.assertEqual(br._director_check(named_action_ok, settings, True, False, True, True)[0], [])

        # 3. End-to-end multi-NPC repair: nameless draft gets repaired with speaker prefixes & Turkish recency lock
        br.colab = FakeColabCapture([
            '*Valeria fincanı masaya koydu.*\n"Neden bu kadar geç kaldın?"',
            '*Valeria fincanı masaya koydu.* Valeria: "Neden bu kadar geç kaldın?"',
        ])
        res = br.generate_chat_reply(
            character={"id": "sim1", "name": "Aile", "type": "META", "persona": "## Valeria\n42 yaşında."},
            persona={"id": "p1", "name": "Deniz"},
            history_messages=[{"role": "bot", "content": '*Mert kapıyı açtı.* Mert: "Hoş geldin."'}],
            user_message="Valeria neredesin?",
            mode="normal",
            language="tr",
        )
        self.assertTrue(res["ok"])
        self.assertEqual(len(br.colab.calls), 2)
        first_tail = last_user(br.colab.calls[0])
        self.assertIn("BİÇİM & KONUŞMACI ADI", first_tail)
        self.assertIn('İsim: "..."', first_tail)
        self.assertNotIn("Story ceiling:", first_tail)
        self.assertIn("konuşmacı adı", last_user(br.colab.calls[1]))
        self.assertIn('Valeria: "Neden bu kadar geç kaldın?"', res["content"])

    def test_kv_prefix_cache_stability_across_dynamic_turns(self):
        br, _ = self._make_bridge()
        br.colab = FakeColabCapture([
            '*Ece gülümsedi.* Ece: "Hoş geldin, otur lütfen."',
            '*Ece kahve uzattı.* Ece: "Kahveni şekerli mi içersin?"',
        ])
        char = {"id": "c1", "name": "Ece", "persona": "Ece sakin ve gözlemci bir mimar."}
        persona = {"id": "p1", "name": "Deniz"}
        rb_norm = {
            "enabled": True,
            "meters": [{"id": "m_para", "label": "Bakiye", "type": "number", "unit": "TL", "default": 500}],
            "clock": {"enabled": True},
        }
        snap1 = {"meters": {"m_para": {"value": 500}}, "clock": {"at": "2026-05-01T14:00"}}
        snap2 = {"meters": {"m_para": {"value": 420}}, "clock": {"at": "2026-05-01T14:15"}}
        lore = [{"entries": [{"id": "e1", "name": "Kahve", "keys": ["kahve"], "content": "Ece filtre kahve sever.", "enabled": True}]}]
        mems1 = [{"id": "mem1", "content": "Deniz dün eve anahtar bıraktı.", "owners": ["Deniz", "Ece"]}]
        mems2 = mems1 + [{"id": "mem2", "content": "Deniz 80 TL kahve aldı.", "owners": ["Deniz", "Ece"]}]

        hist1 = [{"role": "bot", "content": '*Ece kapıyı açtı.* Ece: "Geldin mi?"'}]
        r1 = br.generate_chat_reply(
            character=char, persona=persona, history_messages=hist1,
            user_message="Merhaba Ece, nasılsın?", lorebooks=lore,
            rulebook_norm=rb_norm, rulebook_snapshot=snap1, memories=mems1,
            world_state={"location": "Salon", "time": "14:00"}, language="tr",
        )
        self.assertTrue(r1["ok"], r1.get("error"))

        hist2 = hist1 + [
            {"role": "user", "content": "Merhaba Ece, nasılsın?"},
            {"role": "bot", "content": r1["content"]},
        ]
        r2 = br.generate_chat_reply(
            character=char, persona=persona, history_messages=hist2,
            user_message="Bana bir kahve yapar mısın?", lorebooks=lore,
            rulebook_norm=rb_norm, rulebook_snapshot=snap2, memories=mems2,
            world_state={"location": "Mutfak", "time": "14:15"}, language="tr",
        )
        self.assertTrue(r2["ok"], r2.get("error"))
        self.assertEqual(len(br.colab.calls), 2)

        msgs1 = br.colab.calls[0]["messages"]
        msgs2 = br.colab.calls[1]["messages"]
        # System prompt + all prior history prefix MUST remain 100% byte-for-byte identical for KV cache hits!
        self.assertEqual(msgs1[0]["content"], msgs2[0]["content"])
        self.assertEqual(msgs1[1]["content"], msgs2[1]["content"])
        # Dynamic state (Rulebook, Lorebook, Memory, Location) must appear in the live turn tail!
        tail2 = last_user(br.colab.calls[1])
        self.assertIn("420", tail2)
        self.assertIn("filtre kahve", tail2)
        self.assertIn("80 TL kahve", tail2)
        self.assertIn("Mutfak", tail2)

    def test_non_gemma_kobold_anti_loop_sampling(self):
        cb = colab_bridge.ColabLLMBridge(lambda: {}, lambda: None)
        with patch.object(cb, "_http_chat_stream", return_value=(True, {}, 200)) as stream:
            ok, data, _ = cb._single_completion(
                "https://example.invalid/v1", "Qwen3.5-9B-NSFW-RP-i1-IQ4_XS.gguf", [], 300,
                0.78, 0.90, 0, 1.10, [], 1, caps={"is_kobold": True, "jinja": True},
                dry_boost=0.0,
            )
        self.assertTrue(ok)
        p = stream.call_args.kwargs["payload"]
        self.assertEqual(p["top_k"], 64)
        self.assertEqual(p["min_p"], 0.10)
        self.assertEqual(p["dry_multiplier"], 0.0)
        self.assertEqual(p["dry_allowed_length"], 6)
        self.assertEqual(p["rep_pen_range"], 384)
        self.assertEqual(p["repeat_penalty"], 1.03)
        self.assertNotIn("presence_penalty", p)
        with patch.object(cb, "_http_chat_stream", return_value=(True, {}, 200)) as stream2:
            cb._single_completion(
                "https://example.invalid/v1", "Peach-2.0-9B-RP", [], 300,
                0.80, 0.90, 0, None, [], 1, caps={"is_kobold": True, "jinja": True},
                dry_boost=0.30,
            )
        p2 = stream2.call_args.kwargs["payload"]
        self.assertEqual(p2["top_k"], 64)
        self.assertEqual(p2["dry_multiplier"], 0.27)
        self.assertEqual(p2["dry_allowed_length"], 6)
        self.assertEqual(p2["repeat_penalty"], 1.02)

        # Verify OpenRouter & NVIDIA also cap Turkish-hostile penalties safely
        orb = openrouter_bridge.OpenRouterBridge(lambda: {}, lambda: None)
        with patch.object(orb, "_http_json", return_value=(True, {"choices": [{"message": {"content": "ok"}}]}, 200)) as send_or:
            orb._single_completion("nvidia/nemotron-3.5-super-vl:free", [{"role": "user", "content": "hi"}], 64, 0.8, 0.9, [], True, 15, repeat_penalty=1.12)
        op = send_or.call_args.kwargs["payload"]
        self.assertLessEqual(op["repetition_penalty"], 1.05)
        self.assertNotIn("presence_penalty", op)

        nvb = nvidia_bridge.NvidiaBridge(lambda: {}, lambda: None)
        with patch.object(nvb, "_http_json", return_value=(True, {"choices": [{"message": {"content": "ok"}}]}, 200)) as send_nv:
            nvb._single_completion("nvidia/nemotron-3.5-super-vl-120b-a12b", [{"role": "user", "content": "hi"}], 64, 0.8, 0.9, [], True, 15, repeat_penalty=1.12)
        np_ = send_nv.call_args.kwargs["payload"]
        self.assertLessEqual(np_["frequency_penalty"], 0.06)
        self.assertNotIn("presence_penalty", np_)

        # Verify deterministic garble detector catches stuttered syllables, q4_0 suffix drift & mid-word ** tokens
        br, _ = self._make_bridge()
        st = br.get_settings()
        st["rp_strictness"] = "strict"
        self.assertIn("Türkçe anlatım", br._director_check('Valeria: "Tom, sen delelelelelelelelelelerlesin."', st, True, False, True, True)[0])
        self.assertIn("Türkçe anlatım", br._director_check('Eric: "Sakinlikimle gururu**urum Valeria."', st, True, False, True, True)[0])
        self.assertIn("Türkçe anlatım", br._director_check('*Valeria, Anya\'nıninle yüzüne baktı.* Tom: "Annemleinleinleinlelelele."', st, True, False, True, True)[0])
        self.assertIn("Türkçe anlatım", br._director_check('*Anya Petrova 짓, 15歳 녀가.* Valeria: "妳 說의 헷의."', st, True, False, True, True)[0])
        self.assertEqual(br._director_check('Eric: "Sakinliğimle gurur *duyuyorum* Valeria."', st, True, False, True, True)[0], [])

    def test_multi_npc_recency_lock_names_and_intra_reply_loop_repair(self):
        br, _ = self._make_bridge()
        looped = (
            '*Eric masaya baktı.*\n'
            '"Sen benim hayatımı etkiliyor musun? Hayır, ama senin burada olman ne kadar önemli? Çok önemli değil."\n'
            '*Anya ona döndü.*\n'
            '"Çalışıyorum, biliyorsun. Evde kalıp seni beklemek yerine işime odaklanıyorum ki daha fazla kazanayım, senin için."\n'
            '*Valeria sustu.*\n'
            '"Artık senin gibi bencil biriyle uğraşmam gerekmiyor."\n'
            '*Eric başını kaldırdı.*\n'
            '"Benim hayatım seni etkilemiyor, doğru mu? Senin burada olman ne kadar önemli?"\n'
            '*Anya nefes verdi.*\n'
            '"Çalışıyorum, biliyorsun. Evde kalıp seni beklemek yerine işime dikkat veriyorum ki daha fazla kazanayım, senin için."\n'
            '*Eric omuz silkti.*\n'
            '"Önemli olan şu ki, artık senin gibi bencil biriyle uğraşamam."'
        )
        is_intra, score_intra, snips = br._find_intra_reply_dupes(looped)
        self.assertTrue(is_intra, f"Expected intra-reply loop detection, got score={score_intra}")
        self.assertTrue(snips)
        self.assertTrue(br._is_repetitive_continuation([], looped)[0])

        clean_fixed = (
            '*Eric bakışlarını kaçırdı.*\n'
            'Eric: "Bu akşam dışarı çıkacağım, beni beklemeyin."\n'
            '*Anya defterini kapattı.*\n'
            'Anya: "Ne zaman döneceğini bari söyle."'
        )
        self.assertFalse(br._find_intra_reply_dupes(clean_fixed)[0])

        br.colab = FakeColabCapture([looped, clean_fixed])
        char = {
            "id": "sim_fam",
            "name": "Aile",
            "type": "META",
            "persona": (
                "## Eric\n48 yaşında, işine odaklı ve sert mizaçlı baba.\n"
                "## Anya\n19 yaşında, duygusal ve doğrudan konuşan kız kardeş.\n"
                "## Valeria\n44 yaşında, evi ayakta tutmaya çalışan sabırlı anne."
            ),
        }
        res = br.generate_chat_reply(
            character=char,
            persona={"id": "p1", "name": "Deniz"},
            history_messages=[],
            user_message="Eric, Anya ve Valeria neden tartışıyorsunuz?",
            mode="normal",
            language="tr",
        )
        self.assertTrue(res["ok"], res.get("error"))
        self.assertGreaterEqual(len(br.colab.calls), 2)
        first_tail = last_user(br.colab.calls[0])
        self.assertIn('İsim: "..."', first_tail)
        self.assertIn('Eric: "..."', first_tail)
        self.assertIn('Anya: "..."', first_tail)
        self.assertIn('İsimsiz', first_tail)
        self.assertIn('Eric: "Bu akşam dışarı çıkacağım, beni beklemeyin."', res["content"])
        self.assertIn('Anya: "Ne zaman döneceğini bari söyle."', res["content"])

        # Confirm Turbo T4 UI preset keeps strict speaker/format checks enabled
        ui_js = (ROOT / "meirchat" / "lmstudio-ui.js").read_text(encoding="utf-8")
        self.assertIn('rp_strictness: key === "turbo" ? "strict" : "ironclad"', ui_js)

    def test_photo2_paragraph_spacing_template_and_meta_leak_guard(self):
        br, _ = self._make_bridge()
        settings = br.get_settings()
        settings["rp_strictness"] = "strict"

        # 1. Photo 1 style draft: meta thought-stream leak + cramped lines + nameless dialogue
        photo1_bad = (
            "*Eric'in yüzü donup kalır.*\n"
            '"Ben sana yalan söylemedim."\n'
            "*Yumuşak bir tonla devam eder.*\n"
            '"Lütfen sakin ol."\n'
            "*Aşağıdaki düşünce akışı karakterin iç dünyasını yansıtır:*\n"
            '"Ne kadar da çocuksu görünüyor şu an."'
        )
        faults, _ = br._director_check(photo1_bad, settings, True, False, True, True)
        self.assertIn("meta sızıntı", faults)
        self.assertIn("konuşmacı adı", faults)

        # Normalizer strips meta header & formats multi-block replies with blank lines (Photo 2 style)
        normed = br._normalize_spicychat_formatting(photo1_bad, is_simulator=True)
        self.assertNotIn("Aşağıdaki düşünce akışı", normed)
        self.assertIn('*Eric\'in yüzü donup kalır.*\n\n"Ben sana yalan söylemedim."', normed)

        # Multi-NPC Photo 2 reply preserves blank-line spacing & passes director check cleanly
        photo2_good = (
            "*Valeria elindeki kadehi masanın üzerine sertçe bırakıyor.*\n"
            'Valeria: "Gitmekten bahsediyorsan, kapıyı sana kapatmayacağım."\n'
            "*Eric koltuğunda hafifçe öne doğru eğiliyor.*\n"
            'Eric: "Önemli olan burada ne yaşandığı."'
        )
        normed_p2 = br._normalize_spicychat_formatting(photo2_good, is_simulator=True)
        self.assertIn('\n\nValeria: "', normed_p2)
        self.assertIn('\n\n*Eric koltuğunda', normed_p2)
        self.assertIn('\n\nEric: "', normed_p2)
        self.assertEqual(br._director_check(normed_p2, settings, True, False, True, True)[0], [])

        # Short 2-line replies remain single-newline (no unexpected break)
        self.assertEqual(br._normalize_spicychat_formatting('*Kapı açıldı.*\n"Kim geldi?"'), '*Kapı açıldı.*\n"Kim geldi?"')

        # 2. Recency lock shows Photo 2 blank-line skeleton with active scene NPC names
        br.colab = FakeColabCapture([photo2_good])
        char = {
            "id": "sim_p2",
            "name": "Aile",
            "type": "META",
            "persona": (
                "## Valeria\n44 yaşında, evi ayakta tutmaya çalışan sabırlı anne.\n"
                "## Eric\n48 yaşında, işine odaklı ve kontrollü baba."
            ),
        }
        res = br.generate_chat_reply(
            character=char,
            persona={"id": "p1", "name": "Anya"},
            history_messages=[],
            user_message="Valeria ve Eric, sabah gideceğim!",
            world_state={"location": "Salon", "time": "22:03"},
            mode="normal",
            language="tr",
        )
        self.assertTrue(res["ok"], res.get("error"))
        tail = last_user(br.colab.calls[0])
        self.assertIn("PARAGRAF DÜZENİ (HER BLOK ARASINDA BOŞ SATIR)", tail)
        self.assertIn('Valeria: "..."\n\n', tail)
        self.assertIn('Eric: "..."', tail)
        self.assertIn("Aşağıdaki düşünce akışı", tail)
        # User's live message must sit BELOW heavy style/format rules and right ABOVE a compact reaction lock!
        pos_style = tail.find("[SAHNE DÜZENİ & BİÇİM:")
        pos_live = tail.find(">>> Anya — SON HAMLE")
        pos_msg = tail.find("sabah gideceğim!")
        pos_lock = tail.find("[IMMEDIATE REACTION LOCK")
        self.assertTrue(0 <= pos_style < pos_live < pos_msg < pos_lock, tail)
        self.assertIn("ZAMAN: 22:03 (gece)", tail[pos_lock:])
        self.assertIn("sabah/gündüz deme", tail[pos_lock:])
        self.assertIn("KONUM: Salon", tail[pos_lock:])
        self.assertLess(len(tail[pos_lock:]), 600)

    def test_first_name_user_impersonation_guard_and_stops(self):
        br, _ = self._make_bridge()
        impersonated = (
            "*Anya, odasındaki gaming koltuğunda yanına gelen Valeria'yı görünce irkilir.*\n\n"
            'Anya: "Selam... Yani, hoş bulduk diyelim."'
        )
        valid_npc = (
            "*Valeria, salondaki koltuktan Anya'nın sorusu üzerine başını kaldırır.*\n\n"
            'Valeria: "Gelmeden önce aramayı düşünmedim, doğru. Bu Eric ve oğlu Tom."'
        )
        br.colab = FakeColabCapture([impersonated, valid_npc])
        res = br.generate_chat_reply(
            character={
                "id": "sim_imp",
                "name": "Aile",
                "type": "META",
                "persona": "## Valeria\n44 yaşında anne.\n## Eric\n48 yaşında misafir.",
            },
            persona={"id": "p1", "name": "Anya Petrova"},
            history_messages=[],
            user_message="Val? Ne olduğunu tam açıkla. Bunlar kim?",
            world_state={"location": "Salon", "time": "22:03"},
            mode="normal",
            language="tr",
        )
        self.assertTrue(res["ok"], res.get("error"))
        self.assertEqual(len(br.colab.calls), 2)
        stops = br.colab.calls[0].get("stop_sequences") or []
        self.assertIn("\nAnya:", stops[:4])
        self.assertIn("\nAnya Petrova:", stops[:4])
        self.assertIn("KONUM: Salon", last_user(br.colab.calls[0]))
        self.assertIn("'Anya Petrova' veya 'Anya'", last_user(br.colab.calls[1]))
        self.assertIn('Valeria: "Gelmeden önce aramayı düşünmedim', res["content"])
        self.assertNotIn('Anya: "Selam', res["content"])

    def test_p0_p1_provider_sampling_and_turkish_guards(self):
        from aihorde_bridge import AIHordeBridge
        from groq_bridge import GroqBridge
        from oneai_bridge import OneAIBridge
        from openrouter_bridge import OpenRouterBridge
        from colab_bridge import ColabLLMBridge, _classify_colab_model

        # 1. AI Horde Gemma 4 bounds
        store = {"aihorde_settings": {"selected_model": "koboldcpp/gemma-4-31B-it-heretic", "api_key": "dummy-key"}}
        hb = AIHordeBridge(lambda: store, lambda: None)
        cap_h = []
        hb._http_json = lambda path, method="GET", payload=None, timeout=20.0: (
            cap_h.append(payload) or (True, {"id": "job-1"}, 202)
            if method == "POST"
            else (True, {"done": True, "generations": [{"text": "Tamam.", "model": "koboldcpp/gemma-4-31B-it-heretic"}]}, 200)
        )
        hb.complete_messages(
            [{"role": "user", "content": "Merhaba"}],
            temperature=1.0,
            top_p=0.98,
            top_k=0,
            rep_pen=1.15,
        )
        hp = cap_h[0]["params"]
        self.assertLessEqual(hp["temperature"], 0.84)
        self.assertTrue(0.88 <= hp["top_p"] <= 0.92)
        self.assertEqual(hp["top_k"], 64)
        self.assertEqual(hp["rep_pen"], 1.04)

        # 2. Groq & One AI Turkish-safe gentle penalties (<= 0.20)
        gs = {"groq_settings": {"api_key": "dummy-key", "selected_model": "qwen/qwen3.8-27b"}}
        gb = GroqBridge(lambda: gs, lambda: None)
        cap_g = []
        gb._http_json = lambda path, method="POST", payload=None, timeout=60.0: (
            cap_g.append(payload) or (True, {"choices": [{"message": {"content": "ok"}}]}, 200)
        )
        gb.complete_messages([{"role": "user", "content": "hi"}], repeat_penalty=1.35)
        self.assertLessEqual(cap_g[0]["frequency_penalty"], 0.20)
        self.assertLessEqual(cap_g[0]["presence_penalty"], 0.20)

        os_ = {"oneai_settings": {"api_key": "dummy-key", "selected_model": "qwen4-35b-abliterated:free"}}
        ob = OneAIBridge(lambda: os_, lambda: None)
        cap_o = []
        ob._post_chat_serialized = lambda payload, timeout=60.0: (
            cap_o.append(payload) or (True, {"choices": [{"message": {"content": "ok"}}]}, 200)
        )
        ob._single_completion("qwen4-35b-abliterated:free", [{"role": "user", "content": "hi"}], 64, 0.8, 0.9, [], True, 15.0, repeat_penalty=1.35)
        self.assertLessEqual(cap_o[0]["frequency_penalty"], 0.20)
        self.assertLessEqual(cap_o[0]["presence_penalty"], 0.20)

        # 3. OpenRouter Gemma 4 fallback bounds (no presence_penalty, rep_pen <= 1.04, top_k=64, temp <= 0.84)
        ors = {"openrouter_settings": {"api_key": "dummy-key"}}
        orb = OpenRouterBridge(lambda: ors, lambda: None)
        cap_or = []
        orb._http_json = lambda path, method="POST", payload=None, timeout=60.0: (
            cap_or.append(payload) or (True, {"choices": [{"message": {"content": "ok"}}]}, 200)
        )
        orb._single_completion("google/gemma-4-31b-it:free", [{"role": "user", "content": "hi"}], 64, 1.0, 0.98, [], True, 15.0, top_k=0, repeat_penalty=1.30)
        orp = cap_or[0]
        self.assertLessEqual(orp["temperature"], 0.84)
        self.assertTrue(0.88 <= orp["top_p"] <= 0.92)
        self.assertEqual(orp["top_k"], 64)
        self.assertEqual(orp["repetition_penalty"], 1.04)
        self.assertNotIn("presence_penalty", orp)

        # 4. Colab RVN uncensored, Orion/Artemis gemma4 think family, NaN dry_boost, non-Gemma temp cap & _compat_payload
        self.assertTrue(_classify_colab_model("koboldcpp/qwen3.5-RVN-Q3_K_M-multilingual")[0])
        self.assertTrue(_classify_colab_model("Gemma-4-12B-Uncensored-Epigon-Delphinus")[0])
        cb = ColabLLMBridge(dict, lambda: None)
        self.assertEqual(cb._detect_think_family("koboldcpp/TheDrummer_Orion-26B-A4B-v1.1-Q4_K_M"), "gemma4")
        self.assertEqual(cb._detect_think_family("koboldcpp/TheDrummer_Artemis-31B-v1.2-Q4_K_M"), "gemma4")
        cp = {"temperature": float("nan"), "top_p": 0.9}
        cb._apply_sampling(cp, is_gemma=True, is_kobold=True, top_k=0, repeat_penalty=float("nan"), dry_boost=float("nan"))
        self.assertEqual(cp["dry_multiplier"], 0.30)
        self.assertEqual(cp["repeat_penalty"], 1.01)
        self.assertEqual(cp["temperature"], 0.72)
        ng = {"temperature": 1.08, "top_p": 0.92}
        cb._apply_sampling(ng, is_gemma=False, is_kobold=True, top_k=0, repeat_penalty=1.02, dry_boost=0.0)
        self.assertLessEqual(ng["temperature"], 0.90)
        kept = cb._compat_payload(ng, is_gemma=False, error="unknown field chat_template_kwargs")
        self.assertIn("top_k", kept)
        self.assertIn("repeat_penalty", kept)

        # 5. Laugh SFX allowed, Cyrillic/Arabic/Greek & meta leaks caught, phrase blacklist strips speaker names
        br, _ = self._make_bridge()
        st = br.get_settings()
        self.assertEqual(br._director_check('Ece: "Hahahaha, çok komiksin!"', st, True, False, True, True)[0], [])
        self.assertEqual(br._director_check('Ece: "Ehehehe, haklısın."', st, True, False, True, True)[0], [])
        self.assertIn("Türkçe anlatım", br._director_check('Ece: "Привет, nasılsın?"', st, True, False, True, True)[0])
        self.assertIn("Türkçe anlatım", br._director_check('Ece: "مرحبا"', st, True, False, True, True)[0])
        self.assertIn("meta sızıntı", br._director_check("Thinking Process: reply naturally", st, True, False, True, True)[0])
        self.assertIn("meta sızıntı", br._director_check("OOC: Bu sahnede kızgın.", st, True, False, True, True)[0])
        phrases = br._extract_overused_phrases([
            '*Valeria derin bir nefes aldı.*\nValeria: "Beni dinle."',
            '*Valeria kapıya baktı.*\nValeria: "Beni dinle."',
        ])
        self.assertFalse(any("Valeria" in p for p in phrases), phrases)

        # 6. Critical event false-negative tightened + intra-reply dupe strips speaker names + short prior turn check
        ev = br._detect_high_impact_user_event("155'i aradım!", user_name="Deniz")
        self.assertTrue(br._did_reply_ignore_critical_event(ev, '*Eric kahvesini yudumladı.* Eric: "Dur bakalım, çay soğumasın."'))
        self.assertTrue(br._detect_high_impact_user_event("Yardım et!", user_name="Deniz"))
        self.assertTrue(br._detect_high_impact_user_event("Kayıt alıyorum!", user_name="Deniz"))
        is_loop, score, _ = br._find_intra_reply_dupes(
            'Ece: "Bu akşam eve erken dönmem gerekiyor."\nMert: "Bu akşam eve erken dönmem gerekiyor."'
        )
        self.assertTrue(is_loop)
        self.assertEqual(score, 1.0)
        is_rep_short, _ = br._is_repetitive_continuation(
            ["Tamam."],
            'Ece: "Bu akşam eve erken dönmem gerekiyor."\nMert: "Bu akşam eve erken dönmem gerekiyor."',
        )
        self.assertTrue(is_rep_short)

    def test_failover_story_location_and_formatter(self):
        import story_location

        # 1. story_location Turkish parsing improvements
        self.assertEqual(story_location.destination("*Nişantaşı'na gittim.*", None, "", "Deniz"), "Nişantaşı")
        self.assertEqual(story_location.destination("*Anya eve gitti.*", None, "", "Anya Petrova"), "Ev")
        self.assertEqual(story_location.destination("*Saat 22:00 oldu, eve döndüm.*", None, "", "Deniz"), "Ev")
        self.assertEqual(story_location.destination("*Eve dönüyorum.*", None, "", "Deniz"), "Ev")
        self.assertEqual(story_location.destination("Valeria: Eve döndüm.", None, "", "Deniz"), "")

        # 2. Inline bold speaker prefix normalization + 4-word speaker prefix + blank-line preservation
        br, _ = self._make_bridge()
        normed = br._normalize_spicychat_formatting('*Ece döndü.* **Ece:** "Gel."', is_simulator=True)
        self.assertIn('Ece: "Gel."', normed)
        self.assertNotIn("**Ece:**", normed)
        four_w = br._normalize_spicychat_formatting('**Dr. Ali Can Bey:** *"Otur."*', is_simulator=True)
        self.assertEqual(four_w, 'Dr. Ali Can Bey: "Otur."')

        # 3. Cross-provider failover (off by default; switches on transient error when enabled; records fallback_from)
        class FailColab:
            def __init__(self, err):
                self.err = err
                self.calls = 0
            def get_settings(self):
                return {"base_url": "https://fake.trycloudflare.com/v1", "selected_model": "gemma-4-12b"}
            def fetch_models(self, force=False):
                return True, ["gemma-4-12b"], ""
            def is_vision_model(self, model_id):
                return False
            def complete_messages(self, **kw):
                self.calls += 1
                return {"ok": False, "error": self.err}

        class OkGroq:
            def __init__(self):
                self.calls = 0
            def get_settings(self):
                return {"api_key": "dummy-key", "selected_model": "qwen/qwen3.8-27b"}
            def complete_messages(self, **kw):
                self.calls += 1
                return {"ok": True, "content": '*Ece başını kaldırdı.*\nEce: "Buradayım."', "model": "qwen/qwen3.8-27b", "usage": {"completion_tokens": 12}}

        br.colab = FailColab("HTTP 502 Bad Gateway tunnel offline")
        br.groq = OkGroq()
        br.openrouter = None
        br.nvidia = None
        br.update_settings({"provider_fallback_enabled": False, "provider_fallback_chain": ["groq"]})
        r_off = br.generate_chat_reply(character={"id": "c1", "name": "Ece"}, persona={"name": "Deniz"}, history_messages=[], user_message="Selam", language="tr")
        self.assertFalse(r_off["ok"])
        self.assertEqual(br.groq.calls, 0)

        br.update_settings({"provider_fallback_enabled": True, "provider_fallback_chain": ["openrouter", "groq"]})
        r_on = br.generate_chat_reply(character={"id": "c1", "name": "Ece"}, persona={"name": "Deniz"}, history_messages=[], user_message="Selam", language="tr")
        self.assertTrue(r_on["ok"], r_on.get("error"))
        self.assertEqual(r_on["provider"], "groq")
        self.assertEqual(r_on["fallback_from"], "colab")
        self.assertEqual(br.groq.calls, 1)

    def test_wave_a_provider_and_lorebook_guards(self):
        import nvidia_bridge
        import openrouter_bridge
        import oneai_bridge
        import custom_openai_bridge
        import aihorde_bridge

        # 1. Dead mistralai/mistral-large-4-1t-a52b removed from NVIDIA catalog
        self.assertNotIn("mistralai/mistral-large-4-1t-a52b", nvidia_bridge.VERIFIED_NVIDIA_CHAT_MODELS)
        self.assertNotIn("mistralai/mistral-large-4-1t-a52b", nvidia_bridge.NVIDIA_MODEL_SPECS)

        # 2. Default provider fallback is openrouter (not blocked oneai)
        br, store_d = self._make_bridge()
        store_d["ai_provider"] = ""
        br.openrouter = object()
        br.oneai = object()
        self.assertEqual(br.get_active_provider(), "openrouter")

        # 3. OpenRouter does not report connected=True without API key
        or_st = {}
        orb = openrouter_bridge.OpenRouterBridge(lambda: or_st, lambda: None)
        orb._http_json = lambda path, **kw: (True, {"data": [{"id": "google/gemma-4-26b-a4b-it:free", "context_length": 131072, "pricing": {"prompt": "0", "completion": "0"}}]}, 200) if path == "/models" else (False, {"error": "no key"}, 401)
        orb.fetch_models(force=True)
        self.assertFalse(orb.get_status(force_refresh=True)["connected"])

        # 4. OneAI does not overwrite _connected=True when _key_cache is invalid (403)
        oa_st = {"oneai_settings": {"api_key": "dummy-key"}}
        oab = oneai_bridge.OneAIBridge(lambda: oa_st, lambda: None)
        oab._key_cache = {"valid": False, "error": "HTTP 403 Forbidden"}
        oab._last_error = "HTTP 403 Forbidden"
        oab._http_json = lambda path, **kw: (True, {"data": []}, 200)
        oab.fetch_models(force=True)
        self.assertFalse(oab._connected)
        self.assertIn("403", oab._last_error)

        # 5. CustomOpenAIBridge URL normalization, cached_only, and message cleanup
        self.assertEqual(custom_openai_bridge._normalize_openai_v1_url("http://127.0.0.1:1234/v1/chat/completions"), "http://127.0.0.1:1234/v1")
        cl_b = custom_openai_bridge.CustomOpenAIBridge(lambda: {}, lambda: None)
        st_cached = cl_b.get_status(cached_only=True)
        self.assertIn("last_error", st_cached)
        cleaned = cl_b._clean_messages([{"role": "assistant", "content": "<think>\n</think>"}, {"role": "user", "content": "a"}, {"role": "user", "content": "b"}])
        self.assertEqual(cleaned, [{"role": "user", "content": "a\n\nb"}])

        # 6. AI Horde Mistral template & qwen4 thinking detection
        ahb = aihorde_bridge.AIHordeBridge(lambda: {}, lambda: None)
        self.assertTrue(ahb._is_thinking_horde_model("Qwen/Qwen4-35B-A3B"))
        p_txt, p_stops = ahb.format_messages_to_prompt([{"role": "system", "content": "SYS"}, {"role": "user", "content": "HI"}], "koboldcpp/Mistral-Small-24B")
        self.assertIn("[INST]", p_txt)
        self.assertIn("</s>", p_stops)


if __name__ == "__main__":
    unittest.main(verbosity=2)

