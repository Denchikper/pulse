"""Add device enrollment and audit events."""

import sqlalchemy as sa
from alembic import op

revision = "0004_device_enrollment"
down_revision = "0003_device_registry"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "enrollments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("identifier", sa.String(128), nullable=False),
        sa.Column(
            "profile_code",
            sa.String(64),
            sa.ForeignKey("device_profiles.code"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("consumed_at", sa.DateTime(timezone=True)),
        sa.Column("device_id", sa.Uuid(), sa.ForeignKey("devices.id"), unique=True),
        sa.Column("device_token_hash", sa.String(64)),
        sa.Column("firmware_version", sa.String(64)),
        sa.Column("replay_key", sa.Uuid()),
        sa.Column("request_hash", sa.String(64)),
        sa.UniqueConstraint(
            "device_token_hash", name="uq_enrollments_device_token_hash"
        ),
    )
    op.create_table(
        "audit_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("actor", sa.String(128), nullable=False),
        sa.Column("object_id", sa.Uuid(), nullable=False),
        sa.Column(
            "occurred_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )


def downgrade() -> None:
    op.drop_table("audit_events")
    op.drop_table("enrollments")
