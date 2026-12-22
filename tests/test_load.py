import pandas as pd
import pytest
from sqlalchemy import create_engine, text

from etl.config import database_url
from etl.load import upsert


@pytest.fixture
def conn():
    try:
        connection = create_engine(database_url()).connect()
    except Exception:
        pytest.skip("database not available")
    transaction = connection.begin()  # rolled back afterwards, your real data is untouched
    connection.execute(text("CREATE TEMP TABLE test_items (k INT PRIMARY KEY, v TEXT)"))
    yield connection
    transaction.rollback()
    connection.close()


def test_loading_twice_creates_no_duplicates(conn):
    frame = pd.DataFrame({"k": [1, 2], "v": ["A", "B"]})
    assert upsert(conn, "test_items", frame) == 2
    assert upsert(conn, "test_items", frame) == 0
    assert conn.scalar(text("SELECT count(*) FROM test_items")) == 2


def test_changed_value_is_updated_not_duplicated(conn):
    upsert(conn, "test_items", pd.DataFrame({"k": [1], "v": ["A"]}))
    upsert(conn, "test_items", pd.DataFrame({"k": [1], "v": ["Z"]}))
    assert conn.scalar(text("SELECT v FROM test_items")) == "Z"
    assert conn.scalar(text("SELECT count(*) FROM test_items")) == 1


def test_file_hash_changes_when_file_changes(tmp_path):
    from etl.load import file_hash
    f = tmp_path / "a.csv"
    f.write_text("1,2")
    first = file_hash(f)
    assert file_hash(f) == first
    f.write_text("1,3")
    assert file_hash(f) != first
