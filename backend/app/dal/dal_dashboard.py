"""Le tableau de bord de l'accueil (US-032) : des comptes en SQL, en lecture
seule. Les fiches supprimées sont écartées, comme dans la vue d'ensemble."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.dal.dal_correction import CorrectionRequestModel
from app.dal.dal_overview import _live_requests, _live_sessions
from app.dal.dal_participant import EnrollmentModel, ParticipantModel
from app.dal.dal_training import DomainModel, TrainingModel
from app.dal.dal_training_request import TrainingRequestModel, request_state
from app.dal.dal_training_session import TrainingSessionModel
from app.dal.database import SessionLocal
from app.entities.ent_correction import CorrectionStatus
from app.entities.ent_overview import EntUpcomingSession
from app.entities.ent_training_request import RequestState


def _enrolled_count():
    """Les inscrits d'une session : non retirés, participant non supprimé."""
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


class DalDashboard:
    def __init__(self, session_factory: sessionmaker[Session] = SessionLocal) -> None:
        self._sessions = session_factory

    def upcoming_sessions(
        self, today: date, until: date, limit: int, session_ids: list[uuid.UUID] | None = None
    ) -> tuple[list[EntUpcomingSession], int]:
        """Les sessions planifiées en cours aujourd'hui ou commençant d'ici
        `until`, les plus proches d'abord, `limit` au plus, et leur nombre total.
        `session_ids` limite aux sessions données (celles du formateur)."""
        query = _live_sessions(
            select(TrainingSessionModel, TrainingModel.title, DomainModel.name, _enrolled_count())
        ).where(TrainingSessionModel.ends_on >= today, TrainingSessionModel.starts_on <= until)
        if session_ids is not None:
            query = query.where(TrainingSessionModel.id.in_(session_ids))
        with self._sessions() as session:
            total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
            rows = session.execute(
                query.order_by(TrainingSessionModel.starts_on, TrainingModel.title).limit(limit)
            ).all()
            return [
                EntUpcomingSession(
                    id=s.id, training_title=title, label=s.label, domain_name=domain,
                    starts_on=s.starts_on, ends_on=s.ends_on, enrolled=count,
                )
                for s, title, domain, count in rows
            ], total

    def activity(self, since: datetime) -> tuple[int, int, int]:
        """Demandes reçues, sessions planifiées et inscriptions **enregistrées**
        depuis `since` (date d'enregistrement, décision 1). Une session annulée
        depuis compte : elle a bien été planifiée."""
        with self._sessions() as session:
            requests = session.scalar(
                _live_requests(select(func.count(TrainingRequestModel.id))).where(TrainingRequestModel.created_at >= since)
            ) or 0
            sessions = session.scalar(
                select(func.count(TrainingSessionModel.id))
                .join(TrainingModel, TrainingModel.id == TrainingSessionModel.training_id)
                .where(
                    TrainingSessionModel.created_at >= since,
                    TrainingSessionModel.deleted_at.is_(None),
                    TrainingModel.deleted_at.is_(None),
                )
            ) or 0
            enrollments = session.scalar(
                select(func.count(EnrollmentModel.id))
                .join(TrainingSessionModel, TrainingSessionModel.id == EnrollmentModel.session_id)
                .join(
                    ParticipantModel,
                    and_(ParticipantModel.id == EnrollmentModel.participant_id, ParticipantModel.deleted_at.is_(None)),
                )
                .where(
                    EnrollmentModel.enrolled_at >= since,
                    EnrollmentModel.withdrawn_at.is_(None),
                    TrainingSessionModel.deleted_at.is_(None),
                )
            ) or 0
            return requests, sessions, enrollments

    def requests_to_plan(self) -> int:
        """Les demandes reçues, à planifier (US-033, décision 4)."""
        with self._sessions() as session:
            return session.scalar(
                _live_requests(select(func.count(TrainingRequestModel.id))).where(
                    request_state() == RequestState.RECEIVED.value
                )
            ) or 0

    def my_corrections(self, user_id: uuid.UUID, answered_since: datetime) -> tuple[int, int]:
        """Mes demandes de correction en attente, et celles répondues (corrigées
        ou refusées) depuis `answered_since`."""
        mine = select(func.count(CorrectionRequestModel.id)).where(CorrectionRequestModel.requested_by == user_id)
        with self._sessions() as session:
            pending = session.scalar(mine.where(CorrectionRequestModel.status == CorrectionStatus.PENDING.value)) or 0
            answered = session.scalar(
                mine.where(
                    CorrectionRequestModel.status.in_([CorrectionStatus.CORRECTED.value, CorrectionStatus.REFUSED.value]),
                    CorrectionRequestModel.decided_at >= answered_since,
                )
            ) or 0
            return pending, answered
