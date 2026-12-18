"""Add device report state and one heartbeat replay slot."""

import sqlalchemy as sa
from alembic import op

revision = "0005_device_heartbeat"
down_revision = "0004_device_enrollment"
branch_labels = None
depends_on = None

_COLUMNS = (
    ("firmware_version", sa.String(64)),
    ("protocol_version", sa.Integer()),
    ("applied_revision", sa.Integer()),
    ("rejected_revision", sa.Integer()),
    ("rejection_reason", sa.String(16)),
    ("heartbeat_sequence", sa.BigInteger()),
    ("heartbeat_key", sa.Uuid()),
    ("heartbeat_hash", sa.String(64)),
    ("heartbeat_interval", sa.Integer()),
)


def upgrade() -> None:
    for name, kind in _COLUMNS:
        op.add_column("devices", sa.Column(name, kind, nullable=True))


def downgrade() -> None:
    for name, _ in reversed(_COLUMNS):
        op.drop_column("devices", name)
