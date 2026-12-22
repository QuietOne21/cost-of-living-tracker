"""Phase 8: read-only HTTP API over the PostgreSQL data.

Run:  uvicorn api.main:app --reload      then open  http://127.0.0.1:8000/docs
"""
import csv
import io
from datetime import date

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from sqlalchemy import text

from api.db import get_conn

app = FastAPI(
    title="SA Cost-of-Living Tracker API",
    description="South African CPI, average shop prices, petrol prices and the rand/dollar rate.",
    version="1.0.0",
)
app.add_middleware(  # lets the React dev server (Phase 9) call this API from the browser
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

ProductCode = Query(pattern=r"^\d{8}$", description="8-digit product code, e.g. 01111201")
Start = Query(None, alias="from", description="First month to include (YYYY-MM-DD)")
End = Query(None, alias="to", description="Last month to include (YYYY-MM-DD)")


def rows(conn, sql: str, **params) -> list[dict]:
    return [dict(r) for r in conn.execute(text(sql), params).mappings()]


def month_filter(column: str, start: date | None, end: date | None, params: dict) -> str:
    """Builds 'AND month >= :start ...' only for the filters that were given."""
    sql = ""
    if start:
        sql += f" AND {column} >= :start"
        params["start"] = start
    if end:
        sql += f" AND {column} <= :end"
        params["end"] = end
    return sql


def require_product(conn, code: str) -> str:
    name = conn.scalar(text("SELECT name FROM dim_product WHERE product_code = :c"), {"c": code})
    if name is None:
        raise HTTPException(404, f"Unknown product code {code}")
    return name


def csv_response(data: list[dict], filename: str) -> Response:
    buffer = io.StringIO()
    if data:
        writer = csv.DictWriter(buffer, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)
    return Response(buffer.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})


# ---------- the queries (shared by the JSON and CSV endpoints) ----------

def price_series(conn, code, province_code, unit_code, start, end):
    require_product(conn, code)
    params = {"code": code, "prov": province_code}
    where = month_filter("f.month", start, end, params)
    if unit_code:
        where += " AND f.unit_code = :unit"
        params["unit"] = unit_code
    return rows(conn, f"""
        SELECT f.month, f.product_code, p.name AS product, f.unit_code, f.unit_label,
               f.province_code, d.name AS province, f.price_rand
        FROM fact_avg_price f
        JOIN dim_product p USING (product_code)
        JOIN dim_province d USING (province_code)
        WHERE f.product_code = :code AND f.province_code = :prov {where}
        ORDER BY f.unit_code, f.month""", **params)


def cpi_series(conn, code, start, end):
    require_product(conn, code)
    params = {"code": code}
    where = month_filter("c.month", start, end, params)
    # year-on-year change: compare with the same product exactly 12 months earlier
    return rows(conn, f"""
        SELECT c.month, c.product_code, p.name AS product, c.index_value,
               round((c.index_value / o.index_value - 1) * 100, 2) AS yoy_percent
        FROM fact_cpi_index c
        JOIN dim_product p USING (product_code)
        LEFT JOIN fact_cpi_index o
               ON o.product_code = c.product_code
              AND o.month = (c.month - interval '12 months')::date
        WHERE c.product_code = :code {where}
        ORDER BY c.month""", **params)


def category_inflation(conn, divisions, start, end, min_coverage):
    """Approximate inflation per COICOP division (plus all items).

    Index = weighted average of the product indices (Dec 2024 expenditure weights).
    A month is only reported when the products that have data cover at least
    `min_coverage` % of the division's weight, so the basket does not shrink silently.
    """
    params = {"minc": min_coverage}
    where = month_filter("a.month", start, end, params)
    if divisions:
        where += " AND a.division_code = ANY(:codes)"
        params["codes"] = divisions
    return rows(conn, f"""
        WITH base AS (
            SELECT left(p.product_code, 2) AS division_code, p.division, c.month,
                   p.weight, c.index_value
            FROM fact_cpi_index c JOIN dim_product p USING (product_code)
            WHERE p.weight > 0),
        grouped AS (
            SELECT division_code, division, month,
                   sum(weight * index_value) AS wsum, sum(weight) AS present
            FROM base GROUP BY division_code, division, month
            UNION ALL
            SELECT 'ALL', 'All items (approximate)', month,
                   sum(weight * index_value), sum(weight)
            FROM base GROUP BY month),
        totals AS (
            SELECT left(product_code, 2) AS division_code, sum(weight) AS total
            FROM dim_product WHERE weight > 0 GROUP BY 1
            UNION ALL SELECT 'ALL', sum(weight) FROM dim_product WHERE weight > 0),
        idx AS (
            SELECT g.division_code, g.division, g.month, g.wsum / g.present AS value,
                   100 * g.present / t.total AS coverage, t.total
            FROM grouped g JOIN totals t USING (division_code)
            WHERE 100 * g.present / t.total >= :minc)
        SELECT a.month, a.division_code, a.division,
               round(a.value, 2) AS index_value,
               round((a.value / o.value - 1) * 100, 2) AS yoy_percent,
               round(a.coverage, 1) AS coverage_percent,
               round(a.total, 1) AS weight_percent
        FROM idx a
        LEFT JOIN idx o ON o.division_code = a.division_code
                       AND o.month = (a.month - interval '12 months')::date
        WHERE true {where}
        ORDER BY a.division_code, a.month""", **params)


def fuel_series(conn, start, end):
    params = {}
    where = month_filter("month", start, end, params)
    return rows(conn, f"""
        SELECT month, pump_price_rand, bfp_cents, fuel_tax_cents, raf_cents, crude_oil_usd
        FROM fact_fuel_price WHERE true {where} ORDER BY month""", **params)


def exchange_series(conn, start, end):
    params = {}
    where = month_filter("month", start, end, params)
    return rows(conn, f"""
        SELECT month, rand_per_usd FROM fact_exchange_rate WHERE true {where}
        ORDER BY month""", **params)


# ---------- endpoints ----------

@app.get("/health", tags=["meta"])
def health(conn=Depends(get_conn)):
    conn.scalar(text("SELECT 1"))
    return {"status": "ok"}


@app.get("/summary", tags=["meta"])
def summary(conn=Depends(get_conn)):
    """Everything a dashboard header needs: how fresh the data is and how healthy."""
    latest = {t: conn.scalar(text(f"SELECT max(month) FROM {t}"))
              for t in ("fact_cpi_index", "fact_avg_price", "fact_fuel_price", "fact_exchange_rate")}
    records = sum(conn.scalar(text(f"SELECT count(*) FROM {t}")) for t in latest)
    checks = rows(conn, """SELECT status, count(*) AS n FROM data_quality_log
                           WHERE checked_at = (SELECT max(checked_at) FROM data_quality_log)
                           GROUP BY status""")
    return {
        "latest_month": latest,
        "total_records": records,
        "last_pipeline_run": conn.scalar(text("SELECT max(finished_at) FROM etl_run_log")),
        "latest_quality_checks": {r["status"]: r["n"] for r in checks},
    }


@app.get("/data-quality", tags=["meta"])
def data_quality(conn=Depends(get_conn)):
    """Results of the most recent set of quality checks."""
    return rows(conn, """SELECT table_name, check_name, status, detail, checked_at
                         FROM data_quality_log
                         WHERE checked_at = (SELECT max(checked_at) FROM data_quality_log)
                         ORDER BY id""")


@app.get("/categories", tags=["lookups"])
def categories(conn=Depends(get_conn)):
    return [r["category"] for r in rows(
        conn, "SELECT DISTINCT category FROM dim_product WHERE category IS NOT NULL ORDER BY 1")]


@app.get("/provinces", tags=["lookups"])
def provinces(conn=Depends(get_conn)):
    return rows(conn, "SELECT province_code, name FROM dim_province ORDER BY province_code")


@app.get("/products", tags=["lookups"])
def products(search: str | None = Query(None, min_length=2, description="Part of the product name"),
             category: str | None = None,
             limit: int = Query(500, ge=1, le=1000),
             conn=Depends(get_conn)):
    params: dict = {"limit": limit}
    where = ""
    if search:
        where += " AND p.name ILIKE :search"
        params["search"] = f"%{search}%"
    if category:
        where += " AND p.category = :category"
        params["category"] = category
    return rows(conn, f"""
        SELECT p.product_code, p.name, p.category, p.weight,
               EXISTS (SELECT 1 FROM fact_cpi_index c WHERE c.product_code = p.product_code) AS has_cpi,
               EXISTS (SELECT 1 FROM fact_avg_price a WHERE a.product_code = p.product_code) AS has_prices
        FROM dim_product p WHERE true {where} ORDER BY p.name LIMIT :limit""", **params)


@app.get("/prices", tags=["data"])
def prices(product_code: str = ProductCode,
           province_code: int = Query(0, ge=0, le=9, description="0 = all urban areas, 1-9 = province"),
           unit_code: str | None = Query(None, description="Pack size code, e.g. 10917 = 1 kg"),
           start: date | None = Start, end: date | None = End, conn=Depends(get_conn)):
    """Average shop price in rand, month by month. A product can have several pack sizes."""
    return price_series(conn, product_code, province_code, unit_code, start, end)


@app.get("/cpi", tags=["data"])
def cpi(product_code: str = ProductCode, start: date | None = Start, end: date | None = End,
        conn=Depends(get_conn)):
    """CPI index (Dec 2024 = 100) and year-on-year change for one product."""
    return cpi_series(conn, product_code, start, end)


@app.get("/categories/inflation", tags=["data"])
def categories_inflation(division: list[str] | None = Query(None, description="Division codes 01-13, or ALL. Repeat to ask for several. Omit for all."),
                         start: date | None = Start, end: date | None = End,
                         min_coverage: float = Query(70, ge=0, le=100, description="Minimum % of the division's weight that must have data"),
                         conn=Depends(get_conn)):
    """Approximate CPI index and year-on-year inflation by category (COICOP division).

    This is calculated here from the product indices. It is not an official Stats SA figure.
    Before Dec 2024 only part of the basket has history (about 72% in 2008, 88% by 2022), so
    those months cover fewer products: check `coverage_percent`. From Dec 2024 it is 100%.
    """
    return category_inflation(conn, division, start, end, min_coverage)


@app.get("/fuel", tags=["data"])
def fuel(start: date | None = Start, end: date | None = End, conn=Depends(get_conn)):
    """Petrol (95, inland) pump price in rand and its main components."""
    return fuel_series(conn, start, end)


@app.get("/exchange-rate", tags=["data"])
def exchange_rate(start: date | None = Start, end: date | None = End, conn=Depends(get_conn)):
    """Rand per US dollar (SARB)."""
    return exchange_series(conn, start, end)


@app.get("/export/prices.csv", tags=["export"])
def export_prices(product_code: str = ProductCode, province_code: int = Query(0, ge=0, le=9),
                  unit_code: str | None = None, start: date | None = Start, end: date | None = End,
                  conn=Depends(get_conn)):
    return csv_response(price_series(conn, product_code, province_code, unit_code, start, end),
                        f"prices_{product_code}.csv")


@app.get("/export/cpi.csv", tags=["export"])
def export_cpi(product_code: str = ProductCode, start: date | None = Start, end: date | None = End,
               conn=Depends(get_conn)):
    return csv_response(cpi_series(conn, product_code, start, end), f"cpi_{product_code}.csv")


@app.get("/export/fuel.csv", tags=["export"])
def export_fuel(start: date | None = Start, end: date | None = End, conn=Depends(get_conn)):
    return csv_response(fuel_series(conn, start, end), "fuel_prices.csv")


@app.get("/export/exchange-rate.csv", tags=["export"])
def export_exchange(start: date | None = Start, end: date | None = End, conn=Depends(get_conn)):
    return csv_response(exchange_series(conn, start, end), "exchange_rate.csv")


@app.get("/export/category-inflation.csv", tags=["export"])
def export_category_inflation(division: list[str] | None = Query(None),
                              start: date | None = Start, end: date | None = End,
                              min_coverage: float = Query(70, ge=0, le=100),
                              conn=Depends(get_conn)):
    return csv_response(category_inflation(conn, division, start, end, min_coverage),
                        "category_inflation.csv")
