import os
import threading
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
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
    # - pool_pre_ping: transparently replaces connections the pooler closed while idle,
    #   which is what made the first request after a long idle period fail or stall.
    # - pool_recycle: proactively retire connections before server-side idle timeouts.
    # - connect_timeout: fail fast (and let the client retry) instead of hanging for
    #   minutes when the database is unreachable or still waking up.
    # - modest pool: the free Supabase pooler allows only a limited number of clients.
    engine = create_engine(
        db_url,
        pool_pre_ping=True,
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
        Base.metadata.create_all(bind=engine)
        with engine.begin() as conn:
            upgrade(conn, Base.metadata)
        _schema_ready = True
        return True


def get_db():
    if not _schema_ready:
        ensure_schema()  # raises OperationalError -> 503 handler if DB is still down
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
