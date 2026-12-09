"""Les demandes de formation sur un vrai PostgreSQL (US-014, US-033) :
enregistrer, ajuster, classer sans suite, planifier (ce qui rouvre), l'état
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
from app.dal.dal_training import DalTraining
from app.dal.dal_training_request import DalTrainingRequest
from app.dal.dal_training_session import DalTrainingSession
from app.dal.dal_user import DalUser
from app.entities.ent_training_request import RequestState
from app.entities.ent_user import EntActor, Role
from tests.unit.fakes import FakeEmail

pytestmark = pytest.mark.integration

RAMP = uuid.UUID("0b1e0c3a-0000-4000-8000-000000000012")


def test_a_request_is_recorded_adjusted_closed_planned_and_told(session_factory) -> None:
    users = BllUser(dal=DalUser(session_factory), email=FakeEmail(), clock=lambda: datetime(2026, 11, 24, tzinfo=UTC))

    def account(badge, first, role):
        user = users.create_user(None, AccountInput(badge, first, "Test", f"{uuid.uuid4()}@example.test", None, [role]))
        return EntActor(user_id=user.id, roles=frozenset({Role(role)}))

    secretary, coordinator = account("B41-41", "Sonia", "secretary"), account("B42-42", "Rose", "coordinator")
    trainings = DalTraining(session_factory)
    training = BllTraining(trainings).create_training(secretary, f"Rampe {uuid.uuid4().hex[:6]}", None, RAMP)
    other = BllTraining(trainings).create_training(secretary, f"Sûreté {uuid.uuid4().hex[:6]}", None, RAMP)
    requests_dal = DalTrainingRequest(session_factory)
    bll = BllTrainingRequest(requests_dal, trainings, today=lambda: date(2026, 11, 24))
    sessions = BllTrainingSession(DalTrainingSession(session_factory), trainings, requests_dal, today=lambda: date(2026, 11, 24))

    data = {"requesting_service": "Service de sûreté", "is_external": False, "received_on": date(2026, 11, 20),
            "training_id": training.id, "expected_participants": 12, "desired_period": None, "comment": None}
    request = bll.create(secretary, data)
    assert (request.state, request.training_title, request.recorded_by_name) == (RequestState.RECEIVED, training.title, "Sonia Test (B41-41)")
    bll.adjust(secretary, request.id, {**data, "expected_participants": 40})
    closed = bll.close(coordinator, request.id, "Budget non approuvé")
    assert (closed.state, closed.closed_by_name, closed.close_reason) == (RequestState.CLOSED, "Rose Test (B42-42)", "Budget non approuvé")
    assert closed.id in {r.id for r in bll.list(secretary, "closed")}
    assert closed.id not in {r.id for r in bll.list(secretary, "received")}

    # Planifier rouvre la demande, qui devient « planifiée » ; sa formation ne change plus.
    session = sessions.plan(coordinator, None, request.id, None, date(2026, 12, 2), date(2026, 12, 3))
    planned = bll.get(secretary, request.id)
    assert (planned.state, planned.closed_at, planned.close_reason) == (RequestState.PLANNED, None, None)
    with pytest.raises(InvalidInputError, match="sa formation ne change plus"):
        bll.adjust(secretary, request.id, {**data, "training_id": other.id})

    # Sa seule session échoue (annulée, jusqu'à US-038) : elle est sans suite.
    sessions.cancel(coordinator, session.id, "Salle indisponible")
    assert bll.get(secretary, request.id).state is RequestState.CLOSED

    entries = BllHistory(DalAudit(session_factory)).history(secretary, "training_requests", str(request.id))
    assert [e.action.value for e in entries] == ["create", "update", "update", "update"]
    assert [e.actor_name for e in entries] == ["Sonia Test (B41-41)", "Sonia Test (B41-41)", "Rose Test (B42-42)", "Rose Test (B42-42)"]
    assert entries[0].after["received_on"] == "2026-11-20"
    assert (entries[2].after["close_reason"], entries[3].after["close_reason"]) == ("Budget non approuvé", None)
