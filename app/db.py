from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import NullPool

from .config import settings

connect_args = {"check_same_thread": False} if settings.is_sqlite else {}

# Postgres here is Neon behind its pooler: let the pooler hold the connections and
# take a fresh one per request, so a long-lived request cannot starve the pool.
engine = create_engine(
    settings.database_url,
    pool_pre_ping=settings.is_sqlite,
    connect_args=connect_args,
    **({} if settings.is_sqlite else {"poolclass": NullPool}),
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
