"""Le message d'accueil (US-031) : une seule ligne, créée à la première
écriture, journalisée comme toute table."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func, select
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from app.dal.dal_audit import AuditPolicy
from app.dal.dal_user import UserModel
from app.dal.database import Base, SessionLocal
from app.entities.ent_welcome_message import WELCOME_MESSAGE_MAX, EntWelcomeMessage


class WelcomeMessageModel(Base):
    __tablename__ = "welcome_messages"
    __audit__ = AuditPolicy(subject=lambda m: ("welcome_messages", m.id))

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    text: Mapped[str] = mapped_column(String(WELCOME_MESSAGE_MAX))
    updated_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.clock_timestamp())


class DalWelcomeMessage:
    def __init__(self, session_factory: sessionmaker[Session] = SessionLocal) -> None:
        self._sessions = session_factory

    def get(self) -> EntWelcomeMessage | None:
        with self._sessions() as session:
            row = session.execute(
                select(WelcomeMessageModel, UserModel.first_name, UserModel.last_name)
                .join(UserModel, UserModel.id == WelcomeMessageModel.updated_by)
                .order_by(WelcomeMessageModel.updated_at)
                .limit(1)
            ).one_or_none()
            if row is None:
                return None
            model, first_name, last_name = row
            return EntWelcomeMessage(model.id, model.text, model.updated_at, f"{first_name} {last_name}")

    def save(self, text: str, user_id: uuid.UUID, now: datetime) -> EntWelcomeMessage:
        """Écrit le texte dans l'unique ligne, créée s'il n'y en a pas encore."""
        with self._sessions() as session:
            model = session.scalars(select(WelcomeMessageModel).order_by(WelcomeMessageModel.updated_at).limit(1)).first()
            if model is None:
                session.add(WelcomeMessageModel(text=text, updated_by=user_id, updated_at=now))
            else:
                model.text = text
                model.updated_by = user_id
                model.updated_at = now
            session.commit()
        message = self.get()
        assert message is not None
        return message
