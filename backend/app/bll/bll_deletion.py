"""Supprimer une fiche et la restaurer (US-023) : l'administrateur seul, avec
un motif. Une fiche dont quelque chose dépend ne se supprime pas ; une fiche
dont le parent est supprimé ne se restaure pas avant lui."""

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID

from app.bll.bll_user import audit_actor
from app.core.exceptions import ForbiddenError, InvalidInputError
from app.dal.dal_audit import acting_as
from app.dal.dal_deletion import MODELS, DalDeletion
from app.entities.ent_deletion import EntDeletedRecord
from app.entities.ent_user import EntActor, Role

REASON_MAX = 2000
ADMINS = frozenset({Role.IT_ADMIN})
DELETABLE = frozenset(MODELS)
# Le nom de chaque fiche, et l'accord de « supprimé » (e pour le féminin).
_NAMES = {
    "training": ("Cette formation", "e"), "module": ("Ce module", ""), "training_request": ("Cette demande de formation", "e"),
    "training_session": ("Cette session", "e"), "participant": ("Ce participant", ""),
}


def check_reason(reason: str | None, label: str) -> str:
    text = (reason or "").strip()
    if not text:
        raise InvalidInputError(f"{label} demande un motif.")
    if len(text) > REASON_MAX:
        raise InvalidInputError(f"Le motif ne doit pas dépasser {REASON_MAX} caractères.")
    return text


class BllDeletion:
    def __init__(self, dal: DalDeletion | None = None, clock: Callable[[], datetime] = lambda: datetime.now(UTC)) -> None:
        self._dal = dal or DalDeletion()
        self._clock = clock

    def check_deletable(self, target_type: str | None, target_id: UUID | None) -> str:
        if target_type not in DELETABLE or target_id is None:
            raise InvalidInputError("Cette fiche ne se supprime pas.")
        name, e = _NAMES[target_type]
        if self._dal.is_deleted(target_type, target_id):
            raise InvalidInputError(f"{name} est déjà supprimé{e}.")
        blockers = self._dal.blockers(target_type, target_id)
        if blockers:
            raise InvalidInputError(f"{name} ne peut pas être supprimé{e} : {' et '.join(blockers)}.")
        return target_type

    def delete(self, actor: EntActor, target_type: str | None, target_id: UUID | None, reason: str | None) -> None:
        self._require(actor)
        text = check_reason(reason, "Une suppression")
        self.check_deletable(target_type, target_id)
        with acting_as(audit_actor(actor)):
            self._dal.mark(target_type, target_id, actor.user_id, self._clock(), text)

    def restore(self, actor: EntActor, target_type: str | None, target_id: UUID | None, reason: str | None) -> None:
        self._require(actor)
        text = check_reason(reason, "Une restauration")
        if target_type not in DELETABLE or target_id is None:
            raise InvalidInputError("Cette fiche ne se restaure pas.")
        if not self._dal.is_deleted(target_type, target_id):
            raise InvalidInputError("Cette fiche n'est pas supprimée.")
        parent = self._dal.deleted_parent(target_type, target_id)
        if parent:
            raise InvalidInputError(f"Restaurez d'abord {parent}, supprimée elle aussi.")
        with acting_as(audit_actor(actor)):
            self._dal.restore(target_type, target_id, text)

    def deleted(self, actor: EntActor) -> list[EntDeletedRecord]:
        self._require(actor)
        return self._dal.list_deleted()

    @staticmethod
    def _require(actor: EntActor) -> None:
        if Role.IT_ADMIN not in actor.roles:
            raise ForbiddenError("Seul l'administrateur informatique supprime ou restaure une fiche.")
