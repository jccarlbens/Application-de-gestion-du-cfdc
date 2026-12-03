"""La recherche de sessions sur un vrai PostgreSQL (US-028) : par formation, sur
une période ouverte ou à cheval, avec le nombre d'inscrits. Données en 2031."""

import uuid
from datetime import date

import pytest

from app.bll.bll_training_session import BllTrainingSession
from app.dal.dal_participant import ParticipantModel
from app.dal.dal_training import DalTraining
from app.dal.dal_training_request import DalTrainingRequest
from app.dal.dal_training_session import DalTrainingSession
from app.entities.ent_user import EntActor, Role
from tests.integration.world import World

pytestmark = pytest.mark.integration

RAMP = uuid.UUID("0b1e0c3a-0000-4000-8000-000000000012")
TODAY = date(2031, 6, 15)


def search(session_factory, **filters):
    bll = BllTrainingSession(
        DalTrainingSession(session_factory), DalTraining(session_factory), DalTrainingRequest(session_factory), today=lambda: TODAY
    )
    return bll.list(EntActor(user_id=uuid.uuid4(), roles=frozenset({Role.SECRETARY})), **filters)


def test_sessions_of_a_training_on_an_open_or_straddling_period(session_factory) -> None:
    world = World(session_factory, "B82-82")
    ramp, other = world.training(RAMP), world.training(RAMP)
    january = world.session(ramp, date(2031, 1, 10), date(2031, 1, 12))
    straddling = world.session(ramp, date(2031, 3, 30), date(2031, 4, 2))
    july = world.session(ramp, date(2031, 7, 1), date(2031, 7, 3))
    world.session(other, date(2031, 3, 1), date(2031, 3, 2))

    ids = lambda sessions: [s.id for s in sessions]  # noqa: E731
    # À venir d'abord, puis les passées, les plus récentes en tête.
    assert ids(search(session_factory, training_id=ramp.id)) == [july.id, straddling.id, january.id]
    assert ids(search(session_factory, training_id=ramp.id, period=(date(2031, 4, 1), date(2031, 6, 30)))) == [straddling.id]
    assert ids(search(session_factory, training_id=ramp.id, period=(date(2031, 4, 1), None))) == [july.id, straddling.id]
    assert ids(search(session_factory, training_id=ramp.id, period=(None, date(2031, 3, 30)))) == [straddling.id, january.id]


def test_enrolled_counts_active_enrollments_of_live_participants(session_factory) -> None:
    world = World(session_factory, "B83-83")
    session = world.session(world.training(RAMP), date(2031, 6, 1), date(2031, 6, 3))
    world.enroll(session, world.person())
    world.enroll(session, world.person(), withdrawn=True)
    gone = world.person()
    world.enroll(session, gone)
    world.delete(ParticipantModel, gone.id)

    [found] = search(session_factory, training_id=session.training_id)
    assert found.enrolled == 1
