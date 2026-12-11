"""Les règles des demandes de correction (US-021).

- Demander : secrétaire, coordonnateur, chef de service, formateur (PRD.md
  §5) ; la direction ne demande pas ; l'administrateur corrige directement.
- Le formateur ne vise que ses modules et ses sessions (celles où il a un
  horaire), avec ses horaires et leurs inscrits (US-021, décision 3).
- Une demande se range sous la fiche qui contient ce qu'elle vise : un module
  sous sa formation, un horaire ou une inscription sous sa session.
- Une demande est lue par son auteur, l'administrateur et le coordonnateur ;
  l'historique de la fiche dit le fait, sans le texte (décision 2).
- L'auteur annule sa demande tant qu'elle est en attente ; elle reste visible.
"""

from collections.abc import Callable
from datetime import UTC, date, datetime
from uuid import UUID

from app.bll.bll_deletion import DELETABLE, BllDeletion, check_reason
from app.bll.bll_training import clean
from app.bll.bll_user import audit_actor
from app.core.exceptions import ForbiddenError, InvalidInputError, RecordNotFoundError
from app.dal.dal_audit import acting_as
from app.dal.dal_correction import DalCorrection
from app.dal.dal_deletion import DalDeletion
from app.dal.dal_participant import DalParticipant
from app.dal.dal_schedule_block import DalScheduleBlock
from app.dal.dal_training import DalTraining
from app.dal.dal_training_request import DalTrainingRequest
from app.dal.dal_training_session import DalTrainingSession
from app.entities.ent_correction import (
    CorrectionKind,
    CorrectionStatus,
    CorrectionTarget,
    EntCorrectionInput,
    EntCorrectionRequest,
)
from app.entities.ent_training_session import EntTrainingSession
from app.entities.ent_user import EntActor, Role

TEXT_MAX = 2000
REQUESTERS = frozenset({Role.SECRETARY, Role.COORDINATOR, Role.SERVICE_HEAD, Role.TRAINER})
# Ceux qui voient tout le catalogue et visent n'importe quelle fiche.
_FULL_REQUESTERS = frozenset({Role.SECRETARY, Role.COORDINATOR, Role.SERVICE_HEAD})
# Lire toutes les demandes (US-022, décision 1) ; décider : l'administrateur seul.
ALL_READERS = frozenset({Role.IT_ADMIN, Role.COORDINATOR})
DECIDERS = frozenset({Role.IT_ADMIN})


def _day(value: date) -> str:
    return value.strftime("%d/%m/%Y")


def _session_label(s: EntTrainingSession) -> str:
    label = f" — {s.label}" if s.label else ""
    return f"session « {s.training_title}{label} » (du {_day(s.starts_on)} au {_day(s.ends_on)})"


def _hour(value) -> str:
    return f"{value.hour} h {value.minute:02d}"


class _Dals:
    """Les fiches qu'une demande peut viser."""

    def __init__(self, factory: Callable | None = None) -> None:
        args = (factory,) if factory else ()
        self.factory = args
        self.trainings = DalTraining(*args)
        self.requests = DalTrainingRequest(*args)
        self.sessions = DalTrainingSession(*args)
        self.blocks = DalScheduleBlock(*args)
        self.participants = DalParticipant(*args)


class BllCorrection:
    def __init__(
        self,
        dal: DalCorrection | None = None,
        targets: _Dals | None = None,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        deletions: DalDeletion | None = None,
    ) -> None:
        self._dal = dal or DalCorrection()
        self._targets = targets or _Dals()
        self._clock = clock
        self._deletions = deletions or DalDeletion(*self._targets.factory)

    @staticmethod
    def targets_for(session_factory) -> _Dals:
        return _Dals(session_factory)

    def create(self, actor: EntActor, target_type: str | None, target_id: UUID | None, kind: str | None, text: str | None) -> EntCorrectionRequest:
        self._require(actor, REQUESTERS, "Votre rôle ne permet pas de demander une correction.")
        try:
            target = CorrectionTarget(target_type or "")
        except ValueError as error:
            raise InvalidInputError("Choisissez ce que concerne la demande.") from error
        try:
            wanted = CorrectionKind(kind or "")
        except ValueError as error:
            raise InvalidInputError("Choisissez « modification » ou « suppression ».") from error
        body = (text or "").strip()
        if not body:
            raise InvalidInputError("Décrivez la correction demandée.")
        if len(body) > TEXT_MAX:
            raise InvalidInputError(f"La demande ne doit pas dépasser {TEXT_MAX} caractères.")
        if target_id is None:
            raise InvalidInputError("Choisissez ce que concerne la demande.")
        label, subject_type, subject_id = self._resolve(actor, target, target_id)
        data = EntCorrectionInput(target, target_id, label, subject_type, subject_id, wanted, body)
        with acting_as(audit_actor(actor)):
            return self._dal.create(data, actor.user_id)

    def mine(self, actor: EntActor) -> list[EntCorrectionRequest]:
        self._require(actor, REQUESTERS, "Votre rôle ne permet pas de demander une correction.")
        return self._dal.list_by_requester(actor.user_id)

    def cancel(self, actor: EntActor, request_id: UUID) -> EntCorrectionRequest:
        self._require(actor, REQUESTERS, "Votre rôle ne permet pas de demander une correction.")
        request = self._dal.get(request_id)
        if request.requested_by != actor.user_id:
            raise ForbiddenError("Seul l'auteur d'une demande peut l'annuler.")
        if request.status is not CorrectionStatus.PENDING:
            raise InvalidInputError("Cette demande n'est plus en attente : elle ne s'annule plus.")
        with acting_as(audit_actor(actor)):
            return self._dal.cancel(request_id)

    # --- Traiter les demandes (US-022) ----------------------------------------

    def all(self, actor: EntActor, status: str | None) -> list[EntCorrectionRequest]:
        self._require(actor, ALL_READERS, "Votre rôle ne permet pas de voir toutes les demandes de correction.")
        wanted = None
        if status:
            try:
                wanted = CorrectionStatus(status)
            except ValueError as error:
                raise InvalidInputError("Ce statut n'existe pas.") from error
        return self._dal.list_all(wanted)

    def pending_count(self, actor: EntActor) -> int:
        self._require(actor, DECIDERS, "Seul l'administrateur informatique traite les demandes de correction.")
        return self._dal.count_pending()

    def decide(self, actor: EntActor, request_id: UUID, status: str | None, reason: str | None, note: str | None) -> EntCorrectionRequest:
        """Valider (« corrigée », mot facultatif) ou refuser (motif obligatoire) une
        demande en attente ; la décision est définitive (US-022, décision 4)."""
        self._require(actor, DECIDERS, "Seul l'administrateur informatique traite les demandes de correction.")
        if status not in (CorrectionStatus.CORRECTED.value, CorrectionStatus.REFUSED.value):
            raise InvalidInputError("Choisissez « corrigée » ou « refusée ».")
        decision = CorrectionStatus(status)
        request = self._dal.get(request_id)
        if request.status is not CorrectionStatus.PENDING:
            raise InvalidInputError("Cette demande n'est plus en attente : sa décision est définitive.")
        if decision is CorrectionStatus.CORRECTED and request.kind is CorrectionKind.DELETION:
            # Un horaire ou un inscrit se retirent avec le geste existant, puis la
            # demande se valide ; une des cinq fiches se supprime et se valide d'un
            # coup (« Supprimer la fiche et valider »), sauf si c'est déjà fait (US-023).
            deletable = request.target_type.value in DELETABLE
            if deletable and not self._deletions.is_deleted(request.target_type.value, request.target_id):
                raise InvalidInputError("Utilisez « Supprimer la fiche et valider » pour cette demande de suppression.")
        reason = (reason or "").strip() or None
        note = (note or "").strip() or None
        if decision is CorrectionStatus.REFUSED and reason is None:
            raise InvalidInputError("Un refus demande un motif.")
        for value in (reason, note):
            if value is not None and len(value) > TEXT_MAX:
                raise InvalidInputError(f"Le texte ne doit pas dépasser {TEXT_MAX} caractères.")
        if decision is CorrectionStatus.CORRECTED:
            reason = None
        else:
            note = None
        with acting_as(audit_actor(actor)):
            return self._dal.decide(request_id, decision, actor.user_id, self._clock(), reason, note)

    def delete_and_validate(self, actor: EntActor, request_id: UUID, reason: str | None, note: str | None) -> EntCorrectionRequest:
        """Supprimer la fiche visée et valider la demande, dans la même transaction (US-023)."""
        self._require(actor, DECIDERS, "Seul l'administrateur informatique traite les demandes de correction.")
        request = self._dal.get(request_id)
        if request.status is not CorrectionStatus.PENDING:
            raise InvalidInputError("Cette demande n'est plus en attente : sa décision est définitive.")
        if request.kind is not CorrectionKind.DELETION or request.target_type.value not in DELETABLE:
            raise InvalidInputError("Cette demande ne vise pas une fiche à supprimer.")
        text = check_reason(reason, "Une suppression")
        note = (note or "").strip() or None
        BllDeletion(self._deletions).check_deletable(request.target_type.value, request.target_id)
        with acting_as(audit_actor(actor)):
            self._deletions.mark(request.target_type.value, request.target_id, actor.user_id, self._clock(), text,
                                 validates=request.id, note=note)
        return self._dal.get(request_id)

    # --- La fiche visée -------------------------------------------------------

    def _resolve(self, actor: EntActor, target: CorrectionTarget, target_id: UUID) -> tuple[str, str, UUID]:
        """Le libellé de ce qui est visé et la fiche sous laquelle la demande se
        range ; refuse au formateur ce qui n'est pas à lui."""
        t = self._targets
        trainer_only = not (actor.roles & _FULL_REQUESTERS)
        if trainer_only and target in (CorrectionTarget.TRAINING, CorrectionTarget.TRAINING_REQUEST, CorrectionTarget.PARTICIPANT):
            raise ForbiddenError("Un formateur ne demande une correction que sur ses modules et ses sessions.")
        try:
            if target is CorrectionTarget.TRAINING:
                training = t.trainings.get_training(target_id)
                return f"Formation « {training.title} »", "trainings", training.id
            if target is CorrectionTarget.MODULE:
                module = t.trainings.get_module(target_id)
                if trainer_only and (module.trainer is None or module.trainer.id != actor.user_id):
                    raise ForbiddenError("Ce module n'est pas l'un des vôtres.")
                training = t.trainings.get_training(module.training_id)
                return f"Module « {module.title} » de la formation « {training.title} »", "trainings", training.id
            if target is CorrectionTarget.TRAINING_REQUEST:
                request = t.requests.get(target_id)
                return (f"Demande de formation du service « {request.requesting_service} », reçue le {_day(request.received_on)}",
                        "training_requests", request.id)
            if target is CorrectionTarget.TRAINING_SESSION:
                session = t.sessions.get(target_id)
                self._check_trainer_session(actor, trainer_only, session.id)
                label = _session_label(session)
                return label[0].upper() + label[1:], "training_sessions", session.id
            if target is CorrectionTarget.SCHEDULE_BLOCK:
                block = t.blocks.get(target_id)
                if trainer_only and block.trainer_id != actor.user_id:
                    raise ForbiddenError("Cet horaire n'est pas l'un des vôtres.")
                session = t.sessions.get(block.session_id)
                return (f"Horaire du {_day(block.day)}, {_hour(block.starts_at)} – {_hour(block.ends_at)}, {_session_label(session)}",
                        "training_sessions", session.id)
            if target is CorrectionTarget.PARTICIPANT:
                person = t.participants.get(target_id)
                return f"Participant {person.last_name} {person.first_name}", "participants", person.id
            enrollment = t.participants.get_enrollment(target_id)
            self._check_trainer_session(actor, trainer_only, enrollment.session_id)
            session = t.sessions.get(enrollment.session_id)
            person = enrollment.participant
            return (f"Inscription de {person.last_name} {person.first_name}, {_session_label(session)}",
                    "training_sessions", session.id)
        except RecordNotFoundError as error:
            raise InvalidInputError("Ce que vise la demande n'existe pas.") from error

    def _check_trainer_session(self, actor: EntActor, trainer_only: bool, session_id: UUID) -> None:
        if trainer_only and session_id not in self._targets.participants.trainer_session_ids(actor.user_id, date.min):
            raise ForbiddenError("Cette session n'est pas l'une des vôtres.")

    @staticmethod
    def _require(actor: EntActor, roles, message: str) -> None:
        if not actor.roles & frozenset(roles):
            raise ForbiddenError(message)
