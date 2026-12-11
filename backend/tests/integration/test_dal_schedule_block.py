"""Les horaires sur un vrai PostgreSQL (US-016) : chevauchements entre deux
sessions du même formateur, report qui décale, retrait journalisé."""

import uuid
from datetime import UTC, date, datetime, time

import pytest

from app.bll.bll_history import BllHistory
from app.bll.bll_schedule_block import BllScheduleBlock
from app.bll.bll_training import BllTraining
from app.bll.bll_user import AccountInput, BllUser
from app.dal.dal_audit import DalAudit
from app.dal.dal_schedule_block import DalScheduleBlock
from app.dal.dal_training import DalTraining
from app.dal.dal_training_session import DalTrainingSession
from app.dal.dal_user import DalUser
from app.entities.ent_user import EntActor, Role
from tests.integration.world import move_request, record_request
from tests.unit.fakes import FakeEmail

pytestmark = pytest.mark.integration

RAMP = uuid.UUID("0b1e0c3a-0000-4000-8000-000000000012")
TODAY = date(2026, 11, 30)


def test_blocks_overlap_shift_and_removal(session_factory) -> None:
    users = BllUser(dal=DalUser(session_factory), email=FakeEmail(), clock=lambda: datetime(2026, 11, 30, tzinfo=UTC))

    def account(badge, role):
        user = users.create_user(None, AccountInput(badge, "Prénom", badge, f"{uuid.uuid4()}@example.test", None, [role]))
        return user, EntActor(user_id=user.id, roles=frozenset({Role(role)}))

    _, admin = account("B61-61", "it_admin")
    paul, _ = account("B62-62", "trainer")
    trainings = BllTraining(DalTraining(session_factory))
    t1 = trainings.create_training(admin, f"Rampe A {uuid.uuid4().hex[:6]}", None, RAMP)
    t2 = trainings.create_training(admin, f"Rampe B {uuid.uuid4().hex[:6]}", None, RAMP)
    m1 = trainings.add_module(admin, t1.id, "Vitesses", None, paul.id)
    m2 = trainings.add_module(admin, t2.id, "Balisage", None, paul.id)

    dal_sessions = DalTrainingSession(session_factory)
    dal_blocks = DalScheduleBlock(session_factory)
    s1 = record_request(session_factory, admin, t1.id, date(2026, 12, 1), date(2026, 12, 4), TODAY)
    s2 = record_request(session_factory, admin, t2.id, date(2026, 12, 2), date(2026, 12, 2), TODAY)
    bll = BllScheduleBlock(dal_blocks, dal_sessions)

    week = [bll.add(admin, s1.id, date(2026, 12, d), time(8), time(12), m1.id).blocks[0] for d in (1, 2, 3, 4)]
    assert [s.day.day for s in week] == [1, 2, 3, 4]
    assert week[0].trainer_name == "Prénom B62-62 (B62-62)"

    # Le même formateur, le 2, de 10 h à 11 h, dans l'autre session : un avertissement.
    other = bll.add(admin, s2.id, date(2026, 12, 2), time(10), time(11), m2.id)
    assert [(w.session_id, w.day, w.same_session) for w in other.warnings] == [(s1.id, date(2026, 12, 2), False)]
    # Dans la même session, à cheval : un avertissement aussi, même sans module.
    same = bll.add(admin, s1.id, date(2026, 12, 3), time(11, 30), time(13), None)
    assert [w.same_session for w in same.warnings] == [True]

    # Décaler la demande de 7 jours décale les horaires ; trop court, c'est refusé.
    move_request(session_factory, admin, s1.request_id, date(2026, 12, 8), date(2026, 12, 11), TODAY)
    assert sorted({s.day.day for s in bll.list(admin, s1.id)}) == [8, 9, 10, 11]

    # Retirer un horaire : l'historique de la session le garde.
    removed = bll.list(admin, s1.id)[0]
    bll.remove(admin, removed.id)
    entries = BllHistory(DalAudit(session_factory)).history(admin, "training_sessions", str(s1.id))
    deletes = [e for e in entries if e.table_name == "schedule_blocks" and e.action.value == "delete"]
    assert deletes and deletes[0].before["day"] == removed.day.isoformat()
    shifted = [e for e in entries if e.table_name == "schedule_blocks" and e.action.value == "update"]
    assert len(shifted) == 5  # les cinq horaires décalés au report
    # L'historique raconte les horaires dans l'ordre des dates, à l'ajout comme au report.
    created = [e.after["day"] for e in entries if e.table_name == "schedule_blocks" and e.action.value == "create"]
    assert created[:4] == ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"]
    assert [e.after["day"] for e in shifted] == sorted(e.after["day"] for e in shifted)
