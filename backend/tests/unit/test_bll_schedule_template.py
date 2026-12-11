"""Les règles de l'horaire type d'une formation, et sa recopie (US-036)."""

import uuid
from datetime import UTC, date, datetime, time

import pytest

from app.bll.bll_schedule_template import BllScheduleTemplate
from app.bll.bll_training_request import place_template, working_days
from app.core.exceptions import ForbiddenError, InvalidInputError
from app.entities.ent_schedule_template import EntScheduleTemplateBlock
from app.entities.ent_training import EntTraining
from app.entities.ent_user import Role
from tests.unit.fakes import actor

WRITERS = [Role.SECRETARY, Role.COORDINATOR, Role.SERVICE_HEAD, Role.IT_ADMIN]
MODULE, FOREIGN_MODULE = uuid.uuid4(), uuid.uuid4()
NOW = datetime(2026, 12, 1, tzinfo=UTC)


def _training(deleted: bool = False) -> EntTraining:
    return EntTraining(uuid.uuid4(), "Rampe", None, uuid.uuid4(), "S", uuid.uuid4(), "D", NOW,
                       NOW if deleted else None, "doublon" if deleted else None)


class FakeTrainings:
    def __init__(self, *trainings) -> None:
        self.rows = {t.id: t for t in trainings}

    def get_training(self, training_id):
        return self.rows[training_id]


class FakeTemplate:
    def __init__(self, training_id) -> None:
        self.training_id = training_id
        self.rows: dict[uuid.UUID, EntScheduleTemplateBlock] = {}

    def list(self, training_id):
        return sorted((b for b in self.rows.values() if b.training_id == training_id),
                      key=lambda b: (b.day_number, b.starts_at))

    def get(self, block_id):
        return self.rows[block_id]

    def module_training(self, module_id):
        return {MODULE: self.training_id, FOREIGN_MODULE: uuid.uuid4()}.get(module_id)

    def add(self, training_id, day_number, starts_at, ends_at, module_id, added_by):
        block = EntScheduleTemplateBlock(uuid.uuid4(), training_id, day_number, starts_at, ends_at, module_id, None, None)
        self.rows[block.id] = block
        return block.id

    def update(self, block_id, day_number, starts_at, ends_at, module_id):
        old = self.rows[block_id]
        self.rows[block_id] = EntScheduleTemplateBlock(block_id, old.training_id, day_number, starts_at, ends_at, module_id, None, None)

    def delete(self, block_id):
        del self.rows[block_id]


@pytest.fixture
def world():
    training = _training()
    dal = FakeTemplate(training.id)
    return BllScheduleTemplate(dal, FakeTrainings(training)), dal, training


@pytest.mark.parametrize("role", WRITERS)
def test_these_roles_prepare_the_template(world, role) -> None:
    bll, dal, training = world
    block = bll.add(actor(role), training.id, 2, time(8), time(12), MODULE)
    assert (block.day_number, block.starts_at, block.module_id) == (2, time(8), MODULE)
    moved = bll.update(actor(role), block.id, 3, time(13), time(15, 30), None)
    assert (moved.day_number, moved.ends_at, moved.module_id) == (3, time(15, 30), None)
    bll.remove(actor(role), block.id)
    assert dal.rows == {}


@pytest.mark.parametrize("role", [Role.DIRECTION, Role.TRAINER])
def test_direction_and_trainers_do_not_prepare_it(world, role) -> None:
    bll, _, training = world
    with pytest.raises(ForbiddenError):
        bll.add(actor(role), training.id, 1, time(8), time(12), None)


def test_the_direction_reads_it_and_trainers_do_not(world) -> None:
    bll, _, training = world
    bll.add(actor(Role.SECRETARY), training.id, 1, time(8), time(12), None)
    assert len(bll.list(actor(Role.DIRECTION), training.id)) == 1
    with pytest.raises(ForbiddenError):
        bll.list(actor(Role.TRAINER), training.id)


@pytest.mark.parametrize("day", [0, 31, None])
def test_a_day_goes_from_1_to_30(world, day) -> None:
    bll, _, training = world
    with pytest.raises(InvalidInputError, match="de 1 à 30"):
        bll.add(actor(Role.SECRETARY), training.id, day, time(8), time(12), None)


@pytest.mark.parametrize(("start", "end"), [(time(6, 30), time(8)), (time(8, 15), time(9)), (time(16), time(17, 30)), (time(10), time(9))])
def test_the_hours_follow_the_grid(world, start, end) -> None:
    bll, _, training = world
    with pytest.raises(InvalidInputError):
        bll.add(actor(Role.SECRETARY), training.id, 1, start, end, None)


def test_the_module_belongs_to_the_training(world) -> None:
    bll, _, training = world
    with pytest.raises(InvalidInputError, match="module de cette formation"):
        bll.add(actor(Role.SECRETARY), training.id, 1, time(8), time(12), FOREIGN_MODULE)


def test_a_deleted_training_keeps_its_template_as_is() -> None:
    training = _training(deleted=True)
    dal = FakeTemplate(training.id)
    bll = BllScheduleTemplate(dal, FakeTrainings(training))
    with pytest.raises(InvalidInputError, match="supprimée"):
        bll.add(actor(Role.IT_ADMIN), training.id, 1, time(8), time(12), None)


# --- La recopie --------------------------------------------------------------

def _block(day, start=8, end=12):
    return EntScheduleTemplateBlock(uuid.uuid4(), uuid.uuid4(), day, time(start), time(end), None, None, None)


def test_the_working_days_skip_the_weekend() -> None:
    # Du jeudi 3 au mercredi 9 décembre 2026.
    assert working_days(date(2026, 12, 3), date(2026, 12, 9)) == [
        date(2026, 12, 3), date(2026, 12, 4), date(2026, 12, 7), date(2026, 12, 8), date(2026, 12, 9)]


def test_day_n_falls_on_the_nth_working_day_from_a_thursday() -> None:
    placed, skipped = place_template([_block(1), _block(3, 13, 15)], date(2026, 12, 3), date(2026, 12, 9))
    assert [p[0] for p in placed] == [date(2026, 12, 3), date(2026, 12, 7)]
    assert placed[1][1:3] == (time(13), time(15))
    assert skipped == []


def test_a_session_starting_on_a_saturday_starts_on_monday() -> None:
    placed, _ = place_template([_block(1)], date(2026, 12, 5), date(2026, 12, 8))
    assert placed[0][0] == date(2026, 12, 7)


def test_the_days_that_do_not_fit_are_named_once() -> None:
    placed, skipped = place_template([_block(1), _block(3), _block(3, 13, 15), _block(5)], date(2026, 12, 7), date(2026, 12, 8))
    assert len(placed) == 1
    assert skipped == [3, 5]


def test_a_longer_session_keeps_its_extra_days_empty() -> None:
    placed, skipped = place_template([_block(2)], date(2026, 12, 7), date(2026, 12, 18))
    assert [p[0] for p in placed] == [date(2026, 12, 8)]
    assert skipped == []
