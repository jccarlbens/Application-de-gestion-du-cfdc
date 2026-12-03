"""Les règles de la vue d'ensemble (US-027) : qui la voit, la période."""

import uuid
from datetime import date

import pytest

from app.bll.bll_overview import BllOverview, current_month
from app.core.exceptions import ForbiddenError, InvalidInputError
from app.entities.ent_overview import EntOverviewFigures
from app.entities.ent_user import EntActor, Role

TODAY = date(2026, 12, 3)


class FakeDal:
    def __init__(self) -> None:
        self.calls = []

    def figures(self, period_from, period_to, today):
        self.calls.append(("figures", period_from, period_to, today))
        return EntOverviewFigures(0, 0, 0, 0, 0, 0, 0, 0, [])

    def pending_requests(self):
        return []

    def upcoming_sessions(self, today, until):
        self.calls.append(("upcoming", today, until))
        return []


def actor(role: Role) -> EntActor:
    return EntActor(user_id=uuid.uuid4(), roles=frozenset({role}))


@pytest.mark.parametrize("role", [Role.COORDINATOR, Role.SERVICE_HEAD, Role.IT_ADMIN, Role.DIRECTION])
def test_the_four_readers_see_the_overview(role: Role) -> None:
    BllOverview(FakeDal(), today=lambda: TODAY).overview(actor(role), date(2026, 1, 1), date(2026, 1, 31))


@pytest.mark.parametrize("role", [Role.SECRETARY, Role.TRAINER])
def test_secretary_and_trainer_are_refused(role: Role) -> None:
    with pytest.raises(ForbiddenError):
        BllOverview(FakeDal(), today=lambda: TODAY).overview(actor(role), None, None)


def test_the_current_month_is_the_default_period() -> None:
    dal = FakeDal()
    result = BllOverview(dal, today=lambda: TODAY).overview(actor(Role.DIRECTION))
    assert (result.period_from, result.period_to) == (date(2026, 12, 1), date(2026, 12, 31))
    assert dal.calls[0] == ("figures", date(2026, 12, 1), date(2026, 12, 31), TODAY)


def test_upcoming_looks_30_days_ahead() -> None:
    dal = FakeDal()
    result = BllOverview(dal, today=lambda: TODAY).overview(actor(Role.DIRECTION))
    assert result.upcoming_until == date(2027, 1, 2)
    assert ("upcoming", TODAY, date(2027, 1, 2)) in dal.calls


def test_a_single_day_period_is_accepted() -> None:
    day = date(2026, 6, 1)
    result = BllOverview(FakeDal(), today=lambda: TODAY).overview(actor(Role.DIRECTION), day, day)
    assert (result.period_from, result.period_to) == (day, day)


def test_a_period_ending_before_it_starts_is_refused() -> None:
    with pytest.raises(InvalidInputError, match="précéder"):
        BllOverview(FakeDal(), today=lambda: TODAY).overview(actor(Role.DIRECTION), date(2026, 2, 1), date(2026, 1, 31))


@pytest.mark.parametrize(
    ("today", "expected"),
    [
        (date(2026, 2, 14), (date(2026, 2, 1), date(2026, 2, 28))),
        (date(2028, 2, 29), (date(2028, 2, 1), date(2028, 2, 29))),
        (date(2026, 12, 31), (date(2026, 12, 1), date(2026, 12, 31))),
        (date(2026, 1, 31), (date(2026, 1, 1), date(2026, 1, 31))),
    ],
)
def test_current_month(today: date, expected) -> None:
    assert current_month(today) == expected
