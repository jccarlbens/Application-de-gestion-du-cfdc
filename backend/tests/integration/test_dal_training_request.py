"""Les demandes de formation sur un vrai PostgreSQL (US-014, US-033) :
enregistrer avec sa session (US-039), ajuster et déplacer ses dates, l'état
calculé, et l'historique avec les noms."""

import uuid
from datetime import UTC, date, datetime

import pytest

from app.bll.bll_history import BllHistory
from app.bll.bll_training import BllTraining
from app.bll.bll_training_request import BllTrainingRequest
from app.bll.bll_training_session import BllTrainingSession
from app.bll.bll_user import AccountInput, BllUser
from app.core.exceptions import InvalidInputError
from app.dal.dal_audit import DalAudit
from app.dal.dal_session_slot import DalSessionSlot
from app.dal.dal_training import DalTraining
from app.dal.dal_training_request import DalTrainingRequest
from app.dal.dal_training_session import DalTrainingSession
from app.dal.dal_user import DalUser
from app.entities.ent_training_request import RequestState
from app.entities.ent_user import EntActor, Role
from tests.unit.fakes import FakeEmail

pytestmark = pytest.mark.integration

RAMP = uuid.UUID("0b1e0c3a-0000-4000-8000-000000000012")


def test_a_request_is_recorded_with_its_session_adjusted_and_cancelled(session_factory) -> None:
    users = BllUser(dal=DalUser(session_factory), email=FakeEmail(), clock=lambda: datetime(2026, 11, 24, tzinfo=UTC))

    def account(badge, first, role):
        user = users.create_user(None, AccountInput(badge, first, "Test", f"{uuid.uuid4()}@example.test", None, [role]))
        return EntActor(user_id=user.id, roles=frozenset({Role(role)}))

    secretary, coordinator = account("B41-41", "Sonia", "secretary"), account("B42-42", "Rose", "coordinator")
    trainings = DalTraining(session_factory)
    training = BllTraining(trainings).create_training(secretary, f"Rampe {uuid.uuid4().hex[:6]}", None, RAMP)
    other = BllTraining(trainings).create_training(secretary, f"Sûreté {uuid.uuid4().hex[:6]}", None, RAMP)
    requests_dal = DalTrainingRequest(session_factory)
    today = date(2026, 11, 24)
    bll = BllTrainingRequest(requests_dal, trainings, today=lambda: today, slots=DalSessionSlot(session_factory))
    sessions = BllTrainingSession(DalTrainingSession(session_factory), today=lambda: today)

    data = {"requesting_service": "Service de sûreté", "is_external": False, "received_on": date(2026, 11, 20),
            "training_id": training.id, "expected_participants": 12, "comment": None,
            "starts_on": date(2026, 12, 2), "ends_on": date(2026, 12, 3)}
    request = bll.create(secretary, data)
    assert (request.state(today), request.training_title, request.recorded_by_name) == (
        RequestState.PLANNED, training.title, "Sonia Test (B41-41)")
    # Enregistrer la demande a créé sa session, à ses dates (US-039, décision 1).
    session = DalTrainingSession(session_factory).get(request.session_id)
    assert (session.request_id, session.starts_on, session.ends_on) == (request.id, date(2026, 12, 2), date(2026, 12, 3))

    # Ajuster ses dates déplace sa session ; sa formation ne change plus.
    bll.adjust(secretary, request.id, {**data, "expected_participants": 40,
                                       "starts_on": date(2026, 12, 9), "ends_on": date(2026, 12, 10)})
    moved = DalTrainingSession(session_factory).get(session.id)
    assert (moved.starts_on, moved.ends_on) == (date(2026, 12, 9), date(2026, 12, 10))
    with pytest.raises(InvalidInputError, match="sa formation ne change plus"):
        bll.adjust(secretary, request.id, {**data, "training_id": other.id})
    assert request.id in {r.id for r in bll.list(secretary, "planned")}

    # Sa session annulée : la demande est annulée, ses dates ne changent plus.
    sessions.cancel(coordinator, session.id, "Salle indisponible")
    assert bll.get(secretary, request.id).state(today) is RequestState.CANCELLED
    assert request.id in {r.id for r in bll.list(secretary, "cancelled")}
    with pytest.raises(InvalidInputError, match="ses dates ne changent plus"):
        bll.adjust(secretary, request.id, {**data, "starts_on": date(2026, 12, 16), "ends_on": date(2026, 12, 16)})

    entries = BllHistory(DalAudit(session_factory)).history(secretary, "training_requests", str(request.id))
    assert [e.action.value for e in entries][:2] == ["create", "update"]
    assert entries[0].actor_name == "Sonia Test (B41-41)"
    assert entries[0].after["received_on"] == "2026-11-20"
