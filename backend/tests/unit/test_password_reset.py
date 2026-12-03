"""Mot de passe oublié (US-006)."""

import re
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.api.v1.auth import get_bll_login_notice
from app.api.v1.security import get_bll_auth, get_current_actor
from app.api.v1.users import get_bll_user
from app.bll.bll_auth import BllAuth
from app.bll.bll_login_notice import BllLoginNotice, compose_changed_body, compose_reset_body
from app.bll.bll_password import hash_password, verify_password
from app.bll.bll_user import AccountInput, BllUser
from app.core.exceptions import InvalidPasswordLinkError, SessionExpiredError
from app.entities.ent_user import EntActor, LinkPurpose, Role
from app.main import app
from tests.unit.fakes import FakeDalAuth, FakeDalUser, FakeEmail, actor

NOW = datetime(2026, 12, 3, 14, 0, tzinfo=UTC)
OLD = "formation2026"
NEW = "nouveau2027"


@pytest.fixture
def world():
    users, auth = FakeDalUser(), FakeDalAuth()
    users.auth = auth
    clock = {"now": NOW}
    accounts = BllUser(dal=users, email=FakeEmail(), clock=lambda: clock["now"])
    login = BllAuth(dal_user=users, dal_auth=auth, clock=lambda: clock["now"])
    user = users.add_user_with_password("B07-42", hash_password(OLD))
    return accounts, login, users, clock, user


def test_an_active_account_gets_a_one_hour_reset_link(world) -> None:
    accounts, _, users, _, user = world
    link = accounts.request_password_reset(" b07-42 ")
    assert link is not None and link.user.id == user.id
    assert link.expires_at == NOW + timedelta(hours=1)
    stored = [t for t in users.tokens.values() if t["user_id"] == user.id]
    assert [t["purpose"] for t in stored] == [LinkPurpose.RESET]


@pytest.mark.parametrize("badge", ["Z99-99", "", "n'importe quoi"])
def test_an_unknown_or_malformed_badge_gets_nothing(world, badge) -> None:
    accounts, *_ = world
    assert accounts.request_password_reset(badge) is None


def test_blocked_and_deactivated_accounts_get_nothing(world) -> None:
    accounts, _, users, _, user = world
    users.block(user.id, NOW)
    assert accounts.request_password_reset("B07-42") is None
    users.users[user.id] = replace(users.users[user.id], is_blocked=False, is_active=False)
    assert accounts.request_password_reset("B07-42") is None
    assert users.tokens == {}


def test_a_second_request_within_five_minutes_sends_nothing(world) -> None:
    accounts, _, _, clock, _ = world
    assert accounts.request_password_reset("B07-42") is not None
    clock["now"] = NOW + timedelta(minutes=4, seconds=59)
    assert accounts.request_password_reset("B07-42") is None
    clock["now"] = NOW + timedelta(minutes=5)
    assert accounts.request_password_reset("B07-42") is not None


def test_a_new_link_cancels_the_previous_one(world) -> None:
    accounts, _, _, clock, _ = world
    first = accounts.request_password_reset("B07-42")
    clock["now"] = NOW + timedelta(minutes=6)
    second = accounts.request_password_reset("B07-42")
    with pytest.raises(InvalidPasswordLinkError):
        accounts.set_password_with_link(first.token, NEW)
    assert accounts.set_password_with_link(second.token, NEW).purpose is LinkPurpose.RESET


def test_the_reset_link_expires_after_one_hour(world) -> None:
    accounts, _, _, clock, _ = world
    link = accounts.request_password_reset("B07-42")
    clock["now"] = NOW + timedelta(hours=1)
    with pytest.raises(InvalidPasswordLinkError):
        accounts.set_password_with_link(link.token, NEW)


def test_resetting_changes_the_password_and_closes_open_sessions(world) -> None:
    accounts, login, users, _, user = world
    token = login.login("B07-42", OLD).token
    link = accounts.request_password_reset("B07-42")

    used = accounts.set_password_with_link(link.token, NEW)

    assert used.user.id == user.id and used.used_at == NOW
    assert verify_password(users.password_hashes[user.id], NEW)
    with pytest.raises(SessionExpiredError):
        login.authenticate(token)
    assert login.login("B07-42", NEW).user.id == user.id


def test_a_pending_account_can_ask_again_for_a_link(world) -> None:
    accounts, _, users, clock, _ = world
    new_account = AccountInput("C03-33", "Léa", "Exemple", "lea@example.test", None, ["secretary"])
    pending = accounts.create_user(actor(Role.IT_ADMIN), new_account)
    link = accounts.request_password_reset("C03-33")
    assert link is not None and link.user.id == pending.id


def test_the_reset_and_changed_emails_say_what_to_do() -> None:
    user = FakeDalUser().add_user_with_password("B07-42", "x")
    reset = compose_reset_body(user, "http://localhost:8080/mot-de-passe?jeton=abc")
    assert reset == (
        "Bonjour Marie,\n\n"
        "Une réinitialisation du mot de passe a été demandée pour votre compte (badge B07-42).\n"
        "Choisissez un nouveau mot de passe en ouvrant ce lien, valable 1 heure :\n"
        "http://localhost:8080/mot-de-passe?jeton=abc\n\n"
        "Si vous n'avez rien demandé, ignorez ce message : votre mot de passe ne change pas.\n"
    )
    assert compose_changed_body(user, NOW) == (
        "Bonjour Marie,\n\n"
        "Le mot de passe de votre compte (badge B07-42) a été changé le jeudi 3 décembre 2026 à 9 h 00.\n"
        "Toutes vos sessions ouvertes ont été fermées.\n\n"
        "Si ce n'est pas vous, contactez l'administrateur informatique.\n"
    )


def test_failed_reset_emails_never_raise(caplog) -> None:
    user = FakeDalUser().add_user_with_password("B07-42", "x")
    notice = BllLoginNotice(email=FakeEmail(fails=True))
    notice.send_reset_link(user, "abc")
    notice.send_password_changed(user, NOW)
    assert "reset_link_failed" in caplog.text and "password_changed_notice_failed" in caplog.text
    assert "example.test" not in caplog.text


# --- Routes ---------------------------------------------------------------------

MESSAGE = (
    "Si ce numéro de badge correspond à un compte actif, un lien pour choisir un nouveau mot de passe "
    "vient d'être envoyé à son adresse email. Il est valable 1 heure."
)


@pytest.fixture
def client():
    users, auth = FakeDalUser(), FakeDalAuth()
    users.auth = auth
    users.add_user_with_password("B07-42", hash_password(OLD))
    notices = FakeEmail()
    app.dependency_overrides[get_bll_user] = lambda: BllUser(dal=users, email=FakeEmail())
    app.dependency_overrides[get_bll_auth] = lambda: BllAuth(dal_user=users, dal_auth=auth)
    app.dependency_overrides[get_bll_login_notice] = lambda: BllLoginNotice(email=notices)
    yield TestClient(app), notices
    app.dependency_overrides.clear()


def test_the_answer_is_the_same_whether_the_badge_exists_or_not(client) -> None:
    http, notices = client
    known = http.post("/api/v1/password/forgot", json={"badge": "B07-42"})
    unknown = http.post("/api/v1/password/forgot", json={"badge": "Z99-99"})
    again = http.post("/api/v1/password/forgot", json={"badge": "B07-42"})
    for response in (known, unknown, again):
        assert response.status_code == 202
        assert response.json() == {"message": MESSAGE}
    assert [m["subject"] for m in notices.sent] == ["CUFDC — Réinitialiser votre mot de passe"]


def test_following_the_link_changes_the_password_and_warns_the_holder(client) -> None:
    http, notices = client
    http.post("/api/v1/password/forgot", json={"badge": "B07-42"})
    token = re.search(r"jeton=([\w-]+)", notices.sent[0]["body"]).group(1)

    assert http.post("/api/v1/password/setup", json={"token": token, "password": NEW}).status_code == 204
    assert notices.sent[-1]["subject"] == "CUFDC — Votre mot de passe a été changé"
    assert http.post("/api/v1/auth/login", json={"badge": "B07-42", "password": NEW}).status_code == 200


def test_a_first_password_link_sends_no_changed_email(client) -> None:
    http, notices = client
    creation_mail = FakeEmail()
    users = FakeDalUser()
    app.dependency_overrides[get_bll_user] = lambda: BllUser(dal=users, email=creation_mail)
    admin = users.add_user_with_password("A01-01", "x", roles=(Role.IT_ADMIN,))
    app.dependency_overrides[get_current_actor] = lambda: EntActor(user_id=admin.id, roles=frozenset({Role.IT_ADMIN}))
    account = {
        "badge": "C03-33", "first_name": "Léa", "last_name": "Exemple",
        "email": "lea@example.test", "phone": None, "roles": ["secretary"],
    }
    http.post("/api/v1/users", json=account)
    app.dependency_overrides.pop(get_current_actor)
    token = re.search(r"jeton=([\w-]+)", creation_mail.sent[0]["body"]).group(1)

    assert http.post("/api/v1/password/setup", json={"token": token, "password": NEW}).status_code == 204
    assert notices.sent == []
