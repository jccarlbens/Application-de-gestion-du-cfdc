from fastapi import APIRouter, Depends

from app.api.v1.dto.dto_welcome_message import WelcomeMessageRequest, WelcomeMessageResponse
from app.api.v1.security import ANY_ROLE, require_roles
from app.bll.bll_welcome_message import WRITERS, BllWelcomeMessage
from app.entities.ent_user import EntActor

# Le message d'accueil (US-031) : tout rôle connecté le lit, le coordonnateur
# seul l'écrit.
router = APIRouter(prefix="/welcome-message", tags=["welcome-message"])


def get_bll_welcome_message() -> BllWelcomeMessage:
    return BllWelcomeMessage()


@router.get("", response_model=WelcomeMessageResponse | None)
def read(
    actor: EntActor = Depends(require_roles(*ANY_ROLE)),
    bll: BllWelcomeMessage = Depends(get_bll_welcome_message),
) -> WelcomeMessageResponse | None:
    """Le message, ou `null` s'il n'a jamais été écrit. Un texte vide n'affiche rien."""
    message = bll.get(actor)
    return WelcomeMessageResponse.from_entity(message) if message else None


@router.put("", response_model=WelcomeMessageResponse)
def save(
    body: WelcomeMessageRequest,
    actor: EntActor = Depends(require_roles(*WRITERS)),
    bll: BllWelcomeMessage = Depends(get_bll_welcome_message),
) -> WelcomeMessageResponse:
    """Écrit, remplace ou vide (texte vide) le message."""
    return WelcomeMessageResponse.from_entity(bll.save(actor, body.text))
