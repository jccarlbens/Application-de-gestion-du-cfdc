from datetime import date
from uuid import UUID

from pydantic import BaseModel

from app.entities.ent_overview import EntOverview


class DomainFiguresResponse(BaseModel):
    domain_id: UUID
    domain_name: str
    sessions_held: int
    people_trained: int
    enrollments: int


class PendingRequestResponse(BaseModel):
    id: UUID
    requesting_service: str
    is_external: bool
    received_on: date
    training_title: str
    expected_participants: int


class UpcomingSessionResponse(BaseModel):
    id: UUID
    training_title: str
    label: str | None
    domain_name: str
    starts_on: date
    ends_on: date
    enrolled: int


class OverviewResponse(BaseModel):
    period_from: date
    period_to: date
    today: date
    sessions_held: int
    people_trained: int
    people_trained_internal: int
    people_trained_external: int
    enrollments: int
    requests_received: int
    requests_received_internal: int
    requests_received_external: int
    requests_pending: int
    by_domain: list[DomainFiguresResponse]
    pending_requests: list[PendingRequestResponse]
    upcoming_sessions: list[UpcomingSessionResponse]
    upcoming_until: date

    @classmethod
    def from_entity(cls, o: EntOverview) -> "OverviewResponse":
        f = o.figures
        return cls(
            period_from=o.period_from, period_to=o.period_to, today=o.today,
            sessions_held=f.sessions_held, people_trained=f.people_trained,
            people_trained_internal=f.people_trained_internal, people_trained_external=f.people_trained_external,
            enrollments=f.enrollments, requests_received=f.requests_received,
            requests_received_internal=f.requests_received_internal,
            requests_received_external=f.requests_received_external,
            requests_pending=len(o.pending_requests),
            by_domain=[DomainFiguresResponse(**vars(d)) for d in f.by_domain],
            pending_requests=[PendingRequestResponse(**vars(r)) for r in o.pending_requests],
            upcoming_sessions=[UpcomingSessionResponse(**vars(s)) for s in o.upcoming_sessions],
            upcoming_until=o.upcoming_until,
        )
