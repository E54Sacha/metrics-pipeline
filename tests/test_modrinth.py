from datetime import date

import httpx
import pytest

from pipeline.models import NotPublishedYet
from pipeline.sources import modrinth

TODAY = date(2026, 12, 28)


def client(response):
    return httpx.Client(transport=httpx.MockTransport(lambda request: response))


def test_saves_the_downloads_so_far():
    found = modrinth.fetch(client(httpx.Response(200, json={"downloads": 12, "followers": 3})), TODAY)
    assert {(m.project, m.metric, m.day, m.value) for m in found} == {
        ("puffcap", "downloads_total", TODAY, 12), ("puffcap", "followers", TODAY, 3)}


def test_not_approved_yet_is_not_an_error():
    with pytest.raises(NotPublishedYet):
        modrinth.fetch(client(httpx.Response(404)), TODAY)


def test_another_refusal_is_an_error():
    with pytest.raises(httpx.HTTPStatusError):
        modrinth.fetch(client(httpx.Response(410)), TODAY)
