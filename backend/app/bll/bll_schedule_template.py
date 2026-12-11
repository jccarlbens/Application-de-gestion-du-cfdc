"""L'horaire type d'une formation (US-036).

- Le préparer et le modifier : secrétaire, coordonnateur, chef de service du
  CUFDC, administrateur (`TRAINING_WRITERS`), à tout moment, tant que la
  formation n'est pas supprimée (US-036, décision 3 : une exception voulue à
  « seul l'administrateur modifie », PRD.md §2).
- Mêmes heures que la grille d'une session (US-035) ; un jour numéroté de 1 à
  `MAX_DAYS` ; module facultatif, de la formation.
- Recopié dans la session d'une nouvelle demande de formation, sur ses jours
  ouvrables (`bll_training_request.place_template`, décisions 1 et 2).
"""

from __future__ import annotations

from datetime import time
from uuid import UUID

from app.bll.bll_schedule_block import _check_hours
from app.bll.bll_training import CATALOGUE_READERS, TRAINING_WRITERS
from app.bll.bll_user import audit_actor
from app.bll.bll_visibility import not_deleted, visible
from app.core.exceptions import ForbiddenError, InvalidInputError
from app.dal.dal_audit import acting_as
from app.dal.dal_schedule_template import DalScheduleTemplate
from app.dal.dal_training import DalTraining
from app.entities.ent_schedule_template import EntScheduleTemplateBlock
from app.entities.ent_training import EntTraining
from app.entities.ent_user import EntActor

READERS = CATALOGUE_READERS
WRITERS = TRAINING_WRITERS
MAX_DAYS = 30


class BllScheduleTemplate:
    def __init__(self, dal: DalScheduleTemplate | None = None, trainings: DalTraining | None = None) -> None:
        self._dal = dal or DalScheduleTemplate()
        self._trainings = trainings or DalTraining()

    def list(self, actor: EntActor, training_id: UUID) -> list[EntScheduleTemplateBlock]:
        self._require(actor, READERS, "Votre rôle ne permet pas de voir le catalogue.")
        visible(actor, self._trainings.get_training(training_id))  # 404, ou 410 hors administrateur
        return self._dal.list(training_id)

    def add(
        self, actor: EntActor, training_id: UUID, day_number: int | None,
        starts_at: time | None, ends_at: time | None, module_id: UUID | None,
    ) -> EntScheduleTemplateBlock:
        self._require(actor, WRITERS, "Votre rôle ne permet pas de préparer l'horaire type.")
        training = self._open_training(training_id)
        starts_at, ends_at = _check_hours(starts_at, ends_at)
        day_number = self._check_day(day_number)
        self._check_module(training, module_id)
        with acting_as(audit_actor(actor)):
            block_id = self._dal.add(training_id, day_number, starts_at, ends_at, module_id, actor.user_id)
        return self._dal.get(block_id)

    def update(
        self, actor: EntActor, block_id: UUID, day_number: int | None,
        starts_at: time | None, ends_at: time | None, module_id: UUID | None,
    ) -> EntScheduleTemplateBlock:
        self._require(actor, WRITERS, "Votre rôle ne permet pas de préparer l'horaire type.")
        block = self._dal.get(block_id)
        training = self._open_training(block.training_id)
        starts_at, ends_at = _check_hours(starts_at, ends_at)
        day_number = self._check_day(day_number)
        self._check_module(training, module_id)
        with acting_as(audit_actor(actor)):
            self._dal.update(block_id, day_number, starts_at, ends_at, module_id)
        return self._dal.get(block_id)

    def remove(self, actor: EntActor, block_id: UUID) -> None:
        self._require(actor, WRITERS, "Votre rôle ne permet pas de préparer l'horaire type.")
        self._open_training(self._dal.get(block_id).training_id)
        with acting_as(audit_actor(actor)):
            self._dal.delete(block_id)

    # --- Contrôles -------------------------------------------------------------

    def _open_training(self, training_id: UUID) -> EntTraining:
        return not_deleted(self._trainings.get_training(training_id), "Cette formation est supprimée : restaurez-la d'abord.")

    @staticmethod
    def _check_day(day_number: int | None) -> int:
        if day_number is None or not 1 <= day_number <= MAX_DAYS:
            raise InvalidInputError(f"Le jour de l'horaire type va de 1 à {MAX_DAYS}.")
        return day_number

    def _check_module(self, training: EntTraining, module_id: UUID | None) -> None:
        if module_id is not None and self._dal.module_training(module_id) != training.id:
            raise InvalidInputError("Choisissez un module de cette formation.")

    @staticmethod
    def _require(actor: EntActor, roles, message: str) -> None:
        if not actor.roles & frozenset(roles):
            raise ForbiddenError(message)
