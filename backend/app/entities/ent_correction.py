from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class CorrectionTarget(StrEnum):
    """Ce que vise une demande de correction (US-021, décision 1)."""

    TRAINING = "training"
    MODULE = "module"
    TRAINING_REQUEST = "training_request"
    TRAINING_SESSION = "training_session"
    SCHEDULE_BLOCK = "schedule_block"
    PARTICIPANT = "participant"
    ENROLLMENT = "enrollment"


class CorrectionKind(StrEnum):
    MODIFICATION = "modification"
    DELETION = "deletion"


class CorrectionStatus(StrEnum):
    PENDING = "pending"
    CORRECTED = "corrected"
    REFUSED = "refused"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class EntCorrectionInput:
    """Une demande vérifiée par la BLL. `subject_*` : la fiche sous laquelle
    elle se range dans l'historique (un module sous sa formation…)."""

    target_type: CorrectionTarget
    target_id: UUID
    target_label: str
    subject_type: str
    subject_id: UUID
    kind: CorrectionKind
    text: str


@dataclass(frozen=True)
class EntCorrectionRequest:
    """Une demande de correction (US-021). Attention à l'homonyme : ce n'est
    pas une demande de formation (`training_requests`)."""

    id: UUID
    target_type: CorrectionTarget
    target_id: UUID
    # Le libellé de la fiche visée, tel qu'il était au moment de la demande.
    target_label: str
    subject_type: str
    subject_id: UUID
    kind: CorrectionKind
    text: str
    status: CorrectionStatus
    requested_by: UUID
    requested_by_name: str
    requested_at: datetime
    decided_by_name: str | None = None
    decided_at: datetime | None = None
    decision_reason: str | None = None
    # Le mot facultatif de l'administrateur en validant (US-022).
    decision_note: str | None = None
