"""The live database was started by an earlier version: its tables must be upgraded without losing a row."""
import os

import pytest
from sqlalchemy import create_engine, inspect, text

from backend.app.core.database import Base
from backend.app.core.migrate import upgrade

URL = os.getenv("TEST_DATABASE_URL")


@pytest.fixture
def engine(tmp_path):
    if not URL:
        yield create_engine(f"sqlite:///{tmp_path}/old.db")
        return
    admin = create_engine(URL, isolation_level="AUTOCOMMIT")
    with admin.connect() as c:
        c.execute(text("DROP DATABASE IF EXISTS migrate_test"))
        c.execute(text("CREATE DATABASE migrate_test"))
    engine = create_engine(admin.url.set(database="migrate_test"))
    yield engine
    engine.dispose()
    with admin.connect() as c:
        c.execute(text("DROP DATABASE migrate_test"))


def test_old_tables_are_upgraded_and_rows_kept(engine):
    pk = "SERIAL PRIMARY KEY" if URL else "INTEGER PRIMARY KEY"
    with engine.begin() as c:
        for sql in (
            f"CREATE TABLE users (id {pk}, email VARCHAR NOT NULL, password_hash VARCHAR NOT NULL, full_name VARCHAR NOT NULL, role VARCHAR NOT NULL)",
            f"CREATE TABLE projects (id {pk}, project_code VARCHAR NOT NULL, name VARCHAR NOT NULL, client VARCHAR NOT NULL, location VARCHAR NOT NULL, start_date VARCHAR NOT NULL, expected_end_date VARCHAR NOT NULL)",
            f"CREATE TABLE documents (id {pk}, project_id INTEGER NOT NULL REFERENCES projects(id), title VARCHAR NOT NULL, file_url VARCHAR NOT NULL)",
            f"CREATE TABLE audit_logs (id {pk}, user_id INTEGER REFERENCES users(id), action VARCHAR NOT NULL, entity VARCHAR NOT NULL, entity_id INTEGER, details TEXT)",
            "INSERT INTO users (email, password_hash, full_name, role) VALUES ('old@example.com', 'x', 'Old Owner', 'admin')",
            "INSERT INTO projects (project_code, name, client, location, start_date, expected_end_date) VALUES ('P1', 'Tower', 'C', 'L', '2026-01-01', '2027-01-01')",
            "INSERT INTO documents (project_id, title, file_url) VALUES (1, 'Plan', 'https://files.example/plan.pdf')",
            "INSERT INTO audit_logs (user_id, action, entity, entity_id) VALUES (1, 'Created', 'project', 1)",
        ):
            c.execute(text(sql))

    Base.metadata.create_all(engine)
    with engine.begin() as c:
        assert upgrade(c, Base.metadata)
    with engine.begin() as c:
        assert upgrade(c, Base.metadata) == []  # a second start changes nothing

    with engine.begin() as c:
        for table in Base.metadata.sorted_tables:
            assert {x.name for x in table.columns} <= {x["name"] for x in inspect(c).get_columns(table.name)}
        assert tuple(c.execute(text("SELECT title, file_url FROM documents")).one()) == ("Plan", "https://files.example/plan.pdf")
        assert c.execute(text("SELECT entity FROM audit_logs")).scalar_one() == "project"
        if URL:
            assert c.execute(text("SELECT project_id FROM documents WHERE project_id = '1' OR project_id = 'a-text-reference'")).scalar_one() == "1"
            c.execute(text("INSERT INTO audit_logs (action, entity_type, entity_id, description) VALUES ('Updated', 'violation', 'V-1', 'x')"))
            assert c.execute(text("SELECT count(*) FROM pg_class WHERE relnamespace = 'public'::regnamespace AND relkind = 'r' AND NOT relrowsecurity")).scalar_one() == 0
