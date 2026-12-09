"""a session fails rather than being cancelled (US-038)

Une session qui n'aura pas lieu est « échouée », plus « annulée » : le statut
`cancelled` devient `failed` et la colonne `cancel_reason` devient
`failure_reason`. Chaque session convertie reçoit une entrée au journal, car
une migration ne passe pas par la capture automatique du journal.

Revision ID: c5e2f9a1b038
Revises: b4d8e1f2a039
Create Date: 2026-12-09 20:00:00

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = 'c5e2f9a1b038'
down_revision: str | Sequence[str] | None = 'b4d8e1f2a039'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CONVERSION_LABEL = "Conversion des données (US-038)"


def _convert(old_status: str, new_status: str, old_reason: str, new_reason: str) -> None:
    op.execute(
        sa.text(
            f"""
            WITH converted AS (
                UPDATE training_sessions SET status = :new_status
                 WHERE status = :old_status
                RETURNING id, failure_reason
            )
            INSERT INTO audit_log (actor_user_id, actor_label, subject_type, subject_id, table_name, action, before, after)
            SELECT NULL, :label, 'training_sessions', id::text, 'training_sessions', 'update',
                   jsonb_build_object('status', :old_status, '{old_reason}', failure_reason),
                   jsonb_build_object('status', :new_status, '{new_reason}', failure_reason)
              FROM converted
            """
        ).bindparams(label=CONVERSION_LABEL, old_status=old_status, new_status=new_status)
    )


def upgrade() -> None:
    op.alter_column('training_sessions', 'cancel_reason', new_column_name='failure_reason')
    _convert('cancelled', 'failed', 'cancel_reason', 'failure_reason')


def downgrade() -> None:
    _convert('failed', 'cancelled', 'failure_reason', 'cancel_reason')
    op.alter_column('training_sessions', 'failure_reason', new_column_name='cancel_reason')
