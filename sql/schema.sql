CREATE TABLE IF NOT EXISTS dim_product (
    product_code TEXT PRIMARY KEY,
    name         TEXT NOT NULL,
    category     TEXT,
    weight       NUMERIC,
    division     TEXT
);

-- databases created before Phase 9 need the new column
ALTER TABLE dim_product ADD COLUMN IF NOT EXISTS division TEXT;

-- province_code 0 means "all urban areas" (the national average)
CREATE TABLE IF NOT EXISTS dim_province (
    province_code SMALLINT PRIMARY KEY,
    name          TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_cpi_index (
    month        DATE NOT NULL,
    product_code TEXT NOT NULL REFERENCES dim_product,
    index_value  NUMERIC NOT NULL CHECK (index_value > 0),
    PRIMARY KEY (month, product_code)
);

CREATE TABLE IF NOT EXISTS fact_avg_price (
    month         DATE NOT NULL,
    product_code  TEXT NOT NULL REFERENCES dim_product,
    unit_code     TEXT NOT NULL,
    unit_label    TEXT NOT NULL,
    province_code SMALLINT NOT NULL REFERENCES dim_province,
    price_rand    NUMERIC NOT NULL CHECK (price_rand > 0),
    PRIMARY KEY (month, product_code, unit_code, province_code)
);

CREATE TABLE IF NOT EXISTS fact_fuel_price (
    month           DATE PRIMARY KEY,
    pump_price_rand NUMERIC NOT NULL CHECK (pump_price_rand > 0),
    bfp_cents       NUMERIC,
    fuel_tax_cents  NUMERIC,
    raf_cents       NUMERIC,
    crude_oil_usd   NUMERIC
);

CREATE TABLE IF NOT EXISTS fact_exchange_rate (
    month        DATE PRIMARY KEY,
    rand_per_usd NUMERIC NOT NULL CHECK (rand_per_usd > 0)
);

CREATE TABLE IF NOT EXISTS etl_run_log (
    run_id        SERIAL PRIMARY KEY,
    finished_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    table_name    TEXT NOT NULL,
    rows_passed   INTEGER NOT NULL,
    rows_rejected INTEGER NOT NULL,
    rows_added    INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS rejected_rows (
    id         SERIAL PRIMARY KEY,
    logged_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    table_name TEXT NOT NULL,
    reason     TEXT NOT NULL,
    row_data   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS data_quality_log (
    id         SERIAL PRIMARY KEY,
    checked_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    table_name TEXT NOT NULL,
    check_name TEXT NOT NULL,
    status     TEXT NOT NULL CHECK (status IN ('PASS', 'WARN', 'FAIL')),
    detail     TEXT NOT NULL
);

-- remembers which raw files were already loaded, so a scheduled run can skip when nothing is new
CREATE TABLE IF NOT EXISTS source_file_log (
    sha256    TEXT PRIMARY KEY,
    file_name TEXT NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
