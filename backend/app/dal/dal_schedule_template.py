"""L'horaire type d'une formation (US-036) : lecture et écriture."""

from __future__ import annotations

import uuid
from datetime import datetime, time

from sqlalchemy import DateTime, ForeignKey, Integer, Time, func, select
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from app.core.exceptions import RecordNotFoundError
from app.dal.dal_audit import AuditPolicy
from app.dal.dal_training import ModuleModel
from app.dal.dal_user import UserModel
from app.dal.database import Base, SessionLocal
from app.entities.ent_schedule_template import EntScheduleTemplateBlock


class ScheduleTemplateBlockModel(Base):
    """Un horaire de l'horaire type, journalisé **sous sa formation**. Il
    disparaît avec sa formation supprimée : les lectures passent par elle."""

    __tablename__ = "schedule_template_blocks"
    __audit__ = AuditPolicy(subject=lambda block: ("trainings", block.training_id))

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    training_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("trainings.id"), index=True)
    day_number: Mapped[int] = mapped_column(Integer)
    starts_at: Mapped[time] = mapped_column(Time)
    ends_at: Mapped[time] = mapped_column(Time)
    module_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("modules.id"), index=True)
    added_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.clock_timestamp())


def _select():
    trainer = (UserModel.first_name + " " + UserModel.last_name + " (" + UserModel.badge + ")").label("trainer")
    return (
        select(ScheduleTemplateBlockModel, ModuleModel.title, trainer)
        .outerjoin(ModuleModel, ModuleModel.id == ScheduleTemplateBlockModel.module_id)
        .outerjoin(UserModel, UserModel.id == ModuleModel.trainer_id)
    )


def _entity(block: ScheduleTemplateBlockModel, module_title, trainer_name) -> EntScheduleTemplateBlock:
    return EntScheduleTemplateBlock(
        id=block.id, training_id=block.training_id, day_number=block.day_number, starts_at=block.starts_at,
        ends_at=block.ends_at, module_id=block.module_id, module_title=module_title, trainer_name=trainer_name,
    )


class DalScheduleTemplate:
    def __init__(self, session_factory: sessionmaker[Session] = SessionLocal) -> None:
        self._sessions = session_factory

    def list(self, training_id: uuid.UUID) -> list[EntScheduleTemplateBlock]:
        with self._sessions() as session:
            rows = session.execute(
                _select().where(ScheduleTemplateBlockModel.training_id == training_id)
                .order_by(ScheduleTemplateBlockModel.day_number, ScheduleTemplateBlockModel.starts_at)
            )
            return [_entity(*row) for row in rows]

    def get(self, block_id: uuid.UUID) -> EntScheduleTemplateBlock:
        with self._sessions() as session:
            row = session.execute(_select().where(ScheduleTemplateBlockModel.id == block_id)).one_or_none()
            if row is None:
                raise RecordNotFoundError("Cet horaire de l'horaire type n'existe pas.")
            return _entity(*row)

    def module_training(self, module_id: uuid.UUID) -> uuid.UUID | None:
        """La formation d'un module non supprimé, ou None."""
        with self._sessions() as session:
            module = session.get(ModuleModel, module_id)
            return None if module is None or module.deleted_at is not None else module.training_id

    def add(
        self, training_id: uuid.UUID, day_number: int, starts_at: time, ends_at: time,
        module_id: uuid.UUID | None, added_by: uuid.UUID,
    ) -> uuid.UUID:
        with self._sessions() as session:
            model = ScheduleTemplateBlockModel(
                training_id=training_id, day_number=day_number, starts_at=starts_at, ends_at=ends_at,
                module_id=module_id, added_by=added_by,
            )
            session.add(model)
            session.commit()
            return model.id

    def update(self, block_id: uuid.UUID, day_number: int, starts_at: time, ends_at: time, module_id: uuid.UUID | None) -> None:
        with self._sessions() as session:
            model = self._model(session, block_id)
            model.day_number, model.starts_at, model.ends_at, model.module_id = day_number, starts_at, ends_at, module_id
            session.commit()

    def delete(self, block_id: uuid.UUID) -> None:
        with self._sessions() as session:
            session.delete(self._model(session, block_id))
            session.commit()

    @staticmethod
    def _model(session: Session, block_id: uuid.UUID) -> ScheduleTemplateBlockModel:
        model = session.get(ScheduleTemplateBlockModel, block_id)
        if model is None:
            raise RecordNotFoundError("Cet horaire de l'horaire type n'existe pas.")
        return model
