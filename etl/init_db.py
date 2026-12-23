"""Create the tables in an empty database:  python -m etl.init_db"""
from sqlalchemy import create_engine

from etl.config import database_url
from etl.load import create_tables


def main():
    with create_engine(database_url()).begin() as conn:
        create_tables(conn)
    print("Tables are ready.")


if __name__ == "__main__":
    main()
