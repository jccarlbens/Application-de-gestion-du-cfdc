from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class Role(StrEnum):
    """Les six rôles du personnel du CUFDC (GLOSSARY.md § Acteurs et rôles)."""

    SECRETARY = "secretary"
    COORDINATOR = "coordinator"
    SERVICE_HEAD = "service_head"
    TRAINER = "trainer"
    IT_ADMIN = "it_admin"
    DIRECTION = "direction"


@dataclass(frozen=True)
class EntUser:
    id: UUID
    badge: str
    first_name: str
    last_name: str
    email: str
    phone: str | None
    roles: frozenset[Role]
    is_active: bool
    is_blocked: bool
    has_password: bool
    created_at: datetime


@dataclass(frozen=True)
class EntBadgeChange:
    """Un compte renommé par `rename-badges` : son ancien badge et le compte tel qu'il est devenu."""

    old_badge: str
    user: EntUser


@dataclass(frozen=True)
class EntNewUser:
    """Ce qu'il faut pour créer un compte, déjà validé par la BLL."""

    badge: str
    first_name: str
    last_name: str
    email: str
    phone: str | None
    roles: frozenset[Role]


@dataclass(frozen=True)
class EntActor:
    """Celui qui agit. `None` à la place d'un acteur : la ligne de commande,
    lancée par l'administrateur sur le serveur, à qui l'on fait confiance."""

    user_id: UUID
    roles: frozenset[Role]


class LinkPurpose(StrEnum):
    """Pourquoi un lien de mot de passe a été envoyé (US-006)."""

    SETUP = "setup"  # le premier mot de passe, à la création du compte
    RESET = "reset"  # « Mot de passe oublié »


@dataclass(frozen=True)
class EntUsedLink:
    """Un lien qui vient de servir : le compte, et le genre du lien."""

    user: EntUser
    purpose: LinkPurpose
    used_at: datetime


@dataclass(frozen=True)
class EntResetLink:
    """Un lien de réinitialisation à envoyer par email."""

    user: EntUser
    token: str
    expires_at: datetime
