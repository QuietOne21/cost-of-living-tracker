import pytest
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)
WHITE_RICE = "01111201"


@pytest.fixture(autouse=True, scope="module")
def need_data():
    """These tests read the real data, so they are skipped on an empty database (for example in CI)."""
    try:
        healthy = client.get("/health").status_code == 200
        empty = client.get("/fuel").json() == []
    except Exception:
        pytest.skip("database not available or tables not created")
    if not healthy or empty:
        pytest.skip("database is empty: run python -m etl.run first")


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_product_search():
    found = client.get("/products", params={"search": "rice"}).json()
    assert any(p["product_code"] == WHITE_RICE for p in found)


def test_prices_are_positive_and_sorted():
    data = client.get("/prices", params={"product_code": WHITE_RICE, "unit_code": "10917"}).json()
    assert len(data) > 100
    months = [row["month"] for row in data]
    assert months == sorted(months)
    assert all(float(row["price_rand"]) > 0 for row in data)


def test_date_filter():
    data = client.get("/prices", params={"product_code": WHITE_RICE, "unit_code": "10917",
                                         "from": "2025-01-01", "to": "2025-06-01"}).json()
    assert [r["month"] for r in data][0] == "2025-01-01"
    assert len(data) == 6


def test_cpi_yoy_matches_the_index_values():
    data = {r["month"]: r for r in client.get("/cpi", params={"product_code": WHITE_RICE}).json()}
    now, then = data["2026-11-01"], data["2025-11-01"]
    expected = round((float(now["index_value"]) / float(then["index_value"]) - 1) * 100, 2)
    assert float(now["yoy_percent"]) == expected


def test_first_fuel_price_in_the_data():
    data = client.get("/fuel", params={"from": "2006-01-01", "to": "2006-01-01"}).json()
    assert float(data[0]["pump_price_rand"]) == 5.49


def test_exchange_rate_is_in_rands_not_cents():
    data = client.get("/exchange-rate", params={"from": "2026-11-01"}).json()
    assert 10 < float(data[0]["rand_per_usd"]) < 30


def test_unknown_product_is_404_and_bad_code_is_422():
    assert client.get("/cpi", params={"product_code": "99999999"}).status_code == 404
    assert client.get("/cpi", params={"product_code": "abc"}).status_code == 422


def test_csv_export():
    r = client.get("/export/fuel.csv")
    assert r.headers["content-type"].startswith("text/csv")
    assert r.text.splitlines()[0] == "month,pump_price_rand,bfp_cents,fuel_tax_cents,raf_cents,crude_oil_usd"
    assert len(r.text.splitlines()) > 250


def test_summary():
    s = client.get("/summary").json()
    assert s["total_records"] > 200000
    assert s["latest_month"]["fact_fuel_price"] >= "2026-12-01"


def test_category_inflation_latest_month():
    rows = client.get("/categories/inflation",
                      params={"from": "2026-11-01", "to": "2026-11-01"}).json()
    assert len(rows) == 14  # 13 divisions + all items
    assert all(r["coverage_percent"] == 100 for r in rows)
    all_items = next(r for r in rows if r["division_code"] == "ALL")
    assert abs(all_items["yoy_percent"] - 5.4) < 0.2  # Stats SA headline CPI, Nov 2026: 5.4%


def test_category_filter_by_division_code():
    rows = client.get("/categories/inflation",
                      params={"division": ["07", "ALL"], "from": "2026-11-01"}).json()
    assert sorted(r["division_code"] for r in rows) == ["07", "ALL"]


def test_category_min_coverage_hides_incomplete_months():
    rows = client.get("/categories/inflation",
                      params={"division": "ALL", "min_coverage": 100}).json()
    assert rows and all(r["coverage_percent"] == 100 for r in rows)
