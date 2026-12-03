"""Les exports (US-029) : la liste des sessions, les participants d'une
session, l'historique d'un participant.

**Chaque export passe par la lecture de l'écran** (`BllTrainingSession.list`,
`BllParticipant.enrollments`, `BllParticipant.record`) : mêmes rôles (pas le
formateur), mêmes fiches supprimées écartées, et NIF, CIN et téléphone déjà
retirés sauf pour le coordonnateur et l'administrateur. Un export ne peut donc
pas montrer plus que l'écran (affinage de l'Epic 6, Q6). Une fiche supprimée ne
s'exporte pas, administrateur compris (décision 4). Rien n'est écrit au journal.
"""

from collections.abc import Callable
from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

import phonenumbers

from app.bll.bll_participant import SEES_PERSONAL_DATA, BllParticipant
from app.bll.bll_report_file import file_slug, french_date
from app.bll.bll_training_session import BllTrainingSession
from app.core.config import settings
from app.core.exceptions import DeletedRecordError
from app.dal.dal_training import DalTraining
from app.dal.dal_user import DalUser
from app.entities.ent_participant import EntParticipant
from app.entities.ent_report import ColumnKind, EntColumn, EntReport, Orientation
from app.entities.ent_training_session import EntTrainingSession
from app.entities.ent_user import EntActor

STATUS_LABELS = {"planned": "Planifiée", "finished": "Terminée", "cancelled": "Annulée"}
STATUS_FILTER_LABELS = {
    frozenset(): "Tous les statuts",
    frozenset({"planned", "finished"}): "Planifiées et terminées",
    frozenset({"planned"}): "Planifiées",
    frozenset({"finished"}): "Terminées",
    frozenset({"cancelled"}): "Annulées",
}
NOT_EXPORTED = "Une fiche supprimée ne s'exporte pas."

DATE = ColumnKind.DATE


def format_nif(nif: str | None) -> str:
    """« 0001234567 » → « 000-123-456-7 », comme à l'écran."""
    if not nif:
        return ""
    return f"{nif[:3]}-{nif[3:6]}-{nif[6:9]}-{nif[9:]}" if len(nif) == 10 else nif


def format_phone(phone: str | None) -> str:
    if not phone:
        return ""
    try:
        return phonenumbers.format_number(phonenumbers.parse(phone, None), phonenumbers.PhoneNumberFormat.INTERNATIONAL)
    except phonenumbers.NumberParseException:
        return phone


def _origin(p: EntParticipant) -> str:
    return "Externe" if p.is_external else "Interne"


def _session_name(s: EntTrainingSession) -> str:
    return f"{s.training_title} — {s.label}" if s.label else s.training_title


def _dates(starts_on: date, ends_on: date) -> str:
    return f"le {french_date(starts_on)}" if starts_on == ends_on else f"du {french_date(starts_on)} au {french_date(ends_on)}"


class BllExport:
    def __init__(
        self,
        sessions: BllTrainingSession | None = None,
        participants: BllParticipant | None = None,
        trainings: DalTraining | None = None,
        users: DalUser | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._sessions = sessions or BllTrainingSession()
        self._participants = participants or BllParticipant()
        self._trainings = trainings or DalTraining()
        self._users = users or DalUser()
        self._clock = clock or (lambda: datetime.now(ZoneInfo(settings.local_timezone)))

    # --- La liste des sessions (la recherche de US-028) ---------------------------

    def sessions(
        self,
        actor: EntActor,
        training_id: UUID | None = None,
        period: tuple[date | None, date | None] | None = None,
        domain_id: UUID | None = None,
        statuses: set[str] | None = None,
    ) -> EntReport:
        found = self._sessions.list(actor, training_id=training_id, period=period, domain_id=domain_id, statuses=statuses)
        today = self._sessions.today()
        return self._report(
            actor,
            title="Liste des sessions",
            details=self._filters(training_id, period, domain_id, statuses) + [f"{len(found)} session(s)"],
            columns=[
                EntColumn("Formation", weight=3), EntColumn("Libellé", weight=2), EntColumn("Domaine", weight=2),
                EntColumn("Début", DATE, 1.1), EntColumn("Fin", DATE, 1.1), EntColumn("Statut", weight=1.1),
                EntColumn("Inscrits", ColumnKind.NUMBER, 0.8),
            ],
            rows=[
                [s.training_title, s.label, s.domain_name, s.starts_on, s.ends_on, STATUS_LABELS[s.display_status(today)], s.enrolled]
                for s in found
            ],
            orientation=Orientation.LANDSCAPE,
            file_stem=file_slug("sessions", self._clock().date().isoformat()),
            empty_text="Aucune session ne correspond.",
        )

    def _filters(self, training_id, period, domain_id, statuses) -> list[str]:
        lines = []
        if training_id is not None:
            lines.append(f"Formation : {self._trainings.get_training(training_id).title}")
        start, end = period or (None, None)
        if start and end:
            lines.append(f"Période : du {french_date(start)} au {french_date(end)}")
        elif start:
            lines.append(f"Période : à partir du {french_date(start)}")
        elif end:
            lines.append(f"Période : jusqu'au {french_date(end)}")
        else:
            lines.append("Période : toutes les dates")
        if domain_id is not None:
            name = next((d.name for d in self._trainings.list_domains() if d.id == domain_id), None)
            if name:
                lines.append(f"Domaine : {name}")
        lines.append(f"Statut : {STATUS_FILTER_LABELS.get(frozenset(statuses or ()), ', '.join(sorted(statuses or ())))}")
        return lines

    # --- Les participants d'une session ---------------------------------------------

    def enrollments(self, actor: EntActor, session_id: UUID) -> EntReport:
        session = self._sessions.get(actor, session_id)
        if session.deleted_at is not None:
            raise DeletedRecordError(NOT_EXPORTED)
        active = [e for e in self._participants.enrollments(actor, session_id) if not e.is_withdrawn]
        personal = bool(actor.roles & SEES_PERSONAL_DATA)
        columns = [
            EntColumn("Nom", weight=2), EntColumn("Prénom", weight=2), EntColumn("Interne / Externe", weight=1.4),
            EntColumn("Organisation", weight=2.4), EntColumn("Fonction", weight=2.4),
        ]
        if personal:
            columns += [EntColumn("NIF", weight=1.5), EntColumn("CIN", weight=1.5), EntColumn("Téléphone", weight=1.8)]
        rows = []
        for e in active:
            p = e.participant
            row = [p.last_name, p.first_name, _origin(p), p.organization, p.job_title]
            if personal:
                row += [format_nif(p.nif), p.cin or "", format_phone(p.phone)]
            rows.append(row)
        status = STATUS_LABELS[session.display_status(self._sessions.today())]
        return self._report(
            actor,
            title="Participants de la session",
            details=[
                f"Formation : {_session_name(session)}",
                f"Dates : {_dates(session.starts_on, session.ends_on)} — {status}",
                f"{len(active)} inscrit(s). Une personne inscrite est réputée présente.",
            ],
            columns=columns,
            rows=rows,
            orientation=Orientation.LANDSCAPE,
            file_stem=file_slug("participants", session.training_title, session.starts_on.isoformat()),
            empty_text="Aucun inscrit.",
        )

    # --- L'historique d'un participant ----------------------------------------------

    def participant(self, actor: EntActor, participant_id: UUID) -> EntReport:
        record, sessions = self._participants.record(actor, participant_id)
        p = record.participant
        if p.deleted_at is not None:
            raise DeletedRecordError(NOT_EXPORTED)
        details = [
            f"Participant : {p.last_name} {p.first_name}",
            f"{_origin(p)} — {p.organization} · {p.job_title}",
        ]
        personal = [
            f"NIF {format_nif(p.nif)}" if p.nif else "",
            f"CIN {p.cin}" if p.cin else "",
            format_phone(p.phone),
        ]
        if actor.roles & SEES_PERSONAL_DATA and any(personal):
            details.append(" · ".join(x for x in personal if x))
        details.append(f"{len(sessions)} session(s)")
        today = self._sessions.today()
        return self._report(
            actor,
            title="Historique de formation",
            details=details,
            columns=[
                EntColumn("Formation", weight=3), EntColumn("Libellé", weight=2), EntColumn("Début", DATE, 1.2),
                EntColumn("Fin", DATE, 1.2), EntColumn("Statut", weight=1.2),
            ],
            rows=[[s.training_title, s.label, s.starts_on, s.ends_on, STATUS_LABELS[s.display_status(today)]] for s in sessions],
            orientation=Orientation.PORTRAIT,
            file_stem=file_slug("historique", p.last_name, p.first_name),
            empty_text="Aucune session.",
        )

    # --- Commun ----------------------------------------------------------------------

    def _report(self, actor: EntActor, **fields) -> EntReport:
        user = self._users.get_user(actor.user_id)
        return EntReport(
            edited_by=f"{user.first_name} {user.last_name} ({user.badge})",
            edited_at=self._clock(),
            **fields,
        )
