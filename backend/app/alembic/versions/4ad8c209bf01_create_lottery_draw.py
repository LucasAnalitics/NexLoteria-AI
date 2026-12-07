"""Create auditable lottery history (revision 4ad8c209bf01)."""
import sqlalchemy as sa
from alembic import op

revision = "4ad8c209bf01"
down_revision = "fe56fa70289e"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "lottery_draw",
        sa.Column("modality", sa.String(32), primary_key=True),
        sa.Column("contest", sa.Integer(), primary_key=True),
        sa.Column("drawn_on", sa.Date(), nullable=False),
        sa.Column("numbers", sa.JSON(), nullable=False),
        sa.Column("source_url", sa.String(2048), nullable=False),
        sa.Column("source_sha256", sa.String(64), nullable=False),
    )


def downgrade():
    op.drop_table("lottery_draw")
