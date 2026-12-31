import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import stage2_reconcile as reconcile


class ReconciliationTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.enterContext(patch.object(reconcile, "ROOT", self.root))
        self.suffix = "WebTest31"
        self.server = r"(localdb)\WebTest"
        self.database = f"TokenHubDB_v11_{self.suffix}"
        self.env = {"DB_LAB_SERVER": self.server, "DB_LAB_APP_DATABASE": self.database}
        self.enterContext(patch.object(reconcile, "os")).getenv.side_effect = self.env.get
        self.manifest = self.root / "result" / "webapp" / self.suffix / "manifest.json"
        self.manifest.parent.mkdir(parents=True)
        self.batch = {
            "database": self.database,
            "server": self.server,
            "source": f"TokenHubDB_v01_{self.suffix}",
            "week10": {"installed": False},
            "week11": {"installed": False},
            "week12": {"installed": False},
        }
        self.manifest.write_text(json.dumps(self.batch), encoding="utf-8")

    def test_default_preserves_legacy_allowlist(self) -> None:
        self.assertEqual(reconcile.target_server("WebEmp26A01", False), r"localhost\SQLEXPRESS")
        with self.assertRaises(ValueError):
            reconcile.target_server(self.suffix, False)

    def test_prepared_batch_must_match_active_database(self) -> None:
        self.assertEqual(reconcile.target_server(self.suffix, True), self.server)
        with patch.dict(self.env, DB_LAB_APP_DATABASE="TokenHubDB_v11_WebOther"):
            with self.assertRaises(ValueError):
                reconcile.target_server(self.suffix, True)

    def test_rejects_invalid_target_or_unprepared_batch(self) -> None:
        for suffix in ("../Other", "WebXYZ/..", "WebTest999"):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                reconcile.target_server(suffix, True)
        for server in (r"other\SQLEXPRESS", self.server + ";invalid", r"localhost\SQLEXPRESS"):
            with patch.dict(self.env, DB_LAB_SERVER=server), self.assertRaises(ValueError):
                reconcile.target_server(self.suffix, True)
        self.manifest.unlink()
        with self.assertRaises(ValueError):
            reconcile.target_server(self.suffix, True)

    def test_rejects_mismatched_manifest_or_extended_schema(self) -> None:
        for change in (
            {"database": "TokenHubDB_v11_WebOther"},
            {"source": "TokenHubDB_v01_WebOther"},
            {"week10": {"installed": True}},
        ):
            self.manifest.write_text(json.dumps({**self.batch, **change}), encoding="utf-8")
            with self.subTest(change=change), self.assertRaises(ValueError):
                reconcile.target_server(self.suffix, True)
