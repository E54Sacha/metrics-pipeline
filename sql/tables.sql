-- Every number the pipeline collects, one row per source + project + metric + day.
-- The primary key is what makes the job safe to run twice: the second run updates the row, it can't add another.
CREATE TABLE IF NOT EXISTS measurements (
    source       text             NOT NULL,              -- 'github', 'barometer'...
    project      text             NOT NULL,              -- repo name, or 'france' for the barometer
    metric       text             NOT NULL,              -- 'stars', 'views', 'internships'...
    day          date             NOT NULL,              -- the day the number describes (UTC), not the day it was saved
    value        double precision NOT NULL CHECK (value >= 0),
    collected_at timestamptz      NOT NULL DEFAULT now(),
    PRIMARY KEY (source, project, metric, day)
);

-- What happened each time the job ran, one row per source.
CREATE TABLE IF NOT EXISTS source_runs (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source      text        NOT NULL,
    status      text        NOT NULL CHECK (status IN ('ok', 'failed')),
    row_count   integer     NOT NULL DEFAULT 0,
    error       text,
    started_at  timestamptz NOT NULL,
    finished_at timestamptz NOT NULL DEFAULT now()
);
