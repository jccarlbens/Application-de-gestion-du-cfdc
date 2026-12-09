"""Le tableau de bord sur un vrai PostgreSQL (US-032) : les fenêtres, les
fiches supprimées, et les chiffres du mois égaux à ceux de la vue d'ensemble.
Les sessions sont posées en 2031 ; tout est annulé à la fin du test."""

import uuid
from datetime import UTC, date, datetime, timedelta

import pytest

from app.bll.bll_dashboard import BllDashboard
from app.bll.bll_overview import BllOverview
from app.dal.dal_correction import CorrectionRequestModel, DalCorrection
from app.dal.dal_dashboard import DalDashboard
from app.dal.dal_overview import DalOverview
from app.dal.dal_participant import DalParticipant, ParticipantModel
from app.dal.dal_training_request import TrainingRequestModel
from app.dal.dal_training_session import TrainingSessionModel
from app.entities.ent_user import EntActor, Role
from tests.integration.world import World

pytestmark = pytest.mark.integration

RAMP = uuid.UUID("0b1e0c3a-0000-4000-8000-000000000012")
TODAY = date(2031, 6, 15)


def test_upcoming_sessions_window_limit_and_trainer_filter(session_factory) -> None:
    world = World(session_factory)
    ramp = world.training(RAMP)
    running = world.session(ramp, date(2031, 6, 14), date(2031, 6, 16))
    in_week = [world.session(ramp, date(2031, 6, 15) + timedelta(days=i), date(2031, 6, 22)) for i in range(1, 7)]
    world.session(ramp, date(2031, 6, 23), date(2031, 6, 24))  # au-delà de 7 jours
    world.session(ramp, date(2031, 6, 10), date(2031, 6, 14))  # finie hier
    world.session(ramp, date(2031, 6, 16), date(2031, 6, 16), status="cancelled")
    gone = world.session(ramp, date(2031, 6, 16), date(2031, 6, 16))
    world.delete(TrainingSessionModel, gone.id)
    world.enroll(running, world.person())

    dal = DalDashboard(session_factory)
    sessions, total = dal.upcoming_sessions(TODAY, TODAY + timedelta(days=7), 5)
    # La base de développement n'a rien en 2031 : seules nos sessions comptent.
    assert total == 7
    assert [s.id for s in sessions] == [running.id] + [s.id for s in in_week[:4]]
    assert sessions[0].enrolled == 1
    mine, mine_total = dal.upcoming_sessions(TODAY, TODAY + timedelta(days=7), 5, [in_week[2].id])
    assert ([s.id for s in mine], mine_total) == ([in_week[2].id], 1)


def test_activity_counts_what_was_recorded_and_still_stands(session_factory) -> None:
    dal = DalDashboard(session_factory)
    since = datetime.now(UTC) - timedelta(minutes=1)
    before = dal.activity(since)
    world = World(session_factory)
    ramp = world.training(RAMP)
    world.request(ramp, date(2020, 1, 1))  # reçue il y a longtemps, enregistrée maintenant : compte
    deleted_request = world.request(ramp, date(2031, 6, 1))
    world.delete(TrainingRequestModel, deleted_request.id)
    session = world.session(ramp, date(2031, 6, 1), date(2031, 6, 2))
    world.enroll(session, world.person())
    world.enroll(session, world.person(), withdrawn=True)
    gone = world.person()
    world.enroll(session, gone)
    world.delete(ParticipantModel, gone.id)
    after = dal.activity(since)
    assert tuple(a - b for a, b in zip(after, before)) == (1, 1, 1)
    assert dal.activity(datetime.now(UTC) + timedelta(minutes=1)) == (0, 0, 0)


def test_waiting_counts(session_factory) -> None:
    dal = DalDashboard(session_factory)
    before = dal.requests_to_plan()
    world = World(session_factory)
    ramp = world.training(RAMP)
    world.request(ramp, date(2031, 6, 1))
    planned = world.request(ramp, date(2031, 6, 1))
    world.session(ramp, date(2031, 6, 20), date(2031, 6, 21), request=planned)
    world.request(ramp, date(2031, 6, 1), closed=True)
    failed = world.request(ramp, date(2031, 6, 1))
    world.session(ramp, date(2031, 6, 20), date(2031, 6, 21), status="cancelled", request=failed)
    # Seule la demande reçue, sans session ni classement, est à planifier (US-033).
    assert dal.requests_to_plan() == before + 1

    now = datetime.now(UTC)
    for status, decided in (("pending", None), ("corrected", now), ("refused", now - timedelta(days=8)), ("cancelled", now)):
        world._add(CorrectionRequestModel(
            target_type="training", target_id=ramp.id, target_label="Rampe", subject_type="trainings",
            subject_id=ramp.id, kind="modify", text="Erreur", status=status, requested_by=world.user.id,
            decided_at=decided,
        ))
    assert dal.my_corrections(world.user.id, now - timedelta(days=7)) == (1, 1)


def test_the_month_equals_the_overview(session_factory) -> None:
    world = World(session_factory)
    coordinator = EntActor(user_id=world.user.id, roles=frozenset({Role.COORDINATOR}))
    overview = BllOverview(DalOverview(session_factory), today=lambda: TODAY)
    bll = BllDashboard(
        DalDashboard(session_factory), overview, DalCorrection(session_factory), DalParticipant(session_factory),
        today=lambda: TODAY,
    )
    ramp = world.training(RAMP)
    held = world.session(ramp, date(2031, 6, 2), date(2031, 6, 4))
    world.enroll(held, world.person())
    d = bll.dashboard(coordinator)
    expected = overview.overview(coordinator)
    assert (d.month_from, d.month_to) == (date(2031, 6, 1), date(2031, 6, 30))
    assert d.month == expected.figures and d.month.sessions_held == 1
