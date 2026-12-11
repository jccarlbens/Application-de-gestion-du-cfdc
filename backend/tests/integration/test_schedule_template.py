"""L'horaire type sur un vrai PostgreSQL (US-036) : sa recopie dans la session
d'une nouvelle demande, dans la même transaction, les chevauchements
découverts, le journal sous la formation, et le module qui ne se supprime plus."""

import uuid
from datetime import UTC, date, datetime, time

import pytest

from app.bll.bll_deletion import BllDeletion
from app.bll.bll_history import BllHistory
from app.bll.bll_schedule_block import BllScheduleBlock
from app.bll.bll_schedule_template import BllScheduleTemplate
from app.bll.bll_training import BllTraining
from app.bll.bll_training_request import BllTrainingRequest
from app.bll.bll_user import AccountInput, BllUser
from app.core.exceptions import InvalidInputError
from app.dal.dal_audit import DalAudit
from app.dal.dal_deletion import DalDeletion
from app.dal.dal_schedule_block import DalScheduleBlock
from app.dal.dal_schedule_template import DalScheduleTemplate
from app.dal.dal_training import DalTraining
from app.dal.dal_training_request import DalTrainingRequest
from app.dal.dal_training_session import DalTrainingSession
from app.dal.dal_user import DalUser
from app.entities.ent_user import EntActor, Role
from tests.integration.world import record_request
from tests.unit.fakes import FakeEmail

pytestmark = pytest.mark.integration

RAMP = uuid.UUID("0b1e0c3a-0000-4000-8000-000000000012")
TODAY = date(2026, 11, 30)


def test_template_copy_warnings_history_and_deletion(session_factory) -> None:
    users = BllUser(dal=DalUser(session_factory), email=FakeEmail(), clock=lambda: datetime(2026, 11, 30, tzinfo=UTC))

    def account(badge, role):
        user = users.create_user(None, AccountInput(badge, "Prénom", badge, f"{uuid.uuid4()}@example.test", None, [role]))
        return user, EntActor(user_id=user.id, roles=frozenset({Role(role)}))

    _, admin = account("B63-63", "it_admin")
    _, secretary = account("B64-64", "secretary")
    paul, _ = account("B65-65", "trainer")
    trainings = BllTraining(DalTraining(session_factory))
    t1 = trainings.create_training(admin, f"Rampe A {uuid.uuid4().hex[:6]}", None, RAMP)
    t2 = trainings.create_training(admin, f"Rampe B {uuid.uuid4().hex[:6]}", None, RAMP)
    m1 = trainings.add_module(admin, t1.id, "Vitesses", None, paul.id)
    m2 = trainings.add_module(admin, t2.id, "Balisage", None, paul.id)

    # Paul est déjà pris le lundi 7 décembre, de 10 h à 11 h, dans une autre session.
    dal_sessions, dal_blocks = DalTrainingSession(session_factory), DalScheduleBlock(session_factory)
    other = record_request(session_factory, admin, t2.id, date(2026, 12, 7), date(2026, 12, 7), TODAY)
    BllScheduleBlock(dal_blocks, dal_sessions).add(admin, other.id, date(2026, 12, 7), time(10), time(11), m2.id)

    # La secrétaire prépare l'horaire type : jour 1 avec Paul, jour 4 sans module.
    dal_template = DalScheduleTemplate(session_factory)
    template = BllScheduleTemplate(dal_template, DalTraining(session_factory))
    day1 = template.add(secretary, t1.id, 1, time(8), time(12), m1.id)
    template.add(secretary, t1.id, 4, time(13), time(15), None)
    assert day1.trainer_name == "Prénom B65-65 (B65-65)"
    assert [b.day_number for b in template.list(admin, t1.id)] == [1, 4]

    # Une demande du vendredi 4 au mardi 8 : trois jours ouvrables (4, 7, 8).
    requests = BllTrainingRequest(DalTrainingRequest(session_factory), DalTraining(session_factory), today=lambda: TODAY,
                                  blocks=dal_blocks, template=dal_template)
    request, copy = requests.create_with_copy(secretary, {
        "requesting_service": "Service", "is_external": False, "received_on": TODAY, "training_id": t1.id,
        "expected_participants": 12, "comment": None, "starts_on": date(2026, 12, 4), "ends_on": date(2026, 12, 8),
    })
    assert (copy.copied, copy.skipped_days) == (1, [4])
    blocks = dal_blocks.list(request.session_id)
    assert [(b.day, b.starts_at, b.module_id) for b in blocks] == [(date(2026, 12, 4), time(8), m1.id)]
    assert copy.warnings == []

    # Le même jour 1 sur une session qui commence le lundi 7 : le chevauchement se voit.
    _, clash = requests.create_with_copy(secretary, {
        "requesting_service": "Service", "is_external": False, "received_on": TODAY, "training_id": t1.id,
        "expected_participants": 12, "comment": None, "starts_on": date(2026, 12, 7), "ends_on": date(2026, 12, 7),
    })
    assert [(w.session_id, w.day, w.same_session) for w in clash.warnings] == [(other.id, date(2026, 12, 7), False)]

    # L'horaire type se modifie après coup, sans toucher les sessions déjà créées.
    template.update(secretary, day1.id, 2, time(8), time(10), m1.id)
    assert [(b.day, b.ends_at) for b in dal_blocks.list(request.session_id)] == [(date(2026, 12, 4), time(12))]

    # Le journal le garde sous la formation.
    entries = BllHistory(DalAudit(session_factory)).history(admin, "trainings", str(t1.id))
    actions = [e.action.value for e in entries if e.table_name == "schedule_template_blocks"]
    assert sorted(actions) == ["create", "create", "update"]

    # Le module de l'horaire type ne se supprime plus.
    with pytest.raises(InvalidInputError, match="horaire type de sa formation"):
        BllDeletion(DalDeletion(session_factory)).check_deletable("module", m1.id)
