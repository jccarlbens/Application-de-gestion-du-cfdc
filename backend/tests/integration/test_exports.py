"""Les exports sur un vrai PostgreSQL (US-029) : ils passent par les lectures
de l'écran, donc les données personnelles suivent le rôle ; rien au journal."""

import io
import uuid
from datetime import UTC, date, datetime

import pytest
from openpyxl import load_workbook
from pypdf import PdfReader
from sqlalchemy import func, select

from app.bll.bll_export import BllExport
from app.bll.bll_participant import BllParticipant
from app.bll.bll_report_file import to_pdf, to_xlsx
from app.bll.bll_training_session import BllTrainingSession
from app.core.exceptions import ForbiddenError
from app.dal.dal_audit import AuditLogModel
from app.dal.dal_participant import DalParticipant
from app.dal.dal_training import DalTraining
from app.dal.dal_training_request import DalTrainingRequest
from app.dal.dal_training_session import DalTrainingSession
from app.dal.dal_user import DalUser
from app.entities.ent_user import EntActor, Role
from tests.integration.world import World

pytestmark = pytest.mark.integration

RAMP = uuid.UUID("0b1e0c3a-0000-4000-8000-000000000012")
TODAY = date(2031, 6, 15)


def exports(factory) -> BllExport:
    sessions = BllTrainingSession(DalTrainingSession(factory), DalTraining(factory), DalTrainingRequest(factory), today=lambda: TODAY)
    participants = BllParticipant(DalParticipant(factory), DalTrainingSession(factory), today=lambda: TODAY)
    return BllExport(sessions, participants, DalTraining(factory), DalUser(factory), clock=lambda: datetime(2031, 6, 15, 9, 0))


def test_exports_follow_the_role_and_write_nothing_to_the_journal(session_factory) -> None:
    world = World(session_factory, "B84-84")
    as_ = lambda role: EntActor(user_id=world.user.id, roles=frozenset({role}))  # noqa: E731
    ramp = world.training(RAMP)
    session = world.session(ramp, date(2031, 6, 1), date(2031, 6, 3))
    lea, gone = world.person(), world.person()
    world.enroll(session, lea)
    world.enroll(session, gone, withdrawn=True)
    with session_factory() as db:
        before = db.scalar(select(func.count()).select_from(AuditLogModel))

    bll = exports(session_factory)
    secretary = bll.enrollments(as_(Role.SECRETARY), session.id)
    coordinator = bll.enrollments(as_(Role.COORDINATOR), session.id)
    assert len(secretary.rows) == len(coordinator.rows) == 1
    assert "NIF" not in [c.title for c in secretary.columns]
    nif = lea.nif
    assert nif not in to_xlsx(secretary).decode("latin-1")
    sheet = load_workbook(io.BytesIO(to_xlsx(coordinator))).active
    assert any(f"{nif[:3]}-{nif[3:6]}" in str(c.value) for row in sheet.iter_rows() for c in row if c.value)
    secretary_pdf = "".join(p.extract_text() for p in PdfReader(io.BytesIO(to_pdf(secretary))).pages)
    assert f"{nif[:3]}-{nif[3:6]}" not in secretary_pdf

    history = bll.participant(as_(Role.SECRETARY), lea.id)
    assert [r[0] for r in history.rows] == [ramp.title]
    listing = bll.sessions(as_(Role.DIRECTION), training_id=ramp.id)
    assert [(r[0], r[6]) for r in listing.rows] == [(ramp.title, 1)]

    with pytest.raises(ForbiddenError):
        bll.enrollments(as_(Role.TRAINER), session.id)
    with session_factory() as db:
        assert db.scalar(select(func.count()).select_from(AuditLogModel)) == before
