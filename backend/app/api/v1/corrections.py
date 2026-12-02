from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.v1.dto.dto_correction import (
    CorrectionCreateRequest,
    CorrectionDecisionRequest,
    CorrectionResponse,
    PendingCountResponse,
)
from app.api.v1.dto.dto_deletion import ReasonRequest
from app.api.v1.security import require_roles
from app.bll.bll_correction import ALL_READERS, DECIDERS, REQUESTERS, BllCorrection
from app.entities.ent_user import EntActor

# Les demandes de correction (US-021). Chaque route déclare ses rôles ; la BLL
# vérifie de nouveau et limite le formateur à ses modules et ses sessions.
router = APIRouter(tags=["corrections"])


def get_bll_correction() -> BllCorrection:
    return BllCorrection()


@router.get("/correction-requests/pending-count", response_model=PendingCountResponse)
def pending_count(
    actor: EntActor = Depends(require_roles(*DECIDERS)),
    bll: BllCorrection = Depends(get_bll_correction),
):
    return PendingCountResponse(pending=bll.pending_count(actor))


@router.get("/correction-requests", response_model=list[CorrectionResponse])
def all_corrections(
    status: str | None = None,
    actor: EntActor = Depends(require_roles(*ALL_READERS)),
    bll: BllCorrection = Depends(get_bll_correction),
):
    return [CorrectionResponse.from_entity(r) for r in bll.all(actor, status)]


@router.post("/correction-requests/{request_id}/decision", response_model=CorrectionResponse)
def decide_correction(
    request_id: UUID,
    body: CorrectionDecisionRequest,
    actor: EntActor = Depends(require_roles(*DECIDERS)),
    bll: BllCorrection = Depends(get_bll_correction),
):
    return CorrectionResponse.from_entity(bll.decide(actor, request_id, body.status, body.reason, body.note))


@router.post("/correction-requests/{request_id}/delete-and-validate", response_model=CorrectionResponse)
def delete_and_validate(
    request_id: UUID,
    body: ReasonRequest,
    actor: EntActor = Depends(require_roles(*DECIDERS)),
    bll: BllCorrection = Depends(get_bll_correction),
):
    return CorrectionResponse.from_entity(bll.delete_and_validate(actor, request_id, body.reason, body.note))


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
