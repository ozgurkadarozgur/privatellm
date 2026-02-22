from __future__ import annotations

from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from privatellm.config import Settings


class Base(DeclarativeBase):
    pass


def build_database_url(settings: Settings) -> str:
    """Return SQLAlchemy database URL.

    Priority:
    1) settings.database_url (DATABASE_URL)
    2) docker-compose default mysql service
    """

    if settings.database_url:
        return settings.database_url

    # Default used by docker-compose.yml
    # NOTE: inside the python-app container, host should be `mysql`.
    return "mysql+pymysql://privatellm:privatellm@mysql:3306/privatellm"


def create_engine_from_settings(settings: Settings):
    url = build_database_url(settings)
    # pool_pre_ping helps with MySQL restarts.
    return create_engine(url, pool_pre_ping=True)


def create_session_factory(settings: Settings) -> sessionmaker[Session]:
    engine = create_engine_from_settings(settings)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)


@contextmanager
def session_scope(settings: Settings):
    """Provide a transactional scope around a series of operations."""

    SessionLocal = create_session_factory(settings)
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
