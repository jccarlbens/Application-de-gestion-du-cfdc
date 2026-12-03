"""L'email envoyé au titulaire à chaque connexion réussie (US-026).

Il remplace la double authentification, abandonnée le 2026-12-03 : une
connexion qui n'est pas la sienne se remarque tout de suite. L'envoi ne doit
jamais empêcher la connexion : toute erreur est rattrapée et journalisée.
L'adresse IP et le navigateur ne vont que dans l'email ; rien n'est conservé.
"""

import re
from datetime import datetime
from zoneinfo import ZoneInfo

import structlog

from app.core.config import settings
from app.dal.dal_email import DalEmail
from app.entities.ent_user import EntUser

logger = structlog.get_logger(__name__)

SUBJECT = "CUFDC — Nouvelle connexion à votre compte"
UNKNOWN_BROWSER = "navigateur inconnu"

_WEEKDAYS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
_MONTHS = (
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
)

# L'ordre compte : Edge et Opera se disent aussi « Chrome », Chrome se dit
# aussi « Safari ».
_BROWSERS = (
    (re.compile(r"Edg(e|A|iOS)?/"), "Edge"),
    (re.compile(r"OPR/|Opera"), "Opera"),
    (re.compile(r"Firefox/|FxiOS/"), "Firefox"),
    (re.compile(r"Chrome/|CriOS/|Chromium/"), "Chrome"),
    (re.compile(r"Safari/"), "Safari"),
)
# Android avant Linux, iPhone et iPad avant « Mac OS X » (qu'ils annoncent aussi).
_SYSTEMS = (
    (re.compile(r"Windows"), "Windows"),
    (re.compile(r"Android"), "Android"),
    (re.compile(r"iPhone|iPad|iPod"), "iOS"),
    (re.compile(r"Macintosh|Mac OS X"), "macOS"),
    (re.compile(r"CrOS"), "ChromeOS"),
    (re.compile(r"Linux"), "Linux"),
)


def describe_browser(user_agent: str | None) -> str:
    """« Chrome sur Windows », d'après l'en-tête User-Agent ; sinon « navigateur inconnu »."""
    if not user_agent:
        return UNKNOWN_BROWSER
    browser = next((name for pattern, name in _BROWSERS if pattern.search(user_agent)), None)
    system = next((name for pattern, name in _SYSTEMS if pattern.search(user_agent)), None)
    if browser is None:
        return UNKNOWN_BROWSER
    return f"{browser} sur {system}" if system else browser


def format_local_moment(moment: datetime) -> str:
    """« mercredi 3 décembre 2026 à 9 h 42 », dans le fuseau de l'AAN."""
    local = moment.astimezone(ZoneInfo(settings.local_timezone))
    return (
        f"{_WEEKDAYS[local.weekday()]} {local.day} {_MONTHS[local.month - 1]} {local.year}"
        f" à {local.hour} h {local.minute:02d}"
    )


def compose_body(user: EntUser, moment: datetime, ip_address: str | None, user_agent: str | None) -> str:
    return (
        f"Bonjour {user.first_name},\n\n"
        f"Une connexion à votre compte (badge {user.badge}) a eu lieu le {format_local_moment(moment)}.\n\n"
        f"Navigateur : {describe_browser(user_agent)}\n"
        f"Adresse IP : {ip_address or 'inconnue'}\n\n"
        "Si ce n'est pas vous, contactez l'administrateur informatique.\n"
    )


class BllLoginNotice:
    def __init__(self, email: DalEmail | None = None) -> None:
        self._email = email or DalEmail()

    def send(self, user: EntUser, moment: datetime, ip_address: str | None, user_agent: str | None) -> None:
        """Envoie l'email ; ne lève jamais. Appelé après la réponse (tâche de fond)."""
        try:
            self._email.send(to=user.email, subject=SUBJECT, body=compose_body(user, moment, ip_address, user_agent))
        except Exception as error:  # noqa: BLE001 — la connexion est déjà faite : rien ne doit remonter.
            # Jamais l'adresse ni le badge dans les journaux.
            logger.error("login_notice_failed", user_id=str(user.id), error_type=type(error).__name__)
