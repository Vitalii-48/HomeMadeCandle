"""add order.phone_verified"""
from alembic import op
import sqlalchemy as sa

revision = "c3d4e5f6a7b8"
down_revision = "b2c3d4e5f6a7"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("order", sa.Column("phone_verified", sa.Boolean(), nullable=False,
                                   server_default=sa.false()))


def downgrade():
    op.drop_column("order", "phone_verified")
