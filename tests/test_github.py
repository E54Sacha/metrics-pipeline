from datetime import date

import httpx

from pipeline.sources import github

TODAY = date(2026, 12, 27)


def answer(request):
    pages = {
        "/users/E54Sacha/repos": [
            {"name": "portfolio", "fork": False, "private": False, "stargazers_count": 1, "forks_count": 0},
            {"name": "someone-elses", "fork": True, "private": False, "stargazers_count": 90, "forks_count": 9},
            {"name": "secret-idea", "fork": False, "private": True, "stargazers_count": 0, "forks_count": 0},
        ],
        "/repos/E54Sacha/portfolio/traffic/views": {
            "views": [{"timestamp": "2026-12-25T00:00:00Z", "count": 7, "uniques": 3}]},
        "/repos/E54Sacha/portfolio/traffic/clones": {
            "clones": [{"timestamp": "2026-12-25T00:00:00Z", "count": 2, "uniques": 1}]},
    }
    return httpx.Response(200, json=pages[request.url.path])  # any other repo is a KeyError: the test fails


def test_saves_public_repos_only():
    client = httpx.Client(base_url="https://api.github.com", transport=httpx.MockTransport(answer))
    found = {(m.project, m.metric, m.day): m.value for m in github.fetch(client, "E54Sacha", TODAY)}
    day = date(2026, 12, 25)
    assert found == {
        ("portfolio", "stars", TODAY): 1, ("portfolio", "forks", TODAY): 0,
        ("portfolio", "views", day): 7, ("portfolio", "view_visitors", day): 3,
        ("portfolio", "clones", day): 2, ("portfolio", "clone_visitors", day): 1,
    }
