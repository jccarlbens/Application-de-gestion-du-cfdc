"""Les règles des horaires (US-016, revues par US-035)."""

import dataclasses
import uuid
from datetime import UTC, date, datetime, time

import pytest

from app.bll.bll_schedule_block import BllScheduleBlock
from app.core.exceptions import ForbiddenError, InvalidInputError
from app.entities.ent_schedule_block import EntScheduleBlock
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


class FakeBlocks:
    def __init__(self) -> None:
        self.rows: dict[uuid.UUID, EntScheduleBlock] = {}
        self.conflict_calls: list = []
        self.next_conflicts: list = []
        self.deleted: list = []

    def list(self, session_id):
        return [s for s in self.rows.values() if s.session_id == session_id]

    def get(self, block_id):
        return self.rows[block_id]

    def module_trainer(self, module_id):
        return {MODULE: (TRAINING, TRAINER), FOREIGN_MODULE: (OTHER_TRAINING, None)}.get(module_id)

    def add(self, session_id, day, starts_at, ends_at, module_id, added_by):
        block = EntScheduleBlock(uuid.uuid4(), session_id, day, starts_at, ends_at, module_id, None, None, None)
        self.rows[block.id] = block
        return block.id

    def update(self, block_id, day, starts_at, ends_at, module_id):
        old = self.rows[block_id]
        self.rows[block_id] = EntScheduleBlock(block_id, old.session_id, day, starts_at, ends_at, module_id, None, None, None)

    def delete(self, block_id):
        self.deleted.append(block_id)
        del self.rows[block_id]

    def trainer_blocks(self, trainer_id, first, last):
        self.window = (trainer_id, first, last)
        return []

    def conflicts(self, session_id, trainer_id, day, starts_at, ends_at, exclude):
        self.conflict_calls.append((trainer_id, day, exclude))
        return list(self.next_conflicts)


@pytest.fixture
def world():
    session = _session()
    blocks = FakeBlocks()
    return BllScheduleBlock(blocks, FakeSessions(session)), blocks, session


def _add(bll, session, who=Role.SERVICE_HEAD, day=date(2026, 12, 2), start=time(8), end=time(12), module=MODULE):
    return bll.add(actor(who), session.id, day, start, end, module)


@pytest.mark.parametrize("role", [Role.COORDINATOR, Role.SERVICE_HEAD, Role.IT_ADMIN])
def test_these_roles_arrange_the_hours(world, role) -> None:
    bll, blocks, session = world
    result = _add(bll, session, who=role)
    assert [(s.day, s.starts_at, s.ends_at) for s in result.blocks] == [(date(2026, 12, 2), time(8), time(12))]
    assert result.warnings == []
    assert blocks.conflict_calls[0][0] == TRAINER  # le formateur actuel du module


@pytest.mark.parametrize("role", [Role.SECRETARY, Role.DIRECTION, Role.TRAINER])
def test_others_do_not(world, role) -> None:
    bll, _, session = world
    with pytest.raises(ForbiddenError):
        _add(bll, session, who=role)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"start": time(8, 15)}, "à l'heure ou à la demi-heure"),
        ({"end": time(11, 45)}, "à l'heure ou à la demi-heure"),
        ({"start": time(6, 30)}, "entre 7 h et 17 h"),
        ({"end": time(17, 30)}, "entre 7 h et 17 h"),
        ({"start": time(12), "end": time(12)}, "après l'heure de début"),
        ({"day": date(2026, 11, 30)}, "dans les dates de la session"),
        ({"day": date(2026, 12, 9)}, "dans les dates de la session"),
        ({"module": FOREIGN_MODULE}, "module de la formation"),
        ({"module": uuid.uuid4()}, "module de la formation"),
        ({"day": None}, "date de l'horaire est obligatoire"),
    ],
)
def test_input_is_checked_in_french(world, kwargs, message) -> None:
    bll, _, session = world
    with pytest.raises(InvalidInputError, match=message):
        _add(bll, session, **kwargs)


def test_the_whole_grid_and_half_hours_are_accepted(world) -> None:
    bll, _, session = world
    result = _add(bll, session, start=time(7), end=time(17))
    assert (result.blocks[0].starts_at, result.blocks[0].ends_at) == (time(7), time(17))
    assert _add(bll, session, start=time(8, 30), end=time(9)).blocks[0].starts_at == time(8, 30)


def test_a_block_without_module_has_no_trainer_to_check(world) -> None:
    bll, blocks, session = world
    _add(bll, session, module=None)
    assert blocks.conflict_calls[-1][0] is None


def test_overlaps_are_warnings_not_refusals(world) -> None:
    bll, blocks, session = world
    blocks.next_conflicts = ["conflit"]
    result = _add(bll, session)
    assert len(result.blocks) == 1 and result.warnings == ["conflit"]


def test_a_failed_or_deleted_session_takes_no_change_but_a_finished_one_does() -> None:
    failed, finished = _session(SessionStatus.FAILED), _session(start=date(2026, 3, 2), end=date(2026, 3, 6))
    deleted = dataclasses.replace(_session(), deleted_at=datetime(2026, 12, 1, tzinfo=UTC))
    blocks = FakeBlocks()
    bll = BllScheduleBlock(blocks, FakeSessions(failed, finished, deleted))
    for session, message in [(failed, "échouée"), (deleted, "supprimée")]:
        with pytest.raises(InvalidInputError, match=message):
            _add(bll, session)
        # Un ancien horaire de cette session ne se déplace ni ne se retire plus.
        old = EntScheduleBlock(uuid.uuid4(), session.id, date(2026, 12, 2), time(8), time(9), None, None, None, None)
        blocks.rows[old.id] = old
        with pytest.raises(InvalidInputError, match=message):
            bll.update(actor(Role.IT_ADMIN), old.id, old.day, time(9), time(10), None)
        with pytest.raises(InvalidInputError, match=message):
            bll.remove(actor(Role.IT_ADMIN), old.id)
    block = _add(bll, finished, day=date(2026, 3, 3)).blocks[0]
    bll.update(actor(Role.COORDINATOR), block.id, date(2026, 3, 4), time(9), time(10), None)
    bll.remove(actor(Role.COORDINATOR), block.id)


@pytest.mark.parametrize("role", [Role.COORDINATOR, Role.SERVICE_HEAD, Role.IT_ADMIN])
def test_the_arrangers_move_stretch_and_remove_a_block(world, role) -> None:
    bll, blocks, session = world
    block = _add(bll, session).blocks[0]
    updated = bll.update(actor(role), block.id, date(2026, 12, 3), time(9), time(12, 30), None)
    assert (updated.blocks[0].day, updated.blocks[0].starts_at, updated.blocks[0].ends_at) == (date(2026, 12, 3), time(9), time(12, 30))
    assert blocks.conflict_calls[-1][2] == {block.id}  # l'horaire ne se chevauche pas lui-même
    with pytest.raises(InvalidInputError, match="demi-heure"):
        bll.update(actor(role), block.id, date(2026, 12, 3), time(9, 15), time(12), None)
    bll.remove(actor(role), block.id)
    assert blocks.deleted == [block.id]


@pytest.mark.parametrize("role", [Role.SECRETARY, Role.DIRECTION, Role.TRAINER])
def test_other_roles_neither_move_nor_remove(world, role) -> None:
    bll, _, session = world
    block = _add(bll, session).blocks[0]
    with pytest.raises(ForbiddenError):
        bll.update(actor(role), block.id, block.day, time(9), time(12), MODULE)
    with pytest.raises(ForbiddenError):
        bll.remove(actor(role), block.id)


def test_trainers_do_not_read_the_hours(world) -> None:
    bll, _, session = world
    with pytest.raises(ForbiddenError):
        bll.list(actor(Role.TRAINER), session.id)


def test_a_trainer_reads_his_next_30_days_and_nobody_else() -> None:
    blocks = FakeBlocks()
    bll = BllScheduleBlock(blocks, FakeSessions(), today=lambda: date(2026, 11, 30))
    trainer = actor(Role.TRAINER)
    assert bll.my_upcoming(trainer) == []
    assert blocks.window == (trainer.user_id, date(2026, 11, 30), date(2026, 12, 30))
    for role in [Role.SECRETARY, Role.COORDINATOR, Role.IT_ADMIN]:
        with pytest.raises(ForbiddenError, match="formateurs"):
            bll.my_upcoming(actor(role))
