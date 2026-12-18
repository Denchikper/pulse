"""Add device profiles and the device registry."""

import sqlalchemy as sa
from alembic import op

revision = "0003_device_registry"
down_revision = "0002_admin_auth"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "device_profiles",
        sa.Column("code", sa.String(64), primary_key=True),
        sa.Column("label", sa.String(128), nullable=False),
        sa.Column("model", sa.String(64), nullable=False),
    )
    op.create_table(
        "devices",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("identifier", sa.String(128), nullable=False, unique=True),
        sa.Column(
            "profile_code",
            sa.String(64),
            sa.ForeignKey("device_profiles.code"),
            nullable=False,
        ),
        sa.Column("label", sa.String(128), nullable=False),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_devices_profile_code", "devices", ["profile_code"])


def downgrade() -> None:
    op.drop_table("devices")
    op.drop_table("device_profiles")
