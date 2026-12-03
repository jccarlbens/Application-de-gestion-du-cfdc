"""L'email de chaque connexion (US-026)."""

from datetime import UTC, datetime

import pytest

from app.bll.bll_login_notice import SUBJECT, BllLoginNotice, compose_body, describe_browser, format_local_moment
from app.bll.bll_password import hash_password
from tests.unit.fakes import FakeDalUser, FakeEmail

CHROME_WINDOWS = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


@pytest.mark.parametrize(
    ("user_agent", "expected"),
    [
        (CHROME_WINDOWS, "Chrome sur Windows"),
        (CHROME_WINDOWS + " Edg/131.0.0.0", "Edge sur Windows"),
        ("Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0", "Firefox sur Linux"),
        (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko)"
            " Version/18.1 Safari/605.1.15",
            "Safari sur macOS",
        ),
        (
            "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko)"
            " Version/18.1 Mobile/15E148 Safari/604.1",
            "Safari sur iOS",
        ),
        (
            "Mozilla/5.0 (Linux; Android 14; SM-A146B) AppleWebKit/537.36 (KHTML, like Gecko)"
            " Chrome/131.0.0.0 Mobile Safari/537.36",
            "Chrome sur Android",
        ),
        ("Mozilla/5.0 (Windows NT 10.0) OPR/114.0 Chrome/130.0 Safari/537.36", "Opera sur Windows"),
        ("curl/8.5.0", "navigateur inconnu"),
        ("", "navigateur inconnu"),
        (None, "navigateur inconnu"),
    ],
)
def test_the_browser_gets_a_simple_name(user_agent, expected) -> None:
    assert describe_browser(user_agent) == expected


def test_the_moment_is_written_in_the_aan_time_zone() -> None:
    # 14 h 42 UTC = 9 h 42 à Port-au-Prince (UTC−5 en décembre).
    assert format_local_moment(datetime(2026, 12, 3, 14, 42, tzinfo=UTC)) == "jeudi 3 décembre 2026 à 9 h 42"


def test_after_midnight_utc_it_is_still_the_day_before_in_haiti() -> None:
    assert format_local_moment(datetime(2026, 12, 4, 2, 5, tzinfo=UTC)) == "jeudi 3 décembre 2026 à 21 h 05"


@pytest.fixture
def user():
    return FakeDalUser().add_user_with_password("B07-42", hash_password("formation2026"))


def test_the_email_says_who_when_which_browser_and_which_address(user) -> None:
    email = FakeEmail()
    BllLoginNotice(email=email).send(user, datetime(2026, 12, 3, 14, 42, tzinfo=UTC), "10.0.3.15", CHROME_WINDOWS)

    assert len(email.sent) == 1
    sent = email.sent[0]
    assert sent["to"] == "B07-42@example.test"
    assert sent["subject"] == SUBJECT == "CUFDC — Nouvelle connexion à votre compte"
    assert sent["body"] == (
        "Bonjour Marie,\n\n"
        "Une connexion à votre compte (badge B07-42) a eu lieu le jeudi 3 décembre 2026 à 9 h 42.\n\n"
        "Navigateur : Chrome sur Windows\n"
        "Adresse IP : 10.0.3.15\n\n"
        "Si ce n'est pas vous, contactez l'administrateur informatique.\n"
    )


def test_an_unknown_address_is_said_so(user) -> None:
    body = compose_body(user, datetime(2026, 12, 3, 14, 42, tzinfo=UTC), None, None)
    assert "Adresse IP : inconnue" in body and "Navigateur : navigateur inconnu" in body


class _Broken:
    def send(self, **_kwargs) -> None:
        raise ConnectionRefusedError("SMTP absent")


@pytest.mark.parametrize("email", [FakeEmail(fails=True), _Broken()])
def test_a_failed_send_never_raises_and_is_logged_without_the_address(user, email, caplog) -> None:
    BllLoginNotice(email=email).send(user, datetime(2026, 12, 3, 14, 42, tzinfo=UTC), "10.0.3.15", CHROME_WINDOWS)
    output = caplog.text
    assert "login_notice_failed" in output
    assert "example.test" not in output and "B07-42" not in output


def test_the_blocked_email_says_when_from_where_and_who_unblocks(user) -> None:
    email = FakeEmail()
    BllLoginNotice(email=email).send_blocked(
        user, datetime(2026, 12, 3, 14, 42, tzinfo=UTC), "10.0.3.15", CHROME_WINDOWS
    )
    assert email.sent == [{
        "to": "B07-42@example.test",
        "subject": "CUFDC — Votre compte est bloqué",
        "body": (
            "Bonjour Marie,\n\n"
            "Votre compte (badge B07-42) a été bloqué le jeudi 3 décembre 2026 à 9 h 42, "
            "après 5 tentatives de connexion erronées consécutives.\n\n"
            "Dernière tentative :\n"
            "Navigateur : Chrome sur Windows\n"
            "Adresse IP : 10.0.3.15\n\n"
            "Si ce n'est pas vous, contactez l'administrateur informatique. "
            "Seul l'administrateur peut débloquer votre compte.\n"
        ),
    }]


def test_a_failed_blocked_email_never_raises(user, caplog) -> None:
    BllLoginNotice(email=FakeEmail(fails=True)).send_blocked(
        user, datetime(2026, 12, 3, 14, 42, tzinfo=UTC), None, None
    )
    assert "blocked_notice_failed" in caplog.text and "example.test" not in caplog.text
