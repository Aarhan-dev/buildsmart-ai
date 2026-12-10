"""
Creates missing tables and brings those made by earlier versions up to what the models need.
Runs once per process. When the database is already current it costs four queries and changes nothing.

It never drops a column, a table or a row. It only:
  - adds columns the models have and the table lacks
  - lets leftover required columns the app no longer fills be empty
  - turns whole numbers into text where the model stores text
  - on Postgres, switches on row level security, so Supabase's public browser key cannot read
    the tables. The API connects as their owner and is not affected.
"""
import logging

from sqlalchemy import String, inspect, text
from sqlalchemy.engine import Connection
from sqlalchemy.types import Integer

log = logging.getLogger("safesite.migrate")
LOCK = 360_360  # one instance at a time


def upgrade(conn: Connection, metadata) -> list[str]:
    postgres = conn.dialect.name == "postgresql"
    if postgres:
        conn.execute(text("SET LOCAL lock_timeout = '10s'"))
        conn.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": LOCK})
    q = conn.dialect.identifier_preparer.quote
    done: list[str] = []
    existing = set(inspect(conn).get_table_names())
    missing = [t for t in metadata.sorted_tables if t.name not in existing]
    if missing:
        metadata.create_all(conn, tables=missing)
        done.append("created " + ", ".join(t.name for t in missing))
    db = inspect(conn)
    columns = {name: cols for (_, name), cols in db.get_multi_columns(filter_names=[t.name for t in metadata.sorted_tables]).items()}

    def run(sql: str):
        conn.execute(text(sql))
        done.append(sql)

    for table in metadata.sorted_tables:
        if table.name not in existing:
            continue
        have, t = {c["name"]: c for c in columns[table.name]}, q(table.name)
        for column in table.columns:
            if column.name not in have:
                run(f"ALTER TABLE {t} ADD COLUMN {q(column.name)} {column.type.compile(conn.dialect)}")
        if not postgres:
            continue  # SQLite cannot alter columns; it is only used for development
        for name, info in have.items():
            column = table.columns.get(name)
            if column is None:
                if not info["nullable"] and info["default"] is None:
                    run(f"ALTER TABLE {t} ALTER COLUMN {q(name)} DROP NOT NULL")
            elif isinstance(column.type, String) and isinstance(info["type"], Integer):
                for key in db.get_foreign_keys(table.name):
                    if name in key["constrained_columns"]:
                        run(f"ALTER TABLE {t} DROP CONSTRAINT {q(key['name'])}")
                run(f"ALTER TABLE {t} ALTER COLUMN {q(name)} TYPE {column.type.compile(conn.dialect)} USING {q(name)}::text")

    if postgres:
        owned = conn.execute(text(
            "SELECT relname FROM pg_class WHERE relnamespace = 'public'::regnamespace AND relkind = 'r' "
            "AND NOT relrowsecurity AND relowner = (SELECT oid FROM pg_roles WHERE rolname = current_user)")).scalars().all()
        for name in sorted(set(owned) & set(metadata.tables)):
            run(f"ALTER TABLE {q(name)} ENABLE ROW LEVEL SECURITY")

    if done:
        log.warning("Database upgraded, %d changes: %s", len(done), "; ".join(done))
    return done
