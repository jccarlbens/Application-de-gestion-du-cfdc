class AppError(Exception):
    """Base de chaque exception de domaine que ce service lève."""


# --- Niveau persistance : levées par la DAL, génériques pour toute entity ---


class NotFoundError(AppError):
    pass


class DuplicateKeyError(AppError):
    pass


# --- Niveau métier : levées par la BLL, spécifiques et porteuses de sens ---
#
# Ajoutez des exceptions ici à mesure que de vraies règles métier en ont
# besoin, par exemple `class DuplicateEmailError(AppError): pass`. Gardez des
# noms sémantiques et tournés vers le métier, jamais préfixés par une couche
# (PEP 8 : suffixe Error, pas de préfixe de couche) — voir
# project-docs/learnings/03-backend-layered-architecture-template.md pour
# savoir pourquoi.


class NotAuthenticatedError(AppError):
    """Aucun utilisateur connecté (la connexion arrive en US-004)."""


class ForbiddenError(AppError):
    """L'utilisateur est connecté, mais son rôle ne permet pas cette action."""


class InvalidInputError(AppError):
    """Une donnée saisie ne respecte pas une règle (badge, email, rôle…)."""


class DuplicateBadgeError(AppError):
    pass


class DuplicateEmailError(AppError):
    pass


class UserNotFoundError(AppError):
    pass


class LastAdminError(AppError):
    """Retirer le dernier administrateur actif laisserait l'application sans sentinelle."""


class AdminAlreadyExistsError(AppError):
    """`create-admin` ne sert qu'une fois : un administrateur existe déjà."""


class InvalidPasswordLinkError(AppError):
    """Le lien de mot de passe est inconnu, expiré ou déjà utilisé."""


class WeakPasswordError(AppError):
    pass


class EmailDeliveryError(AppError):
    """Le serveur d'email a refusé ou n'a pas répondu."""


class InvalidCredentialsError(AppError):
    """Numéro de badge ou mot de passe incorrect, sans dire lequel."""


class AccountUnavailableError(AppError):
    """Le compte est bloqué, ou désactivé et le mot de passe est bon."""


class AccountBlockedError(AccountUnavailableError):
    """Le compte vient d'être bloqué par cette tentative (US-025) : la route
    s'en sert pour prévenir le titulaire. Porte le compte et l'heure."""

    def __init__(self, message: str, user, blocked_at) -> None:  # noqa: ANN001 — entité, sans import circulaire
        super().__init__(message)
        self.user = user
        self.blocked_at = blocked_at


class SessionExpiredError(AppError):
    """Le cookie de session est là, mais la session est expirée ou fermée."""


class RecordNotFoundError(AppError):
    """Une fiche demandée n'existe pas (formation, domaine…)."""


class DeletedRecordError(AppError):
    """Une fiche supprimée par l'administrateur (US-023), demandée par un autre rôle."""


class DuplicateNameError(AppError):
    """Un nom ou un intitulé déjà pris (domaine, sous-domaine, formation)."""


class BadgeRenameError(InvalidInputError):
    """Le renommage des badges est refusé ; `problems` dit pourquoi, compte par compte."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("Aucun badge n'a été changé :\n" + "\n".join(f"- {p}" for p in problems))
        self.problems = problems
