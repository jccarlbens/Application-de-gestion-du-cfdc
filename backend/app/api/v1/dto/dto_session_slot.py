from datetime import date, time
from uuid import UUID

from pydantic import BaseModel

from app.entities.ent_session_slot import EntSessionSlot, EntSlotConflict, EntTrainerSlot


class SlotAddRequest(BaseModel):
    day: date | None = None
    # Facultatif : répéter le créneau chaque jour jusqu'à cette date (US-016, décision 6A).
    until: date | None = None
    weekdays_only: bool = False
    starts_at: time | None = None
    ends_at: time | None = None
    module_id: UUID | None = None


class SlotUpdateRequest(BaseModel):
    day: date | None = None
    starts_at: time | None = None
    ends_at: time | None = None
    module_id: UUID | None = None


class SlotResponse(BaseModel):
    id: UUID
    session_id: UUID
    day: date
    starts_at: time
    ends_at: time
    module_id: UUID | None
    module_title: str | None
    trainer_name: str | None

    @classmethod
    def from_entity(cls, s: EntSessionSlot) -> "SlotResponse":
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
    def from_entity(cls, c: EntSlotConflict) -> "ConflictResponse":
        return cls(
            session_id=c.session_id, training_title=c.training_title, session_label=c.session_label, day=c.day,
            starts_at=c.starts_at, ends_at=c.ends_at, same_session=c.same_session,
        )


class SlotsResultResponse(BaseModel):
    slots: list[SlotResponse]
    warnings: list[ConflictResponse]


class TrainerSlotResponse(BaseModel):
    id: UUID
    module_id: UUID
    training_title: str
    session_label: str | None
    day: date
    starts_at: time
    ends_at: time

    @classmethod
    def from_entity(cls, s: EntTrainerSlot) -> "TrainerSlotResponse":
        return cls(**s.__dict__)
