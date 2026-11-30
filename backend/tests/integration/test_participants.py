"""Les participants et leurs inscriptions sur un vrai PostgreSQL (US-018) :
une seule inscription active, numéros uniques, recherche sans accents,
retrait journalisé sous la session, données personnelles au journal."""

import uuid
from datetime import UTC, date, datetime

import pytest

from app.bll.bll_history import BllHistory
from app.bll.bll_participant import BllParticipant
from app.bll.bll_training import BllTraining
from app.bll.bll_training_request import BllTrainingRequest
from app.bll.bll_training_session import BllTrainingSession
from app.bll.bll_user import AccountInput, BllUser, audit_actor
from app.core.exceptions import DuplicateNameError, InvalidInputError
from app.dal.dal_audit import DalAudit, acting_as
from app.dal.dal_participant import DalParticipant
from app.dal.dal_training import DalTraining
from app.dal.dal_training_request import DalTrainingRequest
from app.dal.dal_training_session import DalTrainingSession
from app.dal.dal_user import DalUser
from app.entities.ent_participant import EntParticipantInput
from app.entities.ent_user import EntActor, Role
from tests.unit.fakes import FakeEmail

pytestmark = pytest.mark.integration

RAMP = uuid.UUID("0b1e0c3a-0000-4000-8000-000000000012")
TODAY = date(2026, 12, 3)


def _digits() -> str:
    return str(uuid.uuid4().int)[:10]


def test_enroll_find_withdraw_and_reenroll(session_factory) -> None:
    users = BllUser(dal=DalUser(session_factory), email=FakeEmail(), clock=lambda: datetime(2026, 12, 3, tzinfo=UTC))

    def account(badge, role):
        user = users.create_user(None, AccountInput(badge, "Prénom", badge, f"{uuid.uuid4()}@example.test", None, [role]))
        return EntActor(user_id=user.id, roles=frozenset({Role(role)}))

    admin, secretary = account("Q71-71", "it_admin"), account("Q72-72", "secretary")
    coordinator = account("Q73-73", "coordinator")
    training = BllTraining(DalTraining(session_factory)).create_training(admin, f"Rampe {uuid.uuid4().hex[:6]}", None, RAMP)
    requests = BllTrainingRequest(DalTrainingRequest(session_factory), DalTraining(session_factory), today=lambda: TODAY)
    request = requests.create(admin, {"requesting_service": "Sûreté", "training_id": training.id, "expected_participants": 40})
    requests.decide(admin, request.id, "approved", None)
    dal_sessions = DalTrainingSession(session_factory)
    sessions = BllTrainingSession(dal_sessions, DalTraining(session_factory), DalTrainingRequest(session_factory), today=lambda: TODAY)
    session = sessions.plan(admin, None, request.id, None, date(2026, 12, 1), date(2026, 12, 8))
    assert dal_sessions.get(session.id).request_expected_participants == 40

    dal = DalParticipant(session_factory)
    bll = BllParticipant(dal, dal_sessions, today=lambda: TODAY)
    nif, cin = _digits(), _digits()
    tag = uuid.uuid4().hex[:6]
    person = {"last_name": f"Joseph{tag}", "first_name": "Hérold", "job_title": "Agent", "organization": "Sûreté",
              "nif": f"{nif[:3]}-{nif[3:6]}-{nif[6:9]}-{nif[9]}", "phone": "3700 1234"}
    first = bll.enroll(secretary, session.id, participant=person)
    assert first.participant.nif is None and first.enrolled_by_name == "Prénom Q72-72 (Q72-72)"

    # Retrouver par numéro, chercher sans accents ni majuscules.
    assert bll.lookup(secretary, nif, None).id == first.participant.id
    assert [p.id for p in bll.search(secretary, f"JOSEPH{tag.upper()} herold")] == [first.participant.id]
    with pytest.raises(InvalidInputError, match="Ce NIF est déjà celui"):
        bll.enroll(secretary, session.id, participant={**person, "cin": cin})
    # La base refuse elle-même un second NIF identique et une double inscription active.
    with acting_as(audit_actor(admin)), pytest.raises(DuplicateNameError, match="Ce NIF"):
        dal.enroll(session.id, admin.user_id, new_participant=EntParticipantInput("A", "B", "C", "D", False, nif, None, None), search_key="a b")
    with acting_as(audit_actor(admin)), pytest.raises(DuplicateNameError, match="déjà inscrite"):
        dal.enroll(session.id, admin.user_id, participant_id=first.participant.id)

    # Retirer un absent ; le réinscrire revient à l'administrateur.
    bll.withdraw(secretary, first.id, "Absent le premier jour")
    second = bll.enroll(admin, session.id, participant_id=first.participant.id)
    rows = bll.enrollments(coordinator, session.id)
    assert [(r.id, r.is_withdrawn) for r in rows] == [(first.id, True), (second.id, False)]
    assert rows[0].withdrawal_reason == "Absent le premier jour" and rows[1].participant.nif == nif
    assert rows[1].participant.phone == "+50937001234"

    # L'historique de la session raconte l'inscription, le retrait et la réinscription.
    history = BllHistory(DalAudit(session_factory)).history(secretary, "training_sessions", str(session.id))
    steps = [(e.action.value, (e.after or {}).get("withdrawal_reason")) for e in history if e.table_name == "enrollments"]
    assert steps == [("create", None), ("update", "Absent le premier jour"), ("create", None)]
    # La fiche du participant a son entrée au journal, avec ses numéros en entier.
    [created] = DalAudit(session_factory).history("participants", str(first.participant.id))
    assert created.after["nif"] == nif and created.after["search_key"] == f"joseph{tag} herold"
