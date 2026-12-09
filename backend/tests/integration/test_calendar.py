"""Le calendrier sur un vrai PostgreSQL (US-017) : une longue session sur le mois
du milieu, le filtre par domaine, les prochains créneaux du formateur."""

import uuid
from datetime import UTC, date, datetime, time

import pytest

from app.bll.bll_session_slot import BllSessionSlot
from app.bll.bll_training import BllTraining
from app.bll.bll_training_session import BllTrainingSession
from app.bll.bll_user import AccountInput, BllUser, audit_actor
from app.dal.dal_audit import acting_as
from app.dal.dal_session_slot import DalSessionSlot
from app.dal.dal_training import DalTraining
from app.dal.dal_training_session import DalTrainingSession
from app.dal.dal_user import DalUser
from app.entities.ent_user import EntActor, Role
from tests.integration.world import record_request
from tests.unit.fakes import FakeEmail

pytestmark = pytest.mark.integration

RAMP = uuid.UUID("0b1e0c3a-0000-4000-8000-000000000012")  # Sûreté-Sécurité
PROTOCOL = uuid.UUID("0b1e0c3a-0000-4000-8000-000000000021")  # Accueil
SAFETY = uuid.UUID("0b1e0c3a-0000-4000-8000-000000000010")
TODAY = date(2026, 11, 30)


def test_calendar_period_domain_and_trainer_slots(session_factory) -> None:
    users = BllUser(dal=DalUser(session_factory), email=FakeEmail(), clock=lambda: datetime(2026, 11, 30, tzinfo=UTC))

    def account(badge, role):
        user = users.create_user(None, AccountInput(badge, "Prénom", badge, f"{uuid.uuid4()}@example.test", None, [role]))
        return user, EntActor(user_id=user.id, roles=frozenset({Role(role)}))

    _, admin = account("B71-71", "it_admin")
    paul, as_paul = account("B72-72", "trainer")
    rose, as_rose = account("B73-73", "trainer")
    trainings = BllTraining(DalTraining(session_factory))
    ramp = trainings.create_training(admin, f"Rampe {uuid.uuid4().hex[:6]}", None, RAMP)
    welcome = trainings.create_training(admin, f"Accueil {uuid.uuid4().hex[:6]}", None, PROTOCOL)
    vitesses = trainings.add_module(admin, ramp.id, "Vitesses", None, paul.id)

    dal_slots = DalSessionSlot(session_factory)
    sessions = BllTrainingSession(DalTrainingSession(session_factory), today=lambda: TODAY)
    long = record_request(session_factory, admin, ramp.id, date(2026, 10, 15), date(2027, 1, 10), TODAY)
    short = record_request(session_factory, admin, welcome.id, date(2026, 12, 2), date(2026, 12, 3), TODAY)
    mine = {long.id, short.id}

    december = (date(2026, 12, 1), date(2026, 12, 31))
    november = (date(2026, 11, 1), date(2026, 11, 30))
    assert {s.id for s in sessions.list(admin, period=december)} & mine == {long.id, short.id}
    assert {s.id for s in sessions.list(admin, period=november)} & mine == {long.id}
    only_safety = sessions.list(admin, period=december, domain_id=SAFETY)
    assert {s.id for s in only_safety} & mine == {long.id}
    assert next(s for s in only_safety if s.id == long.id).domain_name == "Sûreté-Sécurité"

    slots = BllSessionSlot(dal_slots, DalTrainingSession(session_factory), today=lambda: TODAY)
    slots.add(admin, long.id, date(2026, 12, 2), None, False, time(8), time(12), vitesses.id)
    slots.add(admin, long.id, date(2027, 1, 5), None, False, time(8), time(12), vitesses.id)  # au-delà de 30 jours
    upcoming = slots.my_upcoming(as_paul)
    assert [(s.day, s.training_title, s.session_label) for s in upcoming] == [(date(2026, 12, 2), ramp.title, None)]

    # Le module passe à Rose : ses créneaux la suivent.
    trainings.assign_trainer(admin, vitesses.id, rose.id)
    assert slots.my_upcoming(as_paul) == []
    assert [s.day for s in slots.my_upcoming(as_rose)] == [date(2026, 12, 2)]

    # Échouée, la session disparaît de ses prochains créneaux. Elle a commencé :
    # seules les données converties (US-038) donnent une telle session.
    with acting_as(audit_actor(admin)):
        DalTrainingSession(session_factory).update(long.id, status="failed", failure_reason="Report sine die")
    assert slots.my_upcoming(as_rose) == []
