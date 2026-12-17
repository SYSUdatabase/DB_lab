import hashlib
import json
import os
import shutil
import subprocess
import unittest
from contextlib import closing
from datetime import date, datetime, time, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools import week15_export
from tools.week15_export import csv_bytes, export_files, read_features, split_rows
from tools.week15_seed import END, START, connect, make_history

SUFFIX = os.environ.get("DB_LAB_WEEK15_SUFFIX", "")
SERVER = os.environ.get("DB_LAB_TEST_SERVER", r"localhost\SQLEXPRESS")
PRODUCT_IDS = {101, 102, 201, 301}


class DatasetTests(unittest.TestCase):
    def test_archive_keeps_file_hashes_without_git(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "source.py").write_bytes(b"archive")
            with (
                patch.object(week15_export, "ROOT", root),
                patch.object(week15_export, "SOURCE_PATHS", ("source.py",)),
                patch.object(
                    subprocess, "check_output", side_effect=AssertionError("unexpected Git call")
                ),
            ):
                manifest = week15_export.source_provenance()
            self.assertIsNone(manifest["git_commit"])
            self.assertIsNone(manifest["git_base_commit"])
            self.assertEqual(
                manifest["source_sha256"], {"source.py": hashlib.sha256(b"archive").hexdigest()}
            )

    @unittest.skipUnless(shutil.which("git"), "requires Git for repository metadata tests")
    def test_manifest_distinguishes_committed_dirty_and_untracked_sources(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.py"
            source.write_text("version = 1\n", encoding="utf-8")
            for args in (
                ["init", "-q"],
                ["add", "source.py"],
                [
                    "-c",
                    "user.name=Test",
                    "-c",
                    "user.email=test@example.invalid",
                    "-c",
                    "commit.gpgsign=false",
                    "commit",
                    "-qm",
                    "base",
                ],
            ):
                subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
            with (
                patch.object(week15_export, "ROOT", root),
                patch.object(week15_export, "SOURCE_PATHS", ("source.py",), create=True),
            ):
                baseline = week15_export.source_provenance()
                self.assertIsNotNone(baseline["git_commit"])
                self.assertEqual(baseline["git_base_commit"], baseline["git_commit"])
                source.write_text("version = 2\n", encoding="utf-8")
                dirty = week15_export.source_provenance()
                self.assertIsNone(dirty["git_commit"])
                self.assertEqual(dirty["git_base_commit"], baseline["git_commit"])
                self.assertNotEqual(dirty["source_sha256"], baseline["source_sha256"])
                novel = root / "new.py"
                novel.write_text("version = 1\n", encoding="utf-8")
                with patch.object(week15_export, "SOURCE_PATHS", ("new.py",)):
                    untracked = week15_export.source_provenance()
                self.assertIsNone(untracked["git_commit"])

    def test_seed_has_repeatable_inventory_and_order_variation(self) -> None:
        history = make_history(15)
        self.assertEqual(history, make_history(15))
        self.assertNotEqual(history, make_history(16))
        self.assertEqual(len(history.calendar), 90)
        self.assertEqual(
            {row[3] for row in history.orders},
            {"paid", "pending", "cancelled", "refunded", "partially_refunded"},
        )
        closing = {}
        for day, account, opening, changed, end in history.inventory:
            self.assertEqual(opening + changed, end)
            self.assertEqual(opening, closing.get(account, opening))
            self.assertGreaterEqual(end, 0)
            closing[account] = end

    def test_split_checks_complete_grid_and_dates(self) -> None:
        history = make_history(15)
        rows = [
            (day, product, provider, kind, 1234, 0)
            for day, kind in history.calendar
            for product, _, provider in history.products
        ]
        train, test = split_rows(rows, {row[0] for row in history.products})
        self.assertEqual((len(train), len(test)), (72 * 4, 18 * 4))
        self.assertEqual(train[-1][0], date(2026, 11, 20))
        self.assertEqual(test[0][0], date(2026, 11, 21))
        with self.assertRaises(ValueError):
            split_rows(rows[:-1] + [rows[-2]], {row[0] for row in history.products})


@unittest.skipUnless(SUFFIX, "DB_LAB_WEEK15_SUFFIX is unset")
class SqlDatasetTests(unittest.TestCase):
    def test_full_export_reconciles_source_and_known_seed(self) -> None:
        with closing(connect(SERVER, SUFFIX)) as connection:
            artifacts = export_files(connection, SERVER, SUFFIX)
            with closing(connection.cursor()) as cursor:
                rows = read_features(cursor)
        self.assertEqual(
            [
                len(artifacts[name].splitlines()) - 1
                for name in ("dataset.csv", "train.csv", "test.csv")
            ],
            [360, 288, 72],
        )
        daily = {
            (day, product): (provider, quota, quantity)
            for day, product, provider, _, quota, quantity in rows
        }
        self.assertEqual(daily[START, 101][1], 2_076_000)
        self.assertEqual(daily[START, 102][1], 2_076_000)
        self.assertTrue(any(quantity == 0 for *_, quantity in rows))
        self.assertEqual(sum(row[5] for row in rows), 3849)
        groups = json.loads(artifacts["quality.json"])["day_type_statistics"]
        self.assertEqual(
            {kind: values["dates"] for kind, values in groups.items()},
            {"workday": 58, "weekend": 20, "holiday": 10, "adjusted_workday": 2},
        )
        self.assertGreater(
            groups["holiday"]["mean_sales_quantity"], groups["weekend"]["mean_sales_quantity"]
        )
        self.assertGreater(
            groups["weekend"]["mean_sales_quantity"], groups["workday"]["mean_sales_quantity"]
        )

    def test_future_payment_preserves_all_exports_and_lower_bound_counts(self) -> None:
        with closing(connect(SERVER, SUFFIX)) as connection, closing(connection.cursor()) as cursor:
            baseline = read_features(cursor)
            export_baseline = (
                csv_bytes(baseline),
                *map(csv_bytes, split_rows(baseline, PRODUCT_IDS)),
            )
            order = cursor.execute("SELECT MAX(order_id)+1 FROM w15.Orders").fetchone()[0]
            today = datetime.combine(END, time())
            try:
                cursor.execute(
                    "INSERT w15.Orders VALUES (?, ?, ?, 'paid')",
                    order,
                    today - timedelta(seconds=1),
                    today,
                )
                cursor.execute("INSERT w15.OrderDetails VALUES (?, 101, 1000)", order)
                future = read_features(cursor)
                self.assertEqual(
                    (csv_bytes(future), *map(csv_bytes, split_rows(future, PRODUCT_IDS))),
                    export_baseline,
                )
                first = datetime.combine(START, time())
                cursor.execute(
                    "UPDATE w15.Orders SET created_at=?, paid_at=? WHERE order_id=?",
                    first - timedelta(seconds=1),
                    first,
                    order,
                )
                added = read_features(cursor)
                self.assertEqual(added[0][5], baseline[0][5] + 1000)
                self.assertEqual(added[1:], baseline[1:])
            finally:
                connection.rollback()
