"""add phone_verification"""
from alembic import op
import sqlalchemy as sa

revision = "b2c3d4e5f6a7"
down_revision = "a1b2c3d4e5f6"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "phone_verification",
        sa.Column("token", sa.String(32), primary_key=True),
        sa.Column("chat_id", sa.BigInteger()),
        sa.Column("phone", sa.String(20)),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )


def downgrade():
    op.drop_table("phone_verification")
