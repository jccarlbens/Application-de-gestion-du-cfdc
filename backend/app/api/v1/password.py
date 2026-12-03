from fastapi import APIRouter, BackgroundTasks, Depends, Response

from app.api.v1.auth import get_bll_login_notice
from app.api.v1.dto.dto_user import PasswordForgotRequest, PasswordForgotResponse, PasswordSetupRequest
from app.api.v1.security import public_route
from app.api.v1.users import get_bll_user
from app.bll.bll_login_notice import BllLoginNotice, describe_duration
from app.bll.bll_user import BllUser
from app.core.config import settings
from app.entities.ent_user import LinkPurpose

router = APIRouter(prefix="/password", tags=["password"])

# La même réponse que le badge existe ou non (US-006).
FORGOT_MESSAGE = (
    "Si ce numéro de badge correspond à un compte actif, un lien pour choisir un nouveau mot de passe "
    "vient d'être envoyé à son adresse email. Il est valable {duration}."
)


def _forgot_message() -> str:
    return FORGOT_MESSAGE.format(duration=describe_duration(settings.password_reset_minutes))


@router.post("/setup", status_code=204, dependencies=[Depends(public_route)])
def set_password_with_link(
    body: PasswordSetupRequest,
    background: BackgroundTasks,
    bll: BllUser = Depends(get_bll_user),
    notice: BllLoginNotice = Depends(get_bll_login_notice),
) -> Response:
    """Sans connexion : le lien reçu par email tient lieu de preuve (US-002).
    Après une réinitialisation, le titulaire en est prévenu (US-006)."""
    used = bll.set_password_with_link(body.token, body.password)
    if used.purpose is LinkPurpose.RESET:
        background.add_task(notice.send_password_changed, used.user, used.used_at)
    return Response(status_code=204)  # FastAPI y attache les tâches de fond


@router.post(
    "/forgot", status_code=202, response_model=PasswordForgotResponse, dependencies=[Depends(public_route)]
)
def forgot_password(
    body: PasswordForgotRequest,
    background: BackgroundTasks,
    bll: BllUser = Depends(get_bll_user),
    notice: BllLoginNotice = Depends(get_bll_login_notice),
) -> PasswordForgotResponse:
    """Toujours la même réponse ; l'email part après, pour que le temps de
    réponse ne révèle pas qu'un badge existe (US-006)."""
    link = bll.request_password_reset(body.badge)
    if link is not None:
        background.add_task(notice.send_reset_link, link.user, link.token)
    return PasswordForgotResponse(message=_forgot_message())
