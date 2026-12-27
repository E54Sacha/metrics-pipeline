import httpx
import pytest

from pipeline import web


def client_answering(*codes):
    left = list(codes)
    return httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(left.pop(0), text="hi"))), left


def test_tries_again_when_a_site_has_a_bad_moment(monkeypatch):
    monkeypatch.setattr(web.time, "sleep", lambda seconds: None)
    client, _ = client_answering(503, 502, 200)
    assert web.get(client, "https://example.com").text == "hi"


def test_does_not_insist_when_the_answer_is_no(monkeypatch):
    monkeypatch.setattr(web.time, "sleep", lambda seconds: None)
    client, left = client_answering(401, 200)
    with pytest.raises(httpx.HTTPStatusError):
        web.get(client, "https://example.com")
    assert left == [200]


def test_gives_up_after_three_tries(monkeypatch):
    monkeypatch.setattr(web.time, "sleep", lambda seconds: None)
    client, left = client_answering(503, 503, 503, 200)
    with pytest.raises(httpx.HTTPStatusError):
        web.get(client, "https://example.com")
    assert left == [200]
