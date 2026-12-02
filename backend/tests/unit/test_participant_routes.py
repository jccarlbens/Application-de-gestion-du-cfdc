"""Les routes des participants (US-018, US-019) : les réponses passent par
les DTO, et les données personnelles restent nulles pour la secrétaire."""

import pytest
from fastapi.testclient import TestClient

from app.api.v1.participants import get_bll_participant
from app.api.v1.security import get_current_actor
from app.bll.bll_participant import BllParticipant
from app.entities.ent_user import Role
from app.main import app
from tests.unit.fakes import actor
from tests.unit.test_bll_participant import PERSON, TODAY, NOW, FakeParticipants, FakeSessions, _session


@pytest.fixture
def client():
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
