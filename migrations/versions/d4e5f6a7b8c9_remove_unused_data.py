"""remove telegram_user table and composition.image"""
from alembic import op
import sqlalchemy as sa

revision = "d4e5f6a7b8c9"
down_revision = "c3d4e5f6a7b8"
branch_labels = None
depends_on = None


def upgrade():
    # composition.image було головним джерелом: прибираємо застарілі рядки фото
    op.execute("""
        DELETE FROM composition_image WHERE EXISTS (
            SELECT 1 FROM composition c WHERE c.id = composition_image.composition_id
            AND c.image IS NOT NULL AND c.image <> composition_image.filename)
    """)
    # ...і додаємо рядок, якщо фото записане лише в composition.image
    op.execute("""
        INSERT INTO composition_image (composition_id, filename, preview_filename, sort_order)
        SELECT c.id, c.image, 'preview_' || c.image, 0 FROM composition c
        WHERE c.image IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM composition_image i WHERE i.composition_id = c.id)
    """)
    with op.batch_alter_table("composition") as batch_op:
        batch_op.drop_column("image")
    op.drop_table("telegram_user")


def downgrade():
    op.add_column("composition", sa.Column("image", sa.String(255)))
    op.create_table(
        "telegram_user",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("phone", sa.String(20), nullable=False, unique=True),
        sa.Column("chat_id", sa.BigInteger(), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime()),
    )
