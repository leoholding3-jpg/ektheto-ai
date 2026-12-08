"""Record which scoped integration verified a review."""

from alembic import op
import sqlalchemy as sa

revision = "0003_audited_review_verification"
down_revision = "0002_expand_encrypted_text_columns"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("reviews") as batch:
        batch.add_column(sa.Column("submitted_by", sa.Text(), nullable=True))
        batch.add_column(sa.Column("verified_by", sa.Text(), nullable=True))


def downgrade() -> None:
    raise RuntimeError("Review verification audit data cannot safely be downgraded")
