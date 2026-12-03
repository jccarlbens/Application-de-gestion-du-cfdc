"""Les emails de sécurité envoyés au titulaire : à chaque connexion réussie
(US-026), quand son compte se bloque (US-025), pour le mot de passe
oublié (US-006 : le lien, puis la confirmation du changement), et quand son
badge passe au format B00-00 (commande `rename-badges`).

L'email de connexion remplace la double authentification, abandonnée le 2026-12-03 : une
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
BLOCKED_SUBJECT = "CUFDC — Votre compte est bloqué"
RESET_SUBJECT = "CUFDC — Réinitialiser votre mot de passe"
CHANGED_SUBJECT = "CUFDC — Votre mot de passe a été changé"
BADGE_SUBJECT = "CUFDC — Votre numéro de badge a changé"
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


def _origin(ip_address: str | None, user_agent: str | None) -> str:
    return f"Navigateur : {describe_browser(user_agent)}\nAdresse IP : {ip_address or 'inconnue'}\n\n"


def compose_body(user: EntUser, moment: datetime, ip_address: str | None, user_agent: str | None) -> str:
    return (
        f"Bonjour {user.first_name},\n\n"
        f"Une connexion à votre compte (badge {user.badge}) a eu lieu le {format_local_moment(moment)}.\n\n"
        f"{_origin(ip_address, user_agent)}"
        "Si ce n'est pas vous, contactez l'administrateur informatique.\n"
    )


def compose_blocked_body(user: EntUser, moment: datetime, ip_address: str | None, user_agent: str | None) -> str:
    return (
        f"Bonjour {user.first_name},\n\n"
        f"Votre compte (badge {user.badge}) a été bloqué le {format_local_moment(moment)}, "
        f"après {settings.max_failed_logins} tentatives de connexion erronées consécutives.\n\n"
        "Dernière tentative :\n"
        f"{_origin(ip_address, user_agent)}"
        "Si ce n'est pas vous, contactez l'administrateur informatique. "
        "Seul l'administrateur peut débloquer votre compte.\n"
    )


def compose_reset_body(user: EntUser, link: str) -> str:
    return (
        f"Bonjour {user.first_name},\n\n"
        f"Une réinitialisation du mot de passe a été demandée pour votre compte (badge {user.badge}).\n"
        f"Choisissez un nouveau mot de passe en ouvrant ce lien, valable {describe_duration(settings.password_reset_minutes)} :\n"
        f"{link}\n\n"
        "Si vous n'avez rien demandé, ignorez ce message : votre mot de passe ne change pas.\n"
    )


def compose_changed_body(user: EntUser, moment: datetime) -> str:
    return (
        f"Bonjour {user.first_name},\n\n"
        f"Le mot de passe de votre compte (badge {user.badge}) a été changé le {format_local_moment(moment)}.\n"
        "Toutes vos sessions ouvertes ont été fermées.\n\n"
        "Si ce n'est pas vous, contactez l'administrateur informatique.\n"
    )


def compose_badge_body(user: EntUser, old_badge: str) -> str:
    return (
        f"Bonjour {user.first_name},\n\n"
        f"Votre numéro de badge dans l'application CUFDC devient {user.badge} (au lieu de {old_badge}).\n"
        f"Connectez-vous désormais avec {user.badge} ; votre mot de passe ne change pas.\n\n"
        "Pour toute question, contactez l'administrateur informatique.\n"
    )


def describe_duration(minutes: int) -> str:
    """« 1 heure », « 2 heures », « 45 minutes »."""
    if minutes % 60 == 0:
        hours = minutes // 60
        return f"{hours} heure" + ("s" if hours > 1 else "")
    return f"{minutes} minutes"


class BllLoginNotice:
    def __init__(self, email: DalEmail | None = None) -> None:
        self._email = email or DalEmail()

    def send(self, user: EntUser, moment: datetime, ip_address: str | None, user_agent: str | None) -> None:
        """L'email de connexion ; ne lève jamais. Appelé après la réponse (tâche de fond)."""
        self._deliver(user, SUBJECT, compose_body(user, moment, ip_address, user_agent), "login_notice_failed")

    def send_blocked(self, user: EntUser, moment: datetime, ip_address: str | None, user_agent: str | None) -> None:
        """L'email de blocage ; ne lève jamais. Appelé après la réponse (tâche de fond)."""
        body = compose_blocked_body(user, moment, ip_address, user_agent)
        self._deliver(user, BLOCKED_SUBJECT, body, "blocked_notice_failed")

    def send_reset_link(self, user: EntUser, token: str) -> None:
        """Le lien du mot de passe oublié ; ne lève jamais (tâche de fond)."""
        link = f"{settings.app_base_url}/mot-de-passe?jeton={token}"
        self._deliver(user, RESET_SUBJECT, compose_reset_body(user, link), "reset_link_failed")

    def send_password_changed(self, user: EntUser, moment: datetime) -> None:
        """La confirmation d'une réinitialisation ; ne lève jamais (tâche de fond)."""
        self._deliver(user, CHANGED_SUBJECT, compose_changed_body(user, moment), "password_changed_notice_failed")

    def send_badge_changed(self, user: EntUser, old_badge: str) -> bool:
        """Le nouveau badge (commande `rename-badges`) ; ne lève jamais, dit si l'email est parti."""
        return self._deliver(user, BADGE_SUBJECT, compose_badge_body(user, old_badge), "badge_notice_failed")

    def _deliver(self, user: EntUser, subject: str, body: str, failure_event: str) -> bool:
        try:
            self._email.send(to=user.email, subject=subject, body=body)
        except Exception as error:  # noqa: BLE001 — la réponse est déjà partie : rien ne doit remonter.
            # Jamais l'adresse ni le badge dans les journaux.
            logger.error(failure_event, user_id=str(user.id), error_type=type(error).__name__)
            return False
        return True
