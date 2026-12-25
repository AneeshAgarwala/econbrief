"""add llm drafts

Revision ID: e3a81c6f4d27
Revises: d90b5f27c1e4
Create Date: 2026-12-25 20:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e3a81c6f4d27"
down_revision: str | Sequence[str] | None = "d90b5f27c1e4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "llm_draft",
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("brief_id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("model_id", sa.String(length=200), nullable=False),
        sa.Column("prompt_version", sa.String(length=50), nullable=False),
        sa.Column("input_hash", sa.String(length=64), nullable=False),
        sa.Column("claims", sa.Text(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("cost_usd", sa.Float(), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["brief_id"], ["brief.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("llm_draft", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_llm_draft_brief_id"), ["brief_id"], unique=False)


def downgrade() -> None:
    """Downgrade schema. Briefs keep their text, but lose the record of what was drafted."""
    with op.batch_alter_table("llm_draft", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_llm_draft_brief_id"))
    op.drop_table("llm_draft")
