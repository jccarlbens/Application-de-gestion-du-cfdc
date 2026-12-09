"""Le tableau de bord de l'accueil (US-032). Chaque rôle ne reçoit que les
blocs auxquels il a droit ailleurs (affinage, tableau « Qui voit quel bloc ») :
- sessions à venir : tous ; le formateur seul ne voit que les siennes ;
- activité récente : ceux qui voient les demandes, sessions et participants ;
- ce qui m'attend : demandes à planifier (US-033 ; coordonnateur, administrateur),
  corrections en attente (administrateur), mes demandes de correction (ceux
  qui en font) ; la direction n'a pas ce bloc ;
- chiffres du mois : ceux de la vue d'ensemble, calculés par elle."""

from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta

from app.bll.bll_correction import DECIDERS as CORRECTION_DECIDERS
from app.bll.bll_correction import REQUESTERS as CORRECTION_REQUESTERS
from app.bll.bll_overview import OVERVIEW_READERS, BllOverview
from app.bll.bll_training import CATALOGUE_READERS
from app.bll.bll_training_request import local_today
from app.dal.dal_correction import DalCorrection
from app.dal.dal_dashboard import DalDashboard
from app.dal.dal_participant import DalParticipant
from app.entities.ent_dashboard import (
    DASHBOARD_DAYS,
    UPCOMING_MAX,
    EntDashboard,
    EntDashboardActivity,
    EntDashboardUpcoming,
    EntDashboardWaiting,
)
from app.entities.ent_user import EntActor, Role

REQUEST_PLANNERS = frozenset({Role.COORDINATOR, Role.IT_ADMIN})


class BllDashboard:
    def __init__(
        self,
        dal: DalDashboard | None = None,
        overview: BllOverview | None = None,
        corrections: DalCorrection | None = None,
        participants: DalParticipant | None = None,
        today: Callable[[], date] = local_today,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._dal = dal or DalDashboard()
        self._overview = overview or BllOverview(today=today)
        self._corrections = corrections or DalCorrection()
        self._participants = participants or DalParticipant()
        self._today = today
        self._clock = clock

    def dashboard(self, actor: EntActor) -> EntDashboard:
        today = self._today()
        since = self._clock() - timedelta(days=DASHBOARD_DAYS)
        sees_all_sessions = bool(actor.roles & CATALOGUE_READERS)

        ids = None if sees_all_sessions else self._participants.trainer_session_ids(actor.user_id, today)
        sessions, total = self._dal.upcoming_sessions(today, today + timedelta(days=DASHBOARD_DAYS), UPCOMING_MAX, ids)
        upcoming = EntDashboardUpcoming(sessions, total, mine_only=not sees_all_sessions)

        activity = EntDashboardActivity(*self._dal.activity(since)) if sees_all_sessions else None

        month = month_from = month_to = None
        if actor.roles & OVERVIEW_READERS:
            overview = self._overview.overview(actor)
            month, month_from, month_to = overview.figures, overview.period_from, overview.period_to

        return EntDashboard(today, upcoming, activity, self._waiting(actor, since), month, month_from, month_to)

    def _waiting(self, actor: EntActor, since: datetime) -> EntDashboardWaiting | None:
        requests = self._dal.requests_to_plan() if actor.roles & REQUEST_PLANNERS else None
        corrections = self._corrections.count_pending() if actor.roles & CORRECTION_DECIDERS else None
        mine_pending = mine_answered = None
        if actor.roles & CORRECTION_REQUESTERS:
            mine_pending, mine_answered = self._dal.my_corrections(actor.user_id, since)
        if requests is None and corrections is None and mine_pending is None:
            return None
        return EntDashboardWaiting(requests, corrections, mine_pending, mine_answered)
