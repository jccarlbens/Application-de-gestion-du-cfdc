from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.v1.dto.dto_session_slot import (
    ConflictResponse,
    SlotAddRequest,
    SlotResponse,
    SlotsResultResponse,
    SlotUpdateRequest,
    TrainerSlotResponse,
)
from app.api.v1.security import require_roles
from app.bll.bll_session_slot import ARRANGERS, READERS, BllSessionSlot, SlotsResult
from app.entities.ent_user import EntActor, Role

# Les créneaux des sessions (US-016). Les chevauchements reviennent en
# avertissements, avec les créneaux enregistrés.
router = APIRouter(tags=["session-slots"])
ADMIN_ONLY = require_roles(Role.IT_ADMIN)


def get_bll_session_slot() -> BllSessionSlot:
    return BllSessionSlot()


def _result(result: SlotsResult) -> SlotsResultResponse:
    return SlotsResultResponse(
        slots=[SlotResponse.from_entity(s) for s in result.slots],
        warnings=[ConflictResponse.from_entity(c) for c in result.warnings],
    )


@router.get("/training-sessions/{session_id}/slots", response_model=list[SlotResponse])
def list_slots(session_id: UUID, actor: EntActor = Depends(require_roles(*READERS)), bll: BllSessionSlot = Depends(get_bll_session_slot)):
    return [SlotResponse.from_entity(s) for s in bll.list(actor, session_id)]


@router.post("/training-sessions/{session_id}/slots", response_model=SlotsResultResponse, status_code=201)
def add_slots(
    session_id: UUID, body: SlotAddRequest, actor: EntActor = Depends(require_roles(*ARRANGERS)),
    bll: BllSessionSlot = Depends(get_bll_session_slot),
):
    return _result(bll.add(actor, session_id, body.day, body.until, body.weekdays_only, body.starts_at, body.ends_at, body.module_id))


@router.put("/session-slots/{slot_id}", response_model=SlotsResultResponse)
def update_slot(slot_id: UUID, body: SlotUpdateRequest, actor: EntActor = Depends(ADMIN_ONLY), bll: BllSessionSlot = Depends(get_bll_session_slot)):
    return _result(bll.update(actor, slot_id, body.day, body.starts_at, body.ends_at, body.module_id))


@router.delete("/session-slots/{slot_id}", status_code=204)
def remove_slot(slot_id: UUID, actor: EntActor = Depends(ADMIN_ONLY), bll: BllSessionSlot = Depends(get_bll_session_slot)) -> None:
    bll.remove(actor, slot_id)


@router.get("/me/slots", response_model=list[TrainerSlotResponse])
def my_slots(actor: EntActor = Depends(require_roles(Role.TRAINER)), bll: BllSessionSlot = Depends(get_bll_session_slot)):
    """Les créneaux des 30 prochains jours du formateur connecté (US-017)."""
    return [TrainerSlotResponse.from_entity(s) for s in bll.my_upcoming(actor)]
