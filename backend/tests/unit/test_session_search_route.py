"""La route de recherche des sessions (US-028) : formation et borne seule."""

import uuid
from datetime import date

from fastapi.testclient import TestClient

from app.api.v1.security import get_current_actor
from app.api.v1.training_sessions import get_bll_training_session
from app.entities.ent_user import Role
from app.main import app
from tests.unit.fakes import actor


class SpyBll:
    def __init__(self) -> None:
        self.calls = []

    def today(self) -> date:
        return date(2026, 12, 3)

    def list(self, actor, **filters):
        self.calls.append(filters)
        return []


def test_the_route_passes_the_training_and_a_single_bound() -> None:
    spy = SpyBll()
    app.dependency_overrides[get_current_actor] = lambda: actor(Role.SECRETARY)
    app.dependency_overrides[get_bll_training_session] = lambda: spy
    try:
        client = TestClient(app)
        training = uuid.uuid4()
        assert client.get(f"/api/v1/training-sessions?training_id={training}&from=2026-06-01").status_code == 200
        assert client.get("/api/v1/training-sessions?to=2026-06-30").status_code == 200
        assert client.get("/api/v1/training-sessions").status_code == 200
    finally:
        app.dependency_overrides.clear()
    assert spy.calls[0]["training_id"] == training
    assert spy.calls[0]["period"] == (date(2026, 6, 1), None)
    assert spy.calls[1]["period"] == (None, date(2026, 6, 30))
    assert spy.calls[2]["period"] is None


def test_the_export_routes_answer_a_file_and_refuse_an_unknown_format() -> None:
    from app.api.v1.exports import get_bll_export
    from app.bll.bll_export import BllExport
    from tests.unit.test_bll_export import FakeParticipants, FakeSessions, FakeTrainings, FakeUsers

    bll = BllExport(FakeSessions(), FakeParticipants(), FakeTrainings(), FakeUsers())
    app.dependency_overrides[get_current_actor] = lambda: actor(Role.SECRETARY)
    app.dependency_overrides[get_bll_export] = lambda: bll
    try:
        client = TestClient(app)
        xlsx = client.get("/api/v1/training-sessions/export?format=xlsx&from=2026-06-01")
        pdf = client.get("/api/v1/training-sessions/export?format=pdf")
        bad = client.get("/api/v1/training-sessions/export?format=docx")
    finally:
        app.dependency_overrides.clear()
    assert xlsx.status_code == 200
    assert xlsx.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert xlsx.headers["content-disposition"].startswith('attachment; filename="sessions-')
    assert pdf.headers["content-type"] == "application/pdf" and pdf.content.startswith(b"%PDF")
    assert bad.status_code == 422
