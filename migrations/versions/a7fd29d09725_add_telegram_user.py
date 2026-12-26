"""add telegram user

Revision ID: a7fd29d09725
Revises: 954c79b291c5
Create Date: 2026-04-04 16:28:02.811154

"""
from alembic import op
import sqlalchemy as sa


revision = 'a7fd29d09725'
down_revision = '954c79b291c5'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('telegram_user',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('phone', sa.String(length=20), nullable=False),
    sa.Column('chat_id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('chat_id'),
    sa.UniqueConstraint('phone')
    )


def downgrade():
    op.drop_table('telegram_user')
