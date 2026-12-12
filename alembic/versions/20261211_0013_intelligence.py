"""Durable intelligence runs, research history, reports and delivery outbox."""

from alembic import op
import sqlalchemy as sa
from backend.intelligence_schema import define_tables

_metadata = sa.MetaData()
sa.Table("users", _metadata, sa.Column("id", sa.Integer(), primary_key=True))
intelligence_tables = define_tables(_metadata)

revision = "20261211_0013"
down_revision = "20261009_0012"
branch_labels = None
depends_on = None


def upgrade():
    for table in intelligence_tables:
        table.create(op.get_bind(), checkfirst=True)


def downgrade():
    for table in reversed(intelligence_tables):
        table.drop(op.get_bind(), checkfirst=True)
