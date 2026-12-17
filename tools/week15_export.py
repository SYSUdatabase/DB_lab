"""Export the complete Week 15 feature grid and verify it against source rows."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import subprocess
from collections import Counter, defaultdict
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import TypeAlias

import pyodbc

from tools.week15_seed import (
    END,
    HOLIDAYS,
    ROOT,
    SPLIT,
    START,
    connect,
    parse_args,
    source_snapshot,
)
from tools.week15_seed import signature as source_signature

FeatureRow: TypeAlias = tuple[date, int, str, str, int, int]
COLUMNS = (
    "sales_date",
    "product_id",
    "model_provider",
    "day_type",
    "provider_quota_open",
    "sales_quantity",
)
FEATURE_SQL = ROOT / "sql/week15/feature_dataset.sql"
SOURCE_PATHS = (
    "tools/week15_seed.py",
    "tools/week15_export.py",
    "sql/week15/install.sql",
    "sql/week15/feature_dataset.sql",
    "docs/week15/holidays_2026.csv",
)
SALES_STATUSES = {"paid", "refunded", "partially_refunded"}


def read_features(cursor: pyodbc.Cursor) -> list[FeatureRow]:
    cursor.execute(FEATURE_SQL.read_text(encoding="utf-8"), START, END)
    return [
        (day, product, provider, kind, quota, quantity)
        for day, product, provider, kind, quota, quantity in cursor
    ]


def split_rows(
    rows: list[FeatureRow], products: set[int]
) -> tuple[list[FeatureRow], list[FeatureRow]]:
    expected = [
        (START + timedelta(days=offset), product)
        for offset in range((END - START).days)
        for product in sorted(products)
    ]
    if not products or [(row[0], row[1]) for row in rows] != expected:
        raise ValueError("Dataset must contain one row per product per day, in date/product order.")
    if any(quota is None or quota < 0 or quantity < 0 for _, _, _, _, quota, quantity in rows):
        raise ValueError("Dataset contains missing inventory or negative values.")
    boundary = (SPLIT - START).days * len(products)
    return rows[:boundary], rows[boundary:]


def reconcile_sales(
    source: dict[str, list[tuple[object, ...]]],
) -> tuple[Counter[tuple[date, int]], dict[str, int]]:
    dates: dict[int, tuple[date, str]] = {}
    by_status: Counter[str] = Counter()
    for order, _, paid_at, status in source["Orders"]:
        if isinstance(paid_at, datetime) and START <= paid_at.date() < END:
            dates[int(str(order))] = (paid_at.date(), str(status))
    sales: Counter[tuple[date, int]] = Counter()
    for order, product, quantity in source["OrderDetails"]:
        payment = dates.get(int(str(order)))
        if payment and payment[1] in SALES_STATUSES:
            sales[payment[0], int(str(product))] += int(str(quantity))
            by_status[payment[1]] += int(str(quantity))
    return sales, dict(by_status)


def reconcile_inventory(
    source: dict[str, list[tuple[object, ...]]],
) -> Counter[tuple[date, str]]:
    accounts = dict(source["UpstreamAccount"])
    closing_by_account: dict[object, int] = {}
    openings: Counter[tuple[date, str]] = Counter()
    for day, account, opening, delta, ending in source["InventoryDaily"]:
        if not isinstance(day, date):
            raise ValueError("Invalid inventory date.")
        start = int(str(opening))
        end = int(str(ending))
        if start + int(str(delta)) != end or start != closing_by_account.get(account, start):
            raise ValueError("Inventory balances are inconsistent across days.")
        closing_by_account[account] = end
        openings[day, str(accounts[account])] += start
    if len(source["InventoryDaily"]) != len(source["Calendar"]) * len(accounts):
        raise ValueError("Incomplete daily inventory for one or more upstream accounts.")
    return openings


def verify_features(
    rows: list[FeatureRow],
    source: dict[str, list[tuple[object, ...]]],
) -> dict[str, object]:
    sales, by_status = reconcile_sales(source)
    inventory = reconcile_inventory(source)
    calendar = dict(source["Calendar"])
    providers = {product: provider for product, _, provider in source["Products"]}
    groups: defaultdict[str, list[int]] = defaultdict(list)
    for day, product, provider, kind, quota, quantity in rows:
        expected = (
            providers[product],
            calendar[day],
            inventory.get((day, provider)),
            sales[day, product],
        )
        if (provider, kind, quota, quantity) != expected:
            raise ValueError(f"Source reconciliation differs on {day}, product {product}.")
        groups[kind].append(quantity)
    total = sum(row[5] for row in rows)
    if sum(by_status.values()) != total:
        raise ValueError("Eligible order quantities differ from the dataset total.")
    return {
        "sales_total": total,
        "sales_by_status": by_status,
        "zero_sales_rows": sum(row[5] == 0 for row in rows),
        "day_type_statistics": {
            kind: {
                "dates": sum(value == kind for value in calendar.values()),
                "product_days": len(values),
                "sales_total": sum(values),
                "mean_sales_quantity": round(sum(values) / len(values), 4),
            }
            for kind, values in groups.items()
        },
    }


def csv_bytes(rows: list[FeatureRow]) -> bytes:
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(COLUMNS)
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def save_artifacts(directory: Path, artifacts: dict[str, bytes]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for name, data in artifacts.items():
        path = directory / name
        if path.exists() and path.read_bytes() != data:
            raise FileExistsError(f"Recorded artifact differs: {path}. Use a new RunId.")
    for name, data in artifacts.items():
        path = directory / name
        if not path.exists():
            with path.open("xb") as handle:
                handle.write(data)


def source_provenance() -> dict[str, object]:
    hashes = {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in SOURCE_PATHS}
    # 解压目录可能位于其他仓库内，不能借用上层仓库的 HEAD。
    if not (ROOT / ".git").exists():
        return {"git_base_commit": None, "git_commit": None, "source_sha256": hashes}
    base = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    tracked = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", base, "--", *SOURCE_PATHS],
        cwd=ROOT,
        text=True,
    ).splitlines()
    differences = subprocess.run(
        ["git", "diff", "--quiet", "--no-ext-diff", base, "--", *SOURCE_PATHS],
        cwd=ROOT,
        check=False,
    )
    if differences.returncode not in (0, 1):
        differences.check_returncode()
    committed = set(tracked) == set(SOURCE_PATHS) and differences.returncode == 0
    return {
        "git_base_commit": base,
        "git_commit": base if committed else None,
        "source_sha256": hashes,
    }


def export_files(connection: pyodbc.Connection, server: str, suffix: str) -> dict[str, bytes]:
    with closing(connection.cursor()) as cursor:
        meta = cursor.execute(
            "SELECT seed, algorithm_version, input_sha256 FROM w15.SeedManifest"
        ).fetchone()
        if meta is None:
            raise ValueError("Week 15 source history has not been generated.")
        source = source_snapshot(cursor)
        if source_signature(source) != meta.input_sha256:
            raise ValueError("Input has changed since initial generation.")
        rows = read_features(cursor)
    train, test = split_rows(rows, {int(str(row[0])) for row in source["Products"]})
    quality = verify_features(rows, source)
    quality.update({"dataset_rows": len(rows), "train_rows": len(train), "test_rows": len(test)})
    output = {
        "dataset.csv": csv_bytes(rows),
        "train.csv": csv_bytes(train),
        "test.csv": csv_bytes(test),
    }
    manifest = {
        "run_id": suffix,
        "server": server,
        "database": f"TokenHubDB_v11_{suffix}",
        **source_provenance(),
        "seed": meta.seed,
        "algorithm_version": meta.algorithm_version,
        "window_start_inclusive": START.isoformat(),
        "window_end_exclusive": END.isoformat(),
        "test_start_inclusive": SPLIT.isoformat(),
        "timezone": "Asia/Shanghai",
        "products": source["Products"],
        "source_rows": {k: len(v) for k, v in source.items()},
        "input_sha256": meta.input_sha256,
        "calendar_source_sha256": hashlib.sha256(HOLIDAYS.read_bytes()).hexdigest(),
        "feature_sql_sha256": hashlib.sha256(FEATURE_SQL.read_bytes()).hexdigest(),
        "csv_sha256": {name: hashlib.sha256(data).hexdigest() for name, data in output.items()},
    }
    output["manifest.json"] = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode()
    output["quality.json"] = (json.dumps(quality, indent=2, ensure_ascii=False) + "\n").encode()
    return output


def main() -> None:
    args = parse_args(__doc__ or "", accepts_seed=False)
    with closing(connect(args.server, args.suffix)) as connection:
        artifacts = export_files(connection, args.server, args.suffix)
    directory = ROOT / "result/week15" / args.suffix
    save_artifacts(directory, artifacts)
    print(artifacts["quality.json"].decode().rstrip())
    print(f"Verified export: {directory.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
