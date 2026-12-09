from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.entities.ent_welcome_message import EntWelcomeMessage


class WelcomeMessageRequest(BaseModel):
    text: str | None = None


class WelcomeMessageResponse(BaseModel):
    id: UUID
    text: str
    updated_at: datetime
    updated_by_name: str

    @classmethod
    def from_entity(cls, message: EntWelcomeMessage) -> "WelcomeMessageResponse":
        return cls(**message.__dict__)
