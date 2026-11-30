"""Les règles des créneaux (US-016)."""

import uuid
from datetime import UTC, date, datetime, time

import pytest

from app.bll.bll_session_slot import BllSessionSlot
from app.core.exceptions import ForbiddenError, InvalidInputError
from app.entities.ent_session_slot import EntSessionSlot
from app.entities.ent_training_session import EntTrainingSession, SessionStatus
from app.entities.ent_user import Role
from tests.unit.fakes import actor

TRAINING, OTHER_TRAINING = uuid.uuid4(), uuid.uuid4()
MODULE, FOREIGN_MODULE, TRAINER = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()


def _session(status=SessionStatus.PLANNED, start=date(2026, 12, 1), end=date(2026, 12, 8)) -> EntTrainingSession:
    return EntTrainingSession(uuid.uuid4(), TRAINING, "Rampe", None, None, None, start, end, status, None, "X",
                              datetime(2026, 11, 30, tzinfo=UTC))


class FakeSessions:
    def __init__(self, *sessions) -> None:
        self.rows = {s.id: s for s in sessions}

    def get(self, session_id):
        return self.rows[session_id]


class FakeSlots:
    def __init__(self) -> None:
        self.rows: dict[uuid.UUID, EntSessionSlot] = {}
        self.conflict_calls: list = []
        self.next_conflicts: list = []
        self.deleted: list = []

    def list(self, session_id):
        return [s for s in self.rows.values() if s.session_id == session_id]

    def get(self, slot_id):
        return self.rows[slot_id]

    def module_trainer(self, module_id):
        return {MODULE: (TRAINING, TRAINER), FOREIGN_MODULE: (OTHER_TRAINING, None)}.get(module_id)

    def add_many(self, session_id, slots, added_by):
        ids = []
        for d, s, e, m in slots:
            slot = EntSessionSlot(uuid.uuid4(), session_id, d, s, e, m, None, None, None)
            self.rows[slot.id] = slot
            ids.append(slot.id)
        return ids

    def update(self, slot_id, day, starts_at, ends_at, module_id):
        old = self.rows[slot_id]
        self.rows[slot_id] = EntSessionSlot(slot_id, old.session_id, day, starts_at, ends_at, module_id, None, None, None)

    def delete(self, slot_id):
        self.deleted.append(slot_id)
        del self.rows[slot_id]

    def trainer_slots(self, trainer_id, first, last):
        self.window = (trainer_id, first, last)
        return []

    def conflicts(self, session_id, trainer_id, day, starts_at, ends_at, exclude):
        self.conflict_calls.append((trainer_id, day, exclude))
        return list(self.next_conflicts)


@pytest.fixture
def world():
    session = _session()
    slots = FakeSlots()
    return BllSessionSlot(slots, FakeSessions(session)), slots, session


def _add(bll, session, who=Role.SERVICE_HEAD, day=date(2026, 12, 2), until=None, weekdays=False, start=time(8), end=time(12), module=MODULE):
    return bll.add(actor(who), session.id, day, until, weekdays, start, end, module)


@pytest.mark.parametrize("role", [Role.COORDINATOR, Role.SERVICE_HEAD, Role.IT_ADMIN])
def test_these_roles_arrange_the_hours(world, role) -> None:
    bll, slots, session = world
    result = _add(bll, session, who=role)
    assert [(s.day, s.starts_at, s.ends_at) for s in result.slots] == [(date(2026, 12, 2), time(8), time(12))]
    assert result.warnings == []
    assert slots.conflict_calls[0][0] == TRAINER  # le formateur actuel du module


@pytest.mark.parametrize("role", [Role.SECRETARY, Role.DIRECTION, Role.TRAINER])
def test_others_do_not(world, role) -> None:
    bll, _, session = world
    with pytest.raises(ForbiddenError):
        _add(bll, session, who=role)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"start": time(8, 10)}, "quart d'heure"),
        ({"start": time(5, 45)}, "entre 6 h et 22 h"),
        ({"end": time(22, 15)}, "entre 6 h et 22 h"),
        ({"start": time(12), "end": time(12)}, "après l'heure de début"),
        ({"day": date(2026, 11, 30)}, "dans les dates de la session"),
        ({"until": date(2026, 12, 9)}, "dans les dates de la session"),
        ({"module": FOREIGN_MODULE}, "module de la formation"),
        ({"module": uuid.uuid4()}, "module de la formation"),
        ({"day": None}, "date du créneau est obligatoire"),
    ],
)
def test_input_is_checked_in_french(world, kwargs, message) -> None:
    bll, _, session = world
    with pytest.raises(InvalidInputError, match=message):
        _add(bll, session, **kwargs)


def test_repeat_each_day_with_or_without_weekends(world) -> None:
    bll, _, session = world
    # Du mardi 1er au mardi 8 décembre 2026 : 8 jours, dont un samedi et un dimanche.
    every = _add(bll, session, day=date(2026, 12, 1), until=date(2026, 12, 8))
    assert len(every.slots) == 8
    working = _add(bll, session, day=date(2026, 12, 1), until=date(2026, 12, 8), weekdays=True)
    assert [s.day.day for s in working.slots] == [1, 2, 3, 4, 7, 8]
    with pytest.raises(InvalidInputError, match="Aucun jour ouvrable"):
        _add(bll, session, day=date(2026, 12, 5), until=date(2026, 12, 6), weekdays=True)


def test_a_slot_without_module_has_no_trainer_to_check(world) -> None:
    bll, slots, session = world
    _add(bll, session, module=None)
    assert slots.conflict_calls[-1][0] is None


def test_overlaps_are_warnings_not_refusals(world) -> None:
    bll, slots, session = world
    slots.next_conflicts = ["conflit"]
    result = _add(bll, session)
    assert len(result.slots) == 1 and result.warnings == ["conflit"]


def test_a_cancelled_session_takes_no_slot_but_a_finished_one_does() -> None:
    cancelled, finished = _session(SessionStatus.CANCELLED), _session(start=date(2026, 3, 2), end=date(2026, 3, 6))
    bll = BllSessionSlot(FakeSlots(), FakeSessions(cancelled, finished))
    with pytest.raises(InvalidInputError, match="annulée"):
        _add(bll, cancelled)
    assert len(_add(bll, finished, day=date(2026, 3, 3)).slots) == 1


def test_only_the_admin_changes_or_removes_a_slot(world) -> None:
    bll, slots, session = world
    slot = _add(bll, session).slots[0]
    for role in [Role.COORDINATOR, Role.SERVICE_HEAD]:
        with pytest.raises(ForbiddenError):
            bll.update(actor(role), slot.id, slot.day, time(9), time(12), MODULE)
        with pytest.raises(ForbiddenError):
            bll.remove(actor(role), slot.id)
    updated = bll.update(actor(Role.IT_ADMIN), slot.id, date(2026, 12, 3), time(9), time(12), MODULE)
    assert (updated.slots[0].day, updated.slots[0].starts_at) == (date(2026, 12, 3), time(9))
    assert slots.conflict_calls[-1][2] == {slot.id}  # le créneau ne se chevauche pas lui-même
    bll.remove(actor(Role.IT_ADMIN), slot.id)
    assert slots.deleted == [slot.id]


def test_trainers_do_not_read_the_hours(world) -> None:
    bll, _, session = world
    with pytest.raises(ForbiddenError):
        bll.list(actor(Role.TRAINER), session.id)


def test_a_trainer_reads_his_next_30_days_and_nobody_else() -> None:
    slots = FakeSlots()
    bll = BllSessionSlot(slots, FakeSessions(), today=lambda: date(2026, 11, 30))
    trainer = actor(Role.TRAINER)
    assert bll.my_upcoming(trainer) == []
    assert slots.window == (trainer.user_id, date(2026, 11, 30), date(2026, 12, 30))
    for role in [Role.SECRETARY, Role.COORDINATOR, Role.IT_ADMIN]:
        with pytest.raises(ForbiddenError, match="formateurs"):
            bll.my_upcoming(actor(role))
