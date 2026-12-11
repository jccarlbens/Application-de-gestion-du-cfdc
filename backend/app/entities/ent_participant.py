from dataclasses import dataclass, replace
from datetime import date, datetime, time
from uuid import UUID


@dataclass(frozen=True)
class EntParticipantInput:
    """Une fiche de participant vérifiée par la BLL (US-018). Le NIF et le CIN
    sont gardés en chiffres seuls ; le téléphone au format international."""

    last_name: str
    first_name: str
    job_title: str
    organization: str
    is_external: bool
    nif: str | None
    cin: str | None
    phone: str | None


@dataclass(frozen=True)
class EntParticipant:
    """Une personne qui suit des formations ; ce n'est pas un utilisateur.
    Le NIF, le CIN et le téléphone sont ses données personnelles (PRD.md §7)."""

    id: UUID
    last_name: str
    first_name: str
    job_title: str
    organization: str
    is_external: bool
    nif: str | None
    cin: str | None
    phone: str | None
    created_at: datetime
    # Une fiche supprimée par l'administrateur (US-023) : masquée, jamais effacée.
    deleted_at: datetime | None = None
    deletion_reason: str | None = None

    def without_personal_data(self) -> "EntParticipant":
        return replace(self, nif=None, cin=None, phone=None)


@dataclass(frozen=True)
class EntEnrollment:
    """Un participant dans une session : inscrit, donc réputé présent. Un absent
    est retiré, avec un motif ; l'inscription reste, marquée retirée (US-018)."""

    id: UUID
    session_id: UUID
    participant: EntParticipant
    enrolled_by_name: str
    enrolled_at: datetime
    withdrawn_at: datetime | None = None
    withdrawn_by_name: str | None = None
    withdrawal_reason: str | None = None

    @property
    def is_withdrawn(self) -> bool:
        return self.withdrawn_at is not None


@dataclass(frozen=True)
class EntParticipantRow:
    """Une ligne de la liste des participants (US-019)."""

    participant: EntParticipant
    session_count: int


@dataclass(frozen=True)
class EntParticipantRecord:
    """La fiche d'un participant : qui l'a enregistré (US-019)."""

    participant: EntParticipant
    created_by_name: str


@dataclass(frozen=True)
class EntMyScheduleBlock:
    """Un horaire du formateur dans une de ses sessions (US-020)."""

    session_id: UUID
    day: date
    starts_at: time
    ends_at: time
    module_title: str
    # Pour viser cet horaire dans une demande de correction (US-021).
    id: UUID | None = None


@dataclass(frozen=True)
class EntEnrolledName:
    """Ce que le formateur voit d'un inscrit : son prénom et son nom, rien d'autre (PRD.md §7)."""

    session_id: UUID
    first_name: str
    last_name: str
    # Pour viser cette inscription dans une demande de correction (US-021).
    enrollment_id: UUID | None = None
