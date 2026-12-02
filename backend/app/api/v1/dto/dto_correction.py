from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.entities.ent_correction import EntCorrectionRequest


class CorrectionCreateRequest(BaseModel):
    """Des bornes larges : les vraies limites sont vérifiées par la BLL, en français."""

    target_type: str | None = Field(default=None, max_length=30)
    target_id: UUID | None = None
    kind: str | None = Field(default=None, max_length=30)
    text: str | None = Field(default=None, max_length=10000)


class CorrectionResponse(BaseModel):
    id: UUID
    target_type: str
    target_id: UUID
    target_label: str
    subject_type: str
    subject_id: UUID
    kind: str
    text: str
    status: str
    requested_by_name: str
    requested_at: datetime
    decided_by_name: str | None
    decided_at: datetime | None
    decision_reason: str | None
    decision_note: str | None

    @classmethod
    def from_entity(cls, r: EntCorrectionRequest) -> "CorrectionResponse":
        return cls(
            id=r.id, target_type=r.target_type.value, target_id=r.target_id, target_label=r.target_label,
            subject_type=r.subject_type, subject_id=r.subject_id, kind=r.kind.value, text=r.text,
            status=r.status.value, requested_by_name=r.requested_by_name, requested_at=r.requested_at,
            decided_by_name=r.decided_by_name, decided_at=r.decided_at, decision_reason=r.decision_reason,
            decision_note=r.decision_note,
        )


class CorrectionDecisionRequest(BaseModel):
    status: str | None = Field(default=None, max_length=20)
    reason: str | None = Field(default=None, max_length=10000)
    note: str | None = Field(default=None, max_length=10000)


class PendingCountResponse(BaseModel):
    pending: int
