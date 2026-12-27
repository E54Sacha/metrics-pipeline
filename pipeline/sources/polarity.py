"""How many people play Polarity, my Unity game, and how many finish each level.

The game sends one run per attempt to my portfolio's API. Only daily totals are kept here, never the random player ids.
A player counts once per level, on the day of their first run: adding up the days gives the number of different players.
"""

from datetime import date, datetime, timezone

import httpx

from pipeline import web
from pipeline.models import Measurement

URL = "https://portfolio-api-1lil.onrender.com/runs"
METRICS = ("new_players", "new_finishers")
LEVELS = range(1, 6)
WAKE_UP = 90  # seconds: the free server falls asleep, and takes up to a minute to answer again


def daily_totals(runs: list[dict], today: date) -> list[Measurement]:
    firsts: dict[tuple[str, int, str], date] = {}  # (metric, level, player) -> first day
    for run in runs:
        day = datetime.fromisoformat(run["received_at"]).astimezone(timezone.utc).date()
        for metric in METRICS if run["outcome"] == "complete" else METRICS[:1]:
            key = (metric, run["level"], run["player"])
            firsts[key] = min(day, firsts.get(key, day))

    # Today's zeros say "the job looked, and nobody new played", which is different from "no data".
    totals = {(metric, level, today): 0 for metric in METRICS for level in LEVELS}
    for (metric, level, _), day in firsts.items():
        totals[metric, level, day] = totals.get((metric, level, day), 0) + 1
    return [
        Measurement(source="polarity", project=f"level-{level}", metric=metric, day=day, value=value)
        for (metric, level, day), value in totals.items()
    ]


def fetch(client: httpx.Client, token: str, today: date) -> list[Measurement]:
    headers = {"Authorization": f"Bearer {token}"}
    runs, after = [], 0
    while after is not None:
        page = web.get(client, URL, params={"after": after}, headers=headers, timeout=WAKE_UP).json()
        runs += page["runs"]
        after = page["next_after"]
    return daily_totals(runs, today)
