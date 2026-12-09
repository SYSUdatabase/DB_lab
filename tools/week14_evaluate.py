"""Compare human-reviewed Week 14 SQL with fixed reference results."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from collections.abc import Sequence
from contextlib import closing
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path
from typing import NotRequired, TypedDict, cast

import pyodbc

from tools.week14_generate import QUESTION_IDS, ROOT, artifact_root, questions, write_json

VIEWS = (
    "Products",
    "Orders",
    "OrderDetails",
    "UpstreamAccount",
    "Inventory",
    "TokenUsageLogs",
    "RefundLedger",
)
FORBIDDEN = frozenset(
    """
    ALTER BACKUP BULK CREATE DBCC DECLARE DELETE DENY DROP EXEC EXECUTE GRANT
    INSERT INTO KILL MERGE OPENQUERY OPENROWSET OPENDATASOURCE RESTORE REVOKE
    SET SHUTDOWN TRUNCATE UPDATE USE WAITFOR UNION EXCEPT INTERSECT OPTION
    UPDLOCK XLOCK HOLDLOCK TABLOCK TABLOCKX NOLOCK READUNCOMMITTED OPENJSON OPENXML NEXT
    """.split()
)
TOKEN = re.compile(
    r"\s+|--[^\r\n]*|/\*[\s\S]*?\*/|N?'(?:''|[^'])*'|\[[A-Za-z_][A-Za-z_0-9]*\]"
    r"|[A-Za-z_][A-Za-z_0-9]*|\d+(?:\.\d+)?|[.,()*+/%=<>!;:-]",
    re.ASCII | re.IGNORECASE,
)
MAX_ROWS = 5_000
Cell = str | int | float | Decimal | date | datetime | time | bytes | None
Row = tuple[Cell, ...]


class Review(TypedDict):
    decision: str
    sha256: str
    reviewer: str
    issue: str
    semantic_error: NotRequired[bool]


def approved_sql(query: bytes, expected_hash: str) -> str:
    if not expected_hash or hashlib.sha256(query).hexdigest() != expected_hash.lower():
        raise ValueError("SQL is missing a matching review hash")
    statement = query.decode("utf-8").strip()
    if len(statement) > 32_768:
        raise ValueError("SQL exceeds the size limit")
    tokens = []
    offset = 0
    while offset < len(statement):
        match = TOKEN.match(statement, offset)
        if match is None:
            raise ValueError("SQL contains unsupported syntax")
        token = match.group()
        if not token.isspace() and not token.startswith(("--", "/*")):
            tokens.append(token.strip("[]").upper())
        offset = match.end()
    if (
        not tokens
        or tokens[0] not in {"SELECT", "WITH"}
        or set(tokens) & FORBIDDEN
        or ";" in tokens[:-1]
    ):
        raise ValueError("Only one read-only SELECT or CTE is allowed")
    ctes = {
        tokens[index + 1]
        for index in range(len(tokens) - 3)
        if tokens[0] == "WITH"
        and tokens[index] in {"WITH", ","}
        and tokens[index + 2 : index + 4] == ["AS", "("]
    }
    views = {name.upper() for name in VIEWS}
    for index, token in enumerate(tokens):
        if token in {"FROM", "JOIN"} and index + 1 < len(tokens):
            target = tokens[index + 1]
            if target in ctes or target == "(":
                continue
            if (
                target != "W14"
                or tokens[index + 2 : index + 3] != ["."]
                or not set(tokens[index + 3 : index + 4]) & views
                or tokens[index + 4 : index + 5] in (["."], ["("])
            ):
                raise ValueError("Query must use the approved w14 views")
    return statement


def compare_rows(left: Sequence[Row], right: Sequence[Row], *, ordered: bool) -> bool:
    if ordered:
        return list(left) == list(right)
    return Counter(left) == Counter(right)


def reference_sql() -> dict[str, str]:
    path = ROOT / "sql/week14/reference_queries.sql"
    items = re.split(r"(?m)^-- (Q\d{2})\s*$", path.read_text(encoding="utf-8"))
    references = dict(zip(items[1::2], (value.strip() for value in items[2::2]), strict=True))
    if tuple(references) != QUESTION_IDS:
        raise ValueError("Reference SQL must cover the fixed question set")
    return references


def rows(cursor: pyodbc.Cursor, query: str) -> list[Row]:
    cursor.execute(query)
    if cursor.description is None:
        raise ValueError("Query must return a result set")
    result = cursor.fetchmany(MAX_ROWS + 1)
    if len(result) > MAX_ROWS:
        raise ValueError("Result exceeds the row limit")
    return [cast(Row, tuple(row)) for row in result]


def snapshot(cursor: pyodbc.Cursor) -> str:
    digest = hashlib.sha256()
    for view in VIEWS:
        cursor.execute(f"SELECT * FROM w14.[{view}]")
        digest.update(view.encode())
        row_hashes = sorted(
            hashlib.sha256(json.dumps(tuple(row), default=str).encode()).digest() for row in cursor
        )
        for row_hash in row_hashes:
            digest.update(row_hash)
    return digest.hexdigest()


def assess(
    cursor: pyodbc.Cursor,
    candidate: Path,
    review: Review | None,
    expected: list[Row],
    *,
    ordered: bool,
) -> dict[str, object]:
    if not candidate.is_file():
        return {"status": "missing_sql"}
    if (
        review is None
        or not review.get("reviewer", "").strip()
        or review.get("decision") not in {"approved", "rejected"}
    ):
        return {"status": "awaiting_review"}
    if review.get("decision") != "approved":
        return {"status": "rejected", "issue": review.get("issue")}
    try:
        statement = approved_sql(candidate.read_bytes(), review.get("sha256", ""))
        output = rows(cursor, statement)
    except pyodbc.Error as exc:
        sqlstate = str(exc.args[0])
        return {
            "status": "timeout" if sqlstate in {"HYT00", "HYT01"} else "sql_error",
            "sqlstate": sqlstate,
        }
    except ValueError as exc:
        return {"status": "validation_failed", "reason": str(exc)}
    match = compare_rows(output, expected, ordered=ordered)
    return {
        "status": "correct" if match and not review.get("semantic_error") else "incorrect",
        "row_match": match,
        "rows": len(output),
        "sample": [
            [str(cell) if cell is not None else None for cell in row] for row in output[:10]
        ],
        "issue": review.get("issue"),
    }


def evaluate(
    cursor: pyodbc.Cursor, folder: Path, round_number: int, database: str
) -> dict[str, object]:
    reviews = cast(
        dict[str, Review], json.loads((folder / "review.json").read_text(encoding="utf-8"))
    )
    references = reference_sql()
    signature = snapshot(cursor)
    prior = None
    if round_number == 2:
        prior = json.loads((folder.parent / "round1/evaluation.json").read_text(encoding="utf-8"))
        if (
            prior["database"] != database
            or prior["snapshot_sha256"] != signature
            or prior["references"] != references
        ):
            raise ValueError("Round 2 snapshot or references differ from round 1")
    results = {}
    for item in questions():
        qid = item["id"]
        expected = rows(cursor, references[qid])
        raw = assess(
            cursor, folder / qid / "raw.sql", reviews.get(qid), expected, ordered=item["ordered"]
        )
        edited = assess(
            cursor,
            folder / qid / "edited.sql",
            reviews.get(f"{qid}.edited"),
            expected,
            ordered=item["ordered"],
        )
        results[qid] = {"raw": raw, "edited": edited, "reference_rows": len(expected)}
    if snapshot(cursor) != signature:
        raise ValueError("Source data changed during evaluation")
    states = [item["raw"]["status"] for item in results.values()]
    return {
        "snapshot_sha256": signature,
        "references": references,
        "results": results,
        "total": len(QUESTION_IDS),
        "executed": states.count("correct") + states.count("incorrect"),
        "correct": states.count("correct"),
        "pending_reviews": sum(
            question[version]["status"] == "awaiting_review"
            for question in results.values()
            for version in ("raw", "edited")
        ),
        "regressions": [
            qid
            for qid, item in results.items()
            if prior is not None
            and prior["results"][qid]["raw"]["status"] == "correct"
            and item["raw"]["status"] != "correct"
        ],
    }


def reference_report(cursor: pyodbc.Cursor) -> dict[str, object]:
    checks = {}
    for qid, query in reference_sql().items():
        result = rows(cursor, query)
        checks[qid] = {
            "rows": len(result),
            "sample": [
                [str(cell) if cell is not None else None for cell in row] for row in result[:5]
            ],
        }
    return {"snapshot_sha256": snapshot(cursor), "references": checks}


def prepare_review(folder: Path) -> int:
    destination = folder / "review.json"
    if destination.exists():
        raise ValueError("Review file already exists")
    reviews = {}
    for qid in QUESTION_IDS:
        for stem, suffix in (("raw", ""), ("edited", ".edited")):
            candidate = folder / qid / f"{stem}.sql"
            if candidate.is_file():
                reviews[qid + suffix] = {
                    "decision": "pending",
                    "sha256": hashlib.sha256(candidate.read_bytes()).hexdigest(),
                    "reviewer": "",
                    "issue": "",
                    "semantic_error": False,
                }
    write_json(destination, reviews)
    print(f"Prepared {len(reviews)} entries for human review in {destination}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", default=r"localhost\SQLEXPRESS")
    parser.add_argument("--run-id", required=True)
    parser.add_argument(
        "--database-run-id", help="Use a separate frozen Week 14 evaluation database"
    )
    operation = parser.add_mutually_exclusive_group(required=True)
    operation.add_argument("--round", type=int, choices=(1, 2))
    operation.add_argument("--reference-only", action="store_true")
    operation.add_argument("--prepare-review", type=int, choices=(1, 2))
    args = parser.parse_args()
    if not re.fullmatch(r"[\w.\\,-]+", args.server, re.ASCII):
        parser.error("Invalid server name")
    root = artifact_root(args.run_id)
    if args.prepare_review is not None:
        return prepare_review(root / f"round{args.prepare_review}")
    folder = root / f"round{args.round}"
    destination = (
        root / "reference_check.json" if args.reference_only else folder / "evaluation.json"
    )
    if destination.exists():
        parser.error("Evaluation output already exists")
    database_run = args.database_run_id or args.run_id
    artifact_root(database_run)
    database = f"TokenHubDB_v11_{database_run}"
    with closing(
        pyodbc.connect(
            f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={args.server};DATABASE={database};"
            "Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;",
            autocommit=True,
            timeout=5,
        )
    ) as connection:
        connection.timeout = 10
        cursor = connection.cursor()
        cursor.execute("EXECUTE AS USER = 'week14_reader' WITH NO REVERT;")
        if tuple(cursor.execute("SELECT DB_NAME(), USER_NAME()").fetchone()) != (
            database,
            "week14_reader",
        ):
            raise ValueError("Expected the isolated database and dedicated reader")
        if args.reference_only:
            write_json(destination, {"database": database, **reference_report(cursor)})
            print(f"Ran {len(QUESTION_IDS)} fixed reference queries")
            return 0
        report = evaluate(cursor, folder, args.round, database)
    if report["pending_reviews"]:
        print(f"{report['pending_reviews']} SQL files await review")
        return 1
    write_json(destination, {"database": database, **report})
    print(
        f"Executed {report['executed']}/{report['total']}; correct {report['correct']}/{report['total']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
