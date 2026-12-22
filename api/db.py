"""One shared connection pool; each request borrows a connection and returns it."""
from sqlalchemy import create_engine

from etl.config import database_url

engine = create_engine(database_url(), pool_pre_ping=True)


def get_conn():
    with engine.connect() as conn:
        yield conn
