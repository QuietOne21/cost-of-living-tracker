"""Run the whole pipeline: python -m etl.run"""
from sqlalchemy import create_engine

from etl.config import database_url
from etl.extract import extract_all
from etl.load import create_tables, log_run, upsert
from etl.quality import run_checks, summary
from etl.transform import transform_all


def main():
    dims, facts = transform_all(extract_all())
    engine = create_engine(database_url())
    with engine.begin() as conn:  # one transaction: all or nothing
        create_tables(conn)
        for name, frame in dims.items():
            upsert(conn, name, frame)
        for name, (good, rejected) in facts.items():
            added = upsert(conn, name, good)
            log_run(conn, name, len(good), rejected, added)
            print(f"{name:20} passed={len(good):>7} rejected={len(rejected):>4} new={added:>7}")
        print("\nData quality checks:")
        for table, check, status, detail in run_checks(conn):
            print(f"  [{status}] {table:20} {check}: {detail}")
        print("\nFor the CV:", summary(conn))


if __name__ == "__main__":
    main()
