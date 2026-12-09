"""request creates its session (US-039)

Les dates de la formation se saisissent avec la demande, et enregistrer la
demande crée sa session : la « période souhaitée » et le classement sans suite
(US-033) disparaissent. Chaque demande non supprimée qui n'a pas de session en
reçoit une, à sa date de réception (début = fin), enregistrée par la personne
qui avait enregistré la demande ; une entrée au journal la montre, car une
migration ne passe pas par la capture automatique du journal. Les sessions
sans demande et les demandes à plusieurs sessions restent telles quelles.

Revision ID: b4d8e1f2a039
Revises: a3c9d2e7f033
Create Date: 2026-12-09 18:00:00

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = 'b4d8e1f2a039'
down_revision: str | Sequence[str] | None = 'a3c9d2e7f033'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CONVERSION_LABEL = "Conversion des données (US-039)"


def upgrade() -> None:
    op.execute(
        sa.text(
            """
            WITH created AS (
                INSERT INTO training_sessions (id, training_id, request_id, starts_on, ends_on, status, planned_by)
                SELECT gen_random_uuid(), r.training_id, r.id, r.received_on, r.received_on, 'planned', r.recorded_by
                  FROM training_requests r
                 WHERE r.deleted_at IS NULL
                   AND NOT EXISTS (SELECT 1 FROM training_sessions s WHERE s.request_id = r.id)
                RETURNING *
            )
            INSERT INTO audit_log (actor_user_id, actor_label, subject_type, subject_id, table_name, action, before, after)
            SELECT NULL, :label, 'training_sessions', id::text, 'training_sessions', 'create', NULL,
                   jsonb_build_object(
                       'training_id', training_id, 'request_id', request_id, 'label', label,
                       'starts_on', starts_on, 'ends_on', ends_on, 'status', status, 'planned_by', planned_by
                   )
              FROM created
            """
        ).bindparams(label=CONVERSION_LABEL)
    )
    op.drop_constraint('training_requests_closed_by_fkey', 'training_requests', type_='foreignkey')
    op.drop_column('training_requests', 'close_reason')
    op.drop_column('training_requests', 'closed_at')
    op.drop_column('training_requests', 'closed_by')
    op.drop_column('training_requests', 'desired_period')


def downgrade() -> None:
    """Retour approximatif : les sessions créées restent (elles sont au journal)."""
    op.add_column('training_requests', sa.Column('desired_period', sa.String(length=100), nullable=True))
    op.add_column('training_requests', sa.Column('closed_by', sa.Uuid(), nullable=True))
    op.add_column('training_requests', sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('training_requests', sa.Column('close_reason', sa.String(length=2000), nullable=True))
    op.create_foreign_key(
        'training_requests_closed_by_fkey', 'training_requests', 'users', ['closed_by'], ['id']
    )
