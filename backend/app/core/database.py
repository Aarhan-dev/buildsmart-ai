import os
import threading
import time

from fastapi import Request
from sqlalchemy import create_engine, event
from sqlalchemy.exc import DisconnectionError
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, sessionmaker
from backend.app.core.config import settings

db_url = settings.DATABASE_URL or "sqlite:///backend/buildsmart.db"

# Normalize postgres URL to explicit postgresql+psycopg2 driver
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql+psycopg2://", 1)
elif db_url.startswith("postgresql://") and not db_url.startswith("postgresql+"):
    db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)

if "sqlite" in db_url:
    engine = create_engine(
        db_url,
        connect_args={"check_same_thread": False}
    )
else:
    # Tuned for a small instance talking to the Supabase pooler:
    # - connections idle for a while are tested before use (below): transparently replaces ones the
    #   pooler closed, which is what made the first request after a long idle period fail or stall.
    # - pool_recycle: proactively retire connections before server-side idle timeouts.
    # - connect_timeout: fail fast (and let the client retry) instead of hanging for
    #   minutes when the database is unreachable or still waking up.
    # - modest pool: the free Supabase pooler allows only a limited number of clients.
    engine = create_engine(
        db_url,
        pool_recycle=280,
        pool_size=int(os.getenv("DB_POOL_SIZE", "5")),
        max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "5")),
        pool_timeout=15,
        connect_args={
            "connect_timeout": int(os.getenv("DB_CONNECT_TIMEOUT", "10")),
            "keepalives": 1,
            "keepalives_idle": 60,
        },
    )

REMOTE = engine.dialect.name == "postgresql"
IDLE_BEFORE_TEST = 20  # seconds


@event.listens_for(engine, "checkin")
def _note_use(_, record):
    record.info["used"] = time.monotonic()


@event.listens_for(engine, "checkout")
def _test_if_idle(connection, record, _):
    """Testing on every request would cost a round trip each time, which matters when the database is far away."""
    if REMOTE and time.monotonic() - record.info.get("used", time.monotonic()) > IDLE_BEFORE_TEST:
        try:
            engine.dialect.do_ping(connection)
        except engine.dialect.loaded_dbapi.Error as e:
            raise DisconnectionError() from e  # the pool opens a new connection and tries again


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

_schema_ready = False
_schema_lock = threading.Lock()


def ensure_schema() -> bool:
    """
    Create missing tables and columns once per process (see migrate.py: nothing is deleted).
    Retried lazily so a database that was asleep/unreachable at boot still gets
    new tables (e.g. email_verifications) on the first request that reaches it.
    """
    global _schema_ready
    if _schema_ready:
        return True
    with _schema_lock:
        if _schema_ready:
            return True
        import backend.app.models.models  # noqa: F401  register all tables
        import backend.app.models  # noqa: F401
        from backend.app.core.migrate import upgrade
        with engine.begin() as conn:
            upgrade(conn, Base.metadata)
        from backend.app.services.organisations import adopt_projects
        with SessionLocal() as db:
            adopt_projects(db)
        _schema_ready = True
        return True


REQUEST_CACHE = "request_cache"


def _forget(session, *_):
    if REQUEST_CACHE in session.info:
        session.info[REQUEST_CACHE].clear()


for _name in ("after_flush", "after_commit", "after_rollback"):
    event.listen(Session, _name, _forget)
for _name in ("after_bulk_update", "after_bulk_delete"):
    event.listen(Session, _name, lambda context: _forget(context.session))


def get_db(request: Request):
    if not _schema_ready:
        ensure_schema()  # raises OperationalError -> 503 handler if DB is still down
    db = SessionLocal(info={REQUEST_CACHE: {}})
    try:
        if REMOTE and request.method == "GET":
            # Reads need no transaction: saves the BEGIN and ROLLBACK round trips.
            db.connection(execution_options={"isolation_level": "AUTOCOMMIT"})
        yield db
    finally:
        db.close()
