from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.v1.dto.dto_participant import (
    EnrollmentResponse,
    EnrollRequest,
    LookupRequest,
    EnrolledNameResponse,
    LookupResponse,
    MySessionResponse,
    MyScheduleBlockResponse,
    ParticipantInput,
    ParticipantPageResponse,
    ParticipantRecordResponse,
    ParticipantResponse,
    ParticipantRowResponse,
    WithdrawRequest,
)
from app.api.v1.dto.dto_training_session import TrainingSessionResponse
from app.api.v1.security import require_roles
from app.bll.bll_participant import ENROLLERS, READERS, BllParticipant
from app.bll.bll_training_request import local_today
from app.entities.ent_user import EntActor, Role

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


@router.get("/participants", response_model=ParticipantPageResponse)
def list_participants(
    q: str | None = None,
    offset: int = 0,
    actor: EntActor = Depends(require_roles(*READERS)),
    bll: BllParticipant = Depends(get_bll_participant),
):
    rows, has_more = bll.page(actor, q, offset)
    return ParticipantPageResponse(items=[ParticipantRowResponse.from_row(r) for r in rows], has_more=has_more)


@router.get("/participants/{participant_id}", response_model=ParticipantRecordResponse)
def get_participant(
    participant_id: UUID,
    actor: EntActor = Depends(require_roles(*READERS)),
    bll: BllParticipant = Depends(get_bll_participant),
):
    record, sessions = bll.record(actor, participant_id)
    today = local_today()
    return ParticipantRecordResponse(
        **ParticipantResponse.from_entity(record.participant).model_dump(),
        created_by_name=record.created_by_name,
        created_at=record.participant.created_at,
        deleted_at=record.participant.deleted_at,
        deletion_reason=record.participant.deletion_reason,
        sessions=[TrainingSessionResponse.from_entity(s, today) for s in sessions],
    )


@router.put("/participants/{participant_id}", response_model=ParticipantResponse)
def correct_participant(
    participant_id: UUID,
    body: ParticipantInput,
    actor: EntActor = Depends(require_roles(Role.IT_ADMIN)),
    bll: BllParticipant = Depends(get_bll_participant),
):
    return ParticipantResponse.from_entity(bll.correct(actor, participant_id, body.model_dump()))


@router.get("/me/sessions", response_model=list[MySessionResponse])
def my_sessions(
    actor: EntActor = Depends(require_roles(Role.TRAINER)),
    bll: BllParticipant = Depends(get_bll_participant),
):
    today = local_today()
    return [
        MySessionResponse(
            session=TrainingSessionResponse.from_entity(session, today),
            blocks=[MyScheduleBlockResponse(id=s.id, day=s.day, starts_at=s.starts_at, ends_at=s.ends_at, module_title=s.module_title) for s in blocks],
            participants=[EnrolledNameResponse(first_name=n.first_name, last_name=n.last_name, enrollment_id=n.enrollment_id) for n in names],
        )
        for session, blocks, names in bll.my_sessions(actor)
    ]
