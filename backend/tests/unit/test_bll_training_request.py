"""Les règles des demandes de formation (US-014), sans validation ni refus
depuis US-033 : l'état se calcule, une demande se classe sans suite."""

import uuid
from dataclasses import replace
from datetime import UTC, date, datetime

import pytest
from fastapi.testclient import TestClient

from app.api.v1.security import get_current_actor
from app.api.v1.training_requests import get_bll_training_request
from app.bll.bll_training_request import BllTrainingRequest
from app.core.exceptions import ForbiddenError, InvalidInputError, RecordNotFoundError
from app.entities.ent_training_request import EntTrainingRequest, RequestState
from app.entities.ent_user import Role
from app.main import app
from tests.unit.fakes import actor

TODAY = date(2026, 11, 24)
NOW = datetime(2026, 11, 24, 15, 0, tzinfo=UTC)
TRAINING = uuid.uuid4()


OTHER_TRAINING = uuid.uuid4()


class FakeTrainings:
    def training_exists(self, training_id) -> bool:
        return training_id in (TRAINING, OTHER_TRAINING)


class FakeDal:
    def __init__(self) -> None:
        self.rows: dict[uuid.UUID, EntTrainingRequest] = {}

    def list(self, state=None):
        rows = [r for r in self.rows.values() if state is None or r.state is state]
        return sorted(rows, key=lambda r: r.received_on, reverse=True)

    def get(self, request_id):
        if request_id not in self.rows:
            raise RecordNotFoundError("Cette demande de formation n'existe pas.")
        return self.rows[request_id]

    def create(self, data, recorded_by):
        row = EntTrainingRequest(
            id=uuid.uuid4(), training_title="Rampe", state=RequestState.RECEIVED, closed_by_name=None,
            closed_at=None, close_reason=None, recorded_by_name="X", created_at=NOW, **data.__dict__,
        )
        self.rows[row.id] = row
        return row

    def update(self, request_id, data):
        self.rows[request_id] = replace(self.rows[request_id], **data.__dict__)
        return self.rows[request_id]

    def close(self, request_id, closed_by, reason, now):
        self.rows[request_id] = replace(
            self.rows[request_id], state=RequestState.CLOSED, closed_by_name=str(closed_by), closed_at=now, close_reason=reason
        )
        return self.rows[request_id]

    def plan(self, request_id):
        """Comme si une session venait d'être planifiée (l'état se calcule en base)."""
        self.rows[request_id] = replace(self.rows[request_id], state=RequestState.PLANNED)


@pytest.fixture
def bll():
    return BllTrainingRequest(FakeDal(), FakeTrainings(), today=lambda: TODAY, clock=lambda: NOW)


def _data(**overrides):
    return {
        "requesting_service": "  Service   de sûreté ", "is_external": False, "received_on": date(2026, 11, 20),
        "training_id": TRAINING, "expected_participants": 12, "desired_period": " mars 2027 ", "comment": " ",
        **overrides,
    }


@pytest.mark.parametrize("role", [Role.SECRETARY, Role.COORDINATOR, Role.SERVICE_HEAD, Role.IT_ADMIN])
def test_these_roles_record_a_received_request(bll, role) -> None:
    request = bll.create(actor(role), _data())
    assert request.state is RequestState.RECEIVED
    assert (request.requesting_service, request.desired_period, request.comment) == ("Service de sûreté", "mars 2027", None)


@pytest.mark.parametrize("role", [Role.DIRECTION, Role.TRAINER])
def test_direction_and_trainers_do_not_record(bll, role) -> None:
    with pytest.raises(ForbiddenError):
        bll.create(actor(role), _data())


def test_the_reception_date_defaults_to_today_and_cannot_be_in_the_future(bll) -> None:
    assert bll.create(actor(Role.SECRETARY), _data(received_on=None)).received_on == TODAY
    with pytest.raises(InvalidInputError, match="futur"):
        bll.create(actor(Role.SECRETARY), _data(received_on=date(2026, 11, 25)))


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"requesting_service": "  "}, "service demandeur est obligatoire"),
        ({"requesting_service": "s" * 151}, "150 caractères"),
        ({"expected_participants": 0}, "de 1 à 500"),
        ({"expected_participants": 501}, "de 1 à 500"),
        ({"expected_participants": None}, "de 1 à 500"),
        ({"desired_period": "p" * 101}, "100 caractères"),
        ({"comment": "c" * 2001}, "2000 caractères"),
        ({"training_id": uuid.uuid4()}, "formation du catalogue"),
        ({"training_id": None}, "formation du catalogue"),
    ],
)
def test_input_is_checked_in_french(bll, overrides, message) -> None:
    with pytest.raises(InvalidInputError, match=message):
        bll.create(actor(Role.SECRETARY), _data(**overrides))


@pytest.mark.parametrize("role", [Role.COORDINATOR, Role.IT_ADMIN])
def test_coordinator_and_admin_close_a_request_with_a_reason(bll, role) -> None:
    request = bll.create(actor(Role.SECRETARY), _data())
    closed = bll.close(actor(role), request.id, " Budget du service non approuvé ")
    assert (closed.state, closed.close_reason, closed.closed_at) == (RequestState.CLOSED, "Budget du service non approuvé", NOW)


@pytest.mark.parametrize("role", [Role.SECRETARY, Role.SERVICE_HEAD, Role.DIRECTION, Role.TRAINER])
def test_others_do_not_close(bll, role) -> None:
    request = bll.create(actor(Role.SECRETARY), _data())
    with pytest.raises(ForbiddenError, match="classent"):
        bll.close(actor(role), request.id, "Motif")


def test_closing_needs_a_reason_and_no_live_session(bll) -> None:
    request = bll.create(actor(Role.SECRETARY), _data())
    with pytest.raises(InvalidInputError, match="motif"):
        bll.close(actor(Role.COORDINATOR), request.id, "  ")
    with pytest.raises(InvalidInputError, match="2000"):
        bll.close(actor(Role.COORDINATOR), request.id, "m" * 2001)
    bll.close(actor(Role.COORDINATOR), request.id, "Abandonnée")
    with pytest.raises(InvalidInputError, match="déjà classée"):
        bll.close(actor(Role.COORDINATOR), request.id, "Encore")
    planned = bll.create(actor(Role.SECRETARY), _data())
    bll._dal.plan(planned.id)
    with pytest.raises(InvalidInputError, match="sessions planifiées"):
        bll.close(actor(Role.COORDINATOR), planned.id, "Abandonnée")


def test_a_deleted_request_is_not_closed(bll) -> None:
    request = bll.create(actor(Role.SECRETARY), _data())
    bll._dal.rows[request.id] = replace(bll._dal.rows[request.id], deleted_at=NOW)
    with pytest.raises(InvalidInputError, match="supprimée"):
        bll.close(actor(Role.IT_ADMIN), request.id, "Motif")


@pytest.mark.parametrize("role", [Role.SECRETARY, Role.COORDINATOR, Role.IT_ADMIN])
def test_these_roles_adjust_a_planned_request_but_not_its_training(bll, role) -> None:
    request = bll.create(actor(Role.SECRETARY), _data())
    bll._dal.plan(request.id)
    adjusted = bll.adjust(actor(role), request.id, _data(expected_participants=40))
    assert (adjusted.expected_participants, adjusted.state) == (40, RequestState.PLANNED)
    with pytest.raises(InvalidInputError, match="sa formation ne change plus"):
        bll.adjust(actor(role), request.id, _data(training_id=OTHER_TRAINING))


def test_the_training_of_a_received_request_still_changes(bll) -> None:
    request = bll.create(actor(Role.SECRETARY), _data())
    assert bll.adjust(actor(Role.SECRETARY), request.id, _data(training_id=OTHER_TRAINING)).training_id == OTHER_TRAINING


@pytest.mark.parametrize("role", [Role.SERVICE_HEAD, Role.DIRECTION, Role.TRAINER])
def test_others_do_not_adjust(bll, role) -> None:
    request = bll.create(actor(Role.SECRETARY), _data())
    with pytest.raises(ForbiddenError):
        bll.adjust(actor(role), request.id, _data())


def test_listing_filters_by_state_and_trainers_do_not_see(bll) -> None:
    pending = bll.create(actor(Role.SECRETARY), _data())
    other = bll.create(actor(Role.SECRETARY), _data(received_on=date(2026, 11, 22)))
    bll.close(actor(Role.COORDINATOR), other.id, "Abandonnée")
    assert [r.id for r in bll.list(actor(Role.DIRECTION), "received")] == [pending.id]
    assert [r.id for r in bll.list(actor(Role.DIRECTION), "closed")] == [other.id]
    assert [r.id for r in bll.list(actor(Role.DIRECTION))] == [other.id, pending.id]
    with pytest.raises(InvalidInputError):
        bll.list(actor(Role.DIRECTION), "inconnu")
    with pytest.raises(ForbiddenError):
        bll.list(actor(Role.TRAINER))


def test_routes_answer_in_french() -> None:
    bll = BllTrainingRequest(FakeDal(), FakeTrainings(), today=lambda: TODAY, clock=lambda: NOW)
    app.dependency_overrides[get_bll_training_request] = lambda: bll
    app.dependency_overrides[get_current_actor] = lambda: actor(Role.SECRETARY)
    try:
        client = TestClient(app)
        body = {"requesting_service": "Sûreté", "training_id": str(TRAINING), "expected_participants": 12, "received_on": "2026-11-20"}
        created = client.post("/api/v1/training-requests", json=body)
        assert created.status_code == 201 and created.json()["state"] == "received"
        bad = client.post("/api/v1/training-requests", json={**body, "expected_participants": 0})
        assert bad.status_code == 422 and "de 1 à 500" in bad.json()["detail"]
        closing = client.post(f"/api/v1/training-requests/{created.json()['id']}/close", json={"reason": "Abandonnée"})
        assert closing.status_code == 403
        gone = client.post(f"/api/v1/training-requests/{created.json()['id']}/decision", json={"status": "approved"})
        assert gone.status_code in (404, 405)
    finally:
        app.dependency_overrides.clear()
