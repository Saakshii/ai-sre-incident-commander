from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def create_db_and_tables() -> None:
    Base.metadata.create_all(bind=engine)
    if settings.database_url.startswith("sqlite"):
        with engine.begin() as connection:
            columns = {
                row[1]
                for row in connection.execute(text("PRAGMA table_info(incidents)"))
            }
            if "related_alert_ids" not in columns:
                connection.execute(
                    text("ALTER TABLE incidents ADD COLUMN related_alert_ids JSON")
                )
                connection.execute(
                    text("UPDATE incidents SET related_alert_ids = '[]' WHERE related_alert_ids IS NULL")
                )
            if "correlation_summary" not in columns:
                connection.execute(
                    text("ALTER TABLE incidents ADD COLUMN correlation_summary TEXT")
                )


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
