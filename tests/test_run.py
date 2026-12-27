from datetime import date

from pipeline.models import Measurement, NotPublishedYet
from pipeline.run import run_sources


def stars(value, day=date(2026, 12, 27)):
    return Measurement(source="github", project="portfolio", metric="stars", day=day, value=value)


def rows(conn):
    return conn.execute("SELECT project, metric, day, value FROM measurements ORDER BY day").fetchall()


def test_running_twice_never_duplicates(conn):
    sources = {"github": lambda: [stars(1)]}
    assert run_sources(conn, sources)
    assert run_sources(conn, sources)
    assert rows(conn) == [("portfolio", "stars", date(2026, 12, 27), 1)]


def test_a_later_run_corrects_the_number(conn):
    run_sources(conn, {"github": lambda: [stars(1)]})
    run_sources(conn, {"github": lambda: [stars(3)]})
    assert rows(conn)[0][3] == 3


def test_one_broken_source_does_not_stop_the_others(conn):
    def broken():
        raise RuntimeError("site is down")

    assert run_sources(conn, {"broken": broken, "github": lambda: [stars(1)]}) is False
    assert len(rows(conn)) == 1
    log = conn.execute("SELECT source, status, row_count, error FROM source_runs ORDER BY id").fetchall()
    assert log == [("broken", "failed", 0, "RuntimeError: site is down"), ("github", "ok", 1, None)]


def test_a_source_that_fails_while_saving_saves_nothing(conn):
    bad = stars(1).model_copy(update={"value": -5})  # refused by the database
    assert run_sources(conn, {"github": lambda: [stars(1, date(2026, 12, 26)), bad]}) is False
    assert rows(conn) == []


def test_a_source_that_is_not_published_yet_is_not_a_failure(conn):
    def waiting():
        raise NotPublishedYet("under review")

    assert run_sources(conn, {"modrinth": waiting, "github": lambda: [stars(1)]}) is True
    assert conn.execute("SELECT source FROM source_runs").fetchall() == [("github",)]


def test_a_source_that_returns_nothing_is_a_failure(conn):
    assert run_sources(conn, {"github": lambda: []}) is False
