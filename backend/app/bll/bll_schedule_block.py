"""Les règles des horaires (US-016, revues par US-035).

- Ajouter, déplacer, étirer, retirer : coordonnateur, chef de service du CUFDC,
  administrateur (PRD.md §5, « Organiser les horaires »), à tout moment, tant
  que la session n'est ni échouée ni supprimée (US-035, décision 1 : une
  exception voulue à « seul l'administrateur modifie », PRD.md §2).
- Heures à l'heure ou à la demi-heure, entre 7 h et 17 h : la grille de la
  fiche de la session (US-035, décisions 2 et 3) ; date dans les dates de la
  session ; module facultatif, de la formation de la session.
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
from app.dal.dal_schedule_block import DalScheduleBlock
from app.dal.dal_training_session import DalTrainingSession
from app.entities.ent_schedule_block import EntScheduleBlock, EntScheduleConflict, EntTrainerScheduleBlock
from app.entities.ent_training_session import EntTrainingSession, SessionStatus
from app.entities.ent_user import EntActor, Role

READERS = CATALOGUE_READERS
ARRANGERS = frozenset({Role.COORDINATOR, Role.SERVICE_HEAD, Role.IT_ADMIN})
EARLIEST, LATEST = time(7, 0), time(17, 0)
STEP_MINUTES = 30
# « Mes modules » montre les horaires des 30 prochains jours (US-017, décision 6).
UPCOMING_DAYS = 30
OFF_GRID = "Un horaire commence et finit à l'heure ou à la demi-heure, entre 7 h et 17 h."


@dataclass(frozen=True)
class BlocksResult:
    blocks: list[EntScheduleBlock]
    warnings: list[EntScheduleConflict]


def _check_hours(starts_at: time | None, ends_at: time | None) -> tuple[time, time]:
    if starts_at is None or ends_at is None:
        raise InvalidInputError("Les heures de début et de fin sont obligatoires.")
    on_grid = all(not (m.second or m.microsecond or m.minute % STEP_MINUTES) for m in (starts_at, ends_at))
    if not on_grid or starts_at < EARLIEST or ends_at > LATEST:
        raise InvalidInputError(OFF_GRID)
    if ends_at <= starts_at:
        raise InvalidInputError("L'heure de fin doit venir après l'heure de début.")
    return starts_at, ends_at


class BllScheduleBlock:
    def __init__(
        self,
        dal: DalScheduleBlock | None = None,
        sessions: DalTrainingSession | None = None,
        today: Callable[[], date] = local_today,
    ) -> None:
        self._dal = dal or DalScheduleBlock()
        self._sessions = sessions or DalTrainingSession()
        self._today = today

    def my_upcoming(self, actor: EntActor) -> list[EntTrainerScheduleBlock]:
        """Les horaires à venir du formateur connecté, d'aujourd'hui à dans 30
        jours. L'identifiant vient de la session de connexion, jamais de l'écran."""
        self._require(actor, {Role.TRAINER}, "Cette page est réservée aux formateurs.")
        today = self._today()
        return self._dal.trainer_blocks(actor.user_id, today, today + timedelta(days=UPCOMING_DAYS))

    def list(self, actor: EntActor, session_id: UUID) -> list[EntScheduleBlock]:
        self._require(actor, READERS, "Votre rôle ne permet pas de voir les horaires.")
        self._sessions.get(session_id)  # 404 si la session n'existe pas
        return self._dal.list(session_id)

    def add(
        self, actor: EntActor, session_id: UUID, day: date | None,
        starts_at: time | None, ends_at: time | None, module_id: UUID | None,
    ) -> BlocksResult:
        self._require(actor, ARRANGERS, "Votre rôle ne permet pas d'organiser les horaires.")
        session = self._open_session(session_id)
        starts_at, ends_at = _check_hours(starts_at, ends_at)
        trainer_id = self._check_module(session, module_id)
        day = self._check_day(session, day)
        warnings = self._dal.conflicts(session_id, trainer_id, day, starts_at, ends_at, set())
        with acting_as(audit_actor(actor)):
            block_id = self._dal.add(session_id, day, starts_at, ends_at, module_id, actor.user_id)
        return BlocksResult([self._dal.get(block_id)], warnings)

    def update(
        self, actor: EntActor, block_id: UUID, day: date | None, starts_at: time | None, ends_at: time | None, module_id: UUID | None
    ) -> BlocksResult:
        """Déplacer ou étirer un horaire dans la grille (US-035, décision 1)."""
        self._require(actor, ARRANGERS, "Votre rôle ne permet pas d'organiser les horaires.")
        block = self._dal.get(block_id)
        session = self._open_session(block.session_id)
        starts_at, ends_at = _check_hours(starts_at, ends_at)
        trainer_id = self._check_module(session, module_id)
        day = self._check_day(session, day)
        warnings = self._dal.conflicts(session.id, trainer_id, day, starts_at, ends_at, {block_id})
        with acting_as(audit_actor(actor)):
            self._dal.update(block_id, day, starts_at, ends_at, module_id)
        return BlocksResult([self._dal.get(block_id)], warnings)

    def remove(self, actor: EntActor, block_id: UUID) -> None:
        self._require(actor, ARRANGERS, "Votre rôle ne permet pas d'organiser les horaires.")
        self._open_session(self._dal.get(block_id).session_id)
        with acting_as(audit_actor(actor)):
            self._dal.delete(block_id)

    # --- Contrôles -------------------------------------------------------------

    def _check_module(self, session: EntTrainingSession, module_id: UUID | None) -> UUID | None:
        """Le formateur actuel du module, après avoir vérifié qu'il est de la formation."""
        if module_id is None:
            return None
        found = self._dal.module_trainer(module_id)
        if found is None or found[0] != session.training_id:
            raise InvalidInputError("Choisissez un module de la formation de cette session.")
        return found[1]

    def _open_session(self, session_id: UUID) -> EntTrainingSession:
        session = not_deleted(self._sessions.get(session_id), "Cette session est supprimée : restaurez-la d'abord.")
        if session.status is SessionStatus.FAILED:
            raise InvalidInputError("Cette session est échouée : ses horaires ne changent plus.")
        return session

    @staticmethod
    def _check_day(session: EntTrainingSession, day: date | None) -> date:
        if day is None:
            raise InvalidInputError("La date de l'horaire est obligatoire.")
        if not session.starts_on <= day <= session.ends_on:
            raise InvalidInputError("Un horaire se place dans les dates de la session.")
        return day

    @staticmethod
    def _require(actor: EntActor, roles, message: str) -> None:
        if not actor.roles & frozenset(roles):
            raise ForbiddenError(message)
