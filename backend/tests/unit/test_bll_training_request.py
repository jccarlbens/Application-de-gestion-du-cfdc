"""Les règles des demandes de formation (US-014). Depuis US-039, les dates sont
saisies avec la demande, qui crée sa session ; l'état de la demande est celui
de sa session, et changer ses dates la déplace, avec les limites du report."""

import uuid
from dataclasses import replace
from datetime import UTC, date, datetime, time
from types import SimpleNamespace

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


class FakeBlocks:
    def __init__(self) -> None:
        self.days: dict[uuid.UUID, list[date]] = {}

    def list(self, session_id):
        return [SimpleNamespace(day=d, trainer_id=None) for d in self.days.get(session_id, [])]

    def conflicts(self, *args):
        return []


class FakeTemplate:
    def __init__(self, blocks=()) -> None:
        self.blocks = list(blocks)

    def list(self, training_id):
        return [b for b in self.blocks if b.training_id == training_id]


class FakeDal:
    def __init__(self) -> None:
        self.rows: dict[uuid.UUID, EntTrainingRequest] = {}
        self.moves: list[tuple] = []

    def list(self):
        return sorted(self.rows.values(), key=lambda r: r.received_on, reverse=True)

    def get(self, request_id):
        if request_id not in self.rows:
            raise RecordNotFoundError("Cette demande de formation n'existe pas.")
        return self.rows[request_id]

    def create(self, data, starts_on, ends_on, recorded_by, blocks=None):
        self.copied = list(blocks or [])
        row = EntTrainingRequest(
            id=uuid.uuid4(), training_title="Rampe", recorded_by_name="X", created_at=NOW, session_id=uuid.uuid4(),
            starts_on=starts_on, ends_on=ends_on, session_status="planned", **data.__dict__,
        )
        self.rows[row.id] = row
        return row

    def update(self, request_id, data, session_id=None, dates=None):
        changes = dict(data.__dict__)
        if dates is not None:
            self.moves.append((session_id, *dates))
            changes.update(starts_on=dates[0], ends_on=dates[1])
        self.rows[request_id] = replace(self.rows[request_id], **changes)
        return self.rows[request_id]


@pytest.fixture
def bll():
    return BllTrainingRequest(FakeDal(), FakeTrainings(), today=lambda: TODAY, blocks=FakeBlocks(), template=FakeTemplate())


def _data(**overrides):
    return {
        "requesting_service": "  Service   de sûreté ", "is_external": False, "received_on": date(2026, 11, 20),
        "training_id": TRAINING, "expected_participants": 12, "comment": " ",
        "starts_on": date(2026, 12, 7), "ends_on": date(2026, 12, 9), **overrides,
    }


@pytest.mark.parametrize("role", [Role.SECRETARY, Role.COORDINATOR, Role.SERVICE_HEAD, Role.IT_ADMIN])
def test_these_roles_record_a_request_and_its_session(bll, role) -> None:
    request = bll.create(actor(role), _data())
    assert request.state(TODAY) is RequestState.PLANNED
    assert (request.requesting_service, request.comment) == ("Service de sûreté", None)
    assert (request.starts_on, request.ends_on) == (date(2026, 12, 7), date(2026, 12, 9))


def test_the_template_is_copied_into_the_new_session() -> None:
    dal = FakeDal()
    template = FakeTemplate([
        SimpleNamespace(training_id=TRAINING, day_number=1, starts_at=time(8), ends_at=time(12), module_id=None),
        SimpleNamespace(training_id=TRAINING, day_number=4, starts_at=time(8), ends_at=time(12), module_id=None),
    ])
    bll = BllTrainingRequest(dal, FakeTrainings(), today=lambda: TODAY, blocks=FakeBlocks(), template=template)
    _, copy = bll.create_with_copy(actor(Role.SECRETARY), _data())
    # Du lundi 7 au mercredi 9 décembre : trois jours ouvrables, le jour 4 n'y tient pas.
    assert dal.copied == [(date(2026, 12, 7), time(8), time(12), None)]
    assert (copy.copied, copy.skipped_days, copy.warnings) == (1, [4], [])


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
        ({"comment": "c" * 2001}, "2000 caractères"),
        ({"training_id": uuid.uuid4()}, "formation du catalogue"),
        ({"training_id": None}, "formation du catalogue"),
        ({"starts_on": None}, "dates de début et de fin"),
        ({"ends_on": None}, "dates de début et de fin"),
        ({"ends_on": date(2026, 12, 6)}, "précéder"),
    ],
)
def test_input_is_checked_in_french(bll, overrides, message) -> None:
    with pytest.raises(InvalidInputError, match=message):
        bll.create(actor(Role.SECRETARY), _data(**overrides))


@pytest.mark.parametrize("role", [Role.SECRETARY, Role.COORDINATOR, Role.IT_ADMIN])
def test_these_roles_adjust_a_request_but_not_its_training(bll, role) -> None:
    request = bll.create(actor(Role.SECRETARY), _data())
    adjusted = bll.adjust(actor(role), request.id, _data(expected_participants=40))
    assert adjusted.expected_participants == 40 and bll._dal.moves == []
    with pytest.raises(InvalidInputError, match="sa formation ne change plus"):
        bll.adjust(actor(role), request.id, _data(training_id=OTHER_TRAINING))


@pytest.mark.parametrize("role", [Role.SERVICE_HEAD, Role.DIRECTION, Role.TRAINER])
def test_others_do_not_adjust(bll, role) -> None:
    request = bll.create(actor(Role.SECRETARY), _data())
    with pytest.raises(ForbiddenError):
        bll.adjust(actor(role), request.id, _data())


def test_new_dates_move_the_session(bll) -> None:
    request = bll.create(actor(Role.SECRETARY), _data())
    moved = bll.adjust(actor(Role.SECRETARY), request.id, _data(starts_on=date(2026, 12, 14), ends_on=date(2026, 12, 15)))
    assert bll._dal.moves == [(request.session_id, date(2026, 12, 14), date(2026, 12, 15))]
    assert (moved.starts_on, moved.ends_on) == (date(2026, 12, 14), date(2026, 12, 15))


def test_a_block_that_would_fall_after_the_new_end_blocks(bll) -> None:
    request = bll.create(actor(Role.SECRETARY), _data())
    bll._blocks.days[request.session_id] = [date(2026, 12, 9)]
    with pytest.raises(InvalidInputError, match="09/12/2026, décalé au 16/12/2026"):
        bll.adjust(actor(Role.SECRETARY), request.id, _data(starts_on=date(2026, 12, 14), ends_on=date(2026, 12, 15)))
    # Seule la fin recule : l'horaire ne bouge pas, le message ne parle pas de décalage.
    with pytest.raises(InvalidInputError, match=r"^L'horaire du 09/12/2026 tomberait après la nouvelle date de fin"):
        bll.adjust(actor(Role.SECRETARY), request.id, _data(ends_on=date(2026, 12, 8)))


def test_a_finished_training_moves_only_by_the_admin(bll) -> None:
    request = bll.create(actor(Role.SECRETARY), _data(starts_on=date(2026, 11, 2), ends_on=date(2026, 11, 3)))
    assert request.state(TODAY) is RequestState.FINISHED
    later = _data(starts_on=date(2026, 11, 9), ends_on=date(2026, 11, 10))
    with pytest.raises(ForbiddenError, match="terminée"):
        bll.adjust(actor(Role.COORDINATOR), request.id, later)
    # Les autres champs, eux, s'ajustent toujours.
    bll.adjust(actor(Role.COORDINATOR), request.id, _data(starts_on=date(2026, 11, 2), ends_on=date(2026, 11, 3), comment="Note"))
    assert bll.adjust(actor(Role.IT_ADMIN), request.id, later).starts_on == date(2026, 11, 9)


def test_a_failed_session_does_not_move(bll) -> None:
    request = bll.create(actor(Role.SECRETARY), _data())
    bll._dal.rows[request.id] = replace(bll._dal.rows[request.id], session_status="failed")
    with pytest.raises(InvalidInputError, match="échouée"):
        bll.adjust(actor(Role.IT_ADMIN), request.id, _data(starts_on=date(2026, 12, 14), ends_on=date(2026, 12, 15)))


def test_listing_filters_by_state_and_trainers_do_not_see(bll) -> None:
    coming = bll.create(actor(Role.SECRETARY), _data())
    done = bll.create(actor(Role.SECRETARY), _data(received_on=date(2026, 11, 22), starts_on=date(2026, 11, 2), ends_on=date(2026, 11, 3)))
    assert [r.id for r in bll.list(actor(Role.DIRECTION), "planned")] == [coming.id]
    assert [r.id for r in bll.list(actor(Role.DIRECTION), "finished")] == [done.id]
    assert bll.list(actor(Role.DIRECTION), "failed") == []
    assert [r.id for r in bll.list(actor(Role.DIRECTION))] == [done.id, coming.id]
    with pytest.raises(InvalidInputError):
        bll.list(actor(Role.DIRECTION), "received")
    with pytest.raises(ForbiddenError):
        bll.list(actor(Role.TRAINER))


def test_routes_answer_in_french() -> None:
    bll = BllTrainingRequest(FakeDal(), FakeTrainings(), today=lambda: TODAY, blocks=FakeBlocks(), template=FakeTemplate())
    app.dependency_overrides[get_bll_training_request] = lambda: bll
    app.dependency_overrides[get_current_actor] = lambda: actor(Role.SECRETARY)
    try:
        client = TestClient(app)
        body = {"requesting_service": "Sûreté", "training_id": str(TRAINING), "expected_participants": 12, "received_on": "2026-11-20",
                "starts_on": "2026-12-07", "ends_on": "2026-12-09"}
        created = client.post("/api/v1/training-requests", json=body)
        assert created.status_code == 201
        assert {k: created.json()[k] for k in ("state", "starts_on", "ends_on")} == {"state": "planned", "starts_on": "2026-12-07", "ends_on": "2026-12-09"}
        bad = client.post("/api/v1/training-requests", json={**body, "expected_participants": 0})
        assert bad.status_code == 422 and "de 1 à 500" in bad.json()["detail"]
        for gone in ("close", "decision"):
            response = client.post(f"/api/v1/training-requests/{created.json()['id']}/{gone}", json={"reason": "x"})
            assert response.status_code in (404, 405)
    finally:
        app.dependency_overrides.clear()
