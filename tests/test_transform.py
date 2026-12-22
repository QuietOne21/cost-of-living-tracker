import pandas as pd

from etl.transform import melt_months, transform_exchange, validate


def test_blank_months_are_dropped():
    wide = pd.DataFrame({"product_code": ["01111201"], "M202601": [10.0],
                         "M202602": [None], "M202603": [""]})
    assert len(melt_months(wide, ["product_code"])) == 1


def test_bad_values_are_rejected():
    frame = pd.DataFrame({"month": [1, 2, 3], "value": ["5", "-1", "abc"]})
    good, rejected = validate(frame, ["month"], "value")
    assert (len(good), len(rejected)) == (1, 2)


def test_repeats_are_dropped_and_clashes_rejected():
    frame = pd.DataFrame({"month": [1, 1, 2, 2], "value": [5, 5, 6, 7]})
    good, rejected = validate(frame, ["month"], "value")
    assert (len(good), len(rejected)) == (1, 2)


def test_sarb_cents_become_rands():
    raw = pd.DataFrame([["Date", "KBP5339M"], ["2026/11", "1696.73"]])
    good, _ = transform_exchange(raw)
    assert round(good["rand_per_usd"].iloc[0], 4) == 16.9673
