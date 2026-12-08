"""Create scientific report snapshots."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "b7c4e92a103d"
down_revision = "84e89cebb702"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "lottery_research_report",
        sa.Column("modality", sa.String(32), nullable=False),
        sa.Column("protocol", sa.String(128), nullable=False),
        sa.Column("digest", sa.String(64), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("modality", "protocol", "digest"),
        sa.CheckConstraint("digest ~ '^[0-9a-f]{64}$'", name="ck_research_digest"),
        sa.CheckConstraint("jsonb_typeof(payload) = 'object'", name="ck_research_payload"),
    )


def downgrade():
    op.drop_table("lottery_research_report")
