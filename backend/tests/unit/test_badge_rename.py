"""Tous les badges commencent par B (2026-12-03) : la commande `rename-badges`."""

import pytest

from app.bll.bll_login_notice import BADGE_SUBJECT, BllLoginNotice
from app.bll.bll_user import BllUser
from app.cli import EXIT_FAILED, EXIT_OK, main
from app.core.exceptions import BadgeRenameError
from tests.unit.fakes import FakeDalUser, FakeEmail


@pytest.fixture
def world():
    dal, email = FakeDalUser(), FakeEmail()
    return BllUser(dal=dal, email=email), dal, email


def _badges(dal: FakeDalUser) -> set[str]:
    return {u.badge for u in dal.users.values()}


def test_only_the_letter_changes_and_b_badges_are_left_alone(world) -> None:
    bll, dal, _ = world
    for badge in ("A09-09", "E05-55", "B07-42"):
        dal.add_user_with_password(badge, "x")
    changes = bll.rename_badges()
    assert sorted((c.old_badge, c.user.badge) for c in changes) == [("A09-09", "B09-09"), ("E05-55", "B05-55")]
    assert _badges(dal) == {"B09-09", "B05-55", "B07-42"}


def test_two_accounts_landing_on_the_same_badge_stop_everything(world) -> None:
    bll, dal, _ = world
    for badge in ("D01-01", "S01-01", "A07-42", "B07-42", "E05-55"):
        dal.add_user_with_password(badge, "x")
    with pytest.raises(BadgeRenameError) as refused:
        bll.rename_badges()
    assert refused.value.problems == [
        "B01-01 serait porté par D01-01 et S01-01 : donnez un autre badge avec --map ANCIEN=NOUVEAU.",
        "B07-42 serait porté par B07-42 et A07-42 : donnez un autre badge avec --map ANCIEN=NOUVEAU.",
    ]
    assert _badges(dal) == {"D01-01", "S01-01", "A07-42", "B07-42", "E05-55"}


def test_a_chosen_badge_settles_a_clash(world) -> None:
    bll, dal, _ = world
    for badge in ("D01-01", "S01-01"):
        dal.add_user_with_password(badge, "x")
    bll.rename_badges({" s01-01 ": "b01-11"})
    assert _badges(dal) == {"B01-01", "B01-11"}


@pytest.mark.parametrize(
    ("chosen", "problem"),
    [
        ({"Z99-99": "B99-99"}, "Z99-99 : aucun compte à renommer ne porte ce badge."),
        ({"B07-42": "B07-43"}, "B07-42 : aucun compte à renommer ne porte ce badge."),
        ({"A09-09": "C09-09"}, "A09-09 → C09-09 : ce badge n'a pas la forme B00-00."),
    ],
)
def test_a_wrong_choice_is_refused_and_nothing_changes(world, chosen, problem) -> None:
    bll, dal, _ = world
    for badge in ("A09-09", "B07-42"):
        dal.add_user_with_password(badge, "x")
    with pytest.raises(BadgeRenameError) as refused:
        bll.rename_badges(chosen)
    assert refused.value.problems == [problem]
    assert _badges(dal) == {"A09-09", "B07-42"}


def test_nothing_to_rename(world) -> None:
    bll, dal, _ = world
    dal.add_user_with_password("B07-42", "x")
    assert bll.rename_badges() == []


def test_the_command_renames_and_writes_to_each_holder(world, capsys) -> None:
    bll, dal, _ = world
    dal.add_user_with_password("A09-09", "x")
    sent = FakeEmail()
    assert main(["rename-badges"], bll=bll, notice=BllLoginNotice(sent)) == EXIT_OK
    out = capsys.readouterr().out
    assert "A09-09 → B09-09 (Marie Joseph) : email envoyé." in out and "1 badge(s) changé(s)." in out
    [email] = sent.sent
    assert email["subject"] == BADGE_SUBJECT and email["to"] == "A09-09@example.test"
    assert "devient B09-09 (au lieu de A09-09)" in email["body"]
    assert "votre mot de passe ne change pas" in email["body"]


def test_a_failed_email_does_not_undo_the_rename(world, capsys) -> None:
    bll, dal, _ = world
    dal.add_user_with_password("A09-09", "x")
    assert main(["rename-badges"], bll=bll, notice=BllLoginNotice(FakeEmail(fails=True))) == EXIT_OK
    assert "email NON envoyé, prévenez la personne" in capsys.readouterr().out
    assert _badges(dal) == {"B09-09"}


def test_the_command_lists_the_clashes_and_changes_nothing(world, capsys) -> None:
    bll, dal, _ = world
    for badge in ("D01-01", "S01-01"):
        dal.add_user_with_password(badge, "x")
    sent = FakeEmail()
    assert main(["rename-badges"], bll=bll, notice=BllLoginNotice(sent)) == EXIT_FAILED
    assert "B01-01 serait porté par D01-01 et S01-01" in capsys.readouterr().err
    assert sent.sent == [] and _badges(dal) == {"D01-01", "S01-01"}

    assert main(["rename-badges", "--map", "S01-01=B01-11"], bll=bll, notice=BllLoginNotice(sent)) == EXIT_OK
    assert _badges(dal) == {"B01-01", "B01-11"} and len(sent.sent) == 2


def test_a_malformed_map_is_refused(world, capsys) -> None:
    bll, *_ = world
    assert main(["rename-badges", "--map", "A09-09"], bll=bll, notice=BllLoginNotice(FakeEmail())) == EXIT_FAILED
    assert "--map attend ANCIEN=NOUVEAU" in capsys.readouterr().err


def test_nothing_to_rename_says_so(world, capsys) -> None:
    bll, dal, _ = world
    dal.add_user_with_password("B07-42", "x")
    assert main(["rename-badges"], bll=bll, notice=BllLoginNotice(FakeEmail())) == EXIT_OK
    assert "rien à changer" in capsys.readouterr().out
