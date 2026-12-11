from datetime import time
from uuid import UUID

from pydantic import BaseModel

from app.api.v1.dto.dto_schedule_block import ConflictResponse
from app.entities.ent_schedule_template import EntScheduleCopy, EntScheduleTemplateBlock


class TemplateBlockRequest(BaseModel):
    day_number: int | None = None
    starts_at: time | None = None
    ends_at: time | None = None
    module_id: UUID | None = None


class TemplateBlockResponse(BaseModel):
    id: UUID
    training_id: UUID
    day_number: int
    starts_at: time
    ends_at: time
    module_id: UUID | None
    module_title: str | None
    trainer_name: str | None

    @classmethod
    def from_entity(cls, b: EntScheduleTemplateBlock) -> "TemplateBlockResponse":
        return cls(**b.__dict__)


class ScheduleCopyResponse(BaseModel):
    """Ce que la recopie de l'horaire type a laissé de côté (US-036)."""

    copied: int
    skipped_days: list[int]
    warnings: list[ConflictResponse]

    @classmethod
    def from_entity(cls, c: EntScheduleCopy) -> "ScheduleCopyResponse":
        return cls(copied=c.copied, skipped_days=c.skipped_days, warnings=[ConflictResponse.from_entity(w) for w in c.warnings])
