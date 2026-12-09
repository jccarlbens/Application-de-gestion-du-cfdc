"""Les règles de la vue d'ensemble de l'unité (US-027).

- La voient : le coordonnateur, le chef de service du CUFDC, l'administrateur
  informatique et la direction du CUFDC (affinage de l'Epic 6, Q3) ; ni la
  secrétaire ni le formateur.
- La période va du premier au dernier jour, bornes comprises ; le mois en
  cours par défaut ; un début après la fin est refusé.
- « Aujourd'hui » est celui du calendrier de l'AAN (`local_today`).
- Les demandes à planifier (reçues, sans session vivante ni classement,
  US-033) sont celles d'aujourd'hui ; les sessions à venir sont celles en cours ou qui commencent dans les 30 jours, quelle que soit la période.
"""

from collections.abc import Callable
from datetime import date, timedelta

from app.bll.bll_training_request import local_today
from app.core.exceptions import ForbiddenError, InvalidInputError
from app.dal.dal_overview import DalOverview
from app.entities.ent_overview import EntOverview
from app.entities.ent_user import EntActor, Role

OVERVIEW_READERS = frozenset({Role.COORDINATOR, Role.SERVICE_HEAD, Role.IT_ADMIN, Role.DIRECTION})
UPCOMING_DAYS = 30


def current_month(today: date) -> tuple[date, date]:
    first = today.replace(day=1)
    following = (first + timedelta(days=32)).replace(day=1)
    return first, following - timedelta(days=1)


class BllOverview:
    def __init__(self, dal: DalOverview | None = None, today: Callable[[], date] = local_today) -> None:
        self._dal = dal or DalOverview()
        self._today = today

    def overview(self, actor: EntActor, period_from: date | None = None, period_to: date | None = None) -> EntOverview:
        if not actor.roles & OVERVIEW_READERS:
            raise ForbiddenError("Votre rôle ne permet pas de voir la vue d'ensemble.")
        today = self._today()
        if period_from is None or period_to is None:
            default_from, default_to = current_month(today)
            period_from = period_from or default_from
            period_to = period_to or default_to
        if period_from > period_to:
            raise InvalidInputError("Le début de la période doit précéder sa fin.")
        until = today + timedelta(days=UPCOMING_DAYS)
        return EntOverview(
            period_from=period_from,
            period_to=period_to,
            today=today,
            figures=self._dal.figures(period_from, period_to, today),
            requests_to_plan=self._dal.requests_to_plan(),
            upcoming_sessions=self._dal.upcoming_sessions(today, until),
            upcoming_until=until,
        )
