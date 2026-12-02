from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class EntDeletedRecord:
    """Une fiche supprimée, telle que la liste l'administrateur (US-023)."""

    target_type: str
    target_id: UUID
    label: str
    # La fiche à ouvrir : un module s'ouvre par sa formation.
    subject_type: str
    subject_id: UUID
    deleted_at: datetime
    deleted_by_name: str
    deletion_reason: str
