from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.api.v1.dto.dto_schedule_template import ScheduleCopyResponse
from app.entities.ent_training_request import EntTrainingRequest


class TrainingRequestRequest(BaseModel):
    """Des bornes larges : les vraies limites sont vérifiées par la BLL, en français."""

    requesting_service: str = Field(max_length=1000)
    is_external: bool = False
    received_on: date | None = None
    training_id: UUID | None = None
    expected_participants: int | None = None
    comment: str | None = Field(default=None, max_length=10000)
    # Les dates de la formation, portées par sa session (US-039).
    starts_on: date | None = None
    ends_on: date | None = None


class TrainingRequestResponse(BaseModel):
    id: UUID
    requesting_service: str
    is_external: bool
    received_on: date
    training_id: UUID
    training_title: str
    expected_participants: int
    comment: str | None
    recorded_by_name: str
    # Sa session (US-039) ; l'état de la demande est le sien.
    session_id: UUID | None
    starts_on: date | None
    ends_on: date | None
    state: str | None
    created_at: datetime
    # Une fiche supprimée (US-023) : seul l'administrateur la reçoit.
    deleted_at: datetime | None = None
    deletion_reason: str | None = None

    # Seulement à l'enregistrement : ce que la recopie de l'horaire type a laissé de côté (US-036).
    schedule_copy: ScheduleCopyResponse | None = None

    @classmethod
    def from_entity(cls, r: EntTrainingRequest, today: date) -> "TrainingRequestResponse":
        fields = {k: v for k, v in r.__dict__.items() if k != "session_status"}
        state = r.state(today)
        return cls(**fields, state=state.value if state else None)
