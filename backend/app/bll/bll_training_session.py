"""Les règles des sessions de formation (US-015).

- Une session naît de sa demande de formation, et ses dates se changent en
  ajustant la demande (US-039) : il n'y a plus ni « planifier » ni « reporter »
  ici.
- Déclarer l'échec : coordonnateur et administrateur (PRD.md §5), avec un
  motif, et seulement avant le premier jour de la session (US-038) ; c'est
  l'autre exception voulue à la règle « seul l'administrateur modifie »
  (PRD.md §2). Une session échouée ne revient à « planifiée » que par
  l'administrateur.
- « Terminée » se déduit : date de fin passée dans le calendrier de l'AAN.
"""

from collections.abc import Callable
from datetime import date
from uuid import UUID

from app.bll.bll_training import CATALOGUE_READERS
from app.bll.bll_training_request import local_today
from app.bll.bll_user import audit_actor
from app.bll.bll_visibility import not_deleted, visible
from app.core.exceptions import ForbiddenError, InvalidInputError
from app.dal.dal_audit import acting_as
from app.dal.dal_training_session import DalTrainingSession
from app.entities.ent_training_session import EntTrainingSession, SessionStatus
from app.entities.ent_user import EntActor, Role

REASON_MAX = 2000

READERS = CATALOGUE_READERS
PLANNERS = frozenset({Role.COORDINATOR, Role.IT_ADMIN})


class BllTrainingSession:
    def __init__(self, dal: DalTrainingSession | None = None, today: Callable[[], date] = local_today) -> None:
        self._dal = dal or DalTrainingSession()
        self._today = today

    def today(self) -> date:
        return self._today()

    # --- Lecture --------------------------------------------------------------

    def list(
        self,
        actor: EntActor,
        training_id: UUID | None = None,
        request_id: UUID | None = None,
        period: tuple[date | None, date | None] | None = None,
        domain_id: UUID | None = None,
        statuses: set[str] | None = None,
    ) -> list[EntTrainingSession]:
        """À venir d'abord (les plus proches en tête), puis les passées, les plus
        récentes en tête (US-015, décision 7A). Le calendrier (US-017) passe une
        période, un domaine et des statuts (« terminée » se déduit ici) ; la
        recherche (US-028), une formation et une période ouverte d'un côté."""
        self._require(actor, READERS, "Votre rôle ne permet pas de voir les sessions.")
        if period is not None and None not in period and period[1] < period[0]:
            raise InvalidInputError("La fin de la période ne peut pas précéder son début.")
        if statuses and not statuses <= {"planned", "finished", "failed"}:
            raise InvalidInputError("Ce statut n'existe pas.")
        today = self._today()
        sessions = self._dal.list(training_id=training_id, request_id=request_id, period=period, domain_id=domain_id)
        if statuses:
            sessions = [s for s in sessions if s.display_status(today) in statuses]
        coming = [s for s in sessions if s.ends_on >= today]
        past = sorted((s for s in sessions if s.ends_on < today), key=lambda s: s.starts_on, reverse=True)
        return coming + past

    def get(self, actor: EntActor, session_id: UUID) -> EntTrainingSession:
        self._require(actor, READERS, "Votre rôle ne permet pas de voir les sessions.")
        return visible(actor, self._dal.get(session_id))

    # --- Écriture --------------------------------------------------------------

    def fail(self, actor: EntActor, session_id: UUID, reason: str | None) -> EntTrainingSession:
        """Une session qui n'aura pas lieu (US-038) : déclarée jusqu'à la veille
        de son premier jour, administrateur compris."""
        self._require(actor, PLANNERS, "Seuls le coordonnateur et l'administrateur informatique déclarent une session échouée.")
        current = not_deleted(self._dal.get(session_id), "Cette session est supprimée : restaurez-la d'abord.")
        if current.status is SessionStatus.FAILED:
            raise InvalidInputError("Cette session est déjà échouée.")
        if current.starts_on <= self._today():
            raise InvalidInputError("Cette session a commencé : elle ne peut plus être déclarée échouée.")
        reason = (reason or "").strip()
        if not reason:
            raise InvalidInputError("Un échec demande un motif.")
        if len(reason) > REASON_MAX:
            raise InvalidInputError(f"Le motif ne doit pas dépasser {REASON_MAX} caractères.")
        with acting_as(audit_actor(actor)):
            return self._dal.update(session_id, status=SessionStatus.FAILED.value, failure_reason=reason)

    def restore(self, actor: EntActor, session_id: UUID) -> EntTrainingSession:
        """Corriger un échec déclaré par erreur : l'administrateur seul."""
        self._require(actor, {Role.IT_ADMIN}, "Seul l'administrateur informatique remet une session échouée en « planifiée ».")
        current = not_deleted(self._dal.get(session_id), "Cette session est supprimée : restaurez-la d'abord.")
        if current.status is not SessionStatus.FAILED:
            raise InvalidInputError("Cette session n'est pas échouée.")
        with acting_as(audit_actor(actor)):
            return self._dal.update(session_id, status=SessionStatus.PLANNED.value, failure_reason=None)

    # --- Validation -----------------------------------------------------------

    @staticmethod
    def _require(actor: EntActor, roles, message: str) -> None:
        if not actor.roles & frozenset(roles):
            raise ForbiddenError(message)
