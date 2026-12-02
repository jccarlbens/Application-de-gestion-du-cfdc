from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.entities.ent_deletion import EntDeletedRecord


class DeleteRequest(BaseModel):
    target_type: str | None = Field(default=None, max_length=30)
    target_id: UUID | None = None
    reason: str | None = Field(default=None, max_length=10000)


class ReasonRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=10000)
    note: str | None = Field(default=None, max_length=10000)


class DeletedRecordResponse(BaseModel):
    target_type: str
    target_id: UUID
    label: str
    subject_type: str
    subject_id: UUID
    deleted_at: datetime
    deleted_by_name: str
    deletion_reason: str

    @classmethod
    def from_entity(cls, r: EntDeletedRecord) -> "DeletedRecordResponse":
        return cls(**r.__dict__)
