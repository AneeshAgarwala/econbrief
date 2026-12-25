"""record when a series was checked, and periods the source withdrew

Revision ID: c41d7e0b9a35
Revises: a7e97af2f952
Create Date: 2026-12-25 15:30:00

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c41d7e0b9a35"
down_revision: str | Sequence[str] | None = "a7e97af2f952"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("series", schema=None) as batch_op:
        batch_op.add_column(sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=True))
    # A successful run that covered the whole catalogue checked every series.
    op.execute(
        "UPDATE series SET last_checked_at = (SELECT MAX(started_at) FROM ingestion_run "
        "WHERE status = 'success' AND series_attempted = (SELECT COUNT(*) FROM series))"
    )
    with op.batch_alter_table("observation", schema=None) as batch_op:
        batch_op.alter_column("value", existing_type=sa.String(length=64), nullable=True)


def downgrade() -> None:
    """Downgrade schema. Fails if a withdrawal is recorded, rather than deleting it."""
    with op.batch_alter_table("observation", schema=None) as batch_op:
        batch_op.alter_column("value", existing_type=sa.String(length=64), nullable=False)
    with op.batch_alter_table("series", schema=None) as batch_op:
        batch_op.drop_column("last_checked_at")
