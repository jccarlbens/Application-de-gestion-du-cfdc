"""Les règles des participants et de leurs inscriptions (US-018)."""

import uuid
from dataclasses import replace
from datetime import UTC, date, datetime

import pytest

from app.bll.bll_participant import BllParticipant, number_digits, phone_number, search_key
from app.core.exceptions import ForbiddenError, InvalidInputError
from app.entities.ent_participant import EntEnrollment, EntParticipant, EntParticipantRecord, EntParticipantRow
from app.entities.ent_training_session import EntTrainingSession, SessionStatus
from app.entities.ent_user import Role
from tests.unit.fakes import actor

TODAY = date(2026, 12, 3)
NOW = datetime(2026, 12, 3, 15, tzinfo=UTC)


def _session(status=SessionStatus.PLANNED, start=date(2026, 12, 1), end=date(2026, 12, 8)) -> EntTrainingSession:
    return EntTrainingSession(uuid.uuid4(), uuid.uuid4(), "Rampe", None, None, None, start, end, status, None, "X", NOW)


class FakeSessions:
    def __init__(self, *sessions) -> None:
        self.rows = {s.id: s for s in sessions}

    def get(self, session_id):
        return self.rows[session_id]

    def list_by_ids(self, ids):
        return sorted((self.rows[i] for i in ids), key=lambda s: s.starts_on, reverse=True)


class FakeParticipants:
    def __init__(self) -> None:
        self.people: dict[uuid.UUID, EntParticipant] = {}
        self.rows: dict[uuid.UUID, EntEnrollment] = {}
        self.keys: dict[uuid.UUID, str] = {}

    def get(self, participant_id):
        return self.people[participant_id]

    def find_by_number(self, nif=None, cin=None):
        return next((p for p in self.people.values() if (nif and p.nif == nif) or (cin and p.cin == cin)), None)

    def search(self, key, limit):
        return [p for pid, p in self.people.items() if key in self.keys[pid]][:limit]

    def enrollments(self, session_id):
        return [e for e in self.rows.values() if e.session_id == session_id]

    def get_enrollment(self, enrollment_id):
        return self.rows[enrollment_id]

    def enroll(self, session_id, enrolled_by, participant_id=None, new_participant=None, search_key=None):
        if new_participant is not None:
            person = EntParticipant(uuid.uuid4(), **new_participant.__dict__, created_at=NOW)
            self.people[person.id] = person
            self.keys[person.id] = search_key
            participant_id = person.id
        row = EntEnrollment(uuid.uuid4(), session_id, self.people[participant_id], "Rose Pierre (E05-55)", NOW)
        self.rows[row.id] = row
        return row

    def page(self, key, number, offset, limit):
        people = sorted(self.people.values(), key=lambda p: (p.last_name, p.first_name))
        if number:
            people = [p for p in people if number in (p.nif, p.cin)]
        elif key:
            people = [p for p in people if key in self.keys[p.id]]
        count = lambda p: sum(1 for e in self.rows.values() if e.participant.id == p.id and not e.is_withdrawn)  # noqa: E731
        return [EntParticipantRow(p, count(p)) for p in people[offset:offset + limit]]

    def record(self, participant_id):
        return EntParticipantRecord(self.people[participant_id], "Lucie Paul (S01-01)")

    def active_session_ids(self, participant_id):
        return [e.session_id for e in self.rows.values() if e.participant.id == participant_id and not e.is_withdrawn]

    def update(self, participant_id, data, search_key):
        self.people[participant_id] = EntParticipant(participant_id, **data.__dict__, created_at=NOW)
        self.keys[participant_id] = search_key
        return self.people[participant_id]

    def withdraw(self, enrollment_id, withdrawn_by, reason, now):
        row = replace(self.rows[enrollment_id], withdrawn_at=now, withdrawn_by_name="X", withdrawal_reason=reason)
        self.rows[enrollment_id] = row
        return row


PERSON = {
    "last_name": "Joseph", "first_name": "Marie", "job_title": "Agente de sûreté", "organization": "Sûreté",
    "is_external": False, "nif": "001-234-567-8", "cin": None, "phone": "3700 1234", "phone_country": "HT",
}


@pytest.fixture
def world():
    planned, finished, cancelled = _session(), _session(end=date(2026, 12, 2)), _session(SessionStatus.CANCELLED)
    dal = FakeParticipants()
    bll = BllParticipant(dal, FakeSessions(planned, finished, cancelled), today=lambda: TODAY, clock=lambda: NOW)
    return bll, dal, planned, finished, cancelled


def test_numbers_and_phones_are_cleaned_and_checked() -> None:
    assert number_digits("001-234-567-8", "NIF") == "0012345678"
    assert number_digits(" 12 3456 7890 ", "CIN") == "1234567890"
    assert number_digits("", "CIN") is None
    with pytest.raises(InvalidInputError, match=r"Le NIF doit compter 10 chiffres \(000-000-000-0\)"):
        number_digits("001-234-567", "NIF")
    with pytest.raises(InvalidInputError, match="Le CIN doit compter 10 chiffres"):
        number_digits("12345678AB", "CIN")
    assert phone_number("3700-1234", None) == "+50937001234"
    assert phone_number("(212) 555-0123", "US") == "+12125550123"
    with pytest.raises(InvalidInputError, match="pas valide pour le pays choisi"):
        phone_number("1234", "HT")
    assert search_key("  Hérold ", "JOSEPH") == "herold joseph"


@pytest.mark.parametrize("role", [Role.SECRETARY, Role.COORDINATOR, Role.SERVICE_HEAD, Role.IT_ADMIN])
def test_these_roles_enroll_a_new_person(world, role) -> None:
    bll, _, planned, _, _ = world
    enrollment = bll.enroll(actor(role), planned.id, participant=PERSON)
    assert enrollment.participant.last_name == "Joseph"


@pytest.mark.parametrize("role", [Role.TRAINER, Role.DIRECTION])
def test_others_do_not(world, role) -> None:
    bll, _, planned, _, _ = world
    with pytest.raises(ForbiddenError):
        bll.enroll(actor(role), planned.id, participant=PERSON)


def test_personal_data_leave_the_server_only_for_the_coordinator_and_the_admin(world) -> None:
    bll, _, planned, _, _ = world
    shown = bll.enroll(actor(Role.SECRETARY), planned.id, participant=PERSON).participant
    assert (shown.nif, shown.cin, shown.phone) == (None, None, None)
    [seen] = bll.enrollments(actor(Role.COORDINATOR), planned.id)
    assert (seen.participant.nif, seen.participant.phone) == ("0012345678", "+50937001234")
    [hidden] = bll.enrollments(actor(Role.DIRECTION), planned.id)
    assert hidden.participant.nif is None
    with pytest.raises(ForbiddenError):
        bll.enrollments(actor(Role.TRAINER), planned.id)


def test_a_known_person_is_found_by_number_without_the_number(world) -> None:
    bll, _, planned, _, _ = world
    bll.enroll(actor(Role.SECRETARY), planned.id, participant=PERSON)
    found = bll.lookup(actor(Role.SECRETARY), "0012345678", None)
    assert found.first_name == "Marie" and found.nif is None
    assert bll.lookup(actor(Role.SECRETARY), None, "1234567890") is None
    with pytest.raises(InvalidInputError, match="Tapez le NIF ou le CIN"):
        bll.lookup(actor(Role.SECRETARY), None, None)
    assert [p.first_name for p in bll.search(actor(Role.SECRETARY), "JOSÉ")] == ["Marie"]
    assert bll.search(actor(Role.SECRETARY), "j") == []


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"last_name": " "}, "Le nom est obligatoire"),
        ({"job_title": "x" * 151}, "La fonction ne doit pas dépasser 150"),
        ({"organization": "", "is_external": True}, "L'entreprise est obligatoire"),
        ({"nif": None, "cin": None}, "au moins l'un des deux"),
        ({"phone": "12"}, "pas valide pour le pays choisi"),
    ],
)
def test_the_form_is_checked_in_french(world, changes, message) -> None:
    bll, _, planned, _, _ = world
    with pytest.raises(InvalidInputError, match=message):
        bll.enroll(actor(Role.SECRETARY), planned.id, participant={**PERSON, **changes})


def test_a_number_already_taken_or_a_double_enrollment_is_refused(world) -> None:
    bll, dal, planned, _, _ = world
    first = bll.enroll(actor(Role.SECRETARY), planned.id, participant=PERSON)
    with pytest.raises(InvalidInputError, match="Ce NIF est déjà celui d'une personne enregistrée"):
        bll.enroll(actor(Role.SECRETARY), planned.id, participant={**PERSON, "first_name": "Autre"})
    with pytest.raises(InvalidInputError, match="déjà inscrite"):
        bll.enroll(actor(Role.SECRETARY), planned.id, participant_id=first.participant.id)
    with pytest.raises(InvalidInputError, match="Choisissez une personne"):
        bll.enroll(actor(Role.SECRETARY), planned.id)


def test_finished_and_cancelled_sessions(world) -> None:
    bll, _, _, finished, cancelled = world
    with pytest.raises(ForbiddenError, match="seul l'administrateur informatique peut encore y inscrire"):
        bll.enroll(actor(Role.COORDINATOR), finished.id, participant=PERSON)
    assert bll.enroll(actor(Role.IT_ADMIN), finished.id, participant=PERSON)
    with pytest.raises(InvalidInputError, match="annulée"):
        bll.enroll(actor(Role.IT_ADMIN), cancelled.id, participant={**PERSON, "nif": "111-111-111-1"})


def test_an_absent_is_withdrawn_with_a_reason_and_only_the_admin_reenrolls(world) -> None:
    bll, _, planned, finished, _ = world
    enrollment = bll.enroll(actor(Role.SECRETARY), planned.id, participant=PERSON)
    with pytest.raises(InvalidInputError, match="motif"):
        bll.withdraw(actor(Role.SECRETARY), enrollment.id, "  ")
    withdrawn = bll.withdraw(actor(Role.SECRETARY), enrollment.id, "Absent")
    assert withdrawn.is_withdrawn and withdrawn.withdrawal_reason == "Absent"
    with pytest.raises(InvalidInputError, match="déjà été retirée"):
        bll.withdraw(actor(Role.SECRETARY), enrollment.id, "Absent")
    person = enrollment.participant.id
    with pytest.raises(ForbiddenError, match="seul l'administrateur informatique peut la réinscrire"):
        bll.enroll(actor(Role.COORDINATOR), planned.id, participant_id=person)
    assert bll.enroll(actor(Role.IT_ADMIN), planned.id, participant_id=person)
    # Sur une session terminée, retirer revient à l'administrateur.
    late = bll.enroll(actor(Role.IT_ADMIN), finished.id, participant_id=person)
    with pytest.raises(ForbiddenError, match="retirer"):
        bll.withdraw(actor(Role.SECRETARY), late.id, "Absent")


# --- L'écran « Participants » (US-019) ---------------------------------------


def _people(bll, session, n):
    for i in range(n):
        bll.enroll(actor(Role.IT_ADMIN), session.id, participant={**PERSON, "last_name": f"Nom{i:03d}", "nif": f"{i:010d}"})


def test_the_list_comes_50_at_a_time_by_name_for_every_reader_but_the_trainer(world) -> None:
    bll, _, planned, _, _ = world
    _people(bll, planned, 51)
    rows, more = bll.page(actor(Role.DIRECTION), None)
    assert len(rows) == 50 and more and rows[0].participant.last_name == "Nom000"
    assert rows[0].session_count == 1 and rows[0].participant.nif is None
    rest, more = bll.page(actor(Role.DIRECTION), None, offset=50)
    assert [r.participant.last_name for r in rest] == ["Nom050"] and not more
    with pytest.raises(ForbiddenError):
        bll.page(actor(Role.TRAINER), None)


def test_the_list_searches_a_name_or_a_number(world) -> None:
    bll, _, planned, _, _ = world
    _people(bll, planned, 3)
    rows, _ = bll.page(actor(Role.SECRETARY), "nom001")
    assert [r.participant.last_name for r in rows] == ["Nom001"]
    rows, _ = bll.page(actor(Role.SECRETARY), "000-000-000-2")
    assert [r.participant.last_name for r in rows] == ["Nom002"] and rows[0].participant.nif is None
    rows, _ = bll.page(actor(Role.COORDINATOR), "0000000002")
    assert rows[0].participant.nif == "0000000002"
    assert len(bll.page(actor(Role.SECRETARY), "n")[0]) == 3  # une seule lettre : pas de filtre


def test_the_record_lists_active_sessions_recent_first(world) -> None:
    bll, _, planned, finished, _ = world
    first = bll.enroll(actor(Role.IT_ADMIN), finished.id, participant=PERSON)
    person = first.participant.id
    bll.enroll(actor(Role.IT_ADMIN), planned.id, participant_id=person)
    record, sessions = bll.record(actor(Role.SECRETARY), person)
    assert record.created_by_name == "Lucie Paul (S01-01)" and record.participant.nif is None
    assert {s.id for s in sessions} == {planned.id, finished.id}
    bll.withdraw(actor(Role.IT_ADMIN), first.id, "Absent")
    _, sessions = bll.record(actor(Role.COORDINATOR), person)
    assert [s.id for s in sessions] == [planned.id]


def test_only_the_admin_corrects_a_record_with_the_enrollment_rules(world) -> None:
    bll, dal, planned, _, _ = world
    me = bll.enroll(actor(Role.SECRETARY), planned.id, participant=PERSON).participant.id
    other = bll.enroll(actor(Role.SECRETARY), planned.id, participant={**PERSON, "nif": None, "cin": "1234567890"}).participant.id
    with pytest.raises(ForbiddenError):
        bll.correct(actor(Role.COORDINATOR), me, PERSON)
    with pytest.raises(InvalidInputError, match="Ce CIN est déjà celui d'une autre personne"):
        bll.correct(actor(Role.IT_ADMIN), me, {**PERSON, "cin": "1234567890"})
    with pytest.raises(InvalidInputError, match="au moins l'un des deux"):
        bll.correct(actor(Role.IT_ADMIN), me, {**PERSON, "nif": ""})
    # Garder son propre numéro n'est pas un doublon ; le nouveau nom se cherche.
    fixed = bll.correct(actor(Role.IT_ADMIN), me, {**PERSON, "last_name": "Josèph-Pierre", "job_title": "Cheffe"})
    assert fixed.job_title == "Cheffe" and dal.keys[me] == "joseph-pierre marie"
    assert other != me
