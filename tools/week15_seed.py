"""Generate and load the reproducible Week 15 source history."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
from contextlib import closing
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import NamedTuple

import pyodbc

ROOT = Path(__file__).resolve().parents[1]
START = date(2026, 9, 10)
SPLIT = START + timedelta(days=72)
END = START + timedelta(days=90)
VERSION = "week15-v1"
DEFAULT_SEED = 15
HOLIDAYS = ROOT / "docs/week15/holidays_2026.csv"
PRODUCTS = (
    (101, "OpenAI 入门套餐", "OpenAI"),
    (102, "OpenAI 进阶套餐", "OpenAI"),
    (201, "Claude 入门套餐", "Claude"),
    (301, "Gemini 入门套餐", "Gemini"),
)
ACCOUNTS = ((11, "OpenAI"), (12, "OpenAI"), (21, "Claude"), (31, "Gemini"))
DEMAND_ORDERS = {"workday": 12, "weekend": 20, "holiday": 28, "adjusted_workday": 11}


@dataclass
class History:
    calendar: list[tuple[date, str]]
    products: tuple[tuple[int, str, str], ...]
    orders: list[tuple[int, datetime, datetime | None, str]]
    details: list[tuple[int, int, int]]
    accounts: tuple[tuple[int, str], ...]
    inventory: list[tuple[date, int, int, int, int]]


class SourceTable(NamedTuple):
    name: str
    columns: str
    key: str
    attribute: str


TABLES = (
    SourceTable("Calendar", "sales_date,day_type", "sales_date", "calendar"),
    SourceTable("Products", "product_id,product_name,model_provider", "product_id", "products"),
    SourceTable("Orders", "order_id,created_at,paid_at,status", "order_id", "orders"),
    SourceTable("OrderDetails", "order_id,product_id,quantity", "order_id,product_id", "details"),
    SourceTable("UpstreamAccount", "account_id,model_provider", "account_id", "accounts"),
    SourceTable(
        "InventoryDaily",
        "sales_date,account_id,quota_open,quota_delta,quota_close",
        "sales_date,account_id",
        "inventory",
    ),
)


def make_calendar() -> list[tuple[date, str]]:
    with HOLIDAYS.open(encoding="utf-8", newline="") as handle:
        exceptions = {
            date.fromisoformat(row["sales_date"]): row["day_type"] for row in csv.DictReader(handle)
        }
    days = (START + timedelta(days=index) for index in range((END - START).days))
    return [
        (day, exceptions.get(day, "weekend" if day.weekday() >= 5 else "workday")) for day in days
    ]


def add_order(
    history: History,
    created: datetime,
    paid: datetime | None,
    status: str,
    items: list[tuple[int, int]],
) -> None:
    order = len(history.orders) + 1
    history.orders.append((order, created, paid, status))
    history.details.extend((order, product, quantity) for product, quantity in sorted(items))


def add_daily_orders(history: History, rng: random.Random, day: date, kind: str) -> None:
    products = [product[0] for product in PRODUCTS]
    if (day - START).days % 7 == 2:
        products.pop()
    for _ in range(DEMAND_ORDERS[kind] + rng.randint(-2, 2)):
        created = datetime.combine(day, time(8)) + timedelta(minutes=rng.randrange(780))
        status = rng.choices(
            ("paid", "partially_refunded", "refunded", "pending", "cancelled"),
            weights=(77, 7, 4, 7, 5),
        )[0]
        paid = (
            created + timedelta(minutes=3)
            if status in {"paid", "partially_refunded", "refunded"}
            else None
        )
        selected = rng.sample(products, 2 if rng.randrange(4) == 0 else 1)
        add_order(history, created, paid, status, [(p, rng.randint(1, 4)) for p in selected])


def make_history(seed: int) -> History:
    rng = random.Random(seed)
    history = History(make_calendar(), PRODUCTS, [], [], ACCOUNTS, [])
    closing = {account: 900_000 + account * 12_000 for account, _ in ACCOUNTS}
    for day, kind in history.calendar:
        add_daily_orders(history, rng, day, kind)
        for account, _ in ACCOUNTS:
            opening = closing[account]
            # Calls consume quota. Replenishment or account updates are independent of orders.
            delta = rng.randint(30_000, 42_000) if opening < 890_000 else -rng.randint(1000, 6000)
            closing[account] += delta
            history.inventory.append((day, account, opening, delta, closing[account]))
    first = datetime.combine(START, time())
    last = datetime.combine(END, time()) - timedelta(seconds=1)
    for moment, status, quantity in (
        (first - timedelta(seconds=1), "paid", 50),
        (first, "paid", 2),
        (last, "partially_refunded", 3),
        (last + timedelta(seconds=1), "paid", 60),
    ):
        add_order(history, moment - timedelta(seconds=1), moment, status, [(101, quantity)])
    return history


def source_snapshot(cursor: pyodbc.Cursor) -> dict[str, list[tuple[object, ...]]]:
    return {
        table.name: [
            tuple(row)
            for row in cursor.execute(
                f"SELECT {table.columns} FROM w15.{table.name} ORDER BY {table.key}"
            )
        ]
        for table in TABLES
    }


def signature(source: dict[str, list[tuple[object, ...]]]) -> str:
    data = json.dumps(source, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def apply_history(connection: pyodbc.Connection, seed: int) -> tuple[str, dict[str, int]]:
    history = make_history(seed)
    expected = {table.name: list(getattr(history, table.attribute)) for table in TABLES}
    expected_hash = signature(expected)
    with closing(connection.cursor()) as cursor:
        cursor.execute(
            """DECLARE @result int;
            EXEC @result = sys.sp_getapplock @Resource=N'w15.seed', @LockMode=N'Exclusive',
                 @LockOwner=N'Transaction', @LockTimeout=10000;
            IF @result < 0 THROW 56153, 'Cannot acquire the Week 15 seed lock', 1;"""
        )
        existing = cursor.execute(
            "SELECT seed, algorithm_version, input_sha256 FROM w15.SeedManifest"
        ).fetchone()
        if existing is None:
            for table in TABLES:
                markers = ",".join("?" for _ in table.columns.split(","))
                cursor.executemany(
                    f"INSERT w15.{table.name} ({table.columns}) VALUES ({markers})",
                    expected[table.name],
                )
            cursor.execute(
                "INSERT w15.SeedManifest VALUES (1, ?, ?, ?)", seed, VERSION, expected_hash
            )
        elif tuple(existing) != (seed, VERSION, expected_hash):
            raise ValueError("Existing seed inputs differ. Use a new isolated database.")
        actual = source_snapshot(cursor)
        if signature(actual) != expected_hash:
            raise ValueError("Stored source history differs from its expected signature.")
    return expected_hash, {table: len(rows) for table, rows in actual.items()}


def parse_args(description: str, *, accepts_seed: bool) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--suffix", required=True)
    parser.add_argument("--server", default=r"localhost\SQLEXPRESS")
    if accepts_seed:
        parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()
    if not re.fullmatch(r"WebW15[A-Za-z0-9]{1,9}", args.suffix):
        parser.error("Week 15 requires a WebW15 suffix followed by 1–9 letters or digits.")
    if not args.server or any(char in args.server for char in ";{}\r\n"):
        parser.error("Invalid SQL Server instance.")
    return args


def connect(server: str, suffix: str) -> pyodbc.Connection:
    if not re.fullmatch(r"WebW15[A-Za-z0-9]{1,9}", suffix):
        raise ValueError("A dedicated WebW15 database suffix is required.")
    if not server or any(char in server for char in ";{}\r\n"):
        raise ValueError("Invalid SQL Server instance.")
    data = f"SERVER={server};DATABASE=TokenHubDB_v11_{suffix};"
    return pyodbc.connect(
        "DRIVER={ODBC Driver 18 for SQL Server};"
        + data
        + "Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;",
        autocommit=False,
        timeout=10,
    )


def main() -> None:
    args = parse_args(__doc__ or "", accepts_seed=True)
    with closing(connect(args.server, args.suffix)) as connection, connection:
        input_hash, counts = apply_history(connection, args.seed)
    print(
        json.dumps(
            {
                "run_id": args.suffix,
                "seed": args.seed,
                "algorithm_version": VERSION,
                "input_sha256": input_hash,
                "source_rows": counts,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
