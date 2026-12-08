"""Store encrypted, opt-in accessibility and usability feedback."""

from alembic import op
import sqlalchemy as sa

revision = "0004_user_feedback"
down_revision = "0003_audited_review_verification"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "user_feedback",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("area", sa.String(length=32), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=True),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_user_feedback_area", "user_feedback", ["area"])
    op.create_index("ix_user_feedback_created_at", "user_feedback", ["created_at"])


def downgrade() -> None:
    raise RuntimeError("User feedback is retained for product improvement and cannot safely be downgraded")
