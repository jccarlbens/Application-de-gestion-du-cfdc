from fastapi import APIRouter, Depends

from app.api.v1.dto.dto_dashboard import DashboardResponse
from app.api.v1.security import ANY_ROLE, require_roles
from app.bll.bll_dashboard import BllDashboard
from app.entities.ent_user import EntActor

# Le tableau de bord de l'accueil (US-032), en lecture seule. Ouvert à tout rôle
# connecté : la BLL ne renvoie à chacun que ses blocs.
router = APIRouter(tags=["dashboard"])


def get_bll_dashboard() -> BllDashboard:
    return BllDashboard()


@router.get("/dashboard", response_model=DashboardResponse)
def dashboard(
    actor: EntActor = Depends(require_roles(*ANY_ROLE)),
    bll: BllDashboard = Depends(get_bll_dashboard),
) -> DashboardResponse:
    return DashboardResponse.from_entity(bll.dashboard(actor))
