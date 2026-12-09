"""Le tableau de bord de l'accueil (US-032) : des blocs, chacun à `None`
quand le rôle n'y a pas droit (décision 3 et tableau de l'affinage)."""

from dataclasses import dataclass
from datetime import date

from app.entities.ent_overview import EntOverviewFigures, EntUpcomingSession

# Les fenêtres et la longueur de liste (décisions 1 et 2).
DASHBOARD_DAYS = 7
UPCOMING_MAX = 5


@dataclass(frozen=True)
class EntDashboardUpcoming:
    """Les sessions en cours aujourd'hui ou commençant d'ici 7 jours, 5 au plus ;
    `total` dit combien il y en a en tout. `mine_only` : celles du formateur."""

    sessions: list[EntUpcomingSession]
    total: int
    mine_only: bool


@dataclass(frozen=True)
class EntDashboardActivity:
    """Ce qui a été enregistré ces 7 derniers jours (décision 1)."""

    requests_received: int
    sessions_planned: int
    participants_enrolled: int


@dataclass(frozen=True)
class EntDashboardWaiting:
    """Ce qui attend le rôle ; chaque nombre à `None` quand il ne le concerne pas."""

    requests_to_decide: int | None
    corrections_pending: int | None
    my_corrections_pending: int | None
    my_corrections_answered: int | None


@dataclass(frozen=True)
class EntDashboard:
    today: date
    upcoming: EntDashboardUpcoming
    activity: EntDashboardActivity | None
    waiting: EntDashboardWaiting | None
    month: EntOverviewFigures | None
    month_from: date | None
    month_to: date | None
