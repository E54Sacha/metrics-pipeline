"""HTTP GET that survives a site's bad moment."""

import time

import httpx

TRIES = 3
WAIT = 5  # seconds before the 2nd try, doubled before the 3rd


def get(client: httpx.Client, url: str, **options) -> httpx.Response:
    """Tries again on network errors, 429 and 5xx. Other errors (401, 404...) won't fix themselves: fail at once."""
    for attempt in range(1, TRIES + 1):
        try:
            response = client.get(url, **options)
            if response.status_code != 429 and response.status_code < 500:
                return response.raise_for_status()
            if attempt == TRIES:
                response.raise_for_status()
        except httpx.TransportError:
            if attempt == TRIES:
                raise
        time.sleep(WAIT * 2 ** (attempt - 1))
    raise AssertionError("unreachable")
