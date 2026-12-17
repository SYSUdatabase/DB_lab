import os
import unittest
from contextlib import closing
from unittest.mock import patch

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
