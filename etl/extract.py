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


def source_files() -> dict[str, Path]:
    """The newest raw file of each kind."""
    return {
        "cpi": latest("statssa", "*8digit*.xlsx"),
        "urban": latest("statssa", "*All_urban*.xlsx"),
        "provinces": latest("statssa", "*Provinces*.xlsx"),
        "fuel": latest("outlier", "Petrol*.csv"),
        "sarb": latest("sarb", "TSReport*.xlsx"),
    }


def extract_all(files: dict[str, Path] | None = None) -> dict[str, pd.DataFrame]:
    files = files or source_files()
    return {
        "cpi": pd.read_excel(files["cpi"], dtype=object),
        "urban": pd.read_excel(files["urban"], dtype=object),
        "provinces": pd.read_excel(files["provinces"], dtype=object),
        "fuel": pd.read_csv(files["fuel"]),
        "sarb": pd.read_excel(files["sarb"], header=None, dtype=object),
    }


if __name__ == "__main__":
    for name, frame in extract_all().items():
        print(f"{name:10} {frame.shape[0]:>5} rows x {frame.shape[1]:>3} columns")
