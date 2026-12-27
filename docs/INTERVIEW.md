# Interview practice: metrics-pipeline

10 questions an interviewer could ask about this project, from easier to harder (intern / junior level). Answer out loud first, then open the answer to check. Written 2026-12-27.

**How to use it:** read the question, answer in 30 to 60 seconds as if someone were listening, then click "Answer". If you missed it, reread the file named in the answer.

---

## 1. The big picture (how it works)

What does ETL mean, and where is each letter in your project?

<details><summary>Answer</summary>

**Extract, transform, load.** Extract: each source module downloads its data (an API or a CSV file). Transform: it checks the answer and turns it into the same shape, a `Measurement` with a source, a project, a metric, a day and a value. Load: `run.py` saves the rows in Postgres. A second, smaller transformation happens in SQL: the views turn daily rows into weekly totals for the charts.

Files: `pipeline/sources/`, `pipeline/models.py`, `pipeline/run.py`, `sql/views.sql`.
</details>

## 2. Running it twice (how it works)

What happens if the job runs twice on the same day?

<details><summary>Answer</summary>

The number of rows stays the same. The table's primary key is (source, project, metric, day), so the database refuses a second row for the same fact, and the query says what to do then: `ON CONFLICT ... DO UPDATE` replaces the value. This is called being **idempotent**. It matters because a job can be restarted by hand, or retried after a failure halfway. It also lets a later run correct a number: today's visits aren't final until the day is over.

Files: `sql/tables.sql`, `pipeline/run.py` (`SAVE`), `tests/test_run.py`.
</details>

## 3. One source is down (how it works)

GitHub works but the barometer's site is down. What is saved, and how do you find out?

<details><summary>Answer</summary>

`web.get` first tries 3 times, waiting 5 then 10 seconds, on network errors, 429 and 5xx. If it still fails, `run_sources` catches the error, writes a `failed` row in `source_runs`, and goes on to the next source. Each source is saved in its **own transaction**: all of its rows or none. At the end the program exits with code 1, so the GitHub Actions run turns red, and GitHub emails me about failed runs.

It doesn't try again on a 401 or a 404: those won't fix themselves by waiting.

Files: `pipeline/web.py`, `pipeline/run.py`.
</details>

## 4. One table for everything (why this choice)

Why one generic table instead of one table per source?

<details><summary>Answer</summary>

Every source gives the same kind of fact: a number about something, on a day. With one "long" table, adding a source needs no new table, and the saving code exists once. The cost is that queries are heavier to write (`SUM(value) FILTER (WHERE metric = 'views')`), and the database can't check rules specific to one metric. The views hide the first problem from the website. If one source had many columns of different types, I would give it its own table.

Files: `sql/tables.sql`, `sql/views.sql`.
</details>

## 5. No Airflow (why this choice)

Real data teams use tools like Airflow or Spark. Why didn't you?

<details><summary>Answer</summary>

The job saves about 700 rows in under a minute, once a day, with four independent sources. Airflow is useful when many tasks depend on each other, and needs a server that is always on. Spark is for data that doesn't fit on one machine. A scheduled GitHub Actions run is free, keeps the logs, and has a button to run it by hand. Its limits: it can start late, and GitHub turns off the schedule of a public repo after 60 days without activity.

Files: `.github/workflows/daily.yml`.
</details>

## 6. Two database users (security)

The website and the pipeline use different database users. What does that protect you from?

<details><summary>Answer</summary>

It's **least privilege**: each program can do only what it needs. The website's user has `SELECT` only, so if its password leaks, nobody can change or erase the data. The pipeline's user can insert and update but not delete or drop a table. I tested it: with the website's user, a `DELETE` is refused with `InsufficientPrivilege`. The passwords are random, and stored as secrets in Vercel and GitHub Actions, never in the code.

Files: `pipeline/setup_db.py` (`GRANTS`).
</details>

## 7. Counting players without storing them (data design)

You want the number of different players per level, but you refuse to copy their ids. If you save "players today" each day, why can't you add up the days?

<details><summary>Answer</summary>

Someone who plays on Monday and on Tuesday would be counted twice: counts of distinct people don't add up. So I count each player only on the day of their **first** run on that level (`new_players`), and on the day they first finish it (`new_finishers`). Those numbers can be added: the sum over all days is the number of different players. The ids are only used in memory during the calculation.

The limit: "player" means a browser. The same person on a phone and a computer counts twice.

Files: `pipeline/sources/polarity.py` (`daily_totals`), `sql/views.sql` (`polarity_levels`).
</details>

## 8. The boom that wasn't (data quality)

Your chart shows internship offers going from 3,942 to 8,867 between 24 and 27 December. What happened?

<details><summary>Answer</summary>

Not hiring: the barometer started following about 1,900 more employers on those days, and its publisher says so. The thing being counted changed, so the numbers before and after can't be compared. A normal line would have told a false story with correct data. I cut the lines at each dated change, number the cuts, and explain them under the chart. I noticed it because a doubling over Christmas made no sense, so I looked for the cause before drawing anything.

The limit: I copy those dates by hand. A warning on sudden jumps would be a good next step.

Files: `marketChanges` in the portfolio repo, `web/src/content/dashboard.ts`.
</details>

## 9. Window functions (SQL)

Modrinth only gives the total number of downloads so far. How do you get downloads per week?

<details><summary>Answer</summary>

I save the total every day. The view keeps the highest total of each week, then subtracts the one of the week before with `LAG(total) OVER (PARTITION BY project ORDER BY week)`. `LAG` reads a value from the previous row without joining the table to itself. For the first week there is no previous row, so I subtract the first total saved: downloads from before I started measuring have no known date.

If a week were missing completely, its downloads would be counted in the next week that has data.

Files: `sql/views.sql` (`weekly_downloads`), `tests/test_views.py`.
</details>

## 10. The page and the database (harder)

How does the dashboard stay fast, and what does a visitor see if the database is down?

<details><summary>Answer</summary>

Next.js builds the page as a static file and rebuilds it at most once an hour (**incremental static regeneration**), so visitors never wait for the database. If a rebuild fails, the error is let through on purpose: Next.js then keeps serving the last good copy. I tested it by pointing the site at a database that doesn't exist: the page still showed the last numbers. During a deployment there is no last copy, so there the error is caught and the page says the numbers can't be read; a database problem must not block the whole site.

One trap: the visitor who triggers a rebuild still gets the old copy. So the daily job opens the pages itself after each run.

Files: `web/src/lib/metrics.ts` in the portfolio repo, `.github/workflows/daily.yml`.
</details>
