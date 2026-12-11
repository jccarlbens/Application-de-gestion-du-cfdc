from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.v1.dto.dto_schedule_block import (
    BlocksResultResponse,
    ConflictResponse,
    ScheduleBlockAddRequest,
    ScheduleBlockResponse,
    ScheduleBlockUpdateRequest,
    TrainerScheduleBlockResponse,
)
from app.api.v1.security import require_roles
from app.bll.bll_schedule_block import (
    ARRANGERS,
    READERS,
    BllScheduleBlock,
    BlocksResult,
)
from app.entities.ent_user import EntActor, Role

# Les horaires des sessions (US-016, US-035). Les chevauchements reviennent en
# avertissements, avec les horaires enregistrés.
router = APIRouter(tags=["schedule-blocks"])
ARRANGE = require_roles(*ARRANGERS)


def get_bll_schedule_block() -> BllScheduleBlock:
    return BllScheduleBlock()


def _result(result: BlocksResult) -> BlocksResultResponse:
    return BlocksResultResponse(
        blocks=[ScheduleBlockResponse.from_entity(s) for s in result.blocks],
        warnings=[ConflictResponse.from_entity(c) for c in result.warnings],
    )


@router.get("/training-sessions/{session_id}/schedule-blocks", response_model=list[ScheduleBlockResponse])
def list_blocks(session_id: UUID, actor: EntActor = Depends(require_roles(*READERS)), bll: BllScheduleBlock = Depends(get_bll_schedule_block)):
    return [ScheduleBlockResponse.from_entity(s) for s in bll.list(actor, session_id)]


@router.post("/training-sessions/{session_id}/schedule-blocks", response_model=BlocksResultResponse, status_code=201)
def add_block(
    session_id: UUID, body: ScheduleBlockAddRequest, actor: EntActor = Depends(ARRANGE),
    bll: BllScheduleBlock = Depends(get_bll_schedule_block),
):
    return _result(bll.add(actor, session_id, body.day, body.starts_at, body.ends_at, body.module_id))


@router.put("/schedule-blocks/{block_id}", response_model=BlocksResultResponse)
def update_block(
    block_id: UUID, body: ScheduleBlockUpdateRequest, actor: EntActor = Depends(ARRANGE),
    bll: BllScheduleBlock = Depends(get_bll_schedule_block),
):
    return _result(bll.update(actor, block_id, body.day, body.starts_at, body.ends_at, body.module_id))


@router.delete("/schedule-blocks/{block_id}", status_code=204)
def remove_block(block_id: UUID, actor: EntActor = Depends(ARRANGE), bll: BllScheduleBlock = Depends(get_bll_schedule_block)) -> None:
    bll.remove(actor, block_id)


@router.get("/me/schedule-blocks", response_model=list[TrainerScheduleBlockResponse])
def my_blocks(actor: EntActor = Depends(require_roles(Role.TRAINER)), bll: BllScheduleBlock = Depends(get_bll_schedule_block)):
    """Les horaires des 30 prochains jours du formateur connecté (US-017)."""
    return [TrainerScheduleBlockResponse.from_entity(s) for s in bll.my_upcoming(actor)]
