from datetime import date, datetime, time
from uuid import UUID

from pydantic import BaseModel, Field

from app.api.v1.dto.dto_training_session import TrainingSessionResponse
from app.entities.ent_participant import EntEnrollment, EntParticipant, EntParticipantRow


class ParticipantInput(BaseModel):
    """Des bornes larges : les vraies limites sont vérifiées par la BLL, en français."""

    last_name: str | None = Field(default=None, max_length=1000)
    first_name: str | None = Field(default=None, max_length=1000)
    job_title: str | None = Field(default=None, max_length=1000)
    organization: str | None = Field(default=None, max_length=1000)
    is_external: bool = False
    nif: str | None = Field(default=None, max_length=50)
    cin: str | None = Field(default=None, max_length=50)
    phone: str | None = Field(default=None, max_length=50)
    # Le pays du numéro (code ISO à deux lettres, « HT » par défaut).
    phone_country: str | None = Field(default=None, max_length=2)


class EnrollRequest(BaseModel):
    """Une personne déjà enregistrée (`participant_id`), ou une nouvelle fiche."""

    participant_id: UUID | None = None
    participant: ParticipantInput | None = None


class LookupRequest(BaseModel):
    """Le numéro voyage dans le corps de la requête, jamais dans l'adresse."""

    nif: str | None = Field(default=None, max_length=50)
    cin: str | None = Field(default=None, max_length=50)


class WithdrawRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=10000)


class ParticipantResponse(BaseModel):
    id: UUID
    last_name: str
    first_name: str
    job_title: str
    organization: str
    is_external: bool
    # Nuls pour les rôles qui ne voient pas les données personnelles (PRD.md §7).
    nif: str | None
    cin: str | None
    phone: str | None

    @classmethod
    def from_entity(cls, p: EntParticipant) -> "ParticipantResponse":
        return cls(
            id=p.id, last_name=p.last_name, first_name=p.first_name, job_title=p.job_title,
            organization=p.organization, is_external=p.is_external, nif=p.nif, cin=p.cin, phone=p.phone,
        )


class LookupResponse(BaseModel):
    participant: ParticipantResponse | None


class EnrollmentResponse(BaseModel):
    id: UUID
    session_id: UUID
    participant: ParticipantResponse
    enrolled_by_name: str
    enrolled_at: datetime
    withdrawn_at: datetime | None
    withdrawn_by_name: str | None
    withdrawal_reason: str | None

    @classmethod
    def from_entity(cls, e: EntEnrollment) -> "EnrollmentResponse":
        return cls(
            id=e.id, session_id=e.session_id, participant=ParticipantResponse.from_entity(e.participant),
            enrolled_by_name=e.enrolled_by_name, enrolled_at=e.enrolled_at, withdrawn_at=e.withdrawn_at,
            withdrawn_by_name=e.withdrawn_by_name, withdrawal_reason=e.withdrawal_reason,
        )


class ParticipantRowResponse(ParticipantResponse):
    session_count: int

    @classmethod
    def from_row(cls, r: EntParticipantRow) -> "ParticipantRowResponse":
        return cls(**ParticipantResponse.from_entity(r.participant).model_dump(), session_count=r.session_count)


class ParticipantPageResponse(BaseModel):
    items: list[ParticipantRowResponse]
    has_more: bool


class ParticipantRecordResponse(ParticipantResponse):
    created_by_name: str
    created_at: datetime
    deleted_at: datetime | None = None
    deletion_reason: str | None = None
    sessions: list[TrainingSessionResponse]


class MyScheduleBlockResponse(BaseModel):
    id: UUID | None = None
    day: date
    starts_at: time
    ends_at: time
    module_title: str


class EnrolledNameResponse(BaseModel):
    """Le prénom et le nom d'un inscrit : rien d'autre ne va au formateur (PRD.md §7)."""

    first_name: str
    last_name: str
    # L'inscription, pour la viser dans une demande de correction (US-021).
    enrollment_id: UUID | None = None


class MySessionResponse(BaseModel):
    session: TrainingSessionResponse
    blocks: list[MyScheduleBlockResponse]
    participants: list[EnrolledNameResponse]
