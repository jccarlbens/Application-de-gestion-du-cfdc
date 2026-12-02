import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from app.core.config import settings


def _sqlalchemy_url(url: str) -> str:
    """Neon et Render donnent une adresse `postgresql://` ; SQLAlchemy a
    besoin du nom du pilote (`psycopg`, version 3)."""
    if url.startswith("postgres://"):
        url = "postgresql://" + url.removeprefix("postgres://")
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url.removeprefix("postgresql://")
    return url


# pool_pre_ping : le serveur de test (Render et Neon) s'endort ; une connexion
# restée dans le pool peut être morte au réveil.
engine = create_engine(_sqlalchemy_url(settings.database_url), pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


class SoftDeleted:
    """Une fiche que l'administrateur peut supprimer sans l'effacer (US-023) :
    elle disparaît des lectures, garde qui l'a supprimée, quand et pourquoi, et
    se restaure. Les tables : formations, modules, demandes de formation,
    sessions, participants."""

    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    deleted_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), default=None)
    deletion_reason: Mapped[str | None] = mapped_column(String(2000), default=None)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
