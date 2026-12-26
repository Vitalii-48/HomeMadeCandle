"""remove address from order

Revision ID: c9a68151e958
Revises: 79e9a1a12e60
Create Date: 2026-04-05 13:35:27.573312

"""
from alembic import op
import sqlalchemy as sa


revision = 'c9a68151e958'
down_revision = '79e9a1a12e60'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('order', schema=None) as batch_op:
        batch_op.drop_column('address')


def downgrade():
    with op.batch_alter_table('order', schema=None) as batch_op:
        batch_op.add_column(sa.Column('address', sa.VARCHAR(length=255), autoincrement=False, nullable=True))
