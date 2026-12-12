"""Initial intelligence schema shared by local bootstrap and Alembic revision 0013.

Keep these initial definitions stable; subsequent changes belong in migrations.
"""

import sqlalchemy as sa


def define_tables(metadata):
    def table(name, *columns, unique=()):
        return sa.Table(
            name, metadata, *columns, *(sa.UniqueConstraint(*u) for u in unique)
        )

    def text(name, default=None, nullable=False):
        return sa.Column(
            name,
            sa.Text(),
            nullable=nullable,
            server_default=sa.text(default) if default is not None else None,
        )

    def owner():
        return sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        )

    return [
        table(
            "intelligence_credentials",
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                primary_key=True,
            ),
            text("token_hash"),
            text("created_at"),
            unique=[("token_hash",)],
        ),
        table(
            "intelligence_runs",
            sa.Column("id", sa.Text(), primary_key=True),
            owner(),
            text("request_key"),
            text("model"),
            text("status"),
            text("started_at"),
            text("heartbeat_at"),
            text("finished_at", nullable=True),
            text("evidence_json"),
            text("result_json", "'{}'"),
            text("error", "''"),
            text("lease_token"),
            unique=[("user_id", "request_key")],
        ),
        table(
            "intelligence_findings",
            sa.Column("id", sa.Text(), primary_key=True),
            owner(),
            text("finding_key"),
            text("title"),
            text("kind"),
            text("status"),
            text("confidence"),
            text("first_seen_at"),
            text("last_seen_at"),
            sa.Column("revision", sa.Integer(), nullable=False),
            text("evidence_hash"),
            text("payload_json"),
            unique=[("user_id", "finding_key")],
        ),
        table(
            "intelligence_finding_events",
            sa.Column("id", sa.Text(), primary_key=True),
            owner(),
            text("finding_id"),
            text("run_id"),
            text("change"),
            text("payload_json"),
            text("created_at"),
        ),
        table(
            "intelligence_evidence",
            owner(),
            text("record_key"),
            text("content_hash"),
            text("reviewed_at"),
            text("observed_at", nullable=True),
            text("run_id"),
            unique=[("user_id", "record_key")],
        ),
        table(
            "intelligence_reports",
            sa.Column("id", sa.Text(), primary_key=True),
            owner(),
            text("report_day"),
            text("title"),
            text("content_json"),
            text("created_at"),
            text("updated_at"),
            unique=[("user_id", "report_day")],
        ),
        table(
            "intelligence_notices",
            sa.Column("id", sa.Text(), primary_key=True),
            owner(),
            text("event_key"),
            text("channel"),
            text("status"),
            text("payload_json"),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            text("next_attempt_at"),
            text("lease_until", nullable=True),
            sa.Column("provider_status", sa.Integer()),
            text("error", "''"),
            text("created_at"),
            text("updated_at"),
            unique=[("user_id", "event_key", "channel")],
        ),
    ]
