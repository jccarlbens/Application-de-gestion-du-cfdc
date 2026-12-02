"""Les créneaux des sessions (US-016). Le modèle vit dans `dal_training_session`
(le report d'une session décale ses créneaux) ; ici, la lecture et l'écriture."""

from __future__ import annotations

import uuid
from datetime import date, time

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.exceptions import RecordNotFoundError
from app.dal.dal_training import ModuleModel, TrainingModel
from app.dal.dal_training_session import SessionSlotModel, TrainingSessionModel
from app.dal.dal_user import UserModel
from app.dal.database import SessionLocal
from app.entities.ent_session_slot import EntSessionSlot, EntSlotConflict, EntTrainerSlot
from app.entities.ent_training_session import SessionStatus


def _select():
    trainer = (UserModel.first_name + " " + UserModel.last_name + " (" + UserModel.badge + ")").label("trainer")
    return (
        select(SessionSlotModel, ModuleModel.title, ModuleModel.trainer_id, trainer)
        .outerjoin(ModuleModel, ModuleModel.id == SessionSlotModel.module_id)
        .outerjoin(UserModel, UserModel.id == ModuleModel.trainer_id)
    )


def _entity(slot: SessionSlotModel, module_title, trainer_id, trainer_name) -> EntSessionSlot:
    return EntSessionSlot(
        id=slot.id, session_id=slot.session_id, day=slot.day, starts_at=slot.starts_at, ends_at=slot.ends_at,
        module_id=slot.module_id, module_title=module_title, trainer_id=trainer_id, trainer_name=trainer_name,
    )


class DalSessionSlot:
    def __init__(self, session_factory: sessionmaker[Session] = SessionLocal) -> None:
        self._sessions = session_factory

    def list(self, session_id: uuid.UUID) -> list[EntSessionSlot]:
        with self._sessions() as session:
            rows = session.execute(
                _select().where(SessionSlotModel.session_id == session_id).order_by(SessionSlotModel.day, SessionSlotModel.starts_at)
            )
            return [_entity(*row) for row in rows]

    def get(self, slot_id: uuid.UUID) -> EntSessionSlot:
        with self._sessions() as session:
            row = session.execute(_select().where(SessionSlotModel.id == slot_id)).one_or_none()
            if row is None:
                raise RecordNotFoundError("Ce créneau n'existe pas.")
            return _entity(*row)

    def module_trainer(self, module_id: uuid.UUID) -> tuple[uuid.UUID, uuid.UUID | None] | None:
        """(formation, formateur actuel) d'un module, ou None s'il n'existe pas."""
        with self._sessions() as session:
            module = session.get(ModuleModel, module_id)
            return None if module is None else (module.training_id, module.trainer_id)

    def add_many(self, session_id: uuid.UUID, slots: list[tuple[date, time, time, uuid.UUID | None]], added_by: uuid.UUID) -> list[uuid.UUID]:
        """Tous les créneaux d'une répétition, ou aucun (une seule transaction)."""
        with self._sessions() as session:
            models = []
            # Un par un, dans l'ordre des dates : le journal les raconte dans cet
            # ordre (dans un seul enregistrement, il trierait par identifiant).
            for d, s, e, m in sorted(slots, key=lambda slot: (slot[0], slot[1])):
                model = SessionSlotModel(session_id=session_id, day=d, starts_at=s, ends_at=e, module_id=m, added_by=added_by)
                session.add(model)
                session.flush()
                models.append(model)
            session.commit()
            return [m.id for m in models]

    def update(self, slot_id: uuid.UUID, day: date, starts_at: time, ends_at: time, module_id: uuid.UUID | None) -> None:
        with self._sessions() as session:
            model = self._model(session, slot_id)
            model.day, model.starts_at, model.ends_at, model.module_id = day, starts_at, ends_at, module_id
            session.commit()

    def delete(self, slot_id: uuid.UUID) -> None:
        """Le retrait d'un créneau (administrateur) : le journal en garde le contenu."""
        with self._sessions() as session:
            session.delete(self._model(session, slot_id))
            session.commit()

    def conflicts(
        self, session_id: uuid.UUID, trainer_id: uuid.UUID | None, day: date, starts_at: time, ends_at: time,
        exclude: set[uuid.UUID],
    ) -> list[EntSlotConflict]:
        """Les créneaux qui chevauchent celui-ci : du même formateur (formateur
        actuel du module) dans une session non annulée, ou de la même session."""
        with self._sessions() as session:
            query = (
                select(SessionSlotModel, TrainingSessionModel, TrainingModel.title, ModuleModel.trainer_id)
                .join(TrainingSessionModel, TrainingSessionModel.id == SessionSlotModel.session_id)
                .join(TrainingModel, TrainingModel.id == TrainingSessionModel.training_id)
                .outerjoin(ModuleModel, ModuleModel.id == SessionSlotModel.module_id)
                .where(
                    SessionSlotModel.day == day,
                    SessionSlotModel.starts_at < ends_at,
                    SessionSlotModel.ends_at > starts_at,
                    TrainingSessionModel.status != SessionStatus.CANCELLED.value,
                    # Une session supprimée ne compte plus (US-023).
                    TrainingSessionModel.deleted_at.is_(None),
                )
            )
            found = []
            for slot, training_session, title, slot_trainer in session.execute(query):
                if slot.id in exclude:
                    continue
                same_session = slot.session_id == session_id
                same_trainer = trainer_id is not None and slot_trainer == trainer_id
                if same_session or same_trainer:
                    found.append(
                        EntSlotConflict(
                            slot_id=slot.id, session_id=slot.session_id, training_title=title, session_label=training_session.label,
                            day=slot.day, starts_at=slot.starts_at, ends_at=slot.ends_at, same_session=same_session,
                        )
                    )
            return sorted(found, key=lambda c: (c.day, c.starts_at))

    def trainer_slots(self, trainer_id: uuid.UUID, first: date, last: date) -> list[EntTrainerSlot]:
        """Les créneaux des modules dont ce compte est le formateur actuel, entre
        deux dates, hors sessions annulées (US-017)."""
        with self._sessions() as session:
            rows = session.execute(
                select(SessionSlotModel, TrainingModel.title, TrainingSessionModel.label)
                .join(ModuleModel, ModuleModel.id == SessionSlotModel.module_id)
                .join(TrainingSessionModel, TrainingSessionModel.id == SessionSlotModel.session_id)
                .join(TrainingModel, TrainingModel.id == TrainingSessionModel.training_id)
                .where(
                    ModuleModel.trainer_id == trainer_id,
                    SessionSlotModel.day >= first,
                    SessionSlotModel.day <= last,
                    TrainingSessionModel.status != SessionStatus.CANCELLED.value,
                    TrainingSessionModel.deleted_at.is_(None),
                    ModuleModel.deleted_at.is_(None),
                    TrainingModel.deleted_at.is_(None),
                )
                .order_by(SessionSlotModel.day, SessionSlotModel.starts_at)
            )
            return [
                EntTrainerSlot(slot.id, slot.module_id, title, label, slot.day, slot.starts_at, slot.ends_at)
                for slot, title, label in rows
            ]

    @staticmethod
    def _model(session: Session, slot_id: uuid.UUID) -> SessionSlotModel:
        model = session.get(SessionSlotModel, slot_id)
        if model is None:
            raise RecordNotFoundError("Ce créneau n'existe pas.")
        return model
