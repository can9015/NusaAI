"""Izin audit diperiksa di Python, bukan hanya di tampilan."""
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.modules.setdefault("webview", types.SimpleNamespace(FOLDER_DIALOG=1))

import bridge  # noqa: E402
from core import store  # noqa: E402
from features.audit import api  # noqa: E402

URL = "https://github.com/a/b"
DENIED = "Izin akses belum diberikan atau sudah berakhir."


class PermissionTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for patcher in (mock.patch.object(store, "DIR", Path(folder.name)),
                        mock.patch.object(api.vault, "load", lambda: ""),
                        mock.patch.object(api.vault, "clear", lambda: None),
                        mock.patch.object(bridge, "MOCK", True)):
            patcher.start()
            self.addCleanup(patcher.stop)
        api._grants.clear()
        self.api = api.AuditApi()

    def run_github(self, grant="", url=URL):
        return self.api.audit_run("plan", {"type": "github", "url": url, "grant": grant})["error"]

    def test_new_user_is_asked(self):
        self.assertEqual(self.api.audit_access()["permissions"], {"github": "ask", "local": "ask"})
        self.assertEqual(self.run_github(), DENIED)

    def test_once_only_covers_its_target(self):
        grant = self.api.audit_grant("github", URL)
        self.assertNotEqual(self.run_github(grant), DENIED)
        self.assertEqual(self.run_github(grant, URL + "-lain"), DENIED)
        self.assertEqual(self.run_github("palsu"), DENIED)

    def test_always_is_per_plugin_and_disconnect_resets(self):
        self.api.audit_set_permission("github", "low")
        self.assertNotEqual(self.run_github(), DENIED)
        self.assertEqual(self.api.audit_access()["permissions"]["local"], "ask")
        self.api.github_disconnect()
        self.assertEqual(self.run_github(), DENIED)


if __name__ == "__main__":
    unittest.main()
