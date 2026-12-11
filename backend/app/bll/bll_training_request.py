"""Les règles des demandes de formation (US-014).

- Enregistrer : secrétaire, coordonnateur, chef de service, administrateur.
  Les dates de début et de fin sont obligatoires : enregistrer la demande crée
  sa session (US-039). Il n'y a ni validation, ni refus, ni classement sans
  suite ; l'état d'une demande est celui de sa session.
- Ajuster : secrétaire, coordonnateur, administrateur. C'est l'une des
  exceptions voulues à la règle « seul l'administrateur modifie » (PRD.md §2).
  Changer ses dates déplace sa session, avec les limites du report (US-039,
  décision 2) ; sa formation ne change plus (US-033, décision 5).
- Rien ne s'efface.
"""

from collections.abc import Callable
from datetime import date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from app.bll.bll_training import CATALOGUE_READERS, clean
from app.bll.bll_user import audit_actor
from app.bll.bll_visibility import visible
from app.core.config import settings
from app.core.exceptions import ForbiddenError, InvalidInputError
from app.dal.dal_audit import acting_as
from app.dal.dal_schedule_block import DalScheduleBlock
from app.dal.dal_schedule_template import DalScheduleTemplate
from app.dal.dal_training import DalTraining
from app.dal.dal_training_request import DalTrainingRequest
from app.entities.ent_training_request import (
    EntTrainingRequest,
    EntTrainingRequestInput,
    RequestState,
)
from app.entities.ent_schedule_template import EntScheduleCopy, EntScheduleTemplateBlock
from app.entities.ent_user import EntActor, Role

SERVICE_MAX = 150
TEXT_MAX = 2000
PARTICIPANTS_MIN, PARTICIPANTS_MAX = 1, 500

READERS = CATALOGUE_READERS
RECORDERS = frozenset({Role.SECRETARY, Role.COORDINATOR, Role.SERVICE_HEAD, Role.IT_ADMIN})
ADJUSTERS = frozenset({Role.SECRETARY, Role.COORDINATOR, Role.IT_ADMIN})


def local_today() -> date:
    """« Aujourd'hui » dans le calendrier de l'AAN, pas en UTC (E3-8)."""
    return datetime.now(ZoneInfo(settings.local_timezone)).date()


def working_days(starts_on: date, ends_on: date) -> list[date]:
    """Les jours du lundi au vendredi d'une session, dans l'ordre : le jour N de
    l'horaire type tombe sur le N-ième (US-036, décision 1)."""
    return [d for d in (starts_on + timedelta(days=n) for n in range((ends_on - starts_on).days + 1)) if d.weekday() < 5]


def place_template(
    template: list[EntScheduleTemplateBlock], starts_on: date, ends_on: date
) -> tuple[list[tuple[date, time, time, UUID | None]], list[int]]:
    """Les horaires à créer dans la session, et les jours de l'horaire type qui
    n'y tiennent pas (US-036, décision 2)."""
    days = working_days(starts_on, ends_on)
    placed, skipped = [], set()
    for block in template:
        if block.day_number <= len(days):
            placed.append((days[block.day_number - 1], block.starts_at, block.ends_at, block.module_id))
        else:
            skipped.add(block.day_number)
    return placed, sorted(skipped)


class BllTrainingRequest:
    def __init__(
        self,
        dal: DalTrainingRequest | None = None,
        trainings: DalTraining | None = None,
        today: Callable[[], date] = local_today,
        blocks: DalScheduleBlock | None = None,
        template: DalScheduleTemplate | None = None,
    ) -> None:
        self._dal = dal or DalTrainingRequest()
        self._trainings = trainings or DalTraining()
        self._blocks = blocks or DalScheduleBlock()
        self._template = template or DalScheduleTemplate()
        self._today = today

    def today(self) -> date:
        return self._today()

    def list(self, actor: EntActor, state: str | None = None) -> list[EntTrainingRequest]:
        self._require(actor, READERS, "Votre rôle ne permet pas de voir les demandes de formation.")
        wanted = None
        if state:
            try:
                wanted = RequestState(state)
            except ValueError as error:
                raise InvalidInputError("Cet état n'existe pas.") from error
        requests = self._dal.list()
        if wanted is None:
            return requests
        today = self._today()
        return [r for r in requests if r.state(today) is wanted]

    def get(self, actor: EntActor, request_id: UUID) -> EntTrainingRequest:
        self._require(actor, READERS, "Votre rôle ne permet pas de voir les demandes de formation.")
        return visible(actor, self._dal.get(request_id))

    def create(self, actor: EntActor, data: dict) -> EntTrainingRequest:
        return self.create_with_copy(actor, data)[0]

    def create_with_copy(self, actor: EntActor, data: dict) -> tuple[EntTrainingRequest, EntScheduleCopy]:
        """La demande et sa session (US-039, décision 1), avec l'horaire type de
        la formation recopié sur ses jours ouvrables (US-036)."""
        self._require(actor, RECORDERS, "Votre rôle ne permet pas d'enregistrer une demande de formation.")
        checked = self._validate(data)
        starts_on, ends_on = self._dates(data)
        placed, skipped = place_template(self._template.list(checked.training_id), starts_on, ends_on)
        with acting_as(audit_actor(actor)):
            request = self._dal.create(checked, starts_on, ends_on, actor.user_id, placed)
        # Les chevauchements découverts : le même formateur déjà pris dans une
        # autre session (décision 4). Ceux de l'horaire type avec lui-même se
        # voient déjà dans sa grille.
        warnings = []
        if request.session_id is not None:
            for block in self._blocks.list(request.session_id):
                if block.trainer_id is not None:
                    warnings += [
                        c for c in self._blocks.conflicts(request.session_id, block.trainer_id, block.day, block.starts_at, block.ends_at, {block.id})
                        if not c.same_session
                    ]
        return request, EntScheduleCopy(len(placed), skipped, warnings)

    def adjust(self, actor: EntActor, request_id: UUID, data: dict) -> EntTrainingRequest:
        self._require(actor, ADJUSTERS, "Votre rôle ne permet pas d'ajuster une demande de formation.")
        current = self._dal.get(request_id)  # 404 avant toute validation
        checked = self._validate(data)
        # Sa session porte sa formation (US-033, décision 5).
        if current.session_id is not None and checked.training_id != current.training_id:
            raise InvalidInputError("Cette demande a sa session : sa formation ne change plus.")
        dates = self._dates(data)
        moving = current.session_id is not None and dates != (current.starts_on, current.ends_on)
        if moving:
            self._check_move(actor, current, *dates)
        with acting_as(audit_actor(actor)):
            return self._dal.update(request_id, checked, current.session_id, dates if moving else None)

    def _check_move(self, actor: EntActor, current: EntTrainingRequest, starts_on: date, ends_on: date) -> None:
        """Les limites du report (US-015, US-016), reprises par US-039 (décision 2)."""
        state = current.state(self._today())
        if state is RequestState.FAILED:
            raise InvalidInputError("Sa session est échouée : ses dates ne changent plus.")
        if state is RequestState.FINISHED and Role.IT_ADMIN not in actor.roles:
            raise ForbiddenError("Cette formation est terminée : seul l'administrateur informatique peut changer ses dates.")
        # Les horaires se décalent comme le début (US-016, décision 1A) ; aucun
        # ne doit tomber après la nouvelle fin.
        shift = starts_on - current.starts_on
        for block in self._blocks.list(current.session_id):
            if block.day + shift > ends_on:
                moved = f", décalé au {(block.day + shift).strftime('%d/%m/%Y')}," if shift else ""
                raise InvalidInputError(
                    f"L'horaire du {block.day.strftime('%d/%m/%Y')}{moved} "
                    "tomberait après la nouvelle date de fin : "
                    "raccourcissez moins la formation, ou retirez d'abord cet horaire."
                )

    # --- Validation -----------------------------------------------------------

    def _validate(self, data: dict) -> EntTrainingRequestInput:
        service = clean(data.get("requesting_service") or "")
        if not service:
            raise InvalidInputError("Le service demandeur est obligatoire.")
        if len(service) > SERVICE_MAX:
            raise InvalidInputError(f"Le service demandeur ne doit pas dépasser {SERVICE_MAX} caractères.")
        received_on = data.get("received_on") or self._today()
        if received_on > self._today():
            raise InvalidInputError("La date de réception ne peut pas être dans le futur.")
        participants = data.get("expected_participants")
        if not isinstance(participants, int) or not PARTICIPANTS_MIN <= participants <= PARTICIPANTS_MAX:
            raise InvalidInputError(
                f"Le nombre de participants prévu doit aller de {PARTICIPANTS_MIN} à {PARTICIPANTS_MAX}."
            )
        comment = (data.get("comment") or "").strip() or None
        if comment is not None and len(comment) > TEXT_MAX:
            raise InvalidInputError(f"Le commentaire ne doit pas dépasser {TEXT_MAX} caractères.")
        training_id = data.get("training_id")
        if training_id is None or not self._trainings.training_exists(training_id):
            raise InvalidInputError("Choisissez une formation du catalogue.")
        return EntTrainingRequestInput(
            requesting_service=service,
            is_external=bool(data.get("is_external")),
            received_on=received_on,
            training_id=training_id,
            expected_participants=participants,
            comment=comment,
        )

    @staticmethod
    def _dates(data: dict) -> tuple[date, date]:
        starts_on, ends_on = data.get("starts_on"), data.get("ends_on")
        if starts_on is None or ends_on is None:
            raise InvalidInputError("Les dates de début et de fin de la formation sont obligatoires.")
        if ends_on < starts_on:
            raise InvalidInputError("La date de fin ne peut pas précéder la date de début.")
        return starts_on, ends_on

    @staticmethod
    def _require(actor: EntActor, roles, message: str) -> None:
        if not actor.roles & frozenset(roles):
            raise ForbiddenError(message)
