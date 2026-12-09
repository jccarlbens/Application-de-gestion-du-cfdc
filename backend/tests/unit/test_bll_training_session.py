"""Les règles des sessions de formation (US-015). Depuis US-039, une session
naît de sa demande et ses dates changent avec elle (`test_bll_training_request`)."""

import uuid
from dataclasses import replace
from datetime import UTC, date, datetime

import pytest
from fastapi.testclient import TestClient

from app.api.v1.security import get_current_actor
from app.api.v1.training_sessions import get_bll_training_session
from app.bll.bll_training_session import BllTrainingSession
from app.core.exceptions import ForbiddenError, InvalidInputError, RecordNotFoundError
from app.entities.ent_training_session import EntTrainingSession, SessionStatus
from app.entities.ent_user import Role
from app.main import app
from tests.unit.fakes import actor

TODAY = date(2026, 11, 24)
NOW = datetime(2026, 11, 24, 15, 0, tzinfo=UTC)
TRAINING, OTHER = uuid.uuid4(), uuid.uuid4()


class FakeDal:
    def __init__(self) -> None:
        self.rows: dict[uuid.UUID, EntTrainingSession] = {}

    def list(self, training_id=None, request_id=None, period=None, domain_id=None):
        rows = [r for r in self.rows.values() if (training_id is None or r.training_id == training_id) and (request_id is None or r.request_id == request_id)]
        if period is not None:
            rows = [r for r in rows if (period[1] is None or r.starts_on <= period[1]) and (period[0] is None or r.ends_on >= period[0])]
        return sorted(rows, key=lambda r: r.starts_on)

    def get(self, session_id):
        if session_id not in self.rows:
            raise RecordNotFoundError("Cette session de formation n'existe pas.")
        return self.rows[session_id]

    def add(self, starts_on, ends_on, request_id=None):
        """Comme si une demande venait de créer sa session (US-039)."""
        row = EntTrainingSession(uuid.uuid4(), TRAINING, "Rampe", request_id, None, None, starts_on, ends_on,
                                 SessionStatus.PLANNED, None, "X", datetime(2026, 11, 24, tzinfo=UTC))
        self.rows[row.id] = row
        return row

    def update(self, session_id, **changes):
        if "status" in changes:
            changes["status"] = SessionStatus(changes["status"])
        self.rows[session_id] = replace(self.rows[session_id], **changes)
        return self.rows[session_id]


@pytest.fixture
def bll():
    return BllTrainingSession(FakeDal(), today=lambda: TODAY)


def _plan(bll, start=date(2026, 12, 2), end=date(2026, 12, 5)):
    return bll._dal.add(start, end)


def test_a_session_ending_today_is_not_finished(bll) -> None:
    assert _plan(bll, start=date(2026, 11, 20), end=TODAY).display_status(TODAY) == "planned"


def test_failing_needs_a_reason_and_is_final_except_for_the_admin(bll) -> None:
    session = _plan(bll)
    with pytest.raises(InvalidInputError, match="motif"):
        bll.fail(actor(Role.COORDINATOR), session.id, "  ")
    with pytest.raises(ForbiddenError):
        bll.fail(actor(Role.SECRETARY), session.id, "x")
    failed = bll.fail(actor(Role.COORDINATOR), session.id, " Formateur absent ")
    assert (failed.status, failed.failure_reason, failed.display_status(TODAY)) == (SessionStatus.FAILED, "Formateur absent", "failed")
    with pytest.raises(InvalidInputError, match="déjà échouée"):
        bll.fail(actor(Role.COORDINATOR), session.id, "x")
    with pytest.raises(ForbiddenError):
        bll.restore(actor(Role.COORDINATOR), session.id)
    restored = bll.restore(actor(Role.IT_ADMIN), session.id)
    assert (restored.status, restored.failure_reason) == (SessionStatus.PLANNED, None)
    with pytest.raises(InvalidInputError, match="pas échouée"):
        bll.restore(actor(Role.IT_ADMIN), session.id)


def test_a_session_fails_only_until_the_day_before_it_starts(bll) -> None:
    """US-038 : le jour même, ou après, l'échec ne se déclare plus, même par
    l'administrateur ; la veille, il se déclare encore."""
    for start in (TODAY, date(2026, 11, 20)):
        started = _plan(bll, start=start, end=date(2026, 12, 5))
        for role in (Role.COORDINATOR, Role.IT_ADMIN):
            with pytest.raises(InvalidInputError, match="a commencé"):
                bll.fail(actor(role), started.id, "Formateur absent")
    tomorrow = _plan(bll, start=date(2026, 11, 25), end=date(2026, 11, 26))
    assert bll.fail(actor(Role.IT_ADMIN), tomorrow.id, "Formateur absent").status is SessionStatus.FAILED


def test_listing_puts_coming_sessions_first_and_trainers_do_not_see(bll) -> None:
    past_old = _plan(bll, start=date(2026, 3, 2), end=date(2026, 3, 3))
    past_recent = _plan(bll, start=date(2026, 10, 1), end=date(2026, 10, 2))
    soon = _plan(bll, start=date(2026, 11, 30), end=date(2026, 12, 1))
    later = _plan(bll, start=date(2027, 1, 4), end=date(2027, 1, 8))
    assert [s.id for s in bll.list(actor(Role.SECRETARY))] == [soon.id, later.id, past_recent.id, past_old.id]
    with pytest.raises(ForbiddenError):
        bll.list(actor(Role.TRAINER))


def test_routes_show_the_deduced_status() -> None:
    bll = BllTrainingSession(FakeDal(), today=lambda: TODAY)
    app.dependency_overrides[get_bll_training_session] = lambda: bll
    app.dependency_overrides[get_current_actor] = lambda: actor(Role.COORDINATOR)
    try:
        client = TestClient(app)
        created = _plan(bll, start=date(2026, 11, 2), end=date(2026, 11, 6))
        assert client.get(f"/api/v1/training-sessions/{created.id}").json()["status"] == "finished"
        # Une session naît de sa demande, et ses dates changent avec elle (US-039).
        body = {"training_id": str(TRAINING), "starts_on": "2026-11-02", "ends_on": "2026-11-06"}
        assert client.post("/api/v1/training-sessions", json=body).status_code in (404, 405)
        assert client.put(f"/api/v1/training-sessions/{created.id}/dates", json=body).status_code in (404, 405)
        assert client.post(f"/api/v1/training-sessions/{created.id}/restore").status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_the_calendar_reads_a_period_and_filters_deduced_statuses(bll) -> None:
    long = _plan(bll, start=date(2026, 10, 15), end=date(2027, 1, 10))  # à cheval sur novembre
    nov = _plan(bll, start=date(2026, 11, 2), end=date(2026, 11, 6))  # terminée (aujourd'hui : 24/11)
    failed = _plan(bll, start=date(2026, 11, 26), end=date(2026, 11, 27))
    bll.fail(actor(Role.COORDINATOR), failed.id, "x")
    _plan(bll, start=date(2026, 12, 2), end=date(2026, 12, 3))  # hors de novembre
    november = (date(2026, 11, 1), date(2026, 11, 30))
    assert {s.id for s in bll.list(actor(Role.SECRETARY), period=november)} == {long.id, nov.id, failed.id}
    visible = bll.list(actor(Role.SECRETARY), period=november, statuses={"planned", "finished"})
    assert {s.id for s in visible} == {long.id, nov.id}
    assert [s.id for s in bll.list(actor(Role.SECRETARY), period=november, statuses={"finished"})] == [nov.id]
    with pytest.raises(InvalidInputError, match="statut"):
        bll.list(actor(Role.SECRETARY), statuses={"perdue"})
    with pytest.raises(InvalidInputError, match="période"):
        bll.list(actor(Role.SECRETARY), period=(date(2026, 11, 30), date(2026, 11, 1)))


def test_the_search_accepts_a_period_open_on_one_side(bll) -> None:
    october = _plan(bll, start=date(2026, 10, 5), end=date(2026, 10, 6))
    december = _plan(bll, start=date(2026, 12, 2), end=date(2026, 12, 3))
    since = bll.list(actor(Role.SECRETARY), period=(date(2026, 11, 1), None))
    until = bll.list(actor(Role.SECRETARY), period=(None, date(2026, 11, 1)))
    assert [s.id for s in since] == [december.id]
    assert [s.id for s in until] == [october.id]
