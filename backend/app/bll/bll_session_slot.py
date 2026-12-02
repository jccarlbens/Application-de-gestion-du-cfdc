"""Les règles des créneaux (US-016).

- Ajouter : coordonnateur, chef de service du CUFDC, administrateur (PRD.md §5,
  « Organiser les horaires ») ; à une session planifiée ou terminée, jamais
  annulée.
- Modifier ou retirer : l'administrateur seul (tranché le 2026-11-24).
- Heures au quart d'heure, entre 6 h et 22 h ; date dans les dates de la
  session ; module de la formation de la session.
- Chevauchement : un avertissement, pas un refus.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, time, timedelta
from uuid import UUID

from app.bll.bll_training import CATALOGUE_READERS
from app.bll.bll_training_request import local_today
from app.bll.bll_user import audit_actor
from app.bll.bll_visibility import not_deleted
from app.core.exceptions import ForbiddenError, InvalidInputError
from app.dal.dal_audit import acting_as
from app.dal.dal_session_slot import DalSessionSlot
from app.dal.dal_training_session import DalTrainingSession
from app.entities.ent_session_slot import EntSessionSlot, EntSlotConflict, EntTrainerSlot
from app.entities.ent_training_session import EntTrainingSession, SessionStatus
from app.entities.ent_user import EntActor, Role

READERS = CATALOGUE_READERS
ARRANGERS = frozenset({Role.COORDINATOR, Role.SERVICE_HEAD, Role.IT_ADMIN})
EARLIEST, LATEST = time(6, 0), time(22, 0)
STEP_MINUTES = 15
MAX_DAYS = 366
# « Mes modules » montre les créneaux des 30 prochains jours (US-017, décision 6).
UPCOMING_DAYS = 30


@dataclass(frozen=True)
class SlotsResult:
    slots: list[EntSessionSlot]
    warnings: list[EntSlotConflict]


def _check_hours(starts_at: time | None, ends_at: time | None) -> tuple[time, time]:
    if starts_at is None or ends_at is None:
        raise InvalidInputError("Les heures de début et de fin sont obligatoires.")
    for moment in (starts_at, ends_at):
        if moment.second or moment.microsecond or moment.minute % STEP_MINUTES:
            raise InvalidInputError("Les heures se choisissent au quart d'heure (8 h 00, 8 h 15…).")
    if starts_at < EARLIEST or ends_at > LATEST:
        raise InvalidInputError("Un créneau se tient entre 6 h et 22 h.")
    if ends_at <= starts_at:
        raise InvalidInputError("L'heure de fin doit venir après l'heure de début.")
    return starts_at, ends_at


class BllSessionSlot:
    def __init__(
        self,
        dal: DalSessionSlot | None = None,
        sessions: DalTrainingSession | None = None,
        today: Callable[[], date] = local_today,
    ) -> None:
        self._dal = dal or DalSessionSlot()
        self._sessions = sessions or DalTrainingSession()
        self._today = today

    def my_upcoming(self, actor: EntActor) -> list[EntTrainerSlot]:
        """Les créneaux à venir du formateur connecté, d'aujourd'hui à dans 30
        jours. L'identifiant vient de la session de connexion, jamais de l'écran."""
        self._require(actor, {Role.TRAINER}, "Cette page est réservée aux formateurs.")
        today = self._today()
        return self._dal.trainer_slots(actor.user_id, today, today + timedelta(days=UPCOMING_DAYS))

    def list(self, actor: EntActor, session_id: UUID) -> list[EntSessionSlot]:
        self._require(actor, READERS, "Votre rôle ne permet pas de voir les horaires.")
        self._sessions.get(session_id)  # 404 si la session n'existe pas
        return self._dal.list(session_id)

    def add(
        self, actor: EntActor, session_id: UUID, day: date | None, until: date | None, weekdays_only: bool,
        starts_at: time | None, ends_at: time | None, module_id: UUID | None,
    ) -> SlotsResult:
        """Un créneau, ou le même chaque jour de `day` à `until` (US-016, décision 6A)."""
        self._require(actor, ARRANGERS, "Votre rôle ne permet pas d'organiser les horaires.")
        session = not_deleted(self._sessions.get(session_id), "Cette session est supprimée : restaurez-la d'abord.")
        if session.status is SessionStatus.CANCELLED:
            raise InvalidInputError("Cette session est annulée : elle ne reçoit plus de créneau.")
        starts_at, ends_at = _check_hours(starts_at, ends_at)
        trainer_id = self._check_module(session, module_id)
        days = self._days(session, day, until, weekdays_only)
        warnings = self._warnings(session_id, trainer_id, days, starts_at, ends_at, exclude=set())
        with acting_as(audit_actor(actor)):
            ids = self._dal.add_many(session_id, [(d, starts_at, ends_at, module_id) for d in days], actor.user_id)
        return SlotsResult([self._dal.get(i) for i in ids], warnings)

    def update(
        self, actor: EntActor, slot_id: UUID, day: date | None, starts_at: time | None, ends_at: time | None, module_id: UUID | None
    ) -> SlotsResult:
        self._require(actor, {Role.IT_ADMIN}, "Seul l'administrateur informatique modifie un créneau enregistré.")
        slot = self._dal.get(slot_id)
        session = self._sessions.get(slot.session_id)
        if session.status is SessionStatus.CANCELLED:
            raise InvalidInputError("Cette session est annulée : ses créneaux ne se modifient plus.")
        starts_at, ends_at = _check_hours(starts_at, ends_at)
        trainer_id = self._check_module(session, module_id)
        days = self._days(session, day, None, False)
        warnings = self._warnings(session.id, trainer_id, days, starts_at, ends_at, exclude={slot_id})
        with acting_as(audit_actor(actor)):
            self._dal.update(slot_id, days[0], starts_at, ends_at, module_id)
        return SlotsResult([self._dal.get(slot_id)], warnings)

    def remove(self, actor: EntActor, slot_id: UUID) -> None:
        self._require(actor, {Role.IT_ADMIN}, "Seul l'administrateur informatique retire un créneau.")
        self._dal.get(slot_id)
        with acting_as(audit_actor(actor)):
            self._dal.delete(slot_id)

    # --- Contrôles -------------------------------------------------------------

    def _check_module(self, session: EntTrainingSession, module_id: UUID | None) -> UUID | None:
        """Le formateur actuel du module, après avoir vérifié qu'il est de la formation."""
        if module_id is None:
            return None
        found = self._dal.module_trainer(module_id)
        if found is None or found[0] != session.training_id:
            raise InvalidInputError("Choisissez un module de la formation de cette session.")
        return found[1]

    @staticmethod
    def _days(session: EntTrainingSession, day: date | None, until: date | None, weekdays_only: bool) -> list[date]:
        if day is None:
            raise InvalidInputError("La date du créneau est obligatoire.")
        last = until or day
        if last < day:
            raise InvalidInputError("La dernière date de la répétition ne peut pas précéder la première.")
        if day < session.starts_on or last > session.ends_on:
            raise InvalidInputError("Un créneau se place dans les dates de la session.")
        if (last - day).days >= MAX_DAYS:
            raise InvalidInputError("Une répétition couvre au plus un an.")
        days = [day + timedelta(days=n) for n in range((last - day).days + 1)]
        if weekdays_only:
            days = [d for d in days if d.weekday() < 5]
        if not days:
            raise InvalidInputError("Aucun jour ouvrable dans cette plage de dates.")
        return days

    def _warnings(self, session_id, trainer_id, days, starts_at, ends_at, exclude) -> list[EntSlotConflict]:
        found: list[EntSlotConflict] = []
        for d in days:
            found += self._dal.conflicts(session_id, trainer_id, d, starts_at, ends_at, exclude)
        return found

    @staticmethod
    def _require(actor: EntActor, roles, message: str) -> None:
        if not actor.roles & frozenset(roles):
            raise ForbiddenError(message)
