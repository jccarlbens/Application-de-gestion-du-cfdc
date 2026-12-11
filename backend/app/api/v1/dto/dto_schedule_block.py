from datetime import date, time
from uuid import UUID

from pydantic import BaseModel

from app.entities.ent_schedule_block import EntScheduleBlock, EntScheduleConflict, EntTrainerScheduleBlock


class ScheduleBlockAddRequest(BaseModel):
    day: date | None = None
    starts_at: time | None = None
    ends_at: time | None = None
    module_id: UUID | None = None


class ScheduleBlockUpdateRequest(BaseModel):
    day: date | None = None
    starts_at: time | None = None
    ends_at: time | None = None
    module_id: UUID | None = None


class ScheduleBlockResponse(BaseModel):
    id: UUID
    session_id: UUID
    day: date
    starts_at: time
    ends_at: time
    module_id: UUID | None
    module_title: str | None
    trainer_name: str | None

    @classmethod
    def from_entity(cls, s: EntScheduleBlock) -> "ScheduleBlockResponse":
        return cls(
            id=s.id, session_id=s.session_id, day=s.day, starts_at=s.starts_at, ends_at=s.ends_at,
            module_id=s.module_id, module_title=s.module_title, trainer_name=s.trainer_name,
        )


class ConflictResponse(BaseModel):
    session_id: UUID
    training_title: str
    session_label: str | None
    day: date
    starts_at: time
    ends_at: time
    same_session: bool

    @classmethod
    def from_entity(cls, c: EntScheduleConflict) -> "ConflictResponse":
        return cls(
            session_id=c.session_id, training_title=c.training_title, session_label=c.session_label, day=c.day,
            starts_at=c.starts_at, ends_at=c.ends_at, same_session=c.same_session,
        )


class BlocksResultResponse(BaseModel):
    blocks: list[ScheduleBlockResponse]
    warnings: list[ConflictResponse]


class TrainerScheduleBlockResponse(BaseModel):
    id: UUID
    module_id: UUID
    training_title: str
    session_label: str | None
    day: date
    starts_at: time
    ends_at: time

    @classmethod
    def from_entity(cls, s: EntTrainerScheduleBlock) -> "TrainerScheduleBlockResponse":
        return cls(**s.__dict__)
