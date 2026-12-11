"""Les règles des participants et de leurs inscriptions (US-018).

- Une personne inscrite à une session est réputée présente ; un absent est
  retiré, avec un motif, par ceux qui inscrivent : c'est la troisième
  exception voulue à « seul l'administrateur modifie » (PRD.md §2).
- Inscrire, retirer : secrétaire, coordonnateur, chef de service,
  administrateur, sur une session planifiée ; sur une session terminée,
  l'administrateur seul (PRD.md §7) ; sur une session échouée, personne.
- Réinscrire une personne retirée de la même session : l'administrateur seul.
- Le NIF, le CIN et le téléphone ne sortent du serveur que pour le
  coordonnateur et l'administrateur (PRD.md §7) : `_shown` les retire pour
  les autres rôles, à chaque réponse.
"""

import re
import unicodedata
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

import phonenumbers

from app.bll.bll_training import CATALOGUE_READERS, clean
from app.bll.bll_training_request import local_today
from app.bll.bll_user import audit_actor
from app.bll.bll_visibility import not_deleted, visible
from app.core.exceptions import ForbiddenError, InvalidInputError
from app.dal.dal_audit import acting_as
from app.dal.dal_participant import DalParticipant
from app.dal.dal_training_session import DalTrainingSession
from app.entities.ent_participant import (
    EntEnrolledName,
    EntEnrollment,
    EntMyScheduleBlock,
    EntParticipant,
    EntParticipantInput,
    EntParticipantRecord,
    EntParticipantRow,
)
from app.entities.ent_training_session import EntTrainingSession
from app.entities.ent_user import EntActor, Role

NAME_MAX = 100
TEXT_MAX = 150
REASON_MAX = 2000
SEARCH_MIN = 2
SEARCH_LIMIT = 10
PAGE_SIZE = 50
RECENT_DAYS = 30
DEFAULT_COUNTRY = "HT"

READERS = CATALOGUE_READERS
ENROLLERS = frozenset({Role.SECRETARY, Role.COORDINATOR, Role.SERVICE_HEAD, Role.IT_ADMIN})
SEES_PERSONAL_DATA = frozenset({Role.COORDINATOR, Role.IT_ADMIN})


def search_key(*parts: str) -> str:
    """Le texte sans accents ni majuscules, espaces simples : « Hérold  JOSEPH » → « herold joseph »."""
    text = " ".join(parts)
    text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    return " ".join(text.casefold().split())


def number_digits(value: str | None, label: str) -> str | None:
    """Un NIF ou un CIN : 10 chiffres ; tirets et espaces acceptés puis retirés."""
    raw = (value or "").strip()
    if not raw:
        return None
    digits = re.sub(r"[\s-]", "", raw)
    if not re.fullmatch(r"\d{10}", digits):
        example = " (000-000-000-0)" if label == "NIF" else ""
        raise InvalidInputError(f"Le {label} doit compter 10 chiffres{example}.")
    return digits


def phone_number(number: str | None, country: str | None) -> str | None:
    """Le téléphone, vérifié selon les règles du pays choisi, au format international."""
    raw = (number or "").strip()
    if not raw:
        return None
    region = (country or DEFAULT_COUNTRY).upper()
    if region not in phonenumbers.SUPPORTED_REGIONS:
        raise InvalidInputError("Choisissez le pays du numéro de téléphone.")
    try:
        parsed = phonenumbers.parse(raw, region)
    except phonenumbers.NumberParseException as error:
        raise InvalidInputError("Ce numéro de téléphone n'est pas valide pour le pays choisi.") from error
    if not phonenumbers.is_valid_number(parsed):
        raise InvalidInputError("Ce numéro de téléphone n'est pas valide pour le pays choisi.")
    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)


class BllParticipant:
    def __init__(
        self,
        dal: DalParticipant | None = None,
        sessions: DalTrainingSession | None = None,
        today: Callable[[], date] = local_today,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._dal = dal or DalParticipant()
        self._sessions = sessions or DalTrainingSession()
        self._today = today
        self._clock = clock

    # --- Retrouver une personne -----------------------------------------------

    def lookup(self, actor: EntActor, nif: str | None, cin: str | None) -> EntParticipant | None:
        """Retrouver une personne par son NIF ou son CIN, sans lui renvoyer le numéro (Q1)."""
        self._require(actor, ENROLLERS, "Votre rôle ne permet pas d'inscrire des participants.")
        nif_digits = number_digits(nif, "NIF")
        cin_digits = number_digits(cin, "CIN")
        if (nif_digits is None) == (cin_digits is None):
            raise InvalidInputError("Tapez le NIF ou le CIN de la personne.")
        found = self._dal.find_by_number(nif=nif_digits, cin=cin_digits)
        # Une fiche supprimée ne se retrouve plus (US-023).
        return self._shown(actor, found) if found and found.deleted_at is None else None

    def search(self, actor: EntActor, query: str | None) -> list[EntParticipant]:
        self._require(actor, ENROLLERS, "Votre rôle ne permet pas d'inscrire des participants.")
        key = search_key(query or "")
        if len(key) < SEARCH_MIN:
            return []
        return [self._shown(actor, p) for p in self._dal.search(key, SEARCH_LIMIT)]

    # --- L'écran « Participants » (US-019) ------------------------------------

    def page(self, actor: EntActor, query: str | None, offset: int = 0) -> tuple[list[EntParticipantRow], bool]:
        """50 participants par nom, et s'il en reste. 10 chiffres tapés cherchent
        un NIF ou un CIN (décision 2) ; sinon, dès 2 lettres, le nom."""
        self._require(actor, READERS, "Votre rôle ne permet pas de voir les participants.")
        raw = (query or "").strip()
        digits = re.sub(r"[\s-]", "", raw)
        number = digits if re.fullmatch(r"\d{10}", digits) else None
        key = search_key(raw) if number is None and len(search_key(raw)) >= SEARCH_MIN else None
        rows = self._dal.page(key, number, max(offset, 0), PAGE_SIZE + 1)
        shown = [EntParticipantRow(self._shown(actor, r.participant), r.session_count) for r in rows[:PAGE_SIZE]]
        return shown, len(rows) > PAGE_SIZE

    def record(self, actor: EntActor, participant_id: UUID) -> tuple[EntParticipantRecord, list[EntTrainingSession]]:
        """La fiche et ses sessions (inscriptions actives), les plus récentes d'abord."""
        self._require(actor, READERS, "Votre rôle ne permet pas de voir les participants.")
        record = self._dal.record(participant_id)
        visible(actor, record.participant)
        sessions = self._sessions.list_by_ids(self._dal.active_session_ids(participant_id))
        return replace(record, participant=self._shown(actor, record.participant)), sessions

    def correct(self, actor: EntActor, participant_id: UUID, data: dict) -> EntParticipant:
        """L'administrateur corrige la fiche, avec les règles de l'inscription (décision 4)."""
        self._require(actor, {Role.IT_ADMIN}, "Seul l'administrateur informatique corrige la fiche d'un participant.")
        self._dal.get(participant_id)
        checked = self._validate(data)
        for number, label in ((checked.nif, "NIF"), (checked.cin, "CIN")):
            other = self._dal.find_by_number(**{label.lower(): number}) if number else None
            if other is not None and other.id != participant_id:
                raise InvalidInputError(f"Ce {label} est déjà celui d'une autre personne enregistrée.")
        with acting_as(audit_actor(actor)):
            return self._dal.update(participant_id, checked, search_key(checked.last_name, checked.first_name))

    # --- « Mes sessions » du formateur (US-020) --------------------------------

    def my_sessions(
        self, actor: EntActor
    ) -> list[tuple[EntTrainingSession, list[EntMyScheduleBlock], list[EntEnrolledName]]]:
        """Les sessions du formateur connecté : à venir ou en cours, de la plus
        proche à la plus lointaine ; puis terminées depuis 30 jours au plus, de
        la plus récente à la plus ancienne. L'identifiant vient de la session de
        connexion, jamais de l'écran ; des inscrits, seuls le prénom et le nom."""
        self._require(actor, {Role.TRAINER}, "Cette page est réservée aux formateurs.")
        today = self._today()
        ids = self._dal.trainer_session_ids(actor.user_id, today - timedelta(days=RECENT_DAYS))
        sessions = self._sessions.list_by_ids(ids)
        current = sorted((s for s in sessions if s.ends_on >= today), key=lambda s: (s.starts_on, s.ends_on))
        past = sorted((s for s in sessions if s.ends_on < today), key=lambda s: (s.ends_on, s.starts_on), reverse=True)
        blocks = self._dal.trainer_blocks(actor.user_id, ids)
        names = self._dal.enrolled_names(ids)
        return [
            (s, [x for x in blocks if x.session_id == s.id], [n for n in names if n.session_id == s.id])
            for s in current + past
        ]

    # --- Inscriptions ---------------------------------------------------------

    def enrollments(self, actor: EntActor, session_id: UUID) -> list[EntEnrollment]:
        """Toutes les inscriptions, retirées comprises : l'écran ne montre que les
        actives, mais l'historique a besoin du nom des retirés."""
        self._require(actor, READERS, "Votre rôle ne permet pas de voir les participants d'une session.")
        self._sessions.get(session_id)
        return [self._shown_enrollment(actor, e) for e in self._dal.enrollments(session_id)]

    def enroll(
        self, actor: EntActor, session_id: UUID, participant_id: UUID | None = None, participant: dict | None = None
    ) -> EntEnrollment:
        self._require(actor, ENROLLERS, "Votre rôle ne permet pas d'inscrire des participants.")
        session = not_deleted(self._sessions.get(session_id), "Cette session est supprimée : restaurez-la d'abord.")
        self._check_session(actor, session, "inscrire quelqu'un")
        if (participant_id is None) == (participant is None):
            raise InvalidInputError("Choisissez une personne déjà enregistrée, ou remplissez sa fiche.")
        new = None
        if participant_id is not None:
            self._dal.get(participant_id)
            existing = [e for e in self._dal.enrollments(session_id) if e.participant.id == participant_id]
            if any(not e.is_withdrawn for e in existing):
                raise InvalidInputError("Cette personne est déjà inscrite à cette session.")
            if existing and Role.IT_ADMIN not in actor.roles:
                raise ForbiddenError(
                    "Cette personne a été retirée de cette session : seul l'administrateur informatique peut la réinscrire."
                )
        else:
            new = self._validate(participant)
            for number, label in ((new.nif, "NIF"), (new.cin, "CIN")):
                existing = self._dal.find_by_number(**{label.lower(): number}) if number else None
                if existing is not None and existing.deleted_at is not None:
                    raise InvalidInputError(
                        f"Ce {label} est celui d'une fiche supprimée : demandez à l'administrateur informatique de la restaurer."
                    )
                if existing is not None:
                    raise InvalidInputError(
                        f"Ce {label} est déjà celui d'une personne enregistrée : retrouvez-la par son numéro."
                    )
        with acting_as(audit_actor(actor)):
            enrollment = self._dal.enroll(
                session_id, actor.user_id, participant_id=participant_id, new_participant=new,
                search_key=search_key(new.last_name, new.first_name) if new else None,
            )
        return self._shown_enrollment(actor, enrollment)

    def withdraw(self, actor: EntActor, enrollment_id: UUID, reason: str | None) -> EntEnrollment:
        self._require(actor, ENROLLERS, "Votre rôle ne permet pas de retirer un participant.")
        enrollment = self._dal.get_enrollment(enrollment_id)
        if enrollment.is_withdrawn:
            raise InvalidInputError("Cette personne a déjà été retirée de la session.")
        self._check_session(actor, self._sessions.get(enrollment.session_id), "retirer quelqu'un")
        reason = (reason or "").strip()
        if not reason:
            raise InvalidInputError("Un retrait demande un motif.")
        if len(reason) > REASON_MAX:
            raise InvalidInputError(f"Le motif ne doit pas dépasser {REASON_MAX} caractères.")
        with acting_as(audit_actor(actor)):
            return self._shown_enrollment(actor, self._dal.withdraw(enrollment_id, actor.user_id, reason, self._clock()))

    # --- Règles ---------------------------------------------------------------

    def _check_session(self, actor: EntActor, session: EntTrainingSession, action: str) -> None:
        status = session.display_status(self._today())
        if status == "failed":
            raise InvalidInputError(f"Cette session est échouée : on ne peut plus y {action}.")
        if status == "finished" and Role.IT_ADMIN not in actor.roles:
            raise ForbiddenError(
                f"Cette session est terminée : seul l'administrateur informatique peut encore y {action}."
            )

    def _validate(self, data: dict) -> EntParticipantInput:
        is_external = bool(data.get("is_external"))
        last_name = self._text(data.get("last_name"), "Le nom", NAME_MAX)
        first_name = self._text(data.get("first_name"), "Le prénom", NAME_MAX)
        job_title = self._text(data.get("job_title"), "La fonction", TEXT_MAX)
        organization = self._text(data.get("organization"), "L'entreprise" if is_external else "Le service", TEXT_MAX)
        nif = number_digits(data.get("nif"), "NIF")
        cin = number_digits(data.get("cin"), "CIN")
        if nif is None and cin is None:
            raise InvalidInputError("Saisissez le NIF ou le CIN (au moins l'un des deux).")
        phone = phone_number(data.get("phone"), data.get("phone_country"))
        return EntParticipantInput(
            last_name=last_name, first_name=first_name, job_title=job_title, organization=organization,
            is_external=is_external, nif=nif, cin=cin, phone=phone,
        )

    @staticmethod
    def _text(value: str | None, label: str, maximum: int) -> str:
        text = clean(value or "")
        if not text:
            raise InvalidInputError(f"{label} est obligatoire.")
        if len(text) > maximum:
            raise InvalidInputError(f"{label} ne doit pas dépasser {maximum} caractères.")
        return text

    @staticmethod
    def _shown(actor: EntActor, participant: EntParticipant) -> EntParticipant:
        return participant if actor.roles & SEES_PERSONAL_DATA else participant.without_personal_data()

    def _shown_enrollment(self, actor: EntActor, enrollment: EntEnrollment) -> EntEnrollment:
        return replace(enrollment, participant=self._shown(actor, enrollment.participant))

    @staticmethod
    def _require(actor: EntActor, roles, message: str) -> None:
        if not actor.roles & frozenset(roles):
            raise ForbiddenError(message)
