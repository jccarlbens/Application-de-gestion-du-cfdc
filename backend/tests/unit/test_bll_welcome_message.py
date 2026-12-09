"""Le message d'accueil (US-031) : la BLL et ses routes, sans base."""

import uuid
from dataclasses import replace
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.api.v1.security import get_current_actor
from app.api.v1.welcome_message import get_bll_welcome_message
from app.bll.bll_history import BllHistory
from app.bll.bll_welcome_message import BllWelcomeMessage, clean_message
from app.core.exceptions import ForbiddenError, InvalidInputError
from app.entities.ent_user import Role
from app.entities.ent_welcome_message import WELCOME_MESSAGE_MAX, EntWelcomeMessage
from app.main import app
from tests.unit.fakes import actor

NOW = datetime(2026, 12, 9, 14, tzinfo=UTC)


class FakeDalWelcomeMessage:
    def __init__(self) -> None:
        self.message: EntWelcomeMessage | None = None

    def get(self) -> EntWelcomeMessage | None:
        return self.message

    def save(self, text: str, user_id: uuid.UUID, now: datetime) -> EntWelcomeMessage:
        if self.message is None:
            self.message = EntWelcomeMessage(uuid.uuid4(), text, now, "Marie Pierre")
        else:
            self.message = replace(self.message, text=text, updated_at=now)
        return self.message


def bll() -> BllWelcomeMessage:
    return BllWelcomeMessage(FakeDalWelcomeMessage(), clock=lambda: NOW)


def test_nothing_until_written() -> None:
    assert bll().get(actor(Role.SECRETARY)) is None


def test_the_coordinator_writes_replaces_and_empties() -> None:
    welcome = bll()
    coordinator = actor(Role.COORDINATOR)
    first = welcome.save(coordinator, "  Bienvenue.\r\nRéunion lundi.  ")
    assert first.text == "Bienvenue.\nRéunion lundi."
    assert welcome.save(coordinator, "Autre chose").id == first.id
    assert welcome.save(coordinator, "   ").text == ""
    assert welcome.save(coordinator, None).text == ""


@pytest.mark.parametrize("role", [r for r in Role if r is not Role.COORDINATOR])
def test_no_other_role_writes_not_even_the_admin(role) -> None:
    with pytest.raises(ForbiddenError):
        bll().save(actor(role), "Bonjour")


def test_a_thousand_characters_at_most() -> None:
    welcome = bll()
    assert len(welcome.save(actor(Role.COORDINATOR), "x" * WELCOME_MESSAGE_MAX).text) == WELCOME_MESSAGE_MAX
    with pytest.raises(InvalidInputError, match="1000 caractères"):
        welcome.save(actor(Role.COORDINATOR), "x" * (WELCOME_MESSAGE_MAX + 1))


def test_line_breaks_are_kept() -> None:
    assert clean_message("\n a\n\nb \n") == "a\n\nb"


def test_history_is_for_the_coordinator_and_the_admin_only() -> None:
    class NoAudit:
        def history(self, subject_type, subject_id):
            return []

    history = BllHistory(NoAudit())
    for role in (Role.COORDINATOR, Role.IT_ADMIN):
        assert history.history(actor(role), "welcome_messages", str(uuid.uuid4())) == []
    for role in (Role.SECRETARY, Role.SERVICE_HEAD, Role.TRAINER, Role.DIRECTION):
        with pytest.raises(ForbiddenError):
            history.history(actor(role), "welcome_messages", str(uuid.uuid4()))


@pytest.fixture
def client():
    who = {"actor": actor(Role.TRAINER)}
    shared = bll()
    app.dependency_overrides[get_bll_welcome_message] = lambda: shared
    app.dependency_overrides[get_current_actor] = lambda: who["actor"]
    yield TestClient(app), who
    app.dependency_overrides.clear()


def test_the_routes(client) -> None:
    http, who = client
    assert http.get("/api/v1/welcome-message").json() is None
    assert http.put("/api/v1/welcome-message", json={"text": "Bonjour"}).status_code == 403
    who["actor"] = actor(Role.IT_ADMIN)
    assert http.put("/api/v1/welcome-message", json={"text": "Bonjour"}).status_code == 403
    who["actor"] = actor(Role.COORDINATOR)
    saved = http.put("/api/v1/welcome-message", json={"text": "Bonjour\nà tous"}).json()
    assert saved["text"] == "Bonjour\nà tous" and saved["updated_by_name"] == "Marie Pierre"
    too_long = http.put("/api/v1/welcome-message", json={"text": "x" * 1001})
    assert too_long.status_code == 422
    who["actor"] = actor(Role.TRAINER)
    assert http.get("/api/v1/welcome-message").json()["text"] == "Bonjour\nà tous"
