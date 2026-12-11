"""session slots become schedule blocks (US-035)

Le mot « créneau » disparaît au profit d'« horaire » : la table `session_slots`
devient `schedule_blocks` (avec ses index et ses contraintes), et la cible
`session_slot` des demandes de correction devient `schedule_block`. Chaque
demande convertie reçoit une entrée au journal, car une migration ne passe pas
par la capture automatique du journal. Les entrées déjà au journal gardent
l'ancien nom de table : l'historique lit les deux.

Revision ID: d7a3c6e2b035
Revises: c5e2f9a1b038
Create Date: 2026-12-11 12:00:00

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = 'd7a3c6e2b035'
down_revision: str | Sequence[str] | None = 'c5e2f9a1b038'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CONVERSION_LABEL = "Conversion des données (US-035)"
INDEXED = ('day', 'module_id', 'session_id')
FOREIGN = ('added_by', 'module_id', 'session_id')


def _rename_table(old: str, new: str) -> None:
    op.rename_table(old, new)
    op.execute(f'ALTER TABLE {new} RENAME CONSTRAINT {old}_pkey TO {new}_pkey')
    for column in FOREIGN:
        op.execute(f'ALTER TABLE {new} RENAME CONSTRAINT {old}_{column}_fkey TO {new}_{column}_fkey')
    for column in INDEXED:
        op.execute(f'ALTER INDEX ix_{old}_{column} RENAME TO ix_{new}_{column}')


def _convert(old_target: str, new_target: str) -> None:
    op.execute(
        sa.text(
            """
            WITH converted AS (
                UPDATE correction_requests SET target_type = :new_target
                 WHERE target_type = :old_target
                RETURNING id, subject_type, subject_id
            )
            INSERT INTO audit_log (actor_user_id, actor_label, subject_type, subject_id, table_name, action, before, after)
            SELECT NULL, :label, subject_type, subject_id::text, 'correction_requests', 'update',
                   jsonb_build_object('target_type', :old_target),
                   jsonb_build_object('target_type', :new_target)
              FROM converted
            """
        ).bindparams(label=CONVERSION_LABEL, old_target=old_target, new_target=new_target)
    )


def upgrade() -> None:
    _rename_table('session_slots', 'schedule_blocks')
    _convert('session_slot', 'schedule_block')


def downgrade() -> None:
    _convert('schedule_block', 'session_slot')
    _rename_table('schedule_blocks', 'session_slots')
