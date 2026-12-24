"""Read a narrow projection of TheLook into a temporary in-memory database."""

import csv
import math
import sqlite3
from contextlib import closing
from datetime import datetime, timezone


def key(value):
    s = str(value).strip()
    if not s.isdecimal():
        raise ValueError("expected a non-negative integer")
    return int(s)


def amount(value):
    x = float(value)
    if not math.isfinite(x) or x <= 0:
        raise ValueError("expected a positive finite amount")
    return x


def label(value):
    if value is None or not str(value).strip():
        raise ValueError("missing required field")
    return str(value).strip()


def timestamp(value):
    s = label(value).replace(" UTC", "+00:00").replace("Z", "+00:00")
    t = datetime.fromisoformat(s)
    if t.tzinfo:
        t = t.astimezone(timezone.utc).replace(tzinfo=None)
    return t.isoformat(sep=" ", timespec="microseconds")


def optional_time(value):
    if value is None or str(value).strip().lower() in {"", "null", "nat"}:
        return None
    return timestamp(value)


REQUIRED = {
    "products": dict(id=key, category=label),
    "inventory_items": dict(id=key, product_id=key, cost=amount),
    "orders": dict(order_id=key, user_id=key, status=label, num_of_item=key, created_at=timestamp),
    "order_items": dict(id=key, order_id=key, user_id=key, product_id=key,
                        inventory_item_id=key, status=label, sale_price=amount,
                        delivered_at=optional_time, returned_at=optional_time),
}
TYPES = {key: "INTEGER", amount: "REAL", label: "TEXT", timestamp: "TEXT", optional_time: "TEXT"}


def load_table(db, name, fields, headers, rows):
    names = [h.strip().lower() for h in headers]
    missing = set(fields) - set(names)
    if missing or len(set(names)) != len(names):
        raise ValueError(f"{name} has duplicate columns or missing {sorted(missing)}")
    indexes = [names.index(column) for column in fields]
    columns = [f"{k} {TYPES[cast]}" for k, cast in fields.items()]
    columns[0] += " PRIMARY KEY"
    if name == "order_items":
        columns.append("UNIQUE(inventory_item_id)")
    if name == "orders":
        columns.append("CHECK(num_of_item > 0)")
    db.execute(f"CREATE TABLE {name} ({', '.join(columns)})")

    def parsed():
        for n, row in enumerate(rows, 1):
            if len(row) != len(names):
                raise ValueError(f"{name} record {n} has a wrong field count")
            try:
                yield tuple(cast(row[ix]) for cast, ix in zip(fields.values(), indexes))
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError(f"{name} record {n} has invalid data ({exc})") from exc

    db.executemany(f"INSERT INTO {name} VALUES ({','.join('?' for _ in fields)})", parsed())
    count = db.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
    if not count:
        raise ValueError(f"{name} is empty")
    return count


def load(db, directory=None, sqlite_path=None):
    def project(available, read):
        schema = {table: cols.copy() for table, cols in REQUIRED.items()}
        if "users" in available:
            schema["users"] = dict(id=key)
        if "distribution_centers" in available:
            schema["distribution_centers"] = dict(id=key)
            schema["inventory_items"]["product_distribution_center_id"] = key
            schema["products"]["distribution_center_id"] = key
        counts = {t: read(t, cols) for t, cols in schema.items()}
        db.execute("CREATE INDEX lines_per_order ON order_items(order_id)")
        return counts

    if directory:
        def read_csv(table, fields):
            with (directory / f"{table}.csv").open(encoding="utf-8-sig", newline="") as f:
                rows = csv.reader(f, strict=True)
                return load_table(db, table, fields, next(rows, []), rows)
        return project({p.stem for p in directory.glob("*.csv")}, read_csv)

    with closing(sqlite3.connect(sqlite_path.resolve().as_uri() + "?mode=ro", uri=True)) as source:
        source.execute("PRAGMA trusted_schema = OFF")
        source.execute("BEGIN")

        def read_sqlite(table, fields):
            rows = source.execute(f"SELECT {', '.join(fields)} FROM {table}")
            return load_table(db, table, fields, [d[0] for d in rows.description], rows)

        return project({r[0].lower() for r in source.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}, read_sqlite)
