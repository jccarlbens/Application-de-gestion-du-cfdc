from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.v1.dto.dto_training_session import (
    SessionCancelRequest,
    TrainingSessionResponse,
)
from app.api.v1.security import require_roles
from app.bll.bll_training_session import PLANNERS, READERS, BllTrainingSession
from app.entities.ent_user import EntActor, Role

# Les sessions de formation (US-015). Chaque route déclare ses rôles ; la BLL
# vérifie de nouveau et porte les règles fines. Une session naît de sa demande
# et ses dates changent avec elle (US-039) : ni « planifier » ni « reporter » ici.
router = APIRouter(tags=["training-sessions"])
READ = require_roles(*READERS)
PLAN = require_roles(*PLANNERS)


def get_bll_training_session() -> BllTrainingSession:
    return BllTrainingSession()


def _out(bll: BllTrainingSession, sessions) -> list[TrainingSessionResponse]:
    today = bll.today()
    return [TrainingSessionResponse.from_entity(s, today) for s in sessions]


@router.get("/training-sessions", response_model=list[TrainingSessionResponse])
def list_sessions(
    from_: date | None = Query(default=None, alias="from"),
    to: date | None = None,
    domain_id: UUID | None = None,
    training_id: UUID | None = None,
    status: list[str] = Query(default=[]),
    actor: EntActor = Depends(READ),
    bll: BllTrainingSession = Depends(get_bll_training_session),
):
    """Toutes les sessions ; pour le calendrier (US-017) et la recherche
    (US-028) : celles qui touchent la période `from`–`to` (une borne seule
    laisse l'autre côté ouvert), d'une formation, d'un domaine, d'un ou
    plusieurs statuts."""
    period = (from_, to) if from_ or to else None
    return _out(
        bll, bll.list(actor, training_id=training_id, period=period, domain_id=domain_id, statuses=set(status) or None)
    )


@router.get("/trainings/{training_id}/sessions", response_model=list[TrainingSessionResponse])
def training_sessions(training_id: UUID, actor: EntActor = Depends(READ), bll: BllTrainingSession = Depends(get_bll_training_session)):
    return _out(bll, bll.list(actor, training_id=training_id))


@router.get("/training-requests/{request_id}/sessions", response_model=list[TrainingSessionResponse])
def request_sessions(request_id: UUID, actor: EntActor = Depends(READ), bll: BllTrainingSession = Depends(get_bll_training_session)):
    return _out(bll, bll.list(actor, request_id=request_id))


@router.get("/training-sessions/{session_id}", response_model=TrainingSessionResponse)
def get_session(session_id: UUID, actor: EntActor = Depends(READ), bll: BllTrainingSession = Depends(get_bll_training_session)):
    return _out(bll, [bll.get(actor, session_id)])[0]


@router.post("/training-sessions/{session_id}/cancel", response_model=TrainingSessionResponse)
def cancel_session(
    session_id: UUID, body: SessionCancelRequest, actor: EntActor = Depends(PLAN), bll: BllTrainingSession = Depends(get_bll_training_session)
):
    return _out(bll, [bll.cancel(actor, session_id, body.reason)])[0]


@router.post("/training-sessions/{session_id}/restore", response_model=TrainingSessionResponse)
def restore_session(
    session_id: UUID, actor: EntActor = Depends(require_roles(Role.IT_ADMIN)), bll: BllTrainingSession = Depends(get_bll_training_session)
):
    return _out(bll, [bll.restore(actor, session_id)])[0]
