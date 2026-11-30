from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.v1.dto.dto_participant import (
    EnrollmentResponse,
    EnrollRequest,
    LookupRequest,
    LookupResponse,
    ParticipantResponse,
    WithdrawRequest,
)
from app.api.v1.security import require_roles
from app.bll.bll_participant import ENROLLERS, READERS, BllParticipant
from app.entities.ent_user import EntActor

# Les participants et leurs inscriptions (US-018). Chaque route déclare ses
# rôles ; la BLL vérifie de nouveau, porte les règles fines (session terminée,
# réinscription) et retire les données personnelles pour les autres rôles.
router = APIRouter(tags=["participants"])


def get_bll_participant() -> BllParticipant:
    return BllParticipant()


@router.get("/training-sessions/{session_id}/enrollments", response_model=list[EnrollmentResponse])
def list_enrollments(
    session_id: UUID,
    actor: EntActor = Depends(require_roles(*READERS)),
    bll: BllParticipant = Depends(get_bll_participant),
):
    return [EnrollmentResponse.from_entity(e) for e in bll.enrollments(actor, session_id)]


@router.post("/training-sessions/{session_id}/enrollments", response_model=EnrollmentResponse, status_code=201)
def enroll(
    session_id: UUID,
    body: EnrollRequest,
    actor: EntActor = Depends(require_roles(*ENROLLERS)),
    bll: BllParticipant = Depends(get_bll_participant),
):
    participant = body.participant.model_dump() if body.participant else None
    return EnrollmentResponse.from_entity(bll.enroll(actor, session_id, body.participant_id, participant))


@router.post("/enrollments/{enrollment_id}/withdraw", response_model=EnrollmentResponse)
def withdraw(
    enrollment_id: UUID,
    body: WithdrawRequest,
    actor: EntActor = Depends(require_roles(*ENROLLERS)),
    bll: BllParticipant = Depends(get_bll_participant),
):
    return EnrollmentResponse.from_entity(bll.withdraw(actor, enrollment_id, body.reason))


@router.post("/participants/lookup", response_model=LookupResponse)
def lookup(
    body: LookupRequest,
    actor: EntActor = Depends(require_roles(*ENROLLERS)),
    bll: BllParticipant = Depends(get_bll_participant),
):
    found = bll.lookup(actor, body.nif, body.cin)
    return LookupResponse(participant=ParticipantResponse.from_entity(found) if found else None)


@router.get("/participants/search", response_model=list[ParticipantResponse])
def search(
    q: str | None = None,
    actor: EntActor = Depends(require_roles(*ENROLLERS)),
    bll: BllParticipant = Depends(get_bll_participant),
):
    return [ParticipantResponse.from_entity(p) for p in bll.search(actor, q)]
