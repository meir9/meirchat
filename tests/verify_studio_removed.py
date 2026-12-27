import http.client
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import chat_transfer as tr


class StudioRemovedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        td = tempfile.TemporaryDirectory()
        cls.addClassCleanup(td.cleanup)
        cls.base = Path(td.name)
        (cls.base / "local_data.json").write_text(
            json.dumps({**{k: [] for k in tr.COLLECTIONS}, "conversations": {}}),
            encoding="utf-8",
        )
        for mock in (
            patch.dict(os.environ, {"MEIRCHAT_DATA_DIR": td.name}, clear=True),
            patch("urllib.request.urlopen", side_effect=AssertionError("Offline")),
        ):
            mock.start()
            cls.addClassCleanup(mock.stop)
        import server
        cls.app = server
        cls.httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.SpicyChatHandler)
        thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(cls.httpd.server_close)
        cls.addClassCleanup(cls.httpd.shutdown)

    def test_studio_routes_removed_return_404(self):
        for method, path in (
            ("GET", "/studio"),
            ("GET", "/studio/"),
            ("POST", "/__local_studio"),
            ("GET", "/__local_studio"),
        ):
            conn = http.client.HTTPConnection(*self.httpd.server_address, timeout=5)
            self.addCleanup(conn.close)
            conn.request(method, path, b"{}" if method == "POST" else None, {"Content-Type": "application/json"})
            resp = conn.getresponse()
            resp.read()
            self.assertEqual(resp.status, 404, f"{method} {path} returned {resp.status}")

    def test_studio_ui_removed_from_assets(self):
        js = (ROOT / "meirchat" / "lmstudio-ui.js").read_text(encoding="utf-8")
        phone_js = (ROOT / "meirchat" / "meirchat-v2-phone.js").read_text(encoding="utf-8")
        css = (ROOT / "meirchat" / "lmstudio-ui.css").read_text(encoding="utf-8")
        self.assertNotIn("function startStudio()", js)
        self.assertNotIn('"/studio"', js)
        self.assertNotIn("mc-v2-chat-studio-item", phone_js)
        self.assertNotIn("body.mx-app{", css)
        # Shared Lorebook map & modern token hub remain intact
        self.assertIn("openSocialMap", js)
        self.assertIn("mc-token-hub", js)
        self.assertIn("turbo: [", js)
        self.assertIn(".mc-token-hub", css)

    def test_existing_legacy_studio_chat_data_stays_intact(self):
        sample = ROOT / "local_data.json"
        if not sample.exists():
            self.skipTest("No local seed data")
        raw = json.loads(sample.read_text(encoding="utf-8"))
        tr.validate_store(raw)
        studio_cids = [
            cid for cid, c in (raw.get("conversations") or {}).items()
            if isinstance(c, dict) and c.get("studio")
        ]
        # Verify existing conversations still export/import cleanly via chat_transfer
        for cid in studio_cids:
            pack = json.loads(tr.export_chat(raw, cid, ROOT / "uploads"))
            self.assertIn(cid, pack["data"]["conversations"])
            self.assertEqual(tr.plan_import(raw, pack, ROOT / "uploads")[0]["mode"], "duplicate")


if __name__ == "__main__":
    unittest.main()
