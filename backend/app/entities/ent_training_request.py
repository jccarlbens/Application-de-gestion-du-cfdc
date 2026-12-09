from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from uuid import UUID


class RequestState(StrEnum):
    """L'état d'une demande de formation, **calculé** sur ses sessions (US-033,
    décision 2) : il n'y a plus ni validation ni refus.

    - reçue : aucune session vivante, et pas classée ;
    - planifiée : au moins une session qui n'a pas échoué ;
    - sans suite : classée sans suite, ou toutes ses sessions ont échoué.
    """

    RECEIVED = "received"
    PLANNED = "planned"
    CLOSED = "closed"


@dataclass(frozen=True)
class EntTrainingRequestInput:
    """Ce qui se saisit et s'ajuste d'une demande, validé par la BLL."""

    requesting_service: str
    is_external: bool
    received_on: date
    training_id: UUID
    expected_participants: int
    desired_period: str | None
    comment: str | None


@dataclass(frozen=True)
class EntTrainingRequest:
    """Une demande de formation (US-014). Attention à l'homonyme : ce n'est pas
    une demande de correction (GLOSSARY.md)."""

    id: UUID
    requesting_service: str
    is_external: bool
    received_on: date
    training_id: UUID
    training_title: str
    expected_participants: int
    desired_period: str | None
    comment: str | None
    state: RequestState
    # Le classement sans suite (US-033, décision 3) : effacé quand une session
    # est planifiée ensuite.
    closed_by_name: str | None
    closed_at: datetime | None
    close_reason: str | None
    recorded_by_name: str
    created_at: datetime
    # Une fiche supprimée par l'administrateur (US-023) : masquée, jamais effacée.
    deleted_at: datetime | None = None
    deletion_reason: str | None = None
