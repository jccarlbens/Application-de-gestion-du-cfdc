"""La vue d'ensemble de l'unité (US-027) : des chiffres et deux listes, en
lecture seule. Les définitions des comptes sont dans `dal_overview.py`."""

from dataclasses import dataclass
from datetime import date
from uuid import UUID


@dataclass(frozen=True)
class EntDomainFigures:
    """Les chiffres d'un domaine. Une personne formée dans deux domaines compte
    dans chacun : la somme des domaines peut dépasser le total distinct."""

    domain_id: UUID
    domain_name: str
    sessions_held: int
    people_trained: int
    enrollments: int


@dataclass(frozen=True)
class EntPendingRequest:
    id: UUID
    requesting_service: str
    is_external: bool
    received_on: date
    training_title: str
    expected_participants: int


@dataclass(frozen=True)
class EntUpcomingSession:
    id: UUID
    training_title: str
    label: str | None
    domain_name: str
    starts_on: date
    ends_on: date
    enrolled: int


@dataclass(frozen=True)
class EntOverviewFigures:
    """Ce que la DAL compte pour une période."""

    sessions_held: int
    people_trained: int
    people_trained_internal: int
    people_trained_external: int
    enrollments: int
    requests_received: int
    requests_received_internal: int
    requests_received_external: int
    by_domain: list[EntDomainFigures]


@dataclass(frozen=True)
class EntOverview:
    period_from: date
    period_to: date
    today: date
    figures: EntOverviewFigures
    pending_requests: list[EntPendingRequest]
    upcoming_sessions: list[EntUpcomingSession]
    upcoming_until: date
