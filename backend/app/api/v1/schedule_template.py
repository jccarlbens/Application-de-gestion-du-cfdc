from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.v1.dto.dto_schedule_template import TemplateBlockRequest, TemplateBlockResponse
from app.api.v1.security import require_roles
from app.bll.bll_schedule_template import READERS, WRITERS, BllScheduleTemplate
from app.entities.ent_user import EntActor

# L'horaire type d'une formation (US-036), recopié dans chaque nouvelle session.
router = APIRouter(tags=["schedule-template"])
READ = require_roles(*READERS)
WRITE = require_roles(*WRITERS)


def get_bll_schedule_template() -> BllScheduleTemplate:
    return BllScheduleTemplate()


@router.get("/trainings/{training_id}/schedule-template", response_model=list[TemplateBlockResponse])
def list_template(
    training_id: UUID, actor: EntActor = Depends(READ), bll: BllScheduleTemplate = Depends(get_bll_schedule_template),
):
    return [TemplateBlockResponse.from_entity(b) for b in bll.list(actor, training_id)]


@router.post("/trainings/{training_id}/schedule-template", response_model=TemplateBlockResponse, status_code=201)
def add_template_block(
    training_id: UUID, body: TemplateBlockRequest, actor: EntActor = Depends(WRITE),
    bll: BllScheduleTemplate = Depends(get_bll_schedule_template),
):
    return TemplateBlockResponse.from_entity(bll.add(actor, training_id, body.day_number, body.starts_at, body.ends_at, body.module_id))


@router.put("/schedule-template-blocks/{block_id}", response_model=TemplateBlockResponse)
def update_template_block(
    block_id: UUID, body: TemplateBlockRequest, actor: EntActor = Depends(WRITE),
    bll: BllScheduleTemplate = Depends(get_bll_schedule_template),
):
    return TemplateBlockResponse.from_entity(bll.update(actor, block_id, body.day_number, body.starts_at, body.ends_at, body.module_id))


@router.delete("/schedule-template-blocks/{block_id}", status_code=204)
def remove_template_block(
    block_id: UUID, actor: EntActor = Depends(WRITE), bll: BllScheduleTemplate = Depends(get_bll_schedule_template),
) -> None:
    bll.remove(actor, block_id)
