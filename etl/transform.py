"""Phase 4: reshape, clean and validate. Every function returns (good, rejected)."""
import pandas as pd

PROVINCES = {
    0: "All urban areas", 1: "Western Cape", 2: "Eastern Cape", 3: "Northern Cape",
    4: "Free State", 5: "KwaZulu-Natal", 6: "North West", 7: "Gauteng",
    8: "Mpumalanga", 9: "Limpopo",
}


def month_columns(frame: pd.DataFrame) -> list[str]:
    return [c for c in frame.columns if str(c).startswith("M20")]


def melt_months(frame: pd.DataFrame, keep: list[str]) -> pd.DataFrame:
    """One column per month becomes one row per month. Blank cells are dropped."""
    long = frame.melt(id_vars=keep, value_vars=month_columns(frame),
                      var_name="month", value_name="value")
    long = long[long["value"].notna() & (long["value"].astype(str).str.strip() != "")]
    long = long.assign(month=pd.to_datetime(long["month"].str[1:], format="%Y%m").dt.date)
    return long


def validate(frame: pd.DataFrame, key: list[str], value: str):
    """Reject bad values and conflicting duplicates; drop exact repeats."""
    frame = frame.copy()
    frame[value] = pd.to_numeric(frame[value], errors="coerce")
    reason = pd.Series("", index=frame.index)
    reason[~(frame[value] > 0)] = "value is not a positive number"
    if "product_code" in frame:
        reason[~frame["product_code"].str.fullmatch(r"\d{8}")] = "bad product code"

    ok = frame[reason == ""].drop_duplicates(subset=key + [value])
    clash = ok.duplicated(subset=key, keep=False)
    rejected = pd.concat([
        frame[reason != ""].assign(reason=reason[reason != ""]),
        ok[clash].assign(reason="two different values for the same key"),
    ])
    return ok[~clash], rejected


def clean_code(codes: pd.Series) -> pd.Series:
    return codes.astype(str).str.strip().str.zfill(8)


def transform_cpi(raw: pd.DataFrame):
    frame = raw.copy().assign(product_code=clean_code(raw["Eight digit code"]))
    long = melt_months(frame, ["product_code"]).rename(columns={"value": "index_value"})
    return validate(long, ["month", "product_code"], "index_value")


def transform_prices(urban: pd.DataFrame, provinces: pd.DataFrame):
    frames = [urban.copy().assign(Province_code=0), provinces.copy()]
    long = pd.concat([
        melt_months(
            f.assign(product_code=clean_code(f["H03"]),
                     unit_code=f["H07"].astype(str).str.strip(),
                     unit_label=f["H08"].astype(str).str.strip(),
                     province_code=f["Province_code"].astype(int)),
            ["product_code", "unit_code", "unit_label", "province_code"],
        )
        for f in (x.copy() for x in frames)
    ], ignore_index=True).rename(columns={"value": "price_rand"})
    return validate(long, ["month", "product_code", "unit_code", "province_code"], "price_rand")


def transform_fuel(raw: pd.DataFrame):
    frame = pd.DataFrame({
        "month": pd.to_datetime(raw["date"].str.strip()).dt.to_period("M").dt.start_time.dt.date,
        "pump_price_rand": raw["pump_price_rands"],
        "bfp_cents": raw["BFP"],
        "fuel_tax_cents": raw["fuel_tax"],
        "raf_cents": raw["raf"],
        "crude_oil_usd": raw["crude_oil_usd"],
    })
    return validate(frame, ["month"], "pump_price_rand")


def transform_exchange(raw: pd.DataFrame):
    """The SARB export has a title block, then 'YYYY/MM' rows in SA cents per US dollar."""
    data = raw[raw[0].astype(str).str.fullmatch(r"\d{4}/\d{2}")]
    frame = pd.DataFrame({
        "month": pd.to_datetime(data[0], format="%Y/%m").dt.date,
        "rand_per_usd": pd.to_numeric(data[1], errors="coerce") / 100,
    })
    return validate(frame, ["month"], "rand_per_usd")


def build_products(cpi: pd.DataFrame, urban: pd.DataFrame, provinces: pd.DataFrame) -> pd.DataFrame:
    main = pd.DataFrame({
        "product_code": clean_code(cpi["Eight digit code"]),
        "name": cpi["Product name"].str.strip(),
        "category": cpi["GroupDescription"].str.strip(),
        "weight": pd.to_numeric(cpi["Weight"], errors="coerce"),
        "division": cpi["DivisionDescription"].str.strip(),
    })
    # products that only appear in the price files
    extra = pd.concat([urban, provinces])
    extra = pd.DataFrame({"product_code": clean_code(extra["H03"]),
                          "name": extra["H04"].str.strip(), "category": None, "weight": None,
                          "division": None})
    return pd.concat([main, extra]).drop_duplicates("product_code")


def transform_all(raw: dict[str, pd.DataFrame]):
    """Returns (dimension tables, {fact table: (good, rejected)})."""
    dims = {
        "dim_product": build_products(raw["cpi"], raw["urban"], raw["provinces"]),
        "dim_province": pd.DataFrame(list(PROVINCES.items()), columns=["province_code", "name"]),
    }
    facts = {
        "fact_cpi_index": transform_cpi(raw["cpi"]),
        "fact_avg_price": transform_prices(raw["urban"], raw["provinces"]),
        "fact_fuel_price": transform_fuel(raw["fuel"]),
        "fact_exchange_rate": transform_exchange(raw["sarb"]),
    }
    return dims, facts
