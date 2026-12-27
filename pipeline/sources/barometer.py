"""Internship and apprenticeship offers open in France, per day.

Data: "Baromètre des offres d'alternance et de stage" by The First Door, Licence Ouverte 2.0 (credit required).
https://www.data.gouv.fr/datasets/barometre-des-offres-dalternance-et-de-stage-publiees-sur-les-sites-carrieres-des-entreprises
The file holds every day since 2026-12-02, so each run also repairs days that were missed.
"""

import csv
import io

import httpx

from pipeline import web
from pipeline.models import Measurement

URL = "https://thefirstdoor.tech/barometre/donnees.csv"
COLUMNS = {
    "alternances": "apprenticeships",
    "stages": "internships",
    "entreprises_alternance": "apprenticeship_companies",
    "entreprises_stage": "internship_companies",
}


def parse(text: str) -> list[Measurement]:
    reader = csv.DictReader(io.StringIO(text))
    missing = {"jour", *COLUMNS} - set(reader.fieldnames or [])
    if missing:
        raise ValueError(f"The barometer's file changed, missing columns: {', '.join(sorted(missing))}")
    return [
        Measurement(source="barometer", project="france", metric=metric, day=row["jour"], value=row[column])
        for row in reader
        for column, metric in COLUMNS.items()
    ]


def fetch(client: httpx.Client) -> list[Measurement]:
    return parse(web.get(client, URL).content.decode("utf-8-sig"))
