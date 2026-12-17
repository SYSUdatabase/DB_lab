"""第 16 周：按套餐回测并预测第 15 周样本窗口的次日销量。"""

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from contextlib import closing
from datetime import date, timedelta
from statistics import mean

import pyodbc
import sklearn
from sklearn.linear_model import LinearRegression

from tools.week15_export import FeatureRow, csv_bytes, read_features, split_rows
from tools.week15_seed import (
    END,
    PRODUCTS,
    ROOT,
    SPLIT,
    START,
    VERSION,
    connect,
    make_calendar,
    parse_args,
    signature,
    source_snapshot,
)

CUT = (SPLIT - START).days
DAYS = (END - START).days
LAST = END - timedelta(days=1)
BASELINE = ROOT / "result/week15/WebW1509102829/manifest.json"
PRODUCT_IDS = {p[0] for p in PRODUCTS}


def recommend(raw: float, stock: int, safety: int) -> tuple[float, int, int]:
    if not math.isfinite(raw) or min(stock, safety) < 0:
        raise ValueError("Invalid prediction or stock")
    predicted = max(0.0, raw)
    rounded = math.ceil(predicted)
    return predicted, rounded, max(0, rounded + safety - stock)


def fit_product(days: list[tuple[date, str]], sales: list[int]) -> tuple[list[float], float]:
    if len(sales) != DAYS or len(days) != DAYS + 1:
        raise ValueError("Expected 90 observations and the next calendar day")
    features: list[list[float]] = []
    for i in range(7, DAYS + 1):
        day, kind = days[i]
        # 星期一为基准。调休单列，普通周末由星期及调休、假期共同区分。
        features.append(
            [
                *(float(day.weekday() == d) for d in range(1, 7)),
                float(kind == "weekend"),
                float(kind == "holiday"),
                float(kind == "adjusted_workday"),
                sales[i - 1],
                sales[i - 7],
                mean(sales[i - 7 : i]),
            ]
        )
    model = LinearRegression()
    model.fit(features[: CUT - 7], sales[7:CUT])
    backtest = model.predict(features[CUT - 7 : -1]).tolist()
    # 评估完成后才用全部已知标签重新拟合次日模型。
    model.fit(features[:-1], sales[7:])
    return backtest, float(model.predict(features[-1:])[0])


def validate(rows: list[FeatureRow]) -> str:
    split_rows(rows, PRODUCT_IDS)
    calendar = dict(make_calendar())
    if any(calendar[day] != kind for day, _, _, kind, _, _ in rows):
        raise ValueError("Historical calendar mismatch")
    digest = hashlib.sha256(csv_bytes(rows)).hexdigest()
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    if digest != baseline["csv_sha256"]["dataset.csv"]:
        raise ValueError("Unexpected Week 15 dataset, check seed 15, anomalies and coverage")
    return digest


def complete(cur: pyodbc.Cursor, run_id: int) -> None:
    cur.execute(
        """
        UPDATE w16.prediction_run SET status='success', finished_at=DATEADD(hour,8,SYSUTCDATETIME())
        OUTPUT inserted.run_id
        WHERE run_id=? AND status='running'
        AND (SELECT COUNT(*) FROM w16.prediction_result WHERE run_id=?)=?
        AND (SELECT COUNT(*) FROM w16.backtest WHERE run_id=?)=?
        """,
        run_id,
        run_id,
        len(PRODUCT_IDS),
        run_id,
        len(PRODUCT_IDS) * (DAYS - CUT),
    )
    if cur.fetchval() != run_id:
        raise ValueError("Incomplete run")


def predict(cur: pyodbc.Cursor, run_id: int) -> None:
    meta = cur.execute(
        """SELECT seed,algorithm_version,day_type,input_sha256
        FROM w15.SeedManifest CROSS JOIN w16.forecast_calendar WHERE forecast_date=?""",
        END,
    ).fetchone()
    if not meta or tuple(meta[:3]) != (15, VERSION, "workday"):
        raise ValueError("Expected Week 15 seed 15 and the 2026-12-09 workday")
    # CSV 只有期初库存。另核对第 15 周冻结源表的完整签名，覆盖最后一天期末库存。
    expected = json.loads(BASELINE.read_text(encoding="utf-8"))["input_sha256"]
    if meta.input_sha256 != expected or signature(source_snapshot(cur)) != expected:
        raise ValueError("Week 15 source signature mismatch")
    rows = read_features(cur)
    digest = validate(rows)
    cur.execute(
        """UPDATE w16.prediction_run SET seed=?,source_version=?,day_type=?,dataset_sha256=?
                 WHERE run_id=?""",
        meta.seed,
        meta.algorithm_version,
        meta.day_type,
        digest,
        run_id,
    )
    inventory = cur.execute(
        """
        WITH stock AS (
            SELECT a.model_provider, SUM(i.quota_close) AS balance
            FROM w15.InventoryDaily i JOIN w15.UpstreamAccount a ON a.account_id=i.account_id
            WHERE i.sales_date=? GROUP BY a.model_provider
        )
        SELECT p.product_id,m.catalog_id,p.model_provider,s.balance,c.required_upstream_tokens
        FROM w15.Products p JOIN w16.product_map m ON p.product_id=m.product_id
        JOIN dbo.Products c ON c.product_id=m.catalog_id AND c.model_provider=p.model_provider
        JOIN stock s ON s.model_provider=p.model_provider ORDER BY p.product_id
    """,
        LAST,
    ).fetchall()
    if {item.product_id for item in inventory} != PRODUCT_IDS:
        raise ValueError("Missing inventory or product mapping")
    counts = Counter(item.model_provider for item in inventory)
    for product, catalog, provider, balance, unit in inventory:
        history = [(day, kind, qty) for day, p, _, kind, _, qty in rows if p == product]
        sales = [qty for _, _, qty in history]
        days = [(day, kind) for day, kind, _ in history] + [(END, meta.day_type)]
        test, raw = fit_product(days, sales)
        allocated = balance // counts[provider]
        stock = allocated // unit
        safety = math.ceil(mean(sales[-7:]) / 2)
        cur.execute(
            """INSERT w16.prediction_result
            (run_id,product_id,catalog_id,provider,provider_close,allocated_tokens,tokens_per_unit,
             current_stock,safety_stock,raw_prediction,predicted_sales,rounded_sales,suggested_restock)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            run_id,
            product,
            catalog,
            provider,
            balance,
            allocated,
            unit,
            stock,
            safety,
            raw,
            *recommend(raw, stock, safety),
        )
        cur.executemany(
            """INSERT w16.backtest
            (run_id,product_id,sales_date,actual,raw_prediction) VALUES (?,?,?,?,?)""",
            [
                (run_id, product, day, qty, pred)
                for (day, _, qty), pred in zip(history[CUT:], test, strict=True)
            ],
        )
    complete(cur, run_id)


def run(db: pyodbc.Connection) -> int:
    cur = db.cursor()
    run_id = cur.execute(
        """INSERT w16.prediction_run
        (forecast_date,train_start,train_end,test_start,model_name,model_version)
        OUTPUT inserted.run_id VALUES (?,?,?,?,?,?)""",
        END,
        START,
        LAST,
        SPLIT,
        "LinearRegression-week16-v1",
        sklearn.__version__,
    ).fetchval()
    db.commit()
    try:
        cur.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE")
        predict(cur, run_id)
        db.commit()
    except Exception as exc:
        db.rollback()
        reason = f"{type(exc).__name__}: {exc}"[:1000]
        db.cursor().execute(
            """UPDATE w16.prediction_run SET status='failed',error_message=?,
            finished_at=DATEADD(hour,8,SYSUTCDATETIME()) WHERE run_id=? AND status='running'""",
            reason,
            run_id,
        )
        db.commit()
        raise
    return run_id


def main() -> None:
    args = parse_args(__doc__ or "", accepts_seed=False)
    with closing(connect(args.server, args.suffix)) as db:
        run_id = run(db)
        print(f"run_id={run_id} forecast_date={END}")
        for row in db.cursor().execute(
            """SELECT product_id,predicted_sales,rounded_sales,
            current_stock,safety_stock,suggested_restock FROM w16.prediction_result
            WHERE run_id=? ORDER BY product_id""",
            run_id,
        ):
            print(
                f"{row.product_id}: predicted={row.predicted_sales:.4f} rounded={row.rounded_sales} "
                f"stock={row.current_stock} safety={row.safety_stock} restock={row.suggested_restock}"
            )


if __name__ == "__main__":
    main()
