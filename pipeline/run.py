"""Runs every source and saves what it finds."""

import logging
from collections.abc import Callable
from datetime import datetime, timezone

import psycopg

from pipeline.models import Measurement, NotPublishedYet

log = logging.getLogger("pipeline")

SAVE = """
INSERT INTO measurements (source, project, metric, day, value)
VALUES (%(source)s, %(project)s, %(metric)s, %(day)s, %(value)s)
ON CONFLICT (source, project, metric, day)
DO UPDATE SET value = EXCLUDED.value, collected_at = now()
"""
LOG_RUN = """
INSERT INTO source_runs (source, status, row_count, error, started_at)
VALUES (%s, %s, %s, %s, %s)
"""

Fetch = Callable[[], list[Measurement]]


def run_sources(conn: psycopg.Connection, sources: dict[str, Fetch]) -> bool:
    """Each source is saved in its own transaction: all of its rows or none, whatever happens to the others.
    Returns False if any source failed."""
    all_ok = True
    for name, fetch in sources.items():
        started = datetime.now(timezone.utc)
        try:
            found = fetch()
            if not found:
                raise ValueError("no data")  # an empty answer would otherwise go unnoticed
            with conn.transaction(), conn.cursor() as cursor:
                cursor.executemany(SAVE, [m.model_dump() for m in found])
            result = ("ok", len(found), None)
            log.info("%s: %d rows", name, len(found))
        except NotPublishedYet as reason:
            log.info("%s: skipped, %s", name, reason)
            continue
        except Exception as error:  # a source can break in any way; the others must still run
            all_ok = False
            result = ("failed", 0, f"{type(error).__name__}: {error}"[:500])
            log.exception("%s failed", name)
        with conn.transaction():
            conn.execute(LOG_RUN, (name, *result, started))
    return all_ok
