# What I learned building metrics-pipeline

## 2026-12-27

- **Concept:** idempotence: with a primary key on source, project, metric and day, and `ON CONFLICT DO UPDATE`, running the job twice never duplicates a row.
- **Concept:** least privilege: the website's database login can only read, so a leaked password can't damage the data.
- **Bug:** internship offers seemed to double in three days → the barometer had started following about 1,900 more employers → the chart cuts its lines at each date when what is counted changed.
- **Decision:** no Adzuna, because its terms ask for a commercial licence to publish vacancy counts; a source under an open licence (Licence Ouverte 2.0) replaced it.
