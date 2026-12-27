import os
from pathlib import Path

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict

TABLES = Path(__file__).parent.parent / "sql" / "tables.sql"


@pytest.fixture
def conn():
    """A real Postgres with empty tables. The tests delete everything, so only a *_test database is accepted."""
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.fail("Set TEST_DATABASE_URL to a database whose name ends in _test.")
    assert conninfo_to_dict(url)["dbname"].endswith("_test"), "Refusing to wipe a database that isn't *_test"
    with psycopg.connect(url, prepare_threshold=None) as connection:
        connection.execute(TABLES.read_text(encoding="utf-8"))
        connection.execute("TRUNCATE measurements, source_runs")
        connection.commit()
        yield connection
