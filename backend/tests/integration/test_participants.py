"""Les participants et leurs inscriptions sur un vrai PostgreSQL (US-018) :
une seule inscription active, numéros uniques, recherche sans accents,
retrait journalisé sous la session, données personnelles au journal."""

import uuid
from datetime import UTC, date, datetime, time

import pytest

from app.bll.bll_history import BllHistory
from app.bll.bll_participant import BllParticipant
from app.bll.bll_session_slot import BllSessionSlot
from app.bll.bll_training import BllTraining
from app.bll.bll_training_request import BllTrainingRequest
from app.bll.bll_training_session import BllTrainingSession
from app.bll.bll_user import AccountInput, BllUser, audit_actor
from app.core.exceptions import DuplicateNameError, InvalidInputError
from app.dal.dal_audit import DalAudit, acting_as
from app.dal.dal_participant import DalParticipant
from app.dal.dal_session_slot import DalSessionSlot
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


def test_list_record_and_correction(session_factory) -> None:
    users = BllUser(dal=DalUser(session_factory), email=FakeEmail(), clock=lambda: datetime(2026, 12, 3, tzinfo=UTC))

    def account(badge, role):
        user = users.create_user(None, AccountInput(badge, "Prénom", badge, f"{uuid.uuid4()}@example.test", None, [role]))
        return EntActor(user_id=user.id, roles=frozenset({Role(role)}))

    admin, direction = account("Q81-81", "it_admin"), account("Q82-82", "direction")
    training = BllTraining(DalTraining(session_factory)).create_training(admin, f"Rampe {uuid.uuid4().hex[:6]}", None, RAMP)
    dal_sessions = DalTrainingSession(session_factory)
    sessions = BllTrainingSession(dal_sessions, DalTraining(session_factory), DalTrainingRequest(session_factory), today=lambda: TODAY)
    old = sessions.plan(admin, training.id, None, None, date(2026, 10, 1), date(2026, 10, 2))
    new = sessions.plan(admin, training.id, None, None, date(2026, 12, 1), date(2026, 12, 8))
    bll = BllParticipant(DalParticipant(session_factory), dal_sessions, today=lambda: TODAY)
    tag = uuid.uuid4().hex[:8]
    nif, other_cin = _digits(), _digits()
    person = {"last_name": f"Zz{tag}", "first_name": "Anne", "job_title": "Agente", "organization": "Sûreté", "nif": nif}
    me = bll.enroll(admin, old.id, participant=person).participant
    bll.enroll(admin, new.id, participant_id=me.id)
    bll.enroll(admin, new.id, participant={**person, "first_name": "Bea", "nif": None, "cin": other_cin})

    # La liste, filtrée par nom, compte les sessions ; un numéro retrouve la personne.
    rows, more = bll.page(direction, f"ZZ{tag.upper()}")
    assert [(r.participant.first_name, r.session_count, r.participant.nif) for r in rows] == [("Anne", 2, None), ("Bea", 1, None)]
    assert not more
    assert [r.participant.id for r in bll.page(direction, nif)[0]] == [me.id]

    record, listed = bll.record(direction, me.id)
    assert record.created_by_name == "Prénom Q81-81 (Q81-81)"
    assert [s.id for s in listed] == [new.id, old.id]

    # Correction : un CIN déjà pris est refusé ; le nouveau nom se cherche ; le journal la garde.
    with pytest.raises(InvalidInputError, match="Ce CIN est déjà celui d'une autre personne"):
        bll.correct(admin, me.id, {**person, "cin": other_cin})
    bll.correct(admin, me.id, {**person, "last_name": f"Yy{tag}", "job_title": "Cheffe d'équipe"})
    assert [r.participant.job_title for r in bll.page(direction, f"yy{tag}")[0]] == ["Cheffe d'équipe"]
    history = BllHistory(DalAudit(session_factory)).history(direction, "participants", str(me.id))
    assert [e.action.value for e in history] == ["create", "update"]
    assert history[1].after["job_title"] == "Cheffe d'équipe" and history[1].after["nif"] == "[masqué]"


def test_my_sessions_for_the_current_trainer_only(session_factory) -> None:
    users = BllUser(dal=DalUser(session_factory), email=FakeEmail(), clock=lambda: datetime(2026, 12, 3, tzinfo=UTC))

    def account(badge, role):
        user = users.create_user(None, AccountInput(badge, "Prénom", badge, f"{uuid.uuid4()}@example.test", None, [role]))
        return user, EntActor(user_id=user.id, roles=frozenset({Role(role)}))

    _, admin = account("Q91-91", "it_admin")
    paul, paul_actor = account("Q92-92", "trainer")
    rose, rose_actor = account("Q93-93", "trainer")
    trainings = BllTraining(DalTraining(session_factory))
    training = trainings.create_training(admin, f"Rampe {uuid.uuid4().hex[:6]}", None, RAMP)
    mine = trainings.add_module(admin, training.id, "Vitesses", None, paul.id)
    hers = trainings.add_module(admin, training.id, "Balisage", None, rose.id)
    dal_sessions, dal_slots = DalTrainingSession(session_factory), DalSessionSlot(session_factory)
    sessions = BllTrainingSession(dal_sessions, DalTraining(session_factory), DalTrainingRequest(session_factory),
                                  today=lambda: TODAY, slots=dal_slots)
    hours = BllSessionSlot(dal_slots, dal_sessions, today=lambda: TODAY)

    def planned(start, end, module, label):
        s = sessions.plan(admin, training.id, None, label, start, end)
        if module is not False:
            hours.add(admin, s.id, start, None, False, time(8), time(12), module.id if module else None)
        return s

    later = planned(date(2027, 2, 1), date(2027, 2, 2), mine, "Février")
    now = planned(date(2026, 12, 1), date(2026, 12, 8), mine, "En cours")
    recent = planned(date(2026, 11, 10), date(2026, 11, 12), mine, "Récente")
    planned(date(2026, 10, 1), date(2026, 10, 2), mine, "Trop ancienne")
    cancelled = planned(date(2026, 12, 20), date(2026, 12, 21), mine, "Annulée")
    sessions.cancel(admin, cancelled.id, "Salle indisponible")
    planned(date(2026, 12, 22), date(2026, 12, 22), hers, "À Rose")
    planned(date(2026, 12, 23), date(2026, 12, 23), None, "Sans module")

    bll = BllParticipant(DalParticipant(session_factory), dal_sessions, today=lambda: TODAY)
    tag = uuid.uuid4().hex[:6]
    a = bll.enroll(admin, now.id, participant={"last_name": f"B{tag}", "first_name": "Anne", "job_title": "A", "organization": "S", "nif": _digits(), "phone": "3700 1234"})
    bll.enroll(admin, now.id, participant={"last_name": f"A{tag}", "first_name": "Marc", "job_title": "A", "organization": "S", "cin": _digits()})
    gone = bll.enroll(admin, now.id, participant={"last_name": f"C{tag}", "first_name": "Lise", "job_title": "A", "organization": "S", "cin": _digits()})
    bll.withdraw(admin, gone.id, "Absente")

    result = bll.my_sessions(paul_actor)
    assert [s.label for s, _, _ in result] == ["En cours", "Février", "Récente"]
    session, slots, names = result[0]
    assert [(x.day, x.module_title) for x in slots] == [(date(2026, 12, 1), "Vitesses")]
    assert [(n.last_name, n.first_name) for n in names] == [(f"A{tag}", "Marc"), (f"B{tag}", "Anne")]
    assert [s.label for s, _, _ in bll.my_sessions(rose_actor)] == ["À Rose"]
    assert a.participant.id  # l'inscription a bien eu lieu
