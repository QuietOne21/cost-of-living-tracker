"""Phase 5: upsert into PostgreSQL, so running twice never creates duplicates."""
import pandas as pd
from sqlalchemy import MetaData, Table, func, select, text
from sqlalchemy.dialects.postgresql import insert

from etl.config import ROOT


def create_tables(conn):
    conn.exec_driver_sql((ROOT / "sql" / "schema.sql").read_text(encoding="utf-8"))


def upsert(conn, table_name: str, frame: pd.DataFrame) -> int:
    """Insert new rows, update existing ones. Returns how many rows were new."""
    table = Table(table_name, MetaData(), autoload_with=conn)
    keys = [c.name for c in table.primary_key]
    frame = frame[[c.name for c in table.columns if c.name in frame.columns]]
    rows = frame.astype(object).where(frame.notna(), None).to_dict("records")

    count = select(func.count()).select_from(table)
    before = conn.scalar(count)
    statement = insert(table)
    statement = statement.on_conflict_do_update(
        index_elements=keys,
        set_={c: statement.excluded[c] for c in frame.columns if c not in keys},
    )
    for start in range(0, len(rows), 5000):  # small batches keep memory low
        conn.execute(statement, rows[start:start + 5000])
    return conn.scalar(count) - before


def log_run(conn, table_name: str, passed: int, rejected: pd.DataFrame, added: int):
    conn.execute(
        text("INSERT INTO etl_run_log (table_name, rows_passed, rows_rejected, rows_added) "
             "VALUES (:t, :p, :r, :a)"),
        {"t": table_name, "p": passed, "r": len(rejected), "a": added},
    )
    for record in rejected.to_dict("records"):
        reason = record.pop("reason")
        conn.execute(
            text("INSERT INTO rejected_rows (table_name, reason, row_data) VALUES (:t, :r, :d)"),
            {"t": table_name, "r": reason, "d": str(record)},
        )
