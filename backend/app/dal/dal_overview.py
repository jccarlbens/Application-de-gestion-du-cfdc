"""La vue d'ensemble de l'unité (US-027) : des comptes en SQL, en lecture
seule, sans table à elle (une lecture n'écrit rien au journal, ADR 6).

Définitions (décisions Q2 et 1 à 4 de l'affinage) :
- **session tenue** : planifiée (non annulée), terminée (fin avant
  aujourd'hui), dont la date de fin tombe dans la période ;
- **inscriptions** : les inscriptions non retirées à ces sessions ;
- **personnes formées** : les participants distincts de ces inscriptions ;
  interne / externe d'après le participant ;
- **demandes reçues** : date de réception dans la période ; interne / externe
  d'après la demande.
Les fiches supprimées (formation, demande, session, participant) sont écartées.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import Select, and_, distinct, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.dal.dal_participant import EnrollmentModel, ParticipantModel
from app.dal.dal_training import DomainModel, SubdomainModel, TrainingModel
from app.dal.dal_training_request import TrainingRequestModel
from app.dal.dal_training_session import TrainingSessionModel
from app.dal.database import SessionLocal
from app.entities.ent_overview import (
    EntDomainFigures,
    EntOverviewFigures,
    EntPendingRequest,
    EntUpcomingSession,
)
from app.entities.ent_training_request import RequestStatus
from app.entities.ent_training_session import SessionStatus


def _live_sessions(query: Select) -> Select:
    """Les sessions planifiées, non supprimées, d'une formation non supprimée,
    avec leur domaine."""
    return (
        query.select_from(TrainingSessionModel)
        .join(TrainingModel, TrainingModel.id == TrainingSessionModel.training_id)
        .join(SubdomainModel, SubdomainModel.id == TrainingModel.subdomain_id)
        .join(DomainModel, DomainModel.id == SubdomainModel.domain_id)
        .where(
            TrainingSessionModel.status == SessionStatus.PLANNED.value,
            TrainingSessionModel.deleted_at.is_(None),
            TrainingModel.deleted_at.is_(None),
        )
    )


def _held(query: Select, period_from: date, period_to: date, today: date) -> Select:
    return _live_sessions(query).where(
        TrainingSessionModel.ends_on < today,
        TrainingSessionModel.ends_on >= period_from,
        TrainingSessionModel.ends_on <= period_to,
    )


def _with_enrollments(query: Select) -> Select:
    """Les inscriptions non retirées d'un participant non supprimé."""
    return query.join(
        EnrollmentModel,
        and_(EnrollmentModel.session_id == TrainingSessionModel.id, EnrollmentModel.withdrawn_at.is_(None)),
    ).join(
        ParticipantModel,
        and_(ParticipantModel.id == EnrollmentModel.participant_id, ParticipantModel.deleted_at.is_(None)),
    )


def _live_requests(query: Select) -> Select:
    return query.select_from(TrainingRequestModel).join(TrainingModel, TrainingModel.id == TrainingRequestModel.training_id).where(
        TrainingRequestModel.deleted_at.is_(None), TrainingModel.deleted_at.is_(None)
    )


class DalOverview:
    def __init__(self, session_factory: sessionmaker[Session] = SessionLocal) -> None:
        self._sessions = session_factory

    def figures(self, period_from: date, period_to: date, today: date) -> EntOverviewFigures:
        with self._sessions() as session:
            sessions_held = session.scalar(
                _held(select(func.count(TrainingSessionModel.id)), period_from, period_to, today)
            ) or 0
            people = session.execute(
                _with_enrollments(
                    _held(
                        select(
                            func.count(distinct(ParticipantModel.id)),
                            func.count(distinct(ParticipantModel.id)).filter(ParticipantModel.is_external.is_(False)),
                            func.count(distinct(ParticipantModel.id)).filter(ParticipantModel.is_external.is_(True)),
                            func.count(EnrollmentModel.id),
                        ),
                        period_from, period_to, today,
                    )
                )
            ).one()
            requests = session.execute(
                _live_requests(
                    select(
                        func.count(TrainingRequestModel.id),
                        func.count(TrainingRequestModel.id).filter(TrainingRequestModel.is_external.is_(False)),
                        func.count(TrainingRequestModel.id).filter(TrainingRequestModel.is_external.is_(True)),
                    )
                ).where(TrainingRequestModel.received_on >= period_from, TrainingRequestModel.received_on <= period_to)
            ).one()
            return EntOverviewFigures(
                sessions_held=sessions_held,
                people_trained=people[0],
                people_trained_internal=people[1],
                people_trained_external=people[2],
                enrollments=people[3],
                requests_received=requests[0],
                requests_received_internal=requests[1],
                requests_received_external=requests[2],
                by_domain=self._by_domain(session, period_from, period_to, today),
            )

    @staticmethod
    def _by_domain(session: Session, period_from: date, period_to: date, today: date) -> list[EntDomainFigures]:
        held = session.execute(
            _held(
                select(DomainModel.id, DomainModel.name, func.count(TrainingSessionModel.id)),
                period_from, period_to, today,
            ).group_by(DomainModel.id, DomainModel.name)
        ).all()
        people = {
            row[0]: (row[1], row[2])
            for row in session.execute(
                _with_enrollments(
                    _held(
                        select(DomainModel.id, func.count(distinct(ParticipantModel.id)), func.count(EnrollmentModel.id)),
                        period_from, period_to, today,
                    )
                ).group_by(DomainModel.id)
            ).all()
        }
        figures = [
            EntDomainFigures(
                domain_id=domain_id, domain_name=name, sessions_held=count,
                people_trained=people.get(domain_id, (0, 0))[0], enrollments=people.get(domain_id, (0, 0))[1],
            )
            for domain_id, name, count in held
        ]
        return sorted(figures, key=lambda f: (-f.sessions_held, f.domain_name.casefold()))

    def pending_requests(self) -> list[EntPendingRequest]:
        with self._sessions() as session:
            rows = session.execute(
                _live_requests(select(TrainingRequestModel, TrainingModel.title))
                .where(TrainingRequestModel.status == RequestStatus.PENDING.value)
                .order_by(TrainingRequestModel.received_on, TrainingRequestModel.created_at)
            ).all()
            return [
                EntPendingRequest(
                    id=r.id, requesting_service=r.requesting_service, is_external=r.is_external,
                    received_on=r.received_on, training_title=title, expected_participants=r.expected_participants,
                )
                for r, title in rows
            ]

    def upcoming_sessions(self, today: date, until: date) -> list[EntUpcomingSession]:
        """Les sessions planifiées en cours aujourd'hui ou qui commencent d'ici
        `until`, avec leurs inscrits (non retirés, participant non supprimé)."""
        enrolled = (
            select(func.count(EnrollmentModel.id))
            .join(ParticipantModel, ParticipantModel.id == EnrollmentModel.participant_id)
            .where(
                EnrollmentModel.session_id == TrainingSessionModel.id,
                EnrollmentModel.withdrawn_at.is_(None),
                ParticipantModel.deleted_at.is_(None),
            )
            .scalar_subquery()
        )
        with self._sessions() as session:
            rows = session.execute(
                _live_sessions(select(TrainingSessionModel, TrainingModel.title, DomainModel.name, enrolled))
                .where(TrainingSessionModel.ends_on >= today, TrainingSessionModel.starts_on <= until)
                .order_by(TrainingSessionModel.starts_on, TrainingModel.title)
            ).all()
            return [
                EntUpcomingSession(
                    id=s.id, training_title=title, label=s.label, domain_name=domain,
                    starts_on=s.starts_on, ends_on=s.ends_on, enrolled=count,
                )
                for s, title, domain, count in rows
            ]
