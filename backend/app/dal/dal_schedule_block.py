"""Les horaires des sessions (US-016). Le modèle vit dans `dal_training_session`
(le report d'une session décale ses horaires) ; ici, la lecture et l'écriture."""

from __future__ import annotations

import uuid
from datetime import date, time

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.exceptions import RecordNotFoundError
from app.dal.dal_training import ModuleModel, TrainingModel
from app.dal.dal_training_session import ScheduleBlockModel, TrainingSessionModel
from app.dal.dal_user import UserModel
from app.dal.database import SessionLocal
from app.entities.ent_schedule_block import EntScheduleBlock, EntScheduleConflict, EntTrainerScheduleBlock
from app.entities.ent_training_session import SessionStatus


def _select():
    trainer = (UserModel.first_name + " " + UserModel.last_name + " (" + UserModel.badge + ")").label("trainer")
    return (
        select(ScheduleBlockModel, ModuleModel.title, ModuleModel.trainer_id, trainer)
        .outerjoin(ModuleModel, ModuleModel.id == ScheduleBlockModel.module_id)
        .outerjoin(UserModel, UserModel.id == ModuleModel.trainer_id)
    )


def _entity(block: ScheduleBlockModel, module_title, trainer_id, trainer_name) -> EntScheduleBlock:
    return EntScheduleBlock(
        id=block.id, session_id=block.session_id, day=block.day, starts_at=block.starts_at, ends_at=block.ends_at,
        module_id=block.module_id, module_title=module_title, trainer_id=trainer_id, trainer_name=trainer_name,
    )


class DalScheduleBlock:
    def __init__(self, session_factory: sessionmaker[Session] = SessionLocal) -> None:
        self._sessions = session_factory

    def list(self, session_id: uuid.UUID) -> list[EntScheduleBlock]:
        with self._sessions() as session:
            rows = session.execute(
                _select().where(ScheduleBlockModel.session_id == session_id).order_by(ScheduleBlockModel.day, ScheduleBlockModel.starts_at)
            )
            return [_entity(*row) for row in rows]

    def get(self, block_id: uuid.UUID) -> EntScheduleBlock:
        with self._sessions() as session:
            row = session.execute(_select().where(ScheduleBlockModel.id == block_id)).one_or_none()
            if row is None:
                raise RecordNotFoundError("Cet horaire n'existe pas.")
            return _entity(*row)

    def module_trainer(self, module_id: uuid.UUID) -> tuple[uuid.UUID, uuid.UUID | None] | None:
        """(formation, formateur actuel) d'un module, ou None s'il n'existe pas."""
        with self._sessions() as session:
            module = session.get(ModuleModel, module_id)
            return None if module is None else (module.training_id, module.trainer_id)

    def add(
        self, session_id: uuid.UUID, day: date, starts_at: time, ends_at: time, module_id: uuid.UUID | None, added_by: uuid.UUID
    ) -> uuid.UUID:
        with self._sessions() as session:
            model = ScheduleBlockModel(
                session_id=session_id, day=day, starts_at=starts_at, ends_at=ends_at, module_id=module_id, added_by=added_by
            )
            session.add(model)
            session.commit()
            return model.id

    def update(self, block_id: uuid.UUID, day: date, starts_at: time, ends_at: time, module_id: uuid.UUID | None) -> None:
        with self._sessions() as session:
            model = self._model(session, block_id)
            model.day, model.starts_at, model.ends_at, model.module_id = day, starts_at, ends_at, module_id
            session.commit()

    def delete(self, block_id: uuid.UUID) -> None:
        """Le retrait d'un horaire : le journal en garde le contenu."""
        with self._sessions() as session:
            session.delete(self._model(session, block_id))
            session.commit()

    def conflicts(
        self, session_id: uuid.UUID, trainer_id: uuid.UUID | None, day: date, starts_at: time, ends_at: time,
        exclude: set[uuid.UUID],
    ) -> list[EntScheduleConflict]:
        """Les horaires qui chevauchent celui-ci : du même formateur (formateur
        actuel du module) dans une session non échouée, ou de la même session."""
        with self._sessions() as session:
            query = (
                select(ScheduleBlockModel, TrainingSessionModel, TrainingModel.title, ModuleModel.trainer_id)
                .join(TrainingSessionModel, TrainingSessionModel.id == ScheduleBlockModel.session_id)
                .join(TrainingModel, TrainingModel.id == TrainingSessionModel.training_id)
                .outerjoin(ModuleModel, ModuleModel.id == ScheduleBlockModel.module_id)
                .where(
                    ScheduleBlockModel.day == day,
                    ScheduleBlockModel.starts_at < ends_at,
                    ScheduleBlockModel.ends_at > starts_at,
                    TrainingSessionModel.status != SessionStatus.FAILED.value,
                    # Une session supprimée ne compte plus (US-023).
                    TrainingSessionModel.deleted_at.is_(None),
                )
            )
            found = []
            for block, training_session, title, block_trainer in session.execute(query):
                if block.id in exclude:
                    continue
                same_session = block.session_id == session_id
                same_trainer = trainer_id is not None and block_trainer == trainer_id
                if same_session or same_trainer:
                    found.append(
                        EntScheduleConflict(
                            block_id=block.id, session_id=block.session_id, training_title=title, session_label=training_session.label,
                            day=block.day, starts_at=block.starts_at, ends_at=block.ends_at, same_session=same_session,
                        )
                    )
            return sorted(found, key=lambda c: (c.day, c.starts_at))

    def trainer_blocks(self, trainer_id: uuid.UUID, first: date, last: date) -> list[EntTrainerScheduleBlock]:
        """Les horaires des modules dont ce compte est le formateur actuel, entre
        deux dates, hors sessions échouées (US-017)."""
        with self._sessions() as session:
            rows = session.execute(
                select(ScheduleBlockModel, TrainingModel.title, TrainingSessionModel.label)
                .join(ModuleModel, ModuleModel.id == ScheduleBlockModel.module_id)
                .join(TrainingSessionModel, TrainingSessionModel.id == ScheduleBlockModel.session_id)
                .join(TrainingModel, TrainingModel.id == TrainingSessionModel.training_id)
                .where(
                    ModuleModel.trainer_id == trainer_id,
                    ScheduleBlockModel.day >= first,
                    ScheduleBlockModel.day <= last,
                    TrainingSessionModel.status != SessionStatus.FAILED.value,
                    TrainingSessionModel.deleted_at.is_(None),
                    ModuleModel.deleted_at.is_(None),
                    TrainingModel.deleted_at.is_(None),
                )
                .order_by(ScheduleBlockModel.day, ScheduleBlockModel.starts_at)
            )
            return [
                EntTrainerScheduleBlock(block.id, block.module_id, title, label, block.day, block.starts_at, block.ends_at)
                for block, title, label in rows
            ]

    @staticmethod
    def _model(session: Session, block_id: uuid.UUID) -> ScheduleBlockModel:
        model = session.get(ScheduleBlockModel, block_id)
        if model is None:
            raise RecordNotFoundError("Cet horaire n'existe pas.")
        return model
