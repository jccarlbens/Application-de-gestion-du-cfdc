"""La vue d'ensemble sur un vrai PostgreSQL (US-027) : chaque règle de compte.
Les données sont posées en 2031, loin de celles de la base de développement,
et tout est annulé à la fin du test."""

import uuid
from datetime import UTC, date, datetime

import pytest

from app.bll.bll_overview import BllOverview
from app.bll.bll_user import AccountInput, BllUser, audit_actor
from app.dal.dal_audit import acting_as
from app.dal.dal_overview import DalOverview
from app.dal.dal_participant import EnrollmentModel, ParticipantModel
from app.dal.dal_training import TrainingModel
from app.dal.dal_training_request import TrainingRequestModel
from app.dal.dal_training_session import TrainingSessionModel
from app.dal.dal_user import DalUser
from app.entities.ent_user import EntActor, Role
from tests.unit.fakes import FakeEmail

pytestmark = pytest.mark.integration

RAMP = uuid.UUID("0b1e0c3a-0000-4000-8000-000000000012")  # sous-domaine de Sûreté-Sécurité
PROTOCOL = uuid.UUID("0b1e0c3a-0000-4000-8000-000000000021")  # sous-domaine Accueil
TODAY = date(2031, 6, 15)
JUNE = (date(2031, 6, 1), date(2031, 6, 30))
NOW = datetime(2031, 6, 15, 12, tzinfo=UTC)


class World:
    """Pose des fiches directement en base, sous un auteur de journal."""

    def __init__(self, session_factory) -> None:
        self.factory = session_factory
        users = BllUser(dal=DalUser(session_factory), email=FakeEmail(), clock=lambda: NOW)
        self.user = users.create_user(
            None, AccountInput("B81-81", "Prénom", "Nom", f"{uuid.uuid4()}@example.test", None, ["coordinator"])
        )

    def _add(self, model):
        with acting_as(audit_actor(None)), self.factory() as session:
            session.add(model)
            session.commit()
            session.refresh(model)
            return model

    def _update(self, model_type, model_id, **values):
        with acting_as(audit_actor(None)), self.factory() as session:
            model = session.get(model_type, model_id)
            for key, value in values.items():
                setattr(model, key, value)
            session.commit()

    def training(self, subdomain):
        title = f"Formation {uuid.uuid4().hex[:8]}"
        return self._add(TrainingModel(title=title, title_key=title.lower(), subdomain_id=subdomain))

    def session(self, training, starts, ends, status="planned"):
        return self._add(TrainingSessionModel(
            training_id=training.id, starts_on=starts, ends_on=ends, status=status, planned_by=self.user.id,
        ))

    def person(self, external=False):
        nif = str(uuid.uuid4().int)[:10]
        return self._add(ParticipantModel(
            last_name="Nom", first_name="Prénom", search_key="nom prenom", job_title="Agent", organization="AAN",
            is_external=external, nif=nif, created_by=self.user.id,
        ))

    def enroll(self, session, person, withdrawn=False):
        return self._add(EnrollmentModel(
            session_id=session.id, participant_id=person.id, enrolled_by=self.user.id,
            withdrawn_at=NOW if withdrawn else None,
        ))

    def request(self, training, received, external=False, status="pending"):
        return self._add(TrainingRequestModel(
            requesting_service="Service", is_external=external, received_on=received, training_id=training.id,
            expected_participants=5, status=status, recorded_by=self.user.id,
        ))

    def delete(self, model_type, model_id):
        self._update(model_type, model_id, deleted_at=NOW)


def overview(session_factory, period=JUNE):
    bll = BllOverview(DalOverview(session_factory), today=lambda: TODAY)
    return bll.overview(EntActor(user_id=uuid.uuid4(), roles=frozenset({Role.DIRECTION})), *period)


def test_counts_sessions_held_people_and_enrollments(session_factory) -> None:
    world = World(session_factory)
    ramp, welcome = world.training(RAMP), world.training(PROTOCOL)
    ann, bob, eve = world.person(), world.person(), world.person(external=True)

    held = world.session(ramp, date(2031, 6, 2), date(2031, 6, 4))
    other = world.session(welcome, date(2031, 5, 30), date(2031, 6, 1))  # fin le premier jour : compte
    world.enroll(held, ann)
    world.enroll(held, bob)
    world.enroll(held, eve)
    world.enroll(other, ann)  # Ann, deux sessions : une personne, deux inscriptions
    world.enroll(other, bob, withdrawn=True)  # retirée : ne compte pas

    # Ne comptent pas : annulée, pas terminée (fin aujourd'hui), fin hors période.
    cancelled = world.session(ramp, date(2031, 6, 5), date(2031, 6, 6), status="cancelled")
    running = world.session(ramp, date(2031, 6, 10), date(2031, 6, 15))
    may = world.session(ramp, date(2031, 5, 20), date(2031, 5, 31))
    for s in (cancelled, running, may):
        world.enroll(s, world.person())

    figures = overview(session_factory).figures
    assert figures.sessions_held == 2
    assert figures.people_trained == 3
    assert (figures.people_trained_internal, figures.people_trained_external) == (2, 1)
    assert figures.enrollments == 4

    by_domain = {d.domain_name: d for d in figures.by_domain}
    assert len(by_domain) == 2
    ramp_domain = by_domain["Sûreté-Sécurité"]
    assert (ramp_domain.sessions_held, ramp_domain.people_trained, ramp_domain.enrollments) == (1, 3, 3)
    welcome_domain = next(d for name, d in by_domain.items() if name != "Sûreté-Sécurité")
    assert (welcome_domain.sessions_held, welcome_domain.people_trained, welcome_domain.enrollments) == (1, 1, 1)


def test_a_session_without_enrollments_still_counts_as_held(session_factory) -> None:
    world = World(session_factory)
    world.session(world.training(RAMP), date(2031, 6, 2), date(2031, 6, 3))
    figures = overview(session_factory).figures
    assert (figures.sessions_held, figures.people_trained, figures.enrollments) == (1, 0, 0)
    assert [(d.sessions_held, d.people_trained) for d in figures.by_domain] == [(1, 0)]


def test_deleted_records_do_not_count(session_factory) -> None:
    world = World(session_factory)
    ramp, gone_training = world.training(RAMP), world.training(RAMP)
    kept = world.session(ramp, date(2031, 6, 2), date(2031, 6, 3))
    gone_session = world.session(ramp, date(2031, 6, 2), date(2031, 6, 3))
    orphan = world.session(gone_training, date(2031, 6, 2), date(2031, 6, 3))
    ann, gone_person = world.person(), world.person()
    world.enroll(kept, ann)
    world.enroll(kept, gone_person)
    world.enroll(gone_session, ann)
    world.enroll(orphan, ann)
    gone_request = world.request(ramp, date(2031, 6, 3))
    world.request(gone_training, date(2031, 6, 3))

    world.delete(TrainingSessionModel, gone_session.id)
    world.delete(TrainingModel, gone_training.id)
    world.delete(ParticipantModel, gone_person.id)
    world.delete(TrainingRequestModel, gone_request.id)

    result = overview(session_factory)
    assert (result.figures.sessions_held, result.figures.people_trained, result.figures.enrollments) == (1, 1, 1)
    assert result.figures.requests_received == 0
    mine = {gone_request.id}
    assert not mine & {r.id for r in result.pending_requests}


def test_requests_received_in_the_period_and_pending_today(session_factory) -> None:
    world = World(session_factory)
    ramp = world.training(RAMP)
    world.request(ramp, date(2031, 6, 1), status="approved")
    world.request(ramp, date(2031, 6, 30), external=True)
    world.request(ramp, date(2031, 7, 1))  # hors période, mais en attente
    world.request(ramp, date(2031, 5, 31), status="refused")

    result = overview(session_factory)
    figures = result.figures
    assert (figures.requests_received, figures.requests_received_internal, figures.requests_received_external) == (2, 1, 1)
    # En attente aujourd'hui, quelle que soit la période, les plus anciennes d'abord.
    mine = [r.received_on for r in result.pending_requests if r.training_title == ramp.title]
    assert mine == [date(2031, 6, 30), date(2031, 7, 1)]


def test_upcoming_sessions_running_or_starting_within_30_days(session_factory) -> None:
    world = World(session_factory)
    ramp = world.training(RAMP)
    running = world.session(ramp, date(2031, 6, 10), date(2031, 6, 15))
    last_day = world.session(ramp, date(2031, 7, 15), date(2031, 7, 20))  # commence au 30e jour
    world.session(ramp, date(2031, 7, 16), date(2031, 7, 17))  # au-delà
    world.session(ramp, date(2031, 6, 1), date(2031, 6, 14))  # finie hier
    world.session(ramp, date(2031, 6, 20), date(2031, 6, 21), status="cancelled")
    world.enroll(running, world.person())
    world.enroll(running, world.person())
    world.enroll(running, world.person(), withdrawn=True)

    result = overview(session_factory, (date(2030, 1, 1), date(2030, 1, 31)))
    assert result.upcoming_until == date(2031, 7, 15)
    mine = [(s.id, s.enrolled) for s in result.upcoming_sessions if s.training_title == ramp.title]
    assert mine == [(running.id, 2), (last_day.id, 0)]
