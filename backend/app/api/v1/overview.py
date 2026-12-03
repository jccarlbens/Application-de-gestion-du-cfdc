from datetime import date

from fastapi import APIRouter, Depends, Query

from app.api.v1.dto.dto_overview import OverviewResponse
from app.api.v1.security import require_roles
from app.bll.bll_overview import OVERVIEW_READERS, BllOverview
from app.entities.ent_user import EntActor

# La vue d'ensemble de l'unité (US-027), en lecture seule.
router = APIRouter(tags=["overview"])


def get_bll_overview() -> BllOverview:
    return BllOverview()


@router.get("/overview", response_model=OverviewResponse)
def overview(
    from_: date | None = Query(default=None, alias="from"),
    to: date | None = None,
    actor: EntActor = Depends(require_roles(*OVERVIEW_READERS)),
    bll: BllOverview = Depends(get_bll_overview),
):
    return OverviewResponse.from_entity(bll.overview(actor, from_, to))
