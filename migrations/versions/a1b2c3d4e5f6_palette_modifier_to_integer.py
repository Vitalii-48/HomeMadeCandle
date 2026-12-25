"""palette price_modifier: float -> integer"""
from alembic import op
import sqlalchemy as sa

revision = "a1b2c3d4e5f6"
down_revision = "d68b108ad15b"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("color_palette") as batch_op:
        batch_op.alter_column("price_modifier", existing_type=sa.Float(), type_=sa.Integer())


def downgrade():
    with op.batch_alter_table("color_palette") as batch_op:
        batch_op.alter_column("price_modifier", existing_type=sa.Integer(), type_=sa.Float())
