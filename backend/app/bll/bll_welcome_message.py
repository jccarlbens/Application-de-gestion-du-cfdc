"""Le message d'accueil (US-031). Tout rôle connecté le lit ; seul le
coordonnateur l'écrit, administrateur compris exclu (décision de l'utilisateur
du 2026-12-07). Il n'est pas une information enregistrée sur les formations :
la règle de PRD.md §2 ne le concerne pas (décision 4)."""

from collections.abc import Callable
from datetime import UTC, datetime

from app.bll.bll_user import audit_actor
from app.core.exceptions import ForbiddenError, InvalidInputError
from app.dal.dal_audit import acting_as
from app.dal.dal_welcome_message import DalWelcomeMessage
from app.entities.ent_user import EntActor, Role
from app.entities.ent_welcome_message import WELCOME_MESSAGE_MAX, EntWelcomeMessage

WRITERS = frozenset({Role.COORDINATOR})


def clean_message(text: str) -> str:
    """Les retours à la ligne restent (décision 2) ; seuls les espaces en tête
    et en fin partent."""
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


class BllWelcomeMessage:
    def __init__(
        self, dal: DalWelcomeMessage | None = None, clock: Callable[[], datetime] = lambda: datetime.now(UTC)
    ) -> None:
        self._dal = dal or DalWelcomeMessage()
        self._clock = clock

    def get(self, actor: EntActor) -> EntWelcomeMessage | None:
        return self._dal.get()

    def save(self, actor: EntActor, text: str | None) -> EntWelcomeMessage:
        if not WRITERS & actor.roles:
            raise ForbiddenError("Seul le coordonnateur écrit le message d'accueil.")
        cleaned = clean_message(text or "")
        if len(cleaned) > WELCOME_MESSAGE_MAX:
            raise InvalidInputError(f"Le message d'accueil ne doit pas dépasser {WELCOME_MESSAGE_MAX} caractères.")
        with acting_as(audit_actor(actor)):
            return self._dal.save(cleaned, actor.user_id, self._clock())
