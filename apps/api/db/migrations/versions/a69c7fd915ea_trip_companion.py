"""Versioned personal trip notebook, independent of generated itineraries."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "a69c7fd915ea"
down_revision = "8e008a631dda"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("trips", sa.Column("companion", JSONB, nullable=True))


def downgrade():
    op.drop_column("trips", "companion")
