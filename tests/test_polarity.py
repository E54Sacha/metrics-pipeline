from datetime import date

import httpx
import pytest

from pipeline.sources import polarity

TODAY = date(2027, 1, 3)
ANA, BO = "a" * 32, "b" * 32


def run(player, level, outcome, day):
    return {"player": player, "level": level, "outcome": outcome, "received_at": f"{day}T12:00:00+00:00"}


def totals(runs):
    return {(m.project, m.metric, m.day.isoformat()): m.value for m in polarity.daily_totals(runs, TODAY) if m.value}


def test_a_player_counts_once_per_level_on_their_first_day():
    assert totals([
        run(ANA, 1, "left", "2027-01-01"),
        run(ANA, 1, "complete", "2027-01-02"),
        run(ANA, 1, "complete", "2027-01-03"),  # playing again doesn't make a new player
        run(BO, 1, "menu", "2027-01-02"),
    ]) == {
        ("level-1", "new_players", "2027-01-01"): 1,
        ("level-1", "new_players", "2027-01-02"): 1,
        ("level-1", "new_finishers", "2027-01-02"): 1,
    }


def test_the_order_of_the_runs_does_not_matter():
    runs = [run(ANA, 2, "complete", "2027-01-02"), run(ANA, 2, "left", "2027-01-01")]
    assert totals(runs) == totals(runs[::-1])


def test_nobody_played_is_a_zero_not_a_failure():
    found = polarity.daily_totals([], TODAY)
    assert {(m.project, m.value, m.day) for m in found} == {(f"level-{n}", 0, TODAY) for n in range(1, 6)}


def test_player_ids_are_never_saved():
    found = polarity.daily_totals([run(ANA, 1, "complete", "2027-01-01")], TODAY)
    assert ANA not in str(found)


def test_reads_every_page_with_the_token():
    pages = {"0": ([run(ANA, 1, "left", "2027-01-01")], 7), "7": ([run(BO, 1, "left", "2027-01-01")], None)}

    def answer(request):
        assert request.headers["authorization"] == "Bearer secret"
        runs, next_after = pages[request.url.params["after"]]
        return httpx.Response(200, json={"runs": runs, "next_after": next_after})

    found = polarity.fetch(httpx.Client(transport=httpx.MockTransport(answer)), "secret", TODAY)
    assert sum(m.value for m in found if m.metric == "new_players") == 2


def test_an_answer_without_runs_is_an_error():
    client = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json={"status": "ok"})))
    with pytest.raises(KeyError):
        polarity.fetch(client, "secret", TODAY)
