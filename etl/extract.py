"""Phase 3: read the raw files exactly as they are. No cleaning here."""
from pathlib import Path

import pandas as pd

from etl.config import RAW


def latest(folder: str, pattern: str) -> Path:
    """Newest file by name, e.g. ...202611 sorts after ...202610."""
    files = sorted((RAW / folder).glob(pattern))
    if not files:
        raise FileNotFoundError(f"No file matching {pattern} in {RAW / folder}")
    return files[-1]


def extract_all() -> dict[str, pd.DataFrame]:
    return {
        "cpi": pd.read_excel(latest("statssa", "*8digit*.xlsx"), dtype=object),
        "urban": pd.read_excel(latest("statssa", "*All_urban*.xlsx"), dtype=object),
        "provinces": pd.read_excel(latest("statssa", "*Provinces*.xlsx"), dtype=object),
        "fuel": pd.read_csv(latest("outlier", "Petrol*.csv")),
        "sarb": pd.read_excel(latest("sarb", "TSReport*.xlsx"), header=None, dtype=object),
    }


if __name__ == "__main__":
    for name, frame in extract_all().items():
        print(f"{name:10} {frame.shape[0]:>5} rows x {frame.shape[1]:>3} columns")
