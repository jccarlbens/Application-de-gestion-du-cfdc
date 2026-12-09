"""Le bilan de la vue d'ensemble (US-030) : son contenu, passé par la vraie
`BllOverview` (rôles, période), et son écriture à plusieurs sections."""

import io
import uuid
from datetime import date, datetime
from types import SimpleNamespace

import pytest
from openpyxl import load_workbook
from pypdf import PdfReader

from app.bll.bll_export import BllExport
from app.bll.bll_overview import BllOverview
from app.bll.bll_report_file import file_name, to_pdf, to_xlsx
from app.core.exceptions import ForbiddenError, InvalidInputError
from app.entities.ent_overview import EntDomainFigures, EntOverviewFigures, EntRequestToPlan, EntUpcomingSession
from app.entities.ent_report import ExportFormat, Orientation
from app.entities.ent_user import EntActor, Role

TODAY = date(2026, 12, 3)


class FakeDal:
    def __init__(self, empty: bool = False) -> None:
        self.empty = empty
        self.periods = []

    def figures(self, period_from, period_to, today):
        self.periods.append((period_from, period_to))
        if self.empty:
            return EntOverviewFigures(0, 0, 0, 0, 0, 0, 0, 0, [])
        return EntOverviewFigures(
            sessions_held=5, people_trained=40, people_trained_internal=31, people_trained_external=9, enrollments=47,
            requests_received=6, requests_received_internal=4, requests_received_external=2,
            by_domain=[EntDomainFigures(uuid.uuid4(), "Sûreté-Sécurité", 3, 25, 29), EntDomainFigures(uuid.uuid4(), "Accueil", 2, 18, 18)],
        )

    def requests_to_plan(self):
        if self.empty:
            return []
        return [EntRequestToPlan(uuid.uuid4(), "Service de sûreté", False, date(2026, 11, 20), "Conduite sur la rampe", 12)]

    def upcoming_sessions(self, today, until):
        if self.empty:
            return []
        return [EntUpcomingSession(uuid.uuid4(), "Accueil des passagers", None, "Accueil", date(2026, 12, 8), date(2026, 12, 9), 7)]


class FakeUsers:
    def get_user(self, user_id):
        return SimpleNamespace(first_name="Daniel", last_name="Direction", badge="B01-01")


def bll(dal=None) -> BllExport:
    overview = BllOverview(dal or FakeDal(), today=lambda: TODAY)
    return BllExport(object(), object(), object(), FakeUsers(), clock=lambda: datetime(2026, 12, 3, 16, 5), overview=overview)


def actor(role: Role) -> EntActor:
    return EntActor(user_id=uuid.uuid4(), roles=frozenset({role}))


def test_the_report_follows_the_screen() -> None:
    report = bll().overview(actor(Role.DIRECTION), date(2026, 10, 1), date(2026, 12, 31))
    assert report.title == "Bilan de la vue d'ensemble"
    assert report.details == ["Période : du 01/10/2026 au 31/12/2026"]
    assert [s.title for s in report.sections] == [
        "Chiffres de la période",
        "Par domaine",
        "Demandes à planifier au 03/12/2026",
        "Sessions en cours et à venir au 03/12/2026 (30 jours)",
    ]
    figures, domains, pending, upcoming = report.sections
    assert figures.rows == [
        ["Sessions tenues", 5, None, None],
        ["Personnes formées", 40, 31, 9],
        ["Inscriptions", 47, None, None],
        ["Demandes reçues", 6, 4, 2],
        ["Demandes à planifier au 03/12/2026", 1, None, None],
    ]
    assert "une personne formée compte une fois" in figures.note
    assert domains.rows == [["Sûreté-Sécurité", 3, 25, 29], ["Accueil", 2, 18, 18]]
    assert "compte dans chacun" in domains.note
    assert pending.rows == [["Conduite sur la rampe", "Service de sûreté", "Interne", date(2026, 11, 20), 12]]
    assert upcoming.rows == [["Accueil des passagers", None, "Accueil", date(2026, 12, 8), date(2026, 12, 9), 7]]
    assert report.orientation is Orientation.PORTRAIT
    assert file_name(report, ExportFormat.PDF) == "bilan-2026-10-01-au-2026-12-31.pdf"
    assert report.edited_by == "Daniel Direction (B01-01)"


def test_the_current_month_is_the_default_period() -> None:
    dal = FakeDal()
    report = bll(dal).overview(actor(Role.COORDINATOR))
    assert dal.periods == [(date(2026, 12, 1), date(2026, 12, 31))]
    assert report.file_stem == "bilan-2026-12-01-au-2026-12-31"


@pytest.mark.parametrize("role", [Role.SECRETARY, Role.TRAINER])
def test_secretary_and_trainer_cannot_export_it(role: Role) -> None:
    with pytest.raises(ForbiddenError):
        bll().overview(actor(role))


def test_a_start_after_the_end_is_refused() -> None:
    with pytest.raises(InvalidInputError):
        bll().overview(actor(Role.DIRECTION), date(2026, 12, 31), date(2026, 10, 1))


def test_an_empty_period_says_so() -> None:
    report = bll(FakeDal(empty=True)).overview(actor(Role.DIRECTION), date(2026, 1, 1), date(2026, 1, 31))
    _, domains, pending, upcoming = report.sections
    assert (domains.rows, domains.note, domains.empty_text) == ([], "", "Aucune session tenue sur cette période.")
    assert pending.empty_text == "Aucune demande à planifier."
    assert upcoming.empty_text == "Aucune session en cours ni prévue d'ici le 02/01/2027."


def test_a_report_with_several_sections_has_no_single_columns() -> None:
    report = bll().overview(actor(Role.DIRECTION))
    with pytest.raises(ValueError):
        report.rows  # noqa: B018


def test_the_excel_file_stacks_the_sections_on_one_sheet() -> None:
    report = bll().overview(actor(Role.DIRECTION), date(2026, 10, 1), date(2026, 12, 31))
    book = load_workbook(io.BytesIO(to_xlsx(report)))
    assert len(book.worksheets) == 1
    sheet = book.active
    first = [row[0].value for row in sheet.iter_rows()]
    for title in ("Chiffres de la période", "Par domaine", "Demandes à planifier au 03/12/2026"):
        assert title in first
    header = first.index("Chiffres de la période") + 1
    assert [c.value for c in sheet[header + 1]][:4] == ["Indicateur", "Total", "Internes", "Externes"]
    assert sheet.cell(row=header + 1, column=1).font.bold
    assert [c.value for c in sheet[header + 3]][:4] == ["Personnes formées", 40, 31, 9]
    received = first.index("Conduite sur la rampe") + 1
    assert isinstance(sheet.cell(row=received, column=4).value, datetime)
    assert sheet.cell(row=received, column=4).number_format == "DD/MM/YYYY"
    assert sheet.auto_filter.ref is None
    assert sheet.freeze_panes is None


def test_the_pdf_is_a_portrait_page_with_every_section() -> None:
    report = bll().overview(actor(Role.DIRECTION), date(2026, 10, 1), date(2026, 12, 31))
    pages = PdfReader(io.BytesIO(to_pdf(report))).pages
    assert (round(pages[0].mediabox.width), round(pages[0].mediabox.height)) == (595, 842)
    text = "\n".join(p.extract_text() for p in pages)
    for expected in (
        "AAN — CUFDC", "Bilan de la vue d'ensemble", "Période : du 01/10/2026 au 31/12/2026",
        "Chiffres de la période", "Par domaine", "Sûreté-Sécurité", "Demandes à planifier au 03/12/2026",
        "Sessions en cours et à venir au 03/12/2026 (30 jours)", "Accueil des passagers", "20/11/2026",
        "compte dans chacun", "Édité le 03/12/2026 à 16:05 par Daniel Direction (B01-01)", f"Page 1 / {len(pages)}",
    ):
        assert expected in text, expected


def test_the_route_passes_the_period_and_answers_a_file() -> None:
    from fastapi.testclient import TestClient

    from app.api.v1.exports import get_bll_export
    from app.api.v1.security import get_current_actor
    from app.main import app

    dal = FakeDal()
    app.dependency_overrides[get_current_actor] = lambda: actor(Role.DIRECTION)
    app.dependency_overrides[get_bll_export] = lambda: bll(dal)
    try:
        client = TestClient(app)
        pdf = client.get("/api/v1/overview/export?format=pdf&from=2026-10-01&to=2026-12-31")
        reversed_ = client.get("/api/v1/overview/export?format=xlsx&from=2026-12-31&to=2026-10-01")
    finally:
        app.dependency_overrides.clear()
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    assert pdf.headers["content-disposition"] == 'attachment; filename="bilan-2026-10-01-au-2026-12-31.pdf"'
    assert dal.periods == [(date(2026, 10, 1), date(2026, 12, 31))]
    assert reversed_.status_code == 422
