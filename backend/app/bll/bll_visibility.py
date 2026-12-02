"""Une fiche supprimée (US-023) ne se lit que par l'administrateur : il la voit
avec son bandeau, et peut la restaurer ; les autres rôles lisent « Cette fiche
a été supprimée. » (410)."""

from typing import TypeVar

from app.core.exceptions import DeletedRecordError, InvalidInputError
from app.entities.ent_user import EntActor, Role

T = TypeVar("T")


def visible(actor: EntActor, record: T) -> T:
    if getattr(record, "deleted_at", None) is not None and Role.IT_ADMIN not in actor.roles:
        raise DeletedRecordError("Cette fiche a été supprimée.")
    return record


def not_deleted(record: T, message: str = "Cette fiche est supprimée : restaurez-la d'abord.") -> T:
    """On n'écrit rien sur une fiche supprimée, ni sous elle (US-023)."""
    if getattr(record, "deleted_at", None) is not None:
        raise InvalidInputError(message)
    return record
