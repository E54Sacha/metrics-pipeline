"""The daily job: python -m pipeline"""

import logging
import os
import sys
from datetime import datetime, timezone

import httpx
import psycopg

from pipeline.run import run_sources
from pipeline.sources import barometer, github, modrinth, polarity

OWNER = "E54Sacha"


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    today = datetime.now(timezone.utc).date()
    with (
        httpx.Client(timeout=30, follow_redirects=True) as web_client,
        github.client(os.environ["GH_STATS_TOKEN"]) as github_client,
        # autocommit: each source opens its own transaction. No prepared statements: Neon's pooler shares connections.
        psycopg.connect(os.environ["DATABASE_URL"], autocommit=True, prepare_threshold=None) as conn,
    ):
        ok = run_sources(conn, {
            "github": lambda: github.fetch(github_client, OWNER, today),
            "barometer": lambda: barometer.fetch(web_client),
            "polarity": lambda: polarity.fetch(web_client, os.environ["RUNS_TOKEN"], today),
            "modrinth": lambda: modrinth.fetch(web_client, today),
        })
    return 0 if ok else 1  # a failure turns the GitHub Actions run red, which sends me an email


if __name__ == "__main__":
    sys.exit(main())
