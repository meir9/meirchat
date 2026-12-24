"""Offline tests of portable chat, restore protection and the local HTTP handlers."""
import copy
import http.client
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import chat_transfer as tr

CHAR = "a1000000-0000-0000-0000-000000000001"
CID = "conv-" + CHAR
IMG = b"\x89PNG\r\n\x1a\nimage"
BASE = "/__local_lms/backup/"


def empty():
    return {**{k: [] for k in tr.COLLECTIONS}, "conversations": {}}


def example():
    return {
        "conversations": {
            CHAR: {"conversation_id": CID, "character_id": CHAR, "user_persona_id": "persona",
                   "label": "Kayıt", "messages": [
                       {"id": "msg-1", "role": "user", "content": "Merhaba", "conversation_id": CID,
                        "image_url": "https://cdn.nd-api.com/_local/uploads/one.png"},
                       {"id": "msg-2", "role": "bot", "content": "Selam", "prev_id": "msg-1",
                        "conversation_id": CID, "rulebook": {"rulebook_id": "rb", "meters": {"x": 3}}}]},
            "conv-private": {"conversation_id": "conv-private", "character_id": "other",
                             "messages": [{"id": "msg-3", "role": "user", "content": "UNRELATED"}]}
        },
        "custom_characters": [{"id": CHAR, "name": "Ada", "sub_character_ids": ["sub"]},
                              {"id": "sub", "name": "Can"}, {"id": "other", "name": "UNRELATED"}],
        "personas": [{"id": "persona", "name": "Deniz", "is_default": True}],
        "lorebooks": [{"id": "lb", "entries": []}, {"id": "UNRELATED"}],
        "rulebooks": [{"id": "rb", "meters": []}, {"id": "UNRELATED"}],
        "lorebook_attachments": {"persona:persona": "lb"},
        "rulebook_attachments": {"character:" + CHAR: "rb", "conversation:" + CID: "rb"},
        "conversation_memories": {CID: [{"id": "mem-1", "conversation_id": CID, "content": "Hatırla"}]},
        "conversation_memory_meta": {CID: {"last_summarized_msg_id": "msg-2"}},
        "conversation_rulebooks": {CID: {"rulebook_id": "rb", "snapshot": {"meters": {"x": 3}}}},
        "conversation_summaries": {CID: "Özet", "conv-private": "UNRELATED"},
        "latest_conv_by_char": {CHAR: CID},
        "groq_settings": {"api_key": "test-only"},
        "user_profile": {"name": "UNRELATED"},
    }


class Transfer(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.dest = Path(td.name)
        self.src = self.dest / "source"
        self.src.mkdir()
        (self.src / "one.png").write_bytes(IMG)
        (self.src / "other.png").write_bytes(IMG)
        self.store = example()
        self.pack = json.loads(tr.export_chat(self.store, CID, self.src))

    def test_legacy_chat_scope(self):
        self.assertEqual(set(self.pack["data"]["conversations"]), {CID})
        self.assertNotIn("UNRELATED", json.dumps(self.pack))
        self.assertNotIn("api_key", json.dumps(self.pack))
        self.assertEqual(set(self.pack["images"]), {"one.png"})
        self.assertEqual(len(self.pack["data"]["custom_characters"]), 2)
        self.assertEqual(len(self.pack["data"]["lorebooks"]), 1)
        self.assertEqual(len(self.pack["data"]["rulebooks"]), 1)

    def test_new_chat_on_another_device(self):
        target = empty()
        target["personas"].append({"id": "existing", "is_default": True})
        target["oneai_settings"] = {"selected_model": "local"}
        self.pack["data"]["oneai_settings"] = {"selected_model": "foreign"}
        info, data, files = tr.plan_import(target, self.pack, self.dest)
        self.assertEqual(info["mode"], "new")
        self.assertFalse((self.dest / "one.png").exists())
        saved = []
        tr.commit(target, copy.deepcopy(target), data, files, saved.append)
        self.assertEqual(target, saved[0])
        self.assertEqual((self.dest / "one.png").read_bytes(), IMG)
        self.assertEqual(target["oneai_settings"]["selected_model"], "local")
        self.assertFalse(target["personas"][1]["is_default"])
        self.assertEqual(target["latest_conv_by_char"][CHAR], CID)
        self.assertEqual(target["conversation_summaries"][CID], "Özet")
        self.assertEqual(tr.plan_import(target, self.pack, self.dest)[0]["mode"], "duplicate")

    def test_duplicate(self):
        info, additions, files = tr.plan_import(self.store, self.pack, self.src)
        self.assertEqual((info["mode"], additions, files), ("duplicate", {}, {}))

    def test_divergent_chat(self):
        self.store["conversations"][CHAR]["messages"][0]["content"] = "Değişti"
        self.store["custom_characters"][0]["name"] = "Yerel"
        before = copy.deepcopy(self.store)
        info, data, files = tr.plan_import(self.store, self.pack, self.dest)
        self.assertEqual(info["mode"], "copy")
        tr.commit(self.store, copy.deepcopy(self.store), data, files, lambda s: None)
        for key, val in before.items():
            if isinstance(val, dict):
                for k, v in val.items():
                    self.assertEqual(self.store[key][k], v)
            else:
                self.assertEqual(self.store[key], val)
        new = info["id"]
        a, b = self.store["conversations"][new]["messages"]
        self.assertNotEqual(a["id"], "msg-1")
        self.assertEqual(b["prev_id"], a["id"])
        self.assertEqual(b["conversation_id"], new)
        self.assertEqual(self.store["conversation_memory_meta"][new]["last_summarized_msg_id"], b["id"])
        self.assertNotEqual(self.store["conversation_memories"][new][0]["id"], "mem-1")
        self.assertEqual(self.store["conversation_rulebooks"][new]["snapshot"]["meters"]["x"], 3)
        self.assertEqual(self.store["rulebook_attachments"]["conversation:" + new], "rb")
        self.assertEqual(tr.plan_import(self.store, self.pack, self.dest)[0]["mode"], "duplicate")

    def test_file_conflict_and_rollback(self):
        local = self.dest / "one.png"
        local.write_bytes(b"keep")
        initial = empty()
        _, data, files = tr.plan_import(initial, self.pack, self.dest)
        self.assertEqual(len(files), 1)
        self.assertNotIn(local, files)
        self.assertIn(next(iter(files)).name, data["conversations"][CID]["messages"][0]["image_url"])
        def fail(snap):
            raise OSError("full disk")
        with self.assertRaises(OSError):
            tr.commit(initial, empty(), data, files, fail)
        self.assertEqual(initial, empty())
        self.assertEqual(local.read_bytes(), b"keep")
        self.assertFalse(next(iter(files)).exists())

    def test_repeated_import_with_colliding_image_name(self):
        existing = self.dest / "one.png"
        existing.write_bytes(b"keep")
        target = empty()
        _, data, files = tr.plan_import(target, self.pack, self.dest)
        tr.commit(target, empty(), data, files, lambda s: None)
        self.assertEqual(existing.read_bytes(), b"keep")
        self.assertEqual(next(iter(files)).read_bytes(), IMG)
        self.assertEqual(tr.plan_import(target, self.pack, self.dest)[0]["mode"], "duplicate")

    def test_distinct_chat_does_not_displace_active(self):
        target = example()
        target["conversations"]["conv-local"] = target["conversations"].pop(CHAR)
        target["conversations"]["conv-local"]["conversation_id"] = "conv-local"
        target["latest_conv_by_char"][CHAR] = "conv-local"
        for key in tr.CONTEXT:
            target[key].pop(CID, None)
        info, data, files = tr.plan_import(target, self.pack, self.dest)
        self.assertEqual(info["mode"], "new")
        tr.commit(target, copy.deepcopy(target), data, files, lambda s: None)
        self.assertEqual(target["latest_conv_by_char"][CHAR], "conv-local")
        self.assertIn(CID, target["conversations"])

    def test_invalid_file(self):
        for images in ({"../one.png": "AA=="}, {"one.png": "AA=="}, {"one.png": "??"}):
            with self.assertRaises(tr.Invalid):
                tr.plan_import(empty(), dict(self.pack, images=images), self.dest)
        self.pack["data"]["conversations"][CID]["messages"] = [None]
        with self.assertRaises(tr.Invalid):
            tr.plan_import(empty(), self.pack, self.dest)

    def test_supplied_chats(self):
        sample = ROOT / "local_data.json"
        if not sample.exists():
            self.skipTest("No seed data")
        raw = json.loads(sample.read_text(encoding="utf-8"))
        tr.validate_store(raw)
        for entry in tr.catalog(raw):
            cid = entry["id"]
            package = json.loads(tr.export_chat(raw, cid, ROOT / "uploads"))
            self.assertEqual(tr.plan_import(raw, package, ROOT / "uploads")[0]["mode"], "duplicate")
            out = empty()
            plan, delta, media = tr.plan_import(out, package, self.dest)
            self.assertEqual(plan["mode"], "new")
            tr.commit(out, empty(), delta, media, lambda s: None)
            self.assertEqual(tr.plan_import(out, package, self.dest)[0]["mode"], "duplicate")


    def test_v2_psych_world_rb_history_transfer(self):
        self.store["conversation_psych"] = {
            CID: {"characters": {"Ada": {"axes": {"trust": 72}, "mood": "sakin"}}, "snapshots": {"msg-2": {"Ada": {"axes": {"trust": 72}}}}}
        }
        self.store["conversation_world"] = {CID: {"location": "Miami", "weather": "Açık", "date": "2026-06-05"}}
        self.store["conversation_rb_history"] = {CID: [{"msg_id": "msg-2", "reason": "tur", "changes": [{"meter": "Bakiye", "before": 500, "after": 450}]}]}
        pack = json.loads(tr.export_chat(self.store, CID, self.src))
        self.assertEqual(pack["data"]["conversation_world"][CID]["location"], "Miami")
        self.assertEqual(pack["data"]["conversation_psych"][CID]["characters"]["Ada"]["axes"]["trust"], 72)
        self.assertEqual(len(pack["data"]["conversation_rb_history"][CID]), 1)
        target = empty()
        info, data, files = tr.plan_import(target, pack, self.dest)
        self.assertEqual(info["mode"], "new")
        tr.commit(target, copy.deepcopy(target), data, files, lambda s: None)
        self.assertEqual(target["conversation_world"][CID]["location"], "Miami")
        self.assertEqual(target["conversation_psych"][CID]["characters"]["Ada"]["axes"]["trust"], 72)
        self.assertEqual(target["conversation_rb_history"][CID][0]["changes"][0]["after"], 450)
        target["conversations"][CID]["messages"][0]["content"] = "Farklılaştı"
        info2, data2, files2 = tr.plan_import(target, pack, self.dest)
        self.assertEqual(info2["mode"], "copy")
        tr.commit(target, copy.deepcopy(target), data2, files2, lambda s: None)
        nid = info2["id"]
        new_msg2_id = target["conversations"][nid]["messages"][1]["id"]
        self.assertIn(new_msg2_id, target["conversation_psych"][nid]["snapshots"])
        self.assertEqual(target["conversation_rb_history"][nid][0]["msg_id"], new_msg2_id)
        self.assertEqual(target["conversation_world"][nid]["location"], "Miami")


class LocalHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        td = tempfile.TemporaryDirectory()
        cls.addClassCleanup(td.cleanup)
        cls.base = Path(td.name)
        (cls.base / "local_data.json").write_text(json.dumps(empty()))
        for mock in (patch.dict(os.environ, {"MEIRCHAT_DATA_DIR": td.name}, clear=True),
                     patch("urllib.request.urlopen", side_effect=AssertionError("Offline"))):
            mock.start()
            cls.addClassCleanup(mock.stop)
        import server
        cls.app = server
        cls.httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.SpicyChatHandler)
        thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(cls.httpd.server_close)
        cls.addClassCleanup(cls.httpd.shutdown)

    def setUp(self):
        self.app.LOCAL_STORE.clear()
        self.app.LOCAL_STORE.update(example())
        self.app.write_store_snapshot(self.app.LOCAL_STORE)
        (self.base / "uploads/one.png").write_bytes(IMG)

    def request(self, path, payload=None, code=200, token=None, **headers):
        h = http.client.HTTPConnection(*self.httpd.server_address, timeout=6)
        self.addCleanup(h.close)
        if token:
            headers["X-Meirchat-Confirm"] = token
        raw = json.dumps(payload).encode() if payload is not None else None
        h.request("POST" if raw else "GET", path, raw, headers)
        resp = h.getresponse()
        body = resp.read()
        self.assertEqual(resp.status, code, body[:100])
        if path.startswith(BASE):
            self.assertIn("no-store", resp.getheader("Cache-Control"))
        return json.loads(body) if "application/json" in resp.getheader("Content-Type", "") else body

    def test_social_links_save_validate_clone_transfer_and_delete(self):
        base = "/__local_api/v2/lorebooks"
        book = self.request(base, dict(name="Aile",entries=[dict(name="Ece")]),code=201)
        path = base+"/"+book["id"]
        ref = "@"+book["entries"][0]["id"]
        pair = dict(a=ref,b="{{user}}",left="Anne",right="Çocuk")
        def save(before,links,code=200):
            return self.request(path+"/social-links",dict(before=before,links=links),code=code)
        save([], [dict(pair,b=ref)], 400)
        save([], [dict(pair,b="@invalid")], 400)
        save([], [pair,dict(pair,a="{{user}}",b=ref)], 400)
        save([], [pair])
        save([], [], 409)
        self.assertEqual(self.request(path)["social_links"], [pair])
        clone = self.request(path+"/clone",{},code=201)
        other = "@"+clone["entries"][0]["id"]
        self.assertNotEqual(other, ref)
        self.assertEqual(clone["social_links"], [dict(pair,a=other)])
        self.request(path+"/attach",dict(conversationId=CID))
        pack = self.request(BASE + "chat?id=" + CID)
        linked = next(lb for lb in pack["data"]["lorebooks"] if lb["id"]==book["id"])
        self.assertEqual(linked["social_links"], [pair])
        updated = dict(pair,left="Teyze",right="Yeğen")
        save([pair],[updated])
        save([updated],[])
        self.assertEqual(self.request(path)["social_links"], [])

    def test_http_chat_flow(self):
        chats = self.request(BASE + "chats")["chats"]
        self.assertEqual(len(chats), 2)
        single = self.request(BASE + "chat?id=" + CID)
        single["data"]["conversations"][CID]["messages"][1]["content"] = "Daha yeni"
        file = self.base / "local_data.json"
        before = file.read_bytes()
        result = self.request(BASE + "chat/preview", single)
        self.assertEqual(result["preview"]["mode"], "copy")
        self.assertEqual(before, file.read_bytes())
        saved = self.request(BASE + "chat/import", single, token=result["confirmation"])
        new = saved["id"]
        self.assertIn(new, json.loads(file.read_bytes())["conversations"])
        records = self.request("/__local_api/v2/characters/" + CHAR + "/conversations")
        self.assertEqual({x["conversation_id"] for x in records}, {CID, new})
        self.assertEqual(self.request(BASE + "chat/preview", single)["preview"]["mode"], "duplicate")
        self.request(BASE + "import", single, code=400)

    def test_http_full_restore(self):
        backup = self.request(BASE + "export")
        self.assertEqual(backup["groq_settings"]["api_key"], "")
        self.request(BASE + "import", backup, code=409)
        backup["groq_settings"]["api_key"] = "incoming"
        backup["groq_settings"]["base_url"] = "https://imported.invalid"
        backup["user_profile"]["name"] = "Örnek"
        result = self.request(BASE + "preview", backup)
        self.assertEqual(result["preview"]["current"]["conversations"], 2)
        self.app.LOCAL_STORE["conversations"][CHAR]["label"] = "Sonradan değişti"
        self.request(BASE + "import", backup, token=result["confirmation"], code=409)
        self.assertEqual(self.app.LOCAL_STORE["conversations"][CHAR]["label"], "Sonradan değişti")
        token = self.request(BASE + "preview", backup)["confirmation"]
        self.request(BASE + "import", backup, token=token)
        self.assertEqual(self.app.LOCAL_STORE["groq_settings"]["api_key"], "test-only")
        self.assertNotIn("base_url", self.app.LOCAL_STORE["groq_settings"])
        self.assertEqual(self.app.LOCAL_STORE["user_profile"]["name"], "Örnek")
        self.request(BASE + "preview", {"conversations": {}}, code=400)

    def test_http_private(self):
        self.request(BASE + "chats", code=403, Origin="https://other.invalid")
        with patch.object(self.app, "AUTH_PASSWORD", "local-fixture"):
            self.request(BASE + "chats", code=401)
            self.request(BASE + "chat/preview", {}, code=401)

    def test_local_launcher_recognizes_only_meirchat(self):
        import start
        host, port = self.httpd.server_address
        self.assertTrue(start._is_meirchat(host, port))
        with patch.object(start, "_port_in_use", return_value=True), \
             patch.object(start, "_is_meirchat", return_value=False), \
             patch.object(sys, "argv", ["start.py", str(port)]):
            with self.assertRaises(SystemExit):
                start.main()

    def test_wrong_file_does_not_commit(self):
        body = self.request(BASE + "chat?id=" + CID)
        token = self.request(BASE + "chat/preview", body)["confirmation"]
        body["data"]["conversations"][CID]["label"] = "Farklı dosya"
        self.request(BASE + "chat/import", body, token=token, code=409)
        self.assertEqual(len(self.app.LOCAL_STORE["conversations"]), 2)

    def test_custom_connection_and_model_probe(self):
        with patch.object(self.app.CUSTOM_LOCAL_BRIDGE, "fetch_models", return_value=[]), \
             patch.object(self.app.CUSTOM_LOCAL_BRIDGE, "complete_messages",
                          return_value={"ok": True, "content": "Selam", "model": "example"}) as probe:
            selected = self.request("/__local_lms/provider", {"provider": "custom_local"})
            self.assertEqual(selected["active_provider"], "custom_local")
            self.assertIn("Yerel", selected["message"])
            response = self.request("/__local_custom_local/test", {})
            self.assertEqual(response["reply"], "Selam")
            self.assertEqual(len(probe.call_args.kwargs["messages"]), 1)
            settings = self.request("/__local_lms/settings", {"temperature":0, "top_k":0, "top_p":0.88})
            self.assertEqual((settings["temperature"], settings["top_k"], settings["top_p"]), (0, 0, .88))

    def test_railway_requires_auth_and_persistent_storage(self):
        config = {"RAILWAY_PROJECT_ID": "offline", "MEIRCHAT_DATA_DIR": "ignored"}
        with self.assertRaisesRegex(RuntimeError, "MEIRCHAT_PASSWORD"):
            self.app._runtime_data_dir(config)
        config["MEIRCHAT_PASSWORD"] = os.urandom(24).hex()
        with self.assertRaisesRegex(RuntimeError, "volume"):
            self.app._runtime_data_dir(config)
        config["RAILWAY_VOLUME_MOUNT_PATH"] = str(self.base)
        self.assertEqual(self.app._runtime_data_dir(config), str(self.base))
        self.assertEqual(self.app._runtime_data_dir({"MEIRCHAT_DATA_DIR": str(self.base)}), str(self.base))
        self.assertEqual(self.app._runtime_data_dir({}), str(ROOT))

    def test_railway_health_and_login(self):
        pw = os.urandom(24).hex()
        with patch.object(self.app, "AUTH_PASSWORD", pw):
            self.assertTrue(self.request("/__local_health")["auth_enabled"])
            for route in ("/tr", "/studio"):
                self.request(route, code=302)
            self.request("/__local_lms/status", code=401)
            with patch.dict(os.environ, {"RAILWAY_PROJECT_ID": "proj", "RAILWAY_PUBLIC_DOMAIN": "meirchat-production.up.railway.app"}, clear=False):
                conn = http.client.HTTPConnection(*self.httpd.server_address, timeout=6)
                self.addCleanup(conn.close)
                conn.request(
                    "POST",
                    "/__local_login",
                    json.dumps({"password": pw}).encode("utf-8"),
                    {"Content-Type": "application/json"},
                )
                resp = conn.getresponse()
                resp.read()
                self.assertEqual(resp.status, 302)
                set_cookie = resp.getheader("Set-Cookie") or ""
                self.assertIn("HttpOnly", set_cookie)
                self.assertIn("Secure", set_cookie)
                headers = self.app.OPENROUTER_BRIDGE._headers("k-test")
                self.assertEqual(headers["HTTP-Referer"], "https://meirchat-production.up.railway.app")

    def test_smoke(self):
        self.assertTrue(self.request("/__local_health")["ok"])
        with patch.object(self.app.LMS_BRIDGE, "get_models_and_status", return_value={"settings": {}}):
            self.assertIn("cloud_sync", self.request("/__local_lms/status"))
        for route in ("/", "/tr"):
            page = self.request(route)
            self.assertIn(b"lmstudio-ui.js?v=44", page)
            self.assertIn(b"lmstudio-ui.css?v=43", page)
        self.assertIn(b"mc-chat-select", self.request("/meirchat/lmstudio-ui.js?v=44"))
        self.assertIn(b".mc-transfer-actions", self.request("/meirchat/lmstudio-ui.css?v=43"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
