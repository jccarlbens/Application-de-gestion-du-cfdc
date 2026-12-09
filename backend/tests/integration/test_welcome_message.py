"""Le message d'accueil sur un vrai PostgreSQL (US-031) : une seule ligne,
signée, et chaque changement au journal. Tout est annulé à la fin du test."""

from datetime import UTC, datetime

import pytest

from app.bll.bll_welcome_message import BllWelcomeMessage
from app.dal.dal_audit import DalAudit
from app.dal.dal_welcome_message import DalWelcomeMessage
from app.entities.ent_user import EntActor, Role
from tests.integration.world import World

pytestmark = pytest.mark.integration


def test_one_signed_message_and_every_change_in_the_journal(session_factory) -> None:
    world = World(session_factory)
    coordinator = EntActor(user_id=world.user.id, roles=frozenset({Role.COORDINATOR}))
    clock = iter(datetime(2031, 6, 15, h, tzinfo=UTC) for h in (9, 10, 11))
    bll = BllWelcomeMessage(DalWelcomeMessage(session_factory), clock=lambda: next(clock))
    before = DalWelcomeMessage(session_factory).get()

    first = bll.save(coordinator, "Bienvenue\nà tous")
    second = bll.save(coordinator, "Réunion lundi")
    emptied = bll.save(coordinator, "")

    assert first.id == second.id == emptied.id
    assert (first.text, first.updated_by_name) == ("Bienvenue\nà tous", "Prénom Nom")
    assert emptied.text == "" and emptied.updated_at == datetime(2031, 6, 15, 11, tzinfo=UTC)
    assert bll.get(coordinator) == emptied

    entries = DalAudit(session_factory).history("welcome_messages", str(first.id))
    texts = [(e.action, (e.before or {}).get("text"), (e.after or {}).get("text")) for e in entries]
    expected = [("update", "Bienvenue\nà tous", "Réunion lundi"), ("update", "Réunion lundi", "")]
    assert texts[-2:] == expected
    if before is None:  # base sans message : la première écriture crée la ligne
        assert texts[0] == ("create", None, "Bienvenue\nà tous")
    assert all(e.actor_user_id == world.user.id for e in entries[-3:])
