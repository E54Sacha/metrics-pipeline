"""Creates the tables and the two database users. Run once, by hand, as the database's owner:

    python -m pipeline.setup_db

Reads OWNER_DATABASE_URL from .env and writes there the addresses of the two users it creates:
DATABASE_URL (the pipeline: can add and correct numbers) and READ_DATABASE_URL (the website: can only read).
Running it again gives both users new passwords.
"""

import secrets
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import psycopg
from psycopg import sql

ROOT = Path(__file__).parent.parent
ENV = ROOT / ".env"

GRANTS = {
    "metrics_writer": "GRANT SELECT, INSERT, UPDATE ON measurements, source_runs TO {}",
    "metrics_reader": "GRANT SELECT ON measurements, source_runs TO {}",
}
VARIABLES = {"metrics_writer": "DATABASE_URL", "metrics_reader": "READ_DATABASE_URL"}


def main() -> None:
    env = dict(line.split("=", 1) for line in ENV.read_text(encoding="utf-8").splitlines() if "=" in line)
    owner = urlsplit(env["OWNER_DATABASE_URL"])
    with psycopg.connect(env["OWNER_DATABASE_URL"], prepare_threshold=None) as conn:
        conn.execute((ROOT / "sql" / "tables.sql").read_text(encoding="utf-8"))
        for user, grant in GRANTS.items():
            name, password = sql.Identifier(user), secrets.token_urlsafe(32)
            exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (user,)).fetchone()
            verb = sql.SQL("ALTER" if exists else "CREATE")
            conn.execute(sql.SQL("{} ROLE {} LOGIN PASSWORD {}").format(verb, name, sql.Literal(password)))
            conn.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(name))
            conn.execute(sql.SQL(grant).format(name))
            address = owner.netloc.rsplit("@", 1)[1]
            env[VARIABLES[user]] = urlunsplit(owner._replace(netloc=f"{user}:{password}@{address}"))
        conn.execute("ALTER ROLE metrics_reader SET statement_timeout = '10s'")
    ENV.write_text("".join(f"{key}={value}\n" for key, value in env.items()), encoding="utf-8")
    print("Tables and users are ready; .env has both addresses.")


if __name__ == "__main__":
    main()
