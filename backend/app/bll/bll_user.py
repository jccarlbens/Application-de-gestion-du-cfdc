import hashlib
import re
import secrets
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.bll.bll_password import check_strength, hash_password
from app.core.config import settings
from app.core.exceptions import (
    AdminAlreadyExistsError,
    BadgeRenameError,
    ForbiddenError,
    InvalidInputError,
    InvalidPasswordLinkError,
    LastAdminError,
)
from app.dal.dal_audit import acting_as
from app.dal.dal_email import DalEmail
from app.dal.dal_user import DalUser
from app.entities.ent_audit import (
    COMMAND_LINE_LABEL,
    PASSWORD_LINK_LABEL,
    SIGNED_IN_LABEL,
    EntAuditActor,
)
from app.entities.ent_user import EntActor, EntBadgeChange, EntNewUser, EntResetLink, EntUsedLink, EntUser, Role

# La lettre B, deux chiffres, un tiret, deux chiffres : tous les badges AAN
# commencent par B (précisé le 2026-12-03 ; avant : une lettre quelconque, US-002).
BADGE_PATTERN = re.compile(r"^B\d{2}-\d{2}$")
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# Qui peut créer un compte, et avec quels rôles (PRD.md §5 ; US-002, décision 4A).
_GRANTABLE_ROLES = {
    Role.IT_ADMIN: frozenset(Role),
    Role.COORDINATOR: frozenset(Role) - {Role.IT_ADMIN},
}


@dataclass(frozen=True)
class AccountInput:
    """Ce que saisit celui qui crée le compte, avant validation."""

    badge: str
    first_name: str
    last_name: str
    email: str
    phone: str | None
    roles: Iterable[str]


def audit_actor(actor: EntActor | None) -> EntAuditActor:
    """L'auteur inscrit au journal (US-003) : l'utilisateur connecté, ou la
    ligne de commande quand `actor` est None."""
    if actor is None:
        return EntAuditActor(user_id=None, label=COMMAND_LINE_LABEL)
    return EntAuditActor(user_id=actor.user_id, label=SIGNED_IN_LABEL)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class BllUser:
    def __init__(
        self,
        dal: DalUser | None = None,
        email: DalEmail | None = None,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._dal = dal or DalUser()
        self._email = email or DalEmail()
        self._clock = clock

    # --- Création ---------------------------------------------------------

    def create_first_admin(self, account: AccountInput) -> EntUser:
        """La commande `create-admin`, lancée une fois sur le serveur."""
        if self._dal.admin_exists():
            raise AdminAlreadyExistsError("Un administrateur existe déjà : utilisez create-user.")
        with_admin_role = replace(account, roles=[*account.roles, Role.IT_ADMIN.value])
        with acting_as(audit_actor(None)):
            return self._save_and_send_link(self._validate(with_admin_role))

    def create_user(self, actor: EntActor | None, account: AccountInput) -> EntUser:
        """`actor` à None : la commande `create-user`, à qui l'on fait confiance."""
        new_user = self._validate(account)
        if actor is not None:
            grantable = frozenset().union(*(_GRANTABLE_ROLES.get(role, frozenset()) for role in actor.roles))
            if not grantable:
                raise ForbiddenError("Seuls l'administrateur informatique et le coordonnateur créent des comptes.")
            if not new_user.roles <= grantable:
                raise ForbiddenError("Seul l'administrateur informatique peut donner le rôle d'administrateur.")
        with acting_as(audit_actor(actor)):
            return self._save_and_send_link(new_user)

    def _validate(self, account: AccountInput) -> EntNewUser:
        badge = account.badge.strip().upper()
        if not BADGE_PATTERN.match(badge):
            raise InvalidInputError("Le badge doit avoir la forme B00-00 : la lettre B, deux chiffres, un tiret, deux chiffres.")
        first_name, last_name = account.first_name.strip(), account.last_name.strip()
        if not first_name or not last_name:
            raise InvalidInputError("Le nom et le prénom sont obligatoires.")
        email = account.email.strip().lower()
        if not _EMAIL_PATTERN.match(email):
            raise InvalidInputError("L'adresse email n'est pas valide.")
        phone = (account.phone or "").strip() or None
        try:
            roles = frozenset(Role(r) for r in account.roles)
        except ValueError as error:
            raise InvalidInputError("Un des rôles n'existe pas.") from error
        if not roles:
            raise InvalidInputError("Un compte a au moins un rôle.")
        return EntNewUser(badge, first_name, last_name, email, phone, roles)

    def _save_and_send_link(self, new_user: EntNewUser) -> EntUser:
        token = secrets.token_urlsafe(32)
        expires_at = self._clock() + timedelta(hours=settings.password_link_hours)

        def send_link(user: EntUser) -> None:
            link = f"{settings.app_base_url}/mot-de-passe?jeton={token}"
            self._email.send(
                to=user.email,
                subject="CUFDC — Choisissez votre mot de passe",
                body=(
                    f"Bonjour {user.first_name},\n\n"
                    "Un compte a été créé pour vous dans l'application de gestion des formations du CUFDC.\n"
                    f"Votre numéro de badge : {user.badge}\n\n"
                    f"Choisissez votre mot de passe en ouvrant ce lien, valable {settings.password_link_hours} heures :\n"
                    f"{link}\n\n"
                    "Si vous n'attendiez pas ce message, ignorez-le.\n"
                ),
            )

        return self._dal.create_user(new_user, _hash_token(token), expires_at, before_commit=send_link)

    # --- Gestion par l'administrateur ----------------------------------------

    def list_users(self, actor: EntActor) -> list[EntUser]:
        if not actor.roles & {Role.IT_ADMIN, Role.COORDINATOR}:
            raise ForbiddenError("Seuls l'administrateur informatique et le coordonnateur voient les comptes.")
        return self._dal.list_users()

    def set_roles(self, actor: EntActor, user_id: UUID, roles: Iterable[str]) -> EntUser:
        self._require_admin(actor)
        try:
            new_roles = frozenset(Role(r) for r in roles)
        except ValueError as error:
            raise InvalidInputError("Un des rôles n'existe pas.") from error
        if not new_roles:
            raise InvalidInputError("Un compte a au moins un rôle.")
        user = self._dal.get_user(user_id)
        if Role.IT_ADMIN in user.roles and Role.IT_ADMIN not in new_roles and user.is_active:
            self._refuse_if_last_admin()
        with acting_as(audit_actor(actor)):
            return self._dal.set_roles(user_id, new_roles)

    def set_active(self, actor: EntActor, user_id: UUID, is_active: bool) -> EntUser:
        self._require_admin(actor)
        user = self._dal.get_user(user_id)
        if not is_active and user.is_active and Role.IT_ADMIN in user.roles:
            self._refuse_if_last_admin()
        with acting_as(audit_actor(actor)):
            return self._dal.set_active(user_id, is_active, self._clock())

    def unblock(self, actor: EntActor | None, user_id: UUID) -> EntUser:
        """Débloque un compte (US-004) : l'administrateur, ou la commande
        `unblock-user` quand `actor` est None."""
        if actor is not None:
            self._require_admin(actor)
        with acting_as(audit_actor(actor)):
            return self._dal.unblock(user_id, self._clock())

    def rename_badges(self, chosen: dict[str, str] | None = None) -> list[EntBadgeChange]:
        """Passe au format B00-00 tous les badges qui n'y sont pas (commande
        `rename-badges`, 2026-12-03). Par défaut, seule la lettre devient B ;
        `chosen` donne à la main le nouveau badge d'un compte (ANCIEN → NOUVEAU).

        Tout ou rien : un badge choisi mal formé, un ancien badge inconnu, ou deux
        comptes qui finiraient avec le même badge, et rien ne change."""
        chosen = {old.strip().upper(): new.strip().upper() for old, new in (chosen or {}).items()}
        users = sorted(self._dal.list_users(), key=lambda u: u.badge)
        to_rename = [u for u in users if not BADGE_PATTERN.match(u.badge)]
        problems = [
            f"{old} : aucun compte à renommer ne porte ce badge." for old in sorted(chosen)
            if old not in {u.badge for u in to_rename}
        ]
        new_badges = {u.id: chosen.get(u.badge, "B" + u.badge[1:]) for u in to_rename}
        problems += [
            f"{u.badge} → {new_badges[u.id]} : ce badge n'a pas la forme B00-00."
            for u in to_rename if not BADGE_PATTERN.match(new_badges[u.id])
        ]
        holders: dict[str, list[str]] = {u.badge: [u.badge] for u in users if u.id not in new_badges}
        for u in to_rename:
            holders.setdefault(new_badges[u.id], []).append(u.badge)
        problems += [
            f"{badge} serait porté par {' et '.join(olds)} : donnez un autre badge avec --map ANCIEN=NOUVEAU."
            for badge, olds in sorted(holders.items()) if len(olds) > 1
        ]
        if problems:
            raise BadgeRenameError(problems)
        if not new_badges:
            return []
        with acting_as(audit_actor(None)):
            renamed = {u.id: u for u in self._dal.rename_badges(new_badges)}
        return [EntBadgeChange(old_badge=u.badge, user=renamed[u.id]) for u in to_rename]

    def get_by_badge(self, actor: EntActor, badge: str) -> EntUser:
        """Un compte, pour sa page (US-009) : ceux qui voient la liste des comptes."""
        if not actor.roles & {Role.IT_ADMIN, Role.COORDINATOR}:
            raise ForbiddenError("Seuls l'administrateur informatique et le coordonnateur voient les comptes.")
        return self.find_by_badge(badge)

    def find_by_badge(self, badge: str) -> EntUser:
        return self._dal.get_user_by_badge(badge.strip().upper())

    def _require_admin(self, actor: EntActor) -> None:
        if Role.IT_ADMIN not in actor.roles:
            raise ForbiddenError("Seul l'administrateur informatique peut faire cela.")

    def _refuse_if_last_admin(self) -> None:
        if self._dal.count_active_admins() <= 1:
            raise LastAdminError("C'est le dernier administrateur actif : l'application ne peut pas rester sans administrateur.")

    # --- Mot de passe par le lien ----------------------------------------------

    def set_password_with_link(self, token: str, password: str) -> EntUsedLink:
        """Enregistre le mot de passe et ferme les sessions ouvertes du compte.
        Rend le lien utilisé : après une réinitialisation, la route prévient
        le titulaire (US-006)."""
        check_strength(password)
        with acting_as(EntAuditActor(user_id=None, label=PASSWORD_LINK_LABEL)):
            used = self._dal.use_password_token(_hash_token(token), hash_password(password), self._clock())
        if used is None:
            raise InvalidPasswordLinkError(
                "Ce lien n'est plus valable : il a expiré ou a déjà servi."
            )
        return used

    # --- Mot de passe oublié (US-006) -------------------------------------------

    def request_password_reset(self, badge: str) -> EntResetLink | None:
        """Un lien de réinitialisation, ou None sans rien dire : badge inconnu,
        compte bloqué ou désactivé, ou lien de réinitialisation envoyé il y a moins de
        `password_reset_cooldown_minutes`. La route répond pareil dans tous les
        cas, et envoie l'email après la réponse."""
        badge = badge.strip().upper()
        if not BADGE_PATTERN.match(badge):
            return None
        record = self._dal.get_login_record(badge)
        if record is None or not record.user.is_active or record.user.is_blocked:
            return None
        now = self._clock()
        last = self._dal.last_reset_issued_at(record.user.id)
        if last is not None and now - last < timedelta(minutes=settings.password_reset_cooldown_minutes):
            return None
        token = secrets.token_urlsafe(32)
        expires_at = now + timedelta(minutes=settings.password_reset_minutes)
        self._dal.issue_reset_token(record.user.id, _hash_token(token), expires_at, now)
        return EntResetLink(user=record.user, token=token, expires_at=expires_at)
