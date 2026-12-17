import csv
import os
import unittest
from contextlib import closing
from unittest.mock import patch

import pyodbc

from tools import train_predict as prediction
from tools.week15_seed import END, SPLIT, START, connect, make_calendar

SUFFIX = os.getenv("DB_LAB_WEEK16_SUFFIX")
SERVER = os.getenv("DB_LAB_TEST_SERVER", r"localhost\SQLEXPRESS")


class ForecastTests(unittest.TestCase):
    def test_quantity_and_rounding(self) -> None:
        self.assertEqual(prediction.recommend(-1.2, 4, 2), (0, 0, 0))
        self.assertEqual(prediction.recommend(2.01, 1, 2), (2.01, 3, 4))
        self.assertEqual(prediction.recommend(2, 4, 2), (2, 2, 0))
        with self.assertRaises(ValueError):
            prediction.recommend(float("nan"), 0, 0)

    def test_no_lookahead(self) -> None:
        days = make_calendar() + [(END, "workday")]
        sales = [i % 13 for i in range(90)]
        cut = (SPLIT - START).days
        original, _ = prediction.fit_product(days, sales)
        sales[cut + 3] += 100
        modified, _ = prediction.fit_product(days, sales)
        self.assertEqual(len(original), 18)
        self.assertEqual(original[:4], modified[:4])
        self.assertNotEqual(original[4], modified[4])

    def test_short_history(self) -> None:
        with self.assertRaises(ValueError):
            prediction.fit_product(make_calendar(), [1] * 89)


@unittest.skipUnless(SUFFIX, "requires isolated Week 16 database")
class DatabaseTests(unittest.TestCase):
    def test_nocount(self) -> None:
        with closing(connect(SERVER, SUFFIX or "")) as db:
            cur = db.cursor()
            cur.execute("SET NOCOUNT ON")
            run_id = prediction.run(db)
            status = cur.execute(
                "SELECT status FROM w16.prediction_run WHERE run_id=?", run_id
            ).fetchval()
            self.assertEqual(status, "success")
            self.assertEqual(cur.execute("SELECT @@OPTIONS & 512").fetchval(), 512)
            with self.assertRaisesRegex(ValueError, "Incomplete run"):
                prediction.complete(cur, run_id)

    def test_sql_detects_inventory_drift(self) -> None:
        with closing(connect(SERVER, SUFFIX or "")) as db:
            prediction.run(db)
            cur = db.cursor()
            cur.execute(
                "UPDATE w15.InventoryDaily SET quota_delta=quota_delta+960000, quota_close=quota_close+960000 WHERE account_id=21 AND sales_date=?",
                prediction.LAST,
            )
            sql = (
                (prediction.ROOT / "sql/week16/verify.sql")
                .read_text(encoding="utf-8")
                .split("\n", 1)[1]
            )
            with self.assertRaisesRegex(pyodbc.Error, "Inventory snapshot mismatch"):
                cur.execute(sql)
                while cur.nextset():
                    pass
            db.rollback()

    def test_reject_changed_closing_inventory(self) -> None:
        with closing(connect(SERVER, SUFFIX or "")) as db:
            cur = db.cursor()
            before = prediction.read_features(cur)
            cur.execute(
                "UPDATE w15.InventoryDaily SET quota_delta=quota_delta+960000, quota_close=quota_close+960000 WHERE account_id=21 AND sales_date=?",
                prediction.LAST,
            )
            self.assertEqual(before, prediction.read_features(cur))
            run_id = cur.execute(
                """
                INSERT w16.prediction_run
                (forecast_date,train_start,train_end,test_start,model_name,model_version)
                OUTPUT inserted.run_id VALUES (?,?,?,?, 'test','test')""",
                END,
                START,
                prediction.LAST,
                SPLIT,
            ).fetchval()
            with self.assertRaisesRegex(ValueError, "source signature"):
                prediction.predict(cur, run_id)
            db.rollback()

    def test_input_rejection(self) -> None:
        with closing(connect(SERVER, SUFFIX or "")) as db:
            rows = prediction.read_features(db.cursor())
            with self.assertRaisesRegex(ValueError, "one row"):
                prediction.validate(rows[1:])
            rows[0] = (*rows[0][:5], 999999)
            with self.assertRaisesRegex(ValueError, "Unexpected Week 15"):
                prediction.validate(rows)

    def test_readback(self) -> None:
        with closing(connect(SERVER, SUFFIX or "")) as db:
            run_id = prediction.run(db)
            cur = db.cursor()
            observed = cur.execute(
                """
                SELECT sales_date,product_id,actual FROM w16.backtest
                WHERE run_id=? ORDER BY sales_date,product_id""",
                run_id,
            ).fetchall()
            with prediction.BASELINE.with_name("test.csv").open(encoding="utf-8") as file:
                expected = [
                    (r["sales_date"], int(r["product_id"]), int(r["sales_quantity"]))
                    for r in csv.DictReader(file)
                ]
            self.assertEqual([(str(day), p, v) for day, p, v in observed], expected)
            for row in cur.execute(
                """
                SELECT r.*, s.status FROM w16.prediction_result r
                JOIN w16.prediction_run s ON s.run_id=r.run_id WHERE r.run_id=?""",
                run_id,
            ):
                self.assertEqual(row.status, "success")
                self.assertEqual(
                    row.allocated_tokens,
                    row.provider_close // (2 if row.provider == "OpenAI" else 1),
                )
                self.assertEqual(row.current_stock, row.allocated_tokens // row.tokens_per_unit)
                last_week = [v for _, p, v in expected if p == row.product_id][-7:]
                self.assertEqual(row.safety_stock, (sum(last_week) + 13) // 14)
                self.assertEqual(
                    row.suggested_restock,
                    max(0, row.rounded_sales + row.safety_stock - row.current_stock),
                )

    def test_repeat_and_rollback(self) -> None:
        with closing(connect(SERVER, SUFFIX or "")) as db:
            first = prediction.run(db)
            second = prediction.run(db)
            self.assertGreater(second, first)
            cur = db.cursor()
            for table, count in (("prediction_result", 4), ("backtest", 72)):
                rows = cur.execute(
                    f"SELECT run_id, COUNT(*) FROM w16.{table} WHERE run_id IN (?,?) GROUP BY run_id ORDER BY run_id",
                    first,
                    second,
                ).fetchall()
                self.assertEqual([tuple(row) for row in rows], [(first, count), (second, count)])
            with patch.object(prediction, "complete", side_effect=ValueError("forced rollback")):
                with self.assertRaisesRegex(ValueError, "forced rollback"):
                    prediction.run(db)
            failed = cur.execute(
                "SELECT TOP 1 run_id,status,error_message FROM w16.prediction_run ORDER BY run_id DESC"
            ).fetchone()
            self.assertEqual(failed.status, "failed")
            self.assertIn("forced rollback", failed.error_message)
            for table in ("prediction_result", "backtest"):
                self.assertEqual(
                    cur.execute(
                        f"SELECT COUNT(*) FROM w16.{table} WHERE run_id=?", failed.run_id
                    ).fetchval(),
                    0,
                )
