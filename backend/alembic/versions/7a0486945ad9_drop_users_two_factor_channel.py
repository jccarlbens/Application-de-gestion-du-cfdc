"""drop users two_factor_channel

La double authentification est abandonnée (US-026, 2026-12-03) : la colonne,
jamais utilisée, disparaît. Le journal garde ses anciennes valeurs.

Revision ID: 7a0486945ad9
Revises: 26cff7658a04
Create Date: 2026-12-03 13:51:33.025250

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7a0486945ad9'
down_revision: Union[str, Sequence[str], None] = '26cff7658a04'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column("users", "two_factor_channel")


def downgrade() -> None:
    op.add_column(
        "users",
        sa.Column("two_factor_channel", sa.String(length=10), nullable=False, server_default="email"),
    )
    op.alter_column("users", "two_factor_channel", server_default=None)
