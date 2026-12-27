# metrics-pipeline

> A small Python job that runs every day, collects numbers about my projects and the French internship market, stores them in Postgres, and feeds a public dashboard.

**Live dashboard:** [English](https://portfolio-five-khaki-3lwpzpubw8.vercel.app/en/dashboard) · [Français](https://portfolio-five-khaki-3lwpzpubw8.vercel.app/fr/dashboard)

[![The dashboard: internship and apprenticeship offers in France, day by day](docs/dashboard.png)](https://portfolio-five-khaki-3lwpzpubw8.vercel.app/en/dashboard)

[![tests](https://github.com/E54Sacha/metrics-pipeline/actions/workflows/tests.yml/badge.svg)](https://github.com/E54Sacha/metrics-pipeline/actions/workflows/tests.yml)
[![daily](https://github.com/E54Sacha/metrics-pipeline/actions/workflows/daily.yml/badge.svg)](https://github.com/E54Sacha/metrics-pipeline/actions/workflows/daily.yml)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?logo=githubactions&logoColor=white)

## Features

- **Keep a history GitHub deletes:** visits and clones of my public repos are saved every day; GitHub itself only keeps 14 days.
- **Follow the internship market in France:** open internship and apprenticeship offers, and the companies behind them, day by day.
- **See where players give up:** how many people try and finish each level of [Polarity](https://github.com/E54Sacha/polarity-game), my Unity game, as daily totals only.
- **Run it as often as you like:** a second run on the same day corrects the numbers and never duplicates them.
- **Survive a broken source:** the others are still saved, the failure is logged, and the run is marked as failed.

## Architecture

```mermaid
flowchart LR
  G["GitHub API"] --> J
  B["Internship barometer (CSV)"] --> J
  P["Polarity runs (my API)"] --> J
  M["Modrinth API"] --> J
  J["Python job<br/>GitHub Actions, daily"] -->|"writing user"| D[("Neon Postgres<br/>tables + views")]
  D -->|"read-only user"| W["Dashboard<br/>Next.js on Vercel"]
  W --> V["Visitor"]
```

Each source is one small module that fetches its data, checks it, and turns it into the same shape: *source, project, metric, day, value*. Those five columns are the whole data model, so a new source needs no new table. SQL views turn the rows into what the charts need (weekly totals, completion rates). The website connects with a user that can only read, and keeps its last copy when the database is down.

The dashboard's code is in my [portfolio repo](https://github.com/E54Sacha/portfolio/tree/main/web/src/app/%5Blang%5D/dashboard).

## Data sources

| Source | What | Notes |
|---|---|---|
| [GitHub API](https://docs.github.com/en/rest/metrics/traffic) | Stars, forks, visits and clones of my public repos | Many clones come from robots, not readers |
| [Barometer of internship and apprenticeship offers](https://thefirstdoor.tech/barometre), by The First Door ([data.gouv.fr](https://www.data.gouv.fr/datasets/barometre-des-offres-dalternance-et-de-stage-publiees-sur-les-sites-carrieres-des-entreprises)) | Open offers and companies in France, per day | Licence Ouverte 2.0. It covers the career sites it follows, not the whole market |
| My portfolio's API | Polarity players and finishers per level | Daily totals only; the random player ids are never copied |
| [Modrinth API](https://docs.modrinth.com/) | Downloads of [Puffcap](https://github.com/E54Sacha/puffcap-fabric), my Minecraft mod | Skipped until Modrinth has approved the page |

## Run it locally

**Requirements:** Python 3.12+ and a PostgreSQL database (a free [Neon](https://neon.tech) project works).

```bash
git clone https://github.com/E54Sacha/metrics-pipeline.git
cd metrics-pipeline
python -m venv .venv
.venv/Scripts/activate        # macOS / Linux: source .venv/bin/activate
pip install -r requirements-dev.txt

# Create the tables, the views and the two users (their addresses are added to .env)
echo "OWNER_DATABASE_URL=postgresql://owner:password@host/database" > .env
python -m pipeline.setup_db
```

The daily job reads three environment variables:

| Variable | What |
|---|---|
| `DATABASE_URL` | The writing user, from `.env` |
| `GH_STATS_TOKEN` | A fine-grained GitHub token with the repository permission *Administration: read*, needed for visits. Set the account in `OWNER`, in `pipeline/__main__.py` |
| `RUNS_TOKEN` | The key of my game's API. Without it, only that source fails |

```bash
python -m pipeline
```

**Tests:** 27, with saved API answers and a real Postgres. They empty the database they use, so they refuse any whose name doesn't end in `_test`.

```bash
TEST_DATABASE_URL=postgresql://user:password@localhost:5432/metrics_test pytest
```

## Add a source

1. Create `pipeline/sources/<name>.py` with a `fetch` function that returns a list of `Measurement`. Use `web.get`, which tries again when a site has a bad moment.
2. Raise an error when the answer isn't what you expect: a visible failure is better than wrong numbers.
3. Add it to the list in `pipeline/__main__.py`, and test it with a saved answer in `tests/`.

## Project structure

```
pipeline/
  __main__.py      the daily job: the list of sources
  run.py           runs each source in its own transaction and logs the result
  models.py        Measurement, the shape every source is turned into
  web.py           HTTP GET with retries
  sources/         one module per source
  setup_db.py      creates the tables, the views and the two database users
sql/
  tables.sql       measurements, and the log of each run
  views.sql        what the dashboard reads
.github/workflows/ the daily run, and the tests on every push
```

**Good to know:** the GitHub token ends on 2027-12-27. GitHub also turns off schedules in a public repo after 60 days without activity; the dashboard then says the data is late.

## What I learned

- **Idempotence:** with a primary key on source, project, metric and day, and `ON CONFLICT DO UPDATE`, running the job twice gives the same result as running it once.
- **Data can be right and still mislead:** the internship count doubled in three days because the barometer started following about 1,900 more employers. The chart cuts its lines at each change like this instead of showing a boom.
- **Least privilege:** the job can write but not delete, and the website can only read, so a leaked password does limited damage.
- **Read the terms first:** I dropped one job API because its terms ask for a commercial licence to publish vacancy counts, and used open data instead.

## What I'd do differently

- The barometer's changes are copied by hand from its page into the dashboard; a check that warns about any sudden jump would catch the next one sooner.
- A failed run is only visible by email and in the log; the dashboard could show the state of each source.

## License

MIT, see [LICENSE](LICENSE). The barometer's data belongs to The First Door, under the [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/).
