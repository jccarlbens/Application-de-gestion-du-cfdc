"""Des fiches posées directement en base, sous un auteur de journal, pour les
tests de lecture (US-027, US-028). Tout est annulé à la fin du test."""

import uuid
from datetime import UTC, datetime

from app.bll.bll_user import AccountInput, BllUser, audit_actor
from app.dal.dal_audit import acting_as
from app.dal.dal_participant import EnrollmentModel, ParticipantModel
from app.dal.dal_training import TrainingModel
from app.dal.dal_training_request import TrainingRequestModel
from app.dal.dal_training_session import TrainingSessionModel
from app.dal.dal_user import DalUser
from tests.unit.fakes import FakeEmail


def record_request(factory, actor, training_id, starts_on, ends_on, today, service="Service", participants=12):
    """Enregistre une demande avec ses dates, par la BLL : elle crée sa session
    (US-039). Rend la session, telle que la DAL la lit."""
    from app.bll.bll_training_request import BllTrainingRequest
    from app.dal.dal_training import DalTraining
    from app.dal.dal_training_request import DalTrainingRequest
    from app.dal.dal_schedule_block import DalScheduleBlock
    from app.dal.dal_schedule_template import DalScheduleTemplate
    from app.dal.dal_training_session import DalTrainingSession

    requests = BllTrainingRequest(DalTrainingRequest(factory), DalTraining(factory), today=lambda: today,
                                  blocks=DalScheduleBlock(factory), template=DalScheduleTemplate(factory))
    request = requests.create(actor, {
        "requesting_service": service, "is_external": False, "received_on": today, "training_id": training_id,
        "expected_participants": participants, "comment": None, "starts_on": starts_on, "ends_on": ends_on,
    })
    return DalTrainingSession(factory).get(request.session_id)


def move_request(factory, actor, request_id, starts_on, ends_on, today):
    """Change les dates d'une demande, ses autres champs inchangés : sa
    session et ses horaires suivent (US-039, décision 2)."""
    from app.bll.bll_training_request import BllTrainingRequest
    from app.dal.dal_schedule_block import DalScheduleBlock
    from app.dal.dal_training import DalTraining
    from app.dal.dal_training_request import DalTrainingRequest

    requests = BllTrainingRequest(DalTrainingRequest(factory), DalTraining(factory), today=lambda: today,
                                  blocks=DalScheduleBlock(factory))
    r = requests.get(actor, request_id)
    return requests.adjust(actor, request_id, {
        "requesting_service": r.requesting_service, "is_external": r.is_external, "received_on": r.received_on,
        "training_id": r.training_id, "expected_participants": r.expected_participants, "comment": r.comment,
        "starts_on": starts_on, "ends_on": ends_on,
    })

NOW = datetime(2031, 6, 15, 12, tzinfo=UTC)


class World:
    """Pose des fiches directement en base, sous un auteur de journal."""

    def __init__(self, session_factory, badge: str = "B81-81") -> None:
        self.factory = session_factory
        users = BllUser(dal=DalUser(session_factory), email=FakeEmail(), clock=lambda: NOW)
        self.user = users.create_user(
            None, AccountInput(badge, "Prénom", "Nom", f"{uuid.uuid4()}@example.test", None, ["coordinator"])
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

    def session(self, training, starts, ends, status="planned", request=None):
        return self._add(TrainingSessionModel(
            training_id=training.id, starts_on=starts, ends_on=ends, status=status, planned_by=self.user.id,
            request_id=request.id if request is not None else None,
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

    def request(self, training, received, external=False):
        """Une demande seule, posée en base (sa session se pose à part)."""
        return self._add(TrainingRequestModel(
            requesting_service="Service", is_external=external, received_on=received, training_id=training.id,
            expected_participants=5, recorded_by=self.user.id,
        ))

    def delete(self, model_type, model_id):
        self._update(model_type, model_id, deleted_at=NOW)
