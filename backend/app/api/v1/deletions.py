from uuid import UUID

from fastapi import APIRouter, Depends, Response

from app.api.v1.dto.dto_deletion import DeletedRecordResponse, DeleteRequest, ReasonRequest
from app.api.v1.security import require_roles
from app.bll.bll_deletion import ADMINS, BllDeletion
from app.entities.ent_user import EntActor

# Supprimer une fiche sans l'effacer, la restaurer (US-023) : l'administrateur seul.
router = APIRouter(tags=["deletions"])


def get_bll_deletion() -> BllDeletion:
    return BllDeletion()


@router.get("/deleted-records", response_model=list[DeletedRecordResponse])
def deleted_records(actor: EntActor = Depends(require_roles(*ADMINS)), bll: BllDeletion = Depends(get_bll_deletion)):
    return [DeletedRecordResponse.from_entity(r) for r in bll.deleted(actor)]


@router.post("/deleted-records", status_code=204)
def delete_record(
    body: DeleteRequest, actor: EntActor = Depends(require_roles(*ADMINS)), bll: BllDeletion = Depends(get_bll_deletion)
):
    bll.delete(actor, body.target_type, body.target_id, body.reason)
    return Response(status_code=204)


@router.post("/deleted-records/{target_type}/{target_id}/restore", status_code=204)
def restore_record(
    target_type: str,
    target_id: UUID,
    body: ReasonRequest,
    actor: EntActor = Depends(require_roles(*ADMINS)),
    bll: BllDeletion = Depends(get_bll_deletion),
):
    bll.restore(actor, target_type, target_id, body.reason)
    return Response(status_code=204)
