from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.v1.dto.dto_correction import CorrectionCreateRequest, CorrectionResponse
from app.api.v1.security import require_roles
from app.bll.bll_correction import REQUESTERS, BllCorrection
from app.entities.ent_user import EntActor

# Les demandes de correction (US-021). Chaque route déclare ses rôles ; la BLL
# vérifie de nouveau et limite le formateur à ses modules et ses sessions.
router = APIRouter(tags=["corrections"])


def get_bll_correction() -> BllCorrection:
    return BllCorrection()


@router.post("/correction-requests", response_model=CorrectionResponse, status_code=201)
def create_correction(
    body: CorrectionCreateRequest,
    actor: EntActor = Depends(require_roles(*REQUESTERS)),
    bll: BllCorrection = Depends(get_bll_correction),
):
    return CorrectionResponse.from_entity(bll.create(actor, body.target_type, body.target_id, body.kind, body.text))


@router.get("/me/correction-requests", response_model=list[CorrectionResponse])
def my_corrections(
    actor: EntActor = Depends(require_roles(*REQUESTERS)),
    bll: BllCorrection = Depends(get_bll_correction),
):
    return [CorrectionResponse.from_entity(r) for r in bll.mine(actor)]


@router.post("/correction-requests/{request_id}/cancel", response_model=CorrectionResponse)
def cancel_correction(
    request_id: UUID,
    actor: EntActor = Depends(require_roles(*REQUESTERS)),
    bll: BllCorrection = Depends(get_bll_correction),
):
    return CorrectionResponse.from_entity(bll.cancel(actor, request_id))
