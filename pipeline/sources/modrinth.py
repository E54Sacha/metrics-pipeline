"""Downloads of my Minecraft mod, Puffcap. Modrinth only gives the total so far; a SQL view turns it into weeks."""

from datetime import date

import httpx

from pipeline import web
from pipeline.models import Measurement, NotPublishedYet

PROJECT = "puffcap"
URL = f"https://api.modrinth.com/v2/project/{PROJECT}"


def fetch(client: httpx.Client, today: date) -> list[Measurement]:
    try:
        project = web.get(client, URL).json()
    except httpx.HTTPStatusError as error:
        if error.response.status_code == 404:  # Modrinth hides a page until its moderators approve it
            raise NotPublishedYet("Puffcap isn't on Modrinth yet") from error
        raise
    return [
        Measurement(source="modrinth", project=PROJECT, metric=metric, day=today, value=project[field])
        for metric, field in (("downloads_total", "downloads"), ("followers", "followers"))
    ]
