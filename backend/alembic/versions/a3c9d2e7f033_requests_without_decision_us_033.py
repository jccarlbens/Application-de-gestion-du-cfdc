"""requests without decision (US-033)

Plus de validation ni de refus : l'état d'une demande se calcule sur ses
sessions. Une demande refusée devient « classée sans suite », avec son motif,
son auteur et sa date. Chaque demande qui avait une décision reçoit une entrée
au journal (avant : la décision ; après : le classement ou rien), car une
migration ne passe pas par la capture automatique du journal.

Revision ID: a3c9d2e7f033
Revises: e6e641bd2f64
Create Date: 2026-12-09 16:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a3c9d2e7f033'
down_revision: Union[str, Sequence[str], None] = 'e6e641bd2f64'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

CONVERSION_LABEL = "Conversion des données (US-033)"


def upgrade() -> None:
    op.add_column('training_requests', sa.Column('closed_by', sa.Uuid(), nullable=True))
    op.add_column('training_requests', sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('training_requests', sa.Column('close_reason', sa.String(length=2000), nullable=True))
    op.create_foreign_key(
        'training_requests_closed_by_fkey', 'training_requests', 'users', ['closed_by'], ['id']
    )
    op.execute(
        """
        UPDATE training_requests
           SET closed_by = decided_by, closed_at = decided_at, close_reason = decision_reason
         WHERE status = 'refused'
        """
    )
    # Le journal : une entrée par demande qui avait une décision.
    op.execute(
        sa.text(
            """
            INSERT INTO audit_log (actor_user_id, actor_label, subject_type, subject_id, table_name, action, before, after)
            SELECT NULL, :label, 'training_requests', id::text, 'training_requests', 'update',
                   jsonb_build_object(
                       'status', status, 'decided_by', decided_by, 'decided_at', decided_at,
                       'decision_reason', decision_reason,
                       'closed_by', NULL, 'closed_at', NULL, 'close_reason', NULL
                   ),
                   jsonb_build_object('closed_by', closed_by, 'closed_at', closed_at, 'close_reason', close_reason)
              FROM training_requests
             WHERE status IN ('approved', 'refused')
             ORDER BY created_at
            """
        ).bindparams(label=CONVERSION_LABEL)
    )
    op.drop_index(op.f('ix_training_requests_status'), table_name='training_requests')
    op.drop_constraint('training_requests_decided_by_fkey', 'training_requests', type_='foreignkey')
    op.drop_column('training_requests', 'decision_reason')
    op.drop_column('training_requests', 'decided_at')
    op.drop_column('training_requests', 'decided_by')
    op.drop_column('training_requests', 'status')


def downgrade() -> None:
    """Retour approximatif : les validations ne se retrouvent pas (elles restent au journal)."""
    op.add_column('training_requests', sa.Column('status', sa.String(length=10), nullable=False, server_default='pending'))
    op.alter_column('training_requests', 'status', server_default=None)
    op.add_column('training_requests', sa.Column('decided_by', sa.Uuid(), nullable=True))
    op.add_column('training_requests', sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('training_requests', sa.Column('decision_reason', sa.String(length=2000), nullable=True))
    op.create_foreign_key(
        'training_requests_decided_by_fkey', 'training_requests', 'users', ['decided_by'], ['id']
    )
    op.execute(
        """
        UPDATE training_requests
           SET status = 'refused', decided_by = closed_by, decided_at = closed_at, decision_reason = close_reason
         WHERE closed_at IS NOT NULL
        """
    )
    op.create_index(op.f('ix_training_requests_status'), 'training_requests', ['status'], unique=False)
    op.drop_constraint('training_requests_closed_by_fkey', 'training_requests', type_='foreignkey')
    op.drop_column('training_requests', 'close_reason')
    op.drop_column('training_requests', 'closed_at')
    op.drop_column('training_requests', 'closed_by')
