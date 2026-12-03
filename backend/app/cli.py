"""Commandes de l'administrateur informatique, lancées sur le serveur ou
depuis son poste avec l'adresse de la base (US-002).

    uv run python -m app.cli create-admin --badge B01-01 --first-name P --last-name N --email E [--phone T]
    uv run python -m app.cli create-user  --badge B07-42 --first-name P --last-name N --email E \\
        --role secretary [--role trainer …] [--phone T]

    uv run python -m app.cli unblock-user --badge B07-42
    uv run python -m app.cli rename-badges [--map A01-01=B01-11 …]

Les deux premières envoient à la personne un lien pour choisir son mot de passe ;
`rename-badges` passe au format B00-00 les badges qui n'y sont pas, et prévient
chaque titulaire par email. La base
visée est celle de `DATABASE_URL` ; la procédure est dans backend/README.md.
"""

import argparse
import sys

from app.bll.bll_login_notice import BllLoginNotice
from app.bll.bll_user import AccountInput, BllUser
from app.core.config import settings
from app.core.exceptions import AppError
from app.core.logging import configure_logging
from app.entities.ent_user import Role

EXIT_OK = 0
EXIT_FAILED = 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description="Comptes du CUFDC (US-002).")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("create-admin", "Crée le premier administrateur informatique (une seule fois)."),
        ("create-user", "Crée un compte avec un ou plusieurs rôles."),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--badge", required=True, help="Numéro de badge AAN, par exemple B01-01.")
        command.add_argument("--first-name", required=True)
        command.add_argument("--last-name", required=True)
        command.add_argument("--email", required=True)
        command.add_argument("--phone")
        if name == "create-user":
            command.add_argument(
                "--role",
                action="append",
                required=True,
                choices=[role.value for role in Role],
                help="Rôle du compte ; répétez l'option pour en donner plusieurs.",
            )
    unblock = commands.add_parser("unblock-user", help="Débloque un compte bloqué après 5 échecs de connexion.")
    unblock.add_argument("--badge", required=True, help="Numéro de badge du compte à débloquer.")
    rename = commands.add_parser(
        "rename-badges", help="Passe au format B00-00 les badges qui n'y sont pas, et prévient chaque titulaire."
    )
    rename.add_argument(
        "--map",
        action="append",
        default=[],
        metavar="ANCIEN=NOUVEAU",
        help="Nouveau badge choisi pour un compte, au lieu de remplacer seulement la lettre ; répétable.",
    )
    return parser


def _rename_badges(bll: BllUser, notice: BllLoginNotice, pairs: list[str]) -> int:
    if any(pair.count("=") != 1 for pair in pairs):
        print("Échec : --map attend ANCIEN=NOUVEAU, par exemple --map A01-01=B01-11.", file=sys.stderr)
        return EXIT_FAILED
    try:
        changes = bll.rename_badges(dict(pair.split("=") for pair in pairs))
    except AppError as error:
        print(f"Échec : {error}", file=sys.stderr)
        return EXIT_FAILED
    if not changes:
        print("Tous les badges ont déjà la forme B00-00 : rien à changer.")
        return EXIT_OK
    for change in changes:
        user = change.user
        sent = notice.send_badge_changed(user, change.old_badge)
        status = "email envoyé" if sent else "email NON envoyé, prévenez la personne"
        print(f"{change.old_badge} → {user.badge} ({user.first_name} {user.last_name}) : {status}.")
    print(f"{len(changes)} badge(s) changé(s).")
    return EXIT_OK


def main(argv: list[str] | None = None, bll: BllUser | None = None, notice: BllLoginNotice | None = None) -> int:
    args = _parser().parse_args(argv)
    configure_logging(settings.log_level, settings.environment)
    bll = bll or BllUser()
    if args.command == "rename-badges":
        return _rename_badges(bll, notice or BllLoginNotice(), args.map)
    if args.command == "unblock-user":
        try:
            user = bll.unblock(None, bll.find_by_badge(args.badge).id)
        except AppError as error:
            print(f"Échec : {error}", file=sys.stderr)
            return EXIT_FAILED
        print(f"Compte débloqué : {user.badge} ({user.first_name} {user.last_name}).")
        return EXIT_OK
    roles = args.role if args.command == "create-user" else [Role.IT_ADMIN.value]
    account = AccountInput(args.badge, args.first_name, args.last_name, args.email, args.phone, roles)
    try:
        if args.command == "create-admin":
            user = bll.create_first_admin(account)
        else:
            user = bll.create_user(None, account)
    except AppError as error:
        print(f"Échec : {error}", file=sys.stderr)
        return EXIT_FAILED
    roles_text = ", ".join(sorted(role.value for role in user.roles))
    print(f"Compte créé : {user.badge} ({user.first_name} {user.last_name}), rôles : {roles_text}.")
    print("Un lien pour choisir le mot de passe a été envoyé par email.")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
