"""Persist worker observations for authenticated dashboard (revision 84e89cebb702)."""
import sqlalchemy as sa
from alembic import op

revision = "84e89cebb702"
down_revision = "4ad8c209bf01"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "lottery_sync_status",
        sa.Column("modality", sa.String(32), primary_key=True),
        sa.Column("state", sa.String(32), nullable=False),
        sa.Column("last_attempt", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_success", sa.DateTime(timezone=True), nullable=True),
        sa.Column("latest_remote", sa.Integer(), nullable=True),
    )


def downgrade():
    op.drop_table("lottery_sync_status")
