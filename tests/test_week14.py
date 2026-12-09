import hashlib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

import pyodbc

from tools.week14_evaluate import MAX_ROWS, Review, approved_sql, assess, compare_rows
from tools.week14_generate import codex_input, extract_sql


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
                assess(cursor, candidate, review, [], ordered=True)["status"], "validation_failed"
            )
        cursor.execute.assert_not_called()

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
