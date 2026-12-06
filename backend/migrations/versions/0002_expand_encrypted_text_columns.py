"""Allow ciphertext in formerly bounded text columns."""

from alembic import op
import sqlalchemy as sa

revision = "0002_expand_encrypted_text_columns"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Fernet ciphertext is longer than the original plaintext, so bounded
    # VARCHAR fields must become TEXT before encryption is enabled.
    for table, column, old_type in (
        ("investigations", "title", sa.String(length=240)),
        ("investigations", "jurisdiction", sa.String(length=64)),
        ("evidence", "source_name", sa.String(length=240)),
        ("reviews", "reviewer", sa.String(length=160)),
    ):
        with op.batch_alter_table(table) as batch:
            batch.alter_column(column, existing_type=old_type, type_=sa.Text())


def downgrade() -> None:
    raise RuntimeError("Encrypted text columns cannot safely be downgraded")
