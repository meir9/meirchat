"""Offline unit + HTTP tests for Meirchat iPhone OS (SMS, Bank, Shop, Dual-Tab Chrome, SSRF, Rulebook Sync & Transfer)."""
import copy
import json
import sys
import unittest
import urllib.parse
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import chat_transfer as tr
import dating
import onlyfans
import phone_os
import uber
import hotsecret
import meirair
import verify_chat_transfer as fixtures


class FakeBridge:
    def _complete_utility_llm(self, sys_p, usr_p, max_tokens=200, temperature=0.5, allow_horde=False, allow_colab=False):
        if "e-commerce product generator" in sys_p:
            return True, json.dumps([{"name": "Siyah Rolex Submariner", "category": "Lüks", "price": 9500, "emoji": "⌚", "desc": "Otomatik lüks kol saati", "is_outfit": True}])
        if "in-universe search engine" in sys_p:
            return True, json.dumps({
                "featured_title": "Miami Gece Hayatı",
                "featured_summary": "Miami sahilinde bu akşam açık hava restoranları oldukça hareketli.",
                "results": [{"site": "miamirehber.tr", "url": "https://miamirehber.tr/restoran", "title": "En İyi 5 Sahil Restoranı", "snippet": "Okyanus manzaralı akşam yemeği mekanları."}],
            })
        if "rendering a realistic Turkish webpage" in sys_p:
            return True, "Miami sahilindeki seçkin mekanlar bu akşam tam kapasite çalışıyor."
        return True, "Tamam canım, 10 dakikaya aşağıdayım!"


class PhoneOSUnit(unittest.TestCase):
    def setUp(self):
        self.cid = "conv-test-phone"
        self.store = {
            "conversations": {
                self.cid: {
                    "conversation_id": self.cid,
                    "character_id": "char-1",
                    "user_persona_id": "per-1",
                    "messages": [
                        {"id": "m1", "role": "bot", "content": "Merhaba!", "rulebook": {"rulebook_id": "rb-1", "meters": {"para": {"value": 1000.0}, "gorunum": {"text": "Günlük"}}}}
                    ],
                }
            },
            "conversation_rulebooks": {
                self.cid: {"rulebook_id": "rb-1", "snapshot": {"rulebook_id": "rb-1", "meters": {"para": {"value": 1000.0}, "gorunum": {"text": "Günlük"}}}}
            },
            "conversation_memories": {self.cid: []},
            "conversation_rb_history": {self.cid: []},
        }
        self.norm_rb = {
            "id": "rb-1",
            "meters": [
                {"id": "para", "label": "Para", "type": "number", "unit": "€"},
                {"id": "gorunum", "label": "Görünüm", "type": "text"},
            ],
        }
        self.rb_snap = self.store["conversation_rulebooks"][self.cid]["snapshot"]
        self.conv = self.store["conversations"][self.cid]
        self.phone = phone_os.get_or_init_phone(self.store, self.cid, currency="€")
        self.ch = {
            "id": "char-1",
            "name": "Aile",
            "sub_characters": [{"name": "Valeria", "title": "Anne", "persona": "Sıcakkanlı ama dikkatli"}],
        }
        self.persona = {"id": "per-1", "name": "Deniz", "description": "22 yaşında"}
        self.lbs = [{"name": "Ev", "entries": [
            {"name": "Anita", "content": "20 yaşında kızıl saçlı genç kız, Valeria'nın kızı."},
            {"name": "Miami Villası", "content": "Büyük havuzlu ev."},
        ]}]
        self.bridge = FakeBridge()

    def test_contact_discovery_and_sms_epistemic_memory(self):
        contacts = phone_os.discover_contacts(self.phone, self.ch, self.lbs, {"characters": {"Eric": {"mood": "gergin"}}}, user_name="Deniz")
        names = [c["name"] for c in contacts]
        self.assertIn("Valeria", names)
        self.assertIn("Anita", names)
        self.assertIn("Eric", names)
        self.assertNotIn("Miami Villası", names)
        self.assertNotIn("Deniz", names)

        res = phone_os.send_sms_message(
            self.store, self.conv, self.phone, "Valeria", "Akşam sahilde buluşalım mı?",
            self.ch, self.persona, self.lbs, {}, {"location": "Miami"}, "20:15", self.bridge
        )
        self.assertTrue(res["ok"])
        self.assertIn("10 dakikaya", res["reply"]["text"])
        self.assertEqual(len(self.phone["threads"]["Valeria"]), 2)
        # Private memory saved strictly with [Deniz, Valeria] owners!
        mems = self.store["conversation_memories"][self.cid]
        self.assertEqual(len(mems), 1)
        self.assertEqual(set(mems[0]["known_by"]), {"Deniz", "Valeria"})

    def test_bank_rulebook_sync_and_insufficient_balance(self):
        st0 = phone_os.resolve_bank_state(self.phone, self.norm_rb, self.rb_snap)
        self.assertTrue(st0["linked_rulebook"])
        self.assertEqual(st0["currency"], "€")
        self.assertEqual(st0["balance"], 1000.0)

        # Reject transfer exceeding balance
        ok_bad, err_msg, _ = phone_os.apply_money_change(
            self.store, self.conv, self.phone, self.norm_rb, self.rb_snap, -1500.0, "Havale", "Valeria", "transfer", "20:20"
        )
        self.assertFalse(ok_bad)
        self.assertIn("Yetersiz bakiye", err_msg)

        # Valid transfer updates Rulebook snapshot, latest bot message & rb_history!
        ok_good, tx, st1 = phone_os.apply_money_change(
            self.store, self.conv, self.phone, self.norm_rb, self.rb_snap, -250.0, "Havale: Valeria", "Valeria", "transfer", "20:21"
        )
        self.assertTrue(ok_good)
        self.assertEqual(st1["balance"], 750.0)
        self.assertEqual(self.store["conversation_rulebooks"][self.cid]["snapshot"]["meters"]["para"]["value"], 750.0)
        self.assertEqual(self.conv["messages"][0]["rulebook"]["meters"]["para"]["value"], 750.0)
        self.assertEqual(len(self.store["conversation_rb_history"][self.cid]), 1)

    def test_shop_currency_scaling_ai_search_and_outfit_equip(self):
        eur_cat = phone_os.scaled_catalog("€")
        try_cat = phone_os.scaled_catalog("₺")
        self.assertLess(eur_cat[0]["price"], try_cat[0]["price"])

        found = phone_os.shop_search_or_generate(self.phone, "Rolex Submariner", "€", self.bridge)
        self.assertTrue(any("Rolex" in x["name"] for x in found))

        synced = phone_os.apply_outfit_to_rulebook(self.store, self.conv, self.norm_rb, self.rb_snap, "Siyah Deri Ceket")
        self.assertTrue(synced)
        self.assertEqual(self.store["conversation_rulebooks"][self.cid]["snapshot"]["meters"]["gorunum"]["text"], "Siyah Deri Ceket")

    def test_dual_chrome_story_and_ssrf_blocking(self):
        res = phone_os.chrome_story_search(self.phone, "Miami restoranlar", self.ch, {"location": "Miami"}, "20:30", self.lbs, self.bridge)
        self.assertTrue(res["ok"])
        self.assertTrue(res["entry"]["ai_generated"])
        self.assertEqual(len(res["entry"]["results"]), 1)

        page = phone_os.chrome_story_open_page("Miami", "En İyi 5 Sahil Restoranı", "https://miamirehber.tr/restoran", "snippet", self.ch, {"location": "Miami"}, "20:30", self.bridge)
        self.assertTrue(page["ok"])
        self.assertIn("Miami", page["body"])

        # SSRF protection blocks ALL private/loopback/metadata/non-http URLs!
        for bad_url in [
            "http://127.0.0.1:8090/__local_health",
            "http://localhost:8090/",
            "http://169.254.169.254/latest/meta-data/",
            "http://192.168.1.1/",
            "file:///etc/passwd",
            "javascript:alert(1)",
        ]:
            out = phone_os.chrome_real_web_read(bad_url)
            self.assertFalse(out["ok"], f"SSRF guard MUST block {bad_url}")

    def test_chat_transfer_preserves_phone_state(self):
        ex = fixtures.example()
        ex["conversation_phone"] = {fixtures.CID: {"contacts": [{"name": "Mert", "role": "Dost"}], "threads": {"Mert": [{"from": "user", "text": "Naber"}]}, "bank": {"balance": 3200, "currency": "₺", "transactions": []}, "shop": {"cart": [], "inventory": [], "custom_catalog": []}, "chrome": {"story_history": [], "web_history": []}}}
        dating.choose(ex, fixtures.CID, ex["conversation_phone"][fixtures.CID], "Deniz", [], "0", "like", "12:10")
        onlyfans.apply(ex, {"conversation_id": fixtures.CID}, ex["conversation_phone"][fixtures.CID],
                       None, None, {"date": "2026-12-15"}, "", dict(action="publish", text="Merhaba!",
                       rev=0, currency="₺"))
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "src"
            dst = Path(td) / "dst"
            src.mkdir(); dst.mkdir()
            (src / "one.png").write_bytes(fixtures.IMG)
            pack = json.loads(tr.export_chat(ex, fixtures.CID, src))
            self.assertIn(fixtures.CID, pack["data"].get("conversation_phone", {}))
            target = fixtures.empty()
            info, data, files = tr.plan_import(target, pack, dst)
            self.assertEqual(info["mode"], "new")
            tr.commit(target, copy.deepcopy(target), data, files, lambda s: None)
            self.assertEqual(target["conversation_phone"][fixtures.CID]["bank"]["balance"], 3200)
            ph = target["conversation_phone"][fixtures.CID]
            self.assertEqual(ph["dating"]["decisions"]["0"], "match")
            self.assertTrue(dating.matched(ph, "Aylin Erden"))
            self.assertEqual(ph["onlyfans"], ex["conversation_phone"][fixtures.CID]["onlyfans"])

    def test_multi_account_priority_virman_and_rulebook_live_context(self):
        # Mirrors the exact user Rulebook layout: Yatırım comes BEFORE Banka in meter order!
        multi_rb = {
            "id": "rb-multi",
            "meters": [
                {"id": "clock1", "label": "Tarih ve Saat", "type": "clock", "start": "2026-06-05T22:00"},
                {"id": "yat1", "label": "Yatırım Hesabı", "type": "number", "unit": "$"},
                {"id": "banka", "label": "Banka Hesabı", "type": "number", "unit": "$", "decimals": 2, "spendable": True},
                {"id": "yat2", "label": "Yatırım Hesabı 2", "type": "number", "unit": "$", "decimals": 2},
                {"id": "yas", "label": "Yaş", "type": "number"},
                {"id": "libido", "label": "Libido", "type": "bar"},
                {"id": "loc", "label": "Lokasyon", "type": "select", "items": [{"id": "loc-vr", "label": "Valeria/Restoran"}]},
            ],
        }
        snap = {
            "rulebook_id": "rb-multi",
            "clock": {"at": "2026-06-05T22:54", "day": 1, "minute_of_day": 1374},
            "meters": {
                "clock1": {"value": 54},
                "yat1": {"value": 37853},
                "banka": {"value": 50000.0},
                "yat2": {"value": 42963.0},
                "yas": {"value": 15},
                "libido": {"value": 20},
                "loc": {"value": 1, "selected": "loc-vr"},
            },
        }
        cid2 = "conv-multi"
        store2 = {
            "conversations": {cid2: {"conversation_id": cid2, "messages": [{"id": "bot-1", "role": "bot", "is_last_id": True, "rulebook": copy.deepcopy(snap)}]}},
            "conversation_rulebooks": {cid2: {"rulebook_id": "rb-multi", "snapshot": snap}},
            "conversation_rb_history": {cid2: []},
        }
        ph2 = phone_os.get_or_init_phone(store2, cid2, currency="$")

        # 1. Banka Hesabı MUST beat Yatırım Hesabı even though Yatırım appears first!
        st = phone_os.resolve_bank_state(ph2, multi_rb, snap)
        self.assertTrue(st["linked_rulebook"])
        self.assertEqual(st["meter_id"], "banka")
        self.assertEqual(st["balance"], 50000.0)
        self.assertEqual(st["currency"], "$")
        self.assertEqual(len(st["accounts"]), 3)
        self.assertEqual([a["meter_id"] for a in st["accounts"]], ["banka", "yat1", "yat2"])
        self.assertEqual(st["total_net_worth"], 130816.0)

        # 2. Live Rulebook context extracts exact time, Friday (Cuma) & select label Valeria/Restoran
        ctx = phone_os.extract_rulebook_live_context(multi_rb, snap, {"location": "Eski Konum", "weekday": "Pazartesi"})
        self.assertEqual(ctx["story_time"], "22:54")
        self.assertEqual(ctx["story_weekday"], "Cuma")
        self.assertEqual(ctx["story_location"], "Valeria/Restoran")

        # 3. Internal transfer Banka -> Yatırım updates BOTH meters atomically + saves prev_snapshot for Undo!
        ok_v, tx_v, st_after = phone_os.apply_internal_transfer(
            store2, store2["conversations"][cid2], ph2, multi_rb, snap,
            from_meter_id="banka", to_meter_id="yat1", amount=2430.0, story_time="22:54", active_msg_id="bot-1",
        )
        self.assertTrue(ok_v)
        self.assertEqual(st_after["balance"], 47570.0)
        self.assertEqual(snap["meters"]["yat1"]["value"], 40283.0)
        self.assertEqual(store2["conversations"][cid2]["messages"][0]["rulebook"]["meters"]["banka"]["value"], 47570.0)
        self.assertEqual(store2["conversation_rb_history"][cid2][-1]["prev_snapshot"]["meters"]["banka"]["value"], 50000.0)


class PhoneOSHTTP(unittest.TestCase):
    setUpClass = classmethod(fixtures.LocalHTTP.setUpClass.__func__)
    request = fixtures.LocalHTTP.request

    def setUp(self):
        fixtures.LocalHTTP.setUp(self)

    def test_lorebook_report_is_per_reply(self):
        cid = fixtures.CID
        def state(mid=""):
            return self.request(f"/__local_lms/v2/state?conv_id={cid}&active_msg_id={mid}")["lorebook_report"]
        self.assertEqual(state(),{})
        report=dict(enabled=True,full=1,names=2,items=[dict(name="Sevgi",coverage="full")])
        with patch.object(self.app.LMS_BRIDGE,"generate_chat_reply",return_value=dict(
                ok=True,content="Merhaba.",lorebook_report=report)), patch.object(
                self.app.LMS_BRIDGE,"schedule_auto_memory_and_summary"):
            self.request("/__local_api/v2/chat",dict(character_id=fixtures.CHAR, conversation_id=cid,message="Selam"))
        self.assertEqual(state(),report)
        self.assertEqual(state("msg-2"),{})
        self.assertEqual(state("absent"),{})

    def test_daily_behavior_phone_edit_snapshot_and_reset(self):
        cid = fixtures.CID
        url = f"/__local_lms/v2/psych/{cid}"
        self.app.LOCAL_STORE["personas"][0]["description"]="15 yaşında öğrenci."
        self.phone_post("contacts/add",name="Derya")
        edit = dict(name="Derya",axes={"trust":12,"fatigue":93})
        self.request(url,dict(edit,active_msg_id="missing"),code=409)
        res = self.request(url,dict(edit,active_msg_id="msg-2"))
        snap = self.app.LOCAL_STORE["conversations"][fixtures.CHAR]["messages"][1]["psych_snapshot"]
        self.assertEqual(snap["characters"]["Derya"]["axes"]["trust"],12)
        state = self.request(f"/__local_lms/v2/state?conv_id={cid}")
        self.assertEqual(state["daily_choices"]["Derya"],res["choices"])
        self.assertIn("önce doğrulama ister",res["choices"])
        with patch.object(self.app.LMS_BRIDGE, "_complete_utility_llm",return_value=(True,"Merhaba!")) as llm:
            for path, args in [("sms/send",dict(contact="Derya",text="Merhaba")),
                               ("call/start",dict(contact="Derya")),("call/speak",dict(text="Nasılsın?"))]:
                self.phone_post(path,**args)
                prompt = " ".join(llm.call_args.args[:2])
                for cue in ("Güven:12","önce doğrulama ister","mola ister","age-appropriate"):
                    self.assertIn(cue,prompt)
                self.assertNotIn("Libido:",prompt)
        reset = self.request(url,dict(name="Derya",reset=True))
        self.assertNotIn("önce doğrulama ister",reset["choices"])
        self.assertFalse(reset["psych"]["characters"]["Derya"]["manual_axes"])

    def test_social_map_private_sms_and_call(self):
        self.app.LOCAL_STORE["lorebooks"][0].update(entries=[dict(id="v",name="Valeria",content="Kadın, 45 yaş")],
            social_links=[dict(a="@v",b="{{user}}",left="Anne",right="Çocuk"),
                          dict(a="=Elif",b="=Can",left="Patron",right="Çalışan")])
        with patch.object(self.app.LMS_BRIDGE, "_complete_utility_llm",return_value=(True,"Merhaba!")) as llm:
            for path, args in [("sms/send",dict(contact="Valeria",text="Merhaba")),
                               ("call/start",dict(contact="Valeria")),("call/speak",dict(text="Nasılsın?"))]:
                self.phone_post(path,**args)
                prompt = " ".join(llm.call_args.args[:2])
                self.assertIn('["Valeria", "Anne", "Deniz", "Çocuk"]',prompt)
                self.assertNotIn("Patron",prompt)
            self.app.LOCAL_STORE.setdefault("lmstudio_settings",{})["enable_lorebook"]=False
            self.phone_post("call/speak",text="Görüşürüz.")
            self.assertNotIn("LOREBOOK SOCIAL MAP",llm.call_args.args[1])

    def test_creator_post_private_dm_and_wallet(self):
        cid = fixtures.CID
        url = "/__local_phone/onlyfans/action"
        def state():
            return self.request(f"/__local_phone/state?conv_id={cid}")
        def action(verb, code=200, **kw):
            account = state()["onlyfans"]
            body = dict(conv_id=cid, currency=account["currency"], rev=account["rev"], action=verb)
            return self.request(url, {**body, **kw}, code=code)

        before = state()["bank"]["balance"]
        action("payout", 400, amount=500)
        for price in ("-1", "nan", "2.555", "1e10", ""):
            action("price", 400, price=price)
        action("price", price="129,90")
        action("publish", 400, text="  ")
        action("publish", 400, text="A" * 3001)
        action("publish", text="Kıyıda yeni bir öykü", amount=99999)
        action("publish", 400, text="Kıyıda yeni bir öykü", rev=1)
        page = state()["onlyfans"]
        self.assertEqual(page["fees"], 12990)
        self.assertTrue(0 < page["tips"] <= 25000)
        self.assertEqual(page["available"], 12990 + page["tips"])
        self.assertEqual(page["unread"], 1)
        self.assertEqual(page["subscribers"], 1)
        self.assertEqual(page, state()["onlyfans"])
        handle = page["threads"][0]["handle"]
        action("read", handle=handle)
        self.assertEqual(state()["onlyfans"]["unread"], 0)
        with patch.object(self.app.LMS_BRIDGE, "_complete_utility_llm", return_value=(True, "Yazını okudum.")) as model:
            action("reply", 400, handle="@unknown", text="Selam")
            model.assert_not_called()
            action("reply", handle=handle, text="Yarın yeni bölüm!")
            self.assertIn("Kıyıda yeni bir öykü", model.call_args.args[1])
            self.assertNotIn("Deniz", model.call_args.args[1])
            self.assertNotIn("12990", model.call_args.args[1])
        self.assertEqual(state()["onlyfans"]["threads"][0]["messages"][-1]["text"], "Yazını okudum.")
        with patch.object(self.app.LMS_BRIDGE, "_complete_utility_llm", return_value=(False, "")):
            self.assertFalse(action("reply", handle=handle, text="Teşekkürler.")["answered"])
        self.assertEqual(state()["bank"]["balance"], before)
        paid = action("payout", amount=1000000)
        self.assertEqual(paid["transaction"]["amount"], page["available"] / 100)
        self.assertAlmostEqual(paid["bank"]["balance"], before + page["available"] / 100)
        action("payout", 400)
        self.assertEqual(state()["onlyfans"]["available"], 0)
        self.assertEqual(len([t for t in state()["bank"]["transactions"] if t.get("party")=="OnlyFans"]), 1)
        with patch.object(self.app.LMS_BRIDGE, "generate_chat_reply", return_value={
                "ok":True, "content":"Telefonumu bıraktım."}) as model, patch.object(
                self.app.LMS_BRIDGE, "schedule_auto_memory_and_summary"):
            self.request("/__local_api/v2/chat", dict(character_id=fixtures.CHAR, conversation_id=cid,
                                                     message="Telefonuma baktım."))
            context = model.call_args.kwargs["phone_context"]
            self.assertIn("PRIVATE ONLYFANS", context)
            self.assertIn("Kıyıda yeni bir öykü", context)
            ph = self.app.LOCAL_STORE["conversation_phone"][cid]
            self.assertEqual(ph["onlyfans"]["turns"], 1)
            self.request("/__local_api/v2/chat", dict(character_id=fixtures.CHAR, conversation_id=cid,
                                                      regenerate=True))
            self.assertEqual(ph["onlyfans"]["turns"], 1)

    def test_creator_renewal_and_later_engagement(self):
        phone = phone_os.get_or_init_phone({}, "story")
        world = dict(date="2026-12-01", time="08:30")
        def post(verb, **kw):
            onlyfans.apply({}, {}, phone, None, None, world, "", dict(action=verb, currency="₺",
                           rev=onlyfans.state(phone, "₺")["rev"], **kw))
        post("publish", text="Duyuru")
        self.assertEqual(onlyfans.state(phone, "₺")["fees"], 0)
        post("price", price="80")
        world["date"] = "2026-12-30"
        rev = phone["onlyfans"]["rev"]
        onlyfans.advance(phone, world, "one")
        self.assertEqual(phone["onlyfans"]["rev"], rev)
        self.assertEqual(onlyfans.state(phone, "₺")["fees"], 0)
        world["date"] = "2026-12-31"
        onlyfans.advance(phone, world, "two")
        onlyfans.advance(phone, world, "two")
        self.assertEqual(onlyfans.state(phone, "₺")["fees"], 8000)
        with patch.object(onlyfans.random, "random", return_value=0):
            onlyfans.advance(phone, world, "three")
        state = onlyfans.state(phone, "₺")
        self.assertEqual(state["fees"], 16000)
        self.assertEqual((state["subscribers"], state["unread"]), (2,2))
        self.assertEqual(onlyfans.state(phone, "$")["available"], 0)
        self.assertNotIn(state["threads"][1]["handle"], onlyfans.reply_prompt(
            phone["onlyfans"], dict(handle=state["threads"][0]["handle"], text="Selam")))

    def test_creator_media_cards_legacy_and_reactions(self):
        # Parser checks: album, photo, video, explicit count/duration, plain italic preservation
        scene = onlyfans.parse_post("*{{user}} tatil resimlerini paylaşır.* Yazdan kalanlar")
        self.assertEqual(scene["media"]["kind"], "album")
        self.assertEqual(scene["caption"], "Yazdan kalanlar")
        alb = onlyfans.parse_post("*Ayna karşısında siyah iç çamaşırıyla çektiği resimlerini paylaşır.*")
        self.assertEqual(alb["caption"], "")
        self.assertEqual(alb["media"]["kind"], "album")
        self.assertIn("resimlerini paylaşır", alb["media"]["summary"])

        alb_cap = onlyfans.parse_post("*Yatak odasında çektiği 4 fotoğrafı paylaşır.* Bu gece size özel")
        self.assertEqual(alb_cap["caption"], "Bu gece size özel")
        self.assertEqual(alb_cap["media"]["kind"], "album")
        self.assertEqual(alb_cap["media"]["count"], 4)

        pho = onlyfans.parse_post("*Balkonda kahvesiyle bir selfie çeker.*")
        self.assertEqual(pho["media"]["kind"], "photo")
        self.assertEqual(pho["caption"], "")

        vid = onlyfans.parse_post("*Duş sonrası 2 dakikalık kısa bir video yükler.* Sesi açın")
        self.assertEqual(vid["media"]["kind"], "video")
        self.assertEqual(vid["media"]["duration"], "2:00")
        self.assertEqual(vid["caption"], "Sesi açın")

        plain = onlyfans.parse_post("Bugün *gerçekten* harika bir geceydi.")
        self.assertIsNone(plain["media"])
        self.assertEqual(plain["caption"], "Bugün *gerçekten* harika bir geceydi.")

        forced = onlyfans.parse_post("Yatakta gün ışığı altında pozlar", forced_kind="album")
        self.assertEqual(forced["media"]["kind"], "album")
        self.assertEqual(forced["caption"], "")

        # Legacy stored post without `media` key renders as card without mutating saved data
        legacy_phone = phone_os.get_or_init_phone({}, "legacy")
        legacy_post = dict(text="*Bacaklarının resimlerini paylaşır.*", at="2026-12-14 23:10", currency="₺", tips=0)
        legacy_phone["onlyfans"] = dict(onlyfans.empty(), posts=[legacy_post])
        rendered = onlyfans.state(legacy_phone, "₺")["posts"][0]
        self.assertEqual(rendered["media"]["kind"], "album")
        self.assertEqual(rendered["caption"], "")
        self.assertNotIn("media", legacy_post)

        # HTTP flow: publish media post, verify first DM does NOT quote stage narration, verify prompt & context
        cid = fixtures.CID
        url = "/__local_phone/onlyfans/action"
        def state():
            return self.request(f"/__local_phone/state?conv_id={cid}")
        def action(verb, code=200, **kw):
            account = state()["onlyfans"]
            body = dict(conv_id=cid, currency=account["currency"], rev=account["rev"], action=verb)
            return self.request(url, {**body, **kw}, code=code)

        action("publish", 400, text="*   *")
        action("publish", 400, text="Test", media_kind="pdf")
        action("publish", text="*Bacaklarının resimlerini paylaşır.*")
        page = state()["onlyfans"]
        self.assertEqual(page["posts"][0]["media"]["kind"], "album")
        self.assertEqual(page["posts"][0]["caption"], "")
        first_dm = page["threads"][0]["messages"][0]["text"]
        self.assertNotIn("*", first_dm)
        self.assertNotIn("paylaşır", first_dm)

        handle = page["threads"][0]["handle"]
        with patch.object(self.app.LMS_BRIDGE, "_complete_utility_llm", return_value=(True, "Albüm efsaneydi.")) as model:
            action("reply", handle=handle, text="Beğendin mi?")
            prompt = model.call_args.args[1]
            self.assertIn("photo album", prompt)
            self.assertIn("Bacaklarının resimlerini paylaşır.", prompt)
            self.assertIn("(none, media only)", prompt)

        ctx = onlyfans.context(self.app.LOCAL_STORE["conversation_phone"][cid])
        self.assertIn("Subscriber-only photo album post (simulated media)", ctx)
        self.assertIn("Bacaklarının resimlerini paylaşır.", ctx)

    def test_creator_profile_username_and_delete_post(self):
        cid = fixtures.CID
        url = "/__local_phone/onlyfans/action"
        def state():
            return self.request(f"/__local_phone/state?conv_id={cid}")
        def action(verb, code=200, **kw):
            account = state()["onlyfans"]
            body = dict(conv_id=cid, currency=account["currency"], rev=account["rev"], action=verb)
            return self.request(url, {**body, **kw}, code=code)

        # Username validation & Turkish folding
        for bad_user in ("ab", "a..b", "bad name", "_lead", "trail.", "a" * 25):
            action("profile", 400, profile=dict(username=bad_user))
        saved = action("profile", profile=dict(
            username="@Anya_Şık",
            display_name="Anya P.",
            tagline="Özel fotoğraf setleri",
            location="İstanbul",
            bio="Sadece abonelere özel samimi içerikler.",
            photo_note="Neon ışık altında ayna pozu",
        ))
        self.assertEqual(saved["profile"]["username"], "anya_sik")
        self.assertEqual(state()["onlyfans"]["profile"]["display_name"], "Anya P.")

        # Publish two posts, verify each gets an id, delete both while keeping wallet tips/fees intact
        action("price", price="100")
        action("publish", text="*Bacaklarının resimlerini paylaşır.*")
        action("publish", text="İkinci gönderi")
        page = state()["onlyfans"]
        self.assertEqual(len(page["posts"]), 2)
        first_id = page["posts"][0]["id"]
        second_id = page["posts"][1]["id"]
        self.assertTrue(first_id.startswith("ofp-") and second_id.startswith("ofp-"))
        bal_before = page["available"]
        self.assertGreater(bal_before, 0)

        action("delete_post", 400, post_id="nonexistent")
        action("delete_post", post_id=first_id)
        self.assertEqual([p["id"] for p in state()["onlyfans"]["posts"]], [second_id])
        action("delete_post", post_id=second_id)
        after_del = state()["onlyfans"]
        self.assertEqual(after_del["posts"], [])
        self.assertEqual(after_del["available"], bal_before)

        # Replying to a subscriber DM when 0 posts remain must not crash and must include OnlyFans profile
        handle = after_del["threads"][0]["handle"]
        with patch.object(self.app.LMS_BRIDGE, "_complete_utility_llm", return_value=(True, "Yeni paylaşımı bekliyorum!")) as llm:
            action("reply", handle=handle, text="Yakında yenisi geliyor")
            prompt = llm.call_args.args[1]
            self.assertIn("@anya_sik", prompt)
            self.assertIn("Sadece abonelere özel samimi içerikler.", prompt)
            self.assertIn("no active posts", prompt)

        ctx = onlyfans.context(self.app.LOCAL_STORE["conversation_phone"][cid])
        self.assertIn("@anya_sik", ctx)
        self.assertIn("Anya P.", ctx)

        # Legacy post without id can be deleted cleanly via legacy-0
        ph_leg = phone_os.get_or_init_phone({}, "legacy_del")
        ph_leg["onlyfans"] = dict(onlyfans.empty(), posts=[dict(text="Eski gönderi", at="2026-12-14 20:00", currency="₺", tips=0)])
        leg_id = onlyfans.state(ph_leg, "₺")["posts"][0]["id"]
        self.assertEqual(leg_id, "legacy-0")
        onlyfans.apply({}, {}, ph_leg, None, None, dict(date="2026-12-15", time="03:00"), "",
                       dict(action="delete_post", currency="₺", rev=0, post_id=leg_id))
        self.assertEqual(onlyfans.state(ph_leg, "₺")["posts"], [])

        # Resetting profile clears cleanly
        cleared = action("profile", profile={})
        self.assertEqual(cleared["profile"], {})

    def test_stores_catalog_and_shared_checkout(self):
        cid = fixtures.CID
        def catalog(name):
            return self.request(f"/__local_phone/shop/catalog?conv_id={cid}&store={name}")["items"]
        def post(url, code=200, **kw):
            return self.request("/__local_phone/shop/" + url, dict(conv_id=cid, **kw), code=code)
        self.assertFalse(catalog("anything"))
        shelves = {key: catalog(key) for key in phone_os.STORES}
        expected = {"veste": {"Ayakkabı", "Gömlek", "Jean", "Plaj"},
                    "mira": {"Çanta", "Saat", "Kemer"},
                    "filem": {"Meyve", "Sebze", "İçki", "Cinsel sağlık"},
                    "luma": {"Ten makyajı", "Cilt bakımı", "Parfüm"},
                    "volt": {"Telefon", "Bilgisayar", "Kulaklık"}}
        self.assertTrue({"Nike", "Adidas", "Puma", "Victoria's Secret", "Gucci", "Prada"} <=
                        {i["brand"] for i in shelves["veste"]})
        self.assertTrue({"Christian Dior", "Tom Ford"} <= {i["brand"] for i in shelves["luma"]})
        for store, rows in shelves.items():
            self.assertGreater(len(rows), 100)
            self.assertTrue(all(i["store"] == store and i["image"].startswith("https://") and
                                i["brand"] and i["price"] > 0 for i in rows))
            for gender in (["Kadın", "Erkek"] if store in ("veste", "mira") else [""]):
                self.assertTrue(expected[store] <= {i["category"] for i in rows if i["gender"] == gender})
        post("product", store="mira", gender="Erkek", name="Mor atkı", price=150)
        state = self.request(f"/__local_phone/state?conv_id={cid}")
        self.assertEqual(state["shop"]["catalog"][0]["store"], "mira")
        self.assertEqual(state["shop"]["catalog"][0]["gender"], "Erkek")
        self.assertLess(len(state["shop"]["catalog"]), 150)
        post("cart", 400, item={"id":"sku-unknown"})
        grocery = min(shelves["filem"], key=lambda i: i["price"])
        shirt = min(shelves["veste"], key=lambda i: i["price"])
        for i in (grocery, shirt):
            cart = post("cart", item={"id": i["id"], "price": 0.01, "name": "fake"})["cart"]
            self.assertEqual(cart[-1]["price"], i["price"])
        result = post("checkout")
        self.assertEqual(result["cart"], [])
        self.assertEqual(result["inventory"][-1]["name"], shirt["name"])
        self.assertTrue(result["inventory"][-1]["is_outfit"])
        self.assertAlmostEqual(result["bank"]["balance"], state["bank"]["balance"] - shirt["price"] - grocery["price"])
        self.assertTrue(all(i["image"].startswith("https://") for i in hotsecret.CATALOG))
        self.assertTrue(any(not i.get("representative") for i in hotsecret.CATALOG))

    def phone_post(self, path, code=200, **kw):
        return self.request("/__local_phone/" + path, dict(conv_id=fixtures.CID, **kw), code=code)

    def phone_state(self):
        return self.request(f"/__local_phone/state?conv_id={fixtures.CID}")

    def test_meirair_card_payment_without_cash_and_no_fallback(self):
        post = self.phone_post
        self.request(f"/__local_lms/v2/world/{fixtures.CID}", dict(date="2026-12-31", time="20:00"))
        balance = self.phone_state()["bank"]["balance"]
        ticket = post("air/quote", origin="IST", destination="SYD", departure="2027-01-01T02:30")["ticket"]
        post("air/book", 400, **ticket)
        post("air/book", 400, payment="credit", **ticket)
        post("bank/issue", day=10, limit=ticket["price"]-1)
        post("air/book", 400, payment="credit", **ticket)
        self.assertEqual(self.phone_state()["bank"]["debt"], 0)
        post("bank/cancel")
        post("bank/issue", day=10, limit=ticket["price"])
        last4 = self.phone_state()["bank"]["credit"]["last4"]
        post("air/book", 400, payment="invalid", **ticket)
        post("air/book", 400, payment="credit", card_last4="0000", **ticket)
        self.assertFalse(self.phone_state()["flights"])
        booked = post("air/book", payment="credit", card_last4=last4, **ticket)
        self.assertIn(last4, booked["ticket"]["account"])
        post("air/book", 400, payment="credit", **ticket)
        state = self.phone_state()
        self.assertEqual(len(state["flights"]), 1)
        self.assertEqual(state["bank"]["balance"], balance)
        self.assertEqual(state["bank"]["credit"]["due"], "2027-01-10")
        self.assertEqual(state["bank"]["debt"], ticket["price"])
        self.assertEqual(state["bank"]["transactions"][-1]["kind"], "credit_purchase")

    def test_phone_card_orders_rota_and_refund(self):
        post = self.phone_post
        self.request(f"/__local_lms/v2/world/{fixtures.CID}", dict(date="2026-12-15", time="12:00"))
        balance = self.phone_state()["bank"]["balance"]
        post("bank/issue", day=10, limit=100000000)
        ride = dict(pickup="Ev", destination="Kadıköy Sahil", class_id="comfort", payment="credit")
        fare = post("uber/ride/request", **ride)["ride"]["fare"]
        self.assertEqual(self.phone_state()["bank"]["debt"], fare)
        cancel = post("uber/ride/cancel")
        self.assertEqual(cancel["transaction"]["kind"], "credit_refund")
        self.assertEqual(cancel["bank"]["credit"]["due"], "")
        post("uber/ride/cancel", 400)
        food = post("uber/eats/order", restaurant_id="ocakbasi-34", payment="credit",
                    items=[dict(id="o34-adana", qty=1)])["order"]
        hs = self.request(f"/__local_phone/hotsecret/catalog?conv_id={fixtures.CID}")["items"][0]
        order = post("hotsecret/order", items=[dict(id=hs["id"], qty=1)], payment="credit")["order"]
        car = self.request(f"/__local_phone/rota?conv_id={fixtures.CID}&tab=car&code=TR&q=T10X&condition=new")["items"][0]
        post("shop/checkout", listing_id=car["id"], price=car["price"], currency=car["currency"],
             color="Kırmızı", payment="credit")
        bank = self.phone_state()["bank"]
        self.assertEqual(bank["balance"], balance)
        self.assertAlmostEqual(bank["debt"], food["total"] + order["total"] + car["price"])

    def test_refund_settled_card_ride_preserves_new_debt(self):
        post = self.phone_post
        self.request(f"/__local_lms/v2/world/{fixtures.CID}", dict(date="2026-12-15", time="12:00"))
        post("bank/issue", day=10, limit=50000)
        initial = self.phone_state()["bank"]["balance"]
        post("uber/ride/request", pickup="Ev", destination="Kadıköy", class_id="comfort", payment="credit")
        post("bank/pay")
        post("shop/checkout", payment="credit", item=dict(id="dummy", name="Ürün", price=500))
        bank = post("uber/ride/cancel")["bank"]
        self.assertEqual(bank["debt"], 500)
        self.assertAlmostEqual(bank["balance"], initial)

    def test_credit_calendar_debt_and_closing_accounts(self):
        post = self.phone_post
        def bank():
            return self.phone_state()["bank"]
        def clock(day):
            self.request(f"/__local_lms/v2/world/{fixtures.CID}", dict(date=day, time="12:00"))
        def buy(price, code=200):
            post("shop/checkout", code, payment="credit", item=dict(id="dummy", name="Ürün", price=price))
        clock("2026-12-15")
        initial = bank()["balance"]
        post("bank/issue", 400, day=29, limit=15000)
        post("bank/issue", day=10, limit=15000)
        post("bank/issue", 400, day=10, limit=15000)
        buy(300)
        buy(15000, 400)
        self.assertEqual(bank()["credit"]["due"], "2027-01-10")
        self.assertEqual(bank()["debt"], 300)
        post("bank/cancel", 400)
        clock("2027-01-09")
        self.assertEqual(bank()["balance"], initial)
        clock("2027-01-10")
        self.assertEqual(bank()["credit"]["debt"], 0)
        clock("2027-01-11")
        self.assertEqual(bank()["balance"], initial - 300)
        buy(6000)
        clock("2027-02-14")
        self.assertEqual(bank()["debt"], 6000)
        post("bank/deposit", amount=5000)
        self.assertEqual(bank()["balance"], initial - 1300)
        buy(100)
        post("bank/pay")
        self.assertEqual(bank()["balance"], initial - 1400)
        post("bank/cancel")
        self.assertIsNone(bank()["credit"])
        post("bank/open", label="Yan hesap", kind="cash")
        extra = bank()["accounts"][-1]["meter_id"]
        post("bank/close", 400, meter_id="local-main")
        post("bank/internal-transfer", from_meter_id="local-main", to_meter_id=extra, amount=100)
        post("bank/close", 400, meter_id=extra)
        post("bank/internal-transfer", from_meter_id=extra, to_meter_id="local-main", amount=100)
        post("bank/close", meter_id=extra)
        self.assertFalse(bank()["accounts"])

    def test_rota_price_color_and_inventory(self):
        base = f"/__local_phone/rota?conv_id={fixtures.CID}&"
        def first(q):
            return self.request(base + q)["items"][0]
        def purchase(item, code=200, color=""):
            return self.phone_post("shop/checkout", code, listing_id=item["id"], price=item["price"],
                                   currency=item["currency"], color=color)
        self.assertIn("İstanbul", self.request(base + "tab=cities&q=istan")["cities"])
        self.phone_post("bank/deposit", amount=98000000)
        paris = first("tab=home&code=FR&q=Paris")
        purchase(dict(paris, price=1), 409)
        home = purchase(paris)["inventory"][-1]
        self.assertEqual((home["city"], home["local_currency"], home["age"]), ("Paris", "EUR", paris["age"]))
        purchase(paris, 409)
        car = first("tab=car&code=TR&q=T10X&condition=new")
        purchase(car, 409, "invalid")
        auto = purchase(car, color="Kırmızı")["inventory"][-1]
        self.assertEqual((auto["color"], auto["km"]), ("Kırmızı", 0))
        self.assertGreater(first("tab=car&code=TR&q=T10X&condition=used")["km"], 0)
        self.assertEqual(first("tab=car&code=JP&custom=Marka&q=Model")["local_currency"], "JPY")

    def test_contacts_and_persisted_photos(self):
        post = self.phone_post
        def contacts():
            return {c["name"]: c for c in self.phone_state()["contacts"]}
        name = "Selin Deniz"
        post("contacts/add", name=name)
        post("wallpaper", 400, value="https://invalid.example")
        post("contacts/edit", 400, name=name, value="data:image/jpeg;base64,AA==")
        photo = "/uploads/one.png"
        with patch.object(self.app, "save_phone_photo", return_value=photo):
            post("wallpaper", value="upload")
            post("photos/save", key="dating", value="upload")
            post("contacts/edit", name=name, value="upload")
        stored = self.app.load_local_store()
        self.assertEqual(stored["phone_wallpaper"], photo)
        self.assertEqual(stored["conversation_phone"][fixtures.CID]["photos"]["dating"], photo)
        self.assertEqual(contacts()[name]["avatar_url"], photo)
        self.app.LOCAL_STORE["conversation_phone"][fixtures.CID]["threads"][name] = []
        post("contacts/edit", name=name, value="")
        self.assertFalse(contacts()[name].get("personal_photo"))
        post("contacts/edit", name=name, remove=True)
        self.assertNotIn(name, contacts())
        self.assertIn(name, self.phone_state()["threads"])
        post("contacts/add", name=name)
        self.assertIn(name, contacts())

    def test_air_booking_clock_and_reminder(self):
        cid = fixtures.CID
        def post(verb, code=200, **kw):
            return self.request("/__local_phone/air/" + verb, dict(conv_id=cid, **kw), code=code)
        def clock(date, time):
            self.request(f"/__local_lms/v2/world/{cid}", dict(date=date, time=time))
            return self.request(f"/__local_phone/air/status?conv_id={cid}")["flights"]

        self.assertGreater(len(meirair.AIRPORTS), 4000)
        for q, code in [("istanbul", "IST"), ("londra", "LHR"), ("Tokyo", "HND"), ("JFK", "JFK")]:
            rows = self.request(f"/__local_phone/air/airports?q={q}")["airports"]
            self.assertIn(code, [r["code"] for r in rows])
        self.assertEqual(clock("2026-12-31", "20:00"), [])
        flight = dict(origin="IST", destination="ESB", departure="2027-01-01T02:30")
        for bad in [dict(destination="IST"), dict(origin="ZZZ"), dict(departure="2026-12-31T19:00"),
                    dict(departure="2027-02-30T08:30")]:
            post("quote", 400, **{**flight, **bad})
        before = self.request(f"/__local_phone/state?conv_id={cid}")["bank"]["balance"]
        long_trip = post("quote", **dict(flight, destination="SYD"))["ticket"]
        post("book", 400, **long_trip)
        quote = post("quote", **flight)["ticket"]
        post("book", 400, **dict(quote, price=1))
        result = post("book", **quote)
        post("book", 400, **quote)
        self.assertAlmostEqual(result["bank"]["balance"], before - quote["price"])
        phone = self.app.LOCAL_STORE["conversation_phone"][cid]
        self.assertIn("Ankara", meirair.context(phone))
        self.assertEqual(len(phone["flights"]), 1)
        self.assertFalse(clock("2026-12-31", "20:29")[0]["notify"])
        alert = clock("2026-12-31", "20:30")[0]
        self.assertTrue(alert["notify"])
        self.assertEqual(alert["minutes"], 360)
        self.assertTrue(clock("2027-01-01", "01:15")[0]["notify"])
        post("seen", id=alert["id"])
        self.assertFalse(clock("2027-01-01", "02:29")[0]["notify"])
        self.assertEqual(clock("2027-01-01", "02:30")[0]["status"], "Uçuşta")
        done = clock("2027-01-01", "06:00")[0]
        self.assertEqual(done["status"], "Tamamlandı")
        self.assertFalse(done["due"])

    def test_uber_eats_and_uber_ride_sync(self):
        cid = fixtures.CID
        st0 = self.request(f"/__local_phone/state?conv_id={cid}")
        self.assertGreaterEqual(len(st0["uber"]["restaurants"]), 32)
        self.assertEqual(len(uber.RESTAURANT_BY_ID), len(uber.RESTAURANTS))
        dishes = [d["id"] for r in uber.RESTAURANTS for d in r["menu"]]
        self.assertGreaterEqual(len(set(dishes)), 180)
        self.assertEqual(len(set(dishes)), len(dishes))
        self.assertEqual(len(st0["uber"]["ride_classes"]), 5)
        bal0 = st0["bank"]["balance"]

        # Uber Eats validation
        self.request("/__local_phone/uber/eats/order", dict(conv_id=cid, restaurant_id="nope", items=[]), code=400)
        self.request("/__local_phone/uber/eats/order", dict(conv_id=cid, restaurant_id="ocakbasi-34", items=[]), code=400)
        self.request("/__local_phone/uber/eats/order", dict(conv_id=cid, restaurant_id="ocakbasi-34",
                     items=[dict(id="o34-adana", qty=0)]), code=400)

        # Place Uber Eats order -> deducts MeirBank balance & records order
        ord_res = self.request("/__local_phone/uber/eats/order", dict(
            conv_id=cid, restaurant_id="ocakbasi-34",
            items=[dict(id="o34-adana", qty=1), dict(id="o34-ayran", qty=1)],
            address="Moda Ev", note="Zili çalma",
        ))
        order = ord_res["order"]
        self.assertEqual(order["status"], "Yolda")
        self.assertAlmostEqual(ord_res["bank"]["balance"], bal0 - order["total"])
        deliv = self.request("/__local_phone/uber/eats/deliver", dict(conv_id=cid, order_id=order["id"]))
        self.assertEqual(deliv["order"]["status"], "Teslim edildi")

        # Uber Ride estimate, request, concurrent guard, cancel + refund, then complete + location sync
        est = self.request("/__local_phone/uber/ride/estimate", dict(conv_id=cid, pickup="Ev", destination="Kadıköy Sahil"))
        self.assertEqual(len(est["estimate"]["options"]), 5)
        self.request("/__local_phone/uber/ride/request", dict(conv_id=cid, pickup="Ev", destination="Ev", class_id="uberx"), code=400)

        bal_before_ride = self.request(f"/__local_phone/state?conv_id={cid}")["bank"]["balance"]
        req_r = self.request("/__local_phone/uber/ride/request", dict(conv_id=cid, pickup="Ev", destination="Kadıköy Sahil", class_id="comfort"))
        fare = req_r["ride"]["fare"]
        self.assertAlmostEqual(req_r["bank"]["balance"], bal_before_ride - fare)
        self.request("/__local_phone/uber/ride/request", dict(conv_id=cid, pickup="Ev", destination="AVM", class_id="uberx"), code=400)

        # Cancel refunds exact fare
        canc = self.request("/__local_phone/uber/ride/cancel", dict(conv_id=cid))
        self.assertEqual(canc["ride"]["status"], "İptal edildi")
        self.assertAlmostEqual(canc["bank"]["balance"], bal_before_ride)

        # Request again and complete -> updates story location!
        self.request("/__local_phone/uber/ride/request", dict(conv_id=cid, pickup="Ev", destination="Kadıköy Sahil", class_id="uberx"))
        comp = self.request("/__local_phone/uber/ride/complete", dict(conv_id=cid))
        self.assertEqual(comp["location"], "Kadıköy Sahil")
        st_end = self.request(f"/__local_phone/state?conv_id={cid}")
        self.assertEqual(st_end["story_location"], "Kadıköy Sahil")
        self.assertIsNone(st_end["uber"]["active_ride"])

        ctx = uber.context(self.app.LOCAL_STORE["conversation_phone"][cid])
        self.assertIn("Ocakbaşı 34", ctx)
        self.assertIn("Kadıköy Sahil", ctx)

    def test_hotsecret_900_catalog_filters_order_and_equip(self):
        # 1. Verify >=100 unique products in EVERY category (900 total) matching exact screenshot hierarchy
        expected_cats = [
            "Seks Oyuncakları", "Vibratörler", "Erkek Mastürbatörleri", "Dildolar",
            "Anal Oyuncaklar", "Bağlama", "İç Çamaşırı", "Yağlayıcı", "Cinsel Sağlık",
        ]
        self.assertEqual(hotsecret.CATEGORIES, expected_cats)
        self.assertGreaterEqual(len(hotsecret.CATALOG), 900)
        self.assertEqual(len(hotsecret.CATALOG_BY_ID), len(hotsecret.CATALOG))
        self.assertEqual(len({x["name"] for x in hotsecret.CATALOG}), len(hotsecret.CATALOG))
        for cat in expected_cats:
            cat_items = [x for x in hotsecret.CATALOG if x["category"] == cat]
            self.assertGreaterEqual(len(cat_items), 100, f"{cat} has <100 products")
            self.assertTrue(all(x["price_try"] > 0 and len(x["desc"]) >= 25 for x in cat_items))

        cid = fixtures.CID
        st0 = self.request(f"/__local_phone/state?conv_id={cid}")
        self.assertEqual(st0["hotsecret"]["total_products"], len(hotsecret.CATALOG))
        self.assertGreater(st0["hotsecret"]["new_count"], 50)
        bal0 = st0["bank"]["balance"]

        # 2. HTTP catalog filtering: Yeni, category, gender, subcategory, Turkish search, sorting, pagination
        p1 = self.request(f"/__local_phone/hotsecret/catalog?conv_id={cid}&page=1&page_size=24")
        self.assertEqual(p1["total"], len(hotsecret.CATALOG))
        self.assertEqual(len(p1["items"]), 24)

        bdsm_f = self.request(f"/__local_phone/hotsecret/catalog?conv_id={cid}&category={urllib.parse.quote('Bağlama')}&gender={urllib.parse.quote('Kadın')}")
        self.assertGreaterEqual(bdsm_f["total"], 80)
        self.assertTrue(all(it["gender"] in ("Kadın", "Çift") for it in bdsm_f["items"]))

        men_m = self.request(f"/__local_phone/hotsecret/catalog?conv_id={cid}&category={urllib.parse.quote('Erkek Mastürbatörleri')}&gender={urllib.parse.quote('Erkek')}&sort=price_asc")
        self.assertEqual(men_m["total"], hotsecret.CATEGORY_COUNTS["Erkek Mastürbatörleri"])
        self.assertGreater(men_m["total"], 100)
        prices = [it["price"] for it in men_m["items"]]
        self.assertEqual(prices, sorted(prices))

        q_res = self.request(f"/__local_phone/hotsecret/catalog?conv_id={cid}&q=kelepce")
        self.assertGreaterEqual(q_res["total"], 5)

        rated_res = self.request(f"/__local_phone/hotsecret/catalog?conv_id={cid}&sort=rating")
        self.assertEqual(rated_res["total"], len(hotsecret.CATALOG))
        self.assertIsNotNone(rated_res["items"][0]["rating"])

        ling_res = self.request(f"/__local_phone/hotsecret/catalog?conv_id={cid}&category={urllib.parse.quote('İç Çamaşırı')}&gender={urllib.parse.quote('Kadın')}")
        self.assertGreaterEqual(ling_res["total"], 70)
        ling_item = next(it for it in ling_res["items"] if it["is_outfit"])
        toy_item = men_m["items"][0]

        # 3. Order validation
        self.request("/__local_phone/hotsecret/order", dict(conv_id=cid, items=[]), code=400)
        self.request("/__local_phone/hotsecret/order", dict(conv_id=cid, items=[dict(id="bad-id", qty=1)]), code=400)
        self.request("/__local_phone/hotsecret/order", dict(conv_id=cid, items=[dict(id=ling_item["id"], qty=0)]), code=400)

        # 4. Place discreet order -> exact MeirBank debit, free shipping check, inventory & private memory
        ord_res = self.request("/__local_phone/hotsecret/order", dict(
            conv_id=cid,
            items=[dict(id=ling_item["id"], qty=2), dict(id=toy_item["id"], qty=1)],
            address="Moda Ev",
            note="Gizli paket, zili çalma",
        ))
        order = ord_res["order"]
        self.assertTrue(order["discreet"])
        self.assertEqual(order["status"], "Gizli Kargoda")
        self.assertAlmostEqual(ord_res["bank"]["balance"], bal0 - order["total"])
        if order["subtotal"] >= st0["hotsecret"]["free_shipping_limit"]:
            self.assertEqual(order["shipping"], 0.0)

        # 5. Deliver & Equip wearable lingerie (reject non-wearable toy!)
        deliv = self.request("/__local_phone/hotsecret/deliver", dict(conv_id=cid, order_id=order["id"]))
        self.assertEqual(deliv["order"]["status"], "Teslim edildi")

        st1 = self.request(f"/__local_phone/state?conv_id={cid}")
        inv = st1["hotsecret"]["inventory"]
        wearable = next(x for x in inv if x["is_outfit"])
        non_wearable = next(x for x in inv if not x["is_outfit"])

        self.request("/__local_phone/hotsecret/equip", dict(conv_id=cid, inv_id=non_wearable["inv_id"]), code=400)
        eq = self.request("/__local_phone/hotsecret/equip", dict(conv_id=cid, inv_id=wearable["inv_id"]))
        self.assertTrue(eq["item"]["equipped"])
        self.assertIn(wearable["name"], eq["outfit"])

        ctx = hotsecret.context(self.app.LOCAL_STORE["conversation_phone"][cid])
        self.assertIn("PRIVATE HOTSECRET", ctx)
        self.assertIn(wearable["name"], ctx)

        # Toggle off clears outfit cleanly
        uneq = self.request("/__local_phone/hotsecret/equip", dict(conv_id=cid, inv_id=wearable["inv_id"]))
        self.assertFalse(uneq["item"]["equipped"])
        self.assertEqual(uneq["outfit"], "")

    def test_world_dating_catalog(self):
        from collections import Counter
        from meirchat_v2_engine import tr_ascii_fold
        cards = list(dating.PROFILES.values())
        self.assertEqual(len(dating.BY_COUNTRY), 197)
        self.assertEqual(len(cards), 59100)
        self.assertEqual(len({tr_ascii_fold(p["name"]) for p in cards}), len(cards))
        self.assertEqual(len({p["bio"] for p in cards}), len(cards))
        self.assertEqual({p["age"] for p in cards}, set(range(18, 81)))
        for country, keys in dating.BY_COUNTRY.items():
            counts = Counter(dating.PROFILES[k]["gender"] for k in keys)
            self.assertEqual(counts, {"F": 100, "M": 100, "TW": 100}, country)
            self.assertEqual(len({dating.PROFILES[k]["photo"] for k in keys}), len(keys), country)
        photos = set()
        for card in cards:
            group = "M" if card["gender"] == "M" else "F"
            slot = card["photo"]
            self.assertIn(slot, dating.PHOTO_AGES[group])
            self.assertLessEqual(abs(dating.PHOTO_AGES[group][slot] - card["age"]), 7)
            photos.add(slot)
            self.assertTrue(card["city"] and card["job"] and len(set(card["interests"])) >= 3)
        self.assertEqual(len(photos), 516)
        assets = ROOT / "meirchat" / "dating-v2"
        self.assertEqual({int(p.stem) for p in assets.glob("*.webp")}, photos)
        import hashlib
        hashes = set()
        for slot in photos:
            payload = (assets / f"{slot}.webp").read_bytes()
            self.assertEqual(payload[:4], b"RIFF")
            self.assertEqual(payload[8:12], b"WEBP")
            self.assertEqual(int.from_bytes(payload[4:8], "little") + 8, len(payload))
            hashes.add(hashlib.sha256(payload).digest())
        self.assertEqual(len(hashes), len(photos))

    def test_dating_photo_continuity(self):
        cid = fixtures.CID
        phone = {}
        seen = set()
        for _ in range(516):
            deck = dating.state(phone, "Deniz", [], cid)["cards"]
            self.assertEqual(len({c["photo"] for c in deck}), dating.PAGE_SIZE)
            card = deck[0]
            self.assertNotIn(card["photo"], seen)
            seen.add(card["photo"])
            dating.choose({}, cid, phone, "Deniz", [], card["id"], "pass", "17:00")
        dating.choose({}, cid, phone, "Deniz", [], card["id"], "undo", "17:01")
        self.assertEqual(dating.state(phone, "Deniz", [], cid)["cards"][0], card)
        old_phone = {"dating": {"decisions": {"0": "match", card["id"]: "like"}}}
        data = dating.state(old_phone, "Deniz", [], cid)
        self.assertEqual(data["likes"][0]["photo"], card["photo"])
        self.assertEqual(data["matches"][0]["photo"], dating.PROFILES["0"]["photo"])

    def test_world_dating_filters_and_memory(self):
        cid = fixtures.CID
        url = f"/__local_phone/state?conv_id={cid}"
        state = self.request(url)["dating"]
        self.assertEqual(len(state["countries"]), 197)
        self.assertEqual(len(state["cards"]), dating.PAGE_SIZE)
        self.request(url + "&dating_min=81", code=400)
        self.request(url + "&dating_min=20&dating_max=18", code=400)
        self.request(url + "&dating_country=Unknown", code=400)
        for age in (18, 80):
            cards = self.request(url + f"&dating_min={age}&dating_max={age}")["dating"]["cards"]
            self.assertTrue(cards and all(p["age"] == age for p in cards))
        query = url + "&dating_gender=TW&dating_country=" + urllib.parse.quote("Japonya") + "&dating_min=51"
        cards = self.request(query)["dating"]["cards"]
        self.assertEqual(cards, self.request(query)["dating"]["cards"])
        self.assertTrue(all(c["country"] == "Japonya" and c["gender"] == "TW" and c["age"] >= 51 for c in cards))
        remember = "/__local_phone/dating/remember"
        vote = "/__local_phone/dating/choose"
        self.request(remember, dict(conv_id=cid, id=cards[0]["id"]), code=400)
        for card in cards:
            key = card["id"]
            res = self.request(vote, dict(conv_id=cid, id=key, action="like"))
            if res["outcome"] == "match":
                break
        else:
            self.fail("No match in the fixed test deck")
        name = card["name"]
        for _ in range(2):
            self.request(remember, dict(conv_id=cid, id=key))
        phone = self.request(query)
        self.assertIn(key, phone["dating"]["saved"])
        self.assertNotIn(card, phone["dating"]["cards"])
        self.assertIn(card, phone["dating"]["matches"])
        memories = self.request(f"/__local_lms/v2/state?conv_id={cid}")["memories"]
        saved = [m for m in memories if m.get("dating_id") == key]
        self.assertEqual(len(saved), 1)
        self.assertTrue(saved[0]["is_pinned"] and saved[0]["phone_private"])
        self.assertEqual(saved[0]["npc_name"], name)
        self.assertEqual(saved[0]["known_by"], ["Deniz", name])
        with patch.object(self.app.LMS_BRIDGE, "_complete_utility_llm", return_value=(True, "Merhaba!")) as llm:
            self.request("/__local_phone/sms/send", dict(conv_id=cid, contact=name, text="Selam!"))
            self.assertIn(name, llm.call_args.args[1])
            self.assertIn(card["job"], llm.call_args.args[1])
            self.request("/__local_phone/call/start", dict(conv_id=cid, contact=name))
            self.assertIn(name, llm.call_args.args[1])
            self.request("/__local_phone/call/end", dict(conv_id=cid))

    def test_international_dating_identity(self):
        contacts = [dict(name=p["name"], role="Tinder", dating_id=p["id"], bio=dating.description(p))
                    for p in dating.LEGACY]
        book = phone_os.discover_contacts({"contacts": contacts}, user_name="Deniz")
        self.assertEqual(len({c["phone_number"] for c in book}), 300)
        self.assertEqual({c["name"] for c in book}, {c["name"] for c in contacts})
        cid = fixtures.CID
        match = self.request("/__local_phone/dating/choose", dict(conv_id=cid, id="204", action="like"))
        self.assertEqual(match["outcome"], "match")
        with patch.object(self.app.LMS_BRIDGE, "_complete_utility_llm",
                          return_value=(True, "Tabii, dinliyorum.")) as llm:
            self.request("/__local_phone/sms/send", dict(conv_id=cid, contact="Inês Rocha", text="Selam"))
            prompt = llm.call_args.args[1]
            for fact in ("Inês Rocha", "trans kadın", "Lizbon, Portekiz", "Fado"):
                self.assertIn(fact, prompt)
        state = self.request(f"/__local_phone/state?conv_id={cid}")
        profile = state["dating"]["matches"][0]
        self.assertEqual(profile["gender"], "TW")
        self.assertNotIn(profile, state["dating"]["cards"])
        self.assertEqual([m["name"] for m in state["contacts"]].count("Inês Rocha"), 1)

    def test_tinder_pass_stack_and_unread_threads(self):
        cid = fixtures.CID
        def choose(key, action, code=200):
            return self.request("/__local_phone/dating/choose", dict(conv_id=cid, id=key, action=action), code=code)
        def state():
            return self.request(f"/__local_phone/state?conv_id={cid}")

        self.assertIsNone(state()["dating"]["undo_id"])
        choose("2", "pass")
        choose("3", "pass")
        choose("0", "like")
        choose("4", "like")
        for invalid in ("0", "4", "2", "99"):
            choose(invalid, "undo", 400)
        self.assertEqual(state()["dating"]["undo_id"], "3")
        self.assertEqual(choose("3", "undo")["profile"]["id"], "3")
        choose("3", "undo", 400)
        self.assertEqual(state()["dating"]["cards"][0]["id"], "3")
        choose("2", "undo")
        page = state()["dating"]
        self.assertEqual([p["id"] for p in page["cards"][:2]], ["2", "3"])
        self.assertEqual([p["id"] for p in page["matches"]], ["0"])
        self.assertEqual([p["id"] for p in page["likes"]], ["4"])
        self.assertEqual(page["passed"], 0)
        self.assertIsNone(page["undo_id"])
        choose("3", "pass")
        choose("", "revisit")
        choose("3", "undo", 400)

        name = page["matches"][0]["name"]
        with patch.object(self.app.LMS_BRIDGE, "_complete_utility_llm", return_value=(True, "Nasılsın?")):
            self.request("/__local_phone/sms/send", dict(conv_id=cid, contact=name, text="Selam"))
        phone = state()
        self.assertEqual(phone["unread_total"], 1)
        self.assertFalse(phone["threads"][name][-1]["read"])
        # A stale screen cannot clear an incoming reply it has never displayed.
        for message, expected in zip(phone["threads"][name], [1, 0]):
            self.request("/__local_phone/sms/read", dict(conv_id=cid, contact=name, through_id=message["id"]))
            self.assertEqual(state()["unread_total"], expected)

    def test_tinder_legacy_pass_respects_new_contacts(self):
        ph = {"dating":{"decisions":{"2":"pass","3":"pass","4":"like"}}}
        contacts = [{"name":"Sedef"}]
        self.assertEqual(dating.state(ph, "Deniz", contacts)["undo_id"], "2")
        dating.choose({}, "cid", ph, "Deniz", contacts, "2", "undo", "17:00")
        self.assertEqual(dating.state(ph, "Deniz", contacts)["cards"][0]["id"], "2")
        self.assertIsNone(dating.state(ph, "Deniz", contacts)["undo_id"])
        self.assertEqual(dating.state(ph, "Deniz", [])["undo_id"], "3")

    def test_tinder_user_profile_visible_to_matches_and_calls(self):
        cid = fixtures.CID
        # Validation checks
        for bad in (dict(age=17), dict(age=100), dict(age="abc"), dict(bio="x" * 801)):
            self.request("/__local_phone/dating/profile", dict(conv_id=cid, profile=bad), code=400)

        # Saving profile before any swipe must not crash dating.context()
        prof_in = dict(
            name="Deniz K.",
            age="26",
            gender="Erkek",
            city="İzmir, Türkiye",
            job="Fotoğrafçı",
            looking_for="Flört & eğlence",
            interests="Kahve, Gece yürüyüşü, kahve, Müzik",
            photo_note="Siyah deri ceketle sahilde gün batımı fotoğrafı",
            bio="Spontane planları ve iyi kahveyi severim.",
        )
        saved = self.request("/__local_phone/dating/profile", dict(conv_id=cid, profile=prof_in))
        self.assertEqual(saved["profile"]["age"], 26)
        self.assertEqual(saved["profile"]["interests"], ["Kahve", "Gece yürüyüşü", "Müzik"])
        ph = self.app.LOCAL_STORE["conversation_phone"][cid]
        ctx_before_swipe = dating.context(ph, "Merhaba", [])
        self.assertIn("Player's public Tinder profile", ctx_before_swipe)
        self.assertIn("Spontane planları ve iyi kahveyi severim.", ctx_before_swipe)

        st = self.request(f"/__local_phone/state?conv_id={cid}")
        self.assertEqual(st["dating"]["profile"]["job"], "Fotoğrafçı")

        # Match with Aylin Erden (id "0") and verify SMS + Written Call + Story context all see the Tinder profile
        match = self.request("/__local_phone/dating/choose", dict(conv_id=cid, id="0", action="like"))
        self.assertEqual(match["outcome"], "match")
        expected_bits = ("Deniz K.", "26", "İzmir, Türkiye", "Fotoğrafçı", "Flört & eğlence",
                         "Kahve, Gece yürüyüşü, Müzik", "Siyah deri ceketle sahilde gün batımı fotoğrafı",
                         "Spontane planları ve iyi kahveyi severim.")
        with patch.object(self.app.LMS_BRIDGE, "_complete_utility_llm",
                          return_value=(True, "Sahil fotoğrafın çok hoş!")) as llm:
            self.request("/__local_phone/sms/send", dict(conv_id=cid, contact="Aylin Erden", text="Selam!"))
            sms_prompt = llm.call_args.args[1]
            for bit in expected_bits:
                self.assertIn(bit, sms_prompt)

            # Non-Tinder story contact must NOT receive private Tinder profile
            self.request("/__local_phone/contacts/add", dict(conv_id=cid, name="Mert", role="Arkadaş"))
            self.request("/__local_phone/sms/send", dict(conv_id=cid, contact="Mert", text="Naber?"))
            non_tinder_prompt = llm.call_args.args[1]
            self.assertNotIn("Siyah deri ceketle sahilde gün batımı fotoğrafı", non_tinder_prompt)

            # Written phone call with Tinder match MUST see the Tinder profile
            self.request("/__local_phone/call/start", dict(conv_id=cid, contact="Aylin Erden"))
            call_prompt = llm.call_args.args[1]
            for bit in expected_bits:
                self.assertIn(bit, call_prompt)

        # Clearing profile removes it cleanly
        cleared = self.request("/__local_phone/dating/profile", dict(conv_id=cid, profile={}))
        self.assertEqual(cleared["profile"], {})
        self.assertEqual(dating.user_profile_context(ph, "Deniz"), "")

    def test_dating_choices_and_private_story(self):
        cid = fixtures.CID
        db = self.app.LOCAL_STORE
        path = "/__local_phone/dating/choose"

        def choose(key, action="like", code=200):
            return self.request(path, dict(conv_id=cid, id=key, action=action), code=code)

        def state():
            return self.request(f"/__local_phone/state?conv_id={cid}")["dating"]

        cards = dating.LEGACY
        self.assertEqual({int(p["id"]) for p in cards}, set(range(300)))
        self.assertEqual(len({p["name"] for p in cards}), 300)
        self.assertEqual(len({p["bio"] for p in cards}), 300)
        self.assertGreater(len({p["country"] for p in cards}), 60)
        for gender in ("F", "M", "TW"):
            group = [p for p in cards if p["gender"] == gender]
            self.assertEqual(len(group), 100)
            self.assertEqual({p["age"] for p in group}, set(range(18, 51)))
        for p in cards:
            self.assertTrue(p["city"] and p["country"] and p["job"] and len(set(p["interests"])) >= 3)
        self.assertEqual(len({p["photo"] for p in cards}), 300)
        aylin = next(c for c in cards if c["id"] == "0")
        hidden = dating.state({}, "Deniz", [{"name": "Aylin"}])
        self.assertNotIn(aylin, hidden["cards"])
        with self.assertRaises(ValueError):
            dating.choose({}, cid, {}, "Deniz", [{"name": "Aylin"}], "0", "like", "")
        choose("300", code=400)
        self.assertEqual(choose("2", "pass")["outcome"], "pass")
        self.assertEqual(state()["passed"], 1)
        choose("", "revisit")
        self.assertEqual(len(state()["cards"]), dating.PAGE_SIZE)
        self.assertEqual(choose("4")["outcome"], "like")
        self.assertEqual(state()["likes"][0]["id"], "4")
        self.assertEqual(choose("0")["outcome"], "match")
        choose("0", code=400)
        self.assertEqual(state()["matches"], [aylin])
        ph = db["conversation_phone"][cid]
        self.assertEqual([c["dating_id"] for c in ph["contacts"] if "dating_id" in c], ["0"])
        name = aylin["name"]
        self.assertEqual(len(db["conversation_psych"][cid]["characters"][name]["axes"]), 13)
        memory = db["conversation_memories"][cid][-1]
        self.assertEqual(memory["known_by"], ["Deniz", name])
        self.assertTrue(memory["phone_private"])
        with patch.object(self.app.LMS_BRIDGE, "_complete_utility_llm",
                          return_value=(True, "Yarın saat üçte buluşalım mı?")) as llm:
            self.request("/__local_phone/sms/send", dict(conv_id=cid, contact=name, text="Kahve içelim mi?"))
            self.assertIn("Seramik", llm.call_args.args[1])
            self.assertEqual(choose("1")["outcome"], "match")
            self.request("/__local_phone/sms/send", dict(conv_id=cid, contact="İpek Soylu", text="Selam!"))
            self.assertNotIn("saat üçte", llm.call_args.args[1])
            self.assertNotIn("Aylin", llm.call_args.args[1])
            self.request("/__local_phone/call/start", dict(conv_id=cid, contact=name))
            self.assertIn("Seramik", llm.call_args.args[1])
            self.assertIn("saat üçte", llm.call_args.args[1])
            self.assertNotIn("İpek Soylu", llm.call_args.args[1])
            self.request("/__local_phone/call/end", dict(conv_id=cid))
        with patch.object(self.app.LMS_BRIDGE, "generate_chat_reply", return_value={
                "ok": True, "content": "Saatime baktım."}) as generate, patch.object(
                self.app.LMS_BRIDGE, "schedule_auto_memory_and_summary"):
            self.request("/__local_api/v2/chat", dict(character_id=fixtures.CHAR, conversation_id=cid,
                                                     message="Aylin'in mesajını tekrar okuyorum."))
            story = generate.call_args.kwargs["phone_context"]
            self.assertIn("Seramik", story)
            self.assertIn("saat üçte", story)
            self.assertIn("narrator only", story)

    def test_market_hours_and_once_per_turn(self):
        ph = phone_os.get_or_init_phone({}, "c")
        # Regression: Chrome story search & page reader MUST pass plain str (never tuple!) to utility LLM
        seen_prompts = []
        class _CapLLM:
            def _complete_utility_llm(self, sp, up, **kw):
                seen_prompts.append((sp, up))
                return True, '{"featured_title":"Test","featured_summary":"Özet","results":[{"site":"t.tr","url":"https://t.tr","title":"Başlık","snippet":"Kısa"}]}'
        s_res = phone_os.chrome_story_search(ph, "kahve", {"name": "Aile"}, {"location": "Kadıköy", "weather": "Açık"}, "10:00", [], _CapLLM())
        self.assertTrue(s_res["ok"])
        p_res = phone_os.chrome_story_open_page("kahve", "Başlık", "https://t.tr", "Kısa", {"name": "Aile"}, {"location": "Kadıköy", "weather": "Açık"}, "10:00", _CapLLM())
        self.assertTrue(p_res["ok"])
        self.assertEqual(len(seen_prompts), 2)
        for sp, up in seen_prompts:
            self.assertIsInstance(sp, str)
            self.assertIsInstance(up, str)
            self.assertNotIn("caller's age", up)
        rb = {"meters": [{"id": "yatirim", "label": "Borsa", "type": "number", "unit": "₺"}]}
        snap = {"meters": {"yatirim": {"value": 10000}}}
        for day, hour in (("2026-12-12", "12:00"), ("2026-12-14", "08:59"), ("2026-12-14", "17:00")):
            phone_os.settle_market(ph, rb, snap, dict(date=day, time=hour), "closed")
        self.assertEqual(snap["meters"]["yatirim"]["value"], 10000)
        with patch.object(phone_os.random, "uniform", return_value=0.5):
            for turn in ("open", "open"):
                phone_os.settle_market(ph, rb, snap, dict(date="2026-12-14", time="09:00"), turn)
        self.assertEqual(snap["meters"]["yatirim"]["value"], 10020)
        self.assertEqual(len(ph["bank"]["transactions"]), 1)

    def test_custom_accounts_world_assets_and_chat_commit(self):
        cid = fixtures.CID
        def post(path, code=200, **data):
            return self.request("/__local_phone/" + path, dict(conv_id=cid, **data), code=code)

        def state():
            return self.request(f"/__local_phone/state?conv_id={cid}")

        post("bank/open", kind="stock", label="Hisse")
        post("bank/open", 400, kind="stock", label="Hisse")
        post("bank/open", 400, kind="invalid", label="Yanlış")
        source, target = state()["bank"]["accounts"]
        post("bank/internal-transfer", from_meter_id=source["meter_id"], to_meter_id=target["meter_id"], amount=1000)
        self.assertEqual(state()["bank"]["balance"], 4000)
        post("shop/product", 400, name="Geçersiz", price="nan")
        post("shop/product", name="Mor atkı", price=95, category="Kışlık", is_outfit=True)
        self.assertEqual(state()["shop"]["catalog"][0]["name"], "Mor atkı")
        post("shop/checkout", 400, listing_id="flat")
        post("bank/deposit", amount=3000000)
        result = post("shop/checkout", listing_id="flat")
        self.assertEqual(result["bank"]["balance"], 1154000)
        post("shop/checkout", 409, listing_id="flat")
        self.request(f"/__local_lms/v2/world/{cid}", {"date":"2026-02-30", "time":"10:00"}, code=400)
        world = self.request(f"/__local_lms/v2/world/{cid}", {
            "date":"2026-12-14", "time":"10:00", "weather":"Sisli", "location":"Üsküdar"})["world"]
        self.assertEqual(world["weekday"], "Pazartesi")
        self.assertTrue(state()["bank"]["market_open"])
        with patch.object(self.app.LMS_BRIDGE, "generate_chat_reply", return_value={
                "ok": True, "content": "Günaydın.", "world_state": world,
                "new_memories": [{"text":"Ece, 32 yaşında bir pilot.", "npc_name":"Ece", "owners":["Ece"]}]
        }) as generate, patch.object(self.app.LMS_BRIDGE, "schedule_auto_memory_and_summary"), patch.object(
                phone_os.random, "uniform", return_value=-1):
            self.request("/__local_api/v2/chat", dict(character_id=fixtures.CHAR, conversation_id=cid, message="Selam"))
            self.assertIn("Bahçeli stüdyo", generate.call_args.kwargs["phone_context"])
            self.assertEqual(generate.call_args.kwargs["world_state"]["weather"], "Sisli")
            self.assertEqual(state()["bank"]["accounts"][1]["balance"], 991)
            self.assertEqual(self.app.LOCAL_STORE["conversation_memories"][cid][-1]["npc_name"], "Ece")
            self.request("/__local_api/v2/chat", dict(character_id=fixtures.CHAR, conversation_id=cid, regenerate=True))
            self.assertEqual(state()["bank"]["accounts"][1]["balance"], 991)

    def test_http_phone_endpoints(self):
        st = self.request(f"/__local_phone/state?conv_id={fixtures.CID}")
        self.assertTrue(st["ok"])
        self.assertIn("bank", st)
        self.assertIn("shop", st)
        self.assertIn("chrome", st)

        add_c = self.request("/__local_phone/contacts/add", {"conv_id": fixtures.CID, "name": "Kerem", "role": "Kardeş"})
        self.assertTrue(add_c["ok"])

        with patch.object(self.app.LMS_BRIDGE, "_complete_utility_llm", return_value=(True, "Hemen geliyorum!")):
            sms = self.request("/__local_phone/sms/send", {"conv_id": fixtures.CID, "contact": "Kerem", "text": "Neredesin?"})
            self.assertTrue(sms["ok"])
            self.assertEqual(sms["reply"]["text"], "Hemen geliyorum!")

        dep = self.request("/__local_phone/bank/deposit", {"conv_id": fixtures.CID, "title": "Prim", "amount": 2000})
        self.assertTrue(dep["ok"])
        bal_before = dep["bank"]["balance"]

        trf = self.request("/__local_phone/bank/transfer", {"conv_id": fixtures.CID, "to": "Kerem", "amount": 500, "note": "Yemek"})
        self.assertTrue(trf["ok"])
        self.assertEqual(trf["bank"]["balance"], round(bal_before - 500, 2))

        buy = self.request("/__local_phone/shop/checkout", {"conv_id": fixtures.CID, "item": {"id": "k1", "name": "Deri Ceket", "category": "Kıyafet", "price": 1000, "emoji": "🧥", "is_outfit": True}})
        self.assertTrue(buy["ok"])
        self.assertEqual(len(buy["inventory"]), 1)

        with patch.object(self.app.LMS_BRIDGE, "_complete_utility_llm", return_value=(True, '{"featured_title":"Test","featured_summary":"Özet","results":[{"site":"a.tr","url":"https://a.tr","title":"Başlık","snippet":"Metin"}]}')):
            cs = self.request("/__local_phone/chrome/story", {"conv_id": fixtures.CID, "query": "Test"})
            self.assertTrue(cs["ok"])
            self.assertEqual(cs["entry"]["results"][0]["title"], "Başlık")

        ssrf = self.request("/__local_phone/chrome/read", {"url": "http://127.0.0.1:8090/__local_health"})
        self.assertFalse(ssrf["ok"])

    def attach_two_swipes(self):
        # Attach a multi-account Rulebook to the test conversation in live LOCAL_STORE
        rb_id = "rb-sync-test"
        rb_def = {
            "id": rb_id,
            "rulebook_id": rb_id,
            "name": "Sync Test RB",
            "meters": [
                {"id": "clock1", "label": "Tarih", "type": "clock", "start": "2026-06-05T22:54"},
                {"id": "banka", "label": "Banka Hesabı", "type": "number", "unit": "$", "default": 50000, "spendable": True},
                {"id": "yatirim", "label": "Yatırım Hesabı", "type": "number", "unit": "$", "default": 10000},
                {"id": "lokasyon", "label": "Lokasyon", "type": "select", "items": [{"id": "l1", "label": "Valeria/Restoran"}, {"id": "l2", "label": "Ev"}], "default": "l1"},
            ],
        }
        snap_swipe1 = {
            "rulebook_id": rb_id,
            "version": 1,
            "clock": {"at": "2026-06-05T22:54", "day": 1, "minute_of_day": 1374},
            "meters": {"clock1": {"value": 0}, "banka": {"value": 50000.0}, "yatirim": {"value": 10000.0}, "lokasyon": {"value": 1, "selected": "l1"}},
        }
        snap_swipe2 = copy.deepcopy(snap_swipe1)
        snap_swipe2["meters"]["banka"]["value"] = 47570.0
        self.app.LOCAL_STORE.setdefault("rulebooks", []).append(rb_def)
        self.app.LOCAL_STORE.setdefault("rulebook_attachments", {})[f"conversation:{fixtures.CID}"] = rb_id
        self.app.LOCAL_STORE.setdefault("conversation_rulebooks", {})[fixtures.CID] = {"rulebook_id": rb_id, "enabled": True, "snapshot": copy.deepcopy(snap_swipe2)}
        conv = self.app.get_conversation_by_id(fixtures.CID)
        conv["messages"] = [
            {"id": "bot-s1", "role": "bot", "content": "Swipe 1", "is_alternative": True, "rulebook": snap_swipe1},
            {"id": "bot-s2", "role": "bot", "content": "Swipe 2", "is_last_id": True, "rulebook": copy.deepcopy(snap_swipe2)},
        ]

        return conv

    def test_chat_location_matches_phone_and_world(self):
        from verify_anti_loop_and_events import FakeColabCapture
        cid = fixtures.CID
        self.attach_two_swipes()
        self.app.LOCAL_STORE["rulebooks"][-1]["meters"][-1]["items"].append({"id":"l3","label":"Dışarı"})
        bridge = self.app.LMS_BRIDGE
        reply = ('*Valeria evin anahtarını masanın üzerine bıraktı.* "Burada bekleyelim."'
                 '<rulebook_update>{"meters":{"lokasyon":{"selected":"l2"}}}</rulebook_update>')
        # Distinct story beats keep this location test independent of duplicate rejection.
        beats = ["Anahtarı bıraktı", "Montunu çıkardı", "Masayı topladı", "Çay koydu",
                 "Bardağı uzattı", "Işığı yaktı", "Sandalyeyi çekti"]
        fake = FakeColabCapture([f"*Valeria {beat.lower()}.*" + reply[reply.index("<rulebook_update>"):] for beat in beats])
        def send(label, **kwargs):
            self.request("/__local_api/v2/chat", dict(conversation_id=cid, character_id=fixtures.CHAR, **kwargs))
            self.assertEqual(self.phone_state()["story_location"], label)
            self.assertEqual(self.request(f"/__local_lms/v2/state?conv_id={cid}")["world"]["location"], label)
            self.assertIn("CURRENT PLAYER LOCATION = "+label,
                          str(fake.calls[-1]["messages"]))
        with patch.object(bridge, "colab", fake), patch.object(bridge, "get_active_provider", return_value="colab"), \
                patch.object(bridge, "schedule_auto_memory_and_summary"):
            send("Dışarı", message="*Dışarı çıkıldı*")
            send("Dışarı", message="Valeria eve mi gitti?")
            send("Valeria/Restoran", message="*Valeria'nın restorana gidildi.*")
            send("Valeria/Restoran", regenerate=True)
            send("Valeria/Restoran", continue_chat=True)
            self.request(f"/__local_lms/v2/world/{cid}", {"location":"l2"})
            send("Ev", message="Dışarı çıkalım mı?")

    def test_continue_with_player_text_keeps_action(self):
        cid = fixtures.CID
        with patch.object(self.app.LMS_BRIDGE, "generate_chat_reply",
                          return_value={"ok":True,"content":"Tamam."}) as gen, \
             patch.object(self.app.LMS_BRIDGE, "schedule_auto_memory_and_summary"):
            self.request("/__local_api/v2/chat", dict(conversation_id=cid, character_id=fixtures.CHAR,
                                                      message="Pencereyi aç.", continue_chat=True))
            self.assertEqual(gen.call_args.kwargs["mode"], "normal")
            msgs = self.app.get_conversation_by_id(cid)["messages"]
            self.assertEqual(msgs[-2]["content"], "Pencereyi aç.")
            self.assertEqual(msgs[-1]["prev_id"], msgs[-2]["id"])
            player, npc = msgs[-2]["id"], msgs[-1]["id"]
            self.request("/__local_api/v2/chat", dict(conversation_id=cid, character_id=fixtures.CHAR,
                                                      prev_id=npc, continue_chat=True))
            self.assertEqual(gen.call_args.kwargs["mode"], "continue")
            self.request("/__local_api/v2/chat", dict(conversation_id=cid, character_id=fixtures.CHAR,
                                                      prev_id=player, continue_chat=True))
            self.assertEqual(gen.call_args.kwargs["mode"], "regenerate")

    def test_free_location_follows_selected_swipe(self):
        cid = fixtures.CID
        conv = self.app.get_conversation_by_id(cid)
        conv["messages"] = [
            dict(id="right", prev_id="u", role="bot", content="Merhaba.", is_alternative=True,
                 world_snapshot={"location":"Salon"}),
            dict(id="left", prev_id="u", role="bot", content="Selam.", is_last_id=True,
                 world_snapshot={"location":"Park"})]
        self.request(f"/__local_lms/v2/world/{cid}", {"location":"Teras","active_msg_id":"right"})
        self.assertEqual(self.phone_state()["story_location"], "Park")
        self.assertEqual(self.request(f"/__local_phone/state?conv_id={cid}&active_msg_id=right")["story_location"], "Teras")
        with patch.object(self.app.LMS_BRIDGE, "schedule_auto_memory_and_summary"), patch.object(
                self.app.LMS_BRIDGE, "generate_chat_reply",return_value={"ok":True,"content":"Peki."}) as gen:
            self.request("/__local_api/v2/chat",dict(conversation_id=cid,alt_message_id="left",message="Selam!"))
            self.assertEqual(gen.call_args.kwargs["world_state"]["location"], "Park")

    def test_meirair_card_limit_and_undo_with_rulebook(self):
        self.attach_two_swipes()
        post = self.phone_post
        flight = dict(origin="IST", destination="JFK", departure="2026-06-06T06:00", active_msg_id="bot-s2")
        quote = post("air/quote", **flight)["ticket"]
        post("bank/issue", day=10, limit=quote["price"], active_msg_id="bot-s2")
        book = dict(quote, payment="credit", active_msg_id="bot-s2")
        post("air/book", **book)
        later = dict(flight, departure="2026-06-09T06:00")
        second = post("air/quote", **later)["ticket"]
        post("air/book", 400, payment="credit", active_msg_id="bot-s2", **second)
        url = f"/__local_phone/state?conv_id={fixtures.CID}&active_msg_id=bot-s2"
        state = self.request(url)
        self.assertEqual(state["bank"]["balance"], 47570)
        self.assertEqual(state["bank"]["credit"]["debt"], quote["price"])
        self.assertEqual(len(state["flights"]), 1)
        self.request(f"/__local_lms/v2/rulebook/undo/{fixtures.CID}", {"active_msg_id":"bot-s2"})
        state = self.request(url)
        self.assertFalse(state["flights"])
        self.assertEqual(state["bank"]["balance"], 47570)
        self.assertEqual(state["bank"]["credit"]["debt"], 0)

    def test_credit_due_and_undo_on_active_swipe(self):
        conv = self.attach_two_swipes()
        cid = fixtures.CID
        self.phone_post("bank/issue", day=10, limit=1000, active_msg_id="bot-s2")
        self.phone_post("shop/checkout", payment="credit", active_msg_id="bot-s2",
                        item=dict(id="dummy", name="Ürün", price=320))
        edit = f"/__local_api/v2/conversations/{cid}/rulebook/meters/clock1"
        self.request(edit, {"message_id": "bot-s2", "value": {"at": "2026-06-10T12:00"}})
        self.assertEqual(conv["messages"][0]["rulebook"]["meters"]["banka"]["value"], 50000)
        self.assertEqual(conv["messages"][1]["rulebook"]["meters"]["banka"]["value"], 47250)
        self.assertEqual(self.phone_state()["bank"]["credit"]["debt"], 0)
        self.request(f"/__local_lms/v2/rulebook/undo/{cid}", {"active_msg_id":"bot-s2"})
        self.assertEqual(conv["messages"][1]["rulebook"]["meters"]["banka"]["value"], 47570)
        self.assertEqual(self.phone_state()["bank"]["credit"]["debt"], 320)

    def test_http_bidirectional_rulebook_sync_undo_and_swipe(self):
        conv = self.attach_two_swipes()
        # 1. Passing active_msg_id=bot-s1 reads Swipe 1 (50,000), bot-s2 reads Swipe 2 (47,570)!
        st_s1 = self.request(f"/__local_phone/state?conv_id={fixtures.CID}&active_msg_id=bot-s1")
        self.assertEqual(st_s1["bank"]["balance"], 50000.0)
        self.assertEqual(st_s1["story_location"], "Valeria/Restoran")
        self.assertEqual(st_s1["story_weekday"], "Cuma")

        st_s2 = self.request(f"/__local_phone/state?conv_id={fixtures.CID}&active_msg_id=bot-s2")
        self.assertEqual(st_s2["bank"]["balance"], 47570.0)

        air = dict(conv_id=fixtures.CID, active_msg_id="bot-s2")
        quote = self.request("/__local_phone/air/quote", dict(
            air, origin="IST", destination="JFK", departure="2026-06-06T06:00"))["ticket"]
        booked = self.request("/__local_phone/air/book", dict(air, **quote))
        self.assertEqual(booked["target_message_id"], "bot-s2")
        self.assertEqual(booked["rulebook_snapshot"]["meters"]["banka"]["value"], 47570 - quote["price"])
        self.request(f"/__local_lms/v2/rulebook/undo/{fixtures.CID}", {"active_msg_id":"bot-s2"})
        self.assertFalse(self.request(f"/__local_phone/state?conv_id={fixtures.CID}")["flights"])

        # Creator payout and Undo must hit this swipe only and return the full wallet.
        base = dict(conv_id=fixtures.CID, currency="$", active_msg_id="bot-s2")
        endpoint = "/__local_phone/onlyfans/action"
        self.request(endpoint, dict(base, action="publish", text="İlk paylaşım", rev=0))
        paid = self.request(endpoint, dict(base, action="payout", rev=1))
        credit = paid["transaction"]["amount"]
        self.assertEqual(paid["target_message_id"], "bot-s2")
        self.assertEqual(paid["rulebook_snapshot"]["meters"]["banka"]["value"], 47570 + credit)
        self.assertEqual(conv["messages"][0]["rulebook"]["meters"]["banka"]["value"], 50000)
        self.request(f"/__local_lms/v2/rulebook/undo/{fixtures.CID}", {"active_msg_id":"bot-s2"})
        restored = self.request(f"/__local_phone/state?conv_id={fixtures.CID}&active_msg_id=bot-s2")
        self.assertEqual(restored["bank"]["balance"], 47570)
        self.assertEqual(restored["onlyfans"]["available"], round(credit * 100))
        self.assertFalse(any(e["kind"] == "payout" for e in restored["onlyfans"]["events"]))

        # 2. Internal transfer returns live rulebook_snapshot + target_message_id for Redux HUD push!
        vir = self.request("/__local_phone/bank/internal-transfer", {
            "conv_id": fixtures.CID, "from_meter_id": "banka", "to_meter_id": "yatirim", "amount": 2570, "active_msg_id": "bot-s2",
        })
        self.assertTrue(vir["ok"])
        self.assertEqual(vir["bank"]["balance"], 45000.0)
        self.assertEqual(vir["rulebook_snapshot"]["meters"]["banka"]["value"], 45000.0)
        self.assertEqual(vir["rulebook_snapshot"]["meters"]["yatirim"]["value"], 12570.0)
        self.assertEqual(vir["target_message_id"], "bot-s2")

        # 3. Undo restores BOTH meters back to 47,570 & 10,000 and returns rulebook_snapshot for HUD push!
        und = self.request(f"/__local_lms/v2/rulebook/undo/{fixtures.CID}", {"active_msg_id": "bot-s2"})
        self.assertTrue(und["ok"])
        self.assertEqual(und["rulebook_snapshot"]["meters"]["banka"]["value"], 47570.0)
        self.assertEqual(und["rulebook_snapshot"]["meters"]["yatirim"]["value"], 10000.0)

        # 4. Manual HUD meter edit immediately syncs phone bank AND location!
        self.request(f"/__local_api/v2/conversations/{fixtures.CID}/rulebook/meters/banka", {"value": 61234.5, "message_id": "bot-s2"})
        self.request(f"/__local_api/v2/conversations/{fixtures.CID}/rulebook/meters/lokasyon", {"value": "l2", "message_id": "bot-s2"})
        st_after_hud = self.request(f"/__local_phone/state?conv_id={fixtures.CID}&active_msg_id=bot-s2")
        self.assertEqual(st_after_hud["bank"]["balance"], 61234.5)
        self.assertEqual(st_after_hud["story_location"], "Ev")

        # Editing s1 must not inherit s2's bank, location or clock.
        edit = f"/__local_api/v2/conversations/{fixtures.CID}/rulebook/meters/"
        changed = self.request(edit + "clock1", {"value": 120, "message_id": "bot-s1"})
        self.assertEqual(changed["rulebook"]["meters"]["banka"]["value"], 50000)
        self.assertEqual(changed["rulebook"]["meters"]["lokasyon"]["selected"], "l1")
        world_url = f"/__local_lms/v2/world/{fixtures.CID}"
        saved = self.request(world_url, {"active_msg_id": "bot-s1", "location": "Ev", "weather": "Karlı"})
        self.assertEqual(saved["target_message_id"], "bot-s1")
        self.assertEqual(saved["rulebook_snapshot"]["meters"]["lokasyon"]["selected"], "l2")
        self.assertEqual(saved["world"]["at"], "2026-06-06T00:54")
        self.assertEqual(saved["world"]["weekday"], "Cumartesi")
        self.request(world_url, {"active_msg_id": "bot-s1", "location": "Geçersiz"}, code=400)
        mobile = self.request(f"/__local_phone/state?conv_id={fixtures.CID}&active_msg_id=bot-s1")
        self.assertEqual((mobile["story_location"], mobile["story_time"]), ("Ev", "00:54"))
        v2 = self.request(f"/__local_lms/v2/state?conv_id={fixtures.CID}&active_msg_id=bot-s2")
        self.assertEqual(v2["world"]["time"], "22:54")
        self.assertEqual(conv["messages"][1]["rulebook"]["meters"]["banka"]["value"], 61234.5)
        manual = self.request(f"/__local_lms/v2/world/{fixtures.CID}", {
            "active_msg_id": "bot-s2", "date": "2026-12-14", "time": "09:17", "weather": "Sisli"})
        self.assertEqual(manual["rulebook_snapshot"]["clock"]["minute_of_day"], 557)
        self.assertEqual(conv["messages"][-1]["rulebook"]["clock"]["at"], "2026-12-14T09:17")
        self.assertEqual(manual["world"]["weekday"], "Pazartesi")

        # An invalid conversation or a deleted swipe cannot redirect a deposit.
        deposit = "/__local_phone/bank/deposit"
        self.request(deposit, {"conv_id": "missing", "amount": 100}, code=400)
        self.request(deposit, {"conv_id": fixtures.CID, "active_msg_id": "gone", "amount": 100}, code=409)
        self.request(deposit, {"conv_id": fixtures.CID, "active_msg_id": "bot-s1", "amount": 100})
        undo = f"/__local_lms/v2/rulebook/undo/{fixtures.CID}"
        self.request(undo, {"active_msg_id": "bot-s2"}, code=409)
        restored = self.request(undo, {"active_msg_id": "bot-s1"})
        self.assertEqual(restored["bank"]["balance"], 50000)
        self.assertEqual(restored["rulebook_snapshot"]["meters"]["lokasyon"]["selected"], "l2")

        # Chat must use the chosen swipe even after another swipe was edited.
        self.request(edit + "banka", {"value": 777, "message_id": "bot-s2"})
        for msg in conv["messages"]:
            msg["prev_id"] = "same-parent"
        with patch.object(self.app.LMS_BRIDGE, "schedule_auto_memory_and_summary"), patch.object(
            self.app.LMS_BRIDGE, "generate_chat_reply",
            return_value={"ok": True, "content": "Tamam.", "rulebook_snapshot": restored["rulebook_snapshot"]},
        ) as generate:
            request = {"conversation_id": fixtures.CID, "alt_message_id": "bot-s1", "message": "Saat kaç?"}
            success = generate.return_value
            generate.return_value = {"ok": False, "error": "offline"}
            self.request("/__local_api/v2/chat", request, code=500)
            self.assertEqual([m["id"] for m in conv["messages"]], ["bot-s1", "bot-s2"])
            generate.return_value = success
            self.request("/__local_api/v2/chat", request)
            args = generate.call_args.kwargs
            self.assertEqual(args["rulebook_snapshot"]["meters"]["banka"]["value"], 50000)
            self.assertEqual(args["world_state"]["time"], "00:54")
            self.assertEqual(args["world_state"]["location"], "Ev")
            def edit_during_reply(**kwargs):
                self.request(edit + "banka", {"value": 985, "message_id": conv["messages"][-1]["id"]})
                return {"ok": True, "content": "Eski yanıt.", "rulebook_snapshot": kwargs["rulebook_snapshot"]}

            generate.side_effect = edit_during_reply
            self.request("/__local_api/v2/chat", {"conversation_id": fixtures.CID, "continue_chat": True}, code=409)
            self.assertEqual(conv["messages"][-1]["rulebook"]["meters"]["banka"]["value"], 985)


    def test_http_written_phone_call_flow(self):
        # 1. Dial 155 emergency police line (text-based conversation, no audio)
        with patch.object(self.app.LMS_BRIDGE, "_complete_utility_llm", side_effect=[
            (True, '*Hat bağlandı.* "112 Polis İmdat, buyurun konumunuz ve acil durumunuz nedir?"'),
            (True, '*Telsizden anons geçti.* "Ekipler derhal adresinize yönlendirildi, güvenli bir noktada bekleyin."'),
        ]):
            started = self.request("/__local_phone/call/start", {"conv_id": fixtures.CID, "number": "155"})
            self.assertTrue(started["ok"])
            self.assertEqual(started["call"]["number"], "155")
            self.assertTrue(started["call"]["is_emergency"])
            self.assertEqual(len(started["call"]["transcript"]), 1)

            spoke = self.request("/__local_phone/call/speak", {"conv_id": fixtures.CID, "text": "Evde saldırı var, hemen polis gönderin!"})
            self.assertTrue(spoke["ok"])
            self.assertIn("Ekipler", spoke["reply"]["text"])
            self.assertEqual(len(spoke["call"]["transcript"]), 3)

        # Active call appears in /__local_phone/state AND in live story context formatter!
        st_live = self.request(f"/__local_phone/state?conv_id={fixtures.CID}")
        self.assertIsNotNone(st_live["calls"]["active"])
        self.assertGreaterEqual(len(st_live.get("service_lines") or []), 4)
        ph_obj = self.app.LOCAL_STORE["conversation_phone"][fixtures.CID]
        ctx_live = phone_os.format_recent_calls_context(ph_obj)
        self.assertIn("LIVE ONGOING CALL", ctx_live)
        self.assertIn("Polis İmdat", ctx_live)

        # 2. Hang up -> moves to call history, writes story memory, and stays in recent call context!
        ended = self.request("/__local_phone/call/end", {"conv_id": fixtures.CID})
        self.assertTrue(ended["ok"])
        self.assertEqual(len(ended["history"]), 1)
        st_after = self.request(f"/__local_phone/state?conv_id={fixtures.CID}")
        self.assertIsNone(st_after["calls"]["active"])
        self.assertEqual(len(st_after["calls"]["history"]), 1)
        ctx_ended = phone_os.format_recent_calls_context(ph_obj)
        self.assertIn("RECENT CALL ENDED", ctx_ended)
        mems = self.app.LOCAL_STORE.get("conversation_memories", {}).get(fixtures.CID) or []
        self.assertTrue(any("Polis İmdat" in str(m.get("content") or "") for m in mems))

    def test_shop_cart_and_checkout_reject_invalid_prices(self):
        before_cart = len(self.request(f"/__local_phone/state?conv_id={fixtures.CID}")["shop"]["cart"])
        for bad_price in ("abc", "inf", "-inf", "nan", 1e15, -10, True, False):
            self.request(
                "/__local_phone/shop/cart",
                {"conv_id": fixtures.CID, "action": "add", "item": {"name": "Bozuk", "price": bad_price}},
                code=400,
            )
            self.request(
                "/__local_phone/shop/checkout",
                {"conv_id": fixtures.CID, "item": {"name": "Bozuk", "price": bad_price}},
                code=400,
            )
        after_cart = len(self.request(f"/__local_phone/state?conv_id={fixtures.CID}")["shop"]["cart"])
        self.assertEqual(after_cart, before_cart)
        added = self.request(
            "/__local_phone/shop/cart",
            {"conv_id": fixtures.CID, "action": "add", "item": {"name": "Ceket", "price": 125.5, "is_outfit": True}},
        )
        self.assertTrue(added["ok"])
        self.assertEqual(added["cart"][-1]["price"], 125.5)
        self.request("/__local_phone/shop/cart", {"conv_id": fixtures.CID, "action": "clear"})
        bought = self.request(
            "/__local_phone/shop/checkout",
            {"conv_id": fixtures.CID, "item": {"name": "Siyah Ceket", "price": 100, "is_outfit": True}},
        )
        inv_id = bought["inventory"][-1]["inv_id"]
        equipped = self.request("/__local_phone/shop/equip", {"conv_id": fixtures.CID, "inv_id": inv_id})
        self.assertTrue(equipped["ok"])
        self.assertTrue(equipped["item"]["equipped"])
        read_res = self.request("/__local_phone/sms/read", {"conv_id": fixtures.CID, "contact": "Yok"})
        self.assertTrue(read_res["ok"])

    def test_agenda_branch_clone_and_snapshots(self):
        # 1. Agenda CRUD + unified due count + compact context
        bad_dt = self.request("/__local_phone/agenda/add", {"conv_id": fixtures.CID, "title": "Test", "date": "bad-date"}, code=400)
        self.assertFalse(bad_dt["ok"])
        added = self.request(
            "/__local_phone/agenda/add",
            {"conv_id": fixtures.CID, "title": "Valeria ile akşam yemeği", "date": "2026-12-29", "time": "20:00", "people": "Valeria"},
        )
        self.assertTrue(added["ok"])
        ag_id = added["item"]["id"]
        ph_obj = self.app.LOCAL_STORE["conversation_phone"][fixtures.CID]
        ctx = phone_os.format_agenda_context(ph_obj, "2026-12-29", "19:00")
        self.assertTrue(ctx and len(ctx) <= 200 and "Valeria ile akşam yemeği" in ctx)
        toggled = self.request("/__local_phone/agenda/toggle", {"conv_id": fixtures.CID, "id": ag_id})
        self.assertTrue(toggled["item"]["done"])
        self.assertEqual(phone_os.format_agenda_context(ph_obj, "2026-12-29", "19:00"), "")
        self.request("/__local_phone/agenda/delete", {"conv_id": fixtures.CID, "id": ag_id})
        self.assertEqual(phone_os.agenda_overview(ph_obj, "2026-12-29", "19:00")["items"], [])

        # 2. Branch clone copies conversation_phone & metadata cleanly (isolated deepcopy)
        ph_obj["agenda"] = [{"id": "ag-keep", "title": "Randevu", "date": "2026-12-30", "time": "18:00", "done": False}]
        self.app.LOCAL_STORE.setdefault("conversation_rb_history", {})[fixtures.CID] = [{"id": "tx-1", "ts": 1000, "reason": "turn", "changes": []}]
        cloned = self.request(f"/__local_api/v2/conversations/{fixtures.CID}/clone", {"label": "Dal 2"})
        new_cid = cloned["conversation_id"]
        self.assertEqual(self.app.LOCAL_STORE["conversations"][new_cid]["branch_from_conv_id"], fixtures.CID)
        self.assertEqual(self.app.LOCAL_STORE["conversation_phone"][new_cid]["agenda"][0]["id"], "ag-keep")
        self.app.LOCAL_STORE["conversation_phone"][new_cid]["agenda"].clear()
        self.assertEqual(len(self.app.LOCAL_STORE["conversation_phone"][fixtures.CID]["agenda"]), 1)
        self.assertEqual(len(self.app.LOCAL_STORE["conversation_rb_history"][new_cid]), 1)

        # 3. Local snapshots API security & rotation (in isolated temp DATA_FILE)
        import tempfile
        orig_df = self.app.DATA_FILE
        orig_ts = self.app._LAST_AUTO_BACKUP_TS
        with tempfile.TemporaryDirectory() as td:
            self.app.DATA_FILE = str(Path(td) / "local_data.json")
            self.app._LAST_AUTO_BACKUP_TS = 0.0
            try:
                Path(self.app.DATA_FILE).write_text(json.dumps({"conversations": {}, "groq_settings": {"api_key": "dummy-secret"}}), encoding="utf-8")
                for _ in range(10):
                    self.app.write_store_snapshot({"conversations": {"c1": {"conversation_id": "c1"}}}, force_backup=True)
                snaps = self.app._list_local_snapshots()
                self.assertEqual(len(snaps), 8)
                # Ensure 0-secret sanitization in snapshot files
                sample = (Path(td) / "backups" / snaps[0]["name"]).read_text(encoding="utf-8")
                self.assertNotIn("dummy-secret", sample)
                # Path traversal blocked with 400
                self.request("/__local_lms/backup/snapshots/restore", {"name": "../../etc/passwd"}, code=400)
                # Corrupt DATA_FILE recovers from latest valid snapshot
                Path(self.app.DATA_FILE).write_text("{broken json", encoding="utf-8")
                rec = self.app.load_local_store()
                self.assertIn("c1", rec.get("conversations", {}))
            finally:
                self.app.DATA_FILE = orig_df
                self.app._LAST_AUTO_BACKUP_TS = orig_ts

    def test_wave_b_sync_and_nightlife_apps(self):
        import meirair
        import hotsecret
        import nightlife_apps

        cid = fixtures.CID
        self.request(f"/__local_phone/state?conv_id={cid}")
        conv = self.app.get_conversation_by_id(cid)
        ph = self.app.LOCAL_STORE["conversation_phone"][cid]

        # 1. meirair.context() uses real newlines (no literal \n escape)
        ph["flights"] = [{
            "id": "FL1", "passenger": "Deniz", "route": "İstanbul → Paris",
            "origin": "IST", "destination": "CDG",
            "departure": "2026-12-30T14:00", "arrival": "2026-12-30T17:45",
        }]
        air_ctx = meirair.context(ph)
        self.assertIn("\n", air_ctx)
        self.assertNotIn("\\n", air_ctx)

        # 2. agenda_overview reads real meirair flight keys and bank.credit schema
        ph.setdefault("bank", {})["credit"] = {"debt": 1250, "due": "2026-12-31", "currency": "₺", "limit": 50000}
        ag = phone_os.agenda_overview(ph, "2026-12-30", "10:00")
        sources = {it["source"] for it in ag["items"]}
        self.assertIn("flight", sources)
        self.assertIn("card", sources)
        fl_item = next(it for it in ag["items"] if it["source"] == "flight")
        self.assertIn("İstanbul → Paris", fl_item["title"])
        card_item = next(it for it in ag["items"] if it["source"] == "card")
        self.assertIn("1250", card_item["title"])

        # 3. _contact_memory ignores rejected is_alternative swipe memories
        conv["messages"].append({"id": "alt-bad", "role": "bot", "content": "x", "is_alternative": True})
        self.app.LOCAL_STORE.setdefault("conversation_memories", {})[cid] = [
            {"id": "m-alt", "memory_type": "auto", "source_message_id": "alt-bad", "content": "Silinmiş alternatif sır", "known_by": ["Deniz", "Valeria"], "owners": ["Deniz", "Valeria"]},
        ]
        vis = phone_os._contact_memory(conv, self.app.LOCAL_STORE["conversation_memories"][cid], "Valeria", "Deniz")
        self.assertFalse(any("Silinmiş alternatif sır" in str(m.get("content") or "") for m in vis))

        # 4. HotSecret equip_item writes Rulebook text field, sets _user_modified, and records rb_history
        norm_rb = {"meters": [{"id": "kiyafet", "label": "Kıyafet", "type": "text"}]}
        snap_rb = {"meters": {"kiyafet": {"text": "Eski"}}}
        ph["hotsecret"] = {"orders": [], "inventory": [{
            "inv_id": "hsi-test", "name": "İpek Set", "spec": "S", "is_outfit": True, "equipped": False,
        }]}
        eq = hotsecret.equip_item(self.app.LOCAL_STORE, conv, ph, norm_rb, snap_rb, "", "hsi-test")
        self.assertTrue(eq["ok"])
        self.assertEqual(snap_rb["meters"]["kiyafet"]["text"], "İpek Set (S)")
        self.assertNotIn("value", snap_rb["meters"]["kiyafet"])
        self.assertTrue(snap_rb["meters"]["kiyafet"].get("_user_modified"))
        self.assertTrue(self.app.LOCAL_STORE.get("conversation_rb_history", {}).get(cid))

        # 5. Velvet (female & male), AfterDark, and Kasa (Vault) full lifecycle & sync
        ph["bank"]["balance"] = 500000.0
        ph["bank"]["currency"] = "₺"
        vlv_st = nightlife_apps.velvet_state(ph, "₺")
        genders = {p["gender"] for p in vlv_st["profiles"]}
        self.assertEqual(genders, {"female", "male"})
        v_res = self.request("/__local_phone/velvet/book", {
            "conv_id": cid, "profile_id": "vlv-f01", "package_id": "dinner",
            "date": "2026-12-30", "time": "20:30", "location": "Nişantaşı", "discreet": True,
        })
        self.assertTrue(v_res["ok"])
        bid = v_res["booking"]["id"]
        self.assertIn("Velvet", nightlife_apps.context(ph))
        self.assertTrue(any(ag.get("velvet_id") == bid for ag in ph.get("agenda", [])))
        self.assertTrue(any(c.get("velvet_id") == "vlv-f01" for c in ph.get("contacts", [])))
        bal_after_v = ph["bank"]["balance"]
        self.request("/__local_phone/velvet/status", {"conv_id": cid, "booking_id": bid, "status": "İptal Edildi"})
        self.assertGreaterEqual(ph["bank"]["balance"], bal_after_v)

        # AfterDark VIP booking & cancel
        ad_res = self.request("/__local_phone/afterdark/book", {
            "conv_id": cid, "venue_id": "ad-01", "tier_id": "vip_booth",
            "guests": 4, "date": "2026-12-31", "time": "23:00",
        })
        self.assertTrue(ad_res["ok"])
        rid = ad_res["reservation"]["id"]
        self.assertIn("Nocturne Rooftop", nightlife_apps.context(ph))
        self.request("/__local_phone/afterdark/cancel", {"conv_id": cid, "reservation_id": rid})
        self.assertEqual(ad_res["reservation"]["id"], rid)

        # Vault PIN + add + wrong PIN blocked + never auto-leaks into prompt context
        self.request("/__local_phone/vault/pin", {"conv_id": cid, "pin": "4821"})
        self.request("/__local_phone/vault/unlock", {"conv_id": cid, "pin": "0000"}, code=400)
        ul = self.request("/__local_phone/vault/unlock", {"conv_id": cid, "pin": "4821"})
        self.assertTrue(ul["ok"])
        add_v = self.request("/__local_phone/vault/add", {
            "conv_id": cid, "pin": "4821", "title": "Ultra Gizli Not", "text": "Kimse bilmeyecek 99123", "category": "Sır / Özel Not",
        })
        self.assertTrue(add_v["ok"])
        self.assertNotIn("Kimse bilmeyecek", nightlife_apps.context(ph))
        self.request("/__local_phone/vault/delete", {"conv_id": cid, "pin": "4821", "id": add_v["item"]["id"]})

        # 6. DELETE archives & removes conversation_phone; /trash/restore brings it back
        import http.client
        conn_del = http.client.HTTPConnection(*self.httpd.server_address, timeout=6)
        conn_del.request("DELETE", f"/__local_api/v2/conversations/{cid}")
        resp_del = conn_del.getresponse()
        resp_del.read()
        conn_del.close()
        self.assertEqual(resp_del.status, 200)
        self.assertNotIn(cid, self.app.LOCAL_STORE.get("conversation_phone", {}))
        self.request("/__local_lms/trash/restore", {"conversation_id": cid})
        self.assertIn(cid, self.app.LOCAL_STORE.get("conversation_phone", {}))


if __name__ == "__main__":
    unittest.main(verbosity=2)
