-- What the dashboard reads. Weeks start on Monday (date_trunc's rule), days are UTC.
-- `days` says how much of the week was measured: a week in progress must not be compared with a full one.

DROP VIEW IF EXISTS weekly_totals, weekly_traffic, weekly_downloads, polarity_levels;

-- Visits and clones of each repo, per week.
CREATE VIEW weekly_traffic AS
SELECT date_trunc('week', day)::date                                 AS week,
       project,
       COALESCE(SUM(value) FILTER (WHERE metric = 'views'), 0)::int  AS visits,
       COALESCE(SUM(value) FILTER (WHERE metric = 'clones'), 0)::int AS clones,
       COUNT(DISTINCT day)::int                                      AS days
FROM measurements
WHERE source = 'github' AND metric IN ('views', 'clones')
GROUP BY 1, 2;

-- All repos together, and the change since the week before (only between two full weeks in a row).
CREATE VIEW weekly_totals AS
WITH totals AS (
    SELECT week, SUM(visits)::int AS visits, SUM(clones)::int AS clones, MAX(days) AS days
    FROM weekly_traffic
    GROUP BY week
)
SELECT *,
       CASE WHEN days = 7 AND LAG(days) OVER w = 7 AND LAG(week) OVER w = week - 7
            THEN visits - LAG(visits) OVER w END AS visits_change
FROM totals
WINDOW w AS (ORDER BY week);

-- Modrinth gives a running total: a week's downloads = its last total minus the last total of the week before.
-- The first week starts from the first total saved.
CREATE VIEW weekly_downloads AS
WITH totals AS (
    SELECT project, date_trunc('week', day)::date AS week, MIN(value) AS first_total, MAX(value) AS total
    FROM measurements
    WHERE source = 'modrinth' AND metric = 'downloads_total'
    GROUP BY 1, 2
)
SELECT week, project, (total - COALESCE(LAG(total) OVER w, first_total))::int AS downloads, total::int AS total
FROM totals
WINDOW w AS (PARTITION BY project ORDER BY week);

-- Polarity: different players who tried each level, and the share who finished it (empty when nobody tried).
CREATE VIEW polarity_levels AS
WITH levels AS (
    SELECT split_part(project, '-', 2)::int                                     AS level,
           COALESCE(SUM(value) FILTER (WHERE metric = 'new_players'), 0)::int   AS players,
           COALESCE(SUM(value) FILTER (WHERE metric = 'new_finishers'), 0)::int AS finishers
    FROM measurements
    WHERE source = 'polarity'
    GROUP BY 1
)
SELECT *, ROUND(100.0 * finishers / NULLIF(players, 0))::int AS completion_pct
FROM levels;
