"""Comprehensive verification for Meirchat v2.3.6:
- 13-axis psychology engine (+ Libido)
- Canonical chat <-> iPhone character name matching & deduplication
- Automatic detection of newly added characters (dialogue, /cmd, lorebook, contacts)
- Dynamic evolution of all 13 axes across main chat, SMS, and text phone calls
- Full 13-axis + Turkish behavioral prompt injection in normal, continue & phone modes
"""
import copy
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from meirchat_v2_engine import CharacterPsychEngine, DEFAULT_PSYCH_BASELINE, PSYCH_AXES, PSYCH_AXIS_TR
import lmstudio_bridge
import phone_os


class _FakeColabCapture:
    def __init__(self, reply_text=None):
        self.last_messages = []
        self.reply_text = reply_text or (
            '*Valeria Akdova gözlerini kısıp bir adım yaklaştı.*\n'
            'Valeria: "Bunu neden şimdi söylüyorsun? Hem Mert de birazdan burada olur."\n'
            '*Kapı açıldı ve Mert içeri girdi.*\n'
            'Mert: "Selam millet, geciktim mi?"'
        )

    def get_settings(self):
        return {
            "base_url": "https://fake-colab.trycloudflare.com/v1",
            "selected_model": "gemma-4-26b-a4b-ultra-heretic",
            "max_context_length": 16384,
            "max_tokens": 550,
            "timeout_seconds": 180,
        }

    def fetch_models(self, force=False):
        return [{"id": "gemma-4-26b-a4b-ultra-heretic", "vision": False}]

    def is_vision_model(self, mid):
        return False

    def complete_messages(self, messages, **kwargs):
        self.last_messages = copy.deepcopy(messages)
        return {"ok": True, "content": self.reply_text, "model": "gemma-4-26b-a4b-ultra-heretic", "usage": {"prompt_tokens": 300, "completion_tokens": 90}}


class _FakeUtilLLM:
    def __init__(self, reply_text='"Anladım, hemen bakıyorum."'):
        self.calls = []
        self.reply_text = reply_text

    def _complete_utility_llm(self, sys_p, usr_p, **kwargs):
        self.calls.append((sys_p, usr_p))
        return True, self.reply_text


class TestPsych13AxisAndSync(unittest.TestCase):
    def test_13_axes_and_legacy_libido_backfill(self):
        self.assertEqual(len(PSYCH_AXES), 13)
        self.assertIn("libido", PSYCH_AXES)
        self.assertEqual(PSYCH_AXIS_TR["libido"], "Libido")
        self.assertIn("libido", DEFAULT_PSYCH_BASELINE)

        # Legacy 12-axis saved character missing `libido`
        legacy = {
            "characters": {
                "Valeria Akdova": {
                    "name": "Valeria Akdova",
                    "axes": {k: 55 for k in PSYCH_AXES if k != "libido"},
                    "mood": "dengeli",
                    "updated_at": 1000,
                }
            }
        }
        synced, _, changed = CharacterPsychEngine.discover_and_sync_characters(
            psych_state=legacy,
            ch={"name": "Aile", "type": "META", "persona": "Birden fazla karakter."},
            persona={"name": "Anya Petrova"},
        )
        self.assertTrue(changed)
        ax = synced["characters"]["Valeria Akdova"]["axes"]
        self.assertEqual(ax["trust"], 55)
        self.assertIn("libido", ax)
        self.assertGreaterEqual(ax["libido"], 0)
        self.assertLessEqual(ax["libido"], 100)

    def test_canonical_matching_dedup_and_new_character_discovery(self):
        # Simulate pre-existing split duplicate ("Valeria" + "Valeria Akdova") + user accidentally stored + simulator title
        messy_psych = {
            "characters": {
                "Valeria": {
                    "name": "Valeria",
                    "axes": {**DEFAULT_PSYCH_BASELINE, "trust": 82, "libido": 77},
                    "mood": "sıcak/bağlı",
                    "updated_at": 99999,
                },
                "Valeria Akdova": {
                    "name": "Valeria Akdova",
                    "axes": {**DEFAULT_PSYCH_BASELINE, "trust": 40, "libido": 30},
                    "mood": "dengeli",
                    "updated_at": 1000,
                },
                "Anya Petrova": {
                    "name": "Anya Petrova",
                    "axes": dict(DEFAULT_PSYCH_BASELINE),
                    "updated_at": 500,
                },
                "Aile": {
                    "name": "Aile",
                    "axes": dict(DEFAULT_PSYCH_BASELINE),
                    "updated_at": 500,
                },
            }
        }
        ch = {
            "name": "Aile",
            "type": "META",
            "persona": "## ANNE - Valeria Akdova\n42 yaşında, özgüvenli, tutkulu kadın.\n\n## Eric Vance\n38 yaşında, soğuk ve kıskanç.",
        }
        lbs = [
            {
                "name": "Karakterler",
                "entries": [
                    {"name": "Valeria Akdova", "content": "42 yaşında Rus kadın, siyah gözlü, tutkulu kişilik."},
                    {"name": "Tom", "content": "21 yaşında genç erkek, utangaç kişilik."},
                    {"name": "Villa", "content": "Büyük bahçeli ev."},
                ],
            }
        ]
        conv = {
            "conversation_id": "c-sync-1",
            "messages": [
                {"role": "bot", "content": 'Valeria: "Gel otur."\nKerem: "Merhaba, ben yeni komşunuzum."'},
                {"role": "user", "content": '/cmd yeni karakter: Defne, 26 yaşında cesur bir avukat.'},
            ],
        }
        persona = {"name": "Anya Petrova", "description": "Genç kadın."}
        phone = {"contacts": [{"name": "Selin", "bio": "Yakın arkadaş"}], "threads": {}}

        synced, _, _ = CharacterPsychEngine.discover_and_sync_characters(
            psych_state=messy_psych,
            conv=conv,
            ch=ch,
            lorebooks=lbs,
            persona=persona,
            phone=phone,
        )
        chars = synced["characters"]
        # Deduplicated: only "Valeria Akdova" (NO separate "Valeria"!) and kept the newer slider values (trust=82, libido=77)!
        self.assertIn("Valeria Akdova", chars)
        self.assertNotIn("Valeria", chars)
        self.assertEqual(chars["Valeria Akdova"]["axes"]["trust"], 82)
        self.assertEqual(chars["Valeria Akdova"]["axes"]["libido"], 77)
        # Excluded user persona, simulator hub, and non-person lorebook ("Villa")
        self.assertNotIn("Anya Petrova", chars)
        self.assertNotIn("Aile", chars)
        self.assertNotIn("Villa", chars)
        # Auto-discovered ALL existing & newly added characters!
        for expected in ("Eric Vance", "Tom", "Kerem", "Defne", "Selin"):
            self.assertIn(expected, chars, f"Missing auto-discovered character: {expected}")

        # iPhone contacts MUST match canonical names with zero duplicates too!
        contacts = phone_os.discover_contacts(phone, ch=ch, attached_lbs=lbs, psych_state=synced, user_name="Anya Petrova", conv=conv)
        c_names = [c["name"] for c in contacts]
        self.assertIn("Valeria Akdova", c_names)
        self.assertNotIn("Valeria", c_names)
        self.assertNotIn("Anya Petrova", c_names)
        self.assertNotIn("Aile", c_names)
        for expected in ("Eric Vance", "Tom", "Kerem", "Defne", "Selin"):
            self.assertIn(expected, c_names)

    def test_all_13_axes_evolve_dynamically_from_chat(self):
        # Verify EVERY SINGLE ONE of the 13 axes changes on realistic turns!
        base = {"characters": {"Valeria Akdova": CharacterPsychEngine.seed_from_profile("Valeria Akdova", "")}}
        start_axes = dict(base["characters"]["Valeria Akdova"]["axes"])
        changed_axes = set()

        scenarios = [
            # Warmth + loyalty + protection + reunion
            ("Seni seviyorum Valeria, arkandayım ve sırrını kimseye söylemem. Sonunda geldin!", 'Valeria: "Teşekkür ederim canım."'),
            # Flirting + intense erotic arousal -> libido & attraction UP, shyness DOWN
            ("Valeria'nın boynundan öpüp dudağını ısırdım, tahrik oldu ve soyundu.", 'Valeria: "Çok arzuladım seni, nefes nefese kaldım."'),
            # Climax -> realistic libido drop & fatigue rise
            ("İkimiz de boşaldık, doruğa ulaşıp birbirimize sarılıp uzandık.", 'Valeria: "Bitkin düştüm, çok yorgunum..."'),
            # Jealousy + betrayal + shouting -> anger, hurt, jealousy, stress UP; trust, loyalty, libido DOWN
            ("Eski sevgilimle buluştum, sana yalan söyledim Valeria! Defol!", 'Valeria: "Beni aldattın mı?! Kıskançlıktan deliye döndüm!"'),
            # Courage + boldness -> courage UP, shyness DOWN
            ("Valeria korkmuyor, gözlerinin içine bakıp cesurca meydan okudu ve açıkça itiraf etti.", 'Valeria: "Kararlıyım, artık çekinmeden söylüyorum."'),
            # Shyness + blushing -> shyness UP
            ("Valeria bir anda utandı, yüzü kızardı ve gözlerini kaçırıp mahcupça kekeledi.", 'Valeria: "Şey... çok utandım."'),
            # Longing / separation -> longing UP
            ("Ayrılıyoruz Valeria, uzaktayken seni çok özlüyorum, keşke burada olsan.", 'Valeria: "Hasretinden aklımdan çıkmıyorsun."'),
        ]

        cur = base
        for u_msg, b_msg in scenarios:
            prev_ax = dict(cur["characters"]["Valeria Akdova"]["axes"])
            cur = CharacterPsychEngine.update_state_for_turn(
                prev_state=cur,
                active_npcs=["Valeria"],  # Short name must resolve canonically to "Valeria Akdova"!
                npc_profiles={},
                user_message=u_msg,
                bot_reply=b_msg,
                user_name="Deniz",
            )
            self.assertNotIn("Valeria", cur["characters"])
            new_ax = cur["characters"]["Valeria Akdova"]["axes"]
            for k in PSYCH_AXES:
                if new_ax[k] != prev_ax[k]:
                    changed_axes.add(k)

        self.assertEqual(changed_axes, set(PSYCH_AXES), f"Static axes that did not move: {set(PSYCH_AXES) - changed_axes}")
        self.assertNotEqual(start_axes, cur["characters"]["Valeria Akdova"]["axes"])

    def test_multi_npc_per_character_isolation(self):
        state = {
            "characters": {
                "Valeria": CharacterPsychEngine.seed_from_profile("Valeria", ""),
                "Eric": CharacterPsychEngine.seed_from_profile("Eric", ""),
            }
        }
        v_anger_0 = state["characters"]["Valeria"]["axes"]["anger"]
        e_anger_0 = state["characters"]["Eric"]["axes"]["anger"]
        v_love_0 = state["characters"]["Valeria"]["axes"]["love"]

        updated = CharacterPsychEngine.update_state_for_turn(
            prev_state=state,
            active_npcs=["Valeria", "Eric"],
            npc_profiles={},
            user_message='Valeria\'ya şefkatle sarılıp "Seni seviyorum canım, yanındayım" dedim. Sonra Eric\'e dönüp "Defol buradan yalancı aptal!" diye bağırdım.',
            bot_reply='Valeria: "Teşekkür ederim tatlım."\nEric: "Bana hakaret edemezsin!"',
            user_name="Deniz",
        )
        self.assertGreater(updated["characters"]["Eric"]["axes"]["anger"], e_anger_0 + 5)
        self.assertLessEqual(updated["characters"]["Valeria"]["axes"]["anger"], v_anger_0)
        self.assertGreater(updated["characters"]["Valeria"]["axes"]["love"], v_love_0)

    def test_public_lore_names_are_words_not_substrings(self):
        for value in ("Sevgi", "Nevin", "Kevin"):
            self.assertEqual(CharacterPsychEngine.public_lore_profile(
                dict(title=value,text="32 yaşında."),"Deniz")[0],value)
        for entry in [dict(name="Göl Evi",content=""),dict(name="Mavi Villa",content="Kadın"),
                      dict(name="Mina",content="Meslek: Doktor",secret_for=["Ali"])]:
            self.assertIsNone(CharacterPsychEngine.public_lore_profile(entry,"Deniz"))

    def test_card_setting_and_per_speaker_decisions(self):
        store = {"ai_provider":"colab","lmstudio_settings":{"rp_depth0_lock":False}}
        bridge = lmstudio_bridge.LMStudioBridge(lambda:store, lambda:None)
        bridge.colab = fake = _FakeColabCapture('Aylin: "Beş dakika dinlenelim."')
        present = ["Aylin","Cem","Mert","Selin","Pınar","Ekin"]
        scene = ", ".join(present) + " masada oturuyor."
        card = {"name":"Aile","type":"META","scenario":"Eski evde başlar.",
                "persona":"##{{user}} HAKKINDA TEMEL BİLGİLER\n{{user}} 15 yaşında.\n## Aylin\nKütüphanede fısıltıyla konuşur."}
        for mode in ("normal","continue","regenerate"):
            chars = {}
            for name in present+["Tarık"]:
                entry = CharacterPsychEngine.seed_from_profile(name,"")
                entry["axes"].update(trust=95 if name=="Cem" else 12,love=84,fatigue=93)
                entry["manual_axes"] = {"trust":3,"love":2,"fatigue":1}
                chars[name] = entry
            history = [dict(role="bot",content=scene)]
            if mode=="regenerate":
                history.append(dict(role="user",content=scene))
            reply = bridge.generate_chat_reply(character=card,persona={"name":"Deniz"},mode=mode,
                history_messages=history,language="tr",user_message=scene if mode=="normal" else "",
                psych_state={"characters":chars},world_state={"location":"Kütüphane"})
            self.assertTrue(reply["ok"])
            prompt = "\n".join(m["content"] for m in fake.last_messages)
            for phrase in ("Deniz 15 yaşında", "fısıltıyla konuşur", "CURRENT PLAYER LOCATION = Kütüphane",
                           "LIVE NPC CHOICES", CharacterPsychEngine.AGE_GUIDANCE):
                self.assertIn(phrase,prompt)
            for name in present:
                value = 95 if name=="Cem" else 12
                record = prompt.split(f"- {name} [Güven:{value}",1)
                self.assertEqual(len(record),2,name)
                cue = record[1].splitlines()[1]
                self.assertIn("fikrini açıkça paylaşır" if name=="Cem" else "önce doğrulama ister",cue)
            self.assertNotIn("- Tarık [",prompt)
            self.assertNotIn("Libido:",prompt)
            self.assertNotIn("Çekim:",prompt)

    def test_npc_profile_memory_across_modes_and_phone(self):
        store = {"ai_provider": "colab"}
        bridge = lmstudio_bridge.LMStudioBridge(lambda: store, lambda: None)
        bridge.colab = fake = _FakeColabCapture('Ece: "Bugün nöbetçiyim, sonra konuşalım."')
        base = dict(character={"name":"Aile", "type":"META"}, persona={"name":"Deniz"},
                    lorebooks=[{"entries":[{"name":"Ece Yalçın", "content":"Ece 32 yaşında bir doktor."},
                                           {"name":"Ece", "content":"ESKI_KAYIT", "enabled":False},
                                           {"name":"Bora", "content":"GIZLI_KAYIT", "secret_for":["Deniz"]}]}],
                    world_state={"weather":"Sisli", "time":"10:15"}, language="tr")
        first = bridge.generate_chat_reply(**base, history_messages=[],
            user_message="/cmd Ece: kısa ve sakin konuşur.\\n/cmd Yeni NPC: Bora Demir, 29 yaşında, içine kapanık bir terzi.")
        self.assertTrue(first["ok"])
        facts = [dict(content=m["text"], **m) for m in first["new_memories"] if m.get("npc_name")]
        self.assertTrue(any(m["npc_name"] == "Bora Demir" for m in facts), facts)
        facts.extend({"content": "Kalabalık bir gün."} for _ in range(85))
        for mode in ("normal", "continue", "regenerate"):
            hist = [{"role":"bot", "content":'Bora: "Buyurun."'}]
            if mode == "regenerate":
                hist.append({"role":"user", "content":"Ece ve Bora burada."})
            bridge.generate_chat_reply(**base, history_messages=hist, memories=facts,
                user_message="Ece ve Bora burada." if mode == "normal" else "", mode=mode, phone_context="Araç alındı")
            prompt = "\\n".join(m["content"] for m in fake.last_messages)
            self.assertIn("içine kapanık", prompt)
            self.assertIn("Araç alındı", prompt)
            self.assertIn("Sisli", prompt)
            self.assertNotIn("ESKI_KAYIT", prompt)
            self.assertNotIn("GIZLI_KAYIT", prompt)
            self.assertIn("SOCIAL REALISM", prompt)
        known = phone_os._contact_memory({}, facts, "Bora Demir", "Deniz")
        self.assertIn("terzi", known[0]["content"])
        self.assertNotIn("terzi", str(phone_os._contact_memory({}, facts, "Ece", "Deniz")))
        self.assertFalse(CharacterPsychEngine.capture_profiles("Deniz: 28 yaşında", "Deniz", [], []))

    def test_llm_prompt_includes_all_13_axes_behavioral_cues_in_normal_and_continue(self):
        store = {
            "ai_provider": "colab",
            "colab_settings": {
                "base_url": "https://fake-colab.trycloudflare.com/v1",
                "selected_model": "gemma-4-26b-a4b-ultra-heretic",
                "max_context_length": 16384,
                "max_tokens": 550,
            },
            "lmstudio_settings": {
                "temperature": 0.8,
                "rp_dialogue_ratio": "dialogue_heavy",
                "rp_depth0_lock": True,
                "rp_turkish_strict": True,
            },
        }
        bridge = lmstudio_bridge.LMStudioBridge(lambda: store, lambda: None)
        fake = _FakeColabCapture()
        bridge.colab = fake

        psych = {
            "characters": {
                "Valeria Akdova": {
                    "name": "Valeria Akdova",
                    "axes": {
                        "trust": 20, "love": 75, "attraction": 85, "libido": 92,
                        "loyalty": 15, "jealousy": 70, "anger": 82, "hurt": 65,
                        "longing": 78, "courage": 88, "shyness": 10, "stress": 40, "fatigue": 25,
                    },
                    "manual_axes": {"libido": 123456, "loyalty": 123456},
                    "mood": "öfkeli, kırgın, arzulu/tutkulu",
                    "updated_at": 123456,
                }
            }
        }
        ch = {"name": "Aile", "type": "META", "persona": "## Valeria Akdova\n42 yaşında kadın."}
        persona = {"name": "Deniz", "description": "28 yaşında."}
        history = [{"role": "bot", "content": 'Valeria: "Neredeydin?"'}]

        # 1. Normal mode
        res = bridge.generate_chat_reply(
            character=ch,
            persona=persona,
            history_messages=history,
            user_message="Valeria, konuşmamız lazım.",
            lorebooks=[],
            psych_state=psych,
            mode="normal",
            language="tr",
        )
        self.assertTrue(res["ok"])
        user_msgs = [m["content"] for m in fake.last_messages if m.get("role") == "user" and isinstance(m.get("content"), str)]
        prompt_blob = user_msgs[-1]
        for ax_key, tr_lbl in PSYCH_AXIS_TR.items():
            self.assertIn(f"{tr_lbl}:", prompt_blob, f"Missing axis {tr_lbl} in normal prompt")
        self.assertIn("Libido:92", prompt_blob)
        self.assertIn("Sadakat:15", prompt_blob)
        self.assertIn("Özlem:78", prompt_blob)
        self.assertIn("Cesaret:88", prompt_blob)
        self.assertIn("Davranış:", prompt_blob)
        self.assertIn("PSİKOLOJİ & LİBİDO UYUMU", prompt_blob)
        # Newly introduced speaker "Mert" in fake reply MUST be auto-added to returned psych_state!
        self.assertIn("Mert", res["psych_state"]["characters"])
        self.assertIn("libido", res["psych_state"]["characters"]["Mert"]["axes"])

        # 2. Continue mode MUST ALSO inject 13-axis psych block!
        fake.reply_text = '*Mert çantasını askıya astı.* Mert: "İkinizi yalnız bırakayım."'
        res_cont = bridge.generate_chat_reply(
            character=ch,
            persona=persona,
            history_messages=history + [{"role": "user", "content": "Valeria, konuşmamız lazım."}, {"role": "bot", "content": res["content"]}],
            user_message="",
            lorebooks=[],
            psych_state=psych,
            mode="continue",
            language="tr",
        )
        self.assertTrue(res_cont["ok"])
        cont_msgs = [m["content"] for m in fake.last_messages if m.get("role") == "user" and isinstance(m.get("content"), str)]
        cont_blob = cont_msgs[-1]
        self.assertIn("Libido:92", cont_blob)
        self.assertIn("Sadakat:15", cont_blob)
        self.assertIn("Davranış:", cont_blob)

    def test_sms_and_phone_call_inject_13_axes_memories_and_evolve_psych(self):
        cid = "c-phone-psych"
        store = {
            "conversation_memories": {
                cid: [
                    {"id": "m1", "content": "Valeria ile dün akşam kafede buluştular.", "owners": ["Deniz", "Valeria Akdova"], "known_by": ["Deniz", "Valeria Akdova"]},
                    {"id": "m2", "content": "Deniz'in gizli kasa şifresi 9988.", "owners": ["Deniz"], "known_by": ["Deniz"], "category": "secret"},
                ]
            },
            "conversation_psych": {
                cid: {
                    "characters": {
                        "Valeria Akdova": {
                            "name": "Valeria Akdova",
                            "axes": {**DEFAULT_PSYCH_BASELINE, "libido": 84, "loyalty": 22, "longing": 70, "courage": 80},
                            "mood": "arzulu/tutkulu, özlem dolu",
                            "updated_at": 1000,
                        }
                    }
                }
            },
        }
        conv = {"conversation_id": cid, "messages": [{"id": "b1", "role": "bot", "content": 'Valeria: "Beni ara."', "is_last_id": True}]}
        phone = phone_os.get_or_init_phone(store, cid)
        ch = {"name": "Aile", "type": "META"}
        persona = {"name": "Deniz", "description": "Genç."}
        fake_llm = _FakeUtilLLM('Valeria: "Seni çok özledim, hemen gel boynundan öpmek istiyorum."')

        # 1. SMS with short name "Valeria" matches canonical "Valeria Akdova", sends all 13 axes + cues, and evolves psych!
        sms_res = phone_os.send_sms_message(
            store=store, conv=conv, phone=phone, contact_name="Valeria",
            text="Seni çok özledim Valeria, akşam yalnız mısın?",
            ch=ch, persona=persona, attached_lbs=[], psych_state=store["conversation_psych"][cid],
            world_state={}, story_time="21:00", lms_bridge=fake_llm,
        )
        self.assertTrue(sms_res["ok"])
        self.assertEqual(sms_res["contact"], "Valeria Akdova")
        sms_sys, sms_usr = fake_llm.calls[-1]
        self.assertIn("Libido:84", sms_usr)
        self.assertIn("Sadakat:22", sms_usr)
        self.assertIn("Özlem:70", sms_usr)
        self.assertIn("Cesaret:80", sms_usr)
        self.assertIn("Davranış:", sms_usr)
        self.assertIn("kafede buluştular", sms_usr)
        self.assertNotIn("9988", sms_usr)
        # Psych evolved in store from SMS!
        self.assertGreater(store["conversation_psych"][cid]["characters"]["Valeria Akdova"]["axes"]["longing"], 70)

        # 2. Phone Call injects ALL 13 axes + visible memories (verifying tuple unpack bugfix!) and evolves psych!
        call_res = phone_os.start_phone_call(
            store=store, conv=conv, phone=phone, target_name="Valeria", target_number="",
            ch=ch, persona=persona, attached_lbs=[], psych_state=store["conversation_psych"][cid],
            world_state={}, story_time="21:05", lms_bridge=fake_llm,
        )
        self.assertTrue(call_res["ok"])
        self.assertEqual(call_res["call"]["contact"], "Valeria Akdova")
        _, call_usr = fake_llm.calls[-1]
        self.assertIn("Libido:", call_usr)
        self.assertIn("Sadakat:22", call_usr)
        self.assertIn("Davranış:", call_usr)
        # Previously broken by tuple bug — MUST now contain visible memory and still hide secret!
        self.assertIn("kafede buluştular", call_usr)
        self.assertNotIn("9988", call_usr)

        before_anger = store["conversation_psych"][cid]["characters"]["Valeria Akdova"]["axes"]["anger"]
        turn_res = phone_os.send_phone_call_turn(
            store=store, conv=conv, phone=phone, text="Bana yalan söyledin Valeria, defol!",
            ch=ch, persona=persona, psych_state=store["conversation_psych"][cid],
            world_state={}, story_time="21:06", lms_bridge=fake_llm,
        )
        self.assertTrue(turn_res["ok"])
        self.assertGreater(store["conversation_psych"][cid]["characters"]["Valeria Akdova"]["axes"]["anger"], before_anger)

    def test_psych_history_cap_dedup_and_no_prompt_leak(self):
        ent = CharacterPsychEngine.seed_from_profile("Valeria", "")
        axes = dict(ent["axes"])
        for i in range(35):
            axes["trust"] = max(0, min(100, i))
            CharacterPsychEngine.record_history(ent, axes, now_ms=1000 + i, reason="turn")
        self.assertEqual(len(ent["history"]), 30)
        # Unchanged snapshot should not append a duplicate
        CharacterPsychEngine.record_history(ent, axes, now_ms=9999, reason="turn")
        self.assertEqual(len(ent["history"]), 30)
        ent["axes"] = dict(axes)
        blk = CharacterPsychEngine.format_prompt_block({"characters": {"Valeria": ent}}, active_npcs=["Valeria"], is_tr=True)
        self.assertNotIn("history", blk.lower())


if __name__ == "__main__":
    unittest.main()
