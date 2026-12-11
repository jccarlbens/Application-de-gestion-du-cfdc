"""Les routes des participants (US-018 à US-020) : les réponses passent par
les DTO, et les données personnelles restent nulles pour la secrétaire."""

import uuid
from datetime import date, time

import pytest
from fastapi.testclient import TestClient

from app.api.v1 import participants as participants_routes
from app.api.v1.participants import get_bll_participant
from app.api.v1.security import get_current_actor
from app.bll.bll_participant import BllParticipant
from app.entities.ent_participant import EntEnrolledName, EntMyScheduleBlock
from app.entities.ent_user import Role
from app.main import app
from tests.unit.fakes import actor
from tests.unit.test_bll_participant import PERSON, TODAY, NOW, FakeParticipants, FakeSessions, _session


ENROLLMENT, BLOCK = uuid.uuid4(), uuid.uuid4()


@pytest.fixture
def client(monkeypatch):
    # La route date le statut des sessions avec le jour réel : on le fige au
    # TODAY des tests, sinon la session « planifiée » devient « terminée »
    # passé sa date de fin.
    monkeypatch.setattr(participants_routes, "local_today", lambda: TODAY)
    planned = _session()
    bll = BllParticipant(FakeParticipants(), FakeSessions(planned), today=lambda: TODAY, clock=lambda: NOW)
    person = bll.enroll(actor(Role.IT_ADMIN), planned.id, participant=PERSON).participant
    who = {"actor": actor(Role.SECRETARY)}
    app.dependency_overrides[get_bll_participant] = lambda: bll
    app.dependency_overrides[get_current_actor] = lambda: who["actor"]
    yield TestClient(app), person, planned, who
    app.dependency_overrides.clear()


def test_the_list_the_record_and_the_correction_answer(client) -> None:
    http, person, planned, who = client
    page = http.get("/api/v1/participants", params={"q": "jos"}).json()
    assert page["has_more"] is False
    assert [(r["last_name"], r["session_count"], r["nif"]) for r in page["items"]] == [("Joseph", 1, None)]
    record = http.get(f"/api/v1/participants/{person.id}").json()
    assert record["created_by_name"] == "Lucie Paul (S01-01)" and record["nif"] is None
    assert [(s["id"], s["status"]) for s in record["sessions"]] == [(str(planned.id), "planned")]
    assert http.put(f"/api/v1/participants/{person.id}", json={}).status_code == 403
    who["actor"] = actor(Role.IT_ADMIN)
    fixed = http.put(f"/api/v1/participants/{person.id}", json={**PERSON, "job_title": "Cheffe"}).json()
    assert fixed["job_title"] == "Cheffe" and fixed["nif"] == "0012345678"


def test_my_sessions_sends_only_first_and_last_names() -> None:
    session = _session()

    class OnlyMySessions:
        def my_sessions(self, actor):
            return [(session, [EntMyScheduleBlock(session.id, date(2026, 12, 1), time(8), time(12), "Vitesses", BLOCK)],
                     [EntEnrolledName(session.id, "Marie", "Joseph", ENROLLMENT)])]

    app.dependency_overrides[get_bll_participant] = lambda: OnlyMySessions()
    app.dependency_overrides[get_current_actor] = lambda: actor(Role.TRAINER)
    try:
        [item] = TestClient(app).get("/api/v1/me/sessions").json()
    finally:
        app.dependency_overrides.clear()
    # Le prénom, le nom, et l'identifiant de l'inscription (pour une demande de correction, US-021) : rien d'autre.
    assert item["participants"] == [{"first_name": "Marie", "last_name": "Joseph", "enrollment_id": str(ENROLLMENT)}]
    assert item["blocks"] == [{"id": str(BLOCK), "day": "2026-12-01", "starts_at": "08:00:00", "ends_at": "12:00:00", "module_title": "Vitesses"}]
    assert item["session"]["id"] == str(session.id) and uuid.UUID(item["session"]["id"])
