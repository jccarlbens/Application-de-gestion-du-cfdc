"""add password_tokens purpose

Mot de passe oublié (US-006) : un lien est `setup` (premier mot de passe) ou
`reset` (réinitialisation). Les liens existants sont des premiers liens.

Revision ID: 230f212cd9a9
Revises: 7a0486945ad9
Create Date: 2026-12-03 14:28:42.428939

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '230f212cd9a9'
down_revision: Union[str, Sequence[str], None] = '7a0486945ad9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "password_tokens",
        sa.Column("purpose", sa.String(length=10), nullable=False, server_default="setup"),
    )


def downgrade() -> None:
    op.drop_column("password_tokens", "purpose")
