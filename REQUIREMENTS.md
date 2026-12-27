# Metrics pipeline: Requirements

> A small program that runs every day, collects numbers about my projects and the French internship market, stores them in Postgres, and shows the trends on a public page of my portfolio.

**Time budget:** 3 days × 5 h/day = 15 h (plan: ≈ 16.5 h, slightly tight) · **Written:** 2026-12-27

## Goal and audience

- **Problem:** the numbers on my portfolio are typed by hand and go stale, and GitHub only keeps 14 days of visit statistics, so my history is lost every day.
- **For whom:** recruiters who look at the dashboard for under a minute; me, to see which projects get attention and how the internship market moves.
- **Why build it:** portfolio piece and learning goal (Project 7 of my plan): ETL, SQL, scheduling, data quality. The story to tell: "It has run every day since the day I started it."

## Must-have (v1)

| # | Feature | Estimate |
|---|---|---|
| 1 | Every day, without me doing anything, the numbers of my public GitHub repos are saved (stars, forks, visits, clones) | 2 h |
| 2 | Every day, three more sources are saved: the internship and apprenticeship barometer, Polarity plays, and Puffcap's Modrinth downloads (starts by itself once the page is approved) | 2.5 h |
| 3 | I can trust the data: running the job twice never duplicates anything, one broken source doesn't stop the others, and I get an email when a run fails | 2 h |
| 4 | A visitor can open a dashboard page on the portfolio (English and French, phone and computer) with 5 charts and the time of the last update | 4 h |
| 5 | The portfolio's cards show live numbers (such as Puffcap downloads and Polarity plays) instead of typed ones | 1 h |
| | Setup (database, two database users, secrets, first run) | 1.5 h |
| | Polish slot (fixes from real use) | 2 h |
| | README, tests in CI, going public | 1.5 h |
| | **Total** | **≈ 16.5 h** / 15 h budget |

If time runs out, cut in this order: must-have 5, then the 5th chart.

### The 5 charts

1. Open internship and apprenticeship offers in France, day by day
2. Companies that publish them, day by day
3. Visits to my GitHub repos per week, by project
4. Polarity: players and completion rate per level
5. Puffcap downloads per week (until it's approved: clones per project)

Every chart says where its data comes from. Small numbers are shown as they are, with the count.

## Nice-to-have (v1.1+)

- **Ask Claude about the data:** a read-only MCP server (`list_tables`, `describe_table`, `run_readonly_query`). More useful after a few weeks of history.
- **Internships by city and technology:** needs individual offers, for example from the La bonne alternance API (an account, and non-profit use only), so its terms must be read first.
- **Site visits:** needs analytics on the portfolio first.
- **`add-data-source` skill:** write it once the 4 sources show what the common pattern is.
- **itch.io views and plays:** needs an itch.io API key.

## Out of scope

Things I'll be tempted to add, but won't in this version:

- Spark, Airflow, Kafka, real-time streaming: far too big for a few hundred rows a day.
- Scraping websites, or any source whose terms don't allow this use. **Adzuna is out** for this reason: its terms ask for a commercial licence to publish figures such as vacancy counts.
- Alerts, user accounts, a custom chart builder.
- Personal data: from Polarity, only daily totals are copied, never the random player ids.
- Private repos: their names and numbers never reach the public page.

## Data sources

| Source | What | Access | Watch out for |
|---|---|---|---|
| GitHub API | Stars, forks; visits and clones per day | A read-only token | Only the last 14 days of visits: a longer outage loses data |
| [Barometer of internship and apprenticeship offers](https://www.data.gouv.fr/datasets/barometre-des-offres-dalternance-et-de-stage-publiees-sur-les-sites-carrieres-des-entreprises) by The First Door, on data.gouv.fr | Open offers and companies, per day, since 2026-12-02 | Free CSV, no key; Licence Ouverte 2.0 (credit required) | Covers the career sites it follows, not the whole market; what it counts changed several times in December 2026 |
| Portfolio API | Polarity runs, turned into daily totals | The existing `RUNS_TOKEN` | The free server can take a minute to wake up |
| Modrinth API | Puffcap downloads | Free, no key | "Not found" until the page is approved: not an error |

## Tech stack

| Part | Choice | Why |
|---|---|---|
| Pipeline | Python 3.12, `httpx`, `pydantic`, `psycopg` | One small module per source: fetch, check, save. Plain SQL, so I learn it |
| Database | Neon Postgres, new project `metrics` | Free, separate from the habit tracker and the game |
| Scheduling | GitHub Actions, once a day | Free, with logs and an email on failure |
| Dashboard | A page of the portfolio (Next.js on Vercel), refreshed every hour | No second site; still works from its last copy if the database is down |
| Charts | SVG drawn in React, no chart library | Light pages, and the same look as the site |
| Security | Two database users: the pipeline can write, the website can only read | If the website leaks its password, nobody can change the data |
| Tests | `pytest` with saved API answers and a real Postgres in CI | Tests don't depend on the internet |

## Day-by-day plan

Each day ends on something you can demo.

### Day 1: Start the clock

> **Summary:** Set up the database and collect the first two sources, then schedule the job. This comes first because every day without it is a day of history lost. **Result:** real rows in the database, and a job that runs by itself every day.

- [x] Neon project `metrics`, with a writing user and a read-only user
- [x] Me: create the read-only GitHub token (Claude opens the page and gives a private box for it)
- [x] Tables: one for the measurements (source, project, metric, day, value; one row per combination), one for the log of each run
- [x] GitHub source and barometer source, with tests; the barometer's past days are loaded too
- [x] Daily schedule on GitHub Actions, and a button to run it by hand
- **Demo at the end of the day:** I press "Run workflow" twice; the numbers are in the database, once.

### Day 2: All sources and the dashboard

> **Summary:** Add the last two sources, make the job robust, and build the public page. **Result:** a dashboard on the live portfolio, which I open on my phone.

- [x] Polarity and Modrinth sources, with tests
- [x] Retries when a site is slow, one failing source doesn't stop the others, failed runs turn red and send an email
- [x] SQL views for the charts (weekly totals, change since last week)
- [x] Dashboard page in English and French, 5 charts, sources credited, time of the last update
- [x] Notes on the internship chart where the barometer changed what it counts
- [ ] Try it on the real targets: my computer and my phone
- **Demo at the end of the day:** the dashboard is online with real data.

### Day 3: Polish and ship

> **Summary:** Fix what real use shows, connect the portfolio's cards to the live numbers, and publish the project. **Result:** the repo is public, with a README, and Project 7 has its card.

- [ ] Fixes and upgrades found by using it for real, added here as I find them
- [ ] Check thefirstdoor.tech/barometre for new counting changes (Crédit Agricole reopening announced for 5 January) and add them to `marketChanges`
- [ ] Live numbers on the portfolio's cards
- [ ] README with a screenshot, the diagram, how to run it and how to add a source
- [ ] Security check (no secret in the history), make the repo public
- [ ] Portfolio card (`/add-project-to-portfolio`), interview questions in `docs/INTERVIEW.md`, `/learning-log`
- **Demo at the end of the day:** a stranger opens the dashboard, then the code.

## Definition of done

Every item must be testable by someone else.

- [ ] The scheduled job has succeeded by itself at least 2 days in a row
- [x] Running the job twice on the same day leaves the same number of rows
- [x] When one source is unavailable, the others are still saved and the run is marked as failed
- [ ] A visitor can open the dashboard on a phone, in English and French, and see 5 charts with their sources and the time of the last update
- [x] The website's database user can't change the data (a write attempt is refused)
- [ ] At least one number on the portfolio's cards updates without a commit
- [ ] Tests pass in CI; README with a screenshot and how to run it
- [ ] The repo is public, with no secret in its history

## Risks

| Risk | What to do if it happens |
|---|---|
| My own numbers are tiny, so charts look empty | The internship charts come first; small numbers are shown honestly, by week |
| The barometer is new (published on 2026-12-22, by one small company) and may stop | My copy of past days stays; the chart shows its last date; look for another open source |
| A drop in the barometer is a counting change, not the market | Mark the publisher's dated changes on the chart |
| GitHub turns off schedules in public repos after 60 days without activity | The page shows the last update; turn it back on with one click, before 14 days of visits are lost |
| The GitHub token expires | It ends on 2027-12-27: note it in the README; the failed run sends an email |
| Neon's or Vercel's free limits are reached | Only daily totals are stored, and the page is refreshed at most once an hour |
