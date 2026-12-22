"""Run the whole pipeline: python -m etl.run   (add --force to reload even if nothing is new)"""
import sys

from sqlalchemy import create_engine

from etl.config import database_url
from etl.extract import extract_all, source_files
from etl.load import create_tables, log_run, record_files, unseen_files, upsert
from etl.quality import run_checks, summary
from etl.transform import transform_all


def main(force: bool = False):
    files = source_files()
    engine = create_engine(database_url())
    with engine.begin() as conn:  # one transaction: all or nothing
        create_tables(conn)
        new = unseen_files(conn, files)
        if not new and not force:
            print("No new source files since the last run. Nothing to do.")
            return
        print("New or changed files:", ", ".join(p.name for p in (new or files).values()))

        dims, facts = transform_all(extract_all(files))
        for name, frame in dims.items():
            upsert(conn, name, frame)
        for name, (good, rejected) in facts.items():
            added = upsert(conn, name, good)
            log_run(conn, name, len(good), rejected, added)
            print(f"{name:20} passed={len(good):>7} rejected={len(rejected):>4} new={added:>7}")
        print("\nData quality checks:")
        for table, check, status, detail in run_checks(conn):
            print(f"  [{status}] {table:20} {check}: {detail}")
        print("\nData: ", summary(conn))
        record_files(conn, files)


if __name__ == "__main__":
    main(force="--force" in sys.argv)
