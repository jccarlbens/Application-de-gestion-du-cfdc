"""Les sessions de formation (US-015), journalisées. Le nom `training_sessions`
évite l'homonyme avec les sessions de connexion (`auth_sessions`)."""

from __future__ import annotations

import uuid
from datetime import date, datetime, time, timedelta

from sqlalchemy import Date, DateTime, ForeignKey, String, Time, func, select
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from app.core.exceptions import RecordNotFoundError
from app.dal.dal_audit import AuditPolicy
from app.dal.dal_training import DomainModel, SubdomainModel, TrainingModel
from app.dal.dal_training_request import TrainingRequestModel
from app.dal.dal_user import UserModel
from app.dal.database import Base, SessionLocal, SoftDeleted
from app.entities.ent_training_session import EntTrainingSession, SessionStatus


class TrainingSessionModel(SoftDeleted, Base):
    __tablename__ = "training_sessions"
    __audit__ = AuditPolicy(subject=lambda s: ("training_sessions", s.id))

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    training_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("trainings.id"), index=True)
    request_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("training_requests.id"), index=True)
    label: Mapped[str | None] = mapped_column(String(100))
    # Des dates du calendrier de l'AAN, sans fuseau (SOLUTION_DESIGN.md §6).
    starts_on: Mapped[date] = mapped_column(Date, index=True)
    ends_on: Mapped[date] = mapped_column(Date, index=True)
    status: Mapped[str] = mapped_column(String(10), default=SessionStatus.PLANNED.value)
    cancel_reason: Mapped[str | None] = mapped_column(String(2000))
    planned_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.clock_timestamp())


class SessionSlotModel(Base):
    """Un créneau d'une session (US-016), journalisé **sous sa session**. Défini
    ici pour que le report d'une session décale ses créneaux dans la même
    transaction (US-016, décision 1A)."""

    __tablename__ = "session_slots"
    __audit__ = AuditPolicy(subject=lambda slot: ("training_sessions", slot.session_id))

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("training_sessions.id"), index=True)
    # Date et heures du calendrier de l'AAN, sans fuseau (SOLUTION_DESIGN.md §6).
    day: Mapped[date] = mapped_column(Date, index=True)
    starts_at: Mapped[time] = mapped_column(Time)
    ends_at: Mapped[time] = mapped_column(Time)
    module_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("modules.id"), index=True)
    added_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.clock_timestamp())


def _enrolled():
    """Le nombre d'inscrits d'une session (US-028) : inscriptions non retirées
    d'un participant non supprimé. Importé ici : `dal_participant` importe ce module."""
    from app.dal.dal_participant import EnrollmentModel, ParticipantModel

    return (
        select(func.count(EnrollmentModel.id))
        .join(ParticipantModel, ParticipantModel.id == EnrollmentModel.participant_id)
        .where(
            EnrollmentModel.session_id == TrainingSessionModel.id,
            EnrollmentModel.withdrawn_at.is_(None),
            ParticipantModel.deleted_at.is_(None),
        )
        .scalar_subquery()
    )


def _select():
    planner = (UserModel.first_name + " " + UserModel.last_name + " (" + UserModel.badge + ")").label("planner")
    return (
        select(
            TrainingSessionModel, TrainingModel.title, TrainingRequestModel.requesting_service, planner, DomainModel.id, DomainModel.name,
            TrainingRequestModel.expected_participants, _enrolled(),
        )
        .join(TrainingModel, TrainingModel.id == TrainingSessionModel.training_id)
        .join(SubdomainModel, SubdomainModel.id == TrainingModel.subdomain_id)
        .join(DomainModel, DomainModel.id == SubdomainModel.domain_id)
        .join(UserModel, UserModel.id == TrainingSessionModel.planned_by)
        .outerjoin(TrainingRequestModel, TrainingRequestModel.id == TrainingSessionModel.request_id)
    )


def _entity(
    model: TrainingSessionModel, title: str, service: str | None, planner: str, domain_id=None, domain_name=None,
    expected=None, enrolled=0,
) -> EntTrainingSession:
    return EntTrainingSession(
        id=model.id,
        training_id=model.training_id,
        training_title=title,
        request_id=model.request_id,
        request_service=service,
        label=model.label,
        starts_on=model.starts_on,
        ends_on=model.ends_on,
        status=SessionStatus(model.status),
        cancel_reason=model.cancel_reason,
        planned_by_name=planner,
        created_at=model.created_at,
        deleted_at=model.deleted_at,
        deletion_reason=model.deletion_reason,
        domain_id=domain_id,
        domain_name=domain_name,
        request_expected_participants=expected,
        enrolled=enrolled,
    )


class DalTrainingSession:
    def __init__(self, session_factory: sessionmaker[Session] = SessionLocal) -> None:
        self._sessions = session_factory

    def list(
        self,
        training_id: uuid.UUID | None = None,
        request_id: uuid.UUID | None = None,
        period: tuple[date | None, date | None] | None = None,
        domain_id: uuid.UUID | None = None,
    ) -> list[EntTrainingSession]:
        """Les sessions, par date de début ; la BLL range « à venir d'abord ».
        `period` : celles qui touchent la période, même à cheval (US-017) ;
        une borne à None laisse la période ouverte de ce côté (US-028)."""
        with self._sessions() as session:
            query = (
                _select()
                .where(TrainingSessionModel.deleted_at.is_(None))
                .order_by(TrainingSessionModel.starts_on, TrainingSessionModel.created_at)
            )
            # Une borne peut manquer : la période est alors ouverte de ce côté (US-028).
            if period is not None and period[1] is not None:
                query = query.where(TrainingSessionModel.starts_on <= period[1])
            if period is not None and period[0] is not None:
                query = query.where(TrainingSessionModel.ends_on >= period[0])
            if domain_id is not None:
                query = query.where(DomainModel.id == domain_id)
            if training_id is not None:
                query = query.where(TrainingSessionModel.training_id == training_id)
            if request_id is not None:
                query = query.where(TrainingSessionModel.request_id == request_id)
            return [_entity(*row) for row in session.execute(query)]

    def list_by_ids(self, session_ids: list[uuid.UUID]) -> list[EntTrainingSession]:
        """Les sessions données, de la plus récente à la plus ancienne (US-019)."""
        if not session_ids:
            return []
        with self._sessions() as session:
            query = (
                _select()
                .where(TrainingSessionModel.id.in_(session_ids), TrainingSessionModel.deleted_at.is_(None))
                .order_by(TrainingSessionModel.starts_on.desc(), TrainingSessionModel.created_at.desc())
            )
            return [_entity(*row) for row in session.execute(query)]

    def get(self, session_id: uuid.UUID) -> EntTrainingSession:
        with self._sessions() as session:
            row = session.execute(_select().where(TrainingSessionModel.id == session_id)).one_or_none()
            if row is None:
                raise RecordNotFoundError("Cette session de formation n'existe pas.")
            return _entity(*row)

    def create(
        self, training_id: uuid.UUID, request_id: uuid.UUID | None, label: str | None, starts_on: date, ends_on: date,
        planned_by: uuid.UUID,
    ) -> EntTrainingSession:
        with self._sessions() as session:
            model = TrainingSessionModel(
                training_id=training_id, request_id=request_id, label=label, starts_on=starts_on, ends_on=ends_on,
                planned_by=planned_by, status=SessionStatus.PLANNED.value,
            )
            session.add(model)
            session.commit()
            session_id = model.id
        return self.get(session_id)

    def update(self, session_id: uuid.UUID, **changes) -> EntTrainingSession:
        """Une modification ordinaire, champ par champ, que le journal voit."""
        with self._sessions() as session:
            model = session.get(TrainingSessionModel, session_id)
            if model is None:
                raise RecordNotFoundError("Cette session de formation n'existe pas.")
            for key, value in changes.items():
                setattr(model, key, value)
            session.commit()
        return self.get(session_id)

    def reschedule(self, session_id: uuid.UUID, starts_on: date, ends_on: date) -> EntTrainingSession:
        """Change les dates et décale les créneaux du même nombre de jours que le
        début, dans une seule transaction (US-016, décision 1A). La BLL a
        vérifié qu'aucun créneau ne déborde."""
        with self._sessions() as session:
            model = session.get(TrainingSessionModel, session_id)
            if model is None:
                raise RecordNotFoundError("Cette session de formation n'existe pas.")
            shift = timedelta(days=(starts_on - model.starts_on).days)
            model.starts_on, model.ends_on = starts_on, ends_on
            session.flush()
            if shift:
                query = select(SessionSlotModel).where(SessionSlotModel.session_id == session_id)
                for slot in session.scalars(query.order_by(SessionSlotModel.day, SessionSlotModel.starts_at)).all():
                    # Un par un, dans l'ordre des dates, pour un historique lisible.
                    slot.day = slot.day + shift
                    session.flush()
            session.commit()
        return self.get(session_id)
