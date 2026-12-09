from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from uuid import UUID


class RequestState(StrEnum):
    """L'état d'une demande de formation : celui de sa session (US-039,
    décision 5). Une demande enregistrée crée sa session ; il n'y a ni
    validation, ni refus, ni classement sans suite."""

    PLANNED = "planned"
    FINISHED = "finished"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class EntTrainingRequestInput:
    """Ce qui se saisit et s'ajuste d'une demande, validé par la BLL. Les dates
    vivent sur sa session (US-039)."""

    requesting_service: str
    is_external: bool
    received_on: date
    training_id: UUID
    expected_participants: int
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
    comment: str | None
    recorded_by_name: str
    created_at: datetime
    # Sa session (US-039) : la première créée, non supprimée. Une demande d'avant
    # US-039 peut en avoir plusieurs ; une demande supprimée n'en montre plus.
    session_id: UUID | None = None
    starts_on: date | None = None
    ends_on: date | None = None
    session_status: str | None = None
    # Une fiche supprimée par l'administrateur (US-023) : masquée, jamais effacée.
    deleted_at: datetime | None = None
    deletion_reason: str | None = None

    def state(self, today: date) -> RequestState | None:
        """Celui de sa session : « terminée » se déduit des dates (US-015)."""
        if self.session_status is None or self.ends_on is None:
            return None
        if self.session_status == "cancelled":
            return RequestState.CANCELLED
        return RequestState.FINISHED if self.ends_on < today else RequestState.PLANNED
