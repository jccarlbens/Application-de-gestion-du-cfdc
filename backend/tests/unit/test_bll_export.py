"""Les exports (US-029) : le contenu de chaque rapport, son écriture en Excel
et en PDF, relue."""

import io
import uuid
from datetime import UTC, date, datetime
from types import SimpleNamespace

import pytest
from openpyxl import load_workbook
from pypdf import PdfReader

from app.bll.bll_export import BllExport, format_nif, format_phone
from app.bll.bll_report_file import file_name, file_slug, to_pdf, to_xlsx
from app.core.exceptions import DeletedRecordError
from app.entities.ent_participant import EntEnrollment, EntParticipant, EntParticipantRecord
from app.entities.ent_report import ExportFormat, Orientation
from app.entities.ent_training_session import EntTrainingSession, SessionStatus
from app.entities.ent_user import EntActor, Role

TODAY = date(2026, 12, 3)
NOW = datetime(2026, 12, 3, 10, 30)
TRAINING = uuid.uuid4()
DOMAIN = uuid.uuid4()


def session(**kw) -> EntTrainingSession:
    values = dict(
        id=uuid.uuid4(), training_id=TRAINING, training_title="Conduite sur la rampe", request_id=None, request_service=None,
        label="Groupe A", starts_on=date(2026, 12, 1), ends_on=date(2026, 12, 5), status=SessionStatus.PLANNED,
        cancel_reason=None, planned_by_name="X", created_at=datetime(2026, 11, 1, tzinfo=UTC), domain_id=DOMAIN,
        domain_name="Sûreté-Sécurité", enrolled=2,
    )
    values.update(kw)
    return EntTrainingSession(**values)


def person(**kw) -> EntParticipant:
    values = dict(
        id=uuid.uuid4(), last_name="Étienne", first_name="Léa", job_title="Agente de piste", organization="AAN",
        is_external=False, nif="0001234567", cin="1234567890", phone="+50937001234", created_at=datetime(2026, 11, 1, tzinfo=UTC),
    )
    values.update(kw)
    return EntParticipant(**values)


def enrollment(p: EntParticipant, withdrawn=False) -> EntEnrollment:
    return EntEnrollment(
        id=uuid.uuid4(), session_id=uuid.uuid4(), participant=p, enrolled_by_name="X", enrolled_at=datetime(2026, 11, 2, tzinfo=UTC),
        withdrawn_at=datetime(2026, 11, 3, tzinfo=UTC) if withdrawn else None,
    )


class FakeSessions:
    def __init__(self, found=None, one=None) -> None:
        self.found = found or []
        self.one = one or session()
        self.calls = []

    def today(self):
        return TODAY

    def list(self, actor, **filters):
        self.calls.append(filters)
        return self.found

    def get(self, actor, session_id):
        return self.one


class FakeParticipants:
    """Comme la vraie BLL : les données personnelles retirées hors du coordonnateur et de l'administrateur."""

    def __init__(self, enrollments=None, record=None, sessions=None) -> None:
        self._enrollments = enrollments or []
        self._record = record
        self._sessions = sessions or []

    @staticmethod
    def _shown(actor, p):
        return p if actor.roles & {Role.COORDINATOR, Role.IT_ADMIN} else p.without_personal_data()

    def enrollments(self, actor, session_id):
        return [EntEnrollment(**{**e.__dict__, "participant": self._shown(actor, e.participant)}) for e in self._enrollments]

    def record(self, actor, participant_id):
        r = self._record
        return EntParticipantRecord(participant=self._shown(actor, r.participant), created_by_name=r.created_by_name), self._sessions


class FakeTrainings:
    def get_training(self, training_id):
        return SimpleNamespace(title="Conduite sur la rampe")

    def list_domains(self):
        return [SimpleNamespace(id=DOMAIN, name="Sûreté-Sécurité")]


class FakeUsers:
    def get_user(self, user_id):
        return SimpleNamespace(first_name="Lucie", last_name="Paul", badge="B01-11")


def bll(sessions=None, participants=None) -> BllExport:
    return BllExport(sessions or FakeSessions(), participants or FakeParticipants(), FakeTrainings(), FakeUsers(), clock=lambda: NOW)


def actor(role: Role) -> EntActor:
    return EntActor(user_id=uuid.uuid4(), roles=frozenset({role}))


# --- Le contenu -----------------------------------------------------------------


def test_the_sessions_report_follows_the_screen_and_its_filters() -> None:
    sessions = FakeSessions(found=[session(), session(label=None, ends_on=date(2026, 11, 2), starts_on=date(2026, 11, 1), enrolled=0)])
    report = bll(sessions).sessions(
        actor(Role.SECRETARY), training_id=TRAINING, period=(date(2026, 7, 1), None), domain_id=DOMAIN, statuses={"planned", "finished"}
    )
    assert sessions.calls == [{"training_id": TRAINING, "period": (date(2026, 7, 1), None), "domain_id": DOMAIN, "statuses": {"planned", "finished"}}]
    assert [c.title for c in report.columns] == ["Formation", "Libellé", "Domaine", "Début", "Fin", "Statut", "Inscrits"]
    assert report.rows[0] == ["Conduite sur la rampe", "Groupe A", "Sûreté-Sécurité", date(2026, 12, 1), date(2026, 12, 5), "Planifiée", 2]
    assert report.rows[1][5] == "Terminée"
    assert report.details == [
        "Formation : Conduite sur la rampe", "Période : à partir du 01/07/2026", "Domaine : Sûreté-Sécurité",
        "Statut : Planifiées et terminées", "2 session(s)",
    ]
    assert report.orientation is Orientation.LANDSCAPE
    assert report.file_stem == "sessions-2026-12-03"
    assert report.edited_by == "Lucie Paul (B01-11)"


def test_without_filters_the_report_says_all_dates_and_statuses() -> None:
    report = bll().sessions(actor(Role.DIRECTION))
    assert report.details == ["Période : toutes les dates", "Statut : Tous les statuts", "0 session(s)"]


@pytest.mark.parametrize(("role", "personal"), [
    (Role.SECRETARY, False), (Role.SERVICE_HEAD, False), (Role.DIRECTION, False), (Role.COORDINATOR, True), (Role.IT_ADMIN, True),
])
def test_personal_data_only_for_the_coordinator_and_the_administrator(role: Role, personal: bool) -> None:
    lea, gone = person(), person(last_name="Absent", nif="0009999999", cin=None)
    participants = FakeParticipants(enrollments=[enrollment(lea), enrollment(gone, withdrawn=True)])
    report = bll(participants=participants).enrollments(actor(role), uuid.uuid4())
    titles = [c.title for c in report.columns]
    assert ("NIF" in titles) is personal
    assert len(report.rows) == 1  # le retiré n'y est pas
    assert report.rows[0][:5] == ["Étienne", "Léa", "Interne", "AAN", "Agente de piste"]
    if personal:
        assert report.rows[0][5:] == ["000-123-456-7", "1234567890", "+509 37 00 1234"]
    flat = " ".join(str(v) for v in report.rows[0]) + " ".join(report.details)
    assert ("0001234567" in flat or "000-123-456-7" in flat) is personal
    assert report.file_stem == "participants-conduite-sur-la-rampe-2026-12-01"
    assert report.details[:2] == ["Formation : Conduite sur la rampe — Groupe A", "Dates : du 01/12/2026 au 05/12/2026 — Planifiée"]


def test_the_history_follows_the_participant_record() -> None:
    lea = person(is_external=True, organization="Air Caraïbes")
    record = EntParticipantRecord(participant=lea, created_by_name="X")
    sessions = [session(status=SessionStatus.CANCELLED), session(starts_on=date(2026, 3, 2), ends_on=date(2026, 3, 2))]
    participants = FakeParticipants(record=record, sessions=sessions)
    for role, personal in [(Role.SECRETARY, False), (Role.COORDINATOR, True)]:
        report = bll(participants=participants).participant(actor(role), lea.id)
        assert report.details[:2] == ["Participant : Étienne Léa", "Externe — Air Caraïbes · Agente de piste"]
        assert any("NIF 000-123-456-7" in d for d in report.details) is personal
        assert [r[4] for r in report.rows] == ["Annulée", "Terminée"]
        assert report.orientation is Orientation.PORTRAIT
        assert report.file_stem == "historique-etienne-lea"


def test_a_deleted_record_is_not_exported_even_by_the_administrator() -> None:
    deleted = datetime(2026, 12, 1, tzinfo=UTC)
    with pytest.raises(DeletedRecordError, match="ne s'exporte pas"):
        bll(FakeSessions(one=session(deleted_at=deleted))).enrollments(actor(Role.IT_ADMIN), uuid.uuid4())
    record = EntParticipantRecord(participant=person(deleted_at=deleted), created_by_name="X")
    with pytest.raises(DeletedRecordError, match="ne s'exporte pas"):
        bll(participants=FakeParticipants(record=record)).participant(actor(Role.IT_ADMIN), uuid.uuid4())


def test_formats() -> None:
    assert format_nif("0001234567") == "000-123-456-7"
    assert format_nif(None) == ""
    assert format_phone("+50937001234") == "+509 37 00 1234"
    assert file_slug("historique", "Étienne-Désir", "Marie Ève") == "historique-etienne-desir-marie-eve"
    assert file_slug("", "  ") == "export"


# --- L'écriture, relue ----------------------------------------------------------


def _report():
    participants = FakeParticipants(enrollments=[enrollment(person()) for _ in range(60)])
    return bll(participants=participants).enrollments(actor(Role.COORDINATOR), uuid.uuid4())


def test_the_excel_file_has_a_header_row_and_real_dates() -> None:
    report = bll(FakeSessions(found=[session()])).sessions(actor(Role.SECRETARY))
    sheet = load_workbook(io.BytesIO(to_xlsx(report))).active
    values = [[c.value for c in row] for row in sheet.iter_rows()]
    assert values[0][0] == "AAN — CUFDC — Liste des sessions"
    assert values[4][0] == "Édité le 03/12/2026 à 10:30 par Lucie Paul (B01-11)"
    header = values.index(["Formation", "Libellé", "Domaine", "Début", "Fin", "Statut", "Inscrits"])
    row = sheet[header + 2]
    assert isinstance(row[3].value, datetime) and row[3].value.date() == date(2026, 12, 1)
    assert row[3].number_format == "DD/MM/YYYY"
    assert row[6].value == 2


def test_an_empty_excel_file_says_so() -> None:
    sheet = load_workbook(io.BytesIO(to_xlsx(bll().sessions(actor(Role.SECRETARY))))).active
    assert "Aucune session ne correspond." in [row[0].value for row in sheet.iter_rows()]


def test_the_pdf_is_a4_with_accents_page_numbers_and_headings_on_every_page() -> None:
    report = _report()
    reader = PdfReader(io.BytesIO(to_pdf(report)))
    pages = [p.extract_text() for p in reader.pages]
    assert len(pages) >= 2
    first = reader.pages[0].mediabox
    assert (round(float(first.width)), round(float(first.height))) == (842, 595)  # A4 paysage
    assert "AAN — CUFDC" in pages[0]
    assert "Participants de la session" in pages[0]
    assert "Étienne" in pages[0] and "Léa" in pages[0]
    for number, text in enumerate(pages, start=1):
        assert "Prénom" in text  # la ligne de titres se répète
        assert f"Page {number} / {len(pages)}" in text
        assert "Édité le 03/12/2026 à 10:30 par Lucie Paul (B01-11)" in text


def test_file_names() -> None:
    report = _report()
    assert file_name(report, ExportFormat.PDF) == "participants-conduite-sur-la-rampe-2026-12-01.pdf"
    assert file_name(report, ExportFormat.XLSX).endswith(".xlsx")
