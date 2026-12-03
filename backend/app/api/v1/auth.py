from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response

from app.api.v1.dto.dto_auth import LoginRequest, MeResponse
from app.api.v1.security import ANY_ROLE, SESSION_COOKIE, get_bll_auth, public_route, require_roles
from app.bll.bll_auth import BllAuth
from app.bll.bll_login_notice import BllLoginNotice
from app.core.config import settings
from app.entities.ent_user import EntActor

router = APIRouter(prefix="/auth", tags=["auth"])


def get_bll_login_notice() -> BllLoginNotice:
    return BllLoginNotice()


@router.post("/login", response_model=MeResponse, dependencies=[Depends(public_route)])
def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    background: BackgroundTasks,
    bll: BllAuth = Depends(get_bll_auth),
    notice: BllLoginNotice = Depends(get_bll_login_notice),
) -> MeResponse:
    result = bll.login(body.badge, body.password)
    # L'email de connexion part après la réponse : la connexion n'attend pas
    # le serveur SMTP, et un échec d'envoi ne l'empêche pas (US-026).
    background.add_task(
        notice.send,
        result.user,
        result.logged_in_at,
        request.client.host if request.client else None,
        request.headers.get("user-agent"),
    )
    # Pas de durée sur le cookie : c'est le serveur qui décide de l'expiration
    # (15 minutes sans activité), et le cookie disparaît à la fermeture du navigateur.
    response.set_cookie(
        SESSION_COOKIE,
        result.token,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="strict",
        path="/",
    )
    return MeResponse.from_entity(result.user)


@router.post("/logout", status_code=204, dependencies=[Depends(public_route)])
def logout(request: Request, bll: BllAuth = Depends(get_bll_auth)) -> Response:
    bll.logout(request.cookies.get(SESSION_COOKIE))
    response = Response(status_code=204)
    response.delete_cookie(SESSION_COOKIE, path="/", secure=settings.session_cookie_secure, samesite="strict")
    return response


@router.get("/me", response_model=MeResponse)
def me(actor: EntActor = Depends(require_roles(*ANY_ROLE)), bll: BllAuth = Depends(get_bll_auth)) -> MeResponse:
    return MeResponse.from_entity(bll.current_user(actor))
