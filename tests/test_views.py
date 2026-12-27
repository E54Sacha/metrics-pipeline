"""The SQL behind the charts, on a real Postgres."""

from datetime import date, timedelta

from pipeline.models import Measurement
from pipeline.run import run_sources

MONDAY = date(2026, 12, 14)


def after(days):
    return MONDAY + timedelta(days=days)


def save(conn, *found):
    assert run_sources(conn, {"test": lambda: [
        Measurement(source=s, project=p, metric=m, day=d, value=v) for s, p, m, d, v in found]})


def visits(project, first, values):
    return [("github", project, "views", first + timedelta(days=n), v) for n, v in enumerate(values)]


def test_traffic_is_added_up_by_week_starting_on_monday(conn):
    save(conn, *visits("portfolio", after(-1), [5, 1, 0, 0, 0, 0, 0, 2]))
    assert conn.execute("SELECT week, visits, clones, days FROM weekly_traffic ORDER BY week").fetchall() == [
        (after(-7), 5, 0, 1), (MONDAY, 3, 0, 7)]


def test_change_compares_whole_weeks_only(conn):
    # A lonely Sunday, two full weeks, then a week that has just started. The second repo has no visits.
    save(conn, *visits("portfolio", after(-1), [9] + [1] * 7 + [2] * 7 + [1]), *visits("chip8", after(-1), [0] * 16))
    assert conn.execute("SELECT visits, days, visits_change FROM weekly_totals ORDER BY week").fetchall() == [
        (9, 1, None), (7, 7, None), (14, 7, 7), (1, 1, None)]


def test_downloads_per_week_come_from_a_running_total(conn):
    save(conn, *[("modrinth", "puffcap", "downloads_total", day, total) for day, total in [
        (MONDAY, 4), (after(6), 10), (after(9), 25)]])
    # The first week starts from the first total saved: the 4 before it have no known date.
    assert conn.execute("SELECT week, downloads, total FROM weekly_downloads ORDER BY week").fetchall() == [
        (MONDAY, 6, 10), (after(7), 15, 25)]


def test_completion_rate_per_level(conn):
    save(conn,
         ("polarity", "level-1", "new_players", MONDAY, 3), ("polarity", "level-1", "new_players", after(1), 1),
         ("polarity", "level-1", "new_finishers", MONDAY, 3),
         ("polarity", "level-2", "new_players", MONDAY, 0), ("polarity", "level-2", "new_finishers", MONDAY, 0))
    levels = conn.execute("SELECT level, players, finishers, completion_pct FROM polarity_levels ORDER BY level")
    assert levels.fetchall() == [(1, 4, 3, 75), (2, 0, 0, None)]
