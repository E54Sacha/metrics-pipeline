"""Stars, forks and visits of my public repos.

GitHub only keeps 14 days of visits and clones: saving them every day is what builds a longer history.
"""

from datetime import date

import httpx

from pipeline import web
from pipeline.models import Measurement

API = "https://api.github.com"


def client(token: str) -> httpx.Client:
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    return httpx.Client(base_url=API, headers=headers, timeout=30)


def fetch(github: httpx.Client, owner: str, today: date) -> list[Measurement]:
    found: list[Measurement] = []

    def add(repo: str, metric: str, day: date | str, value: int) -> None:
        found.append(Measurement(source="github", project=repo, metric=metric, day=day, value=value))

    # One page is 100 repos, far more than I have. Private repos must never reach the public dashboard.
    repos = web.get(github, f"/users/{owner}/repos", params={"per_page": 100, "type": "owner"}).json()
    for repo in repos:
        if repo["fork"] or repo["private"]:
            continue
        name = repo["name"]
        add(name, "stars", today, repo["stargazers_count"])
        add(name, "forks", today, repo["forks_count"])
        for kind, visitors in (("views", "view_visitors"), ("clones", "clone_visitors")):
            for entry in web.get(github, f"/repos/{owner}/{name}/traffic/{kind}").json()[kind]:
                day = entry["timestamp"][:10]
                add(name, kind, day, entry["count"])
                add(name, visitors, day, entry["uniques"])
    return found
