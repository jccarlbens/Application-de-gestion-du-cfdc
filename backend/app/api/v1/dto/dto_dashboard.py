from datetime import date

from pydantic import BaseModel

from app.api.v1.dto.dto_overview import UpcomingSessionResponse
from app.entities.ent_dashboard import EntDashboard


class DashboardUpcomingResponse(BaseModel):
    sessions: list[UpcomingSessionResponse]
    total: int
    mine_only: bool


class DashboardActivityResponse(BaseModel):
    requests_received: int
    sessions_planned: int
    participants_enrolled: int


class DashboardWaitingResponse(BaseModel):
    requests_to_decide: int | None
    corrections_pending: int | None
    my_corrections_pending: int | None
    my_corrections_answered: int | None


class DashboardMonthResponse(BaseModel):
    period_from: date
    period_to: date
    sessions_held: int
    people_trained: int
    requests_received: int


class DashboardResponse(BaseModel):
    today: date
    upcoming: DashboardUpcomingResponse
    activity: DashboardActivityResponse | None
    waiting: DashboardWaitingResponse | None
    month: DashboardMonthResponse | None

    @classmethod
    def from_entity(cls, d: EntDashboard) -> "DashboardResponse":
        month = None
        if d.month is not None and d.month_from is not None and d.month_to is not None:
            month = DashboardMonthResponse(
                period_from=d.month_from, period_to=d.month_to, sessions_held=d.month.sessions_held,
                people_trained=d.month.people_trained, requests_received=d.month.requests_received,
            )
        return cls(
            today=d.today,
            upcoming=DashboardUpcomingResponse(
                sessions=[UpcomingSessionResponse(**s.__dict__) for s in d.upcoming.sessions],
                total=d.upcoming.total, mine_only=d.upcoming.mine_only,
            ),
            activity=DashboardActivityResponse(**d.activity.__dict__) if d.activity else None,
            waiting=DashboardWaitingResponse(**d.waiting.__dict__) if d.waiting else None,
            month=month,
        )
