"""Le tableau de bord de l'accueil (US-032) : chaque rôle reçoit exactement
ses blocs (tableau de l'affinage), sans base."""

import uuid
from datetime import UTC, date, datetime

import pytest
from fastapi.testclient import TestClient

from app.api.v1.dashboard import get_bll_dashboard
from app.api.v1.security import get_current_actor
from app.bll.bll_dashboard import BllDashboard
from app.bll.bll_overview import BllOverview
from app.entities.ent_overview import EntOverviewFigures, EntUpcomingSession
from app.entities.ent_user import Role
from app.main import app
from tests.unit.fakes import actor

TODAY = date(2026, 12, 9)
NOW = datetime(2026, 12, 9, 15, tzinfo=UTC)
MINE = uuid.uuid4()


def _session(sid):
    return EntUpcomingSession(sid, "Rampe", None, "Sûreté", TODAY, TODAY, 3)


class FakeDal:
    def __init__(self):
        self.calls = []

    def upcoming_sessions(self, today, until, limit, session_ids=None):
        self.calls.append((today, until, limit, session_ids))
        ids = session_ids if session_ids is not None else [uuid.uuid4() for _ in range(7)]
        return [_session(i) for i in ids][:limit], len(ids)

    def activity(self, since):
        self.since = since
        return 3, 2, 14

    def requests_to_decide(self):
        return 4

    def my_corrections(self, user_id, since):
        return 1, 2


class FakeOverviewDal:
    def figures(self, period_from, period_to, today):
        self.period = (period_from, period_to)
        return EntOverviewFigures(5, 40, 30, 10, 45, 6, 4, 2, [])

    def pending_requests(self):
        return []

    def upcoming_sessions(self, today, until):
        return []


class FakeCorrections:
    def count_pending(self):
        return 7


class FakeParticipants:
    def trainer_session_ids(self, trainer_id, ending_from):
        assert ending_from == TODAY
        return [MINE]


def bll(dal=None):
    dal = dal or FakeDal()
    overview = BllOverview(FakeOverviewDal(), today=lambda: TODAY)
    return BllDashboard(dal, overview, FakeCorrections(), FakeParticipants(), today=lambda: TODAY, clock=lambda: NOW)


def blocks(d):
    w = d.waiting
    waiting = None if w is None else (w.requests_to_decide, w.corrections_pending, w.my_corrections_pending, w.my_corrections_answered)
    return d.upcoming.mine_only, d.activity is not None, waiting, d.month is not None


@pytest.mark.parametrize(
    ("role", "expected"),
    [
        (Role.SECRETARY, (False, True, (None, None, 1, 2), False)),
        (Role.COORDINATOR, (False, True, (4, None, 1, 2), True)),
        (Role.SERVICE_HEAD, (False, True, (None, None, 1, 2), True)),
        (Role.TRAINER, (True, False, (None, None, 1, 2), False)),
        (Role.IT_ADMIN, (False, True, (4, 7, None, None), True)),
        (Role.DIRECTION, (False, True, None, True)),
    ],
)
def test_each_role_gets_its_blocks(role, expected) -> None:
    assert blocks(bll().dashboard(actor(role))) == expected


def test_five_sessions_at_most_over_seven_days() -> None:
    dal = FakeDal()
    d = bll(dal).dashboard(actor(Role.SECRETARY))
    assert (len(d.upcoming.sessions), d.upcoming.total) == (5, 7)
    assert dal.calls == [(TODAY, date(2026, 12, 16), 5, None)]
    assert dal.since == datetime(2026, 12, 2, 15, tzinfo=UTC)
    assert (d.activity.requests_received, d.activity.sessions_planned, d.activity.participants_enrolled) == (3, 2, 14)


def test_the_trainer_sees_only_his_sessions() -> None:
    d = bll().dashboard(actor(Role.TRAINER))
    assert [s.id for s in d.upcoming.sessions] == [MINE] and d.upcoming.mine_only


def test_a_trainer_who_is_also_secretary_sees_all_sessions() -> None:
    d = bll().dashboard(actor(Role.TRAINER, Role.SECRETARY))
    assert not d.upcoming.mine_only and d.activity is not None


def test_the_month_is_the_overview_of_the_current_month() -> None:
    d = bll().dashboard(actor(Role.DIRECTION))
    assert (d.month_from, d.month_to) == (date(2026, 12, 1), date(2026, 12, 31))
    assert (d.month.sessions_held, d.month.people_trained, d.month.requests_received) == (5, 40, 6)


def test_the_route() -> None:
    shared = bll()
    who = {"actor": actor(Role.TRAINER)}
    app.dependency_overrides[get_bll_dashboard] = lambda: shared
    app.dependency_overrides[get_current_actor] = lambda: who["actor"]
    try:
        http = TestClient(app)
        body = http.get("/api/v1/dashboard").json()
        assert body["activity"] is None and body["month"] is None and body["upcoming"]["mine_only"] is True
        assert body["waiting"] == {"requests_to_decide": None, "corrections_pending": None, "my_corrections_pending": 1, "my_corrections_answered": 2}
        who["actor"] = actor(Role.COORDINATOR)
        body = http.get("/api/v1/dashboard").json()
        assert body["month"] == {"period_from": "2026-12-01", "period_to": "2026-12-31", "sessions_held": 5, "people_trained": 40, "requests_received": 6}
        assert "nif" not in str(body)
    finally:
        app.dependency_overrides.clear()
