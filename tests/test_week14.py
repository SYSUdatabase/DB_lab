import hashlib
import json
import os
import unittest
from contextlib import closing
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import pyodbc

from tools.week14_evaluate import (
    MAX_ROWS,
    Review,
    approved_sql,
    assess,
    compare_rows,
    evaluate,
    reference_sql,
    rows,
)
from tools.week14_generate import archive_codex, codex_input, extract_sql, write_json

DATABASE = os.environ.get("DB_LAB_WEEK14_DATABASE", "")
SERVER = os.environ.get("DB_LAB_TEST_SERVER", r"localhost\SQLEXPRESS")
CODEX_BATCH = Path(__file__).resolve().parents[1] / "result/week14/WebW14Codex01"


class ReviewTests(unittest.TestCase):
    def test_codex_input_keeps_generation_context_separate(self) -> None:
        prompt = codex_input("First template", "Allowed views", "First question")
        self.assertIn("First template\n\nAllowed views\n\nFirst question", prompt)
        self.assertIn("只使用", prompt)
        self.assertNotIn("reference_queries.sql", prompt)

    def test_cte_requires_current_hash(self) -> None:
        query = b"WITH report AS (SELECT 1 AS id) SELECT id FROM report;"
        digest = hashlib.sha256(query).hexdigest()
        self.assertEqual(approved_sql(query, digest), query.decode())
        with self.assertRaises(ValueError):
            approved_sql(query + b" ", digest)
        with self.assertRaises(ValueError):
            approved_sql(query, "")

    def test_write_and_multiple_statements_are_rejected(self) -> None:
        for query in (
            b"UPDATE w14.Products SET price=1",
            b"SELECT 1; SELECT 2",
            b"SELECT 1 INTO dbo.Bad",
            b"SELECT * FROM dbo.Products",
        ):
            with self.subTest(query=query), self.assertRaises(ValueError):
                approved_sql(query, hashlib.sha256(query).hexdigest())

    def test_result_comparison_keeps_duplicates_and_optional_order(self) -> None:
        self.assertTrue(compare_rows([(2,), (1,)], [(1,), (2,)], ordered=False))
        self.assertFalse(compare_rows([(2,), (1,)], [(1,), (2,)], ordered=True))
        self.assertFalse(compare_rows([(1,), (1,)], [(1,)], ordered=False))

    def test_pending_or_changed_query_never_executes(self) -> None:
        cursor = Mock()
        with TemporaryDirectory() as directory:
            candidate = Path(directory) / "raw.sql"
            candidate.write_bytes(b"SELECT 1")
            self.assertEqual(
                assess(cursor, candidate, None, [], ordered=True)["status"], "awaiting_review"
            )
            review: Review = {
                "decision": "approved",
                "sha256": "wrong",
                "reviewer": "Test",
                "issue": "",
            }
            self.assertEqual(
                assess(cursor, candidate, {**review, "decision": "pending"}, [], ordered=True)[
                    "status"
                ],
                "awaiting_review",
            )
            self.assertEqual(
                assess(cursor, candidate, review, [], ordered=True)["status"], "validation_failed"
            )
        cursor.execute.assert_not_called()

    def test_pending_edited_query_keeps_round_open(self) -> None:
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            write_json(folder / "review.json", {})
            with (
                patch("tools.week14_evaluate.reference_sql", return_value={"Q01": "SELECT 1"}),
                patch("tools.week14_evaluate.snapshot", return_value="frozen"),
                patch("tools.week14_evaluate.rows", return_value=[(1,)]),
                patch(
                    "tools.week14_evaluate.questions",
                    return_value=[{"id": "Q01", "ordered": True}],
                ),
                patch(
                    "tools.week14_evaluate.assess",
                    side_effect=[{"status": "correct"}, {"status": "awaiting_review"}],
                ),
            ):
                report = evaluate(Mock(), folder, 1, "test")
            self.assertEqual(report["pending_reviews"], 1)

    def test_partial_import_resumes_and_preserves_archived_sql(self) -> None:
        with TemporaryDirectory() as directory:
            first, second = (Path(directory) / qid for qid in ("Q01", "Q02"))
            for folder in (first, second):
                folder.mkdir()
            write_json(first / "response.json", {"sql": "SELECT 1", "explanation": "one"})
            self.assertTrue(archive_codex(first))
            self.assertFalse(archive_codex(second))
            write_json(second / "response.json", {"sql": "SELECT 2", "explanation": "two"})
            self.assertTrue(all(archive_codex(folder) for folder in (first, second)))
            write_json(first / "response.json", {"sql": "SELECT 9", "explanation": "nine"})
            with self.assertRaises(FileExistsError):
                archive_codex(first)
            self.assertEqual((first / "raw.sql").read_bytes(), b"SELECT 1")
            self.assertEqual((second / "raw.sql").read_bytes(), b"SELECT 2")

    def test_result_row_limit_and_timeout(self) -> None:
        cursor = Mock()
        query = b"SELECT 1"
        review: Review = {
            "decision": "approved",
            "sha256": hashlib.sha256(query).hexdigest(),
            "reviewer": "Test",
            "issue": "",
        }
        with TemporaryDirectory() as directory:
            candidate = Path(directory) / "raw.sql"
            candidate.write_bytes(query)
            cursor.fetchmany.return_value = [(1,)] * (MAX_ROWS + 1)
            self.assertEqual(
                assess(cursor, candidate, review, [], ordered=True)["status"], "validation_failed"
            )
            cursor.execute.side_effect = pyodbc.Error("HYT00", "timeout")
            self.assertEqual(
                assess(cursor, candidate, review, [], ordered=True)["status"], "timeout"
            )

    def test_model_response_is_extracted_without_editing_sql(self) -> None:
        self.assertEqual(
            extract_sql('{"sql":" SELECT 1; ","explanation":"constant"}'),
            (" SELECT 1; ", "constant"),
        )
        with self.assertRaises(ValueError):
            extract_sql('{"sql":7,"explanation":"constant"}')


@unittest.skipUnless(DATABASE, "Set DB_LAB_WEEK14_DATABASE to the prepared Week 14 database")
class TemporalFixtureTests(unittest.TestCase):
    def test_payment_day_and_latest_tie_distinguish_incorrect_queries(self) -> None:
        self.assertRegex(DATABASE, r"^TokenHubDB_v11_WebW14[A-Za-z0-9]{1,9}$")
        with (
            closing(
                pyodbc.connect(
                    f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};"
                    "Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;",
                    autocommit=True,
                    timeout=5,
                )
            ) as connection,
            closing(connection.cursor()) as cursor,
        ):
            cursor.execute("EXECUTE AS USER = 'week14_reader' WITH NO REVERT;")
            self.assertEqual(
                tuple(cursor.execute("SELECT DB_NAME(), USER_NAME()").fetchone()),
                (DATABASE, "week14_reader"),
            )
            fixture = cursor.execute(
                """SELECT d.product_id,o.order_id,o.created_at,o.paid_at
                   FROM w14.Orders o JOIN w14.OrderDetails d ON d.order_id=o.order_id
                   JOIN w14.Products p ON p.product_id=d.product_id
                   WHERE p.name=? AND o.status='paid' ORDER BY o.order_id""",
                "W14 Other Time",
            ).fetchall()
            paid_at = datetime(2026, 7, 1)
            self.assertEqual(
                [(order.created_at, order.paid_at) for order in fixture],
                [(datetime(2026, 6, 30, 23, 59, 59), paid_at), (paid_at, paid_at)],
            )
            earlier, later = fixture
            reference = reference_sql()
            daily = rows(cursor, reference["Q06"])
            wrong_group = reference["Q06"].replace(
                "CONVERT(date,paid_at)", "CONVERT(date,created_at)"
            )
            wrong_filter = reference["Q06"].replace("WHERE paid_at>=", "WHERE created_at>=")
            self.assertEqual(
                dict(daily)[paid_at.date()], dict(rows(cursor, wrong_filter))[paid_at.date()] + 1
            )
            self.assertEqual(dict(rows(cursor, wrong_group))[earlier.created_at.date()], 1)
            self.assertNotIn(earlier.created_at.date(), dict(daily))

            latest = rows(cursor, reference["Q14"])
            self.assertIn((later.product_id, later.order_id, paid_at), latest)
            self.assertNotIn((earlier.product_id, earlier.order_id, paid_at), latest)
            wrong_tie = reference["Q14"].replace("o.order_id DESC", "o.order_id ASC")
            self.assertIn((earlier.product_id, earlier.order_id, paid_at), rows(cursor, wrong_tie))

            for number in (1, 2):
                folder = CODEX_BATCH / f"round{number}"
                reviews = json.loads((folder / "review.json").read_text(encoding="utf-8"))
                for qid, expected in (("Q06", daily), ("Q14", latest)):
                    with self.subTest(round=number, question=qid):
                        review = reviews[qid]
                        self.assertEqual(review["decision"], "approved")
                        query = (folder / qid / "raw.sql").read_bytes()
                        self.assertEqual(
                            rows(cursor, approved_sql(query, review["sha256"])), expected
                        )
