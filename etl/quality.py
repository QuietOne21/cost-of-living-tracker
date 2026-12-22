"""Phase 6: checks that run after every load and are saved in data_quality_log.

PASS = fine, WARN = look at it but the data is usable, FAIL = something is broken.
"""
from sqlalchemy import text

# table -> its primary key columns
KEYS = {
    "fact_cpi_index": "month, product_code",
    "fact_avg_price": "month, product_code, unit_code, province_code",
    "fact_fuel_price": "month",
    "fact_exchange_rate": "month",
}
MONTHLY = ["fact_cpi_index", "fact_fuel_price", "fact_exchange_rate"]


def check_duplicates(conn):
    for table, key in KEYS.items():
        n = conn.scalar(text(
            f"SELECT count(*) - count(DISTINCT ({key})) FROM {table}"))
        yield table, "no duplicate keys", "PASS" if n == 0 else "FAIL", f"{n} duplicates"


def check_orphans(conn):
    for table in ("fact_cpi_index", "fact_avg_price"):
        n = conn.scalar(text(
            f"SELECT count(*) FROM {table} f "
            "LEFT JOIN dim_product p USING (product_code) WHERE p.product_code IS NULL"))
        yield table, "every product is known", "PASS" if n == 0 else "FAIL", f"{n} unknown products"


def check_month_gaps(conn):
    for table in MONTHLY:
        n = conn.scalar(text(
            f"SELECT count(*) FROM generate_series("
            f"(SELECT min(month) FROM {table}), (SELECT max(month) FROM {table}), "
            f"interval '1 month') m WHERE m::date NOT IN (SELECT month FROM {table})"))
        yield table, "no missing months", "PASS" if n == 0 else "WARN", f"{n} missing months"


def check_price_jumps(conn):
    """Average prices that more than doubled or halved in one month are suspicious."""
    n = conn.scalar(text("""
        SELECT count(*) FROM (
            SELECT price_rand / lag(price_rand) OVER (
                PARTITION BY product_code, unit_code, province_code ORDER BY month) AS ratio
            FROM fact_avg_price) t
        WHERE ratio > 2 OR ratio < 0.5"""))
    yield "fact_avg_price", "no extreme monthly jumps", "PASS" if n == 0 else "WARN", \
        f"{n} prices doubled or halved in a month"


def check_freshness(conn):
    for table in MONTHLY + ["fact_avg_price"]:
        latest = conn.scalar(text(f"SELECT max(month) FROM {table}"))
        yield table, "latest month", "PASS", str(latest)


def run_checks(conn) -> list[tuple]:
    results = []
    for check in (check_duplicates, check_orphans, check_month_gaps,
                  check_price_jumps, check_freshness):
        results.extend(check(conn))
    for table, name, status, detail in results:
        conn.execute(text(
            "INSERT INTO data_quality_log (table_name, check_name, status, detail) "
            "VALUES (:t, :c, :s, :d)"), {"t": table, "c": name, "s": status, "d": detail})
    return results


def summary(conn) -> dict:
    """The numbers for the README and CV: records loaded and validation pass rate."""
    records = sum(conn.scalar(text(f"SELECT count(*) FROM {t}")) for t in KEYS)
    passed, rejected = conn.execute(text(
        "SELECT sum(rows_passed), sum(rows_rejected) FROM etl_run_log")).one()
    return {"records": records,
            "pass_rate": round(100 * passed / (passed + rejected), 2) if passed else None}
