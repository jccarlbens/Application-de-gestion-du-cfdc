from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

# La longueur maximale du message (US-031, décision 1).
WELCOME_MESSAGE_MAX = 1000


@dataclass(frozen=True)
class EntWelcomeMessage:
    """Le message d'accueil (US-031) : un seul, écrit par le coordonnateur,
    signé et daté. Un texte vide n'affiche rien."""

    id: UUID
    text: str
    updated_at: datetime
    updated_by_name: str
